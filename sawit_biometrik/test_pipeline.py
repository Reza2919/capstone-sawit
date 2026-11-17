"""Uji regresi dengan data sintetis; bukan evaluasi akurasi TBS."""
from types import SimpleNamespace
import torch
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from config import Config
from evaluate import far_frr, make_template, pair_scores
from geometry import filter_and_inset
from registry import PassportRegistry
from main import run


class PipelineTests(unittest.TestCase):
    def test_missing_weights_fail_before_model_loading(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("main.YOLO") as model:
                with self.assertRaisesRegex(FileNotFoundError, "Bobot model"):
                    run(Config(weights=str(Path(tmp) / "missing.pt")))
                model.assert_not_called()

    def test_missing_video_fail_before_model_loading(self):
        with tempfile.TemporaryDirectory() as tmp:
            weights = Path(tmp) / "placeholder.pt"
            weights.touch()
            with patch("main.YOLO") as model:
                with self.assertRaisesRegex(FileNotFoundError, "Video input"):
                    run(Config(weights=str(weights), source=str(Path(tmp) / "missing.mp4")))
                model.assert_not_called()

    def test_unlabelled_pairs_are_empty(self):
        df = pd.DataFrame({"true_id": [None], "track_id": [1]})
        gen, imp = pair_scores(df, np.ones((1, 2)), 60, True)
        self.assertEqual((len(gen), len(imp)), (0, 0))

    def test_cross_track_pairs_and_rates(self):
        df = pd.DataFrame({"true_id": ["A", "A", "A", "B"], "track_id": [1, 1, 2, 3]})
        vecs = np.array([[1., 0.], [1., 0.], [1., 0.], [0., 1.]])
        gen, imp = pair_scores(df, vecs, 60, True)
        self.assertEqual((len(gen), len(imp)), (2, 3))
        far, frr = far_frr(gen, imp, [0.8])
        np.testing.assert_array_equal(far, [0.])
        np.testing.assert_array_equal(frr, [0.])

    def test_template_does_not_overwrite_annotations(self):
        with tempfile.TemporaryDirectory() as tmp:
            npz = Path(tmp) / "data.npz"
            gt = Path(tmp) / "labels" / "gt.csv"
            np.savez(npz, track_id=np.array([2, 1, 2]))
            make_template(npz, gt)
            original = gt.read_bytes()
            with self.assertRaises(FileExistsError):
                make_template(npz, gt)
            self.assertEqual(gt.read_bytes(), original)

    def test_hud_does_not_contaminate_fingerprints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            weights, source = root / "test.pt", root / "test.mp4"
            weights.touch()
            source.touch()
            cfg = Config(weights=str(weights), source=str(source), out_dir=tmp,
                         out_video=str(root / "render.mp4"), out_json=str(root / "db.json"),
                         out_log=str(root / "vectors.npz"))
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            boxes = SimpleNamespace(xyxy=torch.tensor([[10., 10., 110., 110.]] * 2),
                                    cls=torch.tensor([0, 0]), id=torch.tensor([1, 2]))
            boxes_type = type("Boxes", (), {"__len__": lambda self: 2})
            wrapped = boxes_type()
            wrapped.__dict__.update(boxes.__dict__)
            vec = np.zeros(515, dtype=np.float32)
            vec[0] = 1
            seen = []
            def extract(image, outer, core):
                seen.append(image.copy())
                return vec, vec, (1., 2., 3.)
            def hud(image, *args):
                image[:] = 255
            with patch("main.YOLO") as model, patch("main.FingerprintExtractor") as extractor, \
                 patch("main.cv2.VideoCapture") as capture, patch("main.cv2.VideoWriter") as writer, \
                 patch("main.draw_hud", side_effect=hud):
                model.return_value.track.return_value = [SimpleNamespace(boxes=wrapped, names={0: "MATANG"})]
                extractor.return_value.extract.side_effect = extract
                capture.return_value.read.side_effect = [(True, frame), (False, None)]
                capture.return_value.get.side_effect = [25., 640., 480., 1.]
                run(cfg)
                self.assertEqual(len(seen), 2)
                self.assertTrue(all(np.count_nonzero(image) == 0 for image in seen))
                writer.return_value.release.assert_called_once()
                with np.load(cfg.out_log, allow_pickle=False) as data:
                    self.assertEqual(data["vec"].shape, (2, 515))

    def test_registry_and_geometry(self):
        cfg = Config()
        registry = PassportRegistry(cfg)
        vec = np.array([1., 0.])
        idx = registry.register(vec, "MATANG", (1., 20., 5.), 0)
        self.assertEqual(registry.match(vec), (idx, 1.))
        registry.update(idx, "MATANG", 5)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "passports.json"
            registry.export_json(path)
            self.assertIn("VRFID-TBS-0001", path.read_text())
        self.assertIsNone(filter_and_inset((0, 0, 640, 480), 640, 480, cfg))
        self.assertIsNotNone(filter_and_inset((10, 10, 110, 110), 640, 480, cfg))


if __name__ == "__main__":
    unittest.main()
