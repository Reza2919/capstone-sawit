"""Diagnosis detektor, filter, dan skor referensi; bukan evaluasi akurasi."""
import argparse
import csv
import html
import json
from pathlib import Path
import cv2
import numpy as np
from ultralytics import YOLO
from config import Config
from fingerprint import FingerprintExtractor
from geometry import filter_and_inset, core_roi
from photo_reference import load_photo_reference


def diagnose(video, reference, weights, out, stride=15):
    if stride < 1: raise ValueError('stride harus positif')
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    cfg=Config(source=str(video),weights=str(weights),device='cpu')
    ids,ref=load_photo_reference(reference,cfg)
    model=YOLO(str(weights));extractor=FingerprintExtractor(cfg)
    cap=cv2.VideoCapture(str(video));fps=cap.get(cv2.CAP_PROP_FPS)
    rows=[];frame_id=0;sampled=0
    try:
        while True:
            ok,frame=cap.read()
            if not ok: break
            if frame_id % stride:
                frame_id+=1;continue
            sampled+=1
            result=model.predict(frame,conf=cfg.conf,iou=cfg.iou,device=cfg.device,verbose=False)[0]
            h,w=frame.shape[:2]
            for k,(box,conf,cls) in enumerate(zip(result.boxes.xyxy.cpu().numpy(),result.boxes.conf.cpu().tolist(),result.boxes.cls.int().cpu().tolist())):
                outer=filter_and_inset(box,w,h,cfg)
                bw,bh=float(box[2]-box[0]),float(box[3]-box[1])
                ar=bw/bh if bh>0 else None
                area=bw*bh/(w*h)
                reason='passed'
                if outer is None:
                    reason='invalid_size' if bw<=0 or bh<=0 else ('aspect_ratio' if not cfg.ar_min<=ar<=cfg.ar_max else ('area_ratio' if area>cfg.max_area_ratio else 'roi_too_small'))
                row={'frame':frame_id,'seconds':frame_id/fps,'detection_index':k,
                    'detector_confidence':conf,'predicted_class':result.names[cls],
                    'geometry':reason,'aspect_ratio':ar,'area_ratio':area,
                    'scores':{},'candidate':None,'xyxy':[float(v) for v in box]}
                # Diagnostic crop on rejected boxes is explicitly kept outside production.
                dx,dy=bw*cfg.inset,bh*cfg.inset
                roi=outer or (max(0,int(box[0]+dx)),max(0,int(box[1]+dy)),min(w-1,int(box[2]-dx)),min(h-1,int(box[3]-dy)))
                if roi[2]-roi[0]>=8 and roi[3]-roi[1]>=8:
                    feat=extractor.extract(frame,roi,core_roi(roi,cfg.core_margin))
                    if feat is not None:
                        scores=ref@feat[1]
                        row['scores']={uid:float(np.max(scores[np.array(ids)==uid])) for uid in sorted(set(ids))}
                        best=max(row['scores'],key=row['scores'].get)
                        if outer is not None and row['scores'][best]>=cfg.match_threshold: row['candidate']=best
                name=f'frame_{frame_id}_box_{k}.jpg'
                canvas=frame.copy();x1,y1,x2,y2=map(int,box)
                cv2.rectangle(canvas,(x1,y1),(x2,y2),(0,200,255),2)
                cv2.putText(canvas,f'{reason} conf={conf:.3f}',(5,22),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,200,255),2)
                cv2.imwrite(str(out/name),canvas)
                row['preview']=name;rows.append(row)
            if sampled % 40==0: print('[DIAG]',sampled,'sampled frames',flush=True)
            frame_id+=1
    finally:cap.release()
    summary={'source':Path(video).name,'stride':stride,'sampled_frames':sampled,
        'decoded_frames':frame_id,'raw_detections':len(rows),
        'passed_geometry':sum(r['geometry']=='passed' for r in rows),
        'rejected_by_reason':{reason:sum(r['geometry']==reason for r in rows) for reason in sorted({r['geometry'] for r in rows if r['geometry']!='passed'})},
        'threshold':cfg.match_threshold,'accuracy_verified':False,
        'production_parameters_changed':False,'references':sorted(set(ids)),
        'note':'Raw predict samples, not ByteTrack outputs. Scores on rejected ROI are diagnostic only.'}
    (out/'diagnosis.json').write_text(json.dumps({'summary':summary,'detections':rows},indent=2),encoding='utf-8')
    sections=[]
    for uid in sorted(set(ids)):
        ranked=sorted([r for r in rows if uid in r['scores']],key=lambda r:r['scores'][uid],reverse=True)[:8]
        cards=[]
        for r in ranked:
            label=f"Frame {r['frame']} / {r['seconds']:.1f}s | {r['geometry']} | scores {r['scores']} | candidate {r['candidate']}"
            cards.append('<figure><img width="600" src="'+r['preview']+'"><figcaption>'+html.escape(label)+'</figcaption></figure>')
        sections.append('<h2>Skor tertinggi ke '+html.escape(uid)+'</h2>'+''.join(cards))
    report='''<!doctype html><meta charset="utf-8"><title>Diagnosis passport</title><style>body{font:17px Arial;margin:24px}figure{display:inline-block;max-width:600px;vertical-align:top;margin:10px}img{max-width:100%}figcaption{padding:8px;background:#eee}</style><h1>Diagnosis deteksi dan pencocokan</h1><p>Skor tinggi bukan bukti identitas. Kotak ditolak tetap tidak masuk pipeline produksi; skornya hanya untuk diagnosis. Tidak ada threshold/filter yang diubah. Periksa apakah kotak mengenai tandan atau daun sebelum menyimpulkan sebab kegagalan.</p><pre>'''+html.escape(json.dumps(summary,indent=2))+'</pre>'+''.join(sections)
    (out/'diagnosis.html').write_text(report,encoding='utf-8')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--video',required=True);p.add_argument('--reference',required=True)
    p.add_argument('--weights',required=True);p.add_argument('--out',required=True)
    p.add_argument('--stride',type=int,default=15)
    a=p.parse_args();diagnose(a.video,a.reference,a.weights,a.out,a.stride)
