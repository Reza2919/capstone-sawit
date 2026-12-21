"""Pipeline utama: YOLO26 + ByteTrack + filter + fingerprint + Virtual RFID.

Pakai:
    python main.py --weights best.pt --source video.mp4
"""
import argparse
import hashlib
import os
import json
import time
from collections import Counter
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO

from config import Config
from video_callouts import CalloutRenderer
from video_dashboard import SIZE as VIDEO_SIZE, render as render_video_dashboard
from fingerprint import FingerprintExtractor, feature_schema_version
from geometry import core_roi, filter_and_inset
from hud import GOLD, GREEN, draw_hud
from photo_reference import export_track_matches, load_photo_reference
from photos import PHOTO_EXTENSIONS, photo_paths, run_photos
from registry import PassportRegistry


def run(cfg: Config):
    cfg.validate()
    # Jangan biarkan Ultralytics mengunduh model pengganti saat bobot custom hilang.
    if not os.path.isfile(cfg.weights):
        raise FileNotFoundError(f"Bobot model tidak ditemukan: {os.path.abspath(cfg.weights)}")
    source = Path(cfg.source)
    is_photo = source.is_dir() or source.suffix.lower() in PHOTO_EXTENSIONS
    if is_photo:
        paths = photo_paths(source)
    elif not source.is_file():
        raise FileNotFoundError(f"Video input tidak ditemukan: {source.absolute()}")
    elif cfg.log_every < 1:
        raise ValueError("log_every harus >= 1")

    reference = None
    if cfg.photo_reference is not None:
        reference_path = Path(cfg.photo_reference).resolve()
        match_path = Path(cfg.out_dir) / "video_photo_matches.json"
        outputs = (Path(cfg.out_dir)/"photo_observations.json",) if is_photo else (match_path, cfg.out_video, cfg.out_json, cfg.out_log)
        if reference_path in {Path(path).resolve() for path in outputs}:
            raise ValueError("Referensi foto harus berbeda dari file output video")
        reference = load_photo_reference(reference_path, cfg)

    if cfg.retain_untracked and (is_photo or reference is None):
        raise ValueError("retain_untracked hanya untuk video dengan referensi passport")
    if not is_photo and cfg.feature_roi_source == "detector" and not cfg.retain_untracked:
        raise ValueError("ROI detektor memerlukan retain_untracked untuk pemetaan ID yang benar")
    if not is_photo:
        destinations = [Path(p).resolve() for p in (cfg.out_video, cfg.out_json, cfg.out_log)]
        if source.resolve() in destinations or Path(cfg.weights).resolve() in destinations:
            raise ValueError("Output tidak boleh menimpa video atau bobot input")
        if len(set(destinations)) != len(destinations):
            raise ValueError("File output harus berbeda")
    os.makedirs(cfg.out_dir, exist_ok=True)
    print(f"[INFO] device = {cfg.device}")
    model = YOLO(cfg.weights)
    extractor = FingerprintExtractor(cfg)
    registry = PassportRegistry(cfg)
    if is_photo:
        return run_photos(cfg, paths, model, extractor, registry, reference)
    return run_video(cfg, model, extractor, registry, reference)


