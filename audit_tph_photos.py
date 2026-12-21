"""Read-only detector check on the 23 supplied TPH photos; no training or registration."""
import json,hashlib,sys
from pathlib import Path
import cv2,torch
sys.path.insert(0,str(Path(__file__).resolve().parent/'sawit_biometrik'))
from ultralytics import YOLO
from config import Config
from geometry import filter_and_inset

if __name__=='__main__':
 base=Path(__file__).resolve().parent/'sawit_biometrik';source=base/'output_drive_audit_20261206';out=base/'output_tph_detection_20261206';out.mkdir(exist_ok=False)
 files=json.loads((source/'downloaded_images.json').read_text());cfg=Config(device='cuda' if torch.cuda.is_available() else 'cpu');torch.set_num_threads(4);cv2.setNumThreads(1)
 models={'baseline_three_class':base/'best.pt','candidate_tree_tuned':base/'output_accumulation_trial_20261204/training/weights/best.pt'}
 reports=[]
 for label,weights in models.items():
  model=YOLO(str(weights));folder=out/label;folder.mkdir();records=[]
  for index,f in enumerate(files,1):
   path=source/f['name'];assert hashlib.sha256(path.read_bytes()).hexdigest()==f['sha256']
   image=cv2.imread(str(path));h,w=image.shape[:2]
   result=model.predict(image,conf=.30,iou=.28,imgsz=640,device=cfg.device,verbose=False)[0];torch.set_num_threads(4)
   rows=[];canvas=image.copy()
   for k,(box,score,cls) in enumerate(zip(result.boxes.xyxy.cpu().tolist(),result.boxes.conf.cpu().tolist(),result.boxes.cls.int().cpu().tolist()),1):
    passed=filter_and_inset(box,w,h,cfg) is not None
    color=(70,210,70) if passed else (70,70,235)
    coords=list(map(round,box));cv2.rectangle(canvas,tuple(coords[:2]),tuple(coords[2:]),color,2)
    cv2.putText(canvas,f'{k}: {score:.2f}',(max(0,coords[0]),max(20,coords[1]+20)),cv2.FONT_HERSHEY_SIMPLEX,.55,color,2)
    rows.append(dict(detection_index=k,box=box,confidence=score,model_class=str(result.names[cls]),passes_geometry=passed,ripeness_verified=False))
   name=f'{index:02d}_{path.name}';assert cv2.imwrite(str(folder/name),canvas)
   records.append(dict(source=path.name,source_sha256=f['sha256'],annotated_file=label+'/'+name,raw_count=len(rows),geometry_passed=sum(x['passes_geometry'] for x in rows),detections=rows))
  report=dict(model=label,weights_sha256=hashlib.sha256(weights.read_bytes()).hexdigest(),images=len(records),images_with_raw_detections=sum(r['raw_count']>0 for r in records),images_with_geometry_passed=sum(r['geometry_passed']>0 for r in records),raw_detections=sum(r['raw_count'] for r in records),geometry_passed=sum(r['geometry_passed'] for r in records),records=records)
  reports.append(report);print(json.dumps({k:v for k,v in report.items() if k!='records'}),flush=True)
  for start in [0,12]:
   import numpy as np
   tiles=[]
   for i,r in enumerate(records[start:start+12],start+1):
    img=cv2.imread(str(out/r['annotated_file']));tile=np.full((371,256,3),245,np.uint8);tile[:341]=cv2.resize(img,(256,341));cv2.putText(tile,f'{i:02d} raw={r["raw_count"]} pass={r["geometry_passed"]}',(5,361),cv2.FONT_HERSHEY_SIMPLEX,.45,(0,0,0),1);tiles.append(tile)
   while len(tiles)<12:tiles.append(np.full((371,256,3),245,np.uint8))
   cv2.imwrite(str(out/f'{label}_sheet_{start//12+1}.jpg'),cv2.vconcat([cv2.hconcat(tiles[j:j+4]) for j in [0,4,8]]))
 summary=dict(scope='Initial new-source photo detection audit, not accuracy evaluation',device=cfg.device,configuration=dict(confidence=.30,iou=.28,imgsz=640,ar_min=cfg.ar_min,ar_max=cfg.ar_max,max_area_ratio=cfg.max_area_ratio),models=reports,ground_truth_boxes_available=False,ground_truth_identities_available=False,ground_truth_ripeness_available=False,passport_registration_performed=False,training_performed=False,production_changed=False)
 (out/'results.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
