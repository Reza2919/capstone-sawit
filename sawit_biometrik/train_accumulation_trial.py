"""Controlled optimizer-accumulation correction; fixed original pilot data/settings."""
import json,hashlib
from pathlib import Path
import torch
from ultralytics import YOLO

if __name__=='__main__':
 root=Path(__file__).resolve().parents[1]
 out=root/'sawit_biometrik/output_accumulation_trial_20261204'
 if out.exists():raise FileExistsError(out)
 assert torch.cuda.is_available()
 out.mkdir()
 original=json.loads((root/'sawit_biometrik/output_localization_pilot_20261204/pilot_run.json').read_text())
 cfg=original['training_configuration'].copy();cfg.update(project=str(out),nbs=2)
 record=dict(status='RUNNING',changed_factor={'nbs':{'before':64,'after':2}},configuration=cfg,optimizer_step_calls=0,production_changed=False,scope='Controlled development experiment on the original v1 labels; not independent validation')
 def started(trainer):
  record['initial_accumulate']=trainer.accumulate
  record['batches_per_epoch']=len(trainer.train_loader)
  step=trainer.optimizer_step
  def counted():
   result=step();record['optimizer_step_calls']+=1;return result
  trainer.optimizer_step=counted
 model=YOLO(str(root/'sawit_biometrik/best.pt'))
 model.add_callback('on_train_start',started)
 try:
  model.train(**cfg);record['status']='TRAINING_COMPLETE'
 except Exception as e:
  record['status']='FAILED';record['error']=str(e);raise
 finally:(out/'run.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
