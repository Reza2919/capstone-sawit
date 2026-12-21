from pathlib import Path
import urllib.request,urllib.parse,json,concurrent.futures,hashlib
from PIL import Image,ImageDraw,ImageOps
folder=Path(r'C:\Users\reza\Downloads\capstone\sawit_biometrik\output_web_demo_20261217');folder.mkdir(exist_ok=True);(folder/'candidates').mkdir(exist_ok=True)
old=json.loads(Path(r'C:\Users\reza\Downloads\capstone\sawit_biometrik\output_web_demo_20261208\sources_candidates.json').read_text());oldtitles={r['title'] for r in old}
params=dict(action='query',generator='search',gsrsearch='Elaeis guineensis fruit',gsrnamespace=6,gsrlimit=50,gsroffset=35,prop='imageinfo',iiprop='url|extmetadata',iiurlwidth=1280,format='json')
request=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'TBS-Capstone-demo-photo-selection/1.0'}),timeout=35)
with request('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params)) as r:pages=sorted(json.load(r)['query']['pages'].values(),key=lambda p:p['index'])
pages=[p for p in pages if p['title'] not in oldtitles and p['title'].lower().endswith(('.jpg','.jpeg','.png')) and not any(x in p['title'].lower() for x in ['mhnt','seed','idolatrica','plate','flower','museum'])]
def download(pair):
 i,p=pair;info=p['imageinfo'][0];dest=folder/'candidates'/f'{i:03d}.jpg'
 try:
  with request(info.get('thumburl',info['url'])) as r:data=r.read()
  if len(data)>20000000:raise ValueError('Image too large')
  dest.write_bytes(data)
  with Image.open(dest) as im:im.convert('RGB').save(dest,quality=95)
  return dict(index=i,title=p['title'],file=str(dest),info=info,sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
 except Exception as e:return dict(index=i,title=p['title'],error=str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:records=list(pool.map(download,enumerate(pages,1)))
(folder/'candidate_sources.json').write_text(json.dumps(records,indent=2));good=[r for r in records if 'file' in r]
for start in range(0,len(good),30):
 batch=good[start:start+30];sheet=Image.new('RGB',(1000,((len(batch)+4)//5)*185),'white');draw=ImageDraw.Draw(sheet)
 for n,r in enumerate(batch):
  im=Image.open(r['file']);im.thumbnail((195,155));x=n%5*200;y=n//5*185;sheet.paste(im,(x,y));draw.text((x,y+157),str(r['index'])+' '+r['title'][5:28],fill='black')
 sheet.save(folder/f'candidates_{start//30+1}.jpg')
print('Downloaded',len(good),'photos');print('Folder',folder)
