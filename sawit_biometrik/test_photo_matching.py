from unittest import TestCase
from unittest.mock import Mock
from types import SimpleNamespace
import numpy as np
import torch
from config import Config
from photos import photo_observations

class PhotoMatchingTests(TestCase):
    def test_queries_accept_and_reject_without_registering_identity(self):
        class Boxes:
            xyxy=torch.tensor([[10.,10.,60.,60.],[70.,10.,120.,60.]])
            cls=torch.tensor([0,0]);conf=torch.tensor([.9,.8])
            def __len__(self): return 2
        model=Mock();model.predict.return_value=[SimpleNamespace(boxes=Boxes(),names={0:'MASAK'})]
        a,b=np.eye(2,515,dtype=np.float32)
        extractor=Mock();extractor.extract.side_effect=[(a,a,(1.,0.,0.)),(b,b,(1.,0.,0.))]
        registry=Mock()
        result=photo_observations(Config(),np.zeros((160,240,3),np.uint8),model,extractor,registry,'run',0,(['TBS_001'],np.array([a])))
        self.assertEqual([x['identity_assignment'] for x in result],['candidate','unknown'])
        self.assertEqual([x['candidate_local_id'] for x in result],['TBS_001',None])
        self.assertTrue(all(x['bio_uid'] is None and not x['identity_verified'] for x in result))
        registry.register.assert_not_called();registry.update.assert_not_called()
        self.assertEqual([x['match_score'] for x in result],[1.,0.])

    def test_photo_queries_use_separate_ripeness_model(self):
        class Boxes:
            xyxy=torch.tensor([[10.,10.,60.,60.]])
            cls=torch.tensor([0]);conf=torch.tensor([.9])
            def __len__(self):return 1
        model=Mock();model.predict.return_value=[SimpleNamespace(boxes=Boxes(),names={0:'item'})]
        vector=np.eye(1,515,dtype=np.float32)[0]
        extractor=Mock();extractor.extract.return_value=(vector,vector,(1.,0.,0.))
        maturity=Mock();maturity.predict.return_value=[dict(grade='MATANG',confidence=.87,verified=False,status='UNVERIFIED_MODEL_PREDICTION',association_iou=.9,source_class='masak')]
        registry=Mock()
        rows=photo_observations(Config(),np.zeros((160,240,3),np.uint8),model,extractor,registry,'job',0,(['A'],np.array([vector])),maturity)
        self.assertEqual(rows[0]['grade'],'MATANG')
        self.assertEqual(rows[0]['ripeness_info']['confidence'],.87)
        self.assertFalse(rows[0]['ripeness_verified']);self.assertFalse(rows[0]['identity_verified'])
        registry.register.assert_not_called()
