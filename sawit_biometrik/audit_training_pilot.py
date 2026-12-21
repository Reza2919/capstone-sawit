"""Read-only technical audit of the failed localization pilot."""
import csv,inspect,json,hashlib,sys
from pathlib import Path
import cv2,torch,numpy as np
from ultralytics import YOLO
from ultralytics.engine.trainer import BaseTrainer
from ultralytics.nn.tasks import DetectionModel
from config import Config
from geometry import filter_and_inset
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from evaluate_video_annotations import evaluate

if __name__=='__main__':
 root=Path(__file__).resolve().parents[1]
 out=root/'sawit_biometrik/output_training_technical_audit_20261204';out.mkdir(exist_ok=False)
 pilot=root/'sawit_biometrik/output_localization_pilot_20261204'
 assert torch.cuda.is_available()
 paths={'baseline':root/'sawit_biometrik/best.pt','pilot_best':pilot/'training/weights/best.pt','pilot_last':pilot/'training/weights/last.pt'}
 batches={}
 for split,folder,name in [('train','output_training_review_20261204','annotations_training_candidate_16frames.json'),('development','output_detection_review_20261203','annotations_tbsnew_8frames.json')]:
  base=root/'sawit_biometrik'/folder
  a=json.loads((base/name).read_text());manifest=json.loads((base/'frames.json').read_text())
  dims={f['frame']:(f['width'],f['height']) for f in manifest['frames']}
  assert all(r['reviewed'] for r in a['annotations'])
  batches[split]=(a['annotations'],dims)
 images={};cap=cv2.VideoCapture(str(root/'sawit_biometrik/tbsnew.mp4'))
 try:
  for frame in sorted(set(f for _,dims in batches.values() for f in dims)):
   cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,img=cap.read();assert ok;images[frame]=img
 finally:cap.release()
 cfg=Config(device='cuda');results=[];heads={};details=[]
 for name,path in paths.items():
  model=YOLO(str(path));head=model.model.model[-1]
  heads[name]=dict(names=model.names,nc=head.nc,parameters=sum(p.numel() for p in model.model.parameters()),state_shapes={k:list(v.shape) for k,v in model.model.state_dict().items() if k.startswith('model.23.')})
  for confidence in [.30,.01]:
   rows=[]
   for frame,image in images.items():
    pred=model.predict(image,imgsz=640,conf=confidence,iou=.28,device=0,verbose=False)[0]
    detections=[]
    for box,score in zip(pred.boxes.xyxy.cpu().tolist(),pred.boxes.conf.cpu().tolist()):
     passed=filter_and_inset(box,832,464,cfg) is not None
     rows.append(dict(model=name,frame=frame,confidence=score,passes_geometry=str(passed),**dict(zip(('x1','y1','x2','y2'),box))))
     detections.append(dict(box=box,confidence=score,passes_geometry=passed))
    details.append(dict(model=name,confidence=confidence,frame=frame,detections=detections))
   for split,(annotations,dims) in batches.items():
    for filtered in [False,True]:
     r=evaluate(rows,annotations,dims,name,filtered);r.update(split=split,confidence=confidence,gt_boxes=sum(len(a['boxes']) for a in annotations));results.append(r)
     print(json.dumps(r),flush=True)
 curve=list(csv.DictReader((pilot/'training/results.csv').open()))
 source=YOLO(str(paths['baseline'])).model
 target=DetectionModel(source.yaml,ch=3,nc=1,verbose=False)
 ss=source.state_dict();ts=target.state_dict()
 mismatches={k:dict(source=list(ss[k].shape),target=list(v.shape)) for k,v in ts.items() if k in ss and ss[k].shape!=v.shape}
 trainer_source=inspect.getsource(BaseTrainer)
 (out/'installed_trainer_source.txt').write_text(trainer_source,encoding='utf-8')
 (out/'installed_weight_loading_source.txt').write_text(inspect.getsource(DetectionModel.load),encoding='utf-8')
 summary=dict(scope='Read-only audit; original v1 training labels used for fair in-sample measurement',results=results,heads=heads,class_count_shape_mismatches=mismatches,curve_first=curve[0],curve_last=curve[-1],epochs=len(curve),weights_sha256={k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in paths.items()},production_changed=False,training_performed=False,low_confidence_is_diagnostic_only=True,predictions=details)
 (out/'audit.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
 print('AUDIT COMPLETE',flush=True)
