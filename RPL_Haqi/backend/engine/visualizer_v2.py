"""
Visualizer Bukti v2 berbasis OpenCV untuk Dashboard Scan Ulang Pabrik:
1. Gambar berdampingan (Foto Acuan di Pohon vs Scan Kamera Pabrik) dengan garis titik unik SIFT
2. Heatmap Lokasi Keunikan di atas foto scan pabrik (menyorot konsentrasi titik cocok)
3. Overlay titik SIFT saat mendaftarkan tandan dummy baru via webcam
"""

from __future__ import annotations

import base64
from typing import Any, Dict, List, Union

import cv2
import numpy as np
from PIL import Image

from engine.sift_reid import CANVAS_SIZE, decode_to_bgr, standardize_canvas_bgr


def bgr_to_data_uri(bgr: np.ndarray, quality: int = 90) -> str:
    ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        raise RuntimeError("Gagal meng-encode citra hasil visualisasi.")
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def render_sift_keypoints_preview(
    source: Union[str, bytes, np.ndarray, Image.Image],
    feat: Dict[str, Any],
) -> str:
    """Menggambar titik-titik unik SIFT pada foto yang baru diambil dari webcam."""
    bgr, _ = standardize_canvas_bgr(decode_to_bgr(source), CANVAS_SIZE)
    out = bgr.copy()

    kps = feat.get("keypoints", [])
    for idx, kp in enumerate(kps[:180]):
        x = int(round(kp[0] * CANVAS_SIZE))
        y = int(round(kp[1] * CANVAS_SIZE))
        r = max(3, min(14, int(round(kp[2] * CANVAS_SIZE * 0.5))))
        ang_rad = np.deg2rad(kp[3])
        color = (130, 235, 16) if idx < 60 else (255, 210, 0)
        cv2.circle(out, (x, y), r, color, 1, cv2.LINE_AA)
        ex = int(round(x + np.cos(ang_rad) * r))
        ey = int(round(y + np.sin(ang_rad) * r))
        cv2.line(out, (x, y), (ex, ey), color, 1, cv2.LINE_AA)

    # Label jumlah titik unik di sudut kiri atas
    cv2.rectangle(out, (8, 8), (245, 36), (15, 23, 42), -1)
    cv2.putText(
        out,
        f"{feat.get('num_keypoints', 0)} Titik Unik SIFT Terdeteksi",
        (16, 27),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.48,
        (110, 231, 183),
        1,
        cv2.LINE_AA,
    )
    return bgr_to_data_uri(out)


def render_match_pair_canvas(
    ref_source: Union[str, bytes, np.ndarray, Image.Image],
    scan_source: Union[str, bytes, np.ndarray, Image.Image],
    matches: List[Dict[str, Any]],
    ref_caption: str = "ACUAN DI POHON",
    scan_caption: str = "SCAN KAMERA PABRIK",
) -> str:
    """
    Membuat gambar bukti berdampingan: Foto Acuan Pohon (Kiri) vs Foto Scan Pabrik (Kanan)
    dengan garis penghubung titik-titik unik SIFT yang lolos uji geometri RANSAC.
    """
    ref_bgr, _ = standardize_canvas_bgr(decode_to_bgr(ref_source), CANVAS_SIZE)
    scan_bgr, _ = standardize_canvas_bgr(decode_to_bgr(scan_source), CANVAS_SIZE)

    gap = 20
    header_h = 36
    total_w = CANVAS_SIZE * 2 + gap
    total_h = CANVAS_SIZE + header_h

    canvas = np.zeros((total_h, total_w, 3), dtype=np.uint8)
    canvas[:, :] = (245, 247, 250)  # Putih abu lembut BGR
    canvas[:header_h, :CANVAS_SIZE] = (232, 245, 233)
    canvas[:header_h, CANVAS_SIZE + gap :] = (235, 242, 250)

    canvas[header_h:, :CANVAS_SIZE] = ref_bgr
    canvas[header_h:, CANVAS_SIZE + gap :] = scan_bgr

    cv2.putText(
        canvas,
        ref_caption[:44],
        (10, 24),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.48,
        (22, 101, 52),
        1,
        cv2.LINE_AA,
    )
    cv2.putText(
        canvas,
        scan_caption[:44],
        (CANVAS_SIZE + gap + 10, 24),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.48,
        (30, 58, 138),
        1,
        cv2.LINE_AA,
    )

    # Gambar maksimal 55 garis titik cocok terkuat agar jelas dilihat
    overlay = canvas.copy()
    for idx, m in enumerate(matches[:55]):
        rx = int(round(m["ref_pt"][0] * CANVAS_SIZE))
        ry = int(round(m["ref_pt"][1] * CANVAS_SIZE)) + header_h
        sx = int(round(m["scan_pt"][0] * CANVAS_SIZE)) + CANVAS_SIZE + gap
        sy = int(round(m["scan_pt"][1] * CANVAS_SIZE)) + header_h

        conf = float(m.get("confidence", 0.75))
        # Hijau emerald terang untuk kecocokan sangat kuat, cyan/kuning untuk sedang
        if conf >= 0.78:
            col = (130, 240, 20)
        elif conf >= 0.65:
            col = (245, 220, 10)
        else:
            col = (30, 195, 255)

        cv2.line(overlay, (rx, ry), (sx, sy), col, 2 if idx < 20 else 1, cv2.LINE_AA)
        cv2.circle(overlay, (rx, ry), 4, col, -1, cv2.LINE_AA)
        cv2.circle(overlay, (sx, sy), 4, col, -1, cv2.LINE_AA)
        cv2.circle(overlay, (rx, ry), 5, (15, 23, 42), 1, cv2.LINE_AA)
        cv2.circle(overlay, (sx, sy), 5, (15, 23, 42), 1, cv2.LINE_AA)

    blended = cv2.addWeighted(overlay, 0.85, canvas, 0.15, 0)
    return bgr_to_data_uri(blended, quality=91)


