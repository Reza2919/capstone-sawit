"""
Layanan Terpadu Scan Verifikasi Pabrik & Pencatatan (OpenCV RootSIFT + RANSAC)
Menggabungkan engine Rombon07/scanning_sawit langsung dengan data pohon & TBS nyata dari Rafael/Haqi.
"""

from __future__ import annotations

import base64
import json
import os
import re
import sys
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from engine.sift_reid import (
    analyze_webcam_frame,
    decode_to_bgr,
    extract_photo_features,
    verify_scan_against_candidates,
)
from engine.visualizer_v2 import (
    render_match_pair_canvas,
    render_sift_keypoints_preview,
    render_uniqueness_heatmap,
)

UPLOADS_DIR = os.path.join(BACKEND_DIR, "uploads")
MILL_SCANS_DIR = os.path.join(UPLOADS_DIR, "mill_scans")
FEATURES_CACHE_PATH = os.path.join(BACKEND_DIR, "sift_features_cache.json")
HISTORY_PATH = os.path.join(BACKEND_DIR, "mill_scans_history.json")

os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(MILL_SCANS_DIR, exist_ok=True)

DEFAULT_SETTINGS: Dict[str, Any] = {
    "ambang_terverifikasi": 65.0,
    "ambang_cek_manual": 42.0,
    "min_inliers_terverifikasi": 9,
    "min_inliers_manual": 5,
    "bobot_kunjungan_terakhir": 1.0,
    "bobot_kunjungan_sebelumnya": 0.82,
    "min_sharpness_webcam": 28.0,
}

_WEBCAM_SESSIONS: Dict[str, np.ndarray] = {}
_FEATURES_CACHE: Dict[str, Dict[str, Any]] = {}
_CACHE_LOADED = False


