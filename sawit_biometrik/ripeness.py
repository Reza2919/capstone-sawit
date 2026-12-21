"""Conservative spatial fusion of separate ripeness detections; never verifies maturity."""
from pathlib import Path
import numpy as np
from ultralytics import YOLO


def iou(a,b):
 w=max(0,min(a[2],b[2])-max(a[0],b[0]));h=max(0,min(a[3],b[3])-max(a[1],b[1]))
 intersection=w*h;union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection
 return intersection/union if union>0 else 0.


def associate(targets,detections,threshold=.5):
 if not np.isfinite(threshold) or not 0<threshold<=1:raise ValueError('Invalid maturity association IoU')
 for box in list(targets)+[d['box'] for d in detections]:
  if len(box)!=4 or not np.isfinite(box).all() or box[2]<=box[0] or box[3]<=box[1]:raise ValueError('Invalid maturity box')
 matrix=np.array([[iou(t,d['box']) for d in detections] for t in targets]).reshape(len(targets),len(detections))
 rows=[]
 for index in range(len(targets)):
  matches=np.where(matrix[index]>=threshold)[0]
  row=dict(grade=None,confidence=None,verified=False,status='NO_SPATIAL_MATCH',association_iou=None,source_class=None)
  if len(matches):
   j=int(matches[0])
   if len(matches)!=1 or int(np.sum(matrix[:,j]>=threshold))!=1:row['status']='AMBIGUOUS_SPATIAL_MATCH'
   else:
    d=detections[j];row.update(grade=d['grade'],confidence=d['confidence'],source_class=d['source_class'],association_iou=float(matrix[index,j]),status='UNVERIFIED_MODEL_PREDICTION')
  rows.append(row)
 return rows


class RipenessPredictor:
 def __init__(self,weights,cfg):
  if not Path(weights).is_file():raise FileNotFoundError(f'Bobot kematangan tidak ditemukan: {weights}')
  self.model=YOLO(str(weights));self.cfg=cfg
  mapped={cfg.grade_aliases.get(str(v).strip().upper()) for v in self.model.names.values()}
  if mapped!={'MENTAH','MATANG','OVERRIPE'}:raise ValueError('Model pendamping harus memiliki tiga kelas kematangan yang dikenali')
 def predict(self,frame,targets):
  if not targets:return []
  r=self.model.predict(frame,conf=self.cfg.conf,iou=self.cfg.iou,device=self.cfg.device,verbose=False)[0]
  detections=[]
  for box,cls,conf in zip(r.boxes.xyxy.cpu().tolist(),r.boxes.cls.int().cpu().tolist(),r.boxes.conf.cpu().tolist()):
   name=str(r.names[cls]);grade=self.cfg.grade_aliases.get(name.strip().upper())
   if grade:detections.append(dict(box=box,grade=grade,source_class=name,confidence=float(conf)))
  return associate(targets,detections)
