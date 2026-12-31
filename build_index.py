"""첨부 해설 PDF에서 인덱스를 재생성. 원본 PDF는 개인 학습용."""
import fitz, re, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CATEGORIES={'sla':'SLA','methods':'교방론','curriculum':'영교개','assessment':'영어평가','phon':'음성음운론','syntax':'통사형태론','sem':'의미화용론'}
rows=[]
for key, name in CATEGORIES.items():
 pth=next((ROOT/'data/pdfs').glob(f'*영어_{name}_해설*.pdf'))
 with fitz.open(pth) as d:
  for i,p in enumerate(d):
   t=p.get_text()
   m=re.search(r'문제\s+(\d+)\.\s*([^\n]+)',t)
   if not m:
    if rows and rows[-1]['file']==pth.name:rows[-1]['extra_pages'].append(i)
    continue
   lines=t.splitlines()
   topic=next((l.split(' · ',1)[-1] for l in lines if '›' in l and ' · ' in l),'주제 미분류')
   info=p.get_image_info(xrefs=True)
   if not info: raise ValueError((pth.name,i))
   q=max(info,key=lambda x:x['width']*x['height'])
   rows.append(dict(id=f'{key}-{m[1]}', category=key, category_name=name, file=pth.name, page=i, extra_pages=[], title=m[2].strip(), year=int(re.search(r'\d{4}',m[2])[0]),topic=topic, bbox=list(q['bbox'])))
(ROOT/'data/questions.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
print(len(rows))
