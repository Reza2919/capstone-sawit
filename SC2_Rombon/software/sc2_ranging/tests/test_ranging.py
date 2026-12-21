"""
Unit tests untuk model kamera, pinhole ranging, fusion Kalman, dan canopy mapping.
"""
import math
import numpy as np
import pytest

from palmtag_ranging.camera import CameraModel, body_to_enu, camera_point_to_enu_offset
from palmtag_ranging.interfaces import BBox, HoverState, ToFReading
from palmtag_ranging.ranging.pinhole import PinholeRanger
from palmtag_ranging.ranging.fusion import DistanceFusion
from palmtag_ranging.ranging.hover_logic import HoverController
from palmtag_ranging.spatial.canopy import sector_of, SpatialMapper
from palmtag_ranging.config import load_config


@pytest.fixture
def test_cfg():
    return load_config()


@pytest.fixture
def test_cam(test_cfg):
    return CameraModel.from_config(test_cfg)


# ---------------------------------------------------------------------------
# Camera & Frame Transformations
# ---------------------------------------------------------------------------
def test_camera_projections(test_cam):
    # Titik 3D di depan kamera berjarak 2.0 meter tepat di sumbu optik
    p_cam = np.array([0.0, 0.0, 2.0])
    u, v = test_cam.project(p_cam)
    assert math.isclose(u, test_cam.cx, abs_tol=1e-3)
    assert math.isclose(v, test_cam.cy, abs_tol=1e-3)

    # Backproject kembali
    p_back = test_cam.backproject(u, v, 2.0)
    np.testing.assert_allclose(p_back, p_cam, atol=1e-3)


def test_body_to_enu_orientations():
    # Jika drone menghadap Utara (heading=0), forward adalah North, right adalah East
    R_north = body_to_enu(0.0, 0.0, 0.0)
    forward_enu = R_north @ np.array([1.0, 0.0, 0.0])  # [forward, right, up]
    np.testing.assert_allclose(forward_enu, [0.0, 1.0, 0.0], atol=1e-4)  # East=0, North=1, Up=0

    # Jika drone menghadap Timur (heading=90), forward adalah East, right adalah South
    R_east = body_to_enu(90.0, 0.0, 0.0)
    forward_enu = R_east @ np.array([1.0, 0.0, 0.0])
    np.testing.assert_allclose(forward_enu, [1.0, 0.0, 0.0], atol=1e-4)  # East=1, North=0, Up=0


# ---------------------------------------------------------------------------
# Pinhole Ranger
# ---------------------------------------------------------------------------
def test_pinhole_ranging(test_cfg, test_cam):
    ranger = PinholeRanger(test_cfg, test_cam)
    # Tandan selebar 0.4 m di jarak 2.0 m: lebar piksel w = fx * W / d = 1357 * 0.4 / 2.0 = 271.4 px
    w_px = test_cam.fx * 0.40 / 2.0
    h_px = test_cam.fy * 0.50 / 2.0
    cx, cy = test_cam.cx, test_cam.cy
    bbox = BBox(cx - w_px / 2, cy - h_px / 2, cx + w_px / 2, cy + h_px / 2)

    res = ranger.estimate(bbox)
    assert res is not None
    d, sigma = res
    assert math.isclose(d, 2.0, abs_tol=0.01)
    assert sigma > 0.0


# ---------------------------------------------------------------------------
# Distance Fusion & Outlier Rejection
# ---------------------------------------------------------------------------
def test_distance_fusion(test_cfg):
    fusion = DistanceFusion(test_cfg)
    t = 0.0

    # 1. Update pertama dengan ToF dan Visual yang cocok (2.0 m)
    tof = ToFReading(t, 2.0, valid=True)
    res = fusion.update(t, tof, (2.05, 0.25))
    assert res is not None
    assert math.isclose(res.distance_m, 2.0, abs_tol=0.08)

    # 2. Outlier rejection: ToF mendadak 0.5 m (pantulan daun kecil sesaat) sementara visual tetap 2.0 m
    t += 0.1
    bad_tof = ToFReading(t, 0.5, valid=True)
    res2 = fusion.update(t, bad_tof, (2.02, 0.25))
    assert res2 is not None
    # Filter tidak boleh tertarik jatuh ke 0.5 m!
    assert res2.distance_m > 1.8


# ---------------------------------------------------------------------------
# Hover Logic State Machine
# ---------------------------------------------------------------------------
def test_hover_controller(test_cfg):
    hover = HoverController(test_cfg)
    t = 0.0

    # Tidak ada target
    assert hover.update(t, None) == HoverState.NO_TARGET

    # Terlalu jauh (> 2.5 m)
    from palmtag_ranging.interfaces import RangingResult, RangingSource
    res_far = RangingResult(3.0, 0.05, 3.0, 3.0, 3.0, RangingSource.FUSED, 0.7)
    assert hover.update(t, res_far) == HoverState.TOO_FAR

    # Terlalu dekat (< 1.5 m)
    res_close = RangingResult(1.2, 0.05, 1.2, 1.2, 1.2, RangingSource.FUSED, 0.7)
    assert hover.update(t, res_close) == HoverState.TOO_CLOSE

    # Masuk rentang aman (2.0 m), status awal IN_RANGE
    res_ok = RangingResult(2.0, 0.05, 2.0, 2.0, 2.0, RangingSource.FUSED, 0.7)
    assert hover.update(t, res_ok) == HoverState.IN_RANGE

    # Tahan posisi selama 1.0 detik -> harus mencapai HOVER_LOCK
    t += 1.1
    assert hover.update(t, res_ok) == HoverState.HOVER_LOCK


# ---------------------------------------------------------------------------
# Canopy Sectors & Cartesian ID
# ---------------------------------------------------------------------------
def test_canopy_sectors():
    assert sector_of(0.0) == "N"
    assert sector_of(45.0) == "NE"
    assert sector_of(90.0) == "E"
    assert sector_of(135.0) == "SE"
    assert sector_of(180.0) == "S"
    assert sector_of(225.0) == "SW"
    assert sector_of(270.0) == "W"
    assert sector_of(315.0) == "NW"
    assert sector_of(355.0) == "N"
