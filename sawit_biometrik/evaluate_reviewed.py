"""Evaluasi sampel terhadap label yang ditinjau; tidak mengisi ground truth."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import numpy as np
from sklearn.metrics import confusion_matrix, classification_report, roc_curve, roc_auc_score
from config import Config
from photo_reference import load_photo_reference, validate_log_schema

GRADES=['MENTAH','MATANG','OVERRIPE']


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def assess(npz_path, reference_path, label_path, threshold=.8):
    if not np.isfinite(threshold) or not -1<=threshold<=1:
        raise ValueError('Threshold harus finite di [-1,1]')
    validate_log_schema(npz_path,reference_path)
    with np.load(npz_path,allow_pickle=False) as d:
        frames=d['frame'].copy();tracks=d['track_id'].copy()
        vec=d['vec'].astype(float);pred_grade=d['grade'].astype(str)
    if vec.shape!=(len(frames),515) or len(tracks)!=len(frames) or len(pred_grade)!=len(frames) or not np.isfinite(vec).all():
        raise ValueError('Log fitur tidak valid')
    norm=np.linalg.norm(vec,axis=1)
    if np.any(norm==0): raise ValueError('Vektor nol')
    keys=[f'{int(f)}:{int(t)}' for f,t in zip(frames,tracks)]
    if len(set(keys))!=len(keys): raise ValueError('Duplikasi frame:track')
    labels=json.loads(Path(label_path).read_text(encoding='utf-8-sig'))
    if labels.get('source_npz_sha256')!=digest(npz_path) or labels.get('reference_sha256')!=digest(reference_path):
        raise ValueError('Label bukan untuk log/referensi ini')
    rows=labels.get('samples',[])
    bykey={r['sample_key']:r for r in rows}
    if len(bykey)!=len(rows) or set(bykey)!=set(keys):
        raise ValueError('Label harus mencakup tepat semua sampel tanpa duplikasi')
    base={'scope':'sampled tracked observations only; NOT end-to-end detection accuracy',
        'collection':'development_same_session','independent_field_accuracy_verified':False,
        'threshold':threshold,'samples':len(keys),'source_npz_sha256':digest(npz_path),
        'reference_sha256':digest(reference_path)}
    pending=[]
    for key in keys:
        r=bykey[key]
        if (r.get('reviewed') is not True or not isinstance(r.get('reviewer'),str) or not r['reviewer'].strip()
            or r.get('object_type') not in ['tbs','non_tbs']
            or (r.get('object_type')=='tbs' and (not isinstance(r.get('true_id'),str) or not r['true_id'].strip()))):
            pending.append(key)
    if pending or not keys:
        return {**base,'status':'NEEDS_REVIEW','pending_samples':len(pending),
            'pending_keys':pending,'metrics':None,
            'reason':'Belum ada label lengkap yang ditinjau; prediksi tidak dijadikan label.'}
    ids,gallery=load_photo_reference(reference_path)
    unique=sorted(set(ids));ids=np.asarray(ids)
    raw_scores=np.clip((vec/norm[:,None])@gallery.T,-1,1)
    # Satu kolom per identitas meskipun kelak ada beberapa referensi foto per ID.
    scores=np.stack([raw_scores[:,ids==uid].max(axis=1) for uid in unique],axis=1)
    best=scores.argmax(axis=1);top=scores.max(axis=1)
    predicted=np.asarray(unique)[best]
    outcomes=Counter();genuine=[];impostor=[];details=[]
    gt_grade=[];out_grade=[];known=0;rank_correct=0
    for i,key in enumerate(keys):
        r=bykey[key];actual=r.get('true_id');accepted=top[i]>=threshold
        is_tbs=r['object_type']=='tbs';is_known=is_tbs and actual in unique
        if not is_tbs:
            outcome='non_tbs_false_accept' if accepted else 'non_tbs_rejected'
        elif not is_known:
            outcome='unknown_tbs_false_accept' if accepted else 'unknown_tbs_rejected'
        else:
            known+=1;rank_correct+=int(predicted[i]==actual)
            outcome='known_rejected' if not accepted else ('correct_match' if predicted[i]==actual else 'wrong_identity')
        outcomes[outcome]+=1
        if is_tbs:
            for j,uid in enumerate(unique):
                (genuine if uid==actual else impostor).append(float(scores[i,j]))
        grade=r.get('true_grade')
        if grade is not None and grade not in GRADES: raise ValueError('Label grade tidak dikenal')
        if grade is not None and is_tbs:
            if not r.get('grade_reviewer'): raise ValueError('Grade harus punya pemeriksa terpisah yang dicatat')
            if pred_grade[i] not in GRADES: raise ValueError('Prediksi grade tidak dikenal')
            gt_grade.append(grade);out_grade.append(pred_grade[i])
        details.append({'sample_key':key,'actual':actual if is_tbs else 'NON_TBS',
            'predicted':str(predicted[i]) if accepted else None,'score':float(top[i]),'outcome':outcome})
    verification={'genuine_comparisons':len(genuine),'impostor_comparisons':len(impostor),
        'FAR':float(np.mean(np.asarray(impostor)>=threshold)) if impostor else None,
        'FRR':float(np.mean(np.asarray(genuine)<threshold)) if genuine else None,
        'AUC':None,'EER_approx':None,'EER_threshold':None}
    if genuine and impostor:
        y=np.r_[np.ones(len(genuine)),np.zeros(len(impostor))];s=np.r_[genuine,impostor]
        far,tar,thr=roc_curve(y,s,drop_intermediate=False);frr=1-tar
        k=int(np.argmin(np.abs(far-frr)))
        verification.update(AUC=float(roc_auc_score(y,s)),EER_approx=float((far[k]+frr[k])/2),
            EER_threshold=float(thr[k]) if np.isfinite(thr[k]) else None)
    grading={'labelled_samples':len(gt_grade),'coverage':len(gt_grade)/len(keys),
        'accuracy':float(np.mean(np.asarray(gt_grade)==np.asarray(out_grade))) if gt_grade else None,
        'labels':GRADES,'confusion_matrix':confusion_matrix(gt_grade,out_grade,labels=GRADES).tolist() if gt_grade else None}
    if gt_grade: grading['classification_report']=classification_report(gt_grade,out_grade,labels=GRADES,output_dict=True,zero_division=0)
    unknown_total=outcomes['unknown_tbs_false_accept']+outcomes['unknown_tbs_rejected']
    non_tbs_total=outcomes['non_tbs_false_accept']+outcomes['non_tbs_rejected']
    return {**base,'status':'REVIEWED_DEVELOPMENT_ONLY','metrics':{
        'outcomes':dict(outcomes),'known_samples':known,
        'unknown_tbs_samples':unknown_total,'non_tbs_samples':non_tbs_total,
        'open_set_false_accept_rate':outcomes['unknown_tbs_false_accept']/unknown_total if unknown_total else None,
        'non_tbs_accept_rate':outcomes['non_tbs_false_accept']/non_tbs_total if non_tbs_total else None,'rank1_known':rank_correct/known if known else None,
        'correct_accepted_known_rate':outcomes['correct_match']/known if known else None,
        'verification':verification,'grading':grading},'details':details,
        'limitations':['Reviewed labels are assertions supplied by reviewer; not independently certified by software.',
            'Correlated video samples and two enrolled identities do not establish field generalization.',
            'EER threshold describes this score set only; do not tune on final test data.',
            'Objects missed by detector/tracker are absent from this sample denominator.']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--npz',required=True);p.add_argument('--reference',required=True)
    p.add_argument('--labels',required=True);p.add_argument('--out',required=True)
    p.add_argument('--threshold',type=float,default=.8)
    a=p.parse_args();out=Path(a.out)
    if out.exists():raise FileExistsError(out)
    report=assess(a.npz,a.reference,a.labels,a.threshold)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print(report['status'],out)
