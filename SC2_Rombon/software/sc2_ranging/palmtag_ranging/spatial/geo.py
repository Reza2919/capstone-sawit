"""
Konversi geodetik WGS84 <-> offset lokal ENU (meter).

PERBAIKAN dari PAYLOAD_LOGIC.md lama:
  Rumus lama  `lat + d*cos(psi)/R`  menghasilkan RADIAN yang dijumlahkan ke DERAJAT.
  Di sini hasil dikonversi ke derajat dan memakai jari-jari kelengkungan elipsoid WGS84
  (meridional M dan prime-vertical N), bukan bola dengan R tetap.

Untuk jarak < 1 km (skala satu kebun) error pendekatan tangent-plane ini < 1 mm,
divalidasi terhadap pyproj.Geod pada tests/test_geo.py.
"""
from __future__ import annotations

import math

WGS84_A = 6378137.0
WGS84_F = 1.0 / 298.257223563
WGS84_E2 = WGS84_F * (2.0 - WGS84_F)


def radii_of_curvature(lat_deg: float) -> tuple[float, float]:
    """(M, N): jari-jari kelengkungan meridian dan prime vertical pada lintang tertentu."""
    s = math.sin(math.radians(lat_deg))
    w = math.sqrt(1.0 - WGS84_E2 * s * s)
    M = WGS84_A * (1.0 - WGS84_E2) / (w ** 3)
    N = WGS84_A / w
    return M, N


def offset_to_latlon(lat0: float, lon0: float, east_m: float, north_m: float) -> tuple[float, float]:
    """Titik referensi + offset (east, north) meter -> (lat, lon) derajat."""
    M, N = radii_of_curvature(lat0)
    dlat = math.degrees(north_m / M)
    dlon = math.degrees(east_m / (N * math.cos(math.radians(lat0))))
    return lat0 + dlat, lon0 + dlon


def latlon_to_offset(lat0: float, lon0: float, lat: float, lon: float) -> tuple[float, float]:
    """(lat, lon) -> offset (east, north) meter relatif terhadap titik referensi."""
    M, N = radii_of_curvature(lat0)
    north = math.radians(lat - lat0) * M
    east = math.radians(lon - lon0) * N * math.cos(math.radians(lat0))
    return east, north


def destination(lat0: float, lon0: float, bearing_deg: float, distance_m: float) -> tuple[float, float]:
    """Titik tujuan dari titik awal, azimuth (0 = Utara), dan jarak horizontal."""
    b = math.radians(bearing_deg)
    return offset_to_latlon(lat0, lon0, distance_m * math.sin(b), distance_m * math.cos(b))


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    e, n = latlon_to_offset(lat1, lon1, lat2, lon2)
    return math.hypot(e, n)


def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    e, n = latlon_to_offset(lat1, lon1, lat2, lon2)
    return math.degrees(math.atan2(e, n)) % 360.0


def utm_epsg_for(lat: float, lon: float) -> int:
    """Kode EPSG zona UTM (Riau/Jambi umumnya 47N = 32647 atau 48N/S)."""
    zone = int((lon + 180.0) // 6.0) + 1
    return (32600 if lat >= 0 else 32700) + zone
