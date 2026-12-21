"""Publish local ripeness predictions with provenance and unverified status."""
import json,hashlib,shutil,zipfile
from pathlib import Path
from collections import Counter
import cv2,numpy as np
from integration_smoke import ingest
from export_rafael import export
from photo_reference import validate_log_schema

if __name__=='__main__':
 root=Path(__file__).resolve().parents[1];base=root/'sawit_biometrik';run=base/'output_candidate_ripeness_20261205';release=base/'output_release_ripeness_20261205'
 state=json.loads((run/'run_status.json').read_text());assert state['status']=='COMPLETE_LOCAL' and state['verified_output_frames']==2770
 maturity=json.loads((run/'video/ripeness_observations.json').read_text());assert maturity['verified'] is False
 for o in maturity['observations']:
  assert o['verified'] is False
  if o['grade'] is not None:assert o['grade'] in {'MENTAH','MATANG','OVERRIPE'} and o['association_iou']>=.5 and .3<=o['confidence']<=1
 model=Path(maturity['weights']);maturity['model_sha256']=hashlib.sha256(model.read_bytes()).hexdigest();maturity['accuracy_verified']=False;maturity['ground_truth_count']=0
 tests=base/'ripeness_regression_tests.log';text=tests.read_text(encoding='utf-16' if tests.read_bytes().startswith(b'\xff\xfe') else 'utf-8-sig');assert 'Ran 44 tests' in text and '\nOK' in text
 video=run/'video/hasil_render_h264.mp4';cap=cv2.VideoCapture(str(video));frames=0;preview=None
 while True:
  ok,image=cap.read()
  if not ok:break
  if frames==2370:preview=image.copy()
  frames+=1
 cap.release();assert frames==2770 and preview is not None
 validate_log_schema(run/'video/fingerprints.npz',run/'photo_reference.json')
 with np.load(run/'video/fingerprints.npz',allow_pickle=False) as d:
  grade_counts={str(k):int(v) for k,v in zip(*np.unique(d['grade'],return_counts=True))}
  bykey={(o['frame'],o['track_id']):o for o in maturity['observations'] if o['track_id'] is not None}
  for f,t,g in zip(d['frame'],d['track_id'],d['grade']):assert (bykey[(int(f),int(t))]['grade'] or 'UNKNOWN')==str(g)
  old=np.load(base/'output_final_candidate_v2_20261205/video/fingerprints.npz',allow_pickle=False)
  stability=dict(sample_keys_equal=np.array_equal(d['frame'],old['frame']) and np.array_equal(d['track_id'],old['track_id']),candidate_ids_equal=np.array_equal(d['passport'],old['passport']),fingerprints_close=np.allclose(d['vec'],old['vec'],atol=1e-6));old.close()
 release.mkdir(exist_ok=False);export(run,release/'export')
 (release/'video_ripeness_predictions.json').write_text(json.dumps(maturity,indent=2),encoding='utf-8')
 (release/'regression_tests.log').write_text(text,encoding='utf-8')
 shutil.copy2(base/'integration_smoke.py',release/'integration_smoke.py')
 first=ingest(release/'export',release/'demo.sqlite','agrosawit-v2-ripeness');second=ingest(release/'export',release/'demo.sqlite','agrosawit-v2-ripeness');assert first==second
 manifest=json.loads((release/'export/manifest.json').read_text())
 pending=json.loads((run/'video/untracked_observations.json').read_text())
 for p in pending:p['ripeness']=p['ripeness'] if p['ripeness'] in {'MENTAH','MATANG','OVERRIPE'} else None;p['ripeness_verified']=False
 (release/'untracked_pending.json').write_text(json.dumps(pending,indent=2),encoding='utf-8')
 status=dict(status='LOCAL_RIPENESS_PREDICTIONS_AVAILABLE',verified_video_frames=frames,feature_schema_version=manifest['feature_schema_version'],ripeness_source='separate_three_class_detector_spatial_association',ripeness_model_sha256=maturity['model_sha256'],ripeness_ground_truth_count=0,ripeness_accuracy=None,ripeness_verified=False,logged_tracked_grade_counts=grade_counts,counts=manifest['counts'],biometric_stability=stability,tests_passed=44,local_demo_first=first,local_demo_second=second,external_integration_tested=False,limitations=['Maturity predictions are not field-verified.','UNKNOWN/null when spatial match is absent or ambiguous.','Class counts are repeated sampled observations, not unique bunches.','MENTAH is the technical alias for the model class kurang masak.','Identity, maturity and location verification are separate; known maturity is not inferred from a passport match.'])
 (release/'status.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
 cv2.imwrite(str(release/'preview_2370.jpg'),preview)
 (release/'README.txt').write_text('''PREDIKSI KEMATANGAN - BELUM TERVERIFIKASI
Model pendamping tiga kelas memproses frame asli. Grade hanya dipasangkan jika tepat satu kotak cocok ke tepat satu target pada IoU >= 0.50. Tidak cocok/ambigu menjadi UNKNOWN di HUD dan null di payload.
MENTAH = alias kurang masak; MATANG = masak; OVERRIPE = terlalu masak.
Grade dan confidence model bukan kunci jawaban atau verifikasi lapangan. Tidak ada label kematangan lapangan, sehingga akurasi kematangan tidak dihitung.
video_ripeness_predictions.json memuat kelas, confidence, IoU asosiasi, hash model dan verified=false.
export/ berisi payload integrasi; feature schema fingerprint tetap v2. Jangan campur dengan v1.
Jumlah grade merupakan pengamatan berulang per sampel, bukan jumlah tandan unik. Periksa ripeness_consistency.json untuk konflik prediksi.
Video H.264 tidak disertakan ZIP dan tersedia pada folder hasil proyek.
Demo impor lokal: python integration_smoke.py --package export --database demo.sqlite --namespace agrosawit-v2-ripeness
Jalankan dua kali untuk cek idempotensi; ini bukan backend Rafael/Haqi.
Jalankan ulang dari root capstone: .\\scripts\\run_candidate_v2.ps1 -Device cuda -RipenessWeights .\\sawit_biometrik\\best.pt
''',encoding='utf-8')
 page='''<!doctype html><html lang="id"><meta charset="utf-8"><title>Prediksi kematangan TBS</title><style>body{font:18px Arial;max-width:1100px;margin:30px auto;padding:16px;line-height:1.6}.note{background:#fff0ce;padding:15px}video,img{max-width:100%}a{color:#17663d}</style><h1>Video dengan prediksi kematangan</h1><div class="note"><b>Prediksi model, belum terverifikasi lapangan.</b> Tidak semua tandan diberi grade. UNKNOWN berarti tidak ada pasangan kotak yang cukup cocok atau hasilnya ambigu.</div><p><a href="../output_candidate_ripeness_20261205/video/hasil_render_h264.mp4">Buka video H.264</a> | <a href="paket_integrasi_dengan_kematangan.zip">Paket JSON dengan prediksi kematangan</a></p><video controls preload="metadata" src="../output_candidate_ripeness_20261205/video/hasil_render_h264.mp4"></video><h2>Cara membaca</h2><p>PREDIKSI MENTAH berasal dari kelas kurang masak, MATANG dari masak, dan OVERRIPE dari terlalu masak. COSINE adalah skor pencocokan identitas, bukan confidence kematangan. Confidence kematangan tersedia pada file provenance JSON. Warna kotak tetap menunjukkan kandidat identitas, bukan kelas kematangan.</p><h2>Pengujian</h2><p>Video input/output 2770 frame, 44 tes kode lulus. Demo impor lokal dua kali tidak menggandakan data. Akurasi kematangan belum dihitung karena ground truth kematangan belum ada.</p><p>Distribusi grade pada sampel ber-track: '''+str(grade_counts)+'''</p><p>Angka di atas adalah kemunculan sampel berulang, bukan jumlah tandan unik dan bukan akurasi.</p><img src="preview_2370.jpg"><p><a href="video_ripeness_predictions.json">Prediksi kematangan + confidence + asosiasi</a> | <a href="export/ripeness_consistency.json">Konflik prediksi foto/video</a> | <a href="status.json">Status dan hasil sebenarnya</a></p></html>'''
 (release/'MULAI_DI_SINI.html').write_text(page,encoding='utf-8')
 files=list((release/'export').glob('*.json'))+[release/n for n in ['video_ripeness_predictions.json','status.json','README.txt','regression_tests.log','untracked_pending.json','integration_smoke.py']]
 (release/'checksums.json').write_text(json.dumps({str(p.relative_to(release)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2),encoding='utf-8')
 with zipfile.ZipFile(release/'paket_integrasi_dengan_kematangan.zip','x',zipfile.ZIP_DEFLATED) as z:
  for p in files+[release/'checksums.json']:z.write(p,str(p.relative_to(release)))
 with zipfile.ZipFile(release/'paket_integrasi_dengan_kematangan.zip') as z:assert z.testzip() is None
 oldpage=base/'output_release_final_20261205/MULAI_DI_SINI.html';s=oldpage.read_text(encoding='utf-8');s=s.replace('<h1>Passport digital TBS: paket akhir lokal</h1>','<h1>Passport digital TBS: paket akhir lokal</h1><p><b>Versi tambahan tersedia:</b> <a href="../output_release_ripeness_20261205/MULAI_DI_SINI.html">video dan JSON dengan prediksi kematangan belum terverifikasi</a>.</p>');oldpage.write_text(s,encoding='utf-8')
 print(json.dumps(status,indent=2),flush=True)
