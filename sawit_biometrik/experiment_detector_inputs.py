"""Controlled development-only detector input experiment; does not change production."""
import json,time,hashlib,html,sys
from pathlib import Path
import cv2,numpy as np,torch
from scipy.optimize import linear_sum_assignment
from ultralytics import YOLO
from config import Config
from geometry import filter_and_inset
from evaluate_target_tracking import overlap


def tiles(width,height):
    cw=int(np.ceil(width*.6));ch=int(np.ceil(height*.6))
    return [(x,y,x+cw,y+ch) for y in (0,height-ch) for x in (0,width-cw)]


def predict(model,image,mode,cfg):
    h,w=image.shape[:2];items=[]
    windows=tiles(w,h) if mode=='tiles640' else [(0,0,w,h)]
    size=640 if mode=='tiles640' else int(mode.replace('full',''))
    for x1,y1,x2,y2 in windows:
        result=model.predict(image[y1:y2,x1:x2],imgsz=size,conf=cfg.conf,iou=cfg.iou,device=cfg.device,verbose=False)[0]
        for b,score,c in zip(result.boxes.xyxy.cpu().numpy(),result.boxes.conf.cpu().tolist(),result.boxes.cls.int().cpu().tolist()):
            box=[float(b[0]+x1),float(b[1]+y1),float(b[2]+x1),float(b[3]+y1)]
            items.append({'box':box,'confidence':score,'class_id':c})
    if mode=='tiles640' and items:
        from torchvision.ops import nms
        keep=nms(torch.tensor([r['box'] for r in items]),torch.tensor([r['confidence'] for r in items]),.5).tolist()
        items=[items[i] for i in keep]
    for r in items:r['passes_geometry']=filter_and_inset(r['box'],w,h,cfg) is not None
    return items


def target_matches(objects,boxes):
    gt=[o for o in objects if o['visibility']=='visible']
    if not gt or not boxes:return set()
    m=np.array([[overlap(o['bbox'],b) for b in boxes] for o in gt])
    ii,jj=linear_sum_assignment(-((m>=.5)*(min(m.shape)+1)+m))
    return {gt[i]['id'] for i,j in zip(ii,jj) if m[i,j]>=.5}


def main():
    source=Path('sawit_biometrik/tbsnew.mp4');weights=Path('sawit_biometrik/best.pt')
    truth_path=Path('sawit_biometrik/output_tracking_boxes_20261203/tracking_boxes_reviewed.json')
    truth=json.loads(truth_path.read_text());assert all(f['reviewed'] for f in truth['frames'])
    assert hashlib.sha256(source.read_bytes()).hexdigest()==truth['video_sha256']
    pending=json.loads(Path('sawit_biometrik/output_capstone_tracking_20261203/video/untracked_observations.json').read_text())
    labels=json.loads(Path('sawit_biometrik/output_capstone_tracking_20261203/reviewed_pending_20261203/labels_reviewed.json').read_text())
    negative={(r['frame'],r['detection_index']) for r in labels['samples'] if r['reviewed'] and r['object_type']=='non_tbs'}
    regions={r['frame']:r['outer_roi_xyxy_px'] for r in pending if (r['frame'],r['detection_index']) in negative}
    out=Path('sawit_biometrik/output_detector_experiment_20261203');out.mkdir(exist_ok=False)
    c=cv2.VideoCapture(str(source));images={}
    try:
        for frame in sorted({f['frame'] for f in truth['frames']}|set(regions)):
            c.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,img=c.read();assert ok;images[frame]=img
    finally:c.release()
    cfg=Config(device='cpu');torch.set_num_threads(4);model=YOLO(str(weights))
    model.predict(images[min(images)],device='cpu',verbose=False);torch.set_num_threads(4)
    results=[];details=[]
    for mode in ['full640','full960','full1280','tiles640']:
        counts={uid:0 for uid in truth['target_ids']};raw_counts=counts.copy();negative_count=0
        elapsed=0;total_boxes=0
        for frame,image in images.items():
            t=time.perf_counter();detections=predict(model,image,mode,cfg);elapsed+=time.perf_counter()-t
            total_boxes+=len(detections)
            match=next((f for f in truth['frames'] if f['frame']==frame),None)
            if match:
                for uid in target_matches(match['objects'],[r['box'] for r in detections]):raw_counts[uid]+=1
                for uid in target_matches(match['objects'],[r['box'] for r in detections if r['passes_geometry']]):counts[uid]+=1
            if frame in regions:
                x1,y1,x2,y2=regions[frame]
                negative_count+=sum(x1<=(r['box'][0]+r['box'][2])/2<=x2 and y1<=(r['box'][1]+r['box'][3])/2<=y2 for r in detections if r['passes_geometry'])
            details.append({'mode':mode,'frame':frame,'detections':detections})
            if frame==2370:
                canvas=image.copy()
                for r in detections:
                    b=list(map(round,r['box']));cv2.rectangle(canvas,tuple(b[:2]),tuple(b[2:]),(0,180,255),2)
                for o in match['objects']:
                    b=list(map(round,o['bbox']));cv2.rectangle(canvas,tuple(b[:2]),tuple(b[2:]),(60,255,60),2)
                cv2.imwrite(str(out/f'{mode}_2370.jpg'),canvas)
        row={'mode':mode,'raw_target_matched_frames':raw_counts,'filtered_target_matched_frames':counts,
            'visible_frames_per_target':5,'boxes_centered_in_two_reviewed_non_tbs_regions':int(negative_count),
            'raw_box_count_all_seven_frames':total_boxes,'single_pass_seconds_seven_frames':elapsed}
        results.append(row);print(json.dumps(row),flush=True)
    report={'scope':'development-only parameter exploration; 5 consecutive labelled target frames and 2 reviewed non-TBS regions',
        'weights_sha256':hashlib.sha256(weights.read_bytes()).hexdigest(),
        'truth_sha256':hashlib.sha256(truth_path.read_bytes()).hexdigest(),'confidence':cfg.conf,'geometry_unchanged':True,
        'tile_policy':'2x2 fixed image windows, each 60% width/height; class-agnostic NMS .5 after global coordinate mapping; windows do not use ground truth',
        'production_changed':False,'results':results,'detections':details,
        'limitations':['Not an independent test; cannot choose best and report as final test accuracy.',
        'Other TBS are not exhaustively annotated; unmatched detections are not automatically false positives.',
        'Two non-TBS regions are only a limited false-detection check, not whole-scene precision.',
        'Single-pass timing includes first input-size warmups; not a throughput benchmark.']}
    (out/'experiment.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    cards=''.join('<h2>'+r['mode']+'</h2><pre>'+html.escape(json.dumps(r,indent=2))+'</pre><img width="832" style="max-width:100%" src="'+r['mode']+'_2370.jpg">' for r in results)
    (out/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Eksperimen detektor</title><style>body{font:18px Arial;max-width:1000px;margin:30px auto;padding:15px}pre{white-space:pre-wrap}</style><h1>Eksperimen deteksi pada subset pengembangan</h1><p>Hijau: anotasi pengguna; oranye: prediksi. Bukan hasil pengujian independen dan belum diterapkan ke produksi.</p>'+cards+'<p><a href="experiment.json">Data dan keterbatasan lengkap</a></p>',encoding='utf-8')

if __name__=='__main__':main()
