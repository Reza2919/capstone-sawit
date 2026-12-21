"""Local process boundary for the existing module; no HTTP/backend assumptions."""
import argparse
from contextlib import redirect_stdout, redirect_stderr
import hashlib
from importlib.metadata import version, PackageNotFoundError
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


SCHEMA = 'tbs-resnet18-hybrid-v2-default-transform'


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def assets(bundle):
    manifest = json.loads((bundle/'asset_manifest.json').read_text(encoding='utf-8'))
    for name, expected in manifest['assets'].items():
        path = (bundle/name).resolve()
        if bundle not in path.parents or not path.is_file() or digest(path) != expected['sha256']:
            raise ValueError('Missing or changed bundled asset: '+name)
    return manifest


def payload(mode, uid, vector, source, grade, score=None):
    return dict(mode=mode, local_id=uid, gps=dict(latitude=None, longitude=None),
                canopy_position=None, fingerprint=vector, source_media=source,
                ripeness=grade if grade in {'MENTAH','MATANG','OVERRIPE'} else None,
                match_info=dict(candidate_id=uid if mode=='MATCHING' else None,
                                similarity_score=score, verified=False))


def registrations(reference, selected=None):
    result=[]
    for image in reference['images']:
        for observation in image['observations']:
            uid=observation['bio_uid']
            if selected is None or uid in selected:
                result.append(payload('REGISTRATION',uid,observation['match_vector'],
                                      image['source'],observation.get('grade')))
    return result


def write_json(path, data):
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')


def photo_export(job, reference):
    report_path=job/'photo_observations.json'
    report=json.loads(report_path.read_text(encoding='utf-8'))
    accepted=[];unknown=[];provenance=[]
    for image in report['images']:
        for observation in image['observations']:
            uid=observation['candidate_local_id']
            record=payload('MATCHING',uid,observation['match_vector'],image['source'],
                           observation['grade'],observation['match_score'])
            target=accepted if uid else unknown
            name='matching.json' if uid else 'unknown_pending.json'
            provenance.append(dict(file=name,index=len(target),frame=None,track_id=None,
                                   observation_key=observation['observation_id'],
                                   status='BELUM_TERVERIFIKASI'))
            target.append(record)
    folder=job/'export';folder.mkdir()
    rows=registrations(reference)
    for name,data in [('registration.json',rows),('matching.json',accepted),('unknown_pending.json',unknown)]:
        write_json(folder/name,data)
    manifest=dict(schema='rafael-proposal-local-export-v1',feature_schema_version=SCHEMA,
                  fingerprint_dimensions=515,counts=dict(registration=len(rows),matching=len(accepted),unknown=len(unknown)),
                  observations=provenance,observation_source_hash=digest(report_path),
                  source_hashes={'photo_observations.json':digest(report_path),
                                 'photo_reference.json':digest(job/'photo_reference.json')},
                  registration_status='PENDING_SPATIAL_METADATA',
                  missing_fields=['gps.latitude','gps.longitude','canopy_position'],
                  note='Photo detections are observations, not verified identities; UNKNOWN never registers.')
    write_json(folder/'manifest.json',manifest)
    return manifest


