"""Export reviewed development boxes for an isolated localization experiment."""
import json,hashlib
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]

def export(out, train_annotations=None):
    out=Path(out)
    if out.exists(): raise FileExistsError(out)
    specs={'train':('output_training_review_20261204','annotations_training_candidate_16frames.json'),
           'val':('output_detection_review_20261203','annotations_tbsnew_8frames.json')}
    batches={}; used=set(); provenance={}; counts={}
    for split,(folder,name) in specs.items():
        base=ROOT/'sawit_biometrik'/folder
        path=Path(train_annotations) if split=='train' and train_annotations is not None else base/name
        a=json.loads(path.read_text(encoding='utf-8'))
        manifest=json.loads((base/'frames.json').read_text(encoding='utf-8'))
        if a['source']!=manifest['source'] or a['coordinate_format']!='normalized_xyxy': raise ValueError('Source mismatch')
        dims={f['frame']:(f['width'],f['height']) for f in manifest['frames']}
        seen=set()
        for row in a['annotations']:
            f=row['frame']
            if f in seen or f not in dims or (a['source'],f) in used: raise ValueError('Duplicate/unexpected frame')
            seen.add(f);used.add((a['source'],f))
            if row['reviewed'] is not True or not (row.get('reviewer') or a.get('reviewer')): raise ValueError('Named review missing')
            for b in row['boxes']:
                if len(b)!=4 or not all(isinstance(v,(int,float)) and 0<=v<=1 for v in b) or b[2]<=b[0] or b[3]<=b[1]: raise ValueError('Invalid box')
        if seen!=set(dims): raise ValueError('Incomplete frame set')
        batches[split]=(a,dims)
        provenance[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    out.mkdir(parents=True)
    image_hashes=set()
    for split,(a,dims) in batches.items():
        images=out/'images'/split;labels=out/'labels'/split
        images.mkdir(parents=True);labels.mkdir(parents=True)
        cap=cv2.VideoCapture(str(ROOT/a['source']))
        try:
            for row in a['annotations']:
                f=row['frame'];cap.set(cv2.CAP_PROP_POS_FRAMES,f);ok,image=cap.read()
                if not ok or image.shape[1::-1]!=dims[f]: raise ValueError('Invalid video frame')
                digest=hashlib.sha256(image.tobytes()).hexdigest()
                if digest in image_hashes: raise ValueError('Exact image duplicate')
                image_hashes.add(digest)
                stem=f'tbsnew_{f:06d}'
                if not cv2.imwrite(str(images/(stem+'.jpg')),image): raise RuntimeError('Image write failed')
                lines=[]
                for x1,y1,x2,y2 in row['boxes']:
                    lines.append(f'0 {(x1+x2)/2:.10f} {(y1+y2)/2:.10f} {x2-x1:.10f} {y2-y1:.10f}')
                (labels/(stem+'.txt')).write_text('\n'.join(lines)+('\n' if lines else ''),encoding='utf-8')
        finally: cap.release()
        counts[split]={'frames':len(a['annotations']),'boxes':sum(len(r['boxes']) for r in a['annotations'])}
    (out/'dataset.yaml').write_text('path: '+json.dumps(out.resolve().as_posix())+'\ntrain: images/train\nval: images/val\nnames:\n  0: TBS\n',encoding='utf-8')
    report=dict(counts=counts,label_policy='One TBS localization class; no ripeness labels inferred',training_started=False,production_changed=False,annotation_sha256=provenance,source_sha256=hashlib.sha256((ROOT/'sawit_biometrik/tbsnew.mp4').read_bytes()).hexdigest(),limitations=['Train and validation share a recording and possibly physical bunches; not independent generalization.','Validation is the previously inspected development comparison, not a final test set.','Small user-reviewed pilot dataset; no independent expert box validation.','A one-class checkpoint cannot provide the existing three ripeness classes. Do not substitute it in production without an explicit compatible interface.'])
    (out/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--train-annotations',type=Path)
    args=p.parse_args()
    export(args.out,args.train_annotations)
