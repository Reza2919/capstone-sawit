"""Pipeline utama: YOLO26 + ByteTrack + filter + fingerprint + Virtual RFID.

Pakai:
    python main.py --weights best.pt --source video.mp4
"""
import argparse
import os
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

from config import Config
from fingerprint import FingerprintExtractor
from geometry import core_roi, filter_and_inset
from hud import GOLD, GREEN, draw_hud
from photo_reference import export_track_matches, load_photo_reference
from photos import PHOTO_EXTENSIONS, photo_paths, run_photos
from registry import PassportRegistry


def run(cfg: Config):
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
        if is_photo:
            raise ValueError("--photo-reference hanya untuk input video")
        reference_path = Path(cfg.photo_reference).resolve()
        match_path = Path(cfg.out_dir) / "video_photo_matches.json"
        outputs = (match_path, cfg.out_video, cfg.out_json, cfg.out_log)
        if reference_path in {Path(path).resolve() for path in outputs}:
            raise ValueError("Referensi foto harus berbeda dari file output video")
        reference = load_photo_reference(reference_path)

    os.makedirs(cfg.out_dir, exist_ok=True)
    print(f"[INFO] device = {cfg.device}")
    model = YOLO(cfg.weights)
    extractor = FingerprintExtractor(cfg)
    registry = PassportRegistry(cfg)
    if is_photo:
        return run_photos(cfg, paths, model, extractor, registry)
    return run_video(cfg, model, extractor, registry, reference)


def run_video(cfg, model, extractor, registry, reference=None):
    tracks = defaultdict(lambda: (np.zeros(515, dtype=np.float64), 0))
    track_to_passport = {}                      # track_id -> index paspor

    cap = cv2.VideoCapture(cfg.source)
    if not cap.isOpened():
        raise FileNotFoundError(f"Video tidak bisa dibuka: {cfg.source}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    writer = cv2.VideoWriter(cfg.out_video, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))

    if not writer.isOpened():
        cap.release()
        raise RuntimeError(f"Video output tidak bisa ditulis: {cfg.out_video}")

    log = {"frame": [], "track_id": [], "grade": [], "passport": [],
           "score": [], "vec": [], "raw": []}
    frame_idx = 0

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            clean_frame = frame.copy()  # ekstraksi tidak boleh membaca overlay HUD
            res = model.track(clean_frame, persist=True, tracker=cfg.tracker, conf=cfg.conf,
                              iou=cfg.iou, device=cfg.device, verbose=False)[0]
            boxes = res.boxes
            if boxes is not None and len(boxes) and boxes.id is not None:
                xyxy = boxes.xyxy.cpu().numpy()
                clses = boxes.cls.int().cpu().tolist()
                ids = boxes.id.int().cpu().tolist()

                for box, c, tid in zip(xyxy, clses, ids):
                    if reference is not None:
                        total_vec, count = tracks[tid]
                    outer = filter_and_inset(box, W, H, cfg)
                    if outer is None:
                        continue
                    core = core_roi(outer, cfg.core_margin)
                    feat = extractor.extract(clean_frame, outer, core)
                    if feat is None:
                        continue
                    raw, vec, (ar, d, g) = feat
                    if reference is not None:
                        tracks[tid] = (total_vec + vec, count + 1)
                    model_grade = str(res.names[c]).strip().upper()
                    grade = cfg.grade_aliases.get(model_grade, model_grade)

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
                    draw_hud(frame, outer, core, [
                        f"PASSPORT: {pid}  |  [TRK #{tid}]",
                        f"GRADE: {grade}  |  MATCH: {score * 100:.1f}%",
                        f"AR: {ar:.2f}  |  D_fruit: {d:.1f}  |  GLCM: {g:.1f}",
                    ], accent)

                    if frame_idx % cfg.log_every == 0:
                        log["frame"].append(frame_idx)
                        log["track_id"].append(tid)
                        log["grade"].append(grade)
                        log["passport"].append(pid)
                        log["score"].append(score)
                        log["vec"].append(vec)
                        log["raw"].append(raw)

            writer.write(frame)
            frame_idx += 1
            if frame_idx % 50 == 0:
                print(f"[INFO] frame {frame_idx}/{total}  paspor={len(registry.passports)}")
    finally:
        cap.release()
        writer.release()

    registry.export_json(cfg.out_json)
    np.savez_compressed(
        cfg.out_log,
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
    if not log["frame"]:
        print("[WARN] Tidak ada fingerprint tersimpan; evaluasi biometrik belum bisa dilakukan.")
    print(f"[DONE] video  : {cfg.out_video}")
    print(f"[DONE] json   : {cfg.out_json}  ({len(registry.passports)} paspor)")
    print(f"[DONE] vektor : {cfg.out_log}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights")
    ap.add_argument("--source", help="File video, satu foto, atau folder foto")
    ap.add_argument("--out-dir", help="Folder output")
    ap.add_argument("--photo-reference", help="JSON referensi foto berlabel bio_uid")
    ap.add_argument("--threshold", type=float)
    ap.add_argument("--conf", type=float)
    ap.add_argument("--iou", type=float)
    ap.add_argument("--block", help="origin block, mis. BLOK-A1")
    a = ap.parse_args()

    cfg = Config(photo_reference=a.photo_reference)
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
