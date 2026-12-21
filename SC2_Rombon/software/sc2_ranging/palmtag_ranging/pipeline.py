"""
Pipeline SC 2 per frame:  BBox (Reza) + ToF + Telemetri (Haqi)  ->  SC2Output (Rafael).
"""
from __future__ import annotations

from typing import Optional

from .camera import CameraModel
from .interfaces import BBox, HoverState, RangingResult, RangingSource, SC2Output, TelemetryFrame, ToFReading
from .ranging.fusion import DistanceFusion
from .ranging.hover_logic import HoverController
from .ranging.pinhole import PinholeRanger
from .spatial.canopy import SpatialMapper
from .spatial.plantation import TreeInventory


class SC2Pipeline:
    def __init__(self, cfg: dict, camera: Optional[CameraModel] = None,
                 inventory: Optional[TreeInventory] = None):
        self.cfg = cfg
        self.cam = camera or CameraModel.from_config(cfg)
        self.pinhole = PinholeRanger(cfg, self.cam)
        self.fusion = DistanceFusion(cfg)
        self.hover = HoverController(cfg)
        self.mapper = SpatialMapper(cfg, self.cam, inventory)
        self._primary_track: Optional[int] = None

    # ------------------------------------------------------------------
    def _select_primary(self, bboxes: list[BBox]) -> BBox:
        """Target utama: track yang sama dengan frame sebelumnya, jika tidak ada -> paling dekat pusat."""
        if self._primary_track is not None:
            for b in bboxes:
                if b.track_id == self._primary_track:
                    return b
        return min(bboxes, key=lambda b: (b.cx - self.cam.cx) ** 2 + (b.cy - self.cam.cy) ** 2)

    def tof_hits(self, bbox: BBox) -> bool:
        """Sumbu ToF sejajar sumbu optik -> ToF mengenai tandan jika bbox memuat titik pusat gambar."""
        return bbox.contains(self.cam.cx, self.cam.cy)

    # ------------------------------------------------------------------
    def process(self, timestamp: float, bboxes: list[BBox], tof: Optional[ToFReading],
                telemetry: TelemetryFrame) -> tuple[HoverState, list[SC2Output]]:
        if not bboxes:
            state = self.hover.update(timestamp, None)
            self.fusion.update(timestamp, None, None)  # biarkan timeout mereset filter
            return state, []

        primary = self._select_primary(bboxes)
        if primary.track_id != self._primary_track:
            self.fusion.reset()
        self._primary_track = primary.track_id

        outputs: list[SC2Output] = []
        hover_state = HoverState.NO_TARGET
        for b in bboxes:
            visual = self.pinhole.estimate(b)
            if b is primary:
                ranging = self.fusion.update(timestamp, tof if self.tof_hits(b) else None, visual)
                hover_state = self.hover.update(timestamp, ranging)
            elif visual is not None:
                ranging = RangingResult(visual[0], visual[1], visual[0], None, visual[0],
                                        RangingSource.VISUAL_ONLY, 0.0)
            else:
                ranging = None
            if ranging is None:
                continue
            spatial = self.mapper.compute(b, ranging, telemetry) if telemetry.gps_fix >= 3 else None
            outputs.append(SC2Output(timestamp, b, ranging, spatial,
                                     hover_state if b is primary else HoverState.NO_TARGET,
                                     telemetry,
                                     {"primary": b is primary,
                                      "correction_m": self.hover.correction_m(ranging) if b is primary else 0.0}))
        outputs.sort(key=lambda o: not o.extras["primary"])
        return hover_state, outputs
