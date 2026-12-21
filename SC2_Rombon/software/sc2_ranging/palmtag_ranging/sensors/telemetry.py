"""
Sumber telemetri MAVLink: antarmuka, simulator, dan koneksi asli (pymavlink).

Bridge MAVLink resmi dikerjakan Haqi (RPL). Kelas `MavlinkTelemetry` di sini hanya
pembaca read-only agar modul SC 2 bisa diuji mandiri di Raspberry Pi.
"""
from __future__ import annotations

import abc
import math
import time
from typing import Callable, Optional

import numpy as np

from ..interfaces import TelemetryFrame
from ..spatial.geo import offset_to_latlon


class TelemetrySource(abc.ABC):
    @abc.abstractmethod
    def read(self, timestamp: Optional[float] = None) -> TelemetryFrame: ...

    def close(self) -> None:  # pragma: no cover
        pass


# ---------------------------------------------------------------------------
# Simulator
# ---------------------------------------------------------------------------
class SimulatedTelemetry(TelemetrySource):
    """
    Menghasilkan telemetri bernoise dari pose asli drone.

    `truth_fn(t)` -> (lat, lon, alt_agl_m, heading_deg, pitch_deg, roll_deg) pose asli.
    Model error GPS: bias random-walk lambat (multipath di bawah kanopi) + white noise.
    """

    def __init__(self, cfg: dict, truth_fn: Callable[[float], tuple],
                 rng: Optional[np.random.Generator] = None):
        s = cfg["sim"]
        self.truth_fn = truth_fn
        self.rng = rng or np.random.default_rng(s["seed"] + 1)
        self.bias_std = float(s["gps_bias_std_m"])
        self.noise_std = float(s["gps_noise_std_m"])
        self.heading_std = float(s["heading_std_deg"])
        self.alt_std = float(s["alt_std_m"])
        self._bias = self.rng.normal(0.0, self.bias_std, size=2)  # (east, north)
        self._last_t: Optional[float] = None

    def read(self, timestamp: Optional[float] = None) -> TelemetryFrame:
        ts = time.time() if timestamp is None else timestamp
        lat, lon, alt, hdg, pitch, roll = self.truth_fn(ts)
        # Random walk bias (Ornstein-Uhlenbeck, tau = 30 s)
        if self._last_t is not None:
            dt = max(0.0, ts - self._last_t)
            a = math.exp(-dt / 30.0)
            self._bias = a * self._bias + math.sqrt(1 - a * a) * self.rng.normal(0, self.bias_std, 2)
        self._last_t = ts
        e = self._bias[0] + self.rng.normal(0, self.noise_std)
        n = self._bias[1] + self.rng.normal(0, self.noise_std)
        nlat, nlon = offset_to_latlon(lat, lon, e, n)
        return TelemetryFrame(
            timestamp=ts, lat=nlat, lon=nlon,
            alt_agl_m=alt + self.rng.normal(0, self.alt_std),
            heading_deg=(hdg + self.rng.normal(0, self.heading_std)) % 360.0,
            pitch_deg=pitch + self.rng.normal(0, 0.5),
            roll_deg=roll + self.rng.normal(0, 0.5),
        )


# ---------------------------------------------------------------------------
# Hardware
# ---------------------------------------------------------------------------
class MavlinkTelemetry(TelemetrySource):  # pragma: no cover - butuh Flight Controller
    """Membaca GLOBAL_POSITION_INT, ATTITUDE, GPS_RAW_INT via pymavlink."""

    def __init__(self, cfg: dict):
        from pymavlink import mavutil

        m = cfg["mavlink"]
        self._conn = mavutil.mavlink_connection(m["connection"], baud=int(m["baud"]))
        self._conn.wait_heartbeat(timeout=10)
        self._state = dict(lat=0.0, lon=0.0, alt=0.0, hdg=0.0, pitch=0.0, roll=0.0, fix=0)

    def _pump(self) -> None:
        while True:
            msg = self._conn.recv_match(type=["GLOBAL_POSITION_INT", "ATTITUDE", "GPS_RAW_INT"],
                                        blocking=False)
            if msg is None:
                return
            t = msg.get_type()
            if t == "GLOBAL_POSITION_INT":
                self._state.update(lat=msg.lat / 1e7, lon=msg.lon / 1e7,
                                   alt=msg.relative_alt / 1000.0)
                if msg.hdg != 65535:
                    self._state["hdg"] = msg.hdg / 100.0
            elif t == "ATTITUDE":
                self._state.update(pitch=math.degrees(msg.pitch), roll=math.degrees(msg.roll))
            elif t == "GPS_RAW_INT":
                self._state["fix"] = msg.fix_type

    def read(self, timestamp: Optional[float] = None) -> TelemetryFrame:
        self._pump()
        s = self._state
        return TelemetryFrame(time.time() if timestamp is None else timestamp,
                              s["lat"], s["lon"], s["alt"], s["hdg"],
                              s["pitch"], s["roll"], s["fix"])

    def close(self) -> None:
        self._conn.close()
