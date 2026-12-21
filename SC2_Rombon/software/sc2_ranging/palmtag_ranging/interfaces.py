"""
Kontrak data (data contract) modul SC 2.

Semua modul berkomunikasi HANYA melalui dataclass di file ini, sehingga:
  * Detektor tiruan bisa diganti model YOLO milik Reza (SC 1) tanpa mengubah kode lain.
  * Simulator sensor bisa diganti driver hardware asli tanpa mengubah kode lain.
  * Output untuk Rafael (RD 1, Bio-UID) memiliki format yang tetap.

Konvensi sudut & sumbu (dipakai di seluruh modul):
  * heading / azimuth : derajat dari Utara sejati, searah jarum jam (0 = N, 90 = E).
  * Frame lokal ENU   : X = Timur (East), Y = Utara (North), Z = Atas (Up), satuan meter.
  * Koordinat global  : WGS84 (EPSG:4326), derajat desimal.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# INPUT dari SC 1 (Reza) — hasil deteksi YOLO
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class BBox:
    """Bounding box tandan dalam koordinat piksel (x1, y1) kiri-atas, (x2, y2) kanan-bawah."""
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float = 1.0
    class_name: str = "bunch_ripe"
    track_id: Optional[int] = None

    @property
    def width(self) -> float:
        return max(0.0, self.x2 - self.x1)

    @property
    def height(self) -> float:
        return max(0.0, self.y2 - self.y1)

    @property
    def cx(self) -> float:
        return 0.5 * (self.x1 + self.x2)

    @property
    def cy(self) -> float:
        return 0.5 * (self.y1 + self.y2)

    def contains(self, u: float, v: float) -> bool:
        return self.x1 <= u <= self.x2 and self.y1 <= v <= self.y2


# ---------------------------------------------------------------------------
# INPUT dari sensor
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ToFReading:
    """Satu bacaan VL53L1X. `valid=False` jika sensor melapor status error / out-of-range."""
    timestamp: float
    distance_m: float
    valid: bool
    signal_rate: Optional[float] = None  # MCPS, tersedia di hardware asli


@dataclass(frozen=True)
class TelemetryFrame:
    """Subset telemetri MAVLink (GLOBAL_POSITION_INT + ATTITUDE) — dari Haqi (RPL)."""
    timestamp: float
    lat: float              # derajat WGS84
    lon: float              # derajat WGS84
    alt_agl_m: float        # ketinggian di atas tanah (relative_alt)
    heading_deg: float      # 0..360, 0 = Utara
    pitch_deg: float = 0.0  # hidung ke atas positif
    roll_deg: float = 0.0
    gps_fix: int = 3        # 0-1 no fix, 2 = 2D, 3 = 3D


# ---------------------------------------------------------------------------
# Hasil internal SC 2
# ---------------------------------------------------------------------------
class RangingSource(str, Enum):
    FUSED = "FUSED"
    TOF_ONLY = "TOF_ONLY"
    VISUAL_ONLY = "VISUAL_ONLY"
    NONE = "NONE"


class HoverState(str, Enum):
    NO_TARGET = "NO_TARGET"
    TOO_CLOSE = "TOO_CLOSE"
    TOO_FAR = "TOO_FAR"
    IN_RANGE = "IN_RANGE"        # dalam jarak aman, belum stabil cukup lama
    HOVER_LOCK = "HOVER_LOCK"    # stabil >= lock_duration -> siap ambil citra biometrik


@dataclass
class RangingResult:
    distance_m: float           # jarak kedalaman (sepanjang sumbu optik) setelah Kalman
    sigma_m: float              # ketidakpastian 1-sigma
    raw_fused_m: float          # jarak fusion sebelum Kalman
    tof_m: Optional[float]
    visual_m: Optional[float]
    source: RangingSource
    tof_weight: float           # 0..1, porsi kontribusi ToF dalam fusion


@dataclass
class SpatialResult:
    # Posisi tandan (global)
    bunch_lat: float
    bunch_lon: float
    bunch_height_m: float       # tinggi tandan di atas tanah (Z)
    # Pohon induk
    tree_id: Optional[str]      # dari inventaris GeoJSON (None jika tidak cocok)
    tree_lat: float
    tree_lon: float
    tree_match_dist_m: Optional[float]
    # Cartesian lokal kanopi (origin = pusat batang di tanah, ENU)
    theta_deg: float            # azimuth tandan dari pusat batang
    radius_m: float
    x_m: float
    y_m: float
    z_m: float
    sector: str                 # N, NE, E, ...
    cartesian_id: str           # contoh "NE-Z3.5" -> dipakai Rafael untuk Bio-UID


# ---------------------------------------------------------------------------
# OUTPUT untuk RD 1 (Rafael) & RPL (Haqi)
# ---------------------------------------------------------------------------
@dataclass
class SC2Output:
    timestamp: float
    bbox: BBox
    ranging: RangingResult
    spatial: Optional[SpatialResult]
    hover_state: HoverState
    telemetry: TelemetryFrame
    extras: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["ranging"]["source"] = self.ranging.source.value
        d["hover_state"] = self.hover_state.value
        return d
