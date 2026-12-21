import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import cv2
import numpy as np
from config import Config
from enroll_photos import enroll
from photo_reference import load_photo_reference

class EnrollmentTests(unittest.TestCase):
    def test_persistent_ids_and_no_overwrite(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            photos = root / "photos"
            photos.mkdir()
            for uid in ("TBS_001", "TBS_002"):
                cv2.imwrite(str(photos / f"{uid}.png"), np.zeros((64, 64, 3), np.uint8))
            vec = np.zeros(515, np.float32)
            vec[0] = 1
            target = root / "reference.json"
            with patch("enroll_photos.FingerprintExtractor") as extractor:
                extractor.return_value.extract.return_value = (vec, vec, (1., 0., 0.))
                enroll(photos, target, Config())
                ids, vectors = load_photo_reference(target)
                self.assertEqual(ids, ["TBS_001", "TBS_002"])
                self.assertEqual(vectors.shape, (2, 515))
                original = target.read_bytes()
                with self.assertRaises(FileExistsError):
                    enroll(photos, target, Config())
                self.assertEqual(original, target.read_bytes())
                self.assertEqual(json.loads(original)["images"][0]["observations"][0]["grade"], None)
