"""Finish the isolated full-video candidate audit and local JSON package."""
import json,hashlib,shutil,zipfile,html
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from evaluate_target_tracking import assess,overlap
from export_rafael import export
from integration_smoke import ingest

if __name__=='__main__':
 root=Path(__file__).resolve().parents[1];base=root/'sawit_biometrik'
 run=base/'output_candidate_video_20261205'
 state=json.loads((run/'run.json').read_text());assert state['status']=='COMPLETE_FULL_VIDEO'
 summary=json.loads((run/'processing_summary.json').read_text())
 predictions=json.loads((run/'tracking_predictions_bound.json').read_text())
 source_truth=base/'output_tracking_boxes_20261203/tracking_boxes_reviewed.json'
 truth=json.loads(source_truth.read_text());assert truth['video_sha256']==predictions['video_sha256']
 selected=[f for f in predictions['frames'] if f['frame'] in {r['frame'] for r in truth['frames']}]
 truth['label_transfer']={'original_truth_sha256':hashlib.sha256(source_truth.read_bytes()).hexdigest(),'original_prediction_sha256':truth['prediction_sha256'],'reason':'Same source video and frame coordinates. Explicit reuse of previously user-reviewed boxes; no new human review inferred.'}
 truth['prediction_sha256']=predictions['sha256']
 (run/'tracking_truth_transferred.json').write_text(json.dumps(truth,indent=2),encoding='utf-8')
 tracking=assess({**predictions,'frames':selected},truth)
 (run/'tracking_evaluation.json').write_text(json.dumps(tracking,indent=2),encoding='utf-8')
 logs=np.load(run/'fingerprints.npz',allow_pickle=False)
 assert set(logs['grade'].tolist())<={'UNKNOWN'}
 identity=[]
 for f in tracking['details']:
  if f['frame']%5:continue
  for target in f['targets']:
   tid=target['track_id'];indices=np.where((logs['frame']==f['frame'])&(logs['track_id']==tid))[0] if tid is not None else []
   if len(indices):
    assert len(indices)==1;i=indices[0]
    identity.append(dict(frame=f['frame'],expected_local_id=target['id'],track_id=tid,candidate_local_id=str(logs['passport'][i]),score=float(logs['score'][i]),correct_accept=str(logs['passport'][i])==target['id']))
   else:identity.append(dict(frame=f['frame'],expected_local_id=target['id'],track_id=tid,candidate_local_id=None,score=None,correct_accept=False))
 (run/'identity_subset.json').write_text(json.dumps(dict(scope='Only spatially matched labelled targets on logged frame 2370; no transfer of old track IDs or whole-video accuracy claim',observations=identity),indent=2),encoding='utf-8')
 byframe={f['frame']:f for f in predictions['frames']}
 reviewed=[]
 for split,folder,name in [('train','output_training_review_20261204','annotations_training_corrected_v2.json'),('development','output_detection_review_20261203','annotations_tbsnew_8frames.json')]:
  data=json.loads((base/folder/name).read_text());tp=fp=fn=0
  for a in data['annotations']:
   assert a['reviewed']
   boxes=[[v*d for v,d in zip(b,[832,464,832,464])] for b in a['boxes']]
   p=byframe[a['frame']]['xyxy']
   matches=0
   if boxes and p:
    m=np.array([[overlap(g,b) for b in p] for g in boxes]);ii,jj=linear_sum_assignment(-((m>=.5)*(min(m.shape)+1)+m));matches=sum(m[i,j]>=.5 for i,j in zip(ii,jj))
   tp+=int(matches);fp+=len(p)-int(matches);fn+=len(boxes)-int(matches)
  reviewed.append(dict(split=split,frames=len(data['annotations']),tp=tp,fp=fp,fn=fn,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None))
 (run/'reviewed_frame_coverage.json').write_text(json.dumps(dict(scope='Confirmed tracks passing unchanged geometry on annotated frames, full-video context; maximum-cardinality one-to-one IoU >= .5; not raw detector accuracy or independent test',results=reviewed),indent=2),encoding='utf-8')
 package=base/'output_candidate_handoff_20261205'
 package.mkdir(exist_ok=False);(package/'video').mkdir()
 shutil.copy2(base/'output_capstone_tracking_20261203/photo_reference.json',package/'photo_reference.json')
 for name in ['fingerprints.npz','video_photo_matches.json','untracked_observations.json','processing_summary.json']:
  shutil.copy2(run/name,package/'video'/name)
 pending=json.loads((package/'video/untracked_observations.json').read_text())
 for observation in pending:
  observation['ripeness']=None
  observation['ripeness_verified']=False
 (package/'pending_untracked_export.json').write_text(json.dumps(pending,indent=2),encoding='utf-8')
 export(package,package/'export_rafael')
 for name in ['matching.json','unknown_pending.json']:
  records=json.loads((package/'export_rafael'/name).read_text());assert all(r['ripeness'] is None and r['match_info']['verified'] is False for r in records)
 first=ingest(package/'export_rafael',package/'smoke.sqlite','candidate-experiment-20261205')
 second=ingest(package/'export_rafael',package/'smoke.sqlite','candidate-experiment-20261205')
 assert first==second
 (package/'smoke_result.json').write_text(json.dumps(dict(first=first,second=second,idempotent=True,scope='Local SQLite demonstration, not Rafael or Haqi integration'),indent=2),encoding='utf-8')
 result=dict(processing=summary,tracking_subset=tracking,identity_subset=identity,reviewed_frames=reviewed,local_package_smoke=first,production_changed=False,status='EXPERIMENTAL_FULL_VIDEO_COMPLETE',ripeness_available=False,limitations=['Training and development frames share the evaluated video; no independent final test.','New track IDs cannot inherit previous labels automatically.','Five-frame labelled tracking subset cannot establish long-term consistency or full-scene MOTA/IDF1.','Other accepted passport candidates in the full video are not verified identities.','Registration photo ripeness remains an old unverified prediction; candidate video ripeness is null.','GPS/canopy missing; final Bio-UID and external integration remain pending.'])
 (run/'result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 manifest=json.loads((package/'export_rafael/manifest.json').read_text())
 text='<h1>Uji kandidat sepanjang video selesai</h1><p>2770 frame input dan output terverifikasi. Model utama tidak diganti. Kematangan video tidak tersedia.</p><p><a href="hasil_kandidat.mp4">Buka video hasil</a> | <a href="../output_candidate_handoff_20261205/paket_kandidat_json.zip">Paket JSON lokal</a></p><h2>Ringkasan proses</h2><pre>'+html.escape(json.dumps(summary,indent=2))+'</pre><h2>Tracking pada lima frame berlabel</h2><pre>'+html.escape(json.dumps(tracking['metrics'],indent=2))+'</pre><h2>Pencocokan pada target berlabel, frame 2370</h2><pre>'+html.escape(json.dumps(identity,indent=2))+'</pre><h2>Ekspor lokal</h2><pre>'+html.escape(json.dumps(manifest['counts'],indent=2))+'</pre><p>Import dua kali ke demo SQLite tidak menggandakan data; ini bukan pengujian modul teman.</p><h2>Keterbatasan</h2><ul>'+''.join('<li>'+html.escape(x)+'</li>' for x in result['limitations'])+'</ul>'
 (run/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Uji video kandidat</title><body style="font:18px Arial;max-width:1000px;margin:30px auto;padding:15px">'+text,encoding='utf-8')
 with zipfile.ZipFile(package/'paket_kandidat_json.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in (package/'export_rafael').glob('*.json'):z.write(p,'export_rafael/'+p.name)
  z.write(package/'pending_untracked_export.json','pending_untracked.json')
  z.write(package/'smoke_result.json','smoke_result.json')
  z.write(run/'result.json','evaluation_result.json')
 log=base/'candidate_video_console.log'
 if log.exists():shutil.move(str(log),str(run/'console.log'))
 print(json.dumps(dict(tracking=tracking['metrics'],identity=identity,export=manifest['counts'],smoke=first),indent=2))