def run_video(cfg, model, extractor, registry, reference=None):
    started = time.perf_counter()
    stats = Counter()
    tracks = defaultdict(lambda: (np.zeros(515, dtype=np.float64), 0))
    pending_observations = []
    ripeness_log = []
    ripeness_predictor = None
    if cfg.ripeness_weights:
        from ripeness import RipenessPredictor
        ripeness_predictor = RipenessPredictor(cfg.ripeness_weights,cfg)
    if cfg.retain_untracked:
        if reference is None:
            raise ValueError("retain_untracked memerlukan referensi passport")
        from retained_tracking import RetainedByteTrack
        retained_tracker = RetainedByteTrack(cfg)
    track_to_passport = {}                      # track_id -> index paspor

    cap = cv2.VideoCapture(cfg.source)
    if not cap.isOpened():
        raise FileNotFoundError(f"Video tidak bisa dibuka: {cfg.source}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    writer = cv2.VideoWriter(cfg.out_video, cv2.VideoWriter_fourcc(*"mp4v"), fps, VIDEO_SIZE)

    if not writer.isOpened():
        cap.release()
        raise RuntimeError(f"Video output tidak bisa ditulis: {cfg.out_video}")

    log = {"frame": [], "track_id": [], "grade": [], "passport": [],
           "score": [], "vec": [], "raw": []}
    frame_idx = 0
    display_frames = []
    video_renderer = CalloutRenderer() if cfg.video_hud_layout == "overlay" else render_video_dashboard

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            stats["frames_decoded"] += 1
            clean_frame = frame.copy()  # ekstraksi tidak boleh membaca overlay HUD
            hud_entries = []
            if cfg.device == "cpu" and cfg.cpu_threads is not None:
                torch.set_num_threads(cfg.cpu_threads)
            pending = []
            if cfg.retain_untracked:
                res, pending, raw_count = retained_tracker.step(model, clean_frame, cfg)
                stats["raw_detected_boxes"] += raw_count
            else:
                res = model.track(clean_frame, persist=True, tracker=cfg.tracker, conf=cfg.conf,
                                  iou=cfg.iou, device=cfg.device, verbose=False)[0]
            boxes = res.boxes
            confirmed_targets = []
            if boxes is not None and len(boxes) and boxes.id is not None:
                confirmed_targets = (res.feature_xyxy.tolist() if cfg.feature_roi_source == "detector" else boxes.xyxy.cpu().tolist())
            maturity = ripeness_predictor.predict(clean_frame, confirmed_targets + [d["xyxy"] for d in pending]) if ripeness_predictor else []
            if boxes is not None:
                stats["detected_boxes"] += len(boxes)
                if len(boxes) and boxes.id is None:
                    stats["boxes_without_track_id"] += len(boxes)
            if boxes is not None and len(boxes) and boxes.id is not None:
                xyxy = boxes.xyxy.cpu().numpy()
                clses = boxes.cls.int().cpu().tolist()
                ids = boxes.id.int().cpu().tolist()

                feature_boxes = res.feature_xyxy if cfg.feature_roi_source == "detector" else xyxy
                for detection_pos, (box, c, tid) in enumerate(zip(feature_boxes, clses, ids)):
                    if reference is not None:
                        total_vec, count = tracks[tid]
                    outer = filter_and_inset(box, W, H, cfg)
                    if outer is None:
                        stats["geometry_rejected"] += 1
                        continue
                    core = core_roi(outer, cfg.core_margin)
                    feat = extractor.extract(clean_frame, outer, core)
                    if feat is None:
                        stats["feature_rejected"] += 1
                        continue
                    raw, vec, (ar, d, g) = feat
                    stats["features_extracted"] += 1
                    if reference is not None:
                        tracks[tid] = (total_vec + vec, count + 1)
                    model_grade = str(res.names[c]).strip().upper()
                    grade = cfg.grade_aliases.get(model_grade, "UNKNOWN")
                    if ripeness_predictor:
                        prediction = maturity[detection_pos]
                        grade = prediction["grade"] or "UNKNOWN"
                        if prediction["grade"]: stats["ripeness_predicted_observations"] += 1
                        if frame_idx % cfg.log_every == 0:
                            ripeness_log.append(dict(frame=frame_idx,track_id=tid,**prediction))

                    if reference is not None:
                        ref_ids, ref_vectors = reference
                        scores = ref_vectors @ vec
                        best = int(np.argmax(scores))
                        score = float(np.clip(scores[best], -1, 1))
                        accepted = score >= cfg.match_threshold
                        pid = ref_ids[best] if accepted else "UNKNOWN"
                        accent = GREEN if accepted else GOLD
                    else:
                        if tid in track_to_passport:               # track sudah terkunci
                            idx = track_to_passport[tid]
                            score = registry.similarity(idx, vec)
                            registry.update(idx, grade, frame_idx)
                            accent = GREEN
                        else:                                      # track baru -> Virtual RFID matching
                            idx, score = registry.match(vec)
                            if idx is not None and score >= cfg.match_threshold:
                                registry.update(idx, grade, frame_idx)      # VERIFIED
                                accent = GREEN
                            else:
                                idx = registry.register(vec, grade, (ar, d, g), frame_idx)
                                accent = GOLD                                # paspor baru
                            track_to_passport[tid] = idx

                        pid = registry.pid(idx)
                    stats["unknown_observations" if pid == "UNKNOWN" else "candidate_observations"] += 1
                    hud_entries.append(dict(outer=list(outer),track_id=tid,passport=pid,grade=grade,
                                            score=score,metrics=[ar,d,g],verified=False))

                    if frame_idx % cfg.log_every == 0:
                        log["frame"].append(frame_idx)
                        log["track_id"].append(tid)
                        log["grade"].append(grade)
                        log["passport"].append(pid)
                        log["score"].append(score)
                        log["vec"].append(vec)
                        log["raw"].append(raw)

            for pending_pos, detection in enumerate(pending):
                stats["unconfirmed_raw_boxes"] += 1
                outer = filter_and_inset(detection["xyxy"], W, H, cfg)
                if outer is None:
                    stats["unconfirmed_geometry_rejected"] += 1
                    continue
                core = core_roi(outer, cfg.core_margin)
                feature = extractor.extract(clean_frame, outer, core)
                if feature is None:
                    stats["unconfirmed_feature_rejected"] += 1
                    continue
                raw, vec, metrics = feature
                ref_ids, ref_vectors = reference
                similarities = ref_vectors @ vec
                best = int(np.argmax(similarities))
                score = float(np.clip(similarities[best], -1, 1))
                candidate = ref_ids[best] if score >= cfg.match_threshold else None
                grade_name = str(res.names[detection["class_id"]]).strip().upper()
                grade = cfg.grade_aliases.get(grade_name, "UNKNOWN")
                if ripeness_predictor:
                    prediction = maturity[len(confirmed_targets)+pending_pos]
                    grade = prediction["grade"] or "UNKNOWN"
                    if frame_idx % cfg.log_every == 0:
                        ripeness_log.append(dict(frame=frame_idx,track_id=None,detection_index=detection["detection_index"],**prediction))
                stats["unconfirmed_features"] += 1
                hud_entries.append(dict(outer=list(outer),track_id=None,detection_index=detection["detection_index"],
                                        passport=candidate or "UNKNOWN",grade=grade,score=score,
                                        metrics=list(metrics),verified=False))
                if frame_idx % cfg.log_every == 0:
                    pending_observations.append({
                        "frame": frame_idx, "detection_index": detection["detection_index"],
                        "track_id": None, "status": "PENDING_TRACK",
                        "feature_schema_version": feature_schema_version(cfg),
                        "candidate_local_id": candidate, "best_reference_local_id": ref_ids[best],
                        "similarity_score": score, "verified": False, "ripeness": grade,
                        "detector_confidence": detection["confidence"],
                        "outer_roi_xyxy_px": outer, "match_vector": vec.tolist(),
                    })
            display_frames.append(dict(frame=frame_idx,entries=hud_entries))
            writer.write(video_renderer(clean_frame,hud_entries,frame_idx,fps,total))
            frame_idx += 1
            if frame_idx % 50 == 0:
                print(f"[INFO] frame {frame_idx}/{total}  paspor={len(registry.passports)}")
    finally:
        cap.release()
        writer.release()

    if frame_idx == 0:
        raise ValueError("Video tidak menghasilkan frame yang bisa dibaca")
    if total > 0 and frame_idx != total:
        raise RuntimeError(f"Video tidak lengkap: {frame_idx}/{total} frame")
    registry.export_json(cfg.out_json)
    np.savez_compressed(
        cfg.out_log,
        feature_schema_version=np.array(feature_schema_version(cfg)),
        frame=np.array(log["frame"], dtype=np.int64),
        track_id=np.array(log["track_id"], dtype=np.int64),
        grade=np.array(log["grade"], dtype=str),
        passport=np.array(log["passport"], dtype=str),
        score=np.array(log["score"], dtype=np.float32),
        vec=np.stack(log["vec"]) if log["vec"] else np.empty((0, 515), dtype=np.float32),
        raw=np.stack(log["raw"]) if log["raw"] else np.empty((0, 515), dtype=np.float32),
    )
    if reference is not None:
        matches = Path(cfg.out_dir) / "video_photo_matches.json"
        export_track_matches(matches, cfg, reference, tracks)
        print(f"[DONE] pencocokan foto: {matches}")
    if cfg.retain_untracked:
        with open(Path(cfg.out_dir)/"untracked_observations.json", "w", encoding="utf-8") as f:
            json.dump(pending_observations, f, indent=2, allow_nan=False)
    with open(Path(cfg.out_dir)/"display_observations.json", "w", encoding="utf-8") as f:
        json.dump(dict(schema_version=1,source_video=Path(cfg.source).name,
            source_sha256=hashlib.sha256(Path(cfg.source).read_bytes()).hexdigest(),
            source_width=W,source_height=H,fps=fps,output_size=VIDEO_SIZE,
            frames=display_frames),f,allow_nan=False)
    with open(Path(cfg.out_dir)/"ripeness_observations.json", "w", encoding="utf-8") as f:
        json.dump(dict(weights=cfg.ripeness_weights,association_iou=.5,verified=False,observations=ripeness_log),f,indent=2,allow_nan=False)
    stats["unconfirmed_logged_samples"] = len(pending_observations)
    stats["logged_samples"] = len(log["frame"])
    summary = dict(stats)
    summary.update(processing_seconds=time.perf_counter()-started,
                   input_fps=fps, expected_frames=total,
                   match_threshold=cfg.match_threshold,
                   reference_matching=reference is not None,
                   cpu_threads_requested=cfg.cpu_threads,
                   torch_threads_at_end=torch.get_num_threads(),
                   accuracy_verified=False)
    with open(Path(cfg.out_dir)/"processing_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, allow_nan=False)
    if not log["frame"]:
        print("[WARN] Tidak ada fingerprint tersimpan; evaluasi biometrik belum bisa dilakukan.")
    print(f"[DONE] video  : {cfg.out_video}")
    print(f"[DONE] json   : {cfg.out_json}  ({len(registry.passports)} paspor)")
    print(f"[DONE] vektor : {cfg.out_log}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--feature-preprocessing", choices=["legacy_resize224","resnet_default"], default="legacy_resize224")
    ap.add_argument("--feature-roi-source", choices=["tracker","detector"], default="tracker")
    ap.add_argument("--tracker", default="bytetrack.yaml")
    ap.add_argument("--hud-layout",choices=["overlay","sidebar"],default="overlay")
    ap.add_argument("--ripeness-weights")
    ap.add_argument("--weights")
    ap.add_argument("--source", help="File video, satu foto, atau folder foto")
    ap.add_argument("--out-dir", help="Folder output")
    ap.add_argument("--photo-reference", help="JSON passport referensi untuk pencocokan foto atau video")
    ap.add_argument("--cpu-threads", type=int, help="Jumlah threads CPU, opsional")
    ap.add_argument("--retain-untracked", action="store_true", help="Catat deteksi video belum dikonfirmasi ByteTrack")
    ap.add_argument("--threshold", type=float)
    ap.add_argument("--conf", type=float)
    ap.add_argument("--iou", type=float)
    ap.add_argument("--block", help="origin block, mis. BLOK-A1")
    a = ap.parse_args()

    cfg = Config(photo_reference=a.photo_reference, retain_untracked=a.retain_untracked, cpu_threads=a.cpu_threads)
    cfg.feature_preprocessing=a.feature_preprocessing
    cfg.feature_roi_source=a.feature_roi_source
    cfg.tracker=a.tracker
    cfg.video_hud_layout=a.hud_layout
    cfg.ripeness_weights=a.ripeness_weights
    if a.weights: cfg.weights = a.weights
    if a.source: cfg.source = a.source
    if a.out_dir:
        cfg.out_dir = a.out_dir
        for attr in ("out_video", "out_json", "out_log"):
            setattr(cfg, attr, str(Path(a.out_dir) / Path(getattr(cfg, attr)).name))
    if a.threshold is not None: cfg.match_threshold = a.threshold
    if a.conf is not None: cfg.conf = a.conf
    if a.iou is not None: cfg.iou = a.iou
    if a.block: cfg.origin_block = a.block
    run(cfg)
