from pathlib import Path
import json,urllib.request,urllib.parse,concurrent.futures
from PIL import Image,ImageDraw
f=Path(r'C:\Users\reza\Downloads\capstone\sawit_biometrik\output_web_demo_to_100_20261217');req=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'capstone-demo-photo-selection'}),timeout=25)
p=dict(action='query',generator='search',gsrsearch='kelapa sawit',gsrnamespace=6,gsrlimit=50,prop='imageinfo',iiprop='url|extmetadata',iiurlwidth=1280,format='json')
with req('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)) as r:d=json.load(r)
pages=sorted(d['query']['pages'].values(),key=lambda p:p['index']);pages=[p for p in pages if p['title'].lower().endswith(('.jpg','.jpeg','.png'))]
def get(pair):
 i,p=pair;info=p['imageinfo'][0];path=f/'candidates'/f'{i}.jpg'
 try:
  with req(info.get('thumburl',info['url'])) as r:path.write_bytes(r.read())
  with Image.open(path) as im:im.convert('RGB').save(path,quality=95)
  m=info.get('extmetadata',{});return dict(index=i,title=p['title'],file=str(path),source_page=info['descriptionurl'],source_image=info['url'],original_image=info['url'],license=m.get('LicenseShortName',{}).get('value'),attribution=m.get('Artist',{}).get('value'),metadata=m)
 except Exception as e:return dict(index=i,error=str(e),title=p['title'])
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(get,enumerate(pages,2001)))
(f/'commons_sources.json').write_text(json.dumps(rows,indent=2));good=[r for r in rows if 'file'in r]
for start in range(0,len(good),30):
 batch=good[start:start+30];sheet=Image.new('RGB',(1200,((len(batch)+5)//6)*170),'white');d=ImageDraw.Draw(sheet)
 for n,r in enumerate(batch):
  im=Image.open(r['file']);im.thumbnail((195,140));x=n%6*200;y=n//6*170;sheet.paste(im,(x,y));d.text((x,y+142),str(r['index']),fill='black')
 sheet.save(f/f'commons_{start//30+1}.jpg')
print('COMMONS',len(good),flush=True)
