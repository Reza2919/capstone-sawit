"""
Unit tests untuk modul geodetik palmtag_ranging.spatial.geo.
Memvalidasi formula WGS84 lokal terhadap pustaka geodesi standar industri (pyproj.Geod).
"""
import math
import pytest
from pyproj import Geod

from palmtag_ranging.spatial.geo import (
    offset_to_latlon,
    latlon_to_offset,
    destination,
    distance_m,
    bearing_deg,
    radii_of_curvature,
)

GEOD = Geod(ellps="WGS84")

# Titik uji: Kampar, Riau (dekat ekuator, 0.6 deg N, 101.07 deg E)
REF_LAT = 0.60100
REF_LON = 101.07450


def test_radii_of_curvature():
    M, N = radii_of_curvature(REF_LAT)
    # Pada lintang mendekati 0, M dan N mendekati sumbu semi-mayor WGS84 ~ 6378137 m
    assert 6.33e6 < M < 6.40e6
    assert 6.37e6 < N < 6.38e6


@pytest.mark.parametrize("east_m,north_m", [
    (10.0, 0.0),
    (0.0, 10.0),
    (-25.0, 30.0),
    (100.0, -80.0),
    (500.0, 500.0),  # skala maksimum kebun 25 ha
])
def test_offset_roundtrip(east_m, north_m):
    """Konversi offset -> latlon -> offset harus kembali ke nilai semula dengan presisi sub-milimeter."""
    lat, lon = offset_to_latlon(REF_LAT, REF_LON, east_m, north_m)
    e_back, n_back = latlon_to_offset(REF_LAT, REF_LON, lat, lon)
    assert math.isclose(e_back, east_m, abs_tol=1e-3)
    assert math.isclose(n_back, north_m, abs_tol=1e-3)


@pytest.mark.parametrize("bearing,dist", [
    (0.0, 50.0),
    (45.0, 120.0),
    (90.0, 80.0),
    (180.0, 200.0),
    (270.0, 150.0),
    (315.0, 300.0),
])
def test_geo_against_pyproj(bearing, dist):
    """Bandingkan destination() lokal dengan Geod.fwd WGS84 elipsoid asli."""
    # Hitung dengan modul lokal
    lat_loc, lon_loc = destination(REF_LAT, REF_LON, bearing, dist)

    # Hitung dengan pyproj Geod
    lon_proj, lat_proj, _ = GEOD.fwd(REF_LON, REF_LAT, bearing, dist)

    # Hitung selisih jarak fisik dalam milimeter
    _, _, err_m = GEOD.inv(lon_loc, lat_loc, lon_proj, lat_proj)
    # Untuk jarak < 500 m, error pendekatan flat-earth tangent WGS84 harus < 5 milimeter
    assert err_m < 0.005, f"Error {err_m*1000:.2f} mm melebihi toleransi 5 mm"


def test_distance_and_bearing():
    lat2, lon2 = destination(REF_LAT, REF_LON, 60.0, 100.0)
    d = distance_m(REF_LAT, REF_LON, lat2, lon2)
    b = bearing_deg(REF_LAT, REF_LON, lat2, lon2)
    assert math.isclose(d, 100.0, abs_tol=1e-2)
    assert math.isclose(b, 60.0, abs_tol=1e-2)
