"""Target-restricted tracking coverage audit. No full-scene MOTA/IDF1 claim."""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment


def overlap(a,b):
    w=max(0,min(a[2],b[2])-max(a[0],b[0]));h=max(0,min(a[3],b[3])-max(a[1],b[1]))
    intersection=w*h
    union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection
    return intersection/union if union else 0.


def assess(predictions,truth,threshold=.5):
    if not np.isfinite(threshold) or not 0<threshold<=1:raise ValueError('IoU threshold invalid')
    if truth.get('prediction_sha256')!=predictions.get('sha256') or truth.get('video_sha256')!=predictions.get('video_sha256'):
        raise ValueError('Ground truth does not match prediction/video evidence')
    frames=truth['frames'];expected=predictions['frames']
    if len({r['frame'] for r in expected})!=len(expected):raise ValueError('Duplicate prediction frames')
    for row in expected:
        ids=row.get('ids') or []
        if len(row['xyxy'])!=len(ids) or len(set(ids))!=len(ids):raise ValueError('Prediction IDs invalid')
        for b in row['xyxy']:
            if len(b)!=4 or not np.isfinite(b).all() or b[2]<=b[0] or b[3]<=b[1]:raise ValueError('Prediction box invalid')
    if len({x['frame'] for x in frames})!=len(frames) or {x['frame'] for x in frames}!={x['frame'] for x in expected}:
        raise ValueError('Frames missing or duplicated')
    ids=truth['target_ids'];pending=[]
    if not ids or len(set(ids))!=len(ids):raise ValueError('Target IDs invalid')
    for f in frames:
        objects=f['objects']
        if {x['id'] for x in objects}!=set(ids) or len(objects)!=len(ids):raise ValueError('Targets missing or duplicated')
        if f.get('reviewed') is not True or not truth.get('reviewer','').strip():pending.append(f['frame'])
        for obj in objects:
            state=obj.get('visibility')
            if state not in ('visible','absent'):pending.append(f['frame']);continue
            if state=='visible':
                b=np.asarray(obj.get('bbox'),float)
                if b.shape!=(4,) or not np.isfinite(b).all() or not (0<=b[0]<b[2]<=truth['width'] and 0<=b[1]<b[3]<=truth['height']):raise ValueError('Invalid box')
    if pending:return {'status':'NEEDS_BOX_REVIEW','pending_frames':sorted(set(pending)),'metrics':None}
    results={uid:{'visible_frames':0,'matched_frames':0,'missed_frames':0,'matched_track_ids':[],'observed_id_switches':0} for uid in ids}
    last={};details=[];byframe={r['frame']:r for r in expected}
    for f in sorted(frames,key=lambda f:f['frame']):
        targets=[o for o in f['objects'] if o['visibility']=='visible']
        p=byframe[f['frame']];boxes=p['xyxy'];trackids=p['ids'] or []
        if len(boxes)!=len(trackids):raise ValueError('Prediction must contain confirmed track IDs')
        matrix=np.array([[overlap(o['bbox'],b) for b in boxes] for o in targets],dtype=float).reshape(len(targets),len(boxes))
        assigned={}
        if targets and boxes:
            weights=(matrix>=threshold)*(min(matrix.shape)+1)+matrix
            ii,jj=linear_sum_assignment(-weights)
            assigned={int(i):int(j) for i,j in zip(ii,jj) if matrix[i,j]>=threshold}
        row={'frame':f['frame'],'targets':[]}
        for i,o in enumerate(targets):
            uid=o['id'];r=results[uid];r['visible_frames']+=1
            if i in assigned:
                j=assigned[i];tid=int(trackids[j]);r['matched_frames']+=1;r['matched_track_ids'].append(tid)
                if uid in last and last[uid]!=tid:r['observed_id_switches']+=1
                last[uid]=tid
                row['targets'].append({'id':uid,'track_id':tid,'iou':float(matrix[i,j])})
            else:
                r['missed_frames']+=1;row['targets'].append({'id':uid,'track_id':None,'iou':None})
        details.append(row)
    visible=sum(r['visible_frames'] for r in results.values());matched=sum(r['matched_frames'] for r in results.values())
    for r in results.values():r['coverage']=r['matched_frames']/r['visible_frames'] if r['visible_frames'] else None
    return {'status':'USER_REVIEWED_TARGET_SUBSET','metrics':{'visible_target_instances':visible,'matched_instances':matched,'missed_instances':visible-matched,'target_tracking_coverage':matched/visible if visible else None,'per_target':results},'details':details,
        'scope':'Only specified target identities on the reviewed frames; not full-scene detection/tracking accuracy.',
        'MOTA':None,'IDF1':None,'limitations':['Five consecutive frames are a very short development subset, not long-term consistency.',
        'Other objects are not exhaustively annotated; false positives/full-scene MOTA/IDF1 not evaluated.',
        'Observed ID changes compare matched observations within subset only; zero changes does not imply good coverage.',
        'Labels are supplied by a user, not independently field-certified.']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--predictions',required=True);p.add_argument('--truth',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();out=Path(a.out)
    if out.exists():raise FileExistsError(out)
    r=assess(json.loads(Path(a.predictions).read_text()),json.loads(Path(a.truth).read_text()))
    out.write_text(json.dumps(r,indent=2,allow_nan=False),encoding='utf-8');print(r['status'],out)
