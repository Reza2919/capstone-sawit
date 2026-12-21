"""Class-agnostic detection evaluation on manually reviewed development frames."""
import argparse
import csv
import json
from pathlib import Path


def iou(a, b):
    w = max(0, min(a[2], b[2])-max(a[0], b[0]))
    h = max(0, min(a[3], b[3])-max(a[1], b[1]))
    intersection = w*h
    union = (a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection
    return intersection/union if union else 0


def evaluate(rows, annotations, dimensions, model, filtered):
    tp = fp = fn = 0
    for item in annotations:
        frame = item['frame']
        width, height = dimensions[frame]
        gt = [[b[0]*width,b[1]*height,b[2]*width,b[3]*height] for b in item['boxes']]
        predictions = [r for r in rows if r['model']==model and int(r['frame'])==frame
                       and (not filtered or r['passes_geometry']=='True')]
        predictions.sort(key=lambda r:float(r['confidence']), reverse=True)
        used = set()
        for r in predictions:
            box = [float(r[k]) for k in ('x1','y1','x2','y2')]
            candidates = [(iou(box,b),j) for j,b in enumerate(gt) if j not in used]
            score,j = max(candidates, default=(0,-1))
            if score>=.5:
                tp+=1;used.add(j)
            else:
                fp+=1
        fn+=len(gt)-len(used)
    return dict(model=model,geometry_filter=filtered,tp=tp,fp=fp,fn=fn,
                precision=tp/(tp+fp) if tp+fp else None,
                recall=tp/(tp+fn) if tp+fn else None)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--annotations',type=Path,required=True)
    ap.add_argument('--comparison',type=Path,default=Path('audit_dataset/comparison_20261116T104604122433Z'))
    ap.add_argument('--manifest',type=Path,default=Path('audit_dataset/video_annotation/frames.json'))
    args=ap.parse_args()
    raw=json.loads(args.annotations.read_text(encoding='utf-8'))
    manifest=json.loads(args.manifest.read_text(encoding='utf-8'))
    if raw.get('source')!=manifest['source'] or raw.get('coordinate_format')!='normalized_xyxy':
        raise ValueError('Source or coordinate format mismatch')
    dims={r['frame']:(r['width'],r['height']) for r in manifest['frames']}
    annotations=[];seen=set()
    for a in raw['annotations']:
        if a['frame'] not in dims or a['frame'] in seen or type(a['reviewed']) is not bool:
            raise ValueError('Invalid or duplicate frame')
        seen.add(a['frame'])
        for b in a['boxes']:
            if len(b)!=4 or any(not 0<=v<=1 for v in b) or b[2]<=b[0] or b[3]<=b[1]:
                raise ValueError('Invalid box')
        if a['reviewed']:
            annotations.append(a)
    if not annotations:
        raise ValueError('No manually reviewed frames; unreviewed frames are not negative samples')
    rows=list(csv.DictReader((args.comparison/'detections.csv').open(encoding='utf-8')))
    summary=json.loads((args.comparison/'summary.json').read_text(encoding='utf-8'))
    if Path(summary['source']).name!=Path(raw['source']).name:
        raise ValueError('Detection source mismatch')
    if any(a['frame']>=summary['frames_read'] or a['frame']%summary['stride'] for a in annotations):
        raise ValueError('Annotated frame was not sampled by detector')
    report=dict(reviewed_frames=len(annotations),pending_frames=len(dims)-len(annotations),iou=.5,
                evaluated_frames=[a['frame'] for a in annotations],
                annotation_source=str(args.annotations),
                frame_manifest=str(args.manifest),
                reviewer=raw.get('reviewer'),
                ground_truth_boxes=sum(len(a['boxes']) for a in annotations),
                detection_comparison=str(args.comparison),
                detector_configuration={k:summary.get(k) for k in ('conf','iou','imgsz','device','models')},
                annotation_curation=raw.get('curation'),
                results=[evaluate(rows,annotations,dims,m,f) for m in ('old','new') for f in (False,True)],
                note='Development subset, class-agnostic, fixed confidence; not mAP, maturity accuracy, biometric accuracy or final independent evaluation.')
    output=args.annotations.with_name(args.annotations.stem+'_evaluation.json')
    output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
