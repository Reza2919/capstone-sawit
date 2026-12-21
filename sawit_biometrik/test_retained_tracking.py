from unittest import TestCase
from unittest.mock import Mock
import numpy as np
import torch
from ultralytics.engine.results import Results
from config import Config
from retained_tracking import RetainedByteTrack

class RetainedTrackingTests(TestCase):
    def test_unconfirmed_detection_retained_without_duplicate_track(self):
        cfg=Config();frame=np.zeros((480,640,3),np.uint8)
        first=[10.,10.,70.,70.,.9,0.]
        second=[300.,100.,360.,160.,.32,0.]
        model=Mock()
        model.predict.side_effect=[[Results(frame,'test.jpg',{0:'MATANG'},boxes=torch.tensor(boxes))]
                                   for boxes in [[first],[first,second],[first,second]]]
        tracker=RetainedByteTrack(cfg)
        r,p,n=tracker.step(model,frame,cfg)
        self.assertEqual((len(r.boxes),len(p),n),(1,0,1))
        r,p,n=tracker.step(model,frame,cfg)
        self.assertEqual((len(r.boxes),len(p),n),(1,1,2))
        self.assertEqual(p[0]['detection_index'],1)
        self.assertNotIn('track_id',p[0])
        r,p,n=tracker.step(model,frame,cfg)
        self.assertEqual((len(r.boxes),len(p),n),(2,0,2))
        self.assertEqual(len(set(r.boxes.id.tolist())),2)
