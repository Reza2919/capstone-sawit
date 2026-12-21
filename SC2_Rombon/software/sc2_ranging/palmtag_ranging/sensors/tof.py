"""
Sensor ToF VL53L1X: antarmuka, simulator, dan driver hardware.

Catatan penting (datasheet ST VL53L1X):
  * Jangkauan 4 m hanya berlaku di kondisi gelap/indoor (mode long).
  * Di bawah cahaya matahari (ambient tinggi) jangkauan bisa turun drastis (~1-2 m)
    dan bacaan menjadi lebih noisy / sering invalid. Simulator memodelkan ini lewat
    profil `ambient` (indoor / shade / sun) di default.yaml.
"""
from __future__ import annotations

import abc
import time
from typing import Callable, Optional

import numpy as np

from ..interfaces import ToFReading


class ToFSensor(abc.ABC):
    @abc.abstractmethod
    def read(self, timestamp: Optional[float] = None) -> ToFReading: ...

    def close(self) -> None:  # pragma: no cover
        pass


# ---------------------------------------------------------------------------
# Simulator
# ---------------------------------------------------------------------------
class SimulatedToF(ToFSensor):
    """
    Mensimulasikan VL53L1X. Jarak asli diberikan oleh callback `truth_fn(timestamp)`
    yang mengembalikan jarak (m) dari sensor ke permukaan yang ditunjuk sumbu ToF
    (atau None jika tidak ada objek di dalam jangkauan).
    """

    def __init__(self, cfg: dict, truth_fn: Callable[[float], Optional[float]],
                 rng: Optional[np.random.Generator] = None):
        t = cfg["tof"]
        prof = cfg["sim"]["ambient_profiles"][cfg["sim"]["ambient"]]
        self.truth_fn = truth_fn
        self.rng = rng or np.random.default_rng(cfg["sim"]["seed"])
        self.min_r = float(t["min_range_m"])
        self.max_r = min(float(t["max_range_m"]), float(prof["max_range_m"]))
        self.base_std = float(t["base_std_m"]) * float(prof["std_scale"])
        self.std_per_m = float(t["std_per_m"]) * float(prof["std_scale"])
        self.dropout = float(prof["dropout"])

    def read(self, timestamp: Optional[float] = None) -> ToFReading:
        ts = time.time() if timestamp is None else timestamp
        d = self.truth_fn(ts)
        if d is None or not (self.min_r <= d <= self.max_r):
            return ToFReading(ts, float("nan"), False)
        # Probabilitas gagal naik mendekati batas jangkauan
        p_fail = self.dropout + 0.5 * max(0.0, (d - 0.8 * self.max_r) / (0.2 * self.max_r))
        if self.rng.random() < p_fail:
            return ToFReading(ts, float("nan"), False)
        std = self.base_std + self.std_per_m * d
        meas = d + self.rng.normal(0.0, std)
        # Sesekali outlier (pantulan pelepah/daun di dalam cone)
        if self.rng.random() < 0.03:
            meas = d - abs(self.rng.normal(0.0, 0.5))
        return ToFReading(ts, float(max(meas, self.min_r)), True)


# ---------------------------------------------------------------------------
# Hardware (Raspberry Pi) — dipakai saat mode: hardware
# ---------------------------------------------------------------------------
class VL53L1XSensor(ToFSensor):  # pragma: no cover - butuh hardware
    """
    Driver VL53L1X via I2C menggunakan paket `vl53l1x` (pip install vl53l1x).
    Pin: SDA=GPIO2, SCL=GPIO3, VIN=3.3V, GND.
    """
    _MODES = {"short": 1, "medium": 2, "long": 3}

    def __init__(self, cfg: dict):
        import VL53L1X  # import lokal: hanya ada di Raspberry Pi

        t = cfg["tof"]
        self._dev = VL53L1X.VL53L1X(i2c_bus=int(t["i2c_bus"]), i2c_address=int(t["i2c_address"]))
        self._dev.open()
        # ROI dipersempit agar cone ToF lebih fokus ke tandan (16x16 SPAD = 27 deg penuh)
        spads = max(4, min(16, int(round(16 * float(t["roi_fov_deg"]) / 27.0))))
        half = spads // 2
        self._dev.set_user_roi(VL53L1X.VL53L1xUserRoi(8 - half, 7 + half, 7 + half, 8 - half))
        self._dev.set_timing(int(t["timing_budget_ms"]) * 1000, int(t["timing_budget_ms"]) + 4)
        self._dev.start_ranging(self._MODES[t["distance_mode"]])
        self.min_r = float(t["min_range_m"])
        self.max_r = float(t["max_range_m"])

    def read(self, timestamp: Optional[float] = None) -> ToFReading:
        ts = time.time() if timestamp is None else timestamp
        mm = self._dev.get_distance()
        d = mm / 1000.0
        valid = mm > 0 and self.min_r <= d <= self.max_r
        return ToFReading(ts, d if valid else float("nan"), valid)

    def close(self) -> None:
        self._dev.stop_ranging()
        self._dev.close()
