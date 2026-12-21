"""Virtual RFID: registry paspor digital + pencocokan cosine similarity."""
import json
from collections import Counter
from datetime import datetime

import numpy as np


class PassportRegistry:
    def __init__(self, cfg):
        self.cfg = cfg
        self.passports = []          # list of dict

    def match(self, vec, excluded=()):
        """Return (index_terbaik, skor) atau (None, 0.0) tanpa kandidat."""
        candidates = [i for i in range(len(self.passports)) if i not in excluded]
        if not candidates:
            return None, 0.0
        mat = np.stack([self.passports[i]["vec"] for i in candidates])
        sims = mat @ vec             # vektor sudah L2-normalized -> dot = cosine
        i = int(np.argmax(sims))
        return candidates[i], float(sims[i])

    def similarity(self, idx, vec):
        return float(self.passports[idx]["vec"] @ vec)

    def register(self, vec, grade, metrics, frame_idx):
        n = len(self.passports) + 1
        self.passports.append({
            "id": f"VRFID-TBS-{n:04d}",
            "vec": vec,
            "grade_votes": Counter([grade]),
            "metrics": metrics,
            "first_frame": frame_idx,
            "last_frame": frame_idx,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })
        return len(self.passports) - 1

    def update(self, idx, grade, frame_idx):
        p = self.passports[idx]
        p["grade_votes"][grade] += 1
        p["last_frame"] = frame_idx

    def pid(self, idx):
        return self.passports[idx]["id"]

    def export_json(self, path):
        data = []
        for p in self.passports:
            ar, d, g = p["metrics"]
            data.append({
                "rfid_id": p["id"],
                "status_kematangan": p["grade_votes"].most_common(1)[0][0],
                "grade_votes": dict(p["grade_votes"]),
                "timestamp": p["timestamp"],
                "origin_block": self.cfg.origin_block,
                "first_frame": p["first_frame"],
                "last_frame": p["last_frame"],
                "metrik_anatomi": {"AR": round(ar, 4), "D_fruitlet": round(d, 2),
                                   "GLCM_contrast": round(g, 2)},
            })
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
