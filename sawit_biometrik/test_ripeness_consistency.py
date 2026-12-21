import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np
from export_rafael import export

class RipenessConsistencyTests(TestCase):
    def fixture(self,root,grade):
        run=root/'run';(run/'video').mkdir(parents=True)
        v=np.zeros(515);v[0]=1
        (run/'photo_reference.json').write_text(json.dumps({'feature_schema_version':'test','images':[{'source':'foto.jpg','observations':[{'bio_uid':'A','grade':'MENTAH','match_vector':v.tolist()}]}]}))
        (run/'video/video_photo_matches.json').write_text(json.dumps({'video_source':'video.mp4','match_threshold':.8}))
        np.savez(run/'video/fingerprints.npz',frame=[0],track_id=[1],passport=['A'],score=[1.],vec=[v],grade=[grade])
        return run

    def test_disagreement_flagged_without_changing_observation(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);export(self.fixture(root,'OVERRIPE'),root/'export')
            row=json.loads((root/'export/ripeness_consistency.json').read_text())[0]
            self.assertEqual(row['status'],'REVIEW_REQUIRED_CONFLICT')
            self.assertFalse(row['verified'])
            self.assertEqual(json.loads((root/'export/matching.json').read_text())[0]['ripeness'],'OVERRIPE')

    def test_agreement_is_still_not_verified(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);export(self.fixture(root,'MENTAH'),root/'export')
            row=json.loads((root/'export/ripeness_consistency.json').read_text())[0]
            self.assertEqual(row['status'],'UNVERIFIED_NO_OBSERVED_CONFLICT')
            self.assertFalse(row['verified'])

    def test_localization_only_has_no_maturity_and_no_false_conflict(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);export(self.fixture(root,'UNKNOWN'),root/'export')
            matching=json.loads((root/'export/matching.json').read_text())[0]
            consistency=json.loads((root/'export/ripeness_consistency.json').read_text())[0]
            self.assertIsNone(matching['ripeness'])
            self.assertFalse(matching['match_info']['verified'])
            self.assertEqual(consistency['accepted_video_prediction_counts'],{})
            self.assertEqual(consistency['status'],'VIDEO_RIPENESS_UNAVAILABLE')
