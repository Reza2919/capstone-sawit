"""Diagnosis sampel deteksi mentah, bukan pengukuran akurasi."""
from pathlib import Path
import csv
import json
import cv2
from ultralytics import YOLO
from config import Config
from geometry import filter_and_inset

def main():
    cfg = Config()
    out = Path('diagnostics_tbsnew')
    out.mkdir(exist_ok=True)
    model = YOLO('best.pt')
    cap = cv2.VideoCapture('tbsnew.mp4')
    fps = cap.get(cv2.CAP_PROP_FPS)
    rows, sampled, idx = [], 0, 0
    previews = {120, 240, 750, 810, 825, 840, 1500, 2400}
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % 15 == 0:
                sampled += 1
                result = model.predict(frame, conf=cfg.conf, iou=cfg.iou, device=cfg.device, verbose=False)[0]
                for box, conf, cls in zip(result.boxes.xyxy.cpu().numpy(), result.boxes.conf.cpu().numpy(), result.boxes.cls.cpu().numpy()):
                    accepted = filter_and_inset(box, frame.shape[1], frame.shape[0], cfg) is not None
                    rows.append({'frame':idx, 'seconds':round(idx/fps,3), 'class':result.names[int(cls)], 'confidence':float(conf), 'passes_geometry':accepted, 'x1':float(box[0]), 'y1':float(box[1]), 'x2':float(box[2]), 'y2':float(box[3])})
                if idx in previews:
                    cv2.imwrite(str(out/f'raw_{idx}.jpg'), result.plot())
                if sampled % 40 == 0:
                    print('sampled', sampled, 'frame', idx, flush=True)
            idx += 1
    finally:
        cap.release()
    fields=['frame','seconds','class','confidence','passes_geometry','x1','y1','x2','y2']
    with (out/'detections.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    summary={'sample_stride':15, 'sampled_frames':sampled,'source_frames_read':idx,'detections':len(rows),'detections_passing_geometry':sum(r['passes_geometry'] for r in rows),'confidence_counts':{str(t):sum(r['confidence']>=t for r in rows) for t in [0.3,0.5,0.7,0.9]},'note':'Sampel deteksi tanpa tracking. Tidak ada ground truth; bukan precision/recall.'}
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2),flush=True)

if __name__ == '__main__':
    main()
