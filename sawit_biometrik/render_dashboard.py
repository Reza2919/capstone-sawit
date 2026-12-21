"""Render a clean H.264 dashboard from saved per-frame observations, without ML."""
import argparse,hashlib,json,subprocess
from pathlib import Path
import cv2
from video_dashboard import SIZE,render

def main():
 cv2.setNumThreads(1)
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--observations',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--layout',choices=['sidebar','overlay'],default='sidebar');a=p.parse_args()
 renderer=render
 if a.layout=='overlay':
  from video_callouts import CalloutRenderer
  renderer=CalloutRenderer()
 if a.output.exists() or a.source.resolve()==a.output.resolve():raise FileExistsError('Use a new output path')
 observations=json.loads(a.observations.read_text())
 if hashlib.sha256(a.source.read_bytes()).hexdigest()!=observations['source_sha256']:raise ValueError('Source video differs from observation evidence')
 if [f['frame'] for f in observations['frames']]!=list(range(len(observations['frames']))):raise ValueError('Missing or unordered display frames')
 from imageio_ffmpeg import get_ffmpeg_exe
 a.output.parent.mkdir(parents=True,exist_ok=True)
 fps=observations['fps'];count=len(observations['frames'])
 command=[get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s',f'{SIZE[0]}x{SIZE[1]}','-r',str(fps),'-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','20','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart',str(a.output)]
 cap=cv2.VideoCapture(str(a.source));process=subprocess.Popen(command,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  for f in observations['frames']:
   ok,image=cap.read()
   if not ok:raise ValueError('Source ended before display evidence')
   canvas=renderer(image,f['entries'],f['frame'],fps,count);process.stdin.write(canvas.tobytes())
  process.stdin.close();error=process.stderr.read().decode(errors='replace');code=process.wait()
  if code:raise RuntimeError(error)
 except BaseException:
  if process.poll() is None:process.terminate();process.wait()
  raise
 finally:cap.release()
 cap=cv2.VideoCapture(str(a.output));decoded=0
 while cap.read()[0]:decoded+=1
 cap.release()
 if decoded!=count:raise ValueError(f'Output incomplete: {decoded}/{count}')
 if a.layout=='overlay':
  a.output.with_suffix('.layout.json').write_text(json.dumps(renderer.audit,indent=2))
  if renderer.audit['card_collisions'] or renderer.audit['clipped_cards']:raise ValueError('Overlapping or clipped cards found')
 print(f'COMPLETE: {decoded} frames, H.264, {SIZE[0]}x{SIZE[1]}, observations unchanged')

if __name__=='__main__':main()
