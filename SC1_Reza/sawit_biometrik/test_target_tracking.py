from unittest import TestCase
from copy import deepcopy
from evaluate_target_tracking import assess

class TargetTrackingTests(TestCase):
    def fixture(self):
        objects=[{'id':'A','visibility':'visible','bbox':[0,0,10,10]}, {'id':'B','visibility':'visible','bbox':[20,0,30,10]}]
        truth={'prediction_sha256':'p','video_sha256':'v','reviewer':'synthetic', 'target_ids':['A','B'],'width':100,'height':100,
            'frames':[{'frame':1,'reviewed':True,'objects':deepcopy(objects)}, {'frame':2,'reviewed':True,'objects':deepcopy(objects)}]}
        prediction={'sha256':'p','video_sha256':'v','frames':[{'frame':1,'xyxy':[[0,0,10,10],[20,0,30,10]],'ids':[1,2]}, {'frame':2,'xyxy':[[0,0,10,10]],'ids':[3]}]}
        return prediction,truth

    def test_coverage_and_id_change_separate(self):
        pred,truth=self.fixture();r=assess(pred,truth)
        self.assertEqual(r['metrics']['visible_target_instances'],4)
        self.assertEqual(r['metrics']['matched_instances'],3)
        self.assertEqual(r['metrics']['target_tracking_coverage'],.75)
        self.assertEqual(r['metrics']['per_target']['A']['observed_id_switches'],1)
        self.assertEqual(r['metrics']['per_target']['B']['missed_frames'],1)
        self.assertIsNone(r['MOTA']);self.assertIsNone(r['IDF1'])

    def test_unreviewed_and_uncertain_boxes_are_not_ground_truth(self):
        pred,truth=self.fixture();truth['frames'][0]['reviewed']=False
        self.assertIsNone(assess(pred,truth)['metrics'])
        truth['frames'][0]['reviewed']=True;truth['frames'][0]['objects'][0]['visibility']='uncertain'
        self.assertIsNone(assess(pred,truth)['metrics'])

    def test_wrong_sources_and_invalid_boxes_rejected(self):
        pred,truth=self.fixture();truth['prediction_sha256']='wrong'
        with self.assertRaises(ValueError):assess(pred,truth)
        truth['prediction_sha256']='p';truth['frames'][0]['objects'][0]['bbox']=[10,0,0,10]
        with self.assertRaises(ValueError):assess(pred,truth)
