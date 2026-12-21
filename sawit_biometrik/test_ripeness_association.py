from unittest import TestCase
from ripeness import associate
class RipenessAssociationTests(TestCase):
 def detection(self,box,grade='MATANG'):
  return dict(box=box,grade=grade,confidence=.91,source_class='masak')
 def test_exact_match_is_prediction_only(self):
  row=associate([[0,0,100,100]],[self.detection([0,0,100,100])])[0]
  self.assertEqual(row['grade'],'MATANG');self.assertFalse(row['verified']);self.assertEqual(row['association_iou'],1.)
 def test_distant_prediction_is_not_transferred(self):
  row=associate([[0,0,50,50]],[self.detection([100,100,150,150])])[0]
  self.assertIsNone(row['grade']);self.assertEqual(row['status'],'NO_SPATIAL_MATCH')
 def test_conflicting_predictions_remain_unknown(self):
  row=associate([[0,0,100,100]],[self.detection([0,0,100,100]),self.detection([0,0,100,100],'MENTAH')])[0]
  self.assertIsNone(row['grade']);self.assertEqual(row['status'],'AMBIGUOUS_SPATIAL_MATCH')
 def test_one_prediction_not_assigned_to_two_bunches(self):
  rows=associate([[0,0,100,100],[5,5,105,105]],[self.detection([0,0,100,100])])
  self.assertTrue(all(r['grade'] is None for r in rows))
 def test_no_predictions_and_invalid_boxes(self):
  self.assertIsNone(associate([[0,0,10,10]],[])[0]['grade'])
  with self.assertRaises(ValueError):associate([[0,0,0,0]],[])
