"""Pipeline utama: YOLO26 + ByteTrack + filter + fingerprint + Virtual RFID.

Pakai:
    python main.py --weights best.pt --source video.mp4
"""
import argparse
import os

import cv2
import numpy as np
from ultralytics import YOLO

from config import Config
from fingerprint import FingerprintExtractor
from geometry import core_roi, filter_and_inset
from hud import GOLD, GREEN, draw_hud
from registry import PassportRegistry


def run(cfg: Config):
    # Jangan biarkan Ultralytics mengunduh model pengganti saat bobot custom hilang.
    for label, path in (("Bobot model", cfg.weights), ("Video input", cfg.source)):
        if not os.path.isfile(path):
            raise FileNotFoundError(f"{label} tidak ditemukan: {os.path.abspath(path)}")
    if cfg.log_every < 1:
        raise ValueError("log_every harus >= 1")
    os.makedirs(cfg.out_dir, exist_ok=True)
    print(f"[INFO] device = {cfg.device}")

    model = YOLO(cfg.weights)
    extractor = FingerprintExtractor(cfg)
    registry = PassportRegistry(cfg)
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
                    outer = filter_and_inset(box, W, H, cfg)
                    if outer is None:
                        continue
                    core = core_roi(outer, cfg.core_margin)
                    feat = extractor.extract(clean_frame, outer, core)
                    if feat is None:
                        continue
                    raw, vec, (ar, d, g) = feat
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
    if not log["frame"]:
        print("[WARN] Tidak ada fingerprint tersimpan; evaluasi biometrik belum bisa dilakukan.")
    print(f"[DONE] video  : {cfg.out_video}")
    print(f"[DONE] json   : {cfg.out_json}  ({len(registry.passports)} paspor)")
    print(f"[DONE] vektor : {cfg.out_log}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights")
    ap.add_argument("--source")
    ap.add_argument("--threshold", type=float)
    ap.add_argument("--conf", type=float)
    ap.add_argument("--iou", type=float)
    ap.add_argument("--block", help="origin block, mis. BLOK-A1")
    a = ap.parse_args()

    cfg = Config()
    if a.weights: cfg.weights = a.weights
    if a.source: cfg.source = a.source
    if a.threshold is not None: cfg.match_threshold = a.threshold
    if a.conf is not None: cfg.conf = a.conf
    if a.iou is not None: cfg.iou = a.iou
    if a.block: cfg.origin_block = a.block
    run(cfg)
