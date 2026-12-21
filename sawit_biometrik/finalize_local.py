"""Finalize a locally reviewed development run; does not certify field accuracy."""
import argparse
from collections import Counter
import html
import json
from pathlib import Path
import shutil
import zipfile
import numpy as np
from evaluate_reviewed import assess,digest
from photo_reference import load_photo_reference
from fingerprint import FEATURE_SCHEMA_VERSION
from export_rafael import export


def assess_pending(source, reference, label_file, threshold):
    observations=json.loads(Path(source).read_text(encoding='utf-8'))
    labels=json.loads(Path(label_file).read_text(encoding='utf-8'))
    if labels.get('source_untracked_sha256')!=digest(source):
        raise ValueError('Label pending bukan untuk sumber ini')
    ids,gallery=load_photo_reference(reference)
    expected_schema=json.loads(Path(reference).read_text())["feature_schema_version"]
    if any(o.get("feature_schema_version",FEATURE_SCHEMA_VERSION)!=expected_schema for o in observations):
        raise ValueError("Skema pending fingerprint berbeda dari referensi")
    rows=labels.get('samples',[])
    keyed={(r['frame'],r['detection_index']):r for r in rows}
    expected={(r['frame'],r['detection_index']) for r in observations}
    if len(keyed)!=len(rows) or len(expected)!=len(observations) or set(keyed)!=expected:
        raise ValueError('Label pending tidak lengkap atau duplikat')
    counts=Counter();details=[]
    for obs in observations:
        row=keyed[(obs['frame'],obs['detection_index'])]
        if row.get('reviewed') is not True or not row.get('reviewer') or row.get('object_type') not in ('tbs','non_tbs'):
            raise ValueError('Observasi pending belum ditinjau')
        actual=row.get('true_id')
        if row['object_type']=='tbs' and (not isinstance(actual,str) or not actual.strip()):
            raise ValueError('Identitas fisik belum diisi')
        if obs.get('track_id') is not None or obs.get('verified') is not False:
            raise ValueError('Pending tidak boleh dianggap track terverifikasi')
        vec=np.asarray(obs['match_vector'],dtype=float)
        if vec.shape!=(515,) or not np.isfinite(vec).all() or np.linalg.norm(vec)==0:
            raise ValueError('Vektor pending tidak valid')
        scores=gallery@vec;best=int(np.argmax(scores));score=float(np.clip(scores[best],-1,1))
        candidate=ids[best] if score>=threshold else None
        if candidate!=obs['candidate_local_id'] or not np.isclose(score,obs['similarity_score'],atol=1e-6):
            raise ValueError('Prediksi pending tidak cocok dengan referensi/threshold')
        if row['object_type']=='non_tbs':outcome='non_tbs_rejected' if candidate is None else 'non_tbs_false_accept'
        elif actual not in ids:outcome='unknown_tbs_rejected' if candidate is None else 'unknown_tbs_false_accept'
        else:outcome='known_rejected' if candidate is None else ('correct_match' if candidate==actual else 'wrong_identity')
        counts[outcome]+=1
        details.append({'frame':obs['frame'],'detection_index':obs['detection_index'],
            'actual':actual if row['object_type']=='tbs' else 'NON_TBS','predicted':candidate,
            'score':score,'outcome':outcome,'temporal_track_confirmed':False})
    return {'outcomes':dict(counts),'details':details,'sample_count':len(details)}


