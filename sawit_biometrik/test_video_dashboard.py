from unittest import TestCase
import cv2,numpy as np
from video_dashboard import SIZE,PANEL_X,card_rects,render
class DashboardTests(TestCase):
 def test_cards_stay_in_panel_and_do_not_overlap(self):
  for n in [1,2,6,10,16]:
   rects=card_rects(n);self.assertEqual(len(rects),n)
   for x1,y1,x2,y2 in rects:
    self.assertGreater(x1,PANEL_X);self.assertGreaterEqual(y1,142);self.assertLessEqual(x2,SIZE[0]);self.assertLessEqual(y2,SIZE[1]-64);self.assertGreater(y2,y1)
   self.assertTrue(all(a[3]<b[1] for a,b in zip(rects,rects[1:])))
 def test_render_does_not_mutate_inference_frame(self):
  image=np.full((464,832,3),90,np.uint8);original=image.copy()
  entries=[dict(outer=[20,20,100,120],track_id=1,passport='TBS_001',grade='MATANG',score=.85,metrics=[.8,12.,4.])]
  canvas=render(image,entries,2370,30,2770)
  np.testing.assert_array_equal(image,original);self.assertEqual(canvas.shape,(SIZE[1],SIZE[0],3))
 def test_all_fields_remain_renderable_for_crowded_frame(self):
  image=np.zeros((464,832,3),np.uint8)
  entries=[dict(outer=[30+i,30+i,180+i,200+i],track_id=i+1,passport='UNKNOWN',grade='UNKNOWN',score=.7,metrics=[1.,5.,2.]) for i in range(10)]
  self.assertEqual(render(image,entries,1,30,2770).shape,(1080,1920,3))

 def test_attached_card_follows_object_across_frame(self):
  from video_callouts import CalloutRenderer
  renderer=CalloutRenderer();entry=dict(track_id=1)
  renderer.place([entry],[(200,200,300,400)])
  card=renderer.place([entry],[(1300,200,1400,400)])[0]
  self.assertLess(abs((card[0]+card[2])/2-1350),400)
