"""Read-only label audit and controlled preprocessing experiments."""
import csv
import json
import math
from pathlib import Path, PurePosixPath
from collections import Counter, defaultdict
from zipfile import ZipFile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent


def audit_labels(out):
    data = ROOT / 'datasets/oil_palm_grouped'
    manifest = json.loads((data/'manifest.json').read_text())
    stats = defaultdict(Counter)
    invalid, mismatches, large = [], [], []
    with ZipFile(ROOT/'sawit_biometrik/oil palm.v2i.yolo26.zip') as archive:
        for i, item in enumerate(manifest['manifest']):
            source_label = str(PurePosixPath(item['source']).with_suffix('.txt')).replace('/images/', '/labels/')
            local_label = data / str(PurePosixPath(item['image'].replace('\\','/')).with_suffix('.txt')).replace('/images/', '/labels/')
            local = [r.split() for r in local_label.read_text().splitlines() if r.strip()]
            original = [r.split() for r in archive.read(source_label).decode().splitlines() if r.strip()]
            split = item['split']
            stats[split]['images'] += 1
            stats[split]['empty_images'] += not local
            if len(local) != len(original):
                mismatches.append(str(local_label))
                continue
            for line, raw in zip(local, original):
                try:
                    cls = int(line[0]); box = list(map(float, line[1:]))
                    if len(box) != 4 or cls not in (0,1,2) or not all(math.isfinite(v) and 0<=v<=1 for v in box) or min(box[2:])<=0:
                        raise ValueError('invalid values')
                    expected = list(map(float, raw[1:]))
                    if len(expected)>4:
                        xs,ys=expected[::2],expected[1::2]
                        expected=[(min(xs)+max(xs))/2,(min(ys)+max(ys))/2,max(xs)-min(xs),max(ys)-min(ys)]
                        stats[split]['converted_polygons'] += 1
                    if int(raw[0])!=cls or len(expected)!=4 or any(abs(a-b)>1e-8 for a,b in zip(box,expected)):
                        mismatches.append(str(local_label))
                    stats[split]['objects'] += 1
                    stats[split][f'class_{cls}'] += 1
                    area=box[2]*box[3]
                    stats[split]['area_over_30pct'] += area>.3
                    stats[split]['area_over_90pct'] += area>.9
                    if area>.9:
                        large.append(dict(image=item['image'],split=split,box=box,area=area))
                    if box[0]-box[2]/2 < -1e-6 or box[0]+box[2]/2 > 1+1e-6 or box[1]-box[3]/2 < -1e-6 or box[1]+box[3]/2 > 1+1e-6:
                        stats[split]['outside_image'] += 1
                except (ValueError,IndexError):
                    invalid.append(str(local_label))
            if i%1000==0:
                print('labels audited',i,flush=True)
    report=dict(stats={k:dict(v) for k,v in stats.items()},invalid=invalid,
                conversion_mismatches=mismatches,large_box_examples=large,
                note='Large boxes are not automatically wrong; visually inspect image context. Pixel-level label quality is not established by numeric checks.')
    (out/'labels_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('LABEL_SUMMARY',json.dumps({k:v for k,v in report.items() if k!='large_box_examples'}),flush=True)
    # Evidence sheet for a fixed subset of large-box labels.
    import cv2
    import numpy as np
    subset=sorted(large,key=lambda a:(a['split'],a['image']))[:12]
    sheet=np.full((3*280,4*320,3),255,np.uint8)
    for i,row in enumerate(subset):
        im=cv2.imread(str(data/row['image']))
        h,w=im.shape[:2];x,y,bw,bh=row['box']
        cv2.rectangle(im,(round((x-bw/2)*w),round((y-bh/2)*h)),(round((x+bw/2)*w),round((y+bh/2)*h)),(0,255,0),3)
        panel=np.full((280,320,3),255,np.uint8);panel[:250]=cv2.resize(im,(320,250))
        cv2.putText(panel,f'{row["split"]} area {row["area"]:.2f}',(5,270),0,.5,(0,0,0),1)
        sheet[i//4*280:(i//4+1)*280,i%4*320:(i%4+1)*320]=panel
    cv2.imwrite(str(out/'large_label_examples.jpg'),sheet)


def experiment(out):
    import cv2
    import numpy as np
    import torch
    from ultralytics import YOLO
    weight=ROOT/'runs_local/train_20261116T045532388228Z/training/weights/best.pt'
    model=YOLO(str(weight))
    ckpt=model.ckpt
    metadata={k:ckpt.get(k) for k in ('epoch','date','version','train_metrics')}
    metadata['names']=model.names
    metadata['torch']=torch.__version__
    (out/'checkpoint_metadata.json').write_text(json.dumps(metadata,indent=2,default=str),encoding='utf-8')
    cases=[('tbsnew',240),('tbsnew',2475),('tbsyoutube',120),('tbsyoutube',240),('tbsyoutube',450),('tbsyoutube',600)]
    rows=[]
    for video,frame_idx in cases:
        cap=cv2.VideoCapture(str(ROOT/f'sawit_biometrik/{video}.mp4'))
        cap.set(cv2.CAP_PROP_POS_FRAMES,frame_idx);ok,frame=cap.read();cap.release()
        if not ok:raise RuntimeError('Cannot read frame')
        panels=[]
        for mode in ('rect','square_letterbox','stretch_square'):
            image=cv2.resize(frame,(640,640)) if mode=='stretch_square' else frame
            result=model.predict(image,imgsz=640,rect=mode=='rect',conf=.3,iou=.28,device=0,verbose=False)[0]
            # Normalize to the dimensions of the supplied input to compare relative area.
            h,w=image.shape[:2]
            for box,score,cls in zip(result.boxes.xyxy.cpu().numpy(),result.boxes.conf.cpu().numpy(),result.boxes.cls.cpu().numpy()):
                b=[float(box[0]/w),float(box[1]/h),float(box[2]/w),float(box[3]/h)]
                rows.append(dict(video=video,frame=frame_idx,mode=mode,confidence=float(score),cls=int(cls),box=b,area=(b[2]-b[0])*(b[3]-b[1])))
            panel=cv2.resize(result.plot(),(480,320))
            cv2.rectangle(panel,(0,0),(480,26),(0,0,0),-1)
            cv2.putText(panel,mode,(8,19),0,.55,(255,255,255),1);panels.append(panel)
        cv2.imwrite(str(out/f'preprocessing_{video}_{frame_idx}.jpg'),np.hstack(panels))
        print('preprocessing checked',video,frame_idx,flush=True)
    (out/'preprocessing_observations.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
    totals={mode:dict(detections=sum(r['mode']==mode for r in rows),over90pct=sum(r['mode']==mode and r['area']>.9 for r in rows)) for mode in ('rect','square_letterbox','stretch_square')}
    (out/'preprocessing_summary.json').write_text(json.dumps(totals,indent=2),encoding='utf-8')
    print('PREPROCESSING',json.dumps(totals),flush=True)


def main():
    out=ROOT/'audit_dataset'/('training_audit_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir(parents=True,exist_ok=False)
    print('OUTPUT',out,flush=True)
    audit_labels(out)
    experiment(out)


if __name__=='__main__':
    main()
