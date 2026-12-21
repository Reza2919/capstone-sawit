"""
Pemetaan koordinat ganda: GPS WGS84 global + Cartesian lokal kanopi (X, Y, Z).

Ide kunci (penting untuk laporan):
  Akurasi GPS M8N di bawah kanopi sawit hanya ~1.5-3 m, sedangkan tandan berada
  ~0.5-1 m dari batang. Artinya posisi tandan relatif terhadap batang TIDAK BISA
  dihitung dari selisih dua koordinat GPS. Karena itu:

  * Sudut kanopi theta dihitung dari ARAH PANDANG (heading kompas + sudut piksel),
    bukan dari GPS. Tandan yang terlihat oleh kamera pasti berada di sisi pohon yang
    menghadap drone, sehingga theta = azimuth(sinar pandang) + 180 deg.
  * Ketinggian Z dihitung dari altitude AGL + komponen vertikal sinar pandang
    (sudut vertikal piksel x jarak), tidak bergantung GPS horizontal.
  * GPS hanya dipakai untuk (1) koordinat global audit EUDR dan (2) mencocokkan
    pohon ke inventaris (jarak antar pohon 9 m >> error GPS).
"""
from __future__ import annotations

import math
from typing import Optional

import numpy as np

from ..camera import CameraModel, _rot_cam_to_body, body_to_enu, camera_point_to_enu_offset
from ..interfaces import BBox, RangingResult, SpatialResult, TelemetryFrame
from .geo import destination, offset_to_latlon
from .plantation import TreeInventory

SECTOR_NAMES_8 = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
SECTOR_NAMES_4 = ["N", "E", "S", "W"]


def sector_of(theta_deg: float, n_sectors: int = 8) -> str:
    names = SECTOR_NAMES_8 if n_sectors == 8 else SECTOR_NAMES_4
    width = 360.0 / len(names)
    return names[int(((theta_deg + width / 2) % 360.0) // width)]


class SpatialMapper:
    def __init__(self, cfg: dict, camera: CameraModel, inventory: Optional[TreeInventory] = None):
        s = cfg["spatial"]
        self.cam = camera
        self.inventory = inventory
        self.bunch_radius = float(s["bunch_radius_m"])
        self.match_radius = float(s["tree_match_radius_m"])
        self.z_band = float(s["z_band_m"])
        self.n_sectors = int(s["sectors"])

    # ------------------------------------------------------------------
    def view_ray_enu(self, u: float, v: float, tel: TelemetryFrame) -> np.ndarray:
        """Vektor satuan arah pandang ke piksel (u, v) dalam frame ENU."""
        d_cam = np.array([(u - self.cam.cx) / self.cam.fx, (v - self.cam.cy) / self.cam.fy, 1.0])
        R = body_to_enu(tel.heading_deg, tel.pitch_deg, tel.roll_deg) @ \
            _rot_cam_to_body(math.radians(self.cam.mount_pitch_deg))
        r = R @ d_cam
        return r / np.linalg.norm(r)

    def compute(self, bbox: BBox, ranging: RangingResult, tel: TelemetryFrame) -> SpatialResult:
        depth = ranging.distance_m
        p_cam = self.cam.backproject(bbox.cx, bbox.cy, depth)
        off = camera_point_to_enu_offset(self.cam, p_cam, tel.heading_deg, tel.pitch_deg, tel.roll_deg)

        # 1) Posisi tandan global (WGS84) + tinggi
        b_lat, b_lon = offset_to_latlon(tel.lat, tel.lon, off[0], off[1])
        height = tel.alt_agl_m + off[2]

        # 2) Sudut kanopi dari arah pandang (independen terhadap error GPS)
        ray = self.view_ray_enu(bbox.cx, bbox.cy, tel)
        ray_bearing = math.degrees(math.atan2(ray[0], ray[1])) % 360.0
        theta = (ray_bearing + 180.0) % 360.0

        # 3) Estimasi pusat batang: di belakang tandan sejauh bunch_radius sepanjang sinar
        t_lat, t_lon = destination(b_lat, b_lon, ray_bearing, self.bunch_radius)
        tree_id, match_d = None, None
        if self.inventory is not None:
            tree, match_d = self.inventory.nearest(t_lat, t_lon, self.match_radius)
            if tree is not None:
                tree_id, t_lat, t_lon = tree.tree_id, tree.lat, tree.lon

        # 4) Cartesian lokal kanopi (origin = pusat batang di permukaan tanah, ENU)
        r = self.bunch_radius
        th = math.radians(theta)
        x, y, z = r * math.sin(th), r * math.cos(th), height
        sector = sector_of(theta, self.n_sectors)
        z_q = round(z / self.z_band) * self.z_band
        cartesian_id = f"{sector}-Z{z_q:.1f}"

        return SpatialResult(
            bunch_lat=b_lat, bunch_lon=b_lon, bunch_height_m=height,
            tree_id=tree_id, tree_lat=t_lat, tree_lon=t_lon, tree_match_dist_m=match_d,
            theta_deg=theta, radius_m=r, x_m=x, y_m=y, z_m=z,
            sector=sector, cartesian_id=cartesian_id,
        )