def execute(args, bundle, manifest):
    import cv2
    import numpy as np
    import torch
    from ultralytics import YOLO
    from config import Config
    from enroll_photos import enroll
    from main import run
    from photo_reference import load_photo_reference
    from photos import PHOTO_EXTENSIONS
    from export_rafael import export

    source=Path(args.input).resolve()
    if not source.exists():raise FileNotFoundError(source)
    job=Path(args.output).resolve()
    if job.exists():raise FileExistsError('Output job must be a new directory')
    if args.mode=='register' and (not args.single_bunch_crops or not args.identities):
        raise ValueError('Registration requires --single-bunch-crops and --identities; one confirmed bunch per file')
    if args.mode=='match' and not args.reference:
        raise ValueError('Matching requires an explicitly selected --reference gallery')
    reference_path=Path(args.reference).resolve() if args.reference else None
    if reference_path is not None and not reference_path.is_file():raise FileNotFoundError(reference_path)
    is_photo=source.is_dir() or source.suffix.lower() in PHOTO_EXTENSIONS
    if not is_photo and source.suffix.lower() not in {'.mp4','.mov','.avi','.mkv','.m4v'}:
        raise ValueError('Unsupported input media type')
    if args.mode=='register' and not is_photo:raise ValueError('Registration uses confirmed cropped photos, not video')
    cfg=Config(weights=str(bundle/'assets/detector.pt'),ripeness_weights=str(bundle/'assets/ripeness.pt'),
               source=str(source),out_dir=str(job if is_photo else job/'video'),
               out_video=str(job/'video/hasil_render.mp4'),out_json=str(job/'video/registry.json'),
               out_log=str(job/'video/fingerprints.npz'),device=args.device,cpu_threads=4,
               feature_preprocessing='resnet_default',feature_roi_source='detector',
               tracker=str(bundle/'assets/bytetrack_candidate.yaml'),origin_block='BELUM_DIISI',
               retain_untracked=not is_photo,photo_reference=str(job/'photo_reference.json'))
    cfg.validate();torch.set_num_threads(4);cv2.setNumThreads(1)
    if reference_path:load_photo_reference(reference_path,cfg)
    job.mkdir(parents=True)
    os.environ['YOLO_CONFIG_DIR']=str(job/'.runtime')
    if args.mode=='register':
        mapping=json.loads(Path(args.identities).read_text(encoding='utf-8-sig'))
        if not isinstance(mapping,dict) or any(not isinstance(v,str) for v in mapping.values()):
            raise ValueError('Identity mapping must map photo filenames to explicit local ID strings')
        previous=json.loads(reference_path.read_text(encoding='utf-8')) if reference_path else None
        old_ids={o['bio_uid'] for image in previous['images'] for o in image['observations']} if previous else set()
        if old_ids & {v.strip() for v in mapping.values()}:
            raise ValueError('Registration would duplicate an existing local ID; existing reference is unchanged')
        enroll(source,job/'photo_reference.json',cfg,identities=mapping,model=YOLO(cfg.ripeness_weights))
        reference=json.loads((job/'photo_reference.json').read_text(encoding='utf-8'))
        if previous:
            reference['images']=previous['images']+reference['images']
            write_json(job/'photo_reference.json',reference)
        load_photo_reference(job/'photo_reference.json',cfg)
        folder=job/'export';folder.mkdir()
        rows=registrations(reference,{v.strip() for v in mapping.values()})
        write_json(folder/'registration.json',rows)
        write_json(folder/'matching.json',[]);write_json(folder/'unknown_pending.json',[])
        result_manifest=dict(schema='rafael-proposal-local-export-v1',feature_schema_version=SCHEMA,
                             fingerprint_dimensions=515,counts=dict(registration=len(rows),matching=0,unknown=0),
                             observations=[],source_hashes={'photo_reference.json':digest(job/'photo_reference.json')},
                             registration_status='PENDING_SPATIAL_METADATA')
        write_json(folder/'manifest.json',result_manifest)
        kind='registration'
    else:
        shutil.copy2(reference_path,job/'photo_reference.json')
        reference=json.loads((job/'photo_reference.json').read_text(encoding='utf-8'))
        run(cfg)
        if is_photo:
            result_manifest=photo_export(job,reference);kind='photo_matching'
        else:
            export(job,job/'export');kind='video_matching'
            result_manifest=json.loads((job/'export/manifest.json').read_text(encoding='utf-8'))
            command=[sys.executable,str(bundle/'module/render_dashboard.py'),'--source',str(source),
                     '--observations',str(job/'video/display_observations.json'),
                     '--output',str(job/'video/result_h264.mp4'),'--layout','overlay']
            with (job/'render.log').open('w',encoding='utf-8') as log:
                subprocess.run(command,stdout=log,stderr=log,check=True)
    return dict(status='COMPLETE',mode=kind,job_dir=str(job),feature_schema_version=SCHEMA,
                registration_performed=args.mode=='register',
                counts=result_manifest['counts'],identity_verified=False,ripeness_verified=False,
                files=dict(reference='photo_reference.json',manifest='export/manifest.json',
                           registration='export/registration.json',matching='export/matching.json',
                           unknown='export/unknown_pending.json',
                           photo_observations='photo_observations.json' if kind=='photo_matching' else None,
                           video='video/result_h264.mp4' if kind=='video_matching' else None))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=['check','register','match'],required=True)
    parser.add_argument('--input');parser.add_argument('--output');parser.add_argument('--reference')
    parser.add_argument('--identities');parser.add_argument('--single-bunch-crops',action='store_true')
    parser.add_argument('--device',choices=['cpu','cuda'],default='cpu')
    parser.add_argument('--bundle',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args();job=None
    output_was_present=bool(args.output and Path(args.output).exists())
    try:
        bundle=args.bundle.resolve();manifest=assets(bundle)
        os.environ['TORCH_HOME']=str(bundle/'assets/torch')
        os.environ['YOLO_AUTOINSTALL']='false'
        os.environ.setdefault('YOLO_CONFIG_DIR',str(Path(os.environ.get('TEMP','/tmp'))/'tbs-module-config'))
        if args.mode=='check':
            installed={}
            for name in manifest['runtime_packages']:
                installed[name]=version(name)
            result=dict(status='ASSETS_AND_PACKAGES_PRESENT',feature_schema_version=SCHEMA,packages=installed)
        else:
            if not args.input or not args.output:raise ValueError('--input and --output are required')
            # Keep stdout to a single machine-readable result, including during model imports.
            log_dir=Path(args.output).resolve().parent;log_dir.mkdir(parents=True,exist_ok=True)
            log_path=log_dir/(Path(args.output).name+'.execution.log')
            with log_path.open('x',encoding='utf-8') as log,redirect_stdout(log),redirect_stderr(log):
                result=execute(args,bundle,manifest)
            job=Path(args.output).resolve();result['execution_log']=str(log_path)
            write_json(job/'result.json',result)
        print(json.dumps(result,ensure_ascii=False,allow_nan=False))
        return 0
    except Exception as error:
        result=dict(status='FAILED',error_type=type(error).__name__,message=str(error))
        if args.output:
            path=Path(args.output).resolve()
            # Never overwrite an existing job's completed result on a rejected rerun.
            if not output_was_present and path.is_dir() and not (path/'result.json').exists():write_json(path/'result.json',result)
        print(json.dumps(result,ensure_ascii=False))
        return 2
