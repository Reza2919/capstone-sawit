"""Controlled preprocessing diagnostic; does not change v1 vectors or schema."""
import json,types
from pathlib import Path
import cv2,numpy as np,torch
from torchvision.models import ResNet18_Weights
from config import Config
from fingerprint import FingerprintExtractor
from geometry import filter_and_inset,core_roi
from evaluate_target_tracking import overlap

if __name__=='__main__':
 base=Path(__file__).resolve().parent;out=base/'output_tracker_ablation_20261205'
 cfg=Config(device='cuda');torch.set_num_threads(4);cv2.setNumThreads(1)
 extractor=FingerprintExtractor(cfg);legacy=extractor.deep_embedding;transform=ResNet18_Weights.DEFAULT.transforms()
 @torch.no_grad()
 def standard(self,bgr):
  rgb=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
  tensor=torch.from_numpy(rgb.copy()).permute(2,0,1)
  x=transform(tensor).unsqueeze(0).to(self.device)
  e=self.net(x).squeeze(0).cpu().numpy();return e/(np.linalg.norm(e)+1e-9)
 reference=json.loads((base/'output_capstone_tracking_20261203/photo_reference.json').read_text())
 cache=json.loads((out/'raw_detections.json').read_text())['frames']
 truth=json.loads((base/'output_tracking_boxes_20261203/tracking_boxes_reviewed.json').read_text())
 probes=[];cap=cv2.VideoCapture(str(base/'tbsnew.mp4'))
 try:
  for f in truth['frames']:
   cap.set(cv2.CAP_PROP_POS_FRAMES,f['frame']);ok,img=cap.read();assert ok
   for target in f['objects']:
    candidates=[(overlap(target['bbox'],b[:4]),b) for b in cache[f['frame']]['data'] if filter_and_inset(b[:4],832,464,cfg) is not None]
    score,b=max(candidates,default=(0,None),key=lambda t:t[0])
    if score<.5:continue
    outer=filter_and_inset(b[:4],832,464,cfg)
    probes.append(dict(frame=f['frame'],expected=target['id'],image=img.copy(),outer=outer))
  pending=json.loads((base/'output_capstone_tracking_20261203/video/untracked_observations.json').read_text());labels=json.loads((base/'output_capstone_tracking_20261203/reviewed_pending_20261203/labels_reviewed.json').read_text())
  negatives={(r['frame'],r['detection_index']) for r in labels['samples'] if r['reviewed'] and r['object_type']=='non_tbs'}
  for p in pending:
   if (p['frame'],p['detection_index']) not in negatives:continue
   cap.set(cv2.CAP_PROP_POS_FRAMES,p['frame']);ok,img=cap.read();assert ok
   probes.append(dict(frame=p['frame'],expected='NON_TBS',image=img,outer=p['outer_roi_xyxy_px']))
 finally:cap.release()
 results=[]
 for variant in ['legacy_resize224','resnet_default_transform']:
  extractor.deep_embedding=legacy if variant=='legacy_resize224' else types.MethodType(standard,extractor)
  ids=[];refs=[]
  for image in reference['images']:
   img=cv2.imread(str(base/'foto_pendaftaran'/image['source']))
   for o in image['observations']:
    _,v,_=extractor.extract(img,o['outer_roi_xyxy_px'],o['core_roi_xyxy_px']);ids.append(o['bio_uid']);refs.append(v)
  refs=np.stack(refs)
  for p in probes:
   _,v,_=extractor.extract(p['image'],p['outer'],core_roi(p['outer'],cfg.core_margin));scores=refs@v;i=int(np.argmax(scores));s=float(scores[i]);accepted=ids[i] if s>=.8 else None
   results.append(dict(variant=variant,frame=p['frame'],expected=p['expected'],best_reference=ids[i],score=s,accepted_id=accepted,correct_accept=p['expected']==accepted))
 summary=[]
 for variant in ['legacy_resize224','resnet_default_transform']:
  rows=[r for r in results if r['variant']==variant];positive=[r for r in rows if r['expected']!='NON_TBS'];negative=[r for r in rows if r['expected']=='NON_TBS']
  summary.append(dict(variant=variant,positive_probes=len(positive),correct_accepts=sum(r['correct_accept'] for r in positive),negative_probes=len(negative),false_accepts=sum(r['accepted_id'] is not None for r in negative)))
 report=dict(scope='Exploratory preprocessing on detector-matched targets in five development frames plus two reviewed non-TBS regions',threshold=.8,official_transform=str(transform),summary=summary,observations=results,production_changed=False,feature_v1_unchanged=True,limitations=['Only six matched positive probe crops and two negative regions; not independent testing.','Changing preprocessing would require a new feature schema and re-enrollment, never mixing vectors with v1.','No deployment decision based on these few probes.'])
 (out/'preprocessing_comparison.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps(report,indent=2),flush=True)