def render_uniqueness_heatmap(
    scan_source: Union[str, bytes, np.ndarray, Image.Image],
    matches: List[Dict[str, Any]],
    scan_feat: Dict[str, Any],
) -> str:
    """
    Membuat Heatmap Lokasi Keunikan di atas foto scan pabrik.
    Area merah/kuning terang menunjukkan zona pada tandan dengan konsentrasi
    titik unik terverifikasi paling tinggi.
    """
    scan_bgr, _ = standardize_canvas_bgr(decode_to_bgr(scan_source), CANVAS_SIZE)
    heat = np.zeros((CANVAS_SIZE, CANVAS_SIZE), dtype=np.float32)

    yy, xx = np.mgrid[0:CANVAS_SIZE, 0:CANVAS_SIZE].astype(np.float32)

    if len(matches) > 0:
        for m in matches:
            cx = m["scan_pt"][0] * CANVAS_SIZE
            cy = m["scan_pt"][1] * CANVAS_SIZE
            sigma = max(18.0, min(42.0, m.get("size", 0.04) * CANVAS_SIZE * 1.4 + 22.0))
            weight = float(m.get("confidence", 0.8))
            gauss = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2.0 * sigma * sigma))
            heat += gauss * weight
        title_txt = f"HEATMAP ZONA COCOK ({len(matches)} TITIK UNIK)"
    else:
        # Jika tidak cocok, tampilkan distribusi titik tekstur mentah dengan intensitas rendah
        for kp in scan_feat.get("keypoints", [])[:80]:
            cx = kp[0] * CANVAS_SIZE
            cy = kp[1] * CANVAS_SIZE
            gauss = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2.0 * 18.0 * 18.0))
            heat += gauss * 0.25
        title_txt = "TIDAK ADA ZONA KECOCOKAN GEOMETRIS"

    max_v = float(np.max(heat))
    if max_v > 1e-6:
        norm_scale = 1.0 if len(matches) > 0 else 0.38
        heat_norm = np.clip((heat / max_v) * norm_scale, 0.0, 1.0)
    else:
        heat_norm = heat

    heat_u8 = (heat_norm * 255.0).astype(np.uint8)
    cmap = cv2.applyColorMap(heat_u8, cv2.COLORMAP_JET)

    # Masking halus sehingga latar tanpa titik unik tetap menampilkan foto asli dengan jelas
    alpha = np.clip(heat_norm * 0.68, 0.0, 0.68)[:, :, None]
    out = (scan_bgr.astype(np.float32) * (1.0 - alpha) + cmap.astype(np.float32) * alpha).astype(np.uint8)

    # Tandai titik pusat keunikan di atas heatmap
    for m in matches[:40]:
        px = int(round(m["scan_pt"][0] * CANVAS_SIZE))
        py = int(round(m["scan_pt"][1] * CANVAS_SIZE))
        cv2.circle(out, (px, py), 3, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.circle(out, (px, py), 4, (0, 0, 0), 1, cv2.LINE_AA)

    cv2.rectangle(out, (8, 8), (335, 36), (15, 23, 42), -1)
    cv2.putText(
        out,
        title_txt,
        (15, 27),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.46,
        (253, 224, 71) if len(matches) > 0 else (248, 113, 113),
        1,
        cv2.LINE_AA,
    )
    return bgr_to_data_uri(out, quality=90)
