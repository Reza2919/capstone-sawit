"""
Engine Pencocokan v2 berbasis OpenCV (CLAHE + RootSIFT + Geometric RANSAC)
untuk Verifikasi Tandan Buah Segar (TBS) Sawit dari Pohon ke Pabrik.

Keunggulan utama dibanding v1:
1. Menggunakan OpenCV C++ SIFT + normalisasi RootSIFT + CLAHE sehingga tangguh
   pada foto webcam nyata (objek asli, cetakan/layar HP, maupun buah pengganti).
2. Tidak bergantung pada potongan gagang (karena foto acuan diambil saat tandan
   masih menempel di pohon). Fokus pada susunan duri spikelet, pola alur buah,
   dan lekukan morfologi tandan.
3. Mendukung pencocokan Multi-Foto (multi-sisi & berkala) dengan bobot lebih tinggi
   pada foto kunjungan terakhir sebelum panen + bonus konsensus multi-sisi.
4. Menyediakan penganalisis frame live webcam (deteksi objek di tengah kamera,
   skor ketajaman Laplacian, dan deteksi kestabilan gerak untuk auto-scan).
"""

from __future__ import annotations

import base64
import io
import math
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np
from PIL import Image

from engine.biometric_cv import (
    _calib_cosine,
    _extract_chromatic_fraction,
    _extract_macro_morphology,
    _extract_stalk_and_spikelet_texture,
    preprocess_tbs_image,
)

CANVAS_SIZE = 448
_SIFT = cv2.SIFT_create(nfeatures=450, contrastThreshold=0.024, edgeThreshold=12)
_CLAHE = cv2.createCLAHE(clipLimit=2.6, tileGridSize=(8, 8))
_BF_MATCHER = cv2.BFMatcher(cv2.NORM_L2, crossCheck=False)


