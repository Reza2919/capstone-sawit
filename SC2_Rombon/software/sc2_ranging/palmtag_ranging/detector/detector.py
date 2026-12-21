"""
Detektor tandan: antarmuka + detektor tiruan (mock).

>>> UNTUK REZA (SC 1) <<<
Model YOLO cukup dibungkus sebagai subclass `BunchDetector` yang mengembalikan
list[BBox] (koordinat piksel pada resolusi kamera di default.yaml). Contoh:

    class YoloDetector(BunchDetector):
        def __init__(self, model_path):
            from ultralytics import YOLO
            self.model = YOLO(model_path)
        def detect(self, frame, timestamp=None):
            r = self.model(frame, verbose=False)[0]
            return [BBox(*b.xyxy[0].tolist(), float(b.conf), r.names[int(b.cls)])
                    for b in r.boxes]
"""
from __future__ import annotations

import abc
from typing import Callable, Optional

import numpy as np

from ..camera import CameraModel
from ..interfaces import BBox


class BunchDetector(abc.ABC):
    @abc.abstractmethod
    def detect(self, frame=None, timestamp: Optional[float] = None) -> list[BBox]: ...


class MockDetector(BunchDetector):
    """
    Memproyeksikan tandan virtual ke bidang gambar.

    `truth_fn(t)` -> list of dict {p_cam: ndarray(3), width_m, height_m, class_name, track_id}
    p_cam adalah pusat tandan di frame kamera (x kanan, y bawah, z depan).
    """

    def __init__(self, cfg: dict, camera: CameraModel, truth_fn: Callable[[float], list[dict]],
                 rng: Optional[np.random.Generator] = None):
        s = cfg["sim"]
        self.cam = camera
        self.truth_fn = truth_fn
        self.pix_std = float(s["bbox_pixel_std"])
        self.dropout = float(s["detection_dropout"])
        self.rng = rng or np.random.default_rng(s["seed"] + 2)

    def detect(self, frame=None, timestamp: Optional[float] = None) -> list[BBox]:
        out: list[BBox] = []
        for obj in self.truth_fn(timestamp or 0.0):
            p = np.asarray(obj["p_cam"], dtype=float)
            if p[2] <= 0.2 or self.rng.random() < self.dropout:
                continue
            u, v = self.cam.project(p)
            half_w = 0.5 * self.cam.fx * obj["width_m"] / p[2]
            half_h = 0.5 * self.cam.fy * obj["height_m"] / p[2]
            n = self.rng.normal(0.0, self.pix_std, 4)
            x1, x2 = u - half_w + n[0], u + half_w + n[1]
            y1, y2 = v - half_h + n[2], v + half_h + n[3]
            # Potong ke batas gambar (seperti output YOLO)
            x1, x2 = np.clip([x1, x2], 0, self.cam.width - 1)
            y1, y2 = np.clip([y1, y2], 0, self.cam.height - 1)
            if x2 - x1 < 4 or y2 - y1 < 4:
                continue
            conf = float(np.clip(self.rng.normal(0.88, 0.05), 0.5, 0.99))
            out.append(BBox(float(x1), float(y1), float(x2), float(y2), conf,
                            obj.get("class_name", "bunch_ripe"), obj.get("track_id")))
        return out