def finalize(run, tracked_labels, pending_labels, output):
    run=Path(run);output=Path(output)
    if output.exists():raise FileExistsError(output)
    reference=run/'photo_reference.json'
    threshold=json.loads((run/'video/video_photo_matches.json').read_text())['match_threshold']
    tracked=assess(run/'video/fingerprints.npz',reference,tracked_labels,threshold)
    if tracked['status']!='REVIEWED_DEVELOPMENT_ONLY':raise ValueError('Label tracked belum selesai')
    pending=assess_pending(run/'video/untracked_observations.json',reference,pending_labels,threshold)
    counts=Counter(tracked['metrics']['outcomes']);counts.update(pending['outcomes'])
    known=sum(counts[k] for k in ['correct_match','wrong_identity','known_rejected'])
    grades=tracked['metrics']['grading']
    result={'status':'LOCAL_HANDOFF_WITH_LIMITATIONS','threshold':threshold,
        'reviewed_identity_samples':tracked['samples']+pending['sample_count'],
        'tracked_samples':tracked['samples'],'pending_track_samples':pending['sample_count'],
        'identity_outcomes':dict(counts),'known_tbs_samples':known,
        'correct_accepted_known_rate':counts['correct_match']/known if known else None,
        'tracked_evaluation':tracked,'pending_evaluation':pending,
        'ripeness_accuracy':grades['accuracy'],
        'independent_field_accuracy_verified':False,'external_integration_tested':False,
        'source_hashes':{'npz':digest(run/'video/fingerprints.npz'),'reference':digest(reference),
            'pending':digest(run/'video/untracked_observations.json'),
            'tracked_labels':digest(tracked_labels),'pending_labels':digest(pending_labels)},
        'limitations':['Same capture session; correlated samples, not independent bunch trials.',
            'One reviewed positive pending observation of TBS_002 does not establish stable tracking.',
            'User identity review is not verification of maturity.',
            'Missed/unlogged detections are not counted in sample accuracy.',
            'No reviewed unregistered TBS probes; open-set generalization not established.',
            'GPS/canopy and peer connections still unavailable/deferred.']}
    output.mkdir(parents=True)
    export(run,output/'export')
    shutil.copy2(tracked_labels,output/'tracked_labels.json')
    shutil.copy2(pending_labels,output/'pending_labels.json')
    shutil.copy2(run/'video/untracked_observations.json',output/'untracked_observations.json')
    (output/'evaluation_summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    rows=''.join('<tr><td>'+html.escape(k)+'</td><td>'+str(v)+'</td></tr>' for k,v in counts.items())
    body='''<!doctype html><meta charset="utf-8"><title>Handoff lokal passport digital</title><style>body{font:18px Arial;max-width:1000px;margin:32px auto;padding:16px;line-height:1.5}td,th{padding:12px;border:1px solid #aaa}table{border-collapse:collapse}aside{background:#fff0d0;padding:14px}</style><h1>Passport digital TBS: hasil review lokal</h1><p>Sampel pada run ini telah diberi label identitas oleh pengguna. Jumlah observasi ber-track dan tanpa track dicatat terpisah dalam JSON evaluasi. Angka dan jumlah berikut dihitung ulang dari data dan label, bukan diisi sebagai target.</p><table><tr><th>Hasil identitas</th><th>Sampel</th></tr>'''+rows+'''</table><p>Tingkat sampel tandan terdaftar yang diterima benar: '''+(f"{result['correct_accepted_known_rate']*100:.2f}% ({counts['correct_match']}/{known})" if known else "Tidak tersedia: tidak ada sampel tandan terdaftar")+'''.</p><aside>Ini hasil pengembangan satu sesi, bukan akurasi end-to-end atau verifikasi lapangan. Kematangan belum memiliki label, cakupan identitas masih terbatas, tracking belum terbukti stabil, serta koneksi Haqi/Rafael belum diuji. Passport/observasi prediksi tetap verified=false; label review disimpan terpisah.</aside><p><a href="export/ripeness_consistency.json">Status konflik prediksi kematangan</a></p><p><a href="evaluation_summary.json">Hasil, hash sumber dan keterbatasan</a> | <a href="paket_handoff.zip">Paket JSON</a></p>'''
    (output/'laporan.html').write_text(body,encoding='utf-8')
    note='''Paket lokal; bukan bukti integrasi eksternal berhasil. Payload usulan ada di export/. Label pengguna dan evaluasi terpisah dari prediksi. Jangan mengubah semua verified menjadi true hanya karena identitas sampel sudah direview: kematangan dan metadata belum terverifikasi. PENDING_TRACK tetap track_id=null. Penerima harus menangani pending metadata, namespace local_id, mapping Bio-UID dan idempotensi. Jangan mengimpor label review sebagai registrasi atau MATCHING. Hasil deskriptif satu sesi, bukan evaluasi final lapangan.\n'''
    (output/'BACA_DULU.txt').write_text(note,encoding='utf-8')
    with zipfile.ZipFile(output/'paket_handoff.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(output.rglob('*')):
            if p.is_file() and p.suffix in ('.json','.html','.txt'):z.write(p,p.relative_to(output))
    with zipfile.ZipFile(output/'paket_handoff.zip') as z:
        if z.testzip() is not None:raise ValueError('Arsip rusak')
    print(result['status'],output/'laporan.html')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',required=True);p.add_argument('--tracked-labels',required=True)
    p.add_argument('--pending-labels',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();finalize(a.run,a.tracked_labels,a.pending_labels,a.out)