def decode_to_bgr(source: Union[str, bytes, np.ndarray, Image.Image]) -> np.ndarray:
    """Konversi berbagai format input gambar ke array BGR uint8 OpenCV."""
    if isinstance(source, np.ndarray):
        if source.ndim == 2:
            return cv2.cvtColor(source, cv2.COLOR_GRAY2BGR)
        return source.copy()
    if isinstance(source, Image.Image):
        rgb = np.asarray(source.convert("RGB"), dtype=np.uint8)
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    if isinstance(source, (bytes, bytearray)):
        arr = np.frombuffer(source, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Gagal mendekode byte gambar.")
        return img
    if isinstance(source, str):
        img = cv2.imread(source, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError(f"File gambar tidak ditemukan atau rusak: {source}")
        return img
    raise TypeError(f"Tipe sumber gambar tidak didukung: {type(source)}")


def standardize_canvas_bgr(bgr: np.ndarray, size: int = CANVAS_SIZE) -> Tuple[np.ndarray, np.ndarray]:
    """
    Menstandarkan gambar ke kanvas persegi `size x size` dengan padding warna median tepi,
    serta mengembalikan mask area gambar valid (bukan padding).
    """
    h, w = bgr.shape[:2]
    scale = size / max(h, w)
    nw = max(16, int(round(w * scale)))
    nh = max(16, int(round(h * scale)))
    resized = cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR)

    border = np.concatenate(
        [resized[0, :], resized[-1, :], resized[:, 0], resized[:, -1]], axis=0
    )
    med_bgr = np.median(border, axis=0).astype(np.uint8)

    canvas = np.empty((size, size, 3), dtype=np.uint8)
    canvas[:, :] = med_bgr
    px = (size - nw) // 2
    py = (size - nh) // 2
    canvas[py : py + nh, px : px + nw] = resized

    valid_mask = np.zeros((size, size), dtype=np.uint8)
    margin = 6
    valid_mask[
        max(0, py + margin) : min(size, py + nh - margin),
        max(0, px + margin) : min(size, px + nw - margin),
    ] = 255
    return canvas, valid_mask


def extract_photo_features(source: Union[str, bytes, np.ndarray, Image.Image]) -> Dict[str, Any]:
    """
    Mengekstrak paket fitur lengkap dari 1 foto tandan (baik di pohon maupun di pabrik):
    - Keypoints & RootSIFT 128-dim (disimpan kompak dalam uint8 Base64)
    - Vektor tekstur duri spikelet & alur buah (tahan rotasi)
    - Vektor bentuk siluet makro (Fourier radial contour)
    - Vektor pola warna kematangan (tahan variasi intensitas cahaya)
    """
    bgr_raw = decode_to_bgr(source)
    canvas_bgr, valid_mask = standardize_canvas_bgr(bgr_raw, CANVAS_SIZE)

    # Normalisasi pencahayaan lokal pada kanal Luminance (LAB + CLAHE thread-safe per request)
    lab = cv2.cvtColor(canvas_bgr, cv2.COLOR_BGR2LAB)
    clahe = cv2.createCLAHE(clipLimit=2.6, tileGridSize=(8, 8))
    l_clahe = clahe.apply(lab[:, :, 0])
    # Haluskan noise sensor kamera tipis sebelum SIFT
    l_smooth = cv2.GaussianBlur(l_clahe, (3, 3), 0.6)

    sift = cv2.SIFT_create(nfeatures=450, contrastThreshold=0.024, edgeThreshold=12)
    kps, desc = sift.detectAndCompute(l_smooth, valid_mask)

    if kps and desc is not None and len(kps) > 0:
        # Urutkan keypoint dari response terkuat
        order = np.argsort([-kp.response for kp in kps])[:420]
        kps = [kps[i] for i in order]
        desc = desc[order]

        # RootSIFT: L1 normalize -> sqrt -> L2 normalize
        l1 = np.sum(desc, axis=1, keepdims=True) + 1e-7
        rootsift = np.sqrt(np.maximum(desc / l1, 0.0))
        rootsift = rootsift / (np.linalg.norm(rootsift, axis=1, keepdims=True) + 1e-7)
        desc_u8 = np.clip(np.round(rootsift * 255.0), 0, 255).astype(np.uint8)
        desc_b64 = base64.b64encode(desc_u8.tobytes()).decode("ascii")

        kp_list = [
            [
                round(kp.pt[0] / CANVAS_SIZE, 4),
                round(kp.pt[1] / CANVAS_SIZE, 4),
                round(kp.size / CANVAS_SIZE, 4),
                round(float(kp.angle), 2),
                round(float(kp.response), 5),
            ]
            for kp in kps
        ]
    else:
        desc_b64 = ""
        kp_list = []

    # Ekstrak ciri global pendukung (tekstur permukaan spikelet, siluet, & warna)
    pil_rgb = Image.fromarray(cv2.cvtColor(canvas_bgr, cv2.COLOR_BGR2RGB))
    prep = preprocess_tbs_image(pil_rgb)
    tex_vec = _extract_stalk_and_spikelet_texture(prep)
    morph_vec = _extract_macro_morphology(prep)
    chrom_vec = _extract_chromatic_fraction(prep)

    return {
        "engine": "opencv_rootsift_v2",
        "num_keypoints": len(kp_list),
        "keypoints": kp_list,  # [x_norm, y_norm, size_norm, angle_deg, response]
        "desc_u8_b64": desc_b64,
        "desc_shape": [len(kp_list), 128],
        "texture_vec": np.round(tex_vec, 5).tolist(),
        "morphology_vec": np.round(morph_vec, 5).tolist(),
        "chromatic_vec": np.round(chrom_vec, 5).tolist(),
    }


def _unpack_descriptors(feat: Dict[str, Any]) -> np.ndarray:
    b64 = feat.get("desc_u8_b64", "")
    shape = feat.get("desc_shape", [0, 128])
    if not b64 or shape[0] == 0:
        return np.zeros((0, 128), dtype=np.float32)
    raw = base64.b64decode(b64)
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(shape[0], shape[1]).astype(np.float32) / 255.0
    return arr


def match_single_photo_pair(
    ref_feat: Dict[str, Any],
    scan_feat: Dict[str, Any],
    is_latest_visit: bool = True,
) -> Dict[str, Any]:
    """
    Mencocokkan 1 foto acuan (di pohon) dengan 1 foto hasil scan (di pabrik).
    Mengembalikan skor per dimensi, jumlah titik unik cocok (RANSAC Inliers),
    estimasi sudut rotasi, dan daftar koordinat pasangan titik cocok.
    """
    tex_score = _calib_cosine(ref_feat["texture_vec"], scan_feat["texture_vec"], floor=0.70)
    morph_score = _calib_cosine(ref_feat["morphology_vec"], scan_feat["morphology_vec"], floor=0.63)
    chrom_score = _calib_cosine(ref_feat["chromatic_vec"], scan_feat["chromatic_vec"], floor=0.58)

    kps_ref = ref_feat.get("keypoints", [])
    kps_scan = scan_feat.get("keypoints", [])
    desc_ref = _unpack_descriptors(ref_feat)
    desc_scan = _unpack_descriptors(scan_feat)

    inlier_matches: List[Dict[str, Any]] = []
    putative_count = 0
    rot_deg = 0.0
    est_scale = 1.0
    spatial_spread = 0.0

    if len(kps_ref) >= 6 and len(kps_scan) >= 6:
        # 1. KNN Match (k=2) dari ref -> scan & mutual check dari scan -> ref (thread-safe matcher)
        bf = cv2.BFMatcher(cv2.NORM_L2, crossCheck=False)
        knn_12 = bf.knnMatch(desc_ref, desc_scan, k=2)
        knn_21 = bf.knnMatch(desc_scan, desc_ref, k=1)
        best_21 = {m[0].queryIdx: m[0].trainIdx for m in knn_21 if len(m) > 0}

        good_pairs: List[Tuple[int, int, float]] = []
        for pair in knn_12:
            if len(pair) < 2:
                continue
            m, n = pair[0], pair[1]
            ratio = m.distance / (n.distance + 1e-6)
            is_mutual = best_21.get(m.trainIdx, -1) == m.queryIdx
            if (is_mutual and ratio < 0.88) or (ratio < 0.76):
                conf = float(np.clip(1.0 - 0.5 * (m.distance ** 2), 0.0, 1.0))
                good_pairs.append((m.queryIdx, m.trainIdx, conf))

        putative_count = len(good_pairs)

        if putative_count >= 4:
            pts1 = np.array(
                [[kps_ref[i][0] * CANVAS_SIZE, kps_ref[i][1] * CANVAS_SIZE] for i, _, _ in good_pairs],
                dtype=np.float32,
            )
            pts2 = np.array(
                [[kps_scan[j][0] * CANVAS_SIZE, kps_scan[j][1] * CANVAS_SIZE] for _, j, _ in good_pairs],
                dtype=np.float32,
            )

            # 2A. Estimasi 2D Similarity Transform (rotasi + skala + translasi) via OpenCV RANSAC
            M_sim, mask_sim = cv2.estimateAffinePartial2D(
                pts1,
                pts2,
                method=cv2.RANSAC,
                ransacReprojThreshold=13.5,
                maxIters=1200,
                confidence=0.99,
            )

            best_mask = np.zeros(putative_count, dtype=bool)
            if M_sim is not None and mask_sim is not None:
                sc = math.hypot(float(M_sim[0, 0]), float(M_sim[1, 0]))
                if 0.35 <= sc <= 2.85:
                    rot_hyp = math.degrees(math.atan2(float(M_sim[1, 0]), float(M_sim[0, 0])))
                    raw_in = mask_sim.ravel().astype(bool)
                    # Verifikasi konsistensi rotasi orientasi lokal SIFT (toleransi 38 derajat untuk perspektif 3D)
                    ang1 = np.array([kps_ref[i][3] for i, _, _ in good_pairs], dtype=np.float32)
                    ang2 = np.array([kps_scan[j][3] for _, j, _ in good_pairs], dtype=np.float32)
                    # SIFT OpenCV angle searah jarum jam pada koordinat citra (0..360)
                    ang_diff = np.abs(((ang2 - (ang1 + rot_hyp) + 180.0) % 360.0) - 180.0)
                    best_mask = raw_in & (ang_diff < 40.0)
                    if int(np.sum(best_mask)) >= 4:
                        rot_deg = rot_hyp
                        est_scale = sc
                    else:
                        best_mask = np.zeros(putative_count, dtype=bool)

            # 2B. Cek Homography RANSAC apabila objek miring perspektif 3D di depan webcam
            if putative_count >= 6:
                H_mat, mask_h = cv2.findHomography(pts1, pts2, cv2.RANSAC, 14.0, maxIters=1000)
                if H_mat is not None and mask_h is not None:
                    det_h = float(np.linalg.det(H_mat[:2, :2]))
                    if 0.12 <= det_h <= 6.5:
                        raw_h = mask_h.ravel().astype(bool)
                        rot_h = math.degrees(math.atan2(float(H_mat[1, 0]), float(H_mat[0, 0])))
                        ang1 = np.array([kps_ref[i][3] for i, _, _ in good_pairs], dtype=np.float32)
                        ang2 = np.array([kps_scan[j][3] for _, j, _ in good_pairs], dtype=np.float32)
                        ang_diff_h = np.abs(((ang2 - (ang1 + rot_h) + 180.0) % 360.0) - 180.0)
                        valid_h = raw_h & (ang_diff_h < 45.0)
                        if int(np.sum(valid_h)) > int(np.sum(best_mask)) + 2:
                            best_mask = valid_h
                            rot_deg = rot_h
                            est_scale = math.sqrt(abs(det_h))

            # Deduplikasi titik yang berhimpitan (< 4px) agar jumlah titik unik akurat
            seen_cells = set()
            for idx in np.nonzero(best_mask)[0]:
                i_r, j_s, conf = good_pairs[int(idx)]
                cell = (int(kps_scan[j_s][0] * 80), int(kps_scan[j_s][1] * 80))
                if cell in seen_cells:
                    continue
                seen_cells.add(cell)
                inlier_matches.append(
                    {
                        "ref_pt": [kps_ref[i_r][0], kps_ref[i_r][1]],
                        "scan_pt": [kps_scan[j_s][0], kps_scan[j_s][1]],
                        "size": kps_scan[j_s][2],
                        "confidence": round(conf, 4),
                    }
                )

            if len(inlier_matches) < 4:
                inlier_matches = []
            else:
                inlier_matches.sort(key=lambda x: x["confidence"], reverse=True)
                scan_xy = np.array([m["scan_pt"] for m in inlier_matches], dtype=np.float32)
                spread_std = float(np.hypot(np.std(scan_xy[:, 0]), np.std(scan_xy[:, 1])))
                spatial_spread = float(np.clip(spread_std / 0.24, 0.0, 1.0))

    inliers = len(inlier_matches)
    inlier_ratio = inliers / max(1, putative_count)

    # Skor titik unik SIFT: menggabungkan jumlah inlier, rasio ketepatan, & sebaran spasial di permukaan tandan
    if inliers >= 4:
        count_factor = 1.0 - math.exp(-inliers / 14.0)
        ratio_factor = min(1.0, inlier_ratio * 2.1)
        kp_score = float(np.clip(0.65 * count_factor + 0.20 * ratio_factor + 0.15 * spatial_spread, 0.0, 1.0))
    else:
        kp_score = 0.0

    # Untuk kunjungan lama (saat buah masih hijau/hitam di pohon), kurangi ketergantungan pada warna
    if is_latest_visit:
        pair_score = 0.52 * kp_score + 0.22 * tex_score + 0.14 * morph_score + 0.12 * chrom_score
    else:
        pair_score = 0.56 * kp_score + 0.25 * tex_score + 0.15 * morph_score + 0.04 * chrom_score

    if inliers >= 18 and spatial_spread >= 0.38:
        pair_score = max(pair_score, min(0.99, 0.76 + 0.22 * kp_score))
    elif inliers < 4:
        pair_score = min(pair_score, 0.39)

    return {
        "raw_score_pct": round(float(np.clip(pair_score, 0.0, 1.0)) * 100.0, 2),
        "dimensions_pct": {
            "titik_unik_sift": round(kp_score * 100.0, 1),
            "tekstur_spikelet": round(tex_score * 100.0, 1),
            "bentuk_siluet": round(morph_score * 100.0, 1),
            "pola_warna": round(chrom_score * 100.0, 1),
        },
        "putative_count": putative_count,
        "inlier_count": inliers,
        "inlier_ratio": round(inlier_ratio, 4),
        "spatial_spread": round(spatial_spread, 3),
        "estimated_rotation_deg": round(rot_deg, 1),
        "estimated_scale": round(est_scale, 3),
        "matches": inlier_matches,
    }


def verify_scan_against_candidates(
    scan_feat: Dict[str, Any],
    candidates: List[Dict[str, Any]],
    settings: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Mencocokkan hasil scan pabrik terhadap seluruh kandidat tandan di dalam truk yang dipilih.
    Setiap tandan dievaluasi pada semua foto pemantauan berkala multi-sisi, dengan:
    - Bobot lebih besar pada kunjungan terakhir sebelum panen
    - Bonus konsensus multi-sisi apabila >= 2 foto acuan cocok secara geometris
    """
    w_latest = float(settings.get("bobot_kunjungan_terakhir", 1.0))
    w_older = float(settings.get("bobot_kunjungan_sebelumnya", 0.78))
    thresh_verified = float(settings.get("ambang_terverifikasi", 68.0))
    thresh_manual = float(settings.get("ambang_cek_manual", 45.0))
    min_inliers_ver = int(settings.get("min_inliers_terverifikasi", 10))
    min_inliers_man = int(settings.get("min_inliers_manual", 5))

    ranked_candidates: List[Dict[str, Any]] = []

    for cand in candidates:
        fotos = cand.get("foto_pemantauan", [])
        if not fotos:
            continue

        photo_evals: List[Dict[str, Any]] = []
        for fp in fotos:
            feat_ref = fp.get("features")
            if not feat_ref:
                continue
            is_last = bool(fp.get("is_terakhir", False))
            res = match_single_photo_pair(feat_ref, scan_feat, is_latest_visit=is_last)

            visit_weight = w_latest if is_last else w_older
            weighted_score = round(res["raw_score_pct"] * visit_weight, 2)

            photo_evals.append(
                {
                    "foto_id": fp["id"],
                    "urutan_kunjungan": fp["urutan_kunjungan"],
                    "label_kunjungan": fp["label_kunjungan"],
                    "tanggal_kunjungan": fp["tanggal_kunjungan"],
                    "is_terakhir": is_last,
                    "sisi": fp["sisi"],
                    "image_rel_path": fp["image_rel_path"],
                    "visit_weight": visit_weight,
                    "raw_score_pct": res["raw_score_pct"],
                    "weighted_score_pct": weighted_score,
                    "inlier_count": res["inlier_count"],
                    "inlier_ratio": res["inlier_ratio"],
                    "estimated_rotation_deg": res["estimated_rotation_deg"],
                    "dimensions_pct": res["dimensions_pct"],
                    "matches": res["matches"],
                }
            )

        if not photo_evals:
            continue

        photo_evals.sort(
            key=lambda x: (x["weighted_score_pct"], x["inlier_count"]),
            reverse=True,
        )
        best_photo = photo_evals[0]

        # Hitung konsensus multi-foto: berapa foto acuan berbeda yang sama-sama lolos RANSAC >= 6 titik
        supporting_views = [p for p in photo_evals[1:] if p["inlier_count"] >= 6]
        consensus_bonus = min(6.5, len(supporting_views) * 2.2)
        final_tandan_score = round(
            min(99.5, best_photo["weighted_score_pct"] + consensus_bonus), 2
        )

        # Ringkas daftar foto tanpa array matches panjang untuk foto non-terbaik agar payload ringan
        gallery_scores = [
            {
                "foto_id": p["foto_id"],
                "urutan_kunjungan": p["urutan_kunjungan"],
                "label_kunjungan": p["label_kunjungan"],
                "tanggal_kunjungan": p["tanggal_kunjungan"],
                "is_terakhir": p["is_terakhir"],
                "sisi": p["sisi"],
                "image_rel_path": p["image_rel_path"],
                "raw_score_pct": p["raw_score_pct"],
                "weighted_score_pct": p["weighted_score_pct"],
                "inlier_count": p["inlier_count"],
            }
            for p in photo_evals
        ]

        ranked_candidates.append(
            {
                "tandan_id": cand["id"],
                "kode_tandan": cand["kode_tandan"],
                "status_sebelumnya": cand["status"],
                "sumber_data": cand.get("sumber_data", "simulasi"),
                "estimasi_berat_kg": cand.get("estimasi_berat_kg", 22.5),
                "tanggal_mulai_pantau": cand.get("tanggal_mulai_pantau", ""),
                "tanggal_panen": cand.get("tanggal_panen", ""),
                "kode_pohon": cand["kode_pohon"],
                "blok": cand["blok"],
                "gps_lat": cand["gps_lat"],
                "gps_lng": cand["gps_lng"],
                "tahun_tanam": cand["tahun_tanam"],
                "nama_kebun": cand["nama_kebun"],
                "lokasi_kebun": cand.get("lokasi_kebun", ""),
                "skor_akhir": final_tandan_score,
                "consensus_bonus": round(consensus_bonus, 2),
                "supporting_views_count": len(supporting_views),
                "best_photo": best_photo,
                "gallery_scores": gallery_scores,
            }
        )

    ranked_candidates.sort(
        key=lambda c: (c["skor_akhir"], c["best_photo"]["inlier_count"]),
        reverse=True,
    )

    if not ranked_candidates:
        return {
            "keputusan": "TIDAK_TERVERIFIKASI",
            "keputusan_label": "TIDAK ADA KANDIDAT DI TRUK",
            "skor_akhir": 0.0,
            "winner": None,
            "margin_vs_runner_up": 0.0,
            "thresholds_used": {
                "ambang_terverifikasi": thresh_verified,
                "ambang_cek_manual": thresh_manual,
                "min_inliers_terverifikasi": min_inliers_ver,
            },
            "all_candidates_chart": [],
        }

    winner = ranked_candidates[0]
    runner_up_score = ranked_candidates[1]["skor_akhir"] if len(ranked_candidates) > 1 else 0.0
    margin = round(winner["skor_akhir"] - runner_up_score, 2)
    win_score = winner["skor_akhir"]
    win_inliers = winner["best_photo"]["inlier_count"]

    if win_score >= thresh_verified and win_inliers >= min_inliers_ver:
        keputusan = "TERVERIFIKASI"
        keputusan_label = "TERVERIFIKASI ASLI DARI POHON & TANDAN TERDATA"
    elif win_score >= thresh_manual and win_inliers >= min_inliers_man:
        keputusan = "PERLU_CEK_MANUAL"
        keputusan_label = "KEMIRIPAN SEDANG — PERLU CEK MANUAL PETUGAS"
    else:
        keputusan = "TIDAK_TERVERIFIKASI"
        keputusan_label = "TIDAK TERVERIFIKASI (TIDAK COCOK DENGAN MUATAN TRUK)"

    all_candidates_chart = [
        {
            "tandan_id": c["tandan_id"],
            "kode_tandan": c["kode_tandan"],
            "kode_pohon": c["kode_pohon"],
            "blok": c["blok"],
            "skor_akhir": c["skor_akhir"],
            "inlier_count": c["best_photo"]["inlier_count"],
            "best_sisi": c["best_photo"]["sisi"],
            "best_kunjungan": c["best_photo"]["label_kunjungan"],
        }
        for c in ranked_candidates
    ]

    return {
        "keputusan": keputusan,
        "keputusan_label": keputusan_label,
        "skor_akhir": win_score,
        "margin_vs_runner_up": margin,
        "thresholds_used": {
            "ambang_terverifikasi": thresh_verified,
            "ambang_cek_manual": thresh_manual,
            "min_inliers_terverifikasi": min_inliers_ver,
        },
        "winner": winner,
        "all_candidates_chart": all_candidates_chart,
    }


def analyze_webcam_frame(
    frame_source: Union[bytes, np.ndarray],
    prev_small_gray: Optional[np.ndarray] = None,
    min_sharpness: float = 32.0,
) -> Tuple[Dict[str, Any], np.ndarray]:
    """
    Menganalisis frame live webcam untuk mode kamera tetap di pabrik:
    1. Ketajaman fokus (Laplacian variance) pada area tengah kamera
    2. Deteksi keberadaan objek tandan di dalam kotak bidik tengah
    3. Kestabilan gambar (tidak sedang bergerak/goyang) dibanding frame sebelumnya
    """
    bgr = decode_to_bgr(frame_source)
    h, w = bgr.shape[:2]

    # Kotak bidik tengah (60% area tengah frame)
    y0, y1 = int(h * 0.18), int(h * 0.82)
    x0, x1 = int(w * 0.18), int(w * 0.82)
    roi = bgr[y0:y1, x0:x1]
    roi_gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    roi_small = cv2.resize(roi_gray, (160, 160))

    # 1. Skor ketajaman fokus (Laplacian Variance)
    lap_var = float(cv2.Laplacian(roi_small, cv2.CV_64F).var())

    # 2. Deteksi objek bertekstur di tengah dibanding tepi luar frame
    edges = cv2.Canny(roi_small, 45, 130)
    edge_density = float(np.mean(edges > 0)) * 100.0  # Persentase piksel tepi

    hsv_roi = cv2.cvtColor(cv2.resize(roi, (80, 80)), cv2.COLOR_BGR2HSV)
    mean_sat = float(np.mean(hsv_roi[:, :, 1]))
    std_lum = float(np.std(roi_small))

    object_present = (edge_density >= 3.2 and std_lum >= 22.0) or (
        edge_density >= 2.2 and mean_sat >= 42.0
    )

    # 3. Kestabilan gerak dibanding frame sebelumnya
    small_64 = cv2.resize(roi_gray, (64, 64)).astype(np.float32)
    if prev_small_gray is not None and prev_small_gray.shape == small_64.shape:
        motion_diff = float(np.mean(np.abs(small_64 - prev_small_gray)))
    else:
        motion_diff = 99.0

    is_sharp = lap_var >= min_sharpness
    is_stable = motion_diff <= 4.8
    ready = bool(object_present and is_sharp and is_stable)

    if not object_present:
        hint = "Arahkan tandan / objek ke dalam kotak bidik kamera"
    elif not is_stable:
        hint = "Objek terdeteksi — tahan posisi agar stabil..."
    elif not is_sharp:
        hint = f"Fokus kurang tajam ({lap_var:.0f} < {min_sharpness:.0f}) — sesuaikan jarak"
    else:
        hint = "Objek stabil & tajam — siap memindai otomatis!"

    status = {
        "object_present": bool(object_present),
        "sharpness": round(lap_var, 1),
        "edge_density": round(edge_density, 2),
        "motion_diff": round(motion_diff, 2),
        "is_sharp": bool(is_sharp),
        "is_stable": bool(is_stable),
        "ready_to_capture": ready,
        "hint": hint,
    }
    return status, small_64