def _load_features_cache() -> None:
    global _CACHE_LOADED, _FEATURES_CACHE
    if _CACHE_LOADED:
        return
    _CACHE_LOADED = True
    if os.path.isfile(FEATURES_CACHE_PATH):
        try:
            with open(FEATURES_CACHE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    _FEATURES_CACHE = data
        except Exception:
            _FEATURES_CACHE = {}


def _save_features_cache() -> None:
    try:
        with open(FEATURES_CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(_FEATURES_CACHE, f)
    except Exception:
        pass


def decode_data_uri(data_uri: str) -> bytes:
    s = data_uri.strip()
    if "," in s and s.startswith("data:"):
        _, s = s.split(",", 1)
    return base64.b64decode(s)


def get_cached_photo_features(abs_path: str) -> Optional[Dict[str, Any]]:
    _load_features_cache()
    if not os.path.isfile(abs_path):
        return None
    mtime = round(os.path.getmtime(abs_path), 2)
    fname = os.path.basename(abs_path)
    cached = _FEATURES_CACHE.get(fname)
    if cached and cached.get("mtime") == mtime and cached.get("features"):
        return cached["features"]

    try:
        feat = extract_photo_features(abs_path)
        _FEATURES_CACHE[fname] = {"mtime": mtime, "features": feat}
        return feat
    except Exception:
        return None


def _resolve_local_upload_file(bio_uid: str, image_url: Optional[str]) -> Optional[str]:
    if image_url and isinstance(image_url, str) and image_url.startswith("/uploads/"):
        rel = image_url[len("/uploads/"):].lstrip("/\\")
        cand = os.path.join(UPLOADS_DIR, rel)
        if os.path.isfile(cand):
            return cand

    safe_uid = "".join(c for c in str(bio_uid) if c.isalnum() or c in "-_")
    if not safe_uid:
        return None
    for ext in ("jpg", "png", "webp", "jpeg"):
        cand = os.path.join(UPLOADS_DIR, f"{safe_uid}.{ext}")
        if os.path.isfile(cand):
            return cand
    return None


def build_candidates_from_records(tbs_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Mengubah daftar data sawit nyata (dari Rafael / database kebun) yang memiliki foto
    menjadi daftar kandidat acuan SIFT tanpa data dummy.
    """
    _load_features_cache()
    cache_dirty = False
    before_len = len(_FEATURES_CACHE)

    by_uid: Dict[str, Dict[str, Any]] = {}
    for rec in tbs_records:
        if not rec or not rec.get("bio_uid"):
            continue
        uid = str(rec["bio_uid"])
        if uid not in by_uid:
            by_uid[uid] = dict(rec)
        else:
            if not by_uid[uid].get("image_url") and rec.get("image_url"):
                by_uid[uid]["image_url"] = rec["image_url"]

    candidates: List[Dict[str, Any]] = []
    for idx, (uid, rec) in enumerate(by_uid.items(), start=1):
        photos_list: List[Dict[str, Any]] = []

        # Cek multi-side photos jika ada (mis. hasil registrasi demo webcam)
        extra_photos = rec.get("extra_photos") or []
        if isinstance(extra_photos, list) and len(extra_photos) > 0:
            for p_idx, ep in enumerate(extra_photos, start=1):
                p_url = ep.get("image_url")
                abs_p = _resolve_local_upload_file(uid, p_url)
                if not abs_p:
                    continue
                feat = get_cached_photo_features(abs_p)
                if not feat:
                    continue
                photos_list.append(
                    {
                        "id": p_idx,
                        "urutan_kunjungan": 1,
                        "label_kunjungan": ep.get("label_kunjungan") or "Pemantauan Pohon",
                        "tanggal_kunjungan": (rec.get("scanned_at") or "")[:10],
                        "is_terakhir": True,
                        "sisi": ep.get("sisi") or "depan",
                        "image_rel_path": f"/uploads/{os.path.basename(abs_p)}",
                        "abs_path": abs_p,
                        "features": feat,
                    }
                )
        else:
            abs_main = _resolve_local_upload_file(uid, rec.get("image_url"))
            if abs_main:
                feat = get_cached_photo_features(abs_main)
                if feat:
                    photos_list.append(
                        {
                            "id": 1,
                            "urutan_kunjungan": 1,
                            "label_kunjungan": f"Pemantauan Kebun ({rec.get('ripeness') or 'TBS'})",
                            "tanggal_kunjungan": (rec.get("scanned_at") or "")[:10],
                            "is_terakhir": True,
                            "sisi": "utama",
                            "image_rel_path": f"/uploads/{os.path.basename(abs_main)}",
                            "abs_path": abs_main,
                            "features": feat,
                        }
                    )

        if not photos_list:
            continue

        tree_code = rec.get("canopy_position") or rec.get("tree_id") or "POHON_01"
        base_tree = re.sub(r"_([NSEW]{1,2}-Z[\d.]+|UTARA|SELATAN|TIMUR|BARAT|ATAS|BAWAH|TENGAH)$", "", tree_code, flags=re.IGNORECASE)
        local_id = rec.get("local_id") if rec.get("local_id") and rec.get("local_id") != "-" else uid[:10]

        candidates.append(
            {
                "id": idx,
                "bio_uid": uid,
                "kode_tandan": local_id,
                "ripeness": rec.get("ripeness") or "MATANG",
                "status": rec.get("status") or rec.get("supply_status") or "TERDATA_DI_POHON",
                "sumber_data": rec.get("source_media") or "modul_lapangan",
                "estimasi_berat_kg": 22.5,
                "tanggal_mulai_pantau": (rec.get("scanned_at") or "")[:10],
                "tanggal_panen": datetime.now().strftime("%Y-%m-%d"),
                "kode_pohon": base_tree,
                "canopy_position": tree_code,
                "blok": base_tree[:11] if len(base_tree) >= 11 else "Blok Utama",
                "gps_lat": float(rec.get("latitude") or 0.0),
                "gps_lng": float(rec.get("longitude") or 0.0),
                "tahun_tanam": 2019,
                "nama_kebun": "Kebun Sawit Terpantau",
                "foto_pemantauan": photos_list,
            }
        )

    if len(_FEATURES_CACHE) != before_len:
        cache_dirty = True
    if cache_dirty:
        _save_features_cache()

    return candidates


def load_scan_history() -> List[Dict[str, Any]]:
    if not os.path.isfile(HISTORY_PATH):
        return []
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_scan_history(items: List[Dict[str, Any]]) -> None:
    try:
        with open(HISTORY_PATH, "w", encoding="utf-8") as f:
            json.dump(items[:300], f, indent=2)
    except Exception:
        pass


def pick_sharpest_frame(frames_b64: List[str]) -> Tuple[bytes, float, int]:
    best_bytes = b""
    best_sharp = -1.0
    best_idx = 0
    for idx, fb64 in enumerate(frames_b64):
        raw = decode_data_uri(fb64)
        bgr = decode_to_bgr(raw)
        h, w = bgr.shape[:2]
        roi = bgr[int(h * 0.15) : int(h * 0.85), int(w * 0.15) : int(w * 0.85)]
        gray = cv2.cvtColor(cv2.resize(roi, (180, 180)), cv2.COLOR_BGR2GRAY)
        sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        if sharp > best_sharp:
            best_sharp = sharp
            best_bytes = raw
            best_idx = idx
    return best_bytes, round(best_sharp, 1), best_idx


def simulate_factory_arrival_image(abs_path: str, rotate_deg: float = 14.0) -> bytes:
    """
    Membuat simulasi kedatangan tandan yang sama di kamera stasiun pabrik
    (sedikit rotasi sudut & pencahayaan lampu sortasi) untuk tombol Uji Cepat 1-Klik.
    """
    bgr = decode_to_bgr(abs_path)
    h, w = bgr.shape[:2]
    center = (w / 2.0, h / 2.0)
    mat = cv2.getRotationMatrix2D(center, rotate_deg, 0.96)
    rotated = cv2.warpAffine(bgr, mat, (w, h), borderMode=cv2.BORDER_REFLECT_101)
    # Sedikit perubahan pencahayaan lampu pabrik
    adjusted = cv2.convertScaleAbs(rotated, alpha=1.04, beta=6)
    ok, buf = cv2.imencode(".jpg", adjusted, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    if not ok:
        with open(abs_path, "rb") as f:
            return f.read()
    return buf.tobytes()


def generate_unregistered_foreign_image() -> bytes:
    """Membuat citra bertekstur acak / objek asing di luar kebun untuk uji penolakan (TIDAK TERVERIFIKASI)."""
    rng = np.random.default_rng(int(time.time() * 1000) % 100000)
    img = np.zeros((420, 420, 3), dtype=np.uint8)
    img[:, :] = (42, 58, 72)
    for _ in range(95):
        cx = int(rng.integers(30, 390))
        cy = int(rng.integers(30, 390))
        rx = int(rng.integers(10, 42))
        ry = int(rng.integers(8, 36))
        ang = int(rng.integers(0, 180))
        col = (
            int(rng.integers(30, 180)),
            int(rng.integers(70, 210)),
            int(rng.integers(90, 240)),
        )
        cv2.ellipse(img, (cx, cy), (rx, ry), ang, 0, 360, col, -1, cv2.LINE_AA)
        cv2.ellipse(img, (cx, cy), (rx, ry), ang, 0, 360, (20, 30, 40), 2, cv2.LINE_AA)
    cv2.putText(img, " SAMPEL OBJEK ASING (LUAR KEBUN)", (24, 395), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (240, 240, 240), 2, cv2.LINE_AA)
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    return buf.tobytes()


def probe_webcam(session_id: str, frame_base64: str) -> Dict[str, Any]:
    raw = decode_data_uri(frame_base64)
    prev_gray = _WEBCAM_SESSIONS.get(session_id)
    status, curr_gray = analyze_webcam_frame(
        raw,
        prev_small_gray=prev_gray,
        min_sharpness=float(DEFAULT_SETTINGS["min_sharpness_webcam"]),
    )
    _WEBCAM_SESSIONS[session_id] = curr_gray
    return status


def preview_sift(image_base64: str) -> Dict[str, Any]:
    raw = decode_data_uri(image_base64)
    feat = extract_photo_features(raw)
    uri = render_sift_keypoints_preview(raw, feat)
    return {
        "num_keypoints": feat["num_keypoints"],
        "preview_data_uri": uri,
    }


def save_webcam_demo_photos(bio_uid: str, photos: List[Dict[str, Any]]) -> Tuple[Optional[str], List[Dict[str, Any]]]:
    """Menyimpan foto multi-sisi dari webcam ke /uploads dan mengekstrak fitur SIFT-nya."""
    safe_uid = "".join(c for c in str(bio_uid) if c.isalnum() or c in "-_")
    saved_extra: List[Dict[str, Any]] = []
    cover_url: Optional[str] = None

    for idx, ph in enumerate(photos):
        raw = decode_data_uri(ph["image_base64"])
        sisi = (ph.get("sisi") or f"sisi_{idx+1}").lower().strip()
        if idx == 0:
            main_fname = f"{safe_uid}.jpg"
            main_abs = os.path.join(UPLOADS_DIR, main_fname)
            with open(main_abs, "wb") as f:
                f.write(raw)
            get_cached_photo_features(main_abs)
            cover_url = f"/uploads/{main_fname}"

        side_fname = f"{safe_uid}_{idx+1}_{sisi}.jpg"
        side_abs = os.path.join(UPLOADS_DIR, side_fname)
        with open(side_abs, "wb") as f:
            f.write(raw)
        feat = get_cached_photo_features(side_abs)
        saved_extra.append(
            {
                "sisi": sisi,
                "label_kunjungan": ph.get("label_kunjungan") or "Registrasi Webcam Demo",
                "image_url": f"/uploads/{side_fname}",
                "num_keypoints": feat["num_keypoints"] if feat else 0,
            }
        )

    _save_features_cache()
    return cover_url, saved_extra


def list_quick_samples(tbs_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    cands = build_candidates_from_records(tbs_records)
    # Urutkan agar tandan TBS_001..TBS_012 & yang punya kematangan spesifik tampil paling atas
    cands.sort(
        key=lambda c: (
            0 if str(c["kode_tandan"]).upper().startswith("TBS") else 1,
            0 if str(c["ripeness"]).upper() != "UNKNOWN" else 1,
            str(c["kode_tandan"]),
        )
    )
    samples = []
    for c in cands:
        fp = c["foto_pemantauan"][0]
        st = c["status"] or "TERDATA_DI_POHON"
        samples.append(
            {
                "bio_uid": c["bio_uid"],
                "kode_tandan": c["kode_tandan"],
                "kode_pohon": c["kode_pohon"],
                "ripeness": c["ripeness"],
                "status": st,
                "image_url": fp["image_rel_path"],
                "label": f"{c['kode_tandan']} — Pohon {c['kode_pohon']} ({c['ripeness']} • {st})",
            }
        )
    return samples


def execute_scan(
    tbs_records: List[Dict[str, Any]],
    frames_base64: Optional[List[str]] = None,
    image_base64: Optional[str] = None,
    sample_bio_uid: Optional[str] = None,
    negative_test: bool = False,
) -> Dict[str, Any]:
    candidates = build_candidates_from_records(tbs_records)
    uid_map = {c["id"]: c for c in candidates}

    burst_info = {"frames_evaluated": 1, "selected_frame_index": 0}
    sharpness = 0.0
    scan_source_label = "Upload / Kamera"

    if frames_base64 and len(frames_base64) > 0:
        scan_bytes, sharpness, best_idx = pick_sharpest_frame(frames_base64)
        burst_info = {"frames_evaluated": len(frames_base64), "selected_frame_index": best_idx}
        scan_source_label = f"Webcam Live (Burst {len(frames_base64)} Frame)"
    elif image_base64:
        scan_bytes = decode_data_uri(image_base64)
        scan_source_label = "Upload Citra Tandan"
    elif negative_test:
        scan_bytes = generate_unregistered_foreign_image()
        scan_source_label = "Simulasi Tandan Asing (Luar Kebun)"
    elif sample_bio_uid:
        target = next((c for c in candidates if c["bio_uid"] == sample_bio_uid), None)
        if not target:
            raise ValueError("Sampel Bio-UID tidak ditemukan atau belum memiliki foto.")
        abs_p = target["foto_pemantauan"][0]["abs_path"]
        scan_bytes = simulate_factory_arrival_image(abs_p, rotate_deg=15.0)
        scan_source_label = f"Uji Simulasi Rotasi ({target['kode_tandan']})"
    else:
        raise ValueError("Tidak ada citra scan yang dikirim.")

    if sharpness <= 0.0:
        bgr = decode_to_bgr(scan_bytes)
        gray = cv2.cvtColor(cv2.resize(bgr, (180, 180)), cv2.COLOR_BGR2GRAY)
        sharpness = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 1)

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    scan_fname = f"scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}.jpg"
    scan_abs = os.path.join(MILL_SCANS_DIR, scan_fname)
    with open(scan_abs, "wb") as f:
        f.write(scan_bytes)
    scan_image_url = f"/uploads/mill_scans/{scan_fname}"

    scan_feat = extract_photo_features(scan_bytes)
    result = verify_scan_against_candidates(scan_feat, candidates, DEFAULT_SETTINGS)
    winner = result.get("winner")

    matched_cand: Optional[Dict[str, Any]] = None
    if winner is not None:
        matched_cand = uid_map.get(winner["tandan_id"])
        bp = winner["best_photo"]
        ref_abs = next(
            (p["abs_path"] for p in (matched_cand["foto_pemantauan"] if matched_cand else []) if p["id"] == bp["foto_id"]),
            None,
        )
        if ref_abs and os.path.isfile(ref_abs):
            ref_caption = f"ACUAN POHON {winner['kode_pohon']} ({winner['kode_tandan']})"
            scan_caption = f"SCAN PABRIK ({bp['inlier_count']} Titik SIFT, Rotasi {bp['estimated_rotation_deg']} deg)"
            match_pair_uri = render_match_pair_canvas(
                ref_abs,
                scan_bytes,
                bp["matches"],
                ref_caption=ref_caption,
                scan_caption=scan_caption,
            )
        else:
            match_pair_uri = render_sift_keypoints_preview(scan_bytes, scan_feat)

        heatmap_uri = render_uniqueness_heatmap(scan_bytes, bp["matches"], scan_feat)
        inlier_count = bp["inlier_count"]
        inlier_ratio = bp["inlier_ratio"]
        rotasi_deg = bp["estimated_rotation_deg"]
        dimensions_pct = bp.get("dimensions_pct", {})
        winner["best_photo"] = {k: v for k, v in bp.items() if k != "matches"}
        if matched_cand:
            winner["bio_uid"] = matched_cand["bio_uid"]
            winner["ripeness"] = matched_cand["ripeness"]
            winner["canopy_position"] = matched_cand["canopy_position"]
            winner["ref_image_url"] = matched_cand["foto_pemantauan"][0]["image_rel_path"]
    else:
        match_pair_uri = render_sift_keypoints_preview(scan_bytes, scan_feat)
        heatmap_uri = render_uniqueness_heatmap(scan_bytes, [], scan_feat)
        inlier_count = 0
        inlier_ratio = 0.0
        rotasi_deg = 0.0
        dimensions_pct = {}

    history = load_scan_history()
    scan_id = (history[0]["scan_id"] + 1) if history else 1

    is_verified = result["keputusan"] == "TERVERIFIKASI"
    matched_bio_uid = matched_cand["bio_uid"] if (matched_cand and result["keputusan"] != "TIDAK_TERVERIFIKASI") else None

    history_entry = {
        "scan_id": scan_id,
        "waktu_scan": now_str,
        "sumber_scan": scan_source_label,
        "scan_image_url": scan_image_url,
        "keputusan": result["keputusan"],
        "keputusan_label": result["keputusan_label"],
        "status_review": "AUTO_APPROVED" if is_verified else ("PENDING_MANUAL" if result["keputusan"] == "PERLU_CEK_MANUAL" else "AUTO_REJECTED"),
        "skor_akhir": result["skor_akhir"],
        "inlier_count": inlier_count,
        "inlier_ratio": inlier_ratio,
        "rotasi_deg": rotasi_deg,
        "sharpness_score": sharpness,
        "matched_bio_uid": matched_bio_uid,
        "matched_kode_tandan": matched_cand["kode_tandan"] if matched_cand else None,
        "matched_kode_pohon": matched_cand["kode_pohon"] if matched_cand else None,
        "matched_canopy": matched_cand["canopy_position"] if matched_cand else None,
        "matched_ripeness": matched_cand["ripeness"] if matched_cand else None,
        "matched_ref_image_url": matched_cand["foto_pemantauan"][0]["image_rel_path"] if matched_cand else None,
        "gps_lat": matched_cand["gps_lat"] if matched_cand else None,
        "gps_lng": matched_cand["gps_lng"] if matched_cand else None,
        "catatan_review": "",
    }
    history.insert(0, history_entry)
    save_scan_history(history)

    verified_update = None
    if is_verified and matched_cand:
        verified_update = {
            "bio_uid": matched_cand["bio_uid"],
            "local_id": matched_cand["kode_tandan"],
            "canopy_position": matched_cand["canopy_position"],
            "latitude": matched_cand["gps_lat"],
            "longitude": matched_cand["gps_lng"],
            "ripeness": matched_cand["ripeness"],
            "image_url": matched_cand["foto_pemantauan"][0]["image_rel_path"],
            "new_status": "TERVERIFIKASI_PABRIK",
            "scanned_at": now_str,
            "note": f"Terverifikasi di Pabrik (Skor {result['skor_akhir']}%, {inlier_count} titik SIFT)",
        }

    return {
        "scan_id": scan_id,
        "waktu_scan": now_str,
        "sumber_scan": scan_source_label,
        "scan_image_url": scan_image_url,
        "sharpness_score": sharpness,
        "burst_info": burst_info,
        "scan_keypoints_detected": scan_feat["num_keypoints"],
        "candidates_evaluated": len(candidates),
        "keputusan": result["keputusan"],
        "keputusan_label": result["keputusan_label"],
        "skor_akhir": result["skor_akhir"],
        "margin_vs_runner_up": result["margin_vs_runner_up"],
        "inlier_count": inlier_count,
        "rotasi_deg": rotasi_deg,
        "dimensions_pct": dimensions_pct,
        "winner": winner,
        "all_candidates_chart": result["all_candidates_chart"][:10],
        "visual_proofs": {
            "match_pair_data_uri": match_pair_uri,
            "heatmap_data_uri": heatmap_uri,
        },
        "verified_update": verified_update,
        "history_entry": history_entry,
    }


def review_scan_entry(scan_id: int, approve: bool, catatan: str = "") -> Dict[str, Any]:
    history = load_scan_history()
    target = next((h for h in history if h.get("scan_id") == scan_id), None)
    if not target:
        raise ValueError("Data riwayat scan tidak ditemukan.")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if approve:
        target["keputusan"] = "TERVERIFIKASI"
        target["keputusan_label"] = "DISETUJUI PETUGAS SORTASI PABRIK (REVIEW MANUAL)"
        target["status_review"] = "MANUAL_APPROVED"
    else:
        target["keputusan"] = "TIDAK_TERVERIFIKASI"
        target["keputusan_label"] = "DITOLAK PETUGAS SORTASI PABRIK (REVIEW MANUAL)"
        target["status_review"] = "MANUAL_REJECTED"

    target["catatan_review"] = catatan or ""
    target["reviewed_at"] = now_str
    save_scan_history(history)

    verified_update = None
    if approve and target.get("matched_bio_uid"):
        verified_update = {
            "bio_uid": target["matched_bio_uid"],
            "local_id": target.get("matched_kode_tandan") or "-",
            "canopy_position": target.get("matched_canopy") or target.get("matched_kode_pohon") or "POHON_01",
            "latitude": target.get("gps_lat") or 0.0,
            "longitude": target.get("gps_lng") or 0.0,
            "ripeness": target.get("matched_ripeness") or "MATANG",
            "image_url": target.get("matched_ref_image_url"),
            "new_status": "TERVERIFIKASI_PABRIK",
            "scanned_at": now_str,
            "note": f"Disetujui Manual di Pabrik (Skor {target.get('skor_akhir', 0)}%)",
        }

    return {"scan": target, "verified_update": verified_update}
