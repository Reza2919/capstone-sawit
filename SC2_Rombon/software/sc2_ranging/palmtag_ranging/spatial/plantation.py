"""
Data kebun (plantation): pemuat GeoJSON + inventaris pohon + generator pola tanam.

Format GeoJSON yang diharapkan (WGS84 / EPSG:4326, urutan [lon, lat]):
  * 1 atau lebih Feature `Polygon`  -> batas bidang kebun. properties: plot_id, farmer_id, ...
  * Feature `Point` (opsional)      -> lokasi pohon. properties: tree_id (WAJIB), block_id, row, col

Jika data kebun asli Anda HANYA berisi polygon (tanpa titik pohon), gunakan
`generate_triangular_grid()` untuk membangkitkan titik pohon pola mata lima / segitiga
sama sisi 9 m (standar sawit, ~143 pohon/ha).
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np

from .geo import latlon_to_offset, offset_to_latlon


@dataclass(frozen=True)
class Tree:
    tree_id: str
    lat: float
    lon: float
    block_id: str = ""
    row: int = -1
    col: int = -1


@dataclass
class Plot:
    plot_id: str
    ring: list[tuple[float, float]]      # [(lat, lon), ...] tertutup
    properties: dict = field(default_factory=dict)


def _point_in_ring(e: float, n: float, ring_en: list[tuple[float, float]]) -> bool:
    inside = False
    j = len(ring_en) - 1
    for i in range(len(ring_en)):
        xi, yi = ring_en[i]
        xj, yj = ring_en[j]
        if (yi > n) != (yj > n) and e < (xj - xi) * (n - yi) / (yj - yi + 1e-12) + xi:
            inside = not inside
        j = i
    return inside


class TreeInventory:
    """Inventaris pohon + pencarian tetangga terdekat dalam frame meter lokal."""

    def __init__(self, trees: list[Tree], plots: Optional[list[Plot]] = None):
        if not trees and not plots:
            raise ValueError("Inventaris kosong: GeoJSON tidak berisi pohon maupun polygon.")
        self.trees = trees
        self.plots = plots or []
        ref = trees[0] if trees else None
        self.ref_lat = ref.lat if ref else self.plots[0].ring[0][0]
        self.ref_lon = ref.lon if ref else self.plots[0].ring[0][1]
        self._en = np.array([latlon_to_offset(self.ref_lat, self.ref_lon, t.lat, t.lon)
                             for t in trees]) if trees else np.zeros((0, 2))

    # ------------------------------------------------------------------
    @classmethod
    def from_geojson(cls, path: str | Path) -> "TreeInventory":
        with open(path, "r", encoding="utf-8") as f:
            gj = json.load(f)
        trees, plots = [], []
        for feat in gj.get("features", []):
            g, p = feat["geometry"], feat.get("properties", {}) or {}
            if g["type"] == "Point":
                lon, lat = g["coordinates"][:2]
                trees.append(Tree(str(p["tree_id"]), lat, lon, str(p.get("block_id", "")),
                                  int(p.get("row", -1)), int(p.get("col", -1))))
            elif g["type"] == "Polygon":
                ring = [(lat, lon) for lon, lat, *_ in g["coordinates"][0]]
                plots.append(Plot(str(p.get("plot_id", f"PLOT{len(plots)+1:02d}")), ring, p))
        return cls(trees, plots)

    # ------------------------------------------------------------------
    def nearest(self, lat: float, lon: float, max_dist_m: float) -> tuple[Optional[Tree], Optional[float]]:
        if len(self.trees) == 0:
            return None, None
        e, n = latlon_to_offset(self.ref_lat, self.ref_lon, lat, lon)
        d = np.hypot(self._en[:, 0] - e, self._en[:, 1] - n)
        i = int(np.argmin(d))
        if d[i] > max_dist_m:
            return None, float(d[i])
        return self.trees[i], float(d[i])

    def plot_of(self, lat: float, lon: float) -> Optional[Plot]:
        for plot in self.plots:
            ring_en = [latlon_to_offset(self.ref_lat, self.ref_lon, a, b) for a, b in plot.ring]
            e, n = latlon_to_offset(self.ref_lat, self.ref_lon, lat, lon)
            if _point_in_ring(e, n, ring_en):
                return plot
        return None

    def get(self, tree_id: str) -> Optional[Tree]:
        return next((t for t in self.trees if t.tree_id == tree_id), None)


# ---------------------------------------------------------------------------
# Generator pola tanam segitiga (mata lima)
# ---------------------------------------------------------------------------
def generate_triangular_grid(ring: list[tuple[float, float]], spacing_m: float = 9.0,
                             row_bearing_deg: float = 0.0, border_m: float = 2.0,
                             id_prefix: str = "T", block_id: str = "B01") -> list[Tree]:
    """
    Membangkitkan titik pohon di dalam polygon dengan pola segitiga sama sisi.
    Jarak antar-baris = spacing * sin(60 deg) ~= 7.8 m; baris genap digeser setengah jarak.
    """
    lat0, lon0 = ring[0]
    ring_en = [latlon_to_offset(lat0, lon0, a, b) for a, b in ring]
    b = math.radians(row_bearing_deg)
    u = np.array([math.sin(b), math.cos(b)])      # arah sepanjang baris (E, N)
    v = np.array([math.cos(b), -math.sin(b)])     # tegak lurus baris
    pts = np.array(ring_en)
    su, sv = pts @ u, pts @ v
    row_gap = spacing_m * math.sin(math.radians(60))

    def min_edge_dist(e: float, n: float) -> float:
        best = float("inf")
        for (x1, y1), (x2, y2) in zip(ring_en[:-1], ring_en[1:]):
            dx, dy = x2 - x1, y2 - y1
            t = max(0.0, min(1.0, ((e - x1) * dx + (n - y1) * dy) / (dx * dx + dy * dy + 1e-12)))
            best = min(best, math.hypot(e - (x1 + t * dx), n - (y1 + t * dy)))
        return best

    trees: list[Tree] = []
    r = 0
    sv_cur = sv.min() + border_m
    while sv_cur <= sv.max() - border_m:
        offset = 0.5 * spacing_m if r % 2 else 0.0
        su_cur = su.min() + border_m + offset
        c = 0
        while su_cur <= su.max() - border_m:
            e, n = su_cur * u + sv_cur * v
            if _point_in_ring(e, n, ring_en) and min_edge_dist(e, n) >= border_m:
                lat, lon = offset_to_latlon(lat0, lon0, e, n)
                trees.append(Tree(f"{id_prefix}-R{r+1:02d}-P{c+1:02d}", lat, lon, block_id, r + 1, c + 1))
                c += 1
            su_cur += spacing_m
        r += 1
        sv_cur += row_gap
    return trees


def to_geojson(plots: list[Plot], trees: list[Tree], metadata: Optional[dict] = None) -> dict:
    feats = []
    for p in plots:
        feats.append({"type": "Feature",
                      "properties": {"plot_id": p.plot_id, **p.properties},
                      "geometry": {"type": "Polygon",
                                   "coordinates": [[[round(lon, 8), round(lat, 8)] for lat, lon in p.ring]]}})
    for t in trees:
        feats.append({"type": "Feature",
                      "properties": {"tree_id": t.tree_id, "block_id": t.block_id, "row": t.row, "col": t.col},
                      "geometry": {"type": "Point", "coordinates": [round(t.lon, 8), round(t.lat, 8)]}})
    gj = {"type": "FeatureCollection", "features": feats}
    if metadata:
        gj["metadata"] = metadata
    return gj
