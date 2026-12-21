"""Local integration smoke test. Not Rafael's production importer."""
from contextlib import closing
import argparse
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import uuid


def ingest(package, database, namespace):
    package = Path(package)
    registrations = json.loads((package/'registration.json').read_text())
    matching = json.loads((package/'matching.json').read_text())
    manifest = json.loads((package/'manifest.json').read_text())
    feature_schema=manifest.get('feature_schema_version')
    if not isinstance(feature_schema,str) or not feature_schema.strip():
        raise ValueError('Feature schema missing from manifest')
    provenance = {r['index']:r for r in manifest['observations'] if r['file']=='matching.json'}
    for r in registrations+matching:
        v=r['fingerprint']
        if len(v)!=515 or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in v):
            raise ValueError('Invalid fingerprint')
        if r['match_info']['verified'] is not False:
            raise ValueError('This development importer accepts unverified predictions only')
    if len({r['local_id'] for r in registrations}) != len(registrations):
        raise ValueError('Duplicate registration IDs')
    if len(provenance)!=len(matching):
        raise ValueError('Missing observation provenance')
    database=Path(database); database.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(database)) as db:
        db.execute('CREATE TABLE IF NOT EXISTS passports (namespace TEXT, local_id TEXT, bio_uid TEXT, status TEXT, payload TEXT, PRIMARY KEY(namespace,local_id))')
        db.execute('CREATE TABLE IF NOT EXISTS observations (event_id TEXT PRIMARY KEY, namespace TEXT, local_id TEXT, status TEXT, payload TEXT)')
        db.execute('CREATE TABLE IF NOT EXISTS namespace_schemas (namespace TEXT PRIMARY KEY, feature_schema TEXT NOT NULL)')
        with db:
            existing=db.execute('SELECT feature_schema FROM namespace_schemas WHERE namespace=?',(namespace,)).fetchone()
            if existing and existing[0]!=feature_schema:
                raise ValueError('Feature schema differs in this namespace; do not mix v1/v2')
            if not existing and db.execute('SELECT 1 FROM passports WHERE namespace=?',(namespace,)).fetchone():
                raise ValueError('Existing namespace has no schema binding; explicit migration required')
            db.execute('INSERT OR IGNORE INTO namespace_schemas VALUES (?,?)',(namespace,feature_schema))
            for r in registrations:
                if r['mode']!='REGISTRATION' or not r['local_id']:
                    raise ValueError('Invalid registration')
                gps=r['gps']; complete=all(gps.get(k) is not None for k in ['latitude','longitude']) and bool(r.get('canopy_position'))
                if complete and not (-90<=gps['latitude']<=90 and -180<=gps['longitude']<=180):
                    raise ValueError('Invalid coordinates')
                old=db.execute('SELECT bio_uid FROM passports WHERE namespace=? AND local_id=?',(namespace,r['local_id'])).fetchone()
                # Demo namespace only. Production UUID policy belongs to Rafael.
                uid=(old[0] if old else None) or (str(uuid.uuid5(uuid.NAMESPACE_URL,namespace+':'+r['local_id'])) if complete else None)
                db.execute('INSERT INTO passports VALUES (?,?,?,?,?) ON CONFLICT(namespace,local_id) DO UPDATE SET bio_uid=excluded.bio_uid,status=excluded.status,payload=excluded.payload',
                    (namespace,r['local_id'],uid,'READY_DEMO' if uid else 'PENDING_METADATA',json.dumps(r)))
            for i,r in enumerate(matching):
                if r['mode']!='MATCHING' or r['local_id']!=r['match_info']['candidate_id']:
                    raise ValueError('Invalid matching identity')
                if not db.execute('SELECT 1 FROM passports WHERE namespace=? AND local_id=?',(namespace,r['local_id'])).fetchone():
                    raise ValueError('Unknown mapping; no automatic registration')
                score=r['match_info']['similarity_score']
                if not isinstance(score,(int,float)) or not math.isfinite(score) or not -1<=score<=1:
                    raise ValueError('Invalid similarity')
                source_hash=manifest.get('observation_source_hash') or manifest['source_hashes'].get('video/fingerprints.npz') or manifest['source_hashes'].get('photo_observations.json')
                if not source_hash:raise ValueError('Missing observation source hash')
                event=namespace+':'+source_hash+':'+provenance[i]['observation_key']
                key=hashlib.sha256(event.encode()).hexdigest()
                db.execute('INSERT OR IGNORE INTO observations VALUES (?,?,?,?,?)',(key,namespace,r['local_id'],'BELUM_TERVERIFIKASI',json.dumps(r)))
        counts={name:db.execute('SELECT COUNT(*) FROM '+name).fetchone()[0] for name in ['passports','observations']}
        counts['pending']=db.execute("SELECT COUNT(*) FROM passports WHERE bio_uid IS NULL").fetchone()[0]
        return counts


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package',required=True)
    p.add_argument('--database',required=True)
    p.add_argument('--namespace',required=True)
    a=p.parse_args()
    print(json.dumps(ingest(a.package,a.database,a.namespace)))
