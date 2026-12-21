import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np
from evaluate_reviewed import assess,digest
from fingerprint import FEATURE_SCHEMA_VERSION

class ReviewedEvaluationTests(TestCase):
    def fixture(self,root,reviewed=True):
        a,b=np.eye(2,515)
        negative=-(a+b)/np.sqrt(2)
        ref=root/'ref.json';npz=root/'log.npz';labels=root/'labels.json'
        ref.write_text(json.dumps({'schema_version':1,'feature_schema_version':FEATURE_SCHEMA_VERSION,
            'images':[{'observations':[{'bio_uid':'A','match_vector':a.tolist()},{'bio_uid':'B','match_vector':b.tolist()}]}]}))
        np.savez(npz,frame=np.arange(5),track_id=np.arange(5),vec=[a,b,negative,b,a],grade=['MATANG']*5)
        rows=[]
        for i,uid in enumerate(['A','A','B','OTHER',None]):
            rows.append({'sample_key':f'{i}:{i}','object_type':'non_tbs' if uid is None else 'tbs',
                'true_id':uid,'reviewer':'synthetic_test','reviewed':reviewed,
                'true_grade':('MATANG' if i==0 else 'MENTAH') if i<2 else None,
                'grade_reviewer':'synthetic_test'})
        labels.write_text(json.dumps({'source_npz_sha256':digest(npz),'reference_sha256':digest(ref),'samples':rows}))
        return npz,ref,labels

    def test_missing_review_produces_no_accuracy(self):
        with TemporaryDirectory() as tmp:
            args=self.fixture(Path(tmp),False)
            r=assess(*args)
            self.assertEqual(r['status'],'NEEDS_REVIEW');self.assertIsNone(r['metrics'])
            self.assertEqual(r['pending_samples'],5)

    def test_known_wrong_reject_unknown_and_non_tbs_are_separate(self):
        with TemporaryDirectory() as tmp:
            args=self.fixture(Path(tmp))
            r=assess(*args);m=r['metrics']
            self.assertEqual(m['outcomes'],dict(correct_match=1,wrong_identity=1,known_rejected=1,unknown_tbs_false_accept=1,non_tbs_false_accept=1))
            self.assertAlmostEqual(m['rank1_known'],1/3)
            self.assertAlmostEqual(m['verification']['FAR'],2/5)
            self.assertAlmostEqual(m['verification']['FRR'],2/3)
            self.assertEqual(m['grading']['accuracy'],.5)
            self.assertFalse(r['independent_field_accuracy_verified'])

    def test_wrong_source_or_duplicate_labels_rejected(self):
        with TemporaryDirectory() as tmp:
            npz,ref,path=self.fixture(Path(tmp))
            labels=json.loads(path.read_text());labels['source_npz_sha256']='wrong'
            path.write_text(json.dumps(labels))
            with self.assertRaises(ValueError):assess(npz,ref,path)
            labels['source_npz_sha256']=digest(npz);labels['samples'].append(labels['samples'][0])
            path.write_text(json.dumps(labels))
            with self.assertRaises(ValueError):assess(npz,ref,path)

    def test_uncertain_samples_do_not_silently_disappear(self):
        with TemporaryDirectory() as tmp:
            npz,ref,path=self.fixture(Path(tmp))
            labels=json.loads(path.read_text());labels['samples'][0]['object_type']='uncertain'
            path.write_text(json.dumps(labels))
            r=assess(npz,ref,path)
            self.assertIsNone(r['metrics']);self.assertEqual(r['pending_samples'],1)
