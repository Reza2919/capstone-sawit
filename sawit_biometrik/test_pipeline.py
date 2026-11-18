"""Uji regresi dengan data sintetis; bukan evaluasi akurasi TBS."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np
import pandas as pd
import torch

from config import Config
from evaluate import far_frr, make_template, pair_scores
from evaluate_photo_video import evaluate as evaluate_photo_video
from fingerprint import FEATURE_SCHEMA_VERSION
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

    def test_photo_folder_retains_biometrics_and_matches_across_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            weights = root / "test.pt"
            weights.touch()
            first = root / "01.PNG"
            second = root / "02.jpg"
            image = np.zeros((160, 240, 3), dtype=np.uint8)
            for path in (second, first):
                self.assertTrue(cv2.imwrite(str(path), image))
            (root / "03.jpg").write_text("bukan gambar")
            (root / "notes.txt").touch()
            cfg = Config(weights=str(weights), source=str(root), out_dir=tmp)
            boxes = SimpleNamespace(
                xyxy=torch.tensor([[10., 10., 60., 60.], [70., 10., 120., 60.],
                                   [0., 0., 240., 160.]]),
                cls=torch.tensor([0, 0, 0]),
                conf=torch.tensor([.9, .85, .8]),
            )
            box_type = type("PhotoBoxes", (), {"__len__": lambda self: len(self.cls)})
            wrapped = box_type()
            wrapped.__dict__.update(boxes.__dict__)
            embedding = np.zeros(512, dtype=np.float32)
            embedding[0] = 1

            with patch("main.YOLO") as model, \
                 patch("fingerprint.models.resnet18"), \
                 patch("fingerprint.FingerprintExtractor.deep_embedding",
                       return_value=embedding) as deep_embedding:
                model.return_value.predict.return_value = [
                    SimpleNamespace(boxes=wrapped, names={0: "MASAK"})
                ]
                run(cfg)
                model.return_value.track.assert_not_called()
                self.assertEqual(model.return_value.predict.call_count, 2)
                self.assertEqual(deep_embedding.call_count, 4)

            report = json.loads((root / "photo_observations.json").read_text())
            a, b, bad = report["images"]
            self.assertEqual([row["source"] for row in (a, b, bad)],
                             ["01.PNG", "02.jpg", "03.jpg"])
            self.assertEqual(bad["status"], "decode_error")
            self.assertIsNone(bad["annotated_image"])
            for source, record in zip((first, second), (a, b)):
                render = cv2.imread(str(root / record["annotated_image"]))
                self.assertIsNotNone(render)
                self.assertEqual(render.shape, image.shape)
                self.assertTrue(np.any(render[10, 35]))
                self.assertFalse(np.any(render[-1, -1]))
                np.testing.assert_array_equal(cv2.imread(str(source)), image)
            a, b = a["observations"], b["observations"]
            self.assertEqual((len(a), len(b)), (2, 2))
            self.assertEqual(len({o["observation_id"] for o in a + b}), 4)
            self.assertEqual(len({o["provisional_identity_id"] for o in a}), 2)
            self.assertEqual([o["provisional_identity_id"] for o in a],
                             [o["provisional_identity_id"] for o in b])
            self.assertEqual([o["identity_assignment"] for o in b], ["matched"] * 2)
            self.assertEqual(a[0]["grade"], "MATANG")
            self.assertIsNone(a[0]["physical_roi_cm"])
            self.assertIsNone(a[0]["bio_uid"])
            self.assertEqual(len(a[0]["match_vector"]), 515)
            self.assertEqual(len(a[0]["raw_features"]), 515)
            self.assertEqual(a[0]["raw_features"][0], 1.0)
            self.assertAlmostEqual(np.linalg.norm(a[0]["match_vector"]), 1.)

    def test_single_photo_without_detections(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            weights = root / "test.pt"
            weights.touch()
            photo = root / "one.png"
            self.assertTrue(cv2.imwrite(str(photo), np.zeros((20, 20, 3), dtype=np.uint8)))
            cfg = Config(weights=str(weights), source=str(photo), out_dir=tmp)
            with patch("main.YOLO") as model, patch("main.FingerprintExtractor") as extractor:
                model.return_value.predict.return_value = [SimpleNamespace(boxes=None)]
                run(cfg)
                model.return_value.predict.assert_called_once()
                model.return_value.track.assert_not_called()
                extractor.return_value.extract.assert_not_called()

            report = json.loads((root / "photo_observations.json").read_text())
            self.assertEqual(report["images"], [{
                "source": "one.png", "observations": [], "status": "processed",
                "width_px": 20, "height_px": 20,
                "annotated_image": f'photo_renders/{report["run_id"]}/000000.png',
            }])
            annotated = cv2.imread(str(root / report["images"][0]["annotated_image"]))
            np.testing.assert_array_equal(annotated, cv2.imread(str(photo)))


    def test_video_matches_labelled_photo_references_per_track(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            weights, source = root / "test.pt", root / "test.mp4"
            weights.touch()
            source.touch()
            reference = root / "photo_observations.json"
            cfg = Config(weights=str(weights), source=str(source), out_dir=tmp,
                         out_video=str(root / "render.mp4"), out_json=str(root / "db.json"),
                         out_log=str(root / "vectors.npz"), photo_reference=str(reference),
                         log_every=5)
            a, b = np.eye(2, 515, dtype=np.float32)
            report = {
                "schema_version": 1, "feature_schema_version": FEATURE_SCHEMA_VERSION,
                "images": [{"observations": [
                    {"bio_uid": "TBS-001", "match_vector": a.tolist()},
                    {"bio_uid": None, "provisional_identity_id": "temporary",
                     "match_vector": b.tolist()},
                ]}],
            }
            reference.write_text(json.dumps(report))
            frame = np.zeros((480, 640, 3), dtype=np.uint8)

            class Boxes:
                xyxy = torch.tensor([[10., 10., 110., 110.], [150., 20., 250., 120.],
                                     [0., 0., 640., 480.]])
                cls = torch.tensor([0, 0, 0])
                id = torch.tensor([1, 2, 3])

                def __len__(self):
                    return 3

            def feat(vec):
                return vec, vec, (1., 2., 3.)

            with patch("main.YOLO") as model, patch("main.FingerprintExtractor") as extractor, \
                 patch("main.cv2.VideoCapture") as capture, patch("main.cv2.VideoWriter"):
                model.return_value.track.return_value = [
                    SimpleNamespace(boxes=Boxes(), names={0: "MATANG"})
                ]
                capture.return_value.read.side_effect = [
                    (True, frame.copy()), (True, frame.copy()), (False, None)
                ]
                capture.return_value.get.side_effect = [25., 640., 480., 2.]
                extractor.return_value.extract.side_effect = [feat(a), feat(b)] * 2
                run(cfg)

            result = json.loads((root / "video_photo_matches.json").read_text())["tracks"]
            self.assertEqual(result, [
                {"track_id": 1, "feature_count": 2, "status": "candidate",
                 "candidate_bio_uid": "TBS-001", "best_reference_bio_uid": "TBS-001",
                 "cosine_score": 1.0},
                {"track_id": 2, "feature_count": 2, "status": "unknown",
                 "candidate_bio_uid": None, "best_reference_bio_uid": "TBS-001",
                 "cosine_score": 0.0},
                {"track_id": 3, "feature_count": 0, "status": "unknown",
                 "candidate_bio_uid": None, "best_reference_bio_uid": None,
                 "cosine_score": None},
            ])
            np.testing.assert_array_equal(np.load(cfg.out_log)["frame"], [0, 0])
            self.assertEqual(json.loads(reference.read_text()), report)

            report["images"][0]["observations"][0]["bio_uid"] = None
            reference.write_text(json.dumps(report))
            with patch("main.YOLO") as model:
                with self.assertRaisesRegex(ValueError, "bio_uid terverifikasi"):
                    run(cfg)
                model.assert_not_called()

    def test_photo_video_evaluation_reapplies_threshold(self):
        report = {"reference_bio_uids": ["A", "B"], "tracks": [
            {"track_id": 1, "best_reference_bio_uid": "A", "cosine_score": .95},
            {"track_id": 2, "best_reference_bio_uid": "A", "cosine_score": .7},
            {"track_id": 3, "best_reference_bio_uid": "B", "cosine_score": .9},
            {"track_id": 4, "best_reference_bio_uid": None, "cosine_score": None},
        ]}
        labels = {"1": "A", "2": "C", "3": "A", "4": "D"}
        self.assertEqual(evaluate_photo_video(report, labels, [.8, .65, 1.]), [
            dict(threshold=.8, correct_match=1, wrong_match=1, missed_known=0,
                 correct_unknown=2, false_accept=0),
            dict(threshold=.65, correct_match=1, wrong_match=1, missed_known=0,
                 correct_unknown=1, false_accept=1),
            dict(threshold=1., correct_match=0, wrong_match=0, missed_known=2,
                 correct_unknown=2, false_accept=0),
        ])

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
