from pathlib import Path
import json,urllib.request,urllib.parse,concurrent.futures,time
from PIL import Image,ImageDraw
folder=Path(r'C:\Users\reza\Downloads\capstone\sawit_biometrik\output_web_demo_to_100_20261217');(folder/'candidates').mkdir()
params=dict(taxon_id=132576,photos='true',per_page=200,photo_license='cc0,cc-by,cc-by-sa',order_by='votes',order='desc')
with urllib.request.urlopen(urllib.request.Request('https://api.inaturalist.org/v1/observations?'+urllib.parse.urlencode(params),headers={'User-Agent':'capstone-demo-photo-selection'}),timeout=30) as r:obs=json.load(r)
(folder/'observation_sources.json').write_text(json.dumps(obs,indent=2))
records=[]
for observation in obs['results']:
 for photo in observation['photos'][:2]:
  if photo.get('license_code') not in ['cc0','cc-by','cc-by-sa']:continue
  records.append(dict(index=len(records)+1,observation_id=observation['id'],source_page=observation['uri'],photo_id=photo['id'],source_image=photo['url'].replace('/square.','/medium.'),original_image=photo['url'].replace('/square.','/large.'),license=photo['license_code'],attribution=photo['attribution']))
print('PHOTO_CANDIDATES',len(records),flush=True)
def download(row):
 p=folder/'candidates'/f'{row["index"]:03d}.jpg'
 try:
  with urllib.request.urlopen(urllib.request.Request(row['source_image'],headers={'User-Agent':'capstone-demo-photo-selection'}),timeout=20) as r:p.write_bytes(r.read())
  with Image.open(p) as im:im.convert('RGB').save(p,quality=92)
  return dict(**row,file=str(p))
 except Exception as e:return dict(**row,error=str(e))
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
 for n,row in enumerate(pool.map(download,records),1):
  results.append(row)
  if n%40==0:print('FETCHED',n,'/',len(records),flush=True)
(folder/'candidate_sources.json').write_text(json.dumps(results,indent=2));good=[r for r in results if 'file'in r]
for start in range(0,len(good),40):
 batch=good[start:start+40];sheet=Image.new('RGB',(1200,((len(batch)+5)//6)*160),'white');d=ImageDraw.Draw(sheet)
 for n,r in enumerate(batch):
  im=Image.open(r['file']);im.thumbnail((195,130));x=n%6*200;y=n//6*160;sheet.paste(im,(x,y));d.text((x,y+132),str(r['index'])+' obs '+str(r['observation_id']),fill='black')
 sheet.save(folder/f'candidates_{start//40+1:02d}.jpg')
print('DOWNLOADED',len(good),flush=True)
