"""Retain raw detections ByteTrack has not confirmed, without inventing track IDs."""
from types import SimpleNamespace
import numpy as np
import torch
from ultralytics.trackers.byte_tracker import BYTETracker
from ultralytics.utils import YAML
from ultralytics.utils.checks import check_yaml

class RetainedByteTrack:
    def __init__(self, cfg):
        options=YAML.load(check_yaml(cfg.tracker))
        if options.get('tracker_type')!='bytetrack':
            raise ValueError('Retention adapter supports bytetrack only')
        self.tracker=BYTETracker(args=SimpleNamespace(**options))

    def step(self, model, frame, cfg):
        result=model.predict(frame,conf=cfg.conf,iou=cfg.iou,device=cfg.device,verbose=False)[0]
        raw=result.boxes.cpu().numpy()
        tracks=self.tracker.update(raw,frame)
        confirmed=set(tracks[:,-1].astype(int).tolist()) if len(tracks) else set()
        pending=[{'detection_index':i,'xyxy':raw.xyxy[i].tolist(),
                  'class_id':int(raw.cls[i]),'confidence':float(raw.conf[i])}
                 for i in range(len(raw)) if i not in confirmed]
        if len(tracks):
            selected=result[tracks[:,-1].astype(int)]
            selected.update(boxes=torch.as_tensor(tracks[:,:-1],device=result.boxes.data.device))
        else:
            selected=result[:0]
        selected.feature_xyxy = raw.xyxy[tracks[:,-1].astype(int)].copy() if len(tracks) else np.empty((0,4))
        return selected,pending,len(raw)
