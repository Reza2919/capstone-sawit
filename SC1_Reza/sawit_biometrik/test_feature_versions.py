import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock
import numpy as np
import torch
from ultralytics.engine.results import Results
from config import Config
from fingerprint import FingerprintExtractor,FEATURE_SCHEMA_VERSION,FEATURE_SCHEMA_V2,feature_schema_version
from photo_reference import load_photo_reference,validate_log_schema
from retained_tracking import RetainedByteTrack

class FeatureVersionTests(TestCase):
 def reference(self,path,schema):
  v=np.zeros(515);v[0]=1
  path.write_text(json.dumps(dict(schema_version=1,feature_schema_version=schema,images=[dict(observations=[dict(bio_uid='A',match_vector=v.tolist())])])));return path
 def test_reference_rejects_cross_version(self):
  with TemporaryDirectory() as tmp:
   p=self.reference(Path(tmp)/'reference.json',FEATURE_SCHEMA_V2)
   self.assertEqual(load_photo_reference(p,Config(feature_preprocessing='resnet_default'))[0],['A'])
   with self.assertRaisesRegex(ValueError,'Skema fitur'):load_photo_reference(p,Config())
 def test_legacy_log_cannot_be_exported_as_v2(self):
  with TemporaryDirectory() as tmp:
   root=Path(tmp);p=self.reference(root/'reference.json',FEATURE_SCHEMA_V2);log=root/'log.npz'
   np.savez(log,vec=np.zeros((0,515)))
   with self.assertRaisesRegex(ValueError,'Skema log'):validate_log_schema(log,p)
   np.savez(log,feature_schema_version=np.array(FEATURE_SCHEMA_V2),vec=np.zeros((0,515)))
   validate_log_schema(log,p)
   self.reference(p,FEATURE_SCHEMA_VERSION)
   with self.assertRaisesRegex(ValueError,'Skema log'):validate_log_schema(log,p)
 def test_standard_transform_receives_original_aspect_ratio(self):
  extractor=FingerprintExtractor.__new__(FingerprintExtractor);extractor.device='cpu';shapes=[]
  def transform(t):shapes.append(tuple(t.shape));return torch.zeros((3,224,224))
  extractor.transform=transform;extractor.net=lambda x:torch.ones((1,512))
  result=extractor.deep_embedding(np.zeros((40,120,3),np.uint8))
  self.assertEqual(shapes,[(3,40,120)]);self.assertAlmostEqual(float(np.linalg.norm(result)),1.,places=5)
 def test_schema_default_and_invalid_modes(self):
  self.assertEqual(feature_schema_version(Config()),FEATURE_SCHEMA_VERSION)
  self.assertEqual(feature_schema_version(Config(feature_preprocessing='resnet_default')),FEATURE_SCHEMA_V2)
  with self.assertRaises(ValueError):Config(feature_preprocessing='guess').validate()
  with self.assertRaises(ValueError):Config(feature_roi_source='guess').validate()
 def test_raw_roi_order_follows_detection_index_not_track_order(self):
  frame=np.zeros((480,640,3),np.uint8)
  raw=torch.tensor([[10.,10.,70.,70.,.9,0.],[100.,100.,180.,180.,.8,0.]])
  model=Mock();model.predict.return_value=[Results(frame,'x',{0:'item'},boxes=raw)]
  adapter=RetainedByteTrack.__new__(RetainedByteTrack);adapter.tracker=Mock()
  adapter.tracker.update.return_value=np.array([[101,102,181,182,22,.8,0,1],[11,12,71,72,11,.9,0,0]],np.float32)
  selected,pending,count=adapter.step(model,frame,Config())
  np.testing.assert_array_equal(selected.feature_xyxy,raw.numpy()[[1,0],:4])
  self.assertEqual(selected.boxes.id.tolist(),[22,11]);self.assertEqual(pending,[]);self.assertEqual(count,2)
  self.assertNotEqual(selected.boxes.xyxy.tolist(),selected.feature_xyxy.tolist())

 def test_database_namespace_cannot_mix_feature_versions(self):
  from integration_smoke import ingest
  import sqlite3
  from contextlib import closing
  with TemporaryDirectory() as tmp:
   root=Path(tmp);package=root/'package';package.mkdir();database=root/'demo.sqlite'
   record=dict(mode='REGISTRATION',local_id='A',fingerprint=[1.]+[0.]*514,gps=dict(latitude=None,longitude=None),canopy_position=None,match_info=dict(verified=False))
   (package/'registration.json').write_text(json.dumps([record]));(package/'matching.json').write_text('[]')
   manifest=dict(feature_schema_version=FEATURE_SCHEMA_VERSION,observations=[],source_hashes={})
   (package/'manifest.json').write_text(json.dumps(manifest))
   self.assertEqual(ingest(package,database,'same')['passports'],1)
   manifest['feature_schema_version']=FEATURE_SCHEMA_V2;(package/'manifest.json').write_text(json.dumps(manifest))
   with self.assertRaisesRegex(ValueError,'Feature schema differs'):ingest(package,database,'same')
   with closing(sqlite3.connect(database)) as db:
    self.assertEqual(db.execute('SELECT feature_schema FROM namespace_schemas').fetchone()[0],FEATURE_SCHEMA_VERSION)
    self.assertEqual(db.execute('SELECT COUNT(*) FROM passports').fetchone()[0],1)
