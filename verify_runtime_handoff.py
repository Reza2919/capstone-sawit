"""Exercise the portable bundle on a fresh CPU environment, outside project cwd."""
import json,os,hashlib,shutil,subprocess,sys
from pathlib import Path
import cv2,numpy as np
root=Path(__file__).resolve().parent;base=root/'sawit_biometrik';release=base/'output_handoff_runtime_20261206';source=release/'TBS_MODULE'
test=release/'portable check location v2';test.mkdir(exist_ok=False);bundle=test/'TBS_MODULE';shutil.copytree(source,bundle)
python=root/'.venv-handoff-check/Scripts/python.exe'
guard=test/'offline_guard';guard.mkdir()
(guard/'sitecustomize.py').write_text('''import socket,os
from pathlib import Path
with (Path(__file__).parent/'loaded.log').open('a') as f:f.write(str(os.getpid())+'\\n')
def blocked(*args,**kwargs):raise OSError('Network disabled for portable module test')
socket.create_connection=blocked
socket.socket.connect=blocked
socket.getaddrinfo=blocked
''',encoding='utf-8')
env=os.environ.copy();env['PYTHONPATH']=str(guard);env['TORCH_HOME']=str(test/'empty_torch_cache');env['YOLO_AUTOINSTALL']='false'
results=[]
def call(name,args,success=True):
 command=[str(python),str(bundle/'run_module.py')]+args
 r=subprocess.run(command,cwd=test,env=env,capture_output=True,text=True,encoding='utf-8',timeout=300)
 try:data=json.loads(r.stdout)
 except Exception:raise AssertionError((name,r.returncode,r.stdout[-2000:],r.stderr[-1000:]))
 assert (r.returncode==0)==success,(name,r.returncode,data,r.stderr[-1000:])
 assert (data['status']!='FAILED')==success,(name,data)
 results.append(dict(name=name,exit_code=r.returncode,result=data));print(name,data['status'],flush=True)
 (release/'portable_test_partial.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
 return data
jobs=test/'jobs';photos=bundle/'examples/cropped_photos';ids=bundle/'examples/identities.json'
call('asset_and_dependency_check',['--mode','check'])
register=call('register_two_cropped_bunches',['--mode','register','--input',str(photos),'--identities',str(ids),'--single-bunch-crops','--output',str(jobs/'register')])
reference=jobs/'register/photo_reference.json';reference_digest=hashlib.sha256(reference.read_bytes()).hexdigest()
query=test/'query.png'; capture=cv2.VideoCapture(str(bundle/'examples/short_video.mp4'));capture.read();capture.read();ok,frame=capture.read();capture.release();assert ok;cv2.imwrite(str(query),frame)
photo=call('photo_query',['--mode','match','--input',str(query),'--reference',str(reference),'--output',str(jobs/'photo')])
assert photo['registration_performed'] is False
observations=json.loads((jobs/'photo/photo_observations.json').read_text());rows=[o for image in observations['images'] for o in image['observations']]
assert rows and all('ripeness_info' in o and o['identity_verified'] is False and o['ripeness_verified'] is False for o in rows)
video=call('short_video_query',['--mode','match','--input',str(bundle/'examples/short_video.mp4'),'--reference',str(reference),'--output',str(jobs/'video')])
cap=cv2.VideoCapture(str(jobs/'video/video/result_h264.mp4'));decoded=0
while cap.read()[0]:decoded+=1
cap.release();assert decoded==25,decoded
blank=test/'blank.png';cv2.imwrite(str(blank),np.zeros((480,640,3),np.uint8))
empty=call('no_detection_is_not_failure',['--mode','match','--input',str(blank),'--reference',str(reference),'--output',str(jobs/'empty')])
assert empty['registration_performed'] is False and empty['counts']['matching']==0
invalid=test/'invalid.jpg';invalid.write_text('not an image')
call('corrupt_photo_fails_cleanly',['--mode','match','--input',str(invalid),'--reference',str(reference),'--output',str(jobs/'corrupt')],False)
call('duplicate_registration_rejected',['--mode','register','--input',str(photos),'--identities',str(ids),'--single-bunch-crops','--reference',str(reference),'--output',str(jobs/'duplicate')],False)
assert hashlib.sha256(reference.read_bytes()).hexdigest()==reference_digest
old_result=jobs/'photo/result.json';old_digest=hashlib.sha256(old_result.read_bytes()).hexdigest()
call('existing_job_not_overwritten',['--mode','match','--input',str(query),'--reference',str(reference),'--output',str(jobs/'photo')],False)
assert hashlib.sha256(old_result.read_bytes()).hexdigest()==old_digest
wrong=json.loads(reference.read_text());wrong['feature_schema_version']='tbs-resnet18-hybrid-v1';wrongpath=test/'wrong_reference.json';wrongpath.write_text(json.dumps(wrong))
call('v1_v2_mix_rejected',['--mode','match','--input',str(query),'--reference',str(wrongpath),'--output',str(jobs/'wrong_schema')],False)
weights=bundle/'assets/detector.pt';saved=weights.with_suffix('.held');weights.rename(saved)
try:call('missing_model_not_downloaded',['--mode','check'],False)
finally:saved.rename(weights)
db=test/'demo.sqlite';counts=[]
for job in ['register','photo','video','video']:
 r=subprocess.run([str(python),str(bundle/'module/integration_smoke.py'),'--package',str(jobs/job/'export'),'--database',str(db),'--namespace','handoff-test-v2'],cwd=test,env=env,capture_output=True,text=True,check=True,timeout=90)
 counts.append(json.loads(r.stdout))
assert counts[-1]==counts[-2] and all(c['passports']==2 for c in counts)
report=dict(status='PASSED',environment='Fresh Windows Python 3.11 CPU-only torch installation',python=str(python),network_guard='Python socket connect/DNS blocked; models supplied in bundle',guard_processes=len((guard/'loaded.log').read_text().splitlines()),test_location=str(test),cases=results,decoded_video_frames=decoded,photo_ripeness_observations=[o['ripeness_info'] for o in rows],demo_import_counts=counts,reference_unchanged_after_matching=hashlib.sha256(reference.read_bytes()).hexdigest()==reference_digest,scope='Engineering smoke tests on supplied examples, not independent model accuracy or actual Haqi/Rafael services')
(release/'portable_test_results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('ALL PORTABLE TESTS PASSED',flush=True)
