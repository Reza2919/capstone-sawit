"""Compare detector input modes on reviewed development boxes, without training."""
import argparse
import hashlib
import html
import json
import sys
from pathlib import Path

import cv2
import torch
from ultralytics import YOLO

from config import Config
from experiment_detector_inputs import predict

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluate_video_annotations import evaluate


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--annotations', type=Path, required=True)
    ap.add_argument('--manifest', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--weights', type=Path, default=Path('sawit_biometrik/best.pt'))
    ap.add_argument('--modes', nargs='+', choices=['full640','full960','full1280','tiles640'], default=['full640','full960','full1280','tiles640'])
    args = ap.parse_args()
    raw = json.loads(args.annotations.read_text(encoding='utf-8'))
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    if raw['source'] != manifest['source'] or raw['coordinate_format'] != 'normalized_xyxy':
        raise ValueError('Source/coordinates mismatch')
    dims = {f['frame']: (f['width'], f['height']) for f in manifest['frames']}
    seen = set()
    for a in raw['annotations']:
        if a['frame'] in seen or a['frame'] not in dims:
            raise ValueError('Duplicate or unexpected frame')
        seen.add(a['frame'])
        if a['reviewed'] is not True or not (a.get('reviewer') or raw.get('reviewer')):
            raise ValueError('All frames need an explicit named review')
        for b in a['boxes']:
            if len(b) != 4 or not all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in b) or b[2] <= b[0] or b[3] <= b[1]:
                raise ValueError('Invalid normalized box')
    if seen != set(dims):
        raise ValueError('Incomplete frame set')
    args.out.mkdir(parents=True, exist_ok=False)
    images = {}
    cap = cv2.VideoCapture(raw['source'])
    try:
        for frame in sorted(seen):
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
            ok, image = cap.read()
            if not ok or image.shape[1::-1] != dims[frame]:
                raise ValueError('Source frame unavailable or dimensions mismatch')
            images[frame] = image
    finally:
        cap.release()
    weights = args.weights
    torch.set_num_threads(4)
    model = YOLO(str(weights))
    cfg = Config(device='cpu')
    model.predict(images[min(images)], imgsz=640, conf=cfg.conf, iou=cfg.iou, device='cpu', verbose=False)
    torch.set_num_threads(4)
    results, details = [], []
    for mode in args.modes:
        rows = []
        for frame, image in images.items():
            detections = predict(model, image, mode, cfg)
            canvas = image.copy()
            w, h = dims[frame]
            for a in raw['annotations']:
                if a['frame'] == frame:
                    for b in a['boxes']:
                        box = [round(v * d) for v, d in zip(b, (w, h, w, h))]
                        cv2.rectangle(canvas, tuple(box[:2]), tuple(box[2:]), (0, 255, 0), 2)
            for d in detections:
                rows.append(dict(model=mode, frame=frame, confidence=d['confidence'],
                                 passes_geometry=str(d['passes_geometry']),
                                 **dict(zip(('x1', 'y1', 'x2', 'y2'), d['box']))))
                box = list(map(round, d['box']))
                cv2.rectangle(canvas, tuple(box[:2]), tuple(box[2:]), (0, 140, 255), 2)
            cv2.imwrite(str(args.out / f'{mode}_{frame}.jpg'), canvas)
            details.append(dict(mode=mode, frame=frame, detections=detections))
        for filtered in (False, True):
            result = evaluate(rows, raw['annotations'], dims, mode, filtered)
            results.append(result)
            print(json.dumps(result), flush=True)
    paths = [args.annotations, args.manifest, weights, Path(raw['source'])]
    report = dict(scope='Development only, not independent final evaluation',
                  reviewed_frames=len(seen), ground_truth_boxes=sum(len(a['boxes']) for a in raw['annotations']),
                  reviewer=raw.get('reviewer'), confidence=cfg.conf, nms_iou=cfg.iou, match_iou=0.5,
                  matching='Confidence-ordered one-to-one greedy matching, class agnostic',
                  tile_policy='Fixed 2x2 windows, 60% image width/height; global class-agnostic NMS 0.5',
                  production_changed=False, training_performed=False,
                  sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                  results=results, detections=details,
                  limitations=['Labels reviewed by user, not independently verified by field expert.',
                               'Input-mode selection uses these development frames; requires separate validation.',
                               'Not biometric identity, maturity accuracy, mAP or tracking evaluation.'])
    (args.out / 'experiment.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    table = '<table border="1" cellpadding="8"><tr><th>Input</th><th>Filter</th><th>TP</th><th>FP</th><th>FN</th><th>Precision</th><th>Recall</th></tr>'
    for r in results:
        values = [r[k] for k in ('model', 'geometry_filter', 'tp', 'fp', 'fn')]
        values += [f'{r[k]:.2%}' if r[k] is not None else 'N/A' for k in ('precision', 'recall')]
        table += '<tr>' + ''.join('<td>' + html.escape(str(v)) + '</td>' for v in values) + '</tr>'
    panels = ''.join(f'<h2>{m}</h2>' + ''.join(f'<p>Frame {f}</p><img style="max-width:100%" src="{m}_{f}.jpg">' for f in sorted(seen)) for m in args.modes)
    (args.out / 'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Evaluasi detektor</title><body style="font:18px Arial;max-width:1000px;margin:30px auto"><h1>Evaluasi input detektor</h1><p>Data pengembangan berlabel pengguna, bukan pengujian independen. Tidak melatih atau mengganti model utama. Hijau: label; oranye: prediksi mentah.</p>' + table + '</table>' + panels, encoding='utf-8')


if __name__ == '__main__':
    main()
