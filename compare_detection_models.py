"""Compare detector observations on the same development video, without accuracy claims."""
from pathlib import Path
from datetime import datetime, timezone
import csv
import hashlib
import json
import sys
import argparse

import cv2
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'sawit_biometrik'))
from config import Config
from geometry import filter_and_inset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'sawit_biometrik/tbsnew.mp4')
    parser.add_argument('--stride', type=int, default=15)
    parser.add_argument('--previews', type=int, nargs='+', default=[120,240,750,810,825,840,1500,2400])
    args = parser.parse_args()
    if args.stride < 1:
        parser.error('stride must be positive')
    source = args.source.resolve()
    weights = {
        'old': ROOT / 'sawit_biometrik/best.pt',
        'new': ROOT / 'runs_local/train_20261116T045532388228Z/training/weights/best.pt',
    }
    out = ROOT / 'audit_dataset' / ('comparison_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    for p in [source, *weights.values()]:
        if not p.is_file():
            raise FileNotFoundError(p)
    out.mkdir(parents=True, exist_ok=False)
    cfg = Config()
    models = {k: YOLO(str(v)) for k, v in weights.items()}
    if models['old'].names != models['new'].names:
        raise ValueError('Model class mappings differ')
    cap = cv2.VideoCapture(str(source))
    if not cap.isOpened():
        raise RuntimeError('Cannot open source')
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = 0
    sampled = 0
    rows = []
    previews = set(args.previews)
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if frames % args.stride == 0:
                sampled += 1
                panels = []
                for name, model in models.items():
                    result = model.predict(frame, imgsz=640, conf=cfg.conf, iou=cfg.iou,
                                           device=cfg.device, verbose=False)[0]
                    for box, confidence, cls in zip(result.boxes.xyxy.cpu().numpy(), result.boxes.conf.cpu().numpy(), result.boxes.cls.cpu().numpy()):
                        rows.append(dict(model=name, frame=frames, seconds=frames/fps,
                                         grade=result.names[int(cls)], confidence=float(confidence),
                                         passes_geometry=filter_and_inset(box, frame.shape[1], frame.shape[0], cfg) is not None,
                                         x1=float(box[0]), y1=float(box[1]), x2=float(box[2]), y2=float(box[3])))
                    if frames in previews:
                        panel = result.plot()
                        cv2.putText(panel, f'{name.upper()} frame {frames}', (15, 30), cv2.FONT_HERSHEY_SIMPLEX, .8, (255,255,255), 2)
                        panels.append(panel)
                if panels:
                    import numpy as np
                    if not cv2.imwrite(str(out / f'comparison_{frames}.jpg'), np.hstack(panels)):
                        raise RuntimeError('Cannot save preview')
                if sampled % 40 == 0:
                    print('sampled', sampled, 'frame', frames, flush=True)
            frames += 1
    finally:
        cap.release()
    fields = ['model','frame','seconds','grade','confidence','passes_geometry','x1','y1','x2','y2']
    with (out / 'detections.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    summary = dict(source=str(source), frames_read=frames, sampled_frames=sampled, stride=args.stride,
                   conf=cfg.conf, iou=cfg.iou, imgsz=640, device=cfg.device, models={})
    for name, weight in weights.items():
        subset = [r for r in rows if r['model'] == name]
        summary['models'][name] = dict(weights=str(weight), sha256=hashlib.sha256(weight.read_bytes()).hexdigest(),
                                      detections=len(subset), frames_with_detections=len({r['frame'] for r in subset}),
                                      passes_geometry=sum(r['passes_geometry'] for r in subset))
    summary['limitations'] = 'Development video previously inspected. No independent ground truth. Counts are not precision, recall, or biometric accuracy. Predictions are raw detector outputs without tracking.'
    (out / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2), flush=True)
    print('OUTPUT', out, flush=True)


if __name__ == '__main__':
    main()
