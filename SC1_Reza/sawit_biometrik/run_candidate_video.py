"""Full-video candidate experiment; production detector and defaults are untouched."""
import json,hashlib,time
from pathlib import Path
from dataclasses import asdict
import cv2,numpy as np,torch
from ultralytics import YOLO
from config import Config
from geometry import filter_and_inset
import retained_tracking
from main import run

if __name__=='__main__':
 root=Path(__file__).resolve().parents[1]
 out=root/'sawit_biometrik/output_candidate_video_20261205'
 if out.exists():raise FileExistsError(out)
 assert torch.cuda.is_available()
 weights=root/'sawit_biometrik/output_accumulation_trial_20261204/training/weights/best.pt'
 candidate=YOLO(str(weights))
 assert candidate.model.model[-1].nc==1 and len(candidate.names)==1
 single_class_name=str(candidate.names[0]).strip().upper()
 reference=root/'sawit_biometrik/output_capstone_tracking_20261203/photo_reference.json'
 source=root/'sawit_biometrik/tbsnew.mp4'
 cfg=Config(weights=str(weights),source=str(source),out_dir=str(out),out_video=str(out/'hasil_kandidat.mp4'),out_log=str(out/'fingerprints.npz'),out_json=str(out/'registry.json'),photo_reference=str(reference),retain_untracked=True,device='cuda')
 cfg.grade_aliases[single_class_name]='UNKNOWN'
 frames=[]
 original=retained_tracking.RetainedByteTrack
 class AuditTracker(original):
  def step(self,model,frame,cfg):
   result,pending,count=super().step(model,frame,cfg)
   h,w=frame.shape[:2]
   boxes=result.boxes
   ids=boxes.id.int().cpu().tolist() if len(boxes) and boxes.id is not None else []
   coords=boxes.xyxy.cpu().tolist() if ids else []
   accepted=[i for i,b in enumerate(coords) if filter_and_inset(b,w,h,cfg) is not None]
   frames.append(dict(frame=len(frames),xyxy=[coords[i] for i in accepted],ids=[ids[i] for i in accepted],raw_count=count,confirmed_before_geometry=len(ids),pending_count=len(pending)))
   return result,pending,count
 retained_tracking.RetainedByteTrack=AuditTracker
 out.mkdir()
 record=dict(status='RUNNING',configuration=asdict(cfg),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),weights_sha256=hashlib.sha256(weights.read_bytes()).hexdigest(),reference_sha256=hashlib.sha256(reference.read_bytes()).hexdigest(),ripeness_available=False,production_changed=False,scope='Same-video development experiment; not independently validated accuracy')
 (out/'run.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
 try:
  run(cfg)
  evidence=dict(video_sha256=record['source_sha256'],frames=frames,geometry_applied=True)
  path=out/'tracking_predictions.json';path.write_text(json.dumps(evidence,indent=2),encoding='utf-8')
  evidence['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
  (out/'tracking_predictions_bound.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
  cap=cv2.VideoCapture(str(out/'hasil_kandidat.mp4'));decoded=0
  try:
   while cap.read()[0]:decoded+=1
  finally:cap.release()
  assert decoded==len(frames)==2770,(decoded,len(frames))
  record.update(status='COMPLETE_FULL_VIDEO',output_decoded_frames=decoded)
 except Exception as e:record.update(status='FAILED',error=str(e));raise
 finally:(out/'run.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
