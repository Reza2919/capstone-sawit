"""Diagnostic comparison of manual photo crop versus detector photo crop."""
import json,copy,hashlib
from pathlib import Path
import cv2,numpy as np,torch
from ultralytics import YOLO
from config import Config
from fingerprint import FingerprintExtractor
from geometry import core_roi,filter_and_inset
from evaluate_target_tracking import overlap

if __name__=='__main__':
 base=Path(__file__).resolve().parent;out=base/'output_reference_roi_trial_20261205';out.mkdir(exist_ok=False)
 cfg=Config(device='cuda');torch.set_num_threads(4);cv2.setNumThreads(1)
 source=base/'output_capstone_tracking_20261203/photo_reference.json';reference=json.loads(source.read_text());proposal=copy.deepcopy(reference)
 extractor=FingerprintExtractor(cfg);model=YOLO(str(base/'output_accumulation_trial_20261204/training/weights/best.pt'))
 photo_results=[];available=True
 for image in proposal['images']:
  path=base/'foto_pendaftaran'/image['source'];assert hashlib.sha256(path.read_bytes()).hexdigest()==image['sha256']
  img=cv2.imread(str(path));h,w=img.shape[:2]
  prediction=model.predict(img,conf=.3,iou=.28,imgsz=640,device=0,verbose=False)[0];torch.set_num_threads(4)
  row=dict(source=image['source'],detections=len(prediction.boxes),boxes=prediction.boxes.xyxy.cpu().tolist())
  if len(prediction.boxes)!=1:
   available=False;row['status']='AMBIGUOUS_OR_MISSING_PHOTO_DETECTION';photo_results.append(row);continue
  b=prediction.boxes.xyxy.cpu().tolist()[0];x1,y1,x2,y2=b;dx=(x2-x1)*cfg.inset;dy=(y2-y1)*cfg.inset
  outer=[max(0,int(x1+dx)),max(0,int(y1+dy)),min(w,int(x2-dx)),min(h,int(y2-dy))]
  core=core_roi(outer,cfg.core_margin);raw,vec,_=extractor.extract(img,outer,core)
  o=image['observations'][0];o.update(outer_roi_xyxy_px=outer,core_roi_xyxy_px=core,raw_features=raw.tolist(),match_vector=vec.tolist(),roi_source='single_detection_on_user_confirmed_single_bunch_photo')
  row.update(status='EXTRACTED',outer_roi=outer)
  cv2.imwrite(str(out/(path.stem+'_roi.jpg')),img[outer[1]:outer[3],outer[0]:outer[2]])
  photo_results.append(row)
 results=[]
 if available:
  old={o['bio_uid']:np.asarray(o['match_vector']) for i in reference['images'] for o in i['observations']}
  new={o['bio_uid']:np.asarray(o['match_vector']) for i in proposal['images'] for o in i['observations']}
  cache=json.loads((base/'output_tracker_ablation_20261205/raw_detections.json').read_text())
  truth=json.loads((base/'output_tracking_boxes_20261203/tracking_boxes_reviewed.json').read_text())
  cap=cv2.VideoCapture(str(base/'tbsnew.mp4'))
  try:
   for f in truth['frames']:
    cap.set(cv2.CAP_PROP_POS_FRAMES,f['frame']);ok,img=cap.read();assert ok
    detections=cache['frames'][f['frame']]['data']
    for o in f['objects']:
     choices=[(overlap(o['bbox'],b[:4]),b) for b in detections if filter_and_inset(b[:4],832,464,cfg) is not None]
     best,b=max(choices,default=(0,None),key=lambda t:t[0])
     if best<.5:continue
     outer=filter_and_inset(b[:4],832,464,cfg);_,v,_=extractor.extract(img,outer,core_roi(outer,cfg.core_margin))
     for variant,refs in [('manual_photo_roi',old),('detector_photo_roi',new)]:
      scores={uid:float(v@r) for uid,r in refs.items()};uid=max(scores,key=scores.get)
      results.append(dict(frame=f['frame'],expected=o['id'],variant=variant,best_reference=uid,score=scores[uid],accepted_id=uid if scores[uid]>=.8 else None,correct_accept=uid==o['id'] and scores[uid]>=.8))
  finally:cap.release()
  pending=json.loads((base/'output_capstone_tracking_20261203/video/untracked_observations.json').read_text());labels=json.loads((base/'output_capstone_tracking_20261203/reviewed_pending_20261203/labels_reviewed.json').read_text())
  negative={(r['frame'],r['detection_index']) for r in labels['samples'] if r['reviewed'] and r['object_type']=='non_tbs'}
  for o in pending:
   if (o['frame'],o['detection_index']) not in negative:continue
   v=np.asarray(o['match_vector'])
   for variant,refs in [('manual_photo_roi',old),('detector_photo_roi',new)]:
    scores={uid:float(v@r) for uid,r in refs.items()};uid=max(scores,key=scores.get)
    results.append(dict(frame=o['frame'],expected='NON_TBS',variant=variant,best_reference=uid,score=scores[uid],accepted_id=uid if scores[uid]>=.8 else None))
  proposal['reference_roi_experiment']={'source_reference_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'production_changed':False,'same_video_development_only':True}
  (out/'photo_reference_candidate.json').write_text(json.dumps(proposal,indent=2),encoding='utf-8')
 report=dict(photo_detections=photo_results,available=available,threshold=.8,results=results,production_changed=False,limitations=['Only two enrolment photos; crop-selection study is not independent validation.','Positive probes only on five previously reviewed development frames and only where detector reaches IoU .5.','Two reviewed non-TBS regions do not cover all false accept scenarios.','No reference generated from video queries; passport IDs unchanged.'])
 (out/'comparison.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps(report,indent=2),flush=True)
