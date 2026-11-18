"""Deteksi dan fingerprint untuk foto independen."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import cv2

from fingerprint import FEATURE_SCHEMA_VERSION
from geometry import core_roi, filter_and_inset
from hud import CYAN, FONT, GOLD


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


def photo_observations(cfg, image, model, extractor, registry, run_id, image_idx):
    height, width = image.shape[:2]
    result = model.predict(image, conf=cfg.conf, iou=cfg.iou,
                           device=cfg.device, verbose=False)[0]
    boxes = result.boxes
    if boxes is None or not len(boxes):
        return []

    observations = []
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
        observations.append({
            "observation_id": f"{run_id}:{image_idx}:{det_idx}",
            "provisional_identity_id": f"{run_id}:{registry.pid(idx)}",
            "bio_uid": None,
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
    return observations


def write_annotated_photo(path, image, observations):
    canvas = image.copy()
    for observation in observations:
        x1, y1, x2, y2 = (round(v) for v in observation["detection_xyxy_px"])
        outer = observation["outer_roi_xyxy_px"]
        core = observation["core_roi_xyxy_px"]
        cv2.rectangle(canvas, (x1, y1), (x2, y2), GOLD, 2)
        cv2.rectangle(canvas, outer[:2], outer[2:], GOLD, 1)
        cv2.rectangle(canvas, core[:2], core[2:], CYAN, 1)
        label = f'{observation["grade"]} {observation["detector_confidence"]:.2f}'
        cv2.putText(canvas, label, (max(0, x1), max(12, y1 - 4)),
                    FONT, 0.45, GOLD, 1, cv2.LINE_AA)
    if not cv2.imwrite(str(path), canvas):
        raise OSError(f"Gambar anotasi tidak bisa ditulis: {path.name}")


def run_photos(cfg, paths, model, extractor, registry):
    run_id = str(uuid4())
    report = {
        "schema_version": 1,
        "feature_schema_version": FEATURE_SCHEMA_VERSION,
        "run_id": run_id,
        "model_weights": Path(cfg.weights).name,
        "origin_block": cfg.origin_block,
        "match_threshold": cfg.match_threshold,
        "images": [],
    }
    output = Path(cfg.out_dir) / "photo_observations.json"
    render_dir = Path("photo_renders") / run_id
    readable = 0
    with TemporaryDirectory(dir=output.parent) as tmp:
        staging = Path(tmp)
        renders = staging / "renders"
        renders.mkdir()
        for image_idx, path in enumerate(paths):
            image = cv2.imread(str(path))
            record = {"source": path.name, "annotated_image": None, "observations": []}
            report["images"].append(record)
            if image is None:
                record["status"] = "decode_error"
                print(f"[WARN] Foto tidak bisa dibaca: {path}")
                continue
            readable += 1
            height, width = image.shape[:2]
            observations = photo_observations(cfg, image, model, extractor, registry,
                                             run_id, image_idx)
            filename = f"{image_idx:06d}.png"
            write_annotated_photo(renders / filename, image, observations)
            record.update(status="processed", width_px=width, height_px=height,
                          annotated_image=(render_dir / filename).as_posix(),
                          observations=observations)

        if not readable:
            raise ValueError("Tidak ada foto input yang bisa dibaca")
        staged = staging / output.name
        with staged.open("w", encoding="utf-8") as file:
            json.dump(report, file, indent=2, ensure_ascii=False, allow_nan=False)
        destination = output.parent / render_dir
        destination.parent.mkdir(exist_ok=True)
        renders.rename(destination)
        staged.replace(output)
    print(f"[DONE] gambar anotasi: {destination}")
    print(f"[DONE] observasi foto: {output}")
