"""Daftarkan foto crop satu tandan per file ke referensi passport digital permanen.

Nama file adalah ID yang dikonfirmasi pengguna. Mode ini tidak menjalankan
YOLO; batas foto merupakan ROI manual, bukan hasil deteksi terverifikasi.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path

import cv2

from config import Config
from fingerprint import FEATURE_SCHEMA_VERSION, FEATURE_SCHEMA_V2, feature_schema_version, FingerprintExtractor
from geometry import core_roi
from photos import photo_paths


def enroll(source, output, cfg, identities=None, model=None):
    cfg.validate()
    paths = photo_paths(Path(source))
    if identities is not None and set(identities) != {p.name for p in paths}:
        raise ValueError("Pemetaan identities harus mencakup tepat semua nama foto")
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"Referensi sudah ada, tidak ditimpa: {output}")
    ids = [(identities or {}).get(p.name, p.stem).strip() for p in paths]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("Nama foto harus unik dan tidak kosong (satu nama = satu passport digital)")
    extractor = FingerprintExtractor(cfg)
    report = {"schema_version": 1, "feature_schema_version": feature_schema_version(cfg),
              "enrollment_mode": "user_confirmed_single_bunch_crop",
              "config": asdict(cfg), "images": []}
    for path, uid in zip(paths, ids):
        frame = cv2.imread(str(path))
        if frame is None:
            raise ValueError(f"Foto tidak terbaca: {path}")
        h, w = frame.shape[:2]
        if min(h, w) < 16:
            raise ValueError(f"Foto terlalu kecil: {path}")
        # Margin sama dengan default inset pipeline, tanpa filter luas detektor.
        dx, dy = int(w * cfg.inset), int(h * cfg.inset)
        outer = (dx, dy, w-dx, h-dy)
        core = core_roi(outer, cfg.core_margin)
        features = extractor.extract(frame, outer, core)
        if features is None:
            raise ValueError(f"Fingerprint gagal: {path}")
        raw, vec, _ = features
        import numpy as np
        if vec.shape != (515,) or not np.isfinite(vec).all() or np.linalg.norm(vec) == 0:
            raise ValueError(f"Fingerprint tidak valid: {path}")
        grade, confidence, model_class = None, None, None
        if model is not None:
            result = model.predict(frame, conf=cfg.conf, iou=cfg.iou,
                                   device=cfg.device, verbose=False)[0]
            # Crop diasumsikan satu tandan oleh pengguna. Deteksi ambigu tidak dipaksa.
            if result.boxes is not None and len(result.boxes) == 1:
                model_class = str(result.names[int(result.boxes.cls[0])])
                grade = cfg.grade_aliases.get(model_class.strip().upper())
                confidence = float(result.boxes.conf[0])

        report["images"].append({"source": path.name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "width_px": w, "height_px": h,
            "observations": [{"bio_uid": uid, "grade": grade,
                "ripeness_info": {"verified": False, "confidence": confidence,
                    "model_class": model_class, "source": "model_prediction" if grade else "unavailable"},
                "identity_source": "user_confirmed_filename",
                "roi_source": "manual_photo_crop", "outer_roi_xyxy_px": outer,
                "core_roi_xyxy_px": core, "physical_roi_cm": None,
                "raw_features": raw.tolist(), "match_vector": vec.tolist()}]})
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, allow_nan=False)
    print(f"[DONE] {len(ids)} passport digital: {ids}; referensi: {output}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", required=True)
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    enroll(a.source, a.output, Config())
