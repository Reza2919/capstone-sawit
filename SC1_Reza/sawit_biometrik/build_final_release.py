"""Assemble the final local candidate handoff with explicit validation gaps."""
import json,shutil,hashlib,zipfile,html
from pathlib import Path
import numpy as np
from integration_smoke import ingest
from photo_reference import validate_log_schema

if __name__=='__main__':
 root=Path(__file__).resolve().parents[1];base=root/'sawit_biometrik'
 run=base/'output_final_candidate_v2_20261205';release=base/'output_release_final_20261205'
 processing=json.loads((run/'video/processing_summary.json').read_text())
 state=json.loads((run/'run_status.json').read_text());assert state['status']=='COMPLETE_LOCAL' and state['verified_output_frames']==2770
 tests=base/'v2_final_regression_tests.log';test_text=tests.read_text(encoding='utf-16' if tests.read_bytes().startswith(b'\xff\xfe') else 'utf-8-sig');assert 'Ran 39 tests' in test_text and '\nOK' in test_text and 'FAILED' not in test_text
 validate_log_schema(run/'video/fingerprints.npz',run/'photo_reference.json')
 reference=json.loads((run/'photo_reference.json').read_text());schema=reference['feature_schema_version']
 assert schema=='tbs-resnet18-hybrid-v2-default-transform'
 if release.exists():
  if (release/'status_akhir.json').exists():raise FileExistsError('Published release already exists')
  assert (release/'export/manifest.json').read_bytes()==(run/'export/manifest.json').read_bytes()
 release.mkdir(exist_ok=True);shutil.copytree(run/'export',release/'export',dirs_exist_ok=True)
 shutil.copy2(run/'photo_reference.json',release/'photo_reference_v2.json')
 shutil.copy2(base/'integration_smoke.py',release/'integration_smoke.py')
 (release/'regression_tests.log').write_text(test_text,encoding='utf-8')
 first=ingest(release/'export',release/'demo.sqlite','agrosawit-candidate-v2')
 second=ingest(release/'export',release/'demo.sqlite','agrosawit-candidate-v2');assert first==second
 (release/'demo_test.json').write_text(json.dumps(dict(first=first,second=second,idempotent=True,scope='Local SQLite demo only; Rafael/Haqi not tested'),indent=2),encoding='utf-8')
 pending=json.loads((run/'video/untracked_observations.json').read_text())
 for p in pending:
  assert p['feature_schema_version']==schema and p['verified'] is False
  p['ripeness']=None;p['ripeness_verified']=False
 (release/'untracked_pending.json').write_text(json.dumps(pending,indent=2),encoding='utf-8')
 manifest=json.loads((release/'export/manifest.json').read_text())
 for name in ['registration.json','matching.json','unknown_pending.json']:
  records=json.loads((release/'export'/name).read_text())
  assert all(len(r['fingerprint'])==515 and np.isfinite(r['fingerprint']).all() and r['match_info']['verified'] is False and r['ripeness'] is None for r in records)
 with np.load(run/'video/fingerprints.npz',allow_pickle=False) as log:
  assert str(log['feature_schema_version'].item())==schema
  frame2370=[dict(track_id=int(log['track_id'][i]),candidate_local_id=str(log['passport'][i]),similarity_score=float(log['score'][i])) for i in np.where(log['frame']==2370)[0]]
  assert any(r['candidate_local_id']=='TBS_001' and r['similarity_score']>=.8 for r in frame2370)
  assert any(r['candidate_local_id']=='UNKNOWN' for r in frame2370)
 status=dict(status='LOCAL_IMPLEMENTATION_COMPLETE_WITH_VALIDATION_GAPS',profile='experimental_candidate_v2',feature_schema_version=schema,video_input_frames=2770,video_output_frames=state['verified_output_frames'],code_tests_passed=39,counts=manifest['counts'],untracked_pending=len(pending),integration_demo=first,frame2370=frame2370,observed_processing_fps=2770/processing['processing_seconds'],processing_seconds=processing['processing_seconds'],external_integration_tested=False,independent_field_accuracy_verified=False,ripeness_available=False,final_bio_uid_available=False,baseline_weights_unchanged=True,limitations=['TBS_002 remains below cosine 0.80 at the inspected sample.','Full-video passport candidates have not been manually verified as identities.','Same video used for training/development; no independent recording evaluation.','Five-frame tracker replay coverage does not prove long-term consistency.','GPS/canopy and external backend integration remain pending.'],reference_sha256=hashlib.sha256((run/'photo_reference.json').read_bytes()).hexdigest(),weights_sha256=state['weights_sha256'])
 assert hashlib.sha256((base/'best.pt').read_bytes()).hexdigest()=='c90855ae389f13bb3f81aa736bb7586eb0fa757242395b4bf7e313155b215a1c'
 (release/'status_akhir.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
 readme='''PAKET AKHIR IMPLEMENTASI LOKAL - KANDIDAT V2, BELUM VALIDASI LAPANGAN

Buka MULAI_DI_SINI.html untuk video, hasil tes, dan status sebenarnya.
Video lengkap tersimpan di folder run saudara: output_final_candidate_v2_20261205/video/hasil_render.mp4.

Isi paket:
- export/registration.json: 2 identitas lokal dari foto, bukan Bio-UID final.
- export/matching.json: pengamatan kandidat lolos cosine 0.80, tetap verified=false.
- export/unknown_pending.json: pengamatan ditolak; jangan otomatis didaftarkan.
- export/manifest.json: skema fingerprint, konfigurasi, hash sumber dan provenance per pengamatan.
- untracked_pending.json: deteksi belum dikonfirmasi tracker, format diagnostik terpisah.
- photo_reference_v2.json: referensi yang dihitung ulang dari foto, tidak kompatibel dengan v1.
- status_akhir.json: hasil nyata dan keterbatasan.

Fingerprint 515 dimensi, skema tbs-resnet18-hybrid-v2-default-transform.
Jangan mencampur dengan v1 walaupun dimensinya sama. Penerima wajib memeriksa manifest.
Semua kematangan null, GPS/kanopi null, kandidat belum terverifikasi.
Matching tidak membuat identitas baru. Angka pengamatan bukan jumlah tandan unik atau akurasi.

Uji impor lokal dari folder hasil ekstraksi ZIP (Python standar, tanpa torch):
python integration_smoke.py --package export --database demo.sqlite --namespace agrosawit-candidate-v2
Jalankan dua kali; jumlah data harus tetap. Ini demo SQLite, bukan importer Rafael atau backend Haqi.
Database demo mengikat skema ke namespace dan menolak pencampuran v1/v2.

Menjalankan ulang kandidat dari root proyek capstone:
.\\scripts\\run_candidate_v2.ps1 -Device cuda
Bobot/data/virtual environment tidak dimasukkan ZIP. Parameter path tersedia di launcher.
Default baseline .\\scripts\\run_capstone.ps1 tetap tidak diganti.

Batas penting: TBS_002 belum lolos matching secara andal. Rekaman ini juga dipakai dalam
pengembangan/training, sehingga tidak membuktikan kemampuan pada rekaman baru. Sambungan
Haqi/Rafael belum diuji. Tidak ada klaim proyek sudah tervalidasi penuh di lapangan.
'''
 (release/'README.txt').write_text(readme,encoding='utf-8')
 page='''<!doctype html><html lang="id"><meta charset="utf-8"><title>AgroSawit — hasil lokal</title><style>body{font:18px Arial;max-width:1050px;margin:32px auto;padding:18px;line-height:1.6;color:#18372b}.box{background:#eff6f0;padding:20px;border-radius:10px}.note{background:#fff3da;padding:18px}a{color:#096439}table{border-collapse:collapse;width:100%}td,th{border:1px solid #bdcfc2;padding:12px;text-align:left}video{max-width:100%}</style><h1>Passport digital TBS: paket akhir lokal</h1><div class="box"><b>Implementasi dan pengujian lokal selesai; validasi lapangan belum selesai.</b><p>Pipeline v2 terpisah tersedia untuk diuji integrasinya. Baseline tidak diganti. Tidak ada perubahan metode untuk kebutuhan TA.</p></div><h2>Mulai dari sini</h2><p><a href="../output_final_candidate_v2_20261205/video/hasil_render.mp4">1. Buka video hasil lengkap</a><br><a href="paket_integrasi_kandidat_v2.zip">2. Unduh paket JSON + demo importer</a><br><a href="README.txt">3. Petunjuk menjalankan ulang dan impor</a><br><a href="status_akhir.json">4. Status lengkap dan keterbatasan</a></p><h2>Hasil yang benar-benar diperiksa</h2><table><tr><th>Pemeriksaan</th><th>Hasil</th></tr><tr><td>Video input/output</td><td>2770 / 2770 frame</td></tr><tr><td>Tes kode</td><td>39 lulus, termasuk penolakan pencampuran skema fitur</td></tr><tr><td>Referensi foto</td><td>2 identitas lokal, dihitung ulang sebagai v2</td></tr><tr><td>Ekspor pengamatan kandidat</td><td>214 diterima pada threshold; 1308 ditolak, 21 belum dikonfirmasi tracker. Ini bukan jumlah tandan unik.</td></tr><tr><td>Impor demo dua kali</td><td>2 passport lokal dan 214 pengamatan, tidak berlipat; Bio-UID final tetap kosong</td></tr><tr><td>Frame 2370</td><td>Track 28 mengusulkan TBS_001 pada 0,826; track 79 ditolak pada 0,769. Kandidat bukan verifikasi identitas.</td></tr><tr><td>Kematangan</td><td>Tidak tersedia pada model satu kelas; seluruh payload null</td></tr></table><h2>Yang berubah</h2><p>Preprocessing mengikuti transform bobot ResNet dan diberi skema v2. Crop fitur dapat memakai kotak detektor asli sambil mempertahankan ID tracker. Konfigurasi tracker kandidat dipisah. Threshold cosine tetap 0,80 dan filter geometri tidak dilonggarkan. Vektor v1 dan v2 tidak boleh dicampur.</p><div class="note"><b>Belum terbukti:</b> pencocokan TBS_002 yang andal, konsistensi tracking jangka panjang, akurasi pada rekaman baru, kematangan, lokasi fisik dan sambungan ke sistem teman. Pengujian di sini memakai video yang juga digunakan untuk pengembangan/training.</div><h2>Bukti tambahan</h2><p><a href="regression_tests.log">Log 39 tes kode</a> | <a href="demo_test.json">Hasil impor idempoten</a> | <a href="../output_tracker_ablation_20261205/report.html">Eksperimen tracker dan preprocessing</a> | <a href="../output_training_technical_audit_20261204/report.html">Audit training dan perbaikan akumulasi</a></p><p>Jika belum bisa ke kebun, paket ini tetap bisa dipakai untuk membahas kontrak dan tes integrasi. Jangan menyatakan akurasi lapangan sudah selesai.</p></html>'''
 (release/'MULAI_DI_SINI.html').write_text(page,encoding='utf-8')
 files=list((release/'export').glob('*.json'))+[release/name for name in ['photo_reference_v2.json','untracked_pending.json','status_akhir.json','demo_test.json','README.txt','integration_smoke.py','regression_tests.log']]
 checks={str(p.relative_to(release)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
 (release/'checksums.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
 with zipfile.ZipFile(release/'paket_integrasi_kandidat_v2.zip','x',zipfile.ZIP_DEFLATED) as z:
  for p in files+[release/'checksums.json']:z.write(p,str(p.relative_to(release)))
 with zipfile.ZipFile(release/'paket_integrasi_kandidat_v2.zip') as z:assert z.testzip() is None
 print(json.dumps(status,indent=2),flush=True)
