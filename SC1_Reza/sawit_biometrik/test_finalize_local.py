import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np
from evaluate_reviewed import digest
from finalize_local import assess_pending
from fingerprint import FEATURE_SCHEMA_VERSION

class FinalizationTests(TestCase):
    def fixture(self,root):
        a=np.zeros(515);a[0]=1
        source=root/'pending.json';reference=root/'reference.json';labels=root/'labels.json'
        reference.write_text(json.dumps({'schema_version':1,'feature_schema_version':FEATURE_SCHEMA_VERSION,'images':[{'observations':[{'bio_uid':'A','match_vector':a.tolist()}]}]}))
        source.write_text(json.dumps([{'frame':5,'detection_index':0,'track_id':None,'verified':False,'match_vector':a.tolist(),'candidate_local_id':'A','similarity_score':1.}]))
        labels.write_text(json.dumps({'source_untracked_sha256':digest(source),'samples':[{'frame':5,'detection_index':0,'reviewed':True,'reviewer':'synthetic','object_type':'tbs','true_id':'A'}]}))
        return source,reference,labels

    def test_pending_is_scored_without_creating_track(self):
        with TemporaryDirectory() as tmp:
            s,r,l=self.fixture(Path(tmp));report=assess_pending(s,r,l,.8)
            self.assertEqual(report['outcomes'],{'correct_match':1})
            self.assertFalse(report['details'][0]['temporal_track_confirmed'])

    def test_unreviewed_or_wrong_source_labels_rejected(self):
        with TemporaryDirectory() as tmp:
            s,r,l=self.fixture(Path(tmp));data=json.loads(l.read_text());data['samples'][0]['reviewed']=False;l.write_text(json.dumps(data))
            with self.assertRaises(ValueError):assess_pending(s,r,l,.8)
            data['samples'][0]['reviewed']=True;data['source_untracked_sha256']='bad';l.write_text(json.dumps(data))
            with self.assertRaises(ValueError):assess_pending(s,r,l,.8)

    def test_candidate_inconsistent_with_reference_rejected(self):
        with TemporaryDirectory() as tmp:
            s,r,l=self.fixture(Path(tmp));data=json.loads(s.read_text());data[0]['candidate_local_id']='FORGED';s.write_text(json.dumps(data))
            label=json.loads(l.read_text());label['source_untracked_sha256']=digest(s);l.write_text(json.dumps(label))
            with self.assertRaisesRegex(ValueError,'Prediksi pending'):assess_pending(s,r,l,.8)
