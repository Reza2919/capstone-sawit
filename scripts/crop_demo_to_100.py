from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
f=Path(r'C:\Users\reza\Downloads\capstone\sawit_biometrik\output_web_demo_to_100_20261217')
rows=[]
for name in ['selected_inaturalist.json','commons_sources.json','web_sources.json','web_sources_extra.json']:rows.extend(json.loads((f/name).read_text()))
sources={r['index']:r for r in rows if 'file'in r}
oldroot=f.parent/'output_web_demo_20261208';old=next(r for r in json.loads((oldroot/'sources_candidates.json').read_text()) if r['index']==9)
sources[9009]=dict(index=9009,file=old['file'],source_page=old['info']['descriptionurl'],source_image=old['info']['url'],license=old['info'].get('extmetadata',{}).get('LicenseShortName',{}).get('value'),attribution=old['info'].get('extmetadata',{}).get('Artist',{}).get('value'))
rois={18:[(.16,.41,.36,.67),(.45,.45,.63,.74),(.71,.45,.83,.70)],20:[(.26,.46,.58,.72)],23:[(.17,.40,.38,.69),(.50,.43,.75,.65),(.40,.25,.48,.44)],36:[(.08,.37,.75,.79)],45:[(.16,.10,.90,.90)],52:[(.34,.67,.74,.90)],66:[(.05,.56,.57,.88)],69:[(.43,.41,.66,.61),(.69,.55,.90,.72)],71:[(.26,.26,.78,.66)],83:[(.27,.07,.91,.94)],104:[(.25,.24,.74,.60)],126:[(.38,.25,.66,.45)],224:[(.15,.51,.75,.97)],244:[(.20,.17,.87,.71)],252:[(.16,.13,.80,.89)],266:[(.09,.27,.94,.96)],268:[(.13,.25,.83,.75)],2019:[(.11,.56,.99,.99)],2023:[(.30,.38,.83,.67),(.20,.67,.97,.99)],2025:[(.12,.30,.36,.88),(.79,.41,.96,.73)],3001:[(.33,.12,.55,.43),(.16,.24,.38,.52),(.59,.22,.81,.46),(.60,.07,.69,.22)],3002:[(.39,.23,.54,.54),(.38,.52,.63,.85),(.21,.79,.37,.98),(.12,.58,.30,.79),(.14,.29,.32,.55),(.66,.32,.82,.50),(.78,.48,.98,.72)],3004:[(.48,.26,.73,.76),(.28,.30,.42,.66),(.06,.55,.25,.86),(.73,.47,.82,.74)],3005:[(.16,.43,.35,.70),(.34,.50,.59,.83),(.66,.40,.88,.78),(.37,.28,.51,.51),(.55,.29,.74,.53)],3006:[(.10,.03,.78,.96)],3007:[(.38,.39,.58,.61),(.18,.31,.34,.49),(.32,.18,.46,.34),(.56,.17,.68,.35),(.64,.31,.79,.48)],3008:[(.12,.10,.44,.54),(.48,.08,.78,.47),(.01,.39,.34,.92),(.35,.46,.72,.91)],3010:[(.43,.35,.71,.75)],3012:[(.33,.40,.64,.64),(.30,.64,.65,.88)],4002:[(.31,.43,.65,.90),(.03,.33,.25,.67),(.28,.13,.51,.45),(.66,.13,.84,.46),(.76,.40,.98,.74)],4003:[(.28,.18,.48,.65),(.48,.30,.81,.84)],9009:[(.56,.26,.86,.62)]}
print('CROP_COUNT',sum(map(len,rois.values())))
folder=f/'draft_crops';folder.mkdir(exist_ok=False);prov=[]
for idx,boxes in rois.items():
 source=sources[idx];p=Path(source.get('selected_file',source['file']));im=Image.open(p).convert('RGB');w,h=im.size
 for roi in boxes:
  n=len(prov)+1;box=tuple(round(v*(w if i%2==0 else h)) for i,v in enumerate(roi));crop=im.crop(box);dest=folder/f'C{n:03d}.jpg';crop.save(dest,quality=95)
  prov.append(dict(candidate=n,source_index=idx,candidate_file=str(dest),source_file=str(p),source_page=source['source_page'],source_image=source['source_image'],observation_id=source.get('observation_id'),license=source.get('license'),attribution=source.get('attribution'),crop_xyxy_px=box,width_px=crop.width,height_px=crop.height,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),identity_verified=False,data_origin='INTERNET_DEMO'))
(f/'draft_provenance.json').write_text(json.dumps(prov,indent=2))
for start in range(0,len(prov),20):
 sheet=Image.new('RGB',(1200,800),'white');d=ImageDraw.Draw(sheet)
 for n,r in enumerate(prov[start:start+20]):
  im=Image.open(r['candidate_file']);im.thumbnail((230,170));x=n%5*240;y=n//5*200;sheet.paste(im,(x,y));d.text((x,y+173),f'C{r["candidate"]:03d} src {r["source_index"]}',fill='black')
 sheet.save(f/f'draft_preview_{start//20+1}.jpg')
