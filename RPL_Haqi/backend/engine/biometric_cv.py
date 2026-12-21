"""
Biometric Computer Vision Engine untuk Traceability Tandan Buah Segar (TBS) Sawit.

Mengekstrak 4 modalitas fitur unik yang tahan perubahan rotasi, skala, dan pencahayaan
antara lokasi Panen (TPH/Kebun) dan lokasi Pabrik (PKS/Loading Ramp):
1. Tekstur Penampang Gagang & Konstelasi Duri Spikelet (Rotation-Invariant LBP + Radial Gradient)
2. Morfologi & Asimetri Siluet Tandan (Fourier Radial Contour Descriptors + Momen Bentuk)
3. Peta Distribusi Fraksi Warna Tahan Cahaya (Normalized Opponent Chromaticity Rings)
4. Titik Unik Lokal / Local Keypoints (Oriented RootSIFT-like Patch Descriptors + 2D Similarity RANSAC)
"""

from __future__ import annotations

import io
import json
import math
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
from PIL import Image, ImageFilter

STD_SIZE = 384


def _load_pil_rgb(source: Union[str, bytes, Image.Image]) -> Image.Image:
    if isinstance(source, Image.Image):
        img = source
    elif isinstance(source, (bytes, bytearray)):
        img = Image.open(io.BytesIO(source))
    else:
        img = Image.open(source)
    return img.convert("RGB")


def _box_blur_2d(arr: np.ndarray, radius: int) -> np.ndarray:
    """Separable 2D box blur cepat murni dengan NumPy."""
    if radius <= 0:
        return arr
    k = 2 * radius + 1
    padded_h = np.pad(arr, ((0, 0), (radius, radius)), mode="reflect")
    csum_h = np.cumsum(padded_h, axis=1, dtype=np.float64)
    blur_h = (csum_h[:, k - 1 :] - np.pad(csum_h[:, :-k], ((0, 0), (1, 0)))) / k

    padded_v = np.pad(blur_h, ((radius, radius), (0, 0)), mode="reflect")
    csum_v = np.cumsum(padded_v, axis=0, dtype=np.float64)
    blur_v = (csum_v[k - 1 :, :] - np.pad(csum_v[:-k, :], ((1, 0), (0, 0)))) / k
    return blur_v.astype(np.float32)


