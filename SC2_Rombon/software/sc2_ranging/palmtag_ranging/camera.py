"""
Model kamera pinhole + transformasi kamera -> badan drone -> ENU.

Frame kamera (konvensi OpenCV): x ke kanan, y ke bawah, z ke depan (sumbu optik).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CameraModel:
    width: int
    height: int
    fx: float
    fy: float
    cx: float
    cy: float
    mount_pitch_deg: float = 0.0
    mount_offset_forward_m: float = 0.0
    mount_offset_up_m: float = 0.0

    @classmethod
    def from_config(cls, cfg: dict) -> "CameraModel":
        c = cfg["camera"]
        return cls(
            width=int(c["width"]), height=int(c["height"]),
            fx=float(c["fx"]), fy=float(c["fy"]),
            cx=float(c["cx"]), cy=float(c["cy"]),
            mount_pitch_deg=float(c.get("mount_pitch_deg", 0.0)),
            mount_offset_forward_m=float(c.get("mount_offset_forward_m", 0.0)),
            mount_offset_up_m=float(c.get("mount_offset_up_m", 0.0)),
        )

    # ------------------------------------------------------------------
    @property
    def hfov_deg(self) -> float:
        return math.degrees(2 * math.atan(self.width / (2 * self.fx)))

    @property
    def vfov_deg(self) -> float:
        return math.degrees(2 * math.atan(self.height / (2 * self.fy)))

    def pixel_angles(self, u: float, v: float) -> tuple[float, float]:
        """Sudut horizontal (kanan +) dan vertikal (atas +) piksel terhadap sumbu optik, radian."""
        return math.atan((u - self.cx) / self.fx), math.atan((self.cy - v) / self.fy)

    def backproject(self, u: float, v: float, depth_m: float) -> np.ndarray:
        """Piksel + kedalaman (sepanjang sumbu optik) -> titik 3D di frame kamera."""
        return np.array([(u - self.cx) / self.fx * depth_m,
                         (v - self.cy) / self.fy * depth_m,
                         depth_m])

    def project(self, p_cam: np.ndarray) -> tuple[float, float]:
        """Titik 3D frame kamera -> piksel (u, v)."""
        x, y, z = p_cam
        return self.cx + self.fx * x / z, self.cy + self.fy * y / z


# ----------------------------------------------------------------------
# Rotasi frame
# ----------------------------------------------------------------------
def _rot_cam_to_body(mount_pitch_rad: float) -> np.ndarray:
    """Kamera (x kanan, y bawah, z depan) -> badan FRU (forward, right, up)."""
    base = np.array([[0, 0, 1],    # forward = z_cam
                     [1, 0, 0],    # right   = x_cam
                     [0, -1, 0]])  # up      = -y_cam
    c, s = math.cos(mount_pitch_rad), math.sin(mount_pitch_rad)
    pitch = np.array([[c, 0, -s],  # rotasi pitch (hidung ke atas +) di bidang forward-up
                      [0, 1, 0],
                      [s, 0, c]])
    return pitch @ base


def body_to_enu(heading_deg: float, pitch_deg: float = 0.0, roll_deg: float = 0.0) -> np.ndarray:
    """Matriks rotasi badan FRU -> ENU berdasarkan attitude drone."""
    psi = math.radians(heading_deg)
    th = math.radians(pitch_deg)
    ph = math.radians(roll_deg)
    # Roll (sayap kanan ke bawah +) memutar right/up di sekitar sumbu forward
    cr, sr = math.cos(ph), math.sin(ph)
    R_roll = np.array([[1, 0, 0],
                       [0, cr, sr],
                       [0, -sr, cr]])
    ct, st = math.cos(th), math.sin(th)
    R_pitch = np.array([[ct, 0, -st],
                        [0, 1, 0],
                        [st, 0, ct]])
    # Hasil di frame "level" (forward_h, right_h, up). Kemudian yaw ke ENU.
    cp, sp = math.cos(psi), math.sin(psi)
    R_yaw = np.array([[sp, cp, 0],     # East  = f*sin(psi) + r*cos(psi)
                      [cp, -sp, 0],    # North = f*cos(psi) - r*sin(psi)
                      [0, 0, 1]])
    # Konvensi ZYX (yaw-pitch-roll): v_enu = R_yaw @ R_pitch @ R_roll @ v_body
    #   R_pitch @ [1,0,0] = [cos th, 0, sin th] -> hidung naik, sumbu depan menunjuk ke atas.
    #   R_roll  @ [0,1,0] = [0, cos ph, -sin ph] -> sayap kanan turun.
    return R_yaw @ R_pitch @ R_roll


def camera_point_to_enu_offset(cam: CameraModel, p_cam: np.ndarray,
                               heading_deg: float, pitch_deg: float = 0.0,
                               roll_deg: float = 0.0) -> np.ndarray:
    """Titik di frame kamera -> offset ENU (meter) relatif terhadap antena GPS drone."""
    R_cb = _rot_cam_to_body(math.radians(cam.mount_pitch_deg))
    p_body = R_cb @ p_cam + np.array([cam.mount_offset_forward_m, 0.0, cam.mount_offset_up_m])
    return body_to_enu(heading_deg, pitch_deg, roll_deg) @ p_body


def enu_offset_to_camera_point(cam: CameraModel, offset_enu: np.ndarray,
                               heading_deg: float, pitch_deg: float = 0.0,
                               roll_deg: float = 0.0) -> np.ndarray:
    """Kebalikan dari camera_point_to_enu_offset (dipakai simulator)."""
    R_cb = _rot_cam_to_body(math.radians(cam.mount_pitch_deg))
    p_body = body_to_enu(heading_deg, pitch_deg, roll_deg).T @ offset_enu
    p_body = p_body - np.array([cam.mount_offset_forward_m, 0.0, cam.mount_offset_up_m])
    return R_cb.T @ p_body
