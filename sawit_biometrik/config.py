"""Konfigurasi terpusat. Ubah nilai di sini, bukan di dalam kode pipeline."""
from dataclasses import dataclass, field

import torch


@dataclass
class Config:
    # --- Input / output ---
    weights: str = "best.pt"                 # bobot YOLO26 custom
    ripeness_weights: str | None = None  # optional separate three-class detector
    source: str = "input.mp4"                # video input
    out_dir: str = "output"
    out_video: str = "output/hasil_render.mp4"
    out_json: str = "output/database_paspor_dan_kematangan_tbs.json"
    out_log: str = "output/fingerprints.npz"  # dump vektor untuk evaluate.py
    origin_block: str = "BLOK-A1"            # metadata asal kebun/blok

    # Label model ini: MENTAH adalah alias teknis untuk "kurang masak".
    grade_aliases: dict = field(default_factory=lambda: {
        "KURANG MASAK": "MENTAH", "MASAK": "MATANG", "TERLALU MASAK": "OVERRIPE",
        "MENTAH": "MENTAH", "MATANG": "MATANG", "OVERRIPE": "OVERRIPE",
    })

    video_hud_layout: str = "overlay"  # compact attached cards; sidebar remains optional
    feature_preprocessing: str = "legacy_resize224"
    feature_roi_source: str = "tracker"  # detector requires retained tracking adapter

    # --- Deteksi & tracking ---
    conf: float = 0.30
    iou: float = 0.28
    cpu_threads: int | None = None  # opsi performa, bukan parameter biometrik
    retain_untracked: bool = False  # log deteksi belum dikonfirmasi, bukan track baru
    tracker: str = "bytetrack.yaml"

    # --- Filter geometri anti false positive ---
    ar_min: float = 0.5
    ar_max: float = 1.8
    max_area_ratio: float = 0.30             # maks luas kotak / luas frame
    inset: float = 0.05                      # pangkas margin outer box
    core_margin: float = 0.25                # margin inner core ROI

    # --- Matching virtual RFID ---
    match_threshold: float = 0.80            # rentang 0.78 - 0.82

    # --- Normalisasi fitur handcrafted pada vektor matching ---
    # Fitur mentah punya skala beda (AR ~1, D_fruit ~puluhan, GLCM ~puluhan),
    # sehingga tanpa penskalaan akan mendominasi embedding 512-D (norm = 1).
    ar_scale: float = 2.0
    d_scale: float = 200.0
    glcm_scale: float = 100.0
    hand_weight: float = 0.25                # bobot tiap fitur handcrafted

    # --- Logging untuk evaluasi ---
    log_every: int = 5                       # simpan vektor tiap N frame

    device: str = "cuda" if torch.cuda.is_available() else "cpu"
    photo_reference: str | None = None      # JSON observasi foto berlabel bio_uid

    def validate(self):
        import math
        if self.video_hud_layout not in {"overlay", "sidebar"}:
            raise ValueError("Layout video tidak dikenal")
        if self.feature_preprocessing not in {"legacy_resize224", "resnet_default"}:
            raise ValueError("Preprocessing fitur tidak dikenal")
        if self.feature_roi_source not in {"tracker", "detector"}:
            raise ValueError("Sumber ROI fitur tidak dikenal")
        if self.device == "cuda" and not torch.cuda.is_available():
            raise ValueError("CUDA tidak tersedia; gunakan environment GPU atau device cpu")
        if self.cpu_threads is not None and (isinstance(self.cpu_threads, bool) or not isinstance(self.cpu_threads, int) or self.cpu_threads < 1):
            raise ValueError("cpu_threads harus integer positif atau None")
        numeric = ("conf", "iou", "ar_min", "ar_max", "max_area_ratio", "inset",
                   "core_margin", "match_threshold", "ar_scale", "d_scale", "glcm_scale", "hand_weight")
        for key in numeric:
            if not math.isfinite(getattr(self, key)):
                raise ValueError(f"{key} harus finite")
        if not 0 <= self.conf <= 1 or not 0 <= self.iou <= 1:
            raise ValueError("conf dan iou harus di [0, 1]")
        if not -1 <= self.match_threshold <= 1:
            raise ValueError("match_threshold harus di [-1, 1]")
        if self.log_every < 1 or not isinstance(self.log_every, int):
            raise ValueError("log_every harus integer >= 1")
        if not 0 < self.ar_min <= self.ar_max or not 0 < self.max_area_ratio <= 1:
            raise ValueError("Filter geometri tidak valid")
        if not 0 <= self.inset < .5 or not 0 <= self.core_margin < .5:
            raise ValueError("Margin harus di [0, 0.5)")
        if min(self.ar_scale, self.d_scale, self.glcm_scale) <= 0 or self.hand_weight < 0:
            raise ValueError("Skala fitur harus positif dan bobot nonnegatif")
