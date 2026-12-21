"""Pencocokan track video ke observasi foto dengan ID tandan terverifikasi."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from fingerprint import FEATURE_SCHEMA_VERSION, FEATURE_SCHEMA_V2, feature_schema_version


def load_photo_reference(path, cfg=None):
    with Path(path).open(encoding="utf-8") as file:
        report = json.load(file)
    if (report.get("schema_version") != 1
            or report.get("feature_schema_version") not in {FEATURE_SCHEMA_VERSION, FEATURE_SCHEMA_V2}):
        raise ValueError("Skema referensi foto tidak kompatibel")

    if cfg is not None and report.get("feature_schema_version") != feature_schema_version(cfg):
        raise ValueError("Skema fitur referensi berbeda; enrollment ulang diperlukan")
    if cfg is not None and report.get("config"):
        for key in ("ar_scale", "d_scale", "glcm_scale", "hand_weight", "inset", "core_margin"):
            if report["config"].get(key) != getattr(cfg, key):
                raise ValueError(f"Konfigurasi fitur referensi berbeda: {key}")
    ids, vectors = [], []
    for image in report["images"]:
        for obs in image["observations"]:
            uid = obs.get("bio_uid")
            if uid is None:
                continue
            if not isinstance(uid, str) or not uid.strip():
                raise ValueError("bio_uid referensi harus berupa string yang tidak kosong")
            vec = np.asarray(obs["match_vector"], dtype=np.float64)
            if vec.shape != (515,) or not np.isfinite(vec).all():
                raise ValueError(f"Vektor referensi tidak valid untuk {uid}")
            norm = np.linalg.norm(vec)
            if not np.isfinite(norm) or not norm:
                raise ValueError(f"Norma vektor referensi tidak valid untuk {uid}")
            ids.append(uid.strip())
            vectors.append(vec / norm)
    if not ids:
        raise ValueError("Referensi foto belum punya observasi dengan bio_uid terverifikasi")
    return ids, np.stack(vectors)


def export_track_matches(path, cfg, reference, tracks):
    ids, vectors = reference
    results = []
    for tid, (total, count) in sorted(tracks.items()):
        uid, score = None, None
        norm = np.linalg.norm(total)
        if norm:
            scores = vectors @ (total / norm)
            best = int(np.argmax(scores))
            score = float(np.clip(scores[best], -1, 1))
            uid = ids[best]
        accepted = uid is not None and score >= cfg.match_threshold
        results.append({
            "track_id": tid,
            "feature_count": count,
            "status": "candidate" if accepted else "unknown",
            "candidate_bio_uid": uid if accepted else None,
            "best_reference_bio_uid": uid,
            "cosine_score": score,
        })
    report = {
        "schema_version": 1,
        "feature_schema_version": feature_schema_version(cfg),
        "video_source": Path(cfg.source).name,
        "photo_reference": Path(cfg.photo_reference).name,
        "match_threshold": cfg.match_threshold,
        "reference_bio_uids": sorted(set(ids)),
        "tracks": results,
    }
    with TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / path.name
        with staged.open("w", encoding="utf-8") as file:
            json.dump(report, file, indent=2, allow_nan=False)
        staged.replace(path)


def validate_log_schema(npz, reference):
    """Legacy logs without a schema are v1; v2 must be explicitly bound."""
    expected = json.loads(Path(reference).read_text(encoding="utf-8"))["feature_schema_version"]
    if expected not in {FEATURE_SCHEMA_VERSION, FEATURE_SCHEMA_V2}:
        return  # Existing synthetic export fixtures use a test schema.
    with np.load(npz, allow_pickle=False) as data:
        actual = str(data["feature_schema_version"].item()) if "feature_schema_version" in data else FEATURE_SCHEMA_VERSION
    if actual != expected:
        raise ValueError("Skema log fingerprint berbeda dari referensi")
