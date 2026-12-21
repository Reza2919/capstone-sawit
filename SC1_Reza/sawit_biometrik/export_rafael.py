"""Export local passport data to Rafael's proposed JSON shape; no network writes."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import numpy as np
from photo_reference import validate_log_schema


def export(root, out):
    root, out = Path(root), Path(out)
    if out.exists():
        raise FileExistsError(f'Output exists: {out}')
    reference = json.loads((root / 'photo_reference.json').read_text(encoding='utf-8'))
    matches = json.loads((root / 'video/video_photo_matches.json').read_text(encoding='utf-8'))
    validate_log_schema(root / "video/fingerprints.npz", root / "photo_reference.json")
    registrations, known = [], set()
    def vector(value):
        v = np.asarray(value, dtype=float)
        if v.shape != (515,) or not np.isfinite(v).all():
            raise ValueError('Expected finite 515-dimensional fingerprint')
        return v.tolist()
    def ripeness(value):
        return value if value in {'MENTAH', 'MATANG', 'OVERRIPE'} else None
    def record(mode, uid, fp, media, grade, candidate, score):
        return dict(mode=mode, local_id=uid,
            gps=dict(latitude=None, longitude=None), canopy_position=None,
            fingerprint=fp, source_media=media, ripeness=ripeness(grade),
            match_info=dict(candidate_id=candidate, similarity_score=score, verified=False))
    for image in reference['images']:
        for obs in image['observations']:
            uid = obs['bio_uid']
            if uid in known:
                raise ValueError('This export expects one registration per local ID')
            known.add(uid)
            registrations.append(record('REGISTRATION', uid, vector(obs['match_vector']),
                                        image['source'], obs.get('grade'), None, None))
    ripeness_details = [{"local_id": o["bio_uid"], **o.get("ripeness_info", {"verified": False, "source": "unavailable"})}
                        for image in reference["images"] for o in image["observations"]]
    accepted, unknown, provenance = [], [], []
    video_grades = {uid: Counter() for uid in known}
    accepted_counts = Counter()
    media = matches['video_source']
    with np.load(root / 'video/fingerprints.npz', allow_pickle=False) as d:
        length = len(d['frame'])
        if any(len(d[k]) != length for k in ['track_id','passport','score','vec','grade']):
            raise ValueError('Inconsistent log lengths')
        for i in range(length):
            uid = str(d['passport'][i])
            score = float(d['score'][i])
            if not np.isfinite(score) or not -1.00001 <= score <= 1.00001:
                raise ValueError('Invalid cosine')
            is_unknown = uid == 'UNKNOWN'
            if not is_unknown and uid not in known:
                raise ValueError(f'Unregistered ID {uid}')
            if not is_unknown and score < matches['match_threshold']:
                raise ValueError('Accepted candidate below threshold')
            payload = record('MATCHING', None if is_unknown else uid, vector(d['vec'][i]),
                             media, str(d['grade'][i]), None if is_unknown else uid, score)
            if not is_unknown:
                accepted_counts[uid] += 1
                grade = ripeness(str(d['grade'][i]))
                if grade is not None: video_grades[uid][grade] += 1
            target = unknown if is_unknown else accepted
            filename = 'unknown_pending.json' if is_unknown else 'matching.json'
            event = f"{media}:track:{int(d['track_id'][i])}:frame:{int(d['frame'][i])}"
            provenance.append(dict(file=filename,index=len(target),track_id=int(d['track_id'][i]),
                frame=int(d['frame'][i]),observation_key=event,status='BELUM_TERVERIFIKASI'))
            target.append(payload)
    consistency = []
    for registration in registrations:
        uid = registration['local_id']
        photo_grade = registration['ripeness']
        grades = video_grades[uid]
        values = set(grades)
        if photo_grade is not None: values.add(photo_grade)
        status = ('REVIEW_REQUIRED_CONFLICT' if len(values) > 1 else
                  'VIDEO_RIPENESS_UNAVAILABLE' if not grades and accepted_counts[uid] else
                  'INSUFFICIENT_VIDEO_OBSERVATIONS' if not grades else
                  'UNVERIFIED_NO_OBSERVED_CONFLICT')
        consistency.append({'local_id': uid, 'registration_prediction': photo_grade,
            'accepted_video_prediction_counts': dict(grades), 'status': status,
            'verified': False,
            'note': 'Prediction disagreement only; not physical maturity change or ground truth.'})
    manifest = dict(schema='rafael-proposal-local-export-v1',
        feature_schema_version=reference['feature_schema_version'],
        ripeness_consistency_file='ripeness_consistency.json', fingerprint_dimensions=515,
        counts=dict(registration=len(registrations),matching=len(accepted),unknown=len(unknown)),
        missing_fields=['gps.latitude','gps.longitude','canopy_position'],
        registration_status='PENDING_SPATIAL_METADATA',
        ripeness_note='Grades are unverified model predictions or null when unavailable; see ripeness_predictions.json.',
        matching_note='Per sampled frame, not per-track averaged matching. No new identities for MATCHING.',
        score_note='Cosine similarity, not probability; UNKNOWN score is rejected best similarity.',
        collection_note='Capture-session independence is not inferred automatically; verify provenance before accuracy evaluation.',
        feature_config=reference.get('config'),observations=provenance,
        source_hashes={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in
            ['photo_reference.json','video/fingerprints.npz','video/video_photo_matches.json']})
    out.mkdir(parents=True)
    for name, data in [('registration.json',registrations),('matching.json',accepted),
                       ('unknown_pending.json',unknown),('manifest.json',manifest),('ripeness_predictions.json',ripeness_details),('ripeness_consistency.json',consistency)]:
        text=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)
        (out/name).write_text(text,encoding='utf-8')
        assert json.loads((out/name).read_text(encoding='utf-8')) == data
    print(json.dumps(manifest['counts']))

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run-dir',required=True)
    p.add_argument('--out-dir',required=True)
    a=p.parse_args()
    export(a.run_dir,a.out_dir)
