"""Isolated 20-epoch pilot; never replaces the production detector."""
from pathlib import Path
import json,hashlib
import torch
from ultralytics import YOLO

if __name__=='__main__':
 root=Path(__file__).resolve().parents[1]
 out=root/'sawit_biometrik/output_localization_pilot_20261204'
 if out.exists(): raise FileExistsError(out)
 if not torch.cuda.is_available(): raise RuntimeError('CUDA unavailable; stop rather than silently change experiment')
 out.mkdir()
 weights=root/'sawit_biometrik/best.pt'
 cfg=dict(data=str(root/'sawit_biometrik/output_localization_dataset_20261204/dataset.yaml'),epochs=20,patience=0,imgsz=640,batch=2,workers=0,device=0,seed=42,deterministic=True,single_cls=True,project=str(out),name='training',exist_ok=False,plots=False,amp=False,cache=False)
 record=dict(status='RUNNING',training_configuration=cfg,initial_weights_sha256=hashlib.sha256(weights.read_bytes()).hexdigest(),scope='Single-class localization pilot, same-video development validation; no maturity or independent generalization claim',production_changed=False)
 (out/'pilot_run.json').write_text(json.dumps(record,indent=2))
 try:
  YOLO(str(weights)).train(**cfg)
  record['status']='TRAINING_COMPLETE'
 except Exception as e:
  record['status']='FAILED';record['error']=str(e);raise
 finally:
  (out/'pilot_run.json').write_text(json.dumps(record,indent=2))
