"""Hand selected six-question sets for the eight planned Friday meetings."""
from pathlib import Path
import json, io
import fitz
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor

ROOT=Path(__file__).resolve().parent
WEEKLY={
"2027-01-08":{"groups":[("Phonetics",["phon-4","phon-20","phon-23"]),("PLLT",["sla-4","sla-14","sla-17"])],"scope":"ACP Ch 1 / PLLT Ch 2 & 4","note":"조음 위치·모음·유성성 / 발달 양상·전이·사회문화적 학습"},
"2027-01-15":{"groups":[("Phonetics",["phon-21","phon-37","phon-11"]),("PLLT",["sla-6","sla-15","sla-5"])],"scope":"ACP Ch 2 / PLLT Ch 5 & 8","note":"변이음·분포·대립 / 학습 전략·의사소통 전략·화용 능력"},
"2027-01-22":{"groups":[("Phonetics",["phon-12","phon-30","phon-13"]),("PLLT",["sla-2","sla-7","sla-11"])],"scope":"ACP Ch 3 / PLLT Ch 9 & 10","note":"기식·탄설음·성절 자음 / 중간언어·형태 초점·의미 협상"},
"2027-01-29":{"groups":[("Phonetics",["phon-1","phon-15","phon-26"]),("TBP",["curriculum-17","curriculum-18","curriculum-24"])],"scope":"ACP Ch 4 / TBP Ch 2 & 3","note":"이중모음·단모음화·모음 이완 / 의사소통 중심 교수법·교수요목·맥락화 접근"},
"2027-02-05":{"groups":[("Phonetics",["phon-6","phon-14","phon-39"]),("TBP",["sla-18","methods-17","methods-1"])],"scope":"ACP Ch 5 / TBP Ch 4 & 6","note":"강세·약화·억양 / 상호작용·자기조절·정의적 요인(연령별 지도 응용)"},
"2027-02-12":{"groups":[("Phonetics",["phon-2","phon-24","phon-9"]),("TBP",["curriculum-16","assessment-2","assessment-4"])],"scope":"ACP Ch 1-5 review / TBP Ch 7 & 20","note":"음성학 발표 종합 복습 / 수준별 지도·타당도·신뢰도"},
"2027-02-19":{"groups":[("Phonetics & Phonology",["phon-3","phon-18","phon-36"]),("Syntax",["syntax-2","syntax-13","syntax-4"])],"scope":"CLA Phonetics, Phonology / Syntax 1 & 2","note":"영교론·교방론 대신 해당 주에 공부한 통사론 3문제"},
"2027-02-26":{"groups":[("Semantics",["sem-6","sem-3","sem-11"]),("Morphology",["syntax-3","syntax-8","syntax-16"])],"scope":"CLA Semantics 1 & 2 / Morphology","note":"음성학·영교론 일정이 없어 해당 주 의미론 3문제, 형태론 3문제로 구성"}
}
def question_ids(day):
    return [q for _,ids in WEEKLY[day]["groups"] for q in ids]

def native_image(pdf_bytes,q):
    with fitz.open(stream=pdf_bytes,filetype="pdf") as doc:
        p=doc[q["page"]]
        images=p.get_image_info(xrefs=True)
        if images:
            item=max(images,key=lambda i:i["width"]*i["height"])
            if item["xref"]:
                im=doc.extract_image(item["xref"])
                if im and im.get("image"):
                    return Image.open(io.BytesIO(im["image"])).convert("RGB")
        return Image.open(io.BytesIO(p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(q["bbox"]),alpha=False).tobytes("png"))).convert("RGB")

def split_scan(im,parts_count):
    """Split a long image into balanced A4-friendly sections at low-ink rows."""
    import numpy as np
    gray=np.asarray(im.convert("L"))
    h,w=gray.shape
    ink=(gray<185).mean(axis=1)
    bounds=[0]
    for i in range(1,parts_count):
        ideal=round(h*i/parts_count)
        lo=max(bounds[-1]+100,ideal-95)
        hi=min(h-100,ideal+95)
        cut=min(range(lo,hi),key=lambda y:float(ink[max(0,y-2):y+3].mean())+0.0001*abs(y-ideal))
        bounds.append(cut)
    bounds.append(h)
    return [im.crop((0,y,w,z)) for y,z in zip(bounds,bounds[1:])]

def build_pdf(day,by_id,get_source):
    buf=io.BytesIO()
    c=canvas.Canvas(buf,pagesize=A4,pageCompression=1)
    width,height=A4;page_no=0
    c.setTitle(f"Weekly study | {day} | 6 questions")
    c.setAuthor("Personal study group")
    for group,ids in WEEKLY[day]["groups"]:
        for qid in ids:
            q=by_id[qid];data=get_source(q)
            if not data:raise FileNotFoundError(q["file"])
            im=native_image(data,q)
            n=question_ids(day).index(qid)+1
            # A4 printable size, keep scans large; long questions span multiple pages.
            scan_width=width-76
            scan_height=height-143
            max_pixels=int(scan_height*im.width/scan_width)
            # Keep short questions together and split only very tall scans.
            import math
            ratio=im.height/im.width
            parts=[im] if ratio<=2.12 else split_scan(im,math.ceil(ratio/1.75))
            for part_i,part in enumerate(parts):
                page_no+=1
                c.setFillColor(HexColor("#f0e9fc"));c.roundRect(30,height-76,width-60,49,10,fill=1,stroke=0)
                c.setFillColor(HexColor("#47356e"));c.setFont("Helvetica-Bold",13)
                c.drawString(42,height-47,f"FRIDAY STUDY  /  {day}  /  Q{n:02d}")
                c.setFont("Helvetica",10);c.drawString(42,height-63,group+f"  |  {qid}  |  {q['year']}"+(f"  |  Part {part_i+1}/{len(parts)}" if len(parts)>1 else ""))
                scale=min(scan_width/part.width,scan_height/part.height)
                w,h=part.width*scale,part.height*scale
                c.drawImage(ImageReader(part),(width-w)/2,height-88-h,width=w,height=h,mask="auto")
                c.setStrokeColor(HexColor("#d8cce7"));c.line(35,35,width-35,35)
                c.setFont("Helvetica",8);c.setFillColor(HexColor("#625b74"))
                c.drawString(35,22,f"Source: KICE / supplied study PDF ({qid}, p. {q['page']+1})")
                c.drawRightString(width-35,22,str(page_no))
                c.showPage()
    c.save()
    return buf.getvalue()

if __name__=="__main__":
    rows={q["id"]:q for q in json.loads((ROOT/"data/questions.json").read_text(encoding="utf-8"))}
    out=ROOT/"data/weekly_pdfs";out.mkdir(exist_ok=True)
    for day in WEEKLY:
        data=build_pdf(day,rows,lambda q:(ROOT/"data/pdfs"/q["file"]).read_bytes())
        (out/f"Zoom_{day}_6_questions.pdf").write_bytes(data)
        with fitz.open(stream=data,filetype="pdf") as doc:print(day,doc.page_count,len(data))