def _gaussian_approx_2d(arr: np.ndarray, radius: int) -> np.ndarray:
    """2-pass separable box blur sebagai pendekatan Gaussian blur halus."""
    return _box_blur_2d(_box_blur_2d(arr, radius), max(1, radius // 2))


def _l2_normalize(vec: np.ndarray, eps: float = 1e-8) -> np.ndarray:
    norm = float(np.linalg.norm(vec))
    if norm < eps:
        return np.zeros_like(vec, dtype=np.float32)
    return (vec / norm).astype(np.float32)


def preprocess_tbs_image(source: Union[str, bytes, Image.Image]) -> Dict[str, Any]:
    """
    Standarisasi ukuran citra ke kanvas persegi STD_SIZE x STD_SIZE,
    normalisasi kontras lokal (tahan beda sinar matahari kebun vs lampu pabrik),
    dan segmentasi mask objek tandan buah sawit.
    """
    pil_orig = _load_pil_rgb(source)
    orig_w, orig_h = pil_orig.size

    scale = STD_SIZE / max(orig_w, orig_h)
    new_w = max(16, int(round(orig_w * scale)))
    new_h = max(16, int(round(orig_h * scale)))
    resized = pil_orig.resize((new_w, new_h), Image.Resampling.BILINEAR)

    # Kanvas persegi dengan padding warna tepi rata-rata agar tidak muncul garis artifisial
    arr_res = np.asarray(resized, dtype=np.float32) / 255.0
    border_pixels = np.concatenate(
        [arr_res[0, :], arr_res[-1, :], arr_res[:, 0], arr_res[:, -1]], axis=0
    )
    bg_color = np.median(border_pixels, axis=0)

    canvas = np.ones((STD_SIZE, STD_SIZE, 3), dtype=np.float32) * bg_color[None, None, :]
    pad_x = (STD_SIZE - new_w) // 2
    pad_y = (STD_SIZE - new_h) // 2
    canvas[pad_y : pad_y + new_h, pad_x : pad_x + new_w] = arr_res

    # Grayscale & Local Contrast Normalization (LCN - setara CLAHE lokal)
    gray = 0.299 * canvas[:, :, 0] + 0.587 * canvas[:, :, 1] + 0.114 * canvas[:, :, 2]
    local_mean = _gaussian_approx_2d(gray, radius=14)
    local_var = _gaussian_approx_2d((gray - local_mean) ** 2, radius=14)
    local_std = np.sqrt(np.maximum(local_var, 1e-4))
    gray_lcn = np.clip((gray - local_mean) / (local_std + 0.06), -3.0, 3.0)
    gray_lcn = (gray_lcn + 3.0) / 6.0  # Skala [0, 1]

    # Gradien Sobel pada citra yang sudah dinormalisasi kontrasnya
    gx = np.zeros_like(gray_lcn)
    gy = np.zeros_like(gray_lcn)
    gx[:, 1:-1] = (
        gray_lcn[:, 2:] - gray_lcn[:, :-2]
    ) * 0.5
    gy[1:-1, :] = (
        gray_lcn[2:, :] - gray_lcn[:-2, :]
    ) * 0.5
    grad_mag = np.hypot(gx, gy)
    grad_ang = np.arctan2(gy, gx)  # [-pi, pi]

    # Segmentasi Foreground TBS (gabungan perbedaan latar tepi + saturasi + kepadatan tekstur duri)
    color_diff = np.linalg.norm(canvas - bg_color[None, None, :], axis=2)
    max_c = np.max(canvas, axis=2)
    min_c = np.min(canvas, axis=2)
    saturation = (max_c - min_c) / (max_c + 1e-4)
    tex_energy = _gaussian_approx_2d(grad_mag, radius=9)

    yy, xx = np.mgrid[0:STD_SIZE, 0:STD_SIZE].astype(np.float32)
    dist_center = np.hypot(xx - STD_SIZE * 0.5, yy - STD_SIZE * 0.5) / (STD_SIZE * 0.5)
    spatial_prior = np.clip(1.15 - 0.55 * (dist_center ** 2), 0.2, 1.0)

    salience = (0.45 * color_diff + 0.25 * saturation + 1.4 * tex_energy) * spatial_prior
    salience_smooth = _gaussian_approx_2d(salience, radius=7)

    # Valid area hanya di dalam gambar asli (bukan area letterbox)
    valid_box = np.zeros((STD_SIZE, STD_SIZE), dtype=bool)
    margin = 4
    valid_box[
        pad_y + margin : pad_y + new_h - margin,
        pad_x + margin : pad_x + new_w - margin,
    ] = True

    thresh = float(np.percentile(salience_smooth[valid_box], 42))
    mask = (salience_smooth > thresh) & valid_box

    # Fallback elips tengah bila gambar sangat memenuhi frame penuh
    if int(np.sum(mask)) < int(0.08 * STD_SIZE * STD_SIZE):
        mask = (dist_center < 0.78) & valid_box

    # Hitung centroid & sumbu utama inersia (Principal Axis)
    ys, xs = np.nonzero(mask)
    cx = float(np.mean(xs))
    cy = float(np.mean(ys))
    dx = xs.astype(np.float32) - cx
    dy = ys.astype(np.float32) - cy

    cov_xx = float(np.mean(dx * dx)) + 1e-5
    cov_yy = float(np.mean(dy * dy)) + 1e-5
    cov_xy = float(np.mean(dx * dy))
    principal_angle = 0.5 * math.atan2(2.0 * cov_xy, cov_xx - cov_yy)

    trace = cov_xx + cov_yy
    det = max(0.0, cov_xx * cov_yy - cov_xy * cov_xy)
    disc = math.sqrt(max(0.0, trace * trace * 0.25 - det))
    eig1 = max(1e-4, trace * 0.5 + disc)
    eig2 = max(1e-4, trace * 0.5 - disc)
    aspect_ratio = math.sqrt(eig1 / eig2)
    eq_radius = math.sqrt(len(xs) / math.pi)

    canvas_pil = Image.fromarray(np.clip(canvas * 255.0, 0, 255).astype(np.uint8))

    return {
        "canvas": canvas,
        "canvas_pil": canvas_pil,
        "gray": gray,
        "gray_lcn": gray_lcn,
        "gx": gx,
        "gy": gy,
        "grad_mag": grad_mag,
        "grad_ang": grad_ang,
        "mask": mask,
        "valid_box": valid_box,
        "cx": cx,
        "cy": cy,
        "principal_angle": principal_angle,
        "aspect_ratio": aspect_ratio,
        "eq_radius": eq_radius,
    }


# Peta tabel Rotation-Invariant 8-bit LBP (minimum dari 8 pergeseran bit melingkar -> 36 kode unik)
def _build_ri_lbp_lut() -> Tuple[np.ndarray, int]:
    lut = np.zeros(256, dtype=np.int32)
    unique_codes: Dict[int, int] = {}
    for val in range(256):
        min_rot = val
        curr = val
        for _ in range(7):
            curr = ((curr >> 1) | ((curr & 1) << 7)) & 0xFF
            if curr < min_rot:
                min_rot = curr
        if min_rot not in unique_codes:
            unique_codes[min_rot] = len(unique_codes)
        lut[val] = unique_codes[min_rot]
    return lut, len(unique_codes)


_RI_LBP_LUT, _RI_LBP_BINS = _build_ri_lbp_lut()  # 36 bins


def _extract_stalk_and_spikelet_texture(prep: Dict[str, Any]) -> np.ndarray:
    """
    Fitur 1: Tekstur Penampang Gagang (Inti) & Konstelasi Duri Spikelet.
    Menggunakan Rotation-Invariant LBP + Histogram Orientasi Gradien Relatif-Radial
    pada 3 cincin konsentris dari pusat tandan ke tepi tandan -> 100% tahan rotasi 2D!
    """
    img = prep["gray_lcn"]
    gx, gy, mag = prep["gx"], prep["gy"], prep["grad_mag"]
    mask = prep["mask"]
    cx, cy, r_eq = prep["cx"], prep["cy"], max(20.0, prep["eq_radius"])

    # Hitung 8-neighbor LBP pada radius 2 piksel (menangkap serat gagang & tekstur duri)
    r = 2
    center = img[r:-r, r:-r]
    offsets = [(-r, 0), (-r, r), (0, r), (r, r), (r, 0), (r, -r), (0, -r), (-r, -r)]
    lbp_code = np.zeros(center.shape, dtype=np.int32)
    for bit_idx, (dy, dx) in enumerate(offsets):
        neigh = img[r + dy : img.shape[0] - r + dy, r + dx : img.shape[1] - r + dx]
        lbp_code |= ((neigh >= center).astype(np.int32) << bit_idx)

    ri_lbp = _RI_LBP_LUT[lbp_code]

    yy, xx = np.mgrid[r : img.shape[0] - r, r : img.shape[1] - r].astype(np.float32)
    rel_x = xx - cx
    rel_y = yy - cy
    radial_dist = np.hypot(rel_x, rel_y) / r_eq
    radial_ang = np.arctan2(rel_y, rel_x)

    # Sudut gradien relatif terhadap arah radial dari pusat tandan (tahan rotasi penuh!)
    g_ang = np.arctan2(gy[r:-r, r:-r], gx[r:-r, r:-r])
    rel_ang = (g_ang - radial_ang + math.pi) % (2.0 * math.pi)  # [0, 2*pi)
    g_weight = mag[r:-r, r:-r]
    sub_mask = mask[r:-r, r:-r]

    feats: List[np.ndarray] = []
    ring_bounds = [(0.0, 0.38), (0.38, 0.75), (0.75, 1.25)]
    for r_min, r_max in ring_bounds:
        ring_m = sub_mask & (radial_dist >= r_min) & (radial_dist < r_max)
        if int(np.sum(ring_m)) < 15:
            ring_m = (radial_dist >= r_min) & (radial_dist < r_max)

        # Histogram 36-bin Rotation-Invariant LBP
        lbp_hist = np.bincount(ri_lbp[ring_m], minlength=_RI_LBP_BINS).astype(np.float32)
        lbp_hist = _l2_normalize(np.sqrt(lbp_hist + 1e-6))

        # Histogram 12-bin Radial-Relative Gradient Orientation
        ang_hist, _ = np.histogram(
            rel_ang[ring_m],
            bins=12,
            range=(0.0, 2.0 * math.pi),
            weights=g_weight[ring_m],
        )
        ang_hist = _l2_normalize(np.sqrt(ang_hist.astype(np.float32) + 1e-6))
        feats.extend([lbp_hist, ang_hist])

    return _l2_normalize(np.concatenate(feats))


def _extract_macro_morphology(prep: Dict[str, Any]) -> np.ndarray:
    """
    Fitur 2: Morfologi Makro & Lekukan Asimetris Tandan (bekas jepitan pelepah & bentuk gagang).
    Menggunakan magnitudo Fourier Descriptors dari profil kontur radial r(theta)
    yang secara matematis tahan terhadap rotasi, skala, dan pergeseran posisi.
    """
    mask = prep["mask"]
    cx, cy = prep["cx"], prep["cy"]
    ys, xs = np.nonzero(mask)
    dx = xs.astype(np.float32) - cx
    dy = ys.astype(np.float32) - cy
    dists = np.hypot(dx, dy)
    angs = (np.arctan2(dy, dx) + math.pi) % (2.0 * math.pi)

    num_sectors = 64
    sector_idx = np.clip(
        (angs / (2.0 * math.pi) * num_sectors).astype(np.int32), 0, num_sectors - 1
    )
    radial_profile = np.zeros(num_sectors, dtype=np.float32)
    mean_r = max(10.0, float(np.mean(dists)))
    for s in range(num_sectors):
        s_dists = dists[sector_idx == s]
        if len(s_dists) > 0:
            radial_profile[s] = float(np.percentile(s_dists, 95))
        else:
            radial_profile[s] = mean_r

    norm_profile = radial_profile / (float(np.mean(radial_profile)) + 1e-6)
    fft_mag = np.abs(np.fft.rfft(norm_profile)).astype(np.float32)  # 33 koefisien

    # Tambahkan rasio aspek & statistik bentuk tahan rotasi
    shape_stats = np.array(
        [
            min(3.0, prep["aspect_ratio"]) / 3.0,
            float(np.std(norm_profile)),
            float(np.percentile(norm_profile, 90) - np.percentile(norm_profile, 10)),
            float(np.mean((dists / mean_r) ** 2)) * 0.5,
        ],
        dtype=np.float32,
    )
    return _l2_normalize(np.concatenate([fft_mag[1:29], shape_stats * 1.5]))


def _extract_chromatic_fraction(prep: Dict[str, Any]) -> np.ndarray:
    """
    Fitur 3: Peta Distribusi Fraksi Warna Spasial Tahan Pencahayaan.
    Memisahkan kromatisitas (warna fraksi mentah hitam/ungu vs matang oranye/merah vs gagang hijau/coklat)
    dari kecerahan lampu/matahari pada 3 zona radial tandan.
    """
    canvas = prep["canvas"]
    mask = prep["mask"]
    cx, cy, r_eq = prep["cx"], prep["cy"], max(20.0, prep["eq_radius"])

    yy, xx = np.mgrid[0:STD_SIZE, 0:STD_SIZE].astype(np.float32)
    radial_dist = np.hypot(xx - cx, yy - cy) / r_eq

    rgb_sum = np.sum(canvas, axis=2) + 1e-4
    r_chr = canvas[:, :, 0] / rgb_sum
    g_chr = canvas[:, :, 1] / rgb_sum
    rg_opp = (canvas[:, :, 0] - canvas[:, :, 1]) / rgb_sum
    yb_opp = (0.5 * (canvas[:, :, 0] + canvas[:, :, 1]) - canvas[:, :, 2]) / rgb_sum

    feats: List[np.ndarray] = []
    for r_min, r_max in [(0.0, 0.4), (0.4, 0.8), (0.8, 1.3)]:
        rm = mask & (radial_dist >= r_min) & (radial_dist < r_max)
        if int(np.sum(rm)) < 15:
            rm = (radial_dist >= r_min) & (radial_dist < r_max)

        h1, _ = np.histogram(r_chr[rm], bins=8, range=(0.15, 0.70))
        h2, _ = np.histogram(g_chr[rm], bins=8, range=(0.15, 0.60))
        h3, _ = np.histogram(rg_opp[rm], bins=8, range=(-0.35, 0.45))
        h4, _ = np.histogram(yb_opp[rm], bins=8, range=(-0.25, 0.45))
        ring_vec = np.concatenate([h1, h2, h3, h4]).astype(np.float32)
        feats.append(_l2_normalize(np.sqrt(ring_vec + 1e-6)))

    return _l2_normalize(np.concatenate(feats))


def _bilinear_sample(img: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    """Sampling piksel sub-pixel ter-vektorisasi untuk ekstraksi patch ter-rotasi."""
    h, w = img.shape
    xs_c = np.clip(xs, 0.0, w - 1.001)
    ys_c = np.clip(ys, 0.0, h - 1.001)

    x0 = np.floor(xs_c).astype(np.int32)
    y0 = np.floor(ys_c).astype(np.int32)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)

    wx = xs_c - x0
    wy = ys_c - y0

    val = (
        (1.0 - wx) * (1.0 - wy) * img[y0, x0]
        + wx * (1.0 - wy) * img[y0, x1]
        + (1.0 - wx) * wy * img[y1, x0]
        + wx * wy * img[y1, x1]
    )
    return val.astype(np.float32)


def _extract_unique_keypoints(
    prep: Dict[str, Any], max_keypoints: int = 220
) -> Tuple[List[Dict[str, Any]], np.ndarray]:
    """
    Fitur 4: Deteksi Titik Unik Lokal (Potongan Gagang, Ujung Duri Spikelet, Celah Buah)
    beserta Deskriptor Oriented RootSIFT-lite 128-dimensi (mendukung SIFT 80% multi-orientation peak)
    yang tahan rotasi ekstrem & perubahan bayangan pencahayaan.
    """
    gray_lcn = prep["gray_lcn"]
    gx, gy, mag, ang = prep["gx"], prep["gy"], prep["grad_mag"], prep["grad_ang"]
    valid_box = prep["valid_box"]
    mask = prep["mask"]
    cx, cy, r_eq = prep["cx"], prep["cy"], max(20.0, prep["eq_radius"])

    # Harris-Stephens Corner + DoG Blob Response
    ixx = _gaussian_approx_2d(gx * gx, radius=2)
    iyy = _gaussian_approx_2d(gy * gy, radius=2)
    ixy = _gaussian_approx_2d(gx * gy, radius=2)
    harris = (ixx * iyy - ixy * ixy) - 0.04 * ((ixx + iyy) ** 2)

    dog = np.abs(_gaussian_approx_2d(gray_lcn, radius=2) - _gaussian_approx_2d(gray_lcn, radius=5))
    score_map = np.maximum(0.0, harris) * 18.0 + dog * 0.35

    border = 20
    roi = np.zeros_like(valid_box)
    roi[border : STD_SIZE - border, border : STD_SIZE - border] = True
    dilated_mask = _box_blur_2d(mask.astype(np.float32), radius=10) > 0.08
    roi = roi & valid_box & dilated_mask
    score_map = np.where(roi, score_map, 0.0)

    # Non-Maximum Suppression (NMS) dengan jendela 7x7 agar titik fitur tersebar rapat & merata
    nms_radius = 3
    thresh_kp = float(np.percentile(score_map[roi], 70)) if np.any(roi) else 0.0
    cand_ys, cand_xs = np.nonzero(score_map > thresh_kp)
    cand_scores = score_map[cand_ys, cand_xs]
    order = np.argsort(-cand_scores)

    suppressed = np.zeros((STD_SIZE, STD_SIZE), dtype=bool)
    selected_pts: List[Tuple[int, int, float]] = []
    for idx in order:
        y = int(cand_ys[idx])
        x = int(cand_xs[idx])
        if suppressed[y, x]:
            continue
        selected_pts.append((x, y, float(cand_scores[idx])))
        y0 = max(0, y - nms_radius)
        y1 = min(STD_SIZE, y + nms_radius + 1)
        x0 = max(0, x - nms_radius)
        x1 = min(STD_SIZE, x + nms_radius + 1)
        suppressed[y0:y1, x0:x1] = True
        if len(selected_pts) >= max_keypoints:
            break

    if not selected_pts:
        return [], np.zeros((0, 128), dtype=np.float32)

    # Hitung orientasi dominan lokal tiap keypoint + SIFT 80% secondary peak rule
    win_r = 6
    wy, wx = np.mgrid[-win_r : win_r + 1, -win_r : win_r + 1].astype(np.float32)
    gauss_w = np.exp(-(wx * wx + wy * wy) / (2.0 * (win_r * 0.55) ** 2))

    keypoints_meta: List[Dict[str, Any]] = []
    oriented_entries: List[Tuple[int, int, float]] = []

    for x, y, sc in selected_pts:
        patch_mag = mag[y - win_r : y + win_r + 1, x - win_r : x + win_r + 1] * gauss_w
        patch_ang = (ang[y - win_r : y + win_r + 1, x - win_r : x + win_r + 1] + math.pi) % (2.0 * math.pi)
        hist, _ = np.histogram(patch_ang, bins=36, range=(0.0, 2.0 * math.pi), weights=patch_mag)
        hist_s = 0.25 * np.roll(hist, -1) + 0.5 * hist + 0.25 * np.roll(hist, 1)
        max_h = float(np.max(hist_s))
        if max_h <= 1e-8:
            continue

        # Ambil puncak lokal >= 80% dari puncak tertinggi (maksimal 2 orientasi per titik)
        peaks: List[Tuple[float, int]] = []
        for b_idx in range(36):
            prev_v = hist_s[(b_idx - 1) % 36]
            next_v = hist_s[(b_idx + 1) % 36]
            curr_v = hist_s[b_idx]
            if curr_v >= prev_v and curr_v >= next_v and curr_v >= 0.80 * max_h:
                peaks.append((float(curr_v), b_idx))
        peaks.sort(reverse=True)
        if not peaks:
            peaks = [(max_h, int(np.argmax(hist_s)))]

        r_norm = math.hypot(x - cx, y - cy) / r_eq
        if r_norm < 0.36:
            zone = "gagang_inti"
            label = "Serat/Potongan Gagang & Inti"
        elif r_norm < 0.82:
            zone = "duri_spikelet"
            label = "Konstelasi Duri Spikelet & Celah Buah"
        else:
            zone = "kontur_lekukan"
            label = "Siluet & Lekukan Makro Tandan"

        for _, b_idx in peaks[:2]:
            # Sub-bin parabolic interpolation untuk presisi sudut orientasi
            v_l = float(hist_s[(b_idx - 1) % 36])
            v_c = float(hist_s[b_idx])
            v_r = float(hist_s[(b_idx + 1) % 36])
            denom = v_l - 2.0 * v_c + v_r
            offset = 0.5 * (v_l - v_r) / denom if abs(denom) > 1e-6 else 0.0
            offset = max(-0.5, min(0.5, offset))
            theta = ((b_idx + 0.5 + offset) % 36.0) * (2.0 * math.pi / 36.0) - math.pi

            oriented_entries.append((x, y, theta))
            keypoints_meta.append(
                {
                    "x": round(x / STD_SIZE, 4),
                    "y": round(y / STD_SIZE, 4),
                    "px": x,
                    "py": y,
                    "angle": round(float(theta), 4),
                    "score": round(sc, 5),
                    "zone": zone,
                    "label": label,
                }
            )

    if not oriented_entries:
        return [], np.zeros((0, 128), dtype=np.float32)

    n_kp = len(oriented_entries)
    kp_angles = np.array([e[2] for e in oriented_entries], dtype=np.float32)
    grid_1d = np.linspace(-10.5, 10.5, 16, dtype=np.float32)
    gy_loc, gx_loc = np.meshgrid(grid_1d, grid_1d, indexing="ij")

    cos_t = np.cos(kp_angles)[:, None, None]
    sin_t = np.sin(kp_angles)[:, None, None]
    kpx = np.array([e[0] for e in oriented_entries], dtype=np.float32)[:, None, None]
    kpy = np.array([e[1] for e in oriented_entries], dtype=np.float32)[:, None, None]

    sample_x = kpx + cos_t * gx_loc[None, :, :] - sin_t * gy_loc[None, :, :]
    sample_y = kpy + sin_t * gx_loc[None, :, :] + cos_t * gy_loc[None, :, :]

    patches = _bilinear_sample(gray_lcn, sample_x, sample_y)  # (N, 16, 16)

    # Gradien di dalam koordinat lokal patch (otomatis ter-align dengan orientasi keypoint!)
    pgx = np.zeros_like(patches)
    pgy = np.zeros_like(patches)
    pgx[:, :, 1:-1] = patches[:, :, 2:] - patches[:, :, :-2]
    pgx[:, :, 0] = patches[:, :, 1] - patches[:, :, 0]
    pgx[:, :, -1] = patches[:, :, -1] - patches[:, :, -2]

    pgy[:, 1:-1, :] = patches[:, 2:, :] - patches[:, :-2, :]
    pgy[:, 0, :] = patches[:, 1, :] - patches[:, 0, :]
    pgy[:, -1, :] = patches[:, -1, :] - patches[:, -2, :]

    pmag = np.hypot(pgx, pgy)
    pang = (np.arctan2(pgy, pgx) + math.pi) % (2.0 * math.pi)  # [0, 2*pi)

    # Bobot Gaussian spasial pada patch 16x16
    patch_gauss = np.exp(-(gx_loc ** 2 + gy_loc ** 2) / (2.0 * 7.5 ** 2))[None, :, :]
    pmag = pmag * patch_gauss

    # Soft orientation binning ke 8 arah per sel 4x4 -> (N, 4, 4, 8) = 128-dim
    bin_f = pang / (2.0 * math.pi) * 8.0
    bin0 = np.floor(bin_f).astype(np.int32) % 8
    bin1 = (bin0 + 1) % 8
    frac = bin_f - np.floor(bin_f)

    descriptors = np.zeros((n_kp, 4, 4, 8), dtype=np.float32)
    for cy_idx in range(4):
        for cx_idx in range(4):
            sub_mag = pmag[:, cy_idx * 4 : (cy_idx + 1) * 4, cx_idx * 4 : (cx_idx + 1) * 4]
            sub_b0 = bin0[:, cy_idx * 4 : (cy_idx + 1) * 4, cx_idx * 4 : (cx_idx + 1) * 4]
            sub_b1 = bin1[:, cy_idx * 4 : (cy_idx + 1) * 4, cx_idx * 4 : (cx_idx + 1) * 4]
            sub_fr = frac[:, cy_idx * 4 : (cy_idx + 1) * 4, cx_idx * 4 : (cx_idx + 1) * 4]

            w0 = sub_mag * (1.0 - sub_fr)
            w1 = sub_mag * sub_fr
            for b in range(8):
                descriptors[:, cy_idx, cx_idx, b] = np.sum(
                    np.where(sub_b0 == b, w0, 0.0) + np.where(sub_b1 == b, w1, 0.0),
                    axis=(1, 2),
                )

    desc_flat = descriptors.reshape(n_kp, 128)
    # Normalisasi SIFT (L2 -> clip 0.2 -> L2 -> RootSIFT)
    norms = np.linalg.norm(desc_flat, axis=1, keepdims=True) + 1e-8
    desc_flat = np.minimum(desc_flat / norms, 0.2)
    norms2 = np.linalg.norm(desc_flat, axis=1, keepdims=True) + 1e-8
    desc_flat = desc_flat / norms2
    # RootSIFT meningkatkan akurasi pencocokan histogram tekstur secara signifikan
    desc_rootsift = np.sqrt(np.maximum(desc_flat, 0.0))
    norms3 = np.linalg.norm(desc_rootsift, axis=1, keepdims=True) + 1e-8
    desc_rootsift = (desc_rootsift / norms3).astype(np.float32)

    return keypoints_meta, desc_rootsift


def extract_tbs_signature(source: Union[str, bytes, Image.Image]) -> Dict[str, Any]:
    """
    Ekstraksi seluruh Visual Fingerprint TBS untuk disimpan saat Panen (TPH)
    atau dicocokkan saat Scan Ulang di Pabrik (PKS).
    """
    prep = preprocess_tbs_image(source)
    tex_vec = _extract_stalk_and_spikelet_texture(prep)
    morph_vec = _extract_macro_morphology(prep)
    color_vec = _extract_chromatic_fraction(prep)
    keypoints, descriptors = _extract_unique_keypoints(prep, max_keypoints=220)

    # Simpan peta struktur LCN ringkas (96x96) untuk verifikasi korelasi struktural ter-align RANSAC
    lcn_pil = Image.fromarray(np.clip(prep["gray_lcn"] * 255.0, 0, 255).astype(np.uint8)).resize(
        (96, 96), Image.Resampling.BILINEAR
    )
    struct_grid_96 = np.round(np.asarray(lcn_pil, dtype=np.float32) / 255.0, 3).tolist()

    # Global fused vector untuk pencarian cepat di ribuan kandidat
    global_vec = _l2_normalize(
        np.concatenate([tex_vec * 1.25, morph_vec * 0.95, color_vec * 0.85])
    )

    zone_counts = {
        "gagang_inti": sum(1 for k in keypoints if k["zone"] == "gagang_inti"),
        "duri_spikelet": sum(1 for k in keypoints if k["zone"] == "duri_spikelet"),
        "kontur_lekukan": sum(1 for k in keypoints if k["zone"] == "kontur_lekukan"),
    }

    return {
        "engine": "biometric_cv_v1",
        "global_vec": global_vec.tolist(),
        "texture_vec": tex_vec.tolist(),
        "morphology_vec": morph_vec.tolist(),
        "chromatic_vec": color_vec.tolist(),
        "keypoints": keypoints,
        "descriptors": np.round(descriptors, 4).tolist(),
        "struct_grid_96": struct_grid_96,
        "summary": {
            "total_unique_keypoints": len(keypoints),
            "zone_counts": zone_counts,
            "aspect_ratio": round(prep["aspect_ratio"], 3),
            "principal_angle_deg": round(math.degrees(prep["principal_angle"]), 1),
            "centroid": [round(prep["cx"] / STD_SIZE, 4), round(prep["cy"] / STD_SIZE, 4)],
            "eq_radius_norm": round(prep["eq_radius"] / STD_SIZE, 4),
        },
        "_prep": prep,  # Hanya untuk visualisasi langsung, tidak disimpan ke DB
    }


def serialize_signature(sig: Dict[str, Any]) -> str:
    """Serialisasi signature ke JSON tanpa cache gambar sementara."""
    clean = {k: v for k, v in sig.items() if not k.startswith("_")}
    return json.dumps(clean)


def deserialize_signature(payload: Union[str, Dict[str, Any]]) -> Dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    return json.loads(payload)


def _match_keypoints_ransac(
    kps1: List[Dict[str, Any]],
    desc1: np.ndarray,
    kps2: List[Dict[str, Any]],
    desc2: np.ndarray,
) -> Dict[str, Any]:
    """
    Mencocokkan titik-titik unik lokal antara foto Panen (1) dan foto Pabrik (2)
    menggunakan Mutual Nearest Neighbor + Ratio Test + Orientation-Consistent 2D Similarity RANSAC
    (memverifikasi konsistensi posisi, skala, rotasi objek, DAN rotasi sudut fitur lokal).
    """
    empty_res = {
        "putative_count": 0,
        "inlier_count": 0,
        "inlier_ratio": 0.0,
        "estimated_rotation_deg": 0.0,
        "estimated_scale": 1.0,
        "transform_params": None,
        "matches": [],
        "zone_breakdown": {"gagang_inti": 0, "duri_spikelet": 0, "kontur_lekukan": 0},
    }
    if len(kps1) < 4 or len(kps2) < 4 or desc1.size == 0 or desc2.size == 0:
        return empty_res

    sim_mat = np.clip(desc1 @ desc2.T, -1.0, 1.0)
    dist_mat = np.sqrt(np.maximum(0.0, 2.0 - 2.0 * sim_mat))

    idx_sort_12 = np.argsort(dist_mat, axis=1)
    nn12 = idx_sort_12[:, 0]
    d1 = dist_mat[np.arange(len(kps1)), nn12]
    # Ambil tetangga ke-2 (atau ke-3 jika ke-2 berada di koordinat piksel yang sama karena multi-peak)
    d2 = dist_mat[np.arange(len(kps1)), idx_sort_12[:, min(2, len(kps2) - 1)]]
    nn21 = np.argmin(dist_mat, axis=0)

    putative_pairs: List[Tuple[int, int, float]] = []
    for i in range(len(kps1)):
        j = int(nn12[i])
        ratio = float(d1[i]) / (float(d2[i]) + 1e-6)
        is_mutual = int(nn21[j]) == i
        if (is_mutual and ratio < 0.94) or (ratio < 0.84):
            putative_pairs.append((i, j, float(sim_mat[i, j])))

    n_put = len(putative_pairs)
    if n_put < 3:
        empty_res["putative_count"] = n_put
        return empty_res

    pts1 = np.array([[kps1[i]["x"] * STD_SIZE, kps1[i]["y"] * STD_SIZE] for i, _, _ in putative_pairs], dtype=np.float32)
    pts2 = np.array([[kps2[j]["x"] * STD_SIZE, kps2[j]["y"] * STD_SIZE] for _, j, _ in putative_pairs], dtype=np.float32)
    ang1 = np.array([kps1[i]["angle"] for i, _, _ in putative_pairs], dtype=np.float32)
    ang2 = np.array([kps2[j]["angle"] for _, j, _ in putative_pairs], dtype=np.float32)

    # Semua pasangan hipotesis 2-titik (atau sampling deterministik hingga 450 hipotesis)
    rng = np.random.default_rng(42)
    n_iters = min(450, max(120, n_put * (n_put - 1) // 2))
    idx_a = rng.integers(0, n_put, size=n_iters)
    idx_b = (idx_a + rng.integers(1, n_put, size=n_iters)) % n_put

    v1 = pts1[idx_b] - pts1[idx_a]
    v2 = pts2[idx_b] - pts2[idx_a]
    len1_sq = np.sum(v1 * v1, axis=1)

    valid_hyp = len1_sq > 144.0  # Jarak pasangan titik > 12px
    best_inliers = np.zeros(n_put, dtype=bool)
    best_params = (1.0, 0.0, 0.0, 0.0)
    inlier_thresh = 11.5
    max_ang_err = math.radians(32.0)

    for m in np.nonzero(valid_hyp)[0]:
        denom = float(len1_sq[m])
        a = float(v1[m, 0] * v2[m, 0] + v1[m, 1] * v2[m, 1]) / denom
        b = float(v1[m, 0] * v2[m, 1] - v1[m, 1] * v2[m, 0]) / denom
        scale = math.hypot(a, b)
        if scale < 0.48 or scale > 2.1:
            continue

        hyp_rot = math.atan2(b, a)
        tx = float(pts2[idx_a[m], 0]) - (a * float(pts1[idx_a[m], 0]) - b * float(pts1[idx_a[m], 1]))
        ty = float(pts2[idx_a[m], 1]) - (b * float(pts1[idx_a[m], 0]) + a * float(pts1[idx_a[m], 1]))

        pred_x = a * pts1[:, 0] - b * pts1[:, 1] + tx
        pred_y = b * pts1[:, 0] + a * pts1[:, 1] + ty
        pos_err = np.hypot(pred_x - pts2[:, 0], pred_y - pts2[:, 1])

        # Verifikasi konsistensi rotasi sudut orientasi lokal keypoint
        ang_diff = np.abs(((ang2 - (ang1 + hyp_rot) + math.pi) % (2.0 * math.pi)) - math.pi)
        inliers = (pos_err < inlier_thresh) & (ang_diff < max_ang_err)

        if int(np.sum(inliers)) > int(np.sum(best_inliers)):
            best_inliers = inliers
            best_params = (a, b, tx, ty)

    # Least-Squares refinement pada seluruh inliers terbaik
    if int(np.sum(best_inliers)) >= 3:
        p1_in = pts1[best_inliers]
        p2_in = pts2[best_inliers]
        c1 = np.mean(p1_in, axis=0)
        c2 = np.mean(p2_in, axis=0)
        q1 = p1_in - c1
        q2 = p2_in - c2
        denom_ls = float(np.sum(q1 * q1))
        if denom_ls > 1e-4:
            a_ls = float(np.sum(q1[:, 0] * q2[:, 0] + q1[:, 1] * q2[:, 1])) / denom_ls
            b_ls = float(np.sum(q1[:, 0] * q2[:, 1] - q1[:, 1] * q2[:, 0])) / denom_ls
            tx_ls = float(c2[0]) - (a_ls * float(c1[0]) - b_ls * float(c1[1]))
            ty_ls = float(c2[1]) - (b_ls * float(c1[0]) + a_ls * float(c1[1]))
            ls_rot = math.atan2(b_ls, a_ls)

            pred_x = a_ls * pts1[:, 0] - b_ls * pts1[:, 1] + tx_ls
            pred_y = b_ls * pts1[:, 0] + a_ls * pts1[:, 1] + ty_ls
            pos_err = np.hypot(pred_x - pts2[:, 0], pred_y - pts2[:, 1])
            ang_diff = np.abs(((ang2 - (ang1 + ls_rot) + math.pi) % (2.0 * math.pi)) - math.pi)
            refined_inliers = (pos_err < inlier_thresh) & (ang_diff < max_ang_err)
            if int(np.sum(refined_inliers)) >= int(np.sum(best_inliers)):
                best_inliers = refined_inliers
                best_params = (a_ls, b_ls, tx_ls, ty_ls)

    raw_inliers = np.nonzero(best_inliers)[0].tolist()
    if len(raw_inliers) < 4:
        raw_inliers = []

    # Deduplikasi koordinat fisik apabila 1 sudut memiliki 2 puncak orientasi
    seen_coords = set()
    verified_matches = []
    zone_breakdown = {"gagang_inti": 0, "duri_spikelet": 0, "kontur_lekukan": 0}
    for k in sorted(raw_inliers, key=lambda idx: -putative_pairs[idx][2]):
        i_kp, j_kp, sim_val = putative_pairs[k]
        coord_key = (round(kps1[i_kp]["x"] * 96), round(kps1[i_kp]["y"] * 96))
        if coord_key in seen_coords:
            continue
        seen_coords.add(coord_key)

        z = kps1[i_kp].get("zone", "duri_spikelet")
        zone_breakdown[z] = zone_breakdown.get(z, 0) + 1
        verified_matches.append(
            {
                "idx_harvest": i_kp,
                "idx_mill": j_kp,
                "harvest_pt": [kps1[i_kp]["x"], kps1[i_kp]["y"]],
                "mill_pt": [kps2[j_kp]["x"], kps2[j_kp]["y"]],
                "zone": z,
                "label": kps1[i_kp].get("label", "Fitur Unik"),
                "confidence": round(float(sim_val), 4),
            }
        )

    if len(verified_matches) < 4:
        verified_matches = []
        zone_breakdown = {"gagang_inti": 0, "duri_spikelet": 0, "kontur_lekukan": 0}

    a_best, b_best, tx_best, ty_best = best_params
    has_match = len(verified_matches) >= 4
    rot_deg = math.degrees(math.atan2(b_best, a_best)) if has_match else 0.0
    est_scale = math.hypot(a_best, b_best) if has_match else 1.0

    return {
        "putative_count": n_put,
        "inlier_count": len(verified_matches),
        "inlier_ratio": round(len(verified_matches) / max(1, n_put), 4),
        "estimated_rotation_deg": round(rot_deg, 1),
        "estimated_scale": round(est_scale, 3),
        "transform_params": [a_best, b_best, tx_best, ty_best] if has_match else None,
        "matches": verified_matches,
        "zone_breakdown": zone_breakdown,
    }


def _compute_aligned_structural_correlation(
    harvest_sig: Dict[str, Any],
    mill_sig: Dict[str, Any],
    transform_params: Optional[List[float]],
) -> float:
    """
    Menyelaraskan (de-rotasi & de-skala) peta struktur LCN foto Pabrik ke kerangka foto Panen
    menggunakan parameter transformasi RANSAC, lalu menghitung korelasi silang ternormalisasi (ZNCC)
    pada area inti & mahkota dalam tandan (mengabaikan latar belakang & pinggiran buah rontok).
    """
    if not transform_params or "struct_grid_96" not in harvest_sig or "struct_grid_96" not in mill_sig:
        return 0.0

    g1 = np.asarray(harvest_sig["struct_grid_96"], dtype=np.float32)
    g2 = np.asarray(mill_sig["struct_grid_96"], dtype=np.float32)
    if g1.shape != (96, 96) or g2.shape != (96, 96):
        return 0.0

    a, b, tx, ty = transform_params
    ratio = 96.0 / STD_SIZE
    tx_s, ty_s = tx * ratio, ty * ratio

    # Fokus evaluasi di dalam zona tandan (r <= 0.78 * eq_radius) agar latar luar tidak mengganggu
    c_norm = harvest_sig.get("summary", {}).get("centroid", [0.5, 0.5])
    r_norm = harvest_sig.get("summary", {}).get("eq_radius_norm", 0.34)
    cx_96, cy_96 = c_norm[0] * 96.0, c_norm[1] * 96.0
    rad_96 = max(14.0, r_norm * 96.0 * 0.80)

    yy, xx = np.mgrid[0:96, 0:96].astype(np.float32)
    core_mask = np.hypot(xx - cx_96, yy - cy_96) <= rad_96

    mx = a * xx - b * yy + tx_s
    my = b * xx + a * yy + ty_s
    valid = core_mask & (mx >= 2.0) & (mx <= 93.0) & (my >= 2.0) & (my <= 93.0)
    if int(np.sum(valid)) < 120:
        return 0.0

    v1 = g1[valid]
    v2 = _bilinear_sample(g2, mx[valid], my[valid])

    v1_z = v1 - float(np.mean(v1))
    v2_z = v2 - float(np.mean(v2))
    zncc = float(np.dot(v1_z, v2_z) / (np.linalg.norm(v1_z) * np.linalg.norm(v2_z) + 1e-8))
    return float(np.clip(zncc, 0.0, 1.0))


def _calib_cosine(v1: List[float], v2: List[float], floor: float = 0.55) -> float:
    """Kalibrasi cosine similarity histogram non-negatif ke skala [0, 1] yang diskriminatif."""
    a = np.asarray(v1, dtype=np.float32)
    b = np.asarray(v2, dtype=np.float32)
    if a.size == 0 or b.size == 0 or a.size != b.size:
        return 0.0
    raw = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))
    return float(np.clip((raw - floor) / (1.0 - floor), 0.0, 1.0))


def compare_tbs_signatures(
    harvest_sig: Dict[str, Any], mill_sig: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Membandingkan Visual Fingerprint TBS saat Panen (Kebun/TPH) dengan Scan Ulang di Pabrik (PKS).
    Menggabungkan skor Global Biometric Descriptors + Verifikasi Geometri Keypoints + Korelasi Ter-Align.
    """
    tex_raw = _calib_cosine(harvest_sig["texture_vec"], mill_sig["texture_vec"], floor=0.72)
    morph_score = _calib_cosine(harvest_sig["morphology_vec"], mill_sig["morphology_vec"], floor=0.65)
    chrom_score = _calib_cosine(harvest_sig["chromatic_vec"], mill_sig["chromatic_vec"], floor=0.60)

    desc1 = np.asarray(harvest_sig["descriptors"], dtype=np.float32)
    desc2 = np.asarray(mill_sig["descriptors"], dtype=np.float32)
    ransac_res = _match_keypoints_ransac(
        harvest_sig["keypoints"], desc1, mill_sig["keypoints"], desc2
    )

    aligned_corr = _compute_aligned_structural_correlation(
        harvest_sig, mill_sig, ransac_res.get("transform_params")
    )
    # Perkuat skor tekstur gagang/spikelet dengan korelasi struktural yang telah di-derotasi
    tex_score = float(np.clip(max(tex_raw, min(1.0, aligned_corr * 1.28)), 0.0, 1.0))

    inliers = ransac_res["inlier_count"]
    inlier_ratio = ransac_res["inlier_ratio"]
    kp_count_score = 1.0 - math.exp(-inliers / 8.5) if inliers >= 4 else 0.0
    kp_score = float(
        np.clip(
            0.65 * kp_count_score
            + 0.15 * min(1.0, inlier_ratio * 2.2)
            + 0.20 * min(1.0, aligned_corr * 1.35),
            0.0,
            1.0,
        )
    )

    final_score = (
        0.46 * kp_score
        + 0.28 * tex_score
        + 0.14 * morph_score
        + 0.12 * chrom_score
    )

    if inliers >= 8 and aligned_corr >= 0.48:
        final_score = max(final_score, min(0.99, 0.78 + 0.20 * kp_score))
    elif inliers < 4:
        # Penalti tegas apabila tidak ada konsistensi geometri titik unik lokal
        final_score = min(final_score, 0.46)

    final_pct = round(float(np.clip(final_score, 0.0, 1.0)) * 100.0, 2)

    if final_pct >= 72.0 and inliers >= 5:
        verdict = "VERIFIED_SAME_BUNCH"
        verdict_label = "TERVERIFIKASI TANDAN YANG SAMA"
    elif final_pct >= 55.0 and inliers >= 4:
        verdict = "LIKELY_MATCH_REVIEW"
        verdict_label = "KEMIRIPAN TINGGI (PERLU KONFIRMASI)"
    else:
        verdict = "DIFFERENT_BUNCH"
        verdict_label = "BUKAN TANDAN YANG SAMA"

    zb = ransac_res["zone_breakdown"]
    reasons: List[str] = []
    if zb.get("gagang_inti", 0) > 0:
        reasons.append(f"{zb['gagang_inti']} titik unik pada penampang gagang & inti tandan cocok secara geometris")
    if zb.get("duri_spikelet", 0) > 0:
        reasons.append(f"{zb['duri_spikelet']} pola konstelasi duri spikelet & celah buah konsisten")
    if zb.get("kontur_lekukan", 0) > 0:
        reasons.append(f"{zb['kontur_lekukan']} titik kontur & lekukan asimetris tandan selaras")
    if aligned_corr >= 0.40:
        reasons.append(
            f"Korelasi struktur anatomi setelah kompensasi rotasi mencapai {round(aligned_corr * 100, 1)}%"
        )
    if abs(ransac_res["estimated_rotation_deg"]) > 3.0 and inliers >= 4:
        reasons.append(
            f"Tandan terdeteksi mengalami rotasi ~{ransac_res['estimated_rotation_deg']}° antara foto kebun dan pabrik"
        )

    return {
        "final_similarity_pct": final_pct,
        "verdict": verdict,
        "verdict_label": verdict_label,
        "aligned_structural_corr": round(aligned_corr, 4),
        "breakdown_pct": {
            "unique_keypoints_geometry": round(kp_score * 100.0, 1),
            "stalk_and_spikelet_texture": round(tex_score * 100.0, 1),
            "macro_morphology_silhouette": round(morph_score * 100.0, 1),
            "chromatic_ripeness_pattern": round(chrom_score * 100.0, 1),
        },
        "keypoint_verification": ransac_res,
        "unique_reasons": reasons,
    }
