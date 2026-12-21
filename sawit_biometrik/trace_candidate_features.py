"""Feature trace on two diagnostically selected tracks; no matching rule changes."""
import json,hashlib
from pathlib import Path
import cv2,numpy as np,torch
from config import Config
from fingerprint import FingerprintExtractor
from geometry import filter_and_inset,core_roi
from photo_reference import load_photo_reference

if __name__=='__main__':
 base=Path(__file__).resolve().parent;out=base/'output_tracker_ablation_20261205'
 cfg=Config(device='cuda');torch.set_num_threads(4);cv2.setNumThreads(1)
 extractor=FingerprintExtractor(cfg);ids,refs=load_photo_reference(base/'output_capstone_tracking_20261203/photo_reference.json',cfg)
 replay=json.loads((out/'without_score_fusion_tracks.json').read_text())['frames']
 tracks={28:[],79:[]};rows=[];cap=cv2.VideoCapture(str(base/'tbsnew.mp4'))
 try:
  for f in replay:
   ok,img=cap.read();assert ok
   if f['frame']%5:continue
   for tid,b in zip(f['ids'],f['xyxy']):
    if tid not in tracks:continue
    outer=filter_and_inset(b,832,464,cfg)
    if outer is None:continue
    _,v,_=extractor.extract(img,outer,core_roi(outer,cfg.core_margin));tracks[tid].append(v)
    scores=refs@v;best=int(np.argmax(scores));score=float(scores[best])
    rows.append(dict(frame=f['frame'],track_id=tid,box=b,outer_roi=outer,best_reference=ids[best],score=score,candidate=ids[best] if score>=.8 else None))
 finally:cap.release()
 aggregates=[]
 for tid,vectors in tracks.items():
  total=np.sum(vectors,axis=0);total/=np.linalg.norm(total);scores=refs@total;best=int(np.argmax(scores));score=float(scores[best])
  aggregates.append(dict(track_id=tid,sampled_features=len(vectors),best_reference=ids[best],score=score,candidate=ids[best] if score>=.8 else None))
 report=dict(scope='Diagnostic feature trace of selected replay tracks. Their identities are only labelled on the original five-frame subset, not verified across whole trajectories.',threshold=.8,feature_schema_unchanged=True,reference_unchanged=True,aggregation='Normalized sum of every-fifth-frame features; diagnostic subsample, not the original all-frame average.',aggregates=aggregates,samples=rows,production_changed=False)
 (out/'selected_track_features.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps(dict(aggregates=aggregates,frame2370=[r for r in rows if r['frame']==2370]),indent=2),flush=True)
