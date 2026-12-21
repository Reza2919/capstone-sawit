"""
Logika jarak aman & penguncian hover (TASK_DIVISION.md langkah 3).

State machine:
  NO_TARGET -> (target terdeteksi) -> TOO_CLOSE / TOO_FAR / IN_RANGE
  IN_RANGE selama >= lock_duration dengan sigma kecil -> HOVER_LOCK
  HOVER_LOCK = sinyal untuk Reza (SC 1) mengambil citra biometrik dan
               untuk Haqi (RPL) menahan posisi drone.
"""
from __future__ import annotations

from typing import Optional

from ..interfaces import HoverState, RangingResult


class HoverController:
    def __init__(self, cfg: dict):
        h = cfg["hover"]
        self.min_d = float(h["min_safe_m"])
        self.max_d = float(h["max_safe_m"])
        self.lock_s = float(h["lock_duration_s"])
        self.max_sigma = float(h["max_sigma_for_lock_m"])
        self._in_range_since: Optional[float] = None
        self.state = HoverState.NO_TARGET

    def update(self, timestamp: float, ranging: Optional[RangingResult]) -> HoverState:
        if ranging is None:
            self._in_range_since = None
            self.state = HoverState.NO_TARGET
        elif ranging.distance_m < self.min_d:
            self._in_range_since = None
            self.state = HoverState.TOO_CLOSE
        elif ranging.distance_m > self.max_d:
            self._in_range_since = None
            self.state = HoverState.TOO_FAR
        elif ranging.sigma_m > self.max_sigma:
            self._in_range_since = None
            self.state = HoverState.IN_RANGE
        else:
            if self._in_range_since is None:
                self._in_range_since = timestamp
            held = timestamp - self._in_range_since
            self.state = HoverState.HOVER_LOCK if held >= self.lock_s else HoverState.IN_RANGE
        return self.state

    def correction_m(self, ranging: Optional[RangingResult]) -> float:
        """Saran gerak maju (+) / mundur (-) menuju tengah zona aman, untuk bridge MAVLink."""
        if ranging is None:
            return 0.0
        return ranging.distance_m - 0.5 * (self.min_d + self.max_d)
