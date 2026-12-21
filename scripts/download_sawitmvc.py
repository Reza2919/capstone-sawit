from pathlib import Path
import urllib.request,json,hashlib,time,zipfile
root=Path(r'C:\Users\reza\Downloads\capstone\datasets_external\SawitMVC_20336323');root.mkdir(parents=True,exist_ok=True)
headers={'User-Agent':'TBS-capstone-data-audit/1.0'}
with urllib.request.urlopen(urllib.request.Request('https://zenodo.org/api/records/20336323',headers=headers),timeout=45) as r:metadata=json.load(r)
(root/'zenodo_record.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
f=metadata['files'][0];archive=root/f['key'];part=archive.with_suffix('.zip.part')
if not archive.exists():
 offset=part.stat().st_size if part.exists() else 0
 if offset:headers['Range']=f'bytes={offset}-'
 with urllib.request.urlopen(urllib.request.Request(f['links']['self'],headers=headers),timeout=60) as response:
  append=offset>0 and response.status==206
  if not append:offset=0
  with part.open('ab' if append else 'wb') as stream:
   count=offset;started=time.monotonic();last=started
   while True:
    chunk=response.read(1024*1024)
    if not chunk:break
    stream.write(chunk);count+=len(chunk)
    if time.monotonic()-last>20:
     print(f'DOWNLOAD {count/1e6:.1f}/{f["size"]/1e6:.1f} MB ({count/f["size"]:.1%})',flush=True);last=time.monotonic()
 assert part.stat().st_size==f['size'],part.stat().st_size
 part.rename(archive)
md5=hashlib.md5()
with archive.open('rb') as stream:
 for chunk in iter(lambda:stream.read(4*1024*1024),b''):md5.update(chunk)
assert 'md5:'+md5.hexdigest()==f['checksum'],'Checksum mismatch'
print('ARCHIVE_CHECKSUM_OK',flush=True)
out=root/'data';out.mkdir(exist_ok=True)
with zipfile.ZipFile(archive) as z:
 members=z.infolist();total=sum(m.file_size for m in members);print('ARCHIVE',len(members),'members',total,'uncompressed bytes',flush=True)
 assert total<20*1024**3,'Unexpected decompressed size'
 for m in members:
  p=(out/m.filename).resolve()
  assert out.resolve() in p.parents or p==out.resolve(),'Unsafe ZIP path'
  z.extract(m,out)
print('EXTRACTION_COMPLETE',flush=True)
files=[p for p in out.rglob('*') if p.is_file()];images=[p for p in files if p.suffix.lower() in {'.jpg','.jpeg','.png'}]
report=dict(source='https://zenodo.org/records/20336323',license=metadata['metadata'].get('license'),archive_bytes=archive.stat().st_size,checksum_verified=True,files=len(files),images=len(images),yolo_txt=len([p for p in files if p.suffix.lower()=='.txt']),json_files=len([p for p in files if p.suffix.lower()=='.json']),note='Downloaded external research dataset. Not yet trained, registered to passports, sent to Rafael, or validated on local model.')
(root/'DOWNLOAD_REPORT.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report),flush=True)
