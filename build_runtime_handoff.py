"""Build a self-contained runtime directory; exclude training/datasets/environments."""
import json,hashlib,shutil,sys
from pathlib import Path
from importlib.metadata import version
import cv2,torch
root=Path(__file__).resolve().parent;base=root/'sawit_biometrik';out=base/'output_handoff_runtime_20261206'/'TBS_MODULE'
out.mkdir(parents=True,exist_ok=False);(out/'module').mkdir();(out/'assets/torch/hub/checkpoints').mkdir(parents=True);(out/'examples/cropped_photos').mkdir(parents=True)
modules=['handoff.py','config.py','fingerprint.py','geometry.py','hud.py','registry.py','photo_reference.py','photos.py','retained_tracking.py','ripeness.py','video_callouts.py','video_dashboard.py','main.py','enroll_photos.py','export_rafael.py','integration_smoke.py','render_dashboard.py']
for name in modules:shutil.copy2(base/name,out/'module'/name)
(out/'run_module.py').write_text('''from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'module'))
from handoff import main
if __name__=='__main__':
    raise SystemExit(main())
''',encoding='utf-8')
asset_sources={'assets/detector.pt':base/'output_accumulation_trial_20261204/training/weights/best.pt','assets/ripeness.pt':base/'best.pt','assets/torch/hub/checkpoints/resnet18-f37072fd.pth':Path(torch.hub.get_dir())/'checkpoints/resnet18-f37072fd.pth','assets/bytetrack_candidate.yaml':base/'trackers/bytetrack_candidate.yaml'}
for name,source in asset_sources.items():shutil.copy2(source,out/name)
reference_path=base/'output_candidate_ripeness_20261205/photo_reference.json';reference=json.loads(reference_path.read_text())
reference['config']={k:reference['config'][k] for k in ['ar_scale','d_scale','glcm_scale','hand_weight','inset','core_margin','feature_preprocessing']}
reference['handoff_provenance']=dict(original_reference_sha256=hashlib.sha256(reference_path.read_bytes()).hexdigest(),note='Only machine-specific configuration paths removed; vectors and local IDs unchanged. Demo reference, not production Bio-UID.')
(out/'assets/demo_reference_v2.json').write_text(json.dumps(reference,indent=2),encoding='utf-8')
for name in ['TBS1.jpeg','TBS2.jpeg']:shutil.copy2(base/'foto_pendaftaran'/name,out/'examples/cropped_photos'/name)
(out/'examples/identities.json').write_text(json.dumps({'TBS1.jpeg':'TBS_001','TBS2.jpeg':'TBS_002'},indent=2),encoding='utf-8')
cap=cv2.VideoCapture(str(base/'tbsnew.mp4'));cap.set(cv2.CAP_PROP_POS_FRAMES,2368);writer=cv2.VideoWriter(str(out/'examples/short_video.mp4'),cv2.VideoWriter_fourcc(*'mp4v'),30.001,(832,464));assert writer.isOpened()
for _ in range(25):
 ok,image=cap.read();assert ok;writer.write(image)
cap.release();writer.release()
shutil.copy2(root/'scripts/handoff_requirements.txt',out/'requirements.txt')
runtime={name:version(name).split('+')[0] for name in ['torch','torchvision','ultralytics','opencv-python','numpy','scipy','scikit-image','pillow','lap','imageio-ffmpeg']}
manifest=dict(bundle_format=1,feature_schema_version='tbs-resnet18-hybrid-v2-default-transform',python_tested='3.11',runtime_packages=runtime,assets={str(p.relative_to(out)).replace('\\','/'):dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size) for p in (out/'assets').rglob('*') if p.is_file()})
(out/'asset_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
(out/'setup_cpu.py').write_text('''from pathlib import Path
import os,subprocess,sys
root=Path(__file__).resolve().parent
if sys.version_info[:2]!=(3,11):raise SystemExit('Use Python 3.11 for the tested setup.')
env=root/'.venv'
if env.exists():raise SystemExit('Environment already exists; refusing to overwrite it.')
subprocess.run([sys.executable,'-m','venv',str(env)],check=True)
python=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
subprocess.run([str(python),'-m','pip','install','torch==2.6.0','torchvision==0.21.0','--index-url','https://download.pytorch.org/whl/cpu'],check=True)
subprocess.run([str(python),'-m','pip','install','-r',str(root/'requirements.txt')],check=True)
subprocess.run([str(python),str(root/'run_module.py'),'--mode','check'],check=True)
''',encoding='utf-8')
contract=dict(interface='local CLI subprocess; HTTP endpoints/auth/storage remain owned by Haqi/Rafael',stdout='one JSON result; inspect exit code; execution logs are separate',success_exit_code=0,failure_exit_code=2,modes={'check':'asset hashes and installed package presence','register':'confirmed single-bunch crops with explicit filename-to-local-ID mapping; optional existing reference adds new IDs without overwrite','match':'photo/folder/video; explicitly selected v2 reference is required; UNKNOWN does not register'},result_files={'reference':'photo_reference.json','registration':'export/registration.json','matching':'export/matching.json','unknown':'export/unknown_pending.json','manifest':'export/manifest.json'},feature_dimensions=515,feature_schema_version=manifest['feature_schema_version'],verified=False,spatial_metadata='null until supplied by responsible team member',bio_uid_policy='Final Bio-UID is owned by Rafael; local IDs are not UUIDs')
(out/'contract.json').write_text(json.dumps(contract,indent=2),encoding='utf-8')
print('Runtime directory built:',out)
print('Bundled asset bytes:',sum(x['bytes'] for x in manifest['assets'].values()))
