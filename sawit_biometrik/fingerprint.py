"""Ekstraksi fingerprint hybrid: [AR, D_fruitlet, GLCM_Contrast, ResNet18-512D]."""
import cv2
import numpy as np
import torch
import torch.nn as nn
from skimage.feature import graycomatrix, graycoprops
from torchvision import models

FEATURE_SCHEMA_VERSION = "tbs-resnet18-hybrid-v1"
FEATURE_SCHEMA_V2 = "tbs-resnet18-hybrid-v2-default-transform"

def feature_schema_version(cfg):
    return FEATURE_SCHEMA_V2 if cfg.feature_preprocessing == "resnet_default" else FEATURE_SCHEMA_VERSION


_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


class FingerprintExtractor:
    def __init__(self, cfg):
        self.cfg = cfg
        self.device = cfg.device
        self.transform = models.ResNet18_Weights.DEFAULT.transforms() if cfg.feature_preprocessing == "resnet_default" else None
        net = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
        net.fc = nn.Identity()                       # buang layer FC -> output 512-D
        self.net = net.eval().to(self.device)

    # ---------- fitur anatomi ----------
    @staticmethod
    def aspect_ratio(outer):
        x1, y1, x2, y2 = outer
        return (x2 - x1) / max(1, (y2 - y1))

    @staticmethod
    def fruitlet_density(core_bgr):
        """Jumlah brondolan via adaptive threshold + contour counting."""
        gray = cv2.cvtColor(cv2.resize(core_bgr, (128, 128)), cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (3, 3), 0)
        th = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY_INV, 11, 2)
        cnts, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return float(sum(1 for c in cnts if 4 <= cv2.contourArea(c) <= 400))

    @staticmethod
    def glcm_features(core_bgr, levels=32):
        """Fitur tekstur rata-rata empat arah untuk satu crop BGR uint8.

        Homogenitas/energi tersedia untuk pengembangan multi-RoI berikutnya.
        Vektor matching lama tetap memakai kontras saja.
        """
        if not isinstance(levels, int) or isinstance(levels, bool) or not 2 <= levels <= 256:
            raise ValueError("levels harus bilangan bulat 2 sampai 256")
        if (not isinstance(core_bgr, np.ndarray) or core_bgr.dtype != np.uint8
                or core_bgr.ndim != 3 or core_bgr.shape[2] != 3
                or core_bgr.size == 0):
            raise ValueError("Crop harus citra BGR uint8 yang tidak kosong")
        gray = cv2.cvtColor(cv2.resize(core_bgr, (64, 64)), cv2.COLOR_BGR2GRAY)
        q = (gray.astype(np.uint16) * levels // 256).astype(np.uint8)
        glcm = graycomatrix(q, distances=[1],
                            angles=[0, np.pi / 4, np.pi / 2, 3 * np.pi / 4],
                            levels=levels, symmetric=True, normed=True)
        return {name: float(graycoprops(glcm, name).mean())
                for name in ("contrast", "homogeneity", "energy")}

    @staticmethod
    def glcm_contrast(core_bgr, levels=32):
        return FingerprintExtractor.glcm_features(core_bgr, levels)["contrast"]

    # ---------- deep embedding ----------
    @torch.no_grad()
    def deep_embedding(self, crop_bgr):
        rgb = cv2.cvtColor(cv2.resize(crop_bgr, (224, 224)), cv2.COLOR_BGR2RGB)
        if self.transform is None:
            x = (rgb.astype(np.float32) / 255.0 - _MEAN) / _STD
            x = torch.from_numpy(x).permute(2, 0, 1).unsqueeze(0).to(self.device)
        else:
            # Preserve aspect ratio before the standard crop. Do not pre-resize to square.
            rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
            x = self.transform(torch.from_numpy(rgb.copy()).permute(2, 0, 1)).unsqueeze(0).to(self.device)
        emb = self.net(x).squeeze(0).cpu().numpy()
        return emb / (np.linalg.norm(emb) + 1e-9)    # L2 normalize

    # ---------- gabungan ----------
    def extract(self, frame, outer, core):
        """Return (raw_vec 515-D, match_vec 515-D ternormalisasi, (ar, d, glcm))."""
        cx1, cy1, cx2, cy2 = core
        core_crop = frame[cy1:cy2, cx1:cx2]
        ox1, oy1, ox2, oy2 = outer
        outer_crop = frame[oy1:oy2, ox1:ox2]
        if core_crop.size == 0 or outer_crop.size == 0:
            return None

        ar = self.aspect_ratio(outer)
        d = self.fruitlet_density(core_crop)
        g = self.glcm_contrast(core_crop)
        emb = self.deep_embedding(outer_crop)

        raw = np.concatenate([[ar, d, g], emb]).astype(np.float32)   # hybrid mentah

        c = self.cfg
        hand = np.array([ar / c.ar_scale, d / c.d_scale, g / c.glcm_scale],
                        dtype=np.float32) * c.hand_weight
        mv = np.concatenate([emb, hand]).astype(np.float32)
        mv /= (np.linalg.norm(mv) + 1e-9)
        return raw, mv, (ar, d, g)
