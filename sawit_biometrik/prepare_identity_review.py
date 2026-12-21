"""Generate track review evidence without inventing ground-truth IDs."""
import argparse
import html
import json
from pathlib import Path
import cv2
import numpy as np


def generate(video, fingerprints, output):
    output=Path(output);output.mkdir(exist_ok=False,parents=True)
    with np.load(fingerprints,allow_pickle=False) as d:
        records=[]
        for tid in np.unique(d['track_id']):
            idx=np.where(d['track_id']==tid)[0]
            chosen=idx[np.unique(np.linspace(0,len(idx)-1,min(3,len(idx))).astype(int))]
            records.append({'track_id':int(tid),'frames':[int(d['frame'][i]) for i in chosen],
                'predictions':[str(d['passport'][i]) for i in chosen]})
    cap=cv2.VideoCapture(str(video))
    try:
        for r in records:
            r['images']=[]
            for frame in r['frames']:
                cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,image=cap.read()
                if not ok: raise ValueError(f'Cannot decode {frame}')
                name=f"track_{r['track_id']}_frame_{frame}.jpg"
                if not cv2.imwrite(str(output/name),image): raise OSError(name)
                r['images'].append(name)
    finally:cap.release()
    (output/'labels_template.json').write_text(json.dumps({str(r['track_id']):None for r in records},indent=2))
    sections=[]
    for r in records:
        imgs=''.join(f'<figure><img width="480" src="{html.escape(n)}"><figcaption>Frame {f}</figcaption></figure>' for n,f in zip(r['images'],r['frames']))
        sections.append(f"<section><h2>Track {r['track_id']}</h2>{imgs}</section>")
    text='''<!doctype html><meta charset="utf-8"><title>Review passport TBS</title>
<style>body{font:18px Arial;margin:24px}section{border-top:1px solid #aaa}figure{display:inline-block;margin:8px}img{max-width:100%}</style>
<h1>Review identitas track</h1><p>Periksa gambar lalu isi labels_template.json dengan ID fisik yang benar: TBS_001, TBS_002, atau ID lain untuk tandan tidak terdaftar. Jangan menyalin prediksi sebagai label. Jika objek bukan tandan, track melompat, atau identitas tidak pasti, jangan jalankan evaluasi seolah semua label terverifikasi; catat kasusnya untuk review. Lihat video penuh bila tiga frame ini belum cukup.</p>'''+''.join(sections)
    (output/'review.html').write_text(text,encoding='utf-8')
    (output/'evidence.json').write_text(json.dumps(records,indent=2))
    print('REVIEW_CREATED',len(records),'tracks',output)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--video',required=True);p.add_argument('--fingerprints',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();generate(a.video,a.fingerprints,a.out)
