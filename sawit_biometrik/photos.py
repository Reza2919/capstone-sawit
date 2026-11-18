"""Deteksi dan fingerprint untuk foto independen."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import cv2

from geometry import core_roi, filter_and_inset


PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def photo_paths(source):
    if source.is_dir():
        paths = sorted(p for p in source.iterdir()
                       if p.is_file() and p.suffix.lower() in PHOTO_EXTENSIONS)
        if not paths:
            raise ValueError(f"Folder tidak berisi foto yang didukung: {source}")
        return paths
    if not source.is_file():
        raise FileNotFoundError(f"Foto input tidak ditemukan: {source.absolute()}")
    return [source]


def run_photos(cfg, paths, model, extractor, registry):
    run_id = str(uuid4())
    report = {
        "schema_version": 1,
        "feature_schema_version": "tbs-resnet18-hybrid-v1",
        "run_id": run_id,
        "model_weights": Path(cfg.weights).name,
        "origin_block": cfg.origin_block,
        "match_threshold": cfg.match_threshold,
        "images": [],
    }
    readable = 0
    for image_idx, path in enumerate(paths):
        image = cv2.imread(str(path))
        record = {"source": path.name, "observations": []}
        report["images"].append(record)
        if image is None:
            record["status"] = "decode_error"
            print(f"[WARN] Foto tidak bisa dibaca: {path}")
            continue
        readable += 1
        height, width = image.shape[:2]
        record.update(status="processed", width_px=width, height_px=height)
        result = model.predict(image, conf=cfg.conf, iou=cfg.iou,
                               device=cfg.device, verbose=False)[0]
        boxes = result.boxes
        if boxes is None or not len(boxes):
            continue

        used = set()
        for det_idx, (box, cls, conf) in enumerate(zip(
                boxes.xyxy.cpu().numpy(), boxes.cls.int().cpu().tolist(),
                boxes.conf.cpu().tolist())):
            outer = filter_and_inset(box, width, height, cfg)
            if outer is None:
                continue
            core = core_roi(outer, cfg.core_margin)
            features = extractor.extract(image, outer, core)
            if features is None:
                continue
            raw, vec, metrics = features
            model_grade = str(result.names[cls]).strip().upper()
            grade = cfg.grade_aliases.get(model_grade, model_grade)

            idx, score = registry.match(vec, excluded=used)
            matched = idx is not None and score >= cfg.match_threshold
            if matched:
                registry.update(idx, grade, image_idx)
            else:
                idx = registry.register(vec, grade, metrics, image_idx)
            used.add(idx)
            record["observations"].append({
                "observation_id": f"{run_id}:{image_idx}:{det_idx}",
                "provisional_identity_id": f"{run_id}:{registry.pid(idx)}",
                "identity_assignment": "matched" if matched else "new",
                "match_score": score if matched else None,
                "grade": grade,
                "detector_confidence": conf,
                "detection_xyxy_px": box.tolist(),
                "outer_roi_xyxy_px": outer,
                "core_roi_xyxy_px": core,
                "physical_roi_cm": None,
                "measured_range_m": None,
                "measured_location": None,
                "raw_features": raw.tolist(),
                "match_vector": vec.tolist(),
            })

    if not readable:
        raise ValueError("Tidak ada foto input yang bisa dibaca")
    output = Path(cfg.out_dir) / "photo_observations.json"
    with TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / output.name
        with staged.open("w", encoding="utf-8") as file:
            json.dump(report, file, indent=2, ensure_ascii=False, allow_nan=False)
        staged.replace(output)
    print(f"[DONE] observasi foto: {output}")
