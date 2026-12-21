"""
Modul Geospasial Ketertelusuran Sawit (EUDR Compliant)
- Enkode Geohash 9-karakter (presisi sel ~4,77 m x 4,77 m)
- Validasi Geofencing Point-in-Polygon (Ray-Casting)
- Pembentukan Poligon Batas Blok Kebun (RFC 7946 GeoJSON)
0 ketergantungan pustaka eksternal.
"""

from typing import List, Tuple

_BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"

# Poligon default Blok KMP-TPG-001 (Kampar, Riau) jika basis data kosong
DEFAULT_RIAU_POLYGON: List[List[float]] = [
    [101.074400, 0.600900],
    [101.075500, 0.600900],
    [101.075500, 0.601950],
    [101.074400, 0.601950],
    [101.074400, 0.600900],
]


def encode_geohash(latitude: float, longitude: float, precision: int = 9) -> str:
    """
    Mengenkode koordinat WGS84 (latitude, longitude) menjadi string Geohash Base32.
    Presisi 9 karakter memberikan resolusi spasial ~4,77 meter (sesuai spesifikasi RD 1).
    """
    lat_interval = [-90.0, 90.0]
    lon_interval = [-180.0, 180.0]
    geohash: List[str] = []
    bits = [16, 8, 4, 2, 1]
    bit = 0
    ch = 0
    even = True

    lat = max(-90.0, min(90.0, float(latitude)))
    lon = max(-180.0, min(180.0, float(longitude)))

    while len(geohash) < precision:
        if even:
            mid = (lon_interval[0] + lon_interval[1]) / 2.0
            if lon >= mid:
                ch |= bits[bit]
                lon_interval[0] = mid
            else:
                lon_interval[1] = mid
        else:
            mid = (lat_interval[0] + lat_interval[1]) / 2.0
            if lat >= mid:
                ch |= bits[bit]
                lat_interval[0] = mid
            else:
                lat_interval[1] = mid

        even = not even
        if bit < 4:
            bit += 1
        else:
            geohash.append(_BASE32[ch])
            bit = 0
            ch = 0

    return "".join(geohash)


def compute_estate_polygon(
    coords_lat_lon: List[Tuple[float, float]],
    margin_deg: float = 0.00012,
) -> List[List[float]]:
    """
    Membentuk cincin poligon tertutup GeoJSON [[lon, lat], ...] berlawanan arah jarum jam
    (standar RFC 7946) yang melingkupi seluruh titik pohon pada blok kebun aktif.
    margin_deg ~ 0.00012 derajat (~13,3 meter buffer batas parit kebun).
    """
    if not coords_lat_lon:
        return list(DEFAULT_RIAU_POLYGON)

    lats = [float(c[0]) for c in coords_lat_lon]
    lons = [float(c[1]) for c in coords_lat_lon]

    min_lon = round(min(lons) - margin_deg, 6)
    max_lon = round(max(lons) + margin_deg, 6)
    min_lat = round(min(lats) - margin_deg, 6)
    max_lat = round(max(lats) + margin_deg, 6)

    # Urutan counter-clockwise: SW -> SE -> NE -> NW -> SW
    return [
        [min_lon, min_lat],
        [max_lon, min_lat],
        [max_lon, max_lat],
        [min_lon, max_lat],
        [min_lon, min_lat],
    ]


def point_in_polygon(lat: float, lon: float, polygon_lon_lat: List[List[float]]) -> bool:
    """
    Memvalidasi apakah titik koordinat tandan (lat, lon) berada di dalam poligon
    batas legalitas kebun EUDR menggunakan algoritma Ray-Casting.
    """
    if len(polygon_lon_lat) < 3:
        return False

    x, y = float(lon), float(lat)
    inside = False
    n = len(polygon_lon_lat)

    for i in range(n - 1):
        x1, y1 = float(polygon_lon_lat[i][0]), float(polygon_lon_lat[i][1])
        x2, y2 = float(polygon_lon_lat[i + 1][0]), float(polygon_lon_lat[i + 1][1])

        # Cek tepat pada garis batas dengan toleransi numerik
        if min(x1, x2) - 1e-9 <= x <= max(x1, x2) + 1e-9 and min(y1, y2) - 1e-9 <= y <= max(y1, y2) + 1e-9:
            cross = abs((x - x1) * (y2 - y1) - (y - y1) * (x2 - x1))
            if cross <= 1e-11:
                return True

        intersects = ((y1 > y) != (y2 > y)) and (
            x < (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-15) + x1
        )
        if intersects:
            inside = not inside

    return inside


def extract_tree_id(canopy_position: str) -> str:
    """Memisahkan kode tree_id murni dari string gabungan canopy_position."""
    if not canopy_position:
        return "POHON_UNKNOWN"
    if "_" in canopy_position:
        return canopy_position.rsplit("_", 1)[0]
    return canopy_position
