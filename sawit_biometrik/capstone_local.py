"""Alur capstone lokal: enrollment/reuse passport, video matching, laporan, ekspor."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import platform
from importlib.metadata import version
import html
import json
from pathlib import Path
import shutil
import time
import zipfile

import cv2
import numpy as np
from ultralytics import YOLO
from config import Config
from build_ground_truth_review import build as build_review
from evaluate_reviewed import assess
from enroll_photos import enroll
from export_rafael import export
from main import run
from photo_reference import load_photo_reference


def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024), b''): h.update(block)
    return h.hexdigest()


def verify_video(path, expected):
    cap=cv2.VideoCapture(str(path)); count=0
    try:
        if not cap.isOpened(): raise ValueError('Video output tidak bisa dibuka')
        while True:
            ok,_=cap.read()
            if not ok: break
            count+=1
    finally: cap.release()
    if count!=expected: raise ValueError(f'Output tidak lengkap: {count}/{expected}')
    return count


def execute(args):
    weights=Path(args.weights).resolve(); video=Path(args.video).resolve()
    for p in (weights,video):
        if not p.is_file(): raise FileNotFoundError(p)
    if args.reference:
        source=Path(args.reference).resolve()
        if not source.is_file(): raise FileNotFoundError(source)
    else:
        if not args.photos or not Path(args.photos).is_dir():
            raise ValueError('Butuh --photos folder crop satu tandan atau --reference yang sudah terdaftar')
    out=Path(args.out).resolve()
    # Output baru tiap run: tidak menimpa passport, video, atau bukti lama.
    out.mkdir(parents=True,exist_ok=False)
    cfg=Config(weights=str(weights),source=str(video),out_dir=str(out/'video'),
        out_video=str(out/'video/hasil_render.mp4'),
        out_json=str(out/'video/database_paspor_dan_kematangan_tbs.json'),
        out_log=str(out/'video/fingerprints.npz'),
        photo_reference=str(out/'photo_reference.json'),origin_block='BELUM_DIISI',retain_untracked=True)
    if args.device: cfg.device=args.device
    cfg.cpu_threads = getattr(args, "cpu_threads", None)
    cfg.feature_preprocessing=getattr(args,"feature_preprocessing","legacy_resize224")
    cfg.feature_roi_source=getattr(args,"feature_roi_source","tracker")
    cfg.tracker=getattr(args,"tracker","bytetrack.yaml")
    cfg.ripeness_weights=getattr(args,"ripeness_weights",None)
    cfg.video_hud_layout=getattr(args,"hud_layout","overlay")
    cfg.validate()
    started=time.perf_counter()
    status={'status':'RUNNING','started_utc':datetime.now(timezone.utc).isoformat(),
        'source_video':video.name,'source_video_sha256':sha256(video),
        'weights_sha256':sha256(weights),'config':asdict(cfg),
        'python_version':platform.python_version(),
        'package_versions':{name:version(name) for name in ['torch','torchvision','ultralytics','opencv-python','numpy','scikit-image']},
        'external_integration_tested':False,'identity_accuracy_verified':False}
    status_path=out/'run_status.json'
    def save(): status_path.write_text(json.dumps(status,indent=2,allow_nan=False),encoding='utf-8')
    save()
    try:
        if cfg.ripeness_weights and not Path(cfg.ripeness_weights).is_file():
            raise FileNotFoundError("Bobot kematangan tidak ditemukan: "+cfg.ripeness_weights)
        if args.reference:
            load_photo_reference(source,cfg)
            shutil.copy2(source,cfg.photo_reference)
        else:
            mapping=json.loads(Path(args.identities).read_text(encoding='utf-8-sig')) if args.identities else None
            if mapping is not None and (not isinstance(mapping,dict) or any(not isinstance(v,str) for v in mapping.values())):
                raise ValueError('Identities harus JSON nama file ke ID string')
            enroll(args.photos,cfg.photo_reference,cfg,identities=mapping,model=YOLO(str(cfg.ripeness_weights or weights)))
        ids,_=load_photo_reference(cfg.photo_reference,cfg)
        print('[STAGE] Passport siap:',ids,flush=True)
        run(cfg)
        stats=json.loads((out/'video/processing_summary.json').read_text())
        status['verified_output_frames']=verify_video(cfg.out_video,stats['frames_decoded'])
        with np.load(cfg.out_log,allow_pickle=False) as d:
            if not np.isfinite(d['vec']).all(): raise ValueError('Fingerprint output tidak finite')
            status['logged_predictions']=dict(Counter(d['passport'].tolist()))
            status['logged_samples']=len(d['frame'])
        export(out,out/'export')
        build_review(cfg.out_video, cfg.out_log, cfg.photo_reference, out/'review', args.photos)
        evaluation = assess(cfg.out_log, cfg.photo_reference, out/'review/labels_template.json', cfg.match_threshold)
        (out/'evaluation_status.json').write_text(json.dumps(evaluation, indent=2, allow_nan=False), encoding='utf-8')
        status['evaluation_status'] = evaluation['status']
        status['processing_summary']=stats
        pending_path=out/'video/untracked_observations.json'
        status['unconfirmed_predictions']=dict(Counter((o['candidate_local_id'] or 'UNKNOWN') for o in json.loads(pending_path.read_text()))) if pending_path.exists() else {}
        status['reference_sha256']=sha256(cfg.photo_reference)
        status['elapsed_seconds']=time.perf_counter()-started
        status['status']='COMPLETE_LOCAL'
        save()
        registrations=json.loads((out/'export/registration.json').read_text())
        rows=''.join('<tr><td>'+html.escape(r['local_id'])+'</td><td>'+html.escape(r['ripeness'] or 'Belum tersedia')+'</td></tr>' for r in registrations)
        report='''<!doctype html><meta charset="utf-8"><title>Passport digital TBS</title>
<style>body{font:18px Arial;max-width:960px;margin:36px auto;padding:16px;color:#203128}table{border-collapse:collapse}td,th{padding:12px;border:1px solid #bbb}video{max-width:100%}a{color:#176a40}</style>
<h1>Hasil capstone lokal: passport digital TBS</h1>
<p>Registrasi dan pencocokan lokal selesai. Kandidat identitas dan kematangan adalah prediksi belum terverifikasi. GPS/kanopi belum diisi. Sambungan eksternal ditunda.</p>
<table><tr><th>Passport</th><th>Prediksi foto (bukan ground truth)</th></tr>'''+rows+'''</table>
<p><a href="video/hasil_render.mp4">Buka/download video hasil</a> (jika browser tidak mendukung codec, buka di pemutar video).</p>
<p><a href="photo_reference.json">Referensi passport permanen</a> | <a href="run_status.json">Ringkasan dan bukti konfigurasi</a> | <a href="paket_lokal.zip">Paket ekspor JSON</a></p><p><a href="review/review.html">Review label identitas dan kematangan</a> | <a href="evaluation_status.json">Status evaluasi akurasi</a></p><p><a href="export/ripeness_consistency.json">Periksa konflik prediksi kematangan</a>. Konflik harus ditinjau; tidak menentukan kelas benar secara otomatis.</p><h2>Prediksi sampel video ber-track</h2><pre>'''+html.escape(json.dumps(status['logged_predictions'],indent=2))+'''</pre>
<p>Kotak UNTRACKED CANDIDATE belum mendapat konfirmasi ByteTrack dan tidak diberi track/passport baru. Rinciannya ada di untracked_observations.json pada paket. Jumlah sampel bukan jumlah tandan dan bukan akurasi. UNKNOWN tidak otomatis didaftarkan. Hasil satu sesi belum membuktikan ketahanan lintas sesi. Metode prototipe hybrid dipertahankan; belum memakai embedding YOLO sesuai rancangan TA.</p>'''
        (out/'laporan.html').write_text(report,encoding='utf-8')
        with zipfile.ZipFile(out/'paket_lokal.zip','x',zipfile.ZIP_DEFLATED) as z:
            for p in sorted((out/'export').glob('*.json')): z.write(p,'export/'+p.name)
            z.write(status_path,'run_status.json')
            z.write(out/'evaluation_status.json','evaluation_status.json')
            z.write(out/'video/video_photo_matches.json','video_photo_matches.json')
            if pending_path.exists(): z.write(pending_path,'untracked_observations.json')
            maturity_path=out/'video/ripeness_observations.json'
            if maturity_path.exists(): z.write(maturity_path,'video_ripeness_predictions.json')
        print('[COMPLETE_LOCAL]',out/'laporan.html',flush=True)
        return status
    except Exception as exc:
        status.update(status='FAILED',error=str(exc),elapsed_seconds=time.perf_counter()-started)
        save()
        raise


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--photos',help='Folder foto crop satu tandan per file; nama file = ID default')
    group.add_argument('--reference',help='Pakai passport yang sudah terdaftar tanpa enrollment ulang')
    p.add_argument('--identities',help='JSON pemetaan nama foto ke ID terkonfirmasi pengguna')
    p.add_argument('--video',required=True);p.add_argument('--weights',required=True)
    p.add_argument('--out',required=True,help='Folder BARU untuk satu run')
    p.add_argument('--device',choices=['cpu','cuda'])
    p.add_argument('--feature-preprocessing',choices=['legacy_resize224','resnet_default'],default='legacy_resize224')
    p.add_argument('--feature-roi-source',choices=['tracker','detector'],default='tracker')
    p.add_argument('--hud-layout',choices=['overlay','sidebar'],default='overlay')
    p.add_argument('--ripeness-weights',help='Opsional: bobot detektor tiga kelas kematangan')
    p.add_argument('--tracker',default='bytetrack.yaml')
    p.add_argument('--cpu-threads',type=int,help='Opsional: jumlah threads CPU')
    return p

if __name__=='__main__':
    execute(parser().parse_args())
