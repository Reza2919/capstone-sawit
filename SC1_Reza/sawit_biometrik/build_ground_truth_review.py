"""Buat lembar review offline tanpa mengarang label identitas/kematangan."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import shutil
import cv2
import numpy as np


def build(rendered, npz, reference, output, photos_root=None):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    with np.load(npz,allow_pickle=False) as d:
        samples=[{'sample_key':f'{int(f)}:{int(t)}','frame':int(f),'track_id':int(t),
            'object_type':None,'true_id':None,'true_grade':None,'reviewer':'',
            'grade_reviewer':'','reviewed':False} for f,t in zip(d['frame'],d['track_id'])]
    document={'schema_version':1,'source_npz_sha256':hashlib.sha256(Path(npz).read_bytes()).hexdigest(),
        'reference_sha256':hashlib.sha256(Path(reference).read_bytes()).hexdigest(),
        'scope':'development_same_capture_session','samples':samples}
    (output/'labels_template.json').write_text(json.dumps(document,indent=2),encoding='utf-8')
    cap=cv2.VideoCapture(str(rendered));fps=cap.get(cv2.CAP_PROP_FPS);frames={}
    try:
        for frame in sorted({s['frame'] for s in samples}):
            cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,image=cap.read()
            if not ok:raise ValueError(f'Frame tidak terbaca: {frame}')
            name=f'frame_{frame}.jpg';cv2.imwrite(str(output/name),image);frames[frame]=name
    finally:cap.release()
    ref=json.loads(Path(reference).read_text(encoding='utf-8'));gallery=[]
    for i,image in enumerate(ref['images']):
        ids=[o['bio_uid'] for o in image['observations'] if o.get('bio_uid')]
        if photos_root:
            src=Path(photos_root)/image['source']
            if src.is_file():
                name=f'reference_{i}{src.suffix}';shutil.copy2(src,output/name)
                gallery.append('<figure><img width="240" src="'+name+'"><figcaption>'+html.escape(', '.join(ids))+'</figcaption></figure>')
    cards=[]
    for i,s in enumerate(samples):
        cards.append(f'''<section data-index="{i}"><h3>Frame {s['frame']} ({s['frame']/fps:.2f}s), track {s['track_id']}</h3>
<img loading="lazy" width="640" src="{frames[s['frame']]}"><div>
<label>Objek <select data-field="object_type"><option value="">Belum diperiksa</option><option value="tbs">Tandan buah sawit</option><option value="non_tbs">Bukan TBS (misalnya daun)</option><option value="uncertain">Tidak yakin</option></select></label>
<label>ID fisik <input data-field="true_id" placeholder="TBS_001 / TBS_002 / ID tandan lain"></label>
<label>Kematangan sebenarnya <select data-field="true_grade"><option value="">Belum tersedia</option><option>MENTAH</option><option>MATANG</option><option>OVERRIPE</option></select></label>
<label>Pemeriksa kematangan <input data-field="grade_reviewer"></label>
<label><input type="checkbox" data-field="reviewed"> Identitas objek pada sampel ini telah saya periksa</label></div></section>''')
    payload=json.dumps(document).replace('<','\\u003c')
    js='''const data=JSON.parse(document.getElementById('data').textContent);
const storageKey='review-'+data.source_npz_sha256+'-'+data.reference_sha256;
const fields=['object_type','true_id','true_grade','grade_reviewer','reviewed'];
function readForm(){data.samples.forEach((row,i)=>{const section=document.querySelector('section[data-index="'+i+'"]');fields.forEach(k=>{const el=section.querySelector('[data-field="'+k+'"]');row[k]=el.type==='checkbox'?el.checked:(el.value.trim()||null);});row.reviewer=document.getElementById('reviewer').value.trim();});return data;}
function restore(saved){if(saved.source_npz_sha256!==data.source_npz_sha256||saved.reference_sha256!==data.reference_sha256||saved.samples.length!==data.samples.length)throw Error('File tidak cocok');saved.samples.forEach((r,i)=>{if(r.sample_key!==data.samples[i].sample_key)throw Error('Sampel tidak cocok');});saved.samples.forEach((r,i)=>{const section=document.querySelector('section[data-index="'+i+'"]');fields.forEach(k=>{const el=section.querySelector('[data-field="'+k+'"]');if(el.type==='checkbox')el.checked=r[k]===true;else el.value=r[k]||'';});});document.getElementById('reviewer').value=saved.samples[0]?.reviewer||'';}
try{const saved=localStorage.getItem(storageKey);if(saved)restore(JSON.parse(saved));}catch(e){}
document.addEventListener('change',()=>{try{localStorage.setItem(storageKey,JSON.stringify(readForm()));}catch(e){}});
document.getElementById('download').onclick=()=>{const value=readForm();const blob=new Blob([JSON.stringify(value,null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='labels_reviewed.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);};
document.getElementById('import').onchange=async e=>{try{restore(JSON.parse(await e.target.files[0].text()));}catch(err){alert(err.message);}};
'''
    text='''<!doctype html><meta charset="utf-8"><title>Review ground truth passport</title><style>body{font:17px Arial;margin:24px;max-width:1100px}section{border:1px solid #bbb;padding:16px;margin:20px 0}img{max-width:100%}label{display:block;margin:12px}input,select,button{font:inherit;padding:8px}figure{display:inline-block}header{padding:14px;background:#edf5ef}</style><h1>Review identitas dan kematangan</h1><p>Belum ada ground truth yang terverifikasi. Jangan menyalin label/skor pada HUD sebagai jawaban. Gambar beranotasi dipakai untuk menemukan track; foto referensi hanya acuan identitas. Periksa video penuh/catatan lapangan jika ragu. Pilih tidak yakin jika tidak bisa memastikan; evaluator tidak akan mengarang nilai. Kematangan boleh dibiarkan kosong. Sampel ini tidak mencakup tandan yang sama sekali gagal dideteksi/tracking.</p>'''+''.join(gallery)+'''<header><label>Nama pemeriksa identitas <input id="reviewer"></label><button id="download">Simpan label JSON</button><label>Muat kembali JSON <input type="file" id="import" accept=".json"></label><p>Isian disimpan lokal bila browser mengizinkan. Simpan JSON sebagai cadangan. File disimpan oleh browser di folder unduhan.</p></header>'''+''.join(cards)+'<script type="application/json" id="data">'+payload+'</script><script>'+js+'</script>'
    (output/'review.html').write_text(text,encoding='utf-8')
    print('REVIEW_READY',len(samples),'samples',output/'review.html')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rendered',required=True);p.add_argument('--npz',required=True)
    p.add_argument('--reference',required=True);p.add_argument('--out',required=True)
    p.add_argument('--photos-root')
    a=p.parse_args();build(a.rendered,a.npz,a.reference,a.out,a.photos_root)
