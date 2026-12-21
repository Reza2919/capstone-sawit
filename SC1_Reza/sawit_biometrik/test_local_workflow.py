import argparse
from dataclasses import asdict
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
from types import SimpleNamespace
from main import run_video
from registry import PassportRegistry

import cv2
import numpy as np

from capstone_local import execute
from config import Config
from fingerprint import FEATURE_SCHEMA_VERSION
from photo_reference import load_photo_reference


class LocalWorkflowTests(unittest.TestCase):
    def test_cuda_request_fails_clearly_without_gpu(self):
        with patch('config.torch.cuda.is_available', return_value=False):
            with self.assertRaisesRegex(ValueError,'CUDA tidak tersedia'):
                Config(device='cuda').validate()

    def test_cpu_thread_setting_validation(self):
        for value in [0, -1, True, 1.5]:
            with self.assertRaises(ValueError): Config(cpu_threads=value).validate()
        Config(cpu_threads=4).validate()

    def test_invalid_config_and_reference_mismatch(self):
        for cfg in (Config(conf=float('nan')),Config(log_every=0),Config(core_margin=.5),Config(d_scale=0)):
            with self.assertRaises(ValueError): cfg.validate()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'ref.json'
            p.write_text(json.dumps({'schema_version':1,'feature_schema_version':FEATURE_SCHEMA_VERSION,
                'config':asdict(Config(hand_weight=.5)), 'images':[]}))
            with self.assertRaisesRegex(ValueError,'hand_weight'):
                load_photo_reference(p,Config())

    def test_offline_workflow_exports_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);weights=root/'best.pt';weights.touch();video=root/'in.mp4';video.touch()
            vec=np.zeros(515,np.float32);vec[0]=1
            ref=root/'ref.json'
            ref.write_text(json.dumps({'schema_version':1,'feature_schema_version':FEATURE_SCHEMA_VERSION,
                'config':asdict(Config()),'images':[{'source':'foto.jpg','observations':[{'bio_uid':'A','grade':None,'match_vector':vec.tolist()}]}]}))
            original=ref.read_bytes()
            args=argparse.Namespace(weights=str(weights),video=str(video),out=str(root/'output'),reference=str(ref),photos=None,identities=None,device='cpu')
            def inference(cfg):
                folder=Path(cfg.out_dir);folder.mkdir()
                writer=cv2.VideoWriter(cfg.out_video,cv2.VideoWriter_fourcc(*'mp4v'),25,(64,64))
                self.assertTrue(writer.isOpened())
                writer.write(np.zeros((64,64,3),np.uint8));writer.release()
                np.savez(cfg.out_log,frame=[0],track_id=[1],passport=['UNKNOWN'],score=[.5],vec=[vec],grade=['MATANG'])
                (folder/'processing_summary.json').write_text(json.dumps({'frames_decoded':1}))
                (folder/'video_photo_matches.json').write_text(json.dumps({'video_source':'in.mp4','match_threshold':.8,'tracks':[]}))
            with patch('capstone_local.run',side_effect=inference):
                status=execute(args)
                self.assertEqual(status['status'],'COMPLETE_LOCAL')
                self.assertEqual(status['verified_output_frames'],1)
                self.assertEqual(status['logged_predictions'],{'UNKNOWN':1})
                exported=json.loads((root/'output/export/unknown_pending.json').read_text())
                self.assertIsNone(exported[0]['local_id'])
                self.assertFalse(exported[0]['match_info']['verified'])
                self.assertEqual(json.loads((root/'output/export/matching.json').read_text()),[])
                self.assertTrue((root/'output/paket_lokal.zip').is_file())
                with self.assertRaises(FileExistsError): execute(args)
            self.assertEqual(original,ref.read_bytes())

    def test_real_video_without_detections_saves_empty_fingerprints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/'input.mp4'
            writer=cv2.VideoWriter(str(source),cv2.VideoWriter_fourcc(*'mp4v'),25,(64,64))
            self.assertTrue(writer.isOpened())
            for _ in range(2): writer.write(np.zeros((64,64,3),np.uint8))
            writer.release()
            cfg=Config(source=str(source),out_dir=tmp,out_video=str(root/'out.mp4'),
                       out_json=str(root/'passports.json'),out_log=str(root/'fingerprints.npz'))
            model=Mock();model.track.return_value=[SimpleNamespace(boxes=None)]
            extractor=Mock()
            run_video(cfg,model,extractor,PassportRegistry(cfg))
            extractor.extract.assert_not_called()
            with np.load(cfg.out_log,allow_pickle=False) as d:
                self.assertEqual(d['vec'].shape,(0,515))
            stats=json.loads((root/'processing_summary.json').read_text())
            self.assertEqual(stats['frames_decoded'],2)
            self.assertEqual(stats['logged_samples'],0)

    def test_failed_run_has_explicit_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ['best.pt','in.mp4']:(root/name).touch()
            ref=root/'ref.json';ref.write_text('{}')
            args=argparse.Namespace(weights=str(root/'best.pt'),video=str(root/'in.mp4'),out=str(root/'output'),reference=str(ref),photos=None,identities=None,device='cpu')
            with self.assertRaises(ValueError): execute(args)
            status=json.loads((root/'output/run_status.json').read_text())
            self.assertEqual(status['status'],'FAILED')
            self.assertFalse((root/'output/paket_lokal.zip').exists())


if __name__=='__main__':unittest.main()
