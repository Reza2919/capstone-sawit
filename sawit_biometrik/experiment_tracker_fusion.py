"""Cache unchanged detector outputs once, replay two ByteTrack configurations."""
import json,hashlib,time
from pathlib import Path
from types import SimpleNamespace
import cv2,numpy as np,torch
from ultralytics import YOLO
from ultralytics.engine.results import Boxes
from ultralytics.trackers.byte_tracker import BYTETracker
from ultralytics.utils import YAML
from ultralytics.utils.checks import check_yaml
from config import Config
from geometry import filter_and_inset
from evaluate_target_tracking import assess,overlap
from scipy.optimize import linear_sum_assignment

if __name__=='__main__':
 root=Path(__file__).resolve().parents[1];base=root/'sawit_biometrik';out=base/'output_tracker_ablation_20261205'
 out.mkdir(exist_ok=False)
 weights=base/'output_accumulation_trial_20261204/training/weights/best.pt';source=base/'tbsnew.mp4'
 torch.set_num_threads(4);cv2.setNumThreads(1)
 cfg=Config(device='cuda');model=YOLO(str(weights));cache=[];cap=cv2.VideoCapture(str(source))
 try:
  while True:
   ok,img=cap.read()
   if not ok:break
   pred=model.predict(img,imgsz=640,conf=cfg.conf,iou=cfg.iou,device=0,verbose=False)[0]
   torch.set_num_threads(4)
   cache.append(dict(frame=len(cache),data=pred.boxes.data.cpu().tolist()))
   if len(cache)%250==0:print('Cached',len(cache),flush=True)
 finally:cap.release()
 assert len(cache)==2770
 cache_report=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),weights_sha256=hashlib.sha256(weights.read_bytes()).hexdigest(),conf=cfg.conf,iou=cfg.iou,imgsz=640,frames=cache)
 (out/'raw_detections.json').write_text(json.dumps(cache_report),encoding='utf-8')
 original_truth=json.loads((base/'output_tracking_boxes_20261203/tracking_boxes_reviewed.json').read_text())
 targetframes={r['frame'] for r in original_truth['frames']}
 variants={};options=YAML.load(check_yaml('bytetrack.yaml'))
 for variant,fuse in [('default',True),('without_score_fusion',False)]:
  args=dict(options);args['fuse_score']=fuse
  tracker=BYTETracker(args=SimpleNamespace(**args));frames=[]
  for row in cache:
   data=np.asarray(row['data'],dtype=np.float32).reshape(-1,6)
   tracks=tracker.update(Boxes(data,orig_shape=(464,832)))
   accepted=[r for r in tracks if filter_and_inset(r[:4],832,464,cfg) is not None]
   frames.append(dict(frame=row['frame'],xyxy=[r[:4].tolist() for r in accepted],ids=[int(r[4]) for r in accepted],scores=[float(r[5]) for r in accepted]))
  raw=out/(variant+'_tracks.json');raw.write_text(json.dumps(dict(frames=frames,options=args)),encoding='utf-8')
  predictions=dict(sha256=hashlib.sha256(raw.read_bytes()).hexdigest(),video_sha256=cache_report['source_sha256'],frames=[f for f in frames if f['frame'] in targetframes])
  truth=dict(original_truth,prediction_sha256=predictions['sha256'])
  tracking=assess(predictions,truth)
  development=[]
  for split,folder,name in [('train','output_training_review_20261204','annotations_training_corrected_v2.json'),('development','output_detection_review_20261203','annotations_tbsnew_8frames.json')]:
   labels=json.loads((base/folder/name).read_text());tp=fp=fn=0
   for a in labels['annotations']:
    boxes=[[v*d for v,d in zip(b,[832,464,832,464])] for b in a['boxes']];p=frames[a['frame']]['xyxy'];matched=0
    if boxes and p:
     m=np.array([[overlap(g,b) for b in p] for g in boxes]);ii,jj=linear_sum_assignment(-((m>=.5)*(min(m.shape)+1)+m));matched=int(sum(m[i,j]>=.5 for i,j in zip(ii,jj)))
    tp+=matched;fp+=len(p)-matched;fn+=len(boxes)-matched
   development.append(dict(split=split,tp=tp,fp=fp,fn=fn))
  variants[variant]=dict(tracker_configuration=args,target_subset=tracking,reviewed_frame_counts=development,total_confirmed_geometry_passed=sum(len(f['ids']) for f in frames),distinct_track_ids=len({tid for f in frames for tid in f['ids']}))
  print(variant,json.dumps(dict(targets=tracking['metrics'],reviewed=development)),flush=True)
 report=dict(variants=variants,detector_configuration={k:cache_report[k] for k in ['source_sha256','weights_sha256','conf','iou','imgsz']},changed_factor='fuse_score only; geometry and confidence unchanged',production_changed=False,limitations=['Same-video development experiment, not independent test.','Five-frame coverage does not establish long-term consistency.','Counts of distinct tracks measure fragmentation/activity, not number of physical bunches.','Removing score fusion can admit more false tracks; reviewed-frame FP must be examined.'])
 (out/'comparison.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
