"""
Fusion jarak ganda ToF + visual dengan Kalman Filter 1D.

PERBAIKAN dari PAYLOAD_LOGIC.md lama (bobot tetap 0.7 ToF / 0.3 visual):
  * Bobot ditentukan otomatis dari ketidakpastian masing-masing sensor (1/sigma^2).
  * Sigma ToF membesar saat bacaannya tidak stabil (mis. silau matahari, pantulan daun),
    sehingga sistem otomatis lebih percaya pada estimasi visual.
  * Bacaan yang menyimpang > 3 sigma dari prediksi filter ditolak (outlier gating).
  * Kalman menghaluskan jarak antar-frame agar keputusan hover tidak "berkedip".
"""
from __future__ import annotations

import math
from collections import deque
from typing import Optional

import numpy as np

from ..interfaces import RangingResult, RangingSource, ToFReading

GATE_CHI2 = 9.0  # 3 sigma


class DistanceFusion:
    def __init__(self, cfg: dict):
        t, f = cfg["tof"], cfg["fusion"]
        self.base_std = float(t["base_std_m"])
        self.std_per_m = float(t["std_per_m"])
        self.accel_std = float(f.get("kalman_accel_std_m_s2", 0.8))  # percepatan tak terduga drone
        self.reset_timeout = float(f["reset_timeout_s"])
        self.reset_jump = float(f["reset_jump_m"])
        self._hist: deque[float] = deque(maxlen=int(t["stability_window"]))
        self.reset()

    def reset(self) -> None:
        self.d: Optional[float] = None
        self.v: float = 0.0          # range-rate (m/s), negatif jika mendekat
        self.P = np.zeros((2, 2))
        self.t_last: Optional[float] = None
        self._rejects = 0
        self._hist.clear()

    # ------------------------------------------------------------------
    def tof_sigma(self, d: float) -> float:
        model = self.base_std + self.std_per_m * d
        if len(self._hist) >= 3:
            return math.hypot(model, float(np.std(self._hist)))
        return model * 1.5

    def _kalman_predict(self, dt: float) -> None:
        dt = max(1e-3, min(dt, 1.0))
        # State transition: d = d + v*dt, v = v
        self.d = self.d + self.v * dt
        # F = [[1, dt], [0, 1]]
        F = np.array([[1.0, dt], [0.0, 1.0]])
        # Q = G * G^T * sigma_a^2, G = [0.5*dt^2, dt]^T
        qa = self.accel_std ** 2
        q11 = 0.25 * (dt ** 4) * qa
        q12 = 0.5 * (dt ** 3) * qa
        q22 = (dt ** 2) * qa
        Q = np.array([[q11, q12], [q12, q22]])
        self.P = F @ self.P @ F.T + Q

    def _kalman_update(self, z: float, r2: float) -> bool:
        assert self.d is not None
        y = z - self.d
        S = self.P[0, 0] + r2
        if y * y / S > GATE_CHI2:
            return False
        K = self.P[:, 0] / S  # shape (2,)
        self.d += K[0] * y
        self.v += K[1] * y
        I_KH = np.eye(2) - np.outer(K, np.array([1.0, 0.0]))
        self.P = I_KH @ self.P @ I_KH.T + np.outer(K, K) * r2
        return True

    # ------------------------------------------------------------------
    def update(self, timestamp: float, tof: Optional[ToFReading],
               visual: Optional[tuple[float, float]]) -> Optional[RangingResult]:
        """
        tof    : bacaan ToF yang SUDAH dipastikan mengenai tandan ini (atau None).
        visual : (jarak, sigma) dari PinholeRanger (atau None).
        """
        if self.t_last is not None and timestamp - self.t_last > self.reset_timeout:
            self.reset()

        z_t = r_t = None
        if tof is not None and tof.valid and math.isfinite(tof.distance_m):
            self._hist.append(tof.distance_m)
            z_t, r_t = tof.distance_m, self.tof_sigma(tof.distance_m) ** 2
        z_v = r_v = None
        if visual is not None:
            z_v, r_v = visual[0], visual[1] ** 2

        if z_t is None and z_v is None:
            return None

        # Fusion instan (inverse-variance) untuk perbandingan & deteksi outlier
        if z_t is not None and z_v is not None:
            if (z_t - z_v) ** 2 / (r_t + r_v) > GATE_CHI2:
                z_t = r_t = None
        if z_t is not None and z_v is not None:
            w_t = (1 / r_t) / (1 / r_t + 1 / r_v)
            raw = w_t * z_t + (1 - w_t) * z_v
            raw_var = 1 / (1 / r_t + 1 / r_v)
            source = RangingSource.FUSED
        elif z_t is not None:
            w_t, raw, raw_var, source = 1.0, z_t, r_t, RangingSource.TOF_ONLY
        else:
            w_t, raw, raw_var, source = 0.0, z_v, r_v, RangingSource.VISUAL_ONLY

        # Kalman Cycle
        if self.d is None or (abs(raw - self.d) > self.reset_jump and self._rejects >= 2):
            self.d = raw
            self.v = 0.0
            self.P = np.diag([raw_var, 1.0])
            self._rejects = 0
        else:
            dt = 0.0 if self.t_last is None else max(0.0, timestamp - self.t_last)
            if dt > 0:
                self._kalman_predict(dt)
            accepted = False
            # Update dengan fused measurement langsung agar update numerik optimal
            accepted = self._kalman_update(raw, raw_var)
            self._rejects = 0 if accepted else self._rejects + 1
        self.t_last = timestamp

        return RangingResult(
            distance_m=float(self.d),
            sigma_m=float(math.sqrt(max(1e-6, self.P[0, 0]))),
            raw_fused_m=float(raw),
            tof_m=None if z_t is None else float(z_t),
            visual_m=None if z_v is None else float(z_v),
            source=source,
            tof_weight=float(w_t),
        )
