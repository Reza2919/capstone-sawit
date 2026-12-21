"""Build a self-contained manual bounding-box annotation page for development frames."""
import base64
import json
from pathlib import Path
import cv2

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'audit_dataset/video_annotation'


def main(out=None, frame_ids=None):
    out = Path(out) if out is not None else OUT
    out.mkdir(parents=True, exist_ok=True)
    source = ROOT / 'sawit_biometrik/tbsnew.mp4'
    cap = cv2.VideoCapture(str(source))
    if not cap.isOpened():
        raise RuntimeError('Cannot open video')
    wanted = set(frame_ids) if frame_ids is not None else set(range(0, 2701, 150)) | {240, 810, 2475}
    if not wanted or any(type(f) is not int or f < 0 for f in wanted):
        raise ValueError("Frame IDs must be nonnegative integers")
    items = []
    idx = 0
    fps = cap.get(cv2.CAP_PROP_FPS)
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if idx in wanted:
                ok, encoded = cv2.imencode('.jpg', frame)
                if not ok:
                    raise RuntimeError('JPEG encoding failed')
                items.append(dict(frame=idx, seconds=idx/fps, width=frame.shape[1], height=frame.shape[0],
                                  image='data:image/jpeg;base64,' + base64.b64encode(encoded).decode()))
            idx += 1
    finally:
        cap.release()
    if {a['frame'] for a in items} != wanted:
        raise ValueError('Requested frame not available in source video')
    manifest = dict(source='sawit_biometrik/tbsnew.mp4', frames=[{k:v for k,v in a.items() if k != 'image'} for a in items])
    (out / 'frames.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    template = r'''<!doctype html><html lang="id"><meta charset="utf-8"><title>Anotasi TBS</title>
<style>body{font:17px Arial;max-width:1000px;margin:24px auto;padding:0 16px;color:#172923}button{font:inherit;margin:5px;padding:8px 12px;cursor:pointer}canvas{display:block;width:100%;background:#eee;touch-action:none;border:1px solid #aaa}p{line-height:1.5}#status{font-weight:bold}input{max-width:90%}</style>
<h1>Anotasi tandan sawit</h1><p>Gambar kotak pada <b>semua tandan yang terlihat</b> dengan menyeret mouse. Kotak mengelilingi tandan, bukan daun atau pelepah. Sertakan tandan yang terlihat sebagian. Jangan menebak kelas kematangan. Tekan “Tandai selesai” setelah memeriksa frame, termasuk jika tidak ada tandan. Jika ragu, lewatkan frame.</p>
<p>Frame ini untuk pengembangan, bukan pengujian akhir. Simpan JSON secara berkala. Penyimpanan browser hanya cadangan dan dapat hilang jika halaman dipindah atau data browser dihapus.</p>
<p>Nama pemeriksa: <input id="reviewer" placeholder="Isi nama lu"></p>
<button id="prev">Sebelumnya</button><button id="next">Berikutnya</button><span id="status"></span>
<canvas id="cv"></canvas><button id="undo">Hapus kotak terakhir</button><button id="clear">Hapus semua kotak</button><button id="done">Tandai selesai</button><button id="export">Unduh anotasi JSON</button>
<p>Lanjutkan dari JSON: <input id="import" type="file" accept="application/json"></p><p id="message"></p>
<script>
const frames=__FRAMES__,source='sawit_biometrik/tbsnew.mp4',key='tbs_annotation_v2_tbsnew_'+frames.map(f=>f.frame).join('_');
let index=0,start=null,img=new Image(),ready=false;
let labels=Object.fromEntries(frames.map(f=>[f.frame,{frame:f.frame,reviewed:false,boxes:[]}]));
const cv=document.getElementById('cv'),ctx=cv.getContext('2d'),msg=document.getElementById('message');
function save(){try{localStorage.setItem(key,JSON.stringify(labels))}catch(e){msg.textContent='Cadangan browser gagal. Unduh JSON untuk menyimpan pekerjaan.'}}
function current(){return labels[frames[index].frame]}
function draw(){if(!ready)return;ctx.drawImage(img,0,0);ctx.strokeStyle='#00ff45';ctx.lineWidth=3;current().boxes.forEach(b=>ctx.strokeRect(b[0]*cv.width,b[1]*cv.height,(b[2]-b[0])*cv.width,(b[3]-b[1])*cv.height));document.getElementById('status').textContent=` ${index+1}/${frames.length}, frame ${frames[index].frame}, ${current().boxes.length} kotak, ${current().reviewed?'selesai':'belum selesai'}. Total selesai: ${Object.values(labels).filter(x=>x.reviewed).length}`}
function load(){ready=false;start=null;const f=frames[index];cv.width=f.width;cv.height=f.height;img.onload=()=>{ready=true;draw()};img.src=f.image}
function point(e){const r=cv.getBoundingClientRect();return [Math.max(0,Math.min(1,(e.clientX-r.left)/r.width)),Math.max(0,Math.min(1,(e.clientY-r.top)/r.height))]}
cv.onpointerdown=e=>{if(!ready)return;start=point(e);cv.setPointerCapture(e.pointerId)};
cv.onpointermove=e=>{if(!start)return;draw();let p=point(e);ctx.strokeStyle='yellow';ctx.strokeRect(start[0]*cv.width,start[1]*cv.height,(p[0]-start[0])*cv.width,(p[1]-start[1])*cv.height)};
cv.onpointerup=e=>{if(!start)return;let p=point(e),b=[Math.min(start[0],p[0]),Math.min(start[1],p[1]),Math.max(start[0],p[0]),Math.max(start[1],p[1])];start=null;if((b[2]-b[0])*cv.width>=5&&(b[3]-b[1])*cv.height>=5){current().boxes.push(b);current().reviewed=false;save()}draw()};
cv.onpointercancel=()=>{start=null;draw()};
document.getElementById('prev').onclick=()=>{index=Math.max(0,index-1);load()};document.getElementById('next').onclick=()=>{index=Math.min(frames.length-1,index+1);load()};
document.getElementById('undo').onclick=()=>{current().boxes.pop();current().reviewed=false;save();draw()};
document.getElementById('clear').onclick=()=>{current().boxes=[];current().reviewed=false;save();draw()};
document.getElementById('done').onclick=()=>{const name=document.getElementById('reviewer').value.trim();if(!name){msg.textContent='Isi nama pemeriksa dulu.';return}current().reviewer=name;current().reviewed=true;save();draw()};
function checked(data){if(data.source!==source||!Array.isArray(data.annotations))throw Error('Sumber JSON tidak sesuai');const next={};for(const f of frames){const a=data.annotations.find(a=>a.frame===f.frame);if(!a||typeof a.reviewed!=='boolean'||!Array.isArray(a.boxes))throw Error('Frame tidak lengkap');for(const b of a.boxes){if(!Array.isArray(b)||b.length!==4||!b.every(v=>Number.isFinite(v)&&v>=0&&v<=1)||b[2]<=b[0]||b[3]<=b[1])throw Error('Kotak tidak valid')}next[f.frame]={frame:f.frame,reviewed:a.reviewed,boxes:a.boxes,reviewer:a.reviewer||null}}return next}
document.getElementById('export').onclick=()=>{const data={schema_version:1,source,coordinate_format:'normalized_xyxy',purpose:'development_detection_only',reviewer:document.getElementById('reviewer').value.trim()||null,annotations:Object.values(labels)};let url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));let a=document.createElement('a');a.href=url;a.download='annotations_tbsnew_'+frames.length+'frames.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
document.getElementById('import').onchange=async e=>{try{labels=checked(JSON.parse(await e.target.files[0].text()));save();load();msg.textContent='Anotasi berhasil dimuat.'}catch(err){msg.textContent=err.message}};
try{const cached=JSON.parse(localStorage.getItem(key));if(cached)labels=checked({source,annotations:Object.values(cached)})}catch(e){}
load();
</script></html>'''
    (out / 'annotate.html').write_text(template.replace('__FRAMES__', json.dumps(items)), encoding='utf-8')
    print(f'Created {len(items)} clean frames in {out / "annotate.html"}')


if __name__ == '__main__':
    main()
