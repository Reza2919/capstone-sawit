"""
Estimasi jarak visual berbasis model kamera lubang jarum (pinhole).

    d = f_px * W_asli / w_px

d adalah KEDALAMAN (sepanjang sumbu optik), bukan jarak miring. Lebar dan tinggi bbox
dipakai bersama; dimensi yang terpotong tepi gambar diabaikan karena tidak lagi
mewakili ukuran tandan sebenarnya.
"""
from __future__ import annotations

import math
from typing import Optional

from ..camera import CameraModel
from ..interfaces import BBox


class PinholeRanger:
    def __init__(self, cfg: dict, camera: CameraModel, edge_margin_px: float = 3.0):
        p = cfg["bunch_prior"]
        self.cam = camera
        self.W = float(p["width_m"])
        self.H = float(p["height_m"])
        self.rel_std = float(p["relative_std"])
        self.pix_std = float(p["pixel_std"])
        self.margin = edge_margin_px

    def estimate(self, bbox: BBox) -> Optional[tuple[float, float]]:
        """Mengembalikan (jarak_m, sigma_m) atau None jika bbox tidak dapat dipakai."""
        cut_x = bbox.x1 <= self.margin or bbox.x2 >= self.cam.width - self.margin
        cut_y = bbox.y1 <= self.margin or bbox.y2 >= self.cam.height - self.margin
        ests: list[tuple[float, float]] = []
        if not cut_x and bbox.width > 2:
            d = self.cam.fx * self.W / bbox.width
            ests.append((d, d * math.hypot(self.rel_std, self.pix_std / bbox.width)))
        if not cut_y and bbox.height > 2:
            d = self.cam.fy * self.H / bbox.height
            ests.append((d, d * math.hypot(self.rel_std, self.pix_std / bbox.height)))
        if not ests:
            return None
        if len(ests) == 1:
            return ests[0]
        # Rata-rata berbobot. Error ukuran tandan berkorelasi kuat antara lebar & tinggi,
        # jadi sigma hanya sedikit berkurang (bukan dibagi sqrt(2)).
        w = [1.0 / s ** 2 for _, s in ests]
        d = sum(wi * di for wi, (di, _) in zip(w, ests)) / sum(w)
        sigma = d * math.hypot(self.rel_std,
                               self.pix_std / math.sqrt(bbox.width ** 2 + bbox.height ** 2))
        return d, sigma
