"""Konfigurasi terpusat. Ubah nilai di sini, bukan di dalam kode pipeline."""
from dataclasses import dataclass, field

import torch


@dataclass
class Config:
    # --- Input / output ---
    weights: str = "best.pt"                 # bobot YOLO26 custom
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

    # --- Deteksi & tracking ---
    conf: float = 0.30
    iou: float = 0.28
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
