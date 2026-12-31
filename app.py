from pathlib import Path
import json, html, re, hashlib
from datetime import date, timedelta
from urllib.parse import quote_plus
import fitz
import streamlit as st

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="임용 기출 연결 스터디",page_icon="📚",layout="wide",initial_sidebar_state="collapsed")
DATA=json.loads((ROOT/"data/questions.json").read_text(encoding="utf-8"))
PLAN=json.loads((ROOT/"data/plan.json").read_text(encoding="utf-8"))
CH=PLAN["chapters"]; SCHEDULE=PLAN["schedule"]; MEET=PLAN["meetings"]
BY_ID={q["id"]:q for q in DATA}
BOOKS={"PLLT":("영교론","Principles of Language Learning and Teaching · 6th","📘"),"TBP":("교방론","Teaching by Principles · 4th","📗"),"ACP":("음성학","A Course in Phonetics · 7th","📙"),"CLA":("영어학","Contemporary Linguistic Analysis · 9th","📕")}
for k,v in {"view":"계획표","month":"01","chapter":None,"day":None,"meeting":None,"question":None,"answers":set(),"status":{},"draft":{},"uploads":{}}.items():
    if k not in st.session_state:st.session_state[k]=v
SS=st.session_state
def esc(x):return html.escape(str(x))
def box(body,cls="panel"):st.markdown(f'<div class="{cls}">{body}</div>',unsafe_allow_html=True)
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap');
:root{color-scheme:light}
.stApp{background:#f4f6fa;color:#17233c;font-family:'Noto Sans KR',sans-serif}
[data-testid="stHeader"]{background:rgba(244,246,250,.95)}
.block-container{max-width:1120px;padding:2rem 1.5rem 4rem}
h1,h2,h3,p,label,div[data-testid="stMarkdownContainer"]{color:#17233c}
.hero{padding:28px 30px;border-radius:24px;background:linear-gradient(115deg,#182e52,#365e94);color:white;box-shadow:0 12px 32px #203f6622;margin-bottom:12px}
.hero h1{color:white;font-size:clamp(24px,4vw,37px);margin:0 0 8px;letter-spacing:-1.5px;font-weight:800}
.hero p{color:#d7e6ff;margin:0;line-height:1.65;font-size:15px}
.hero .eyebrow{font-size:13px;letter-spacing:1px;color:#a9d9ff;font-weight:700;margin-bottom:9px}
.panel{background:white;border:1px solid #dfe5ee;border-radius:17px;padding:17px 20px;margin:6px 0 12px;box-shadow:0 3px 10px #122e5010}
.panel h3{font-size:20px;margin:3px 0 5px;line-height:1.4}
.panel p{color:#52637d;margin:5px 0;font-size:14px;line-height:1.6}
.tag{display:inline-block;padding:3px 9px;border-radius:8px;background:#eaf0fa;color:#244b7c;font-weight:700;font-size:12px;margin-right:5px}
.tag.pllt{background:#e6edf9;color:#2b538a}.tag.tbp{background:#e0f3e9;color:#20614a}.tag.acp{background:#fff1da;color:#805213}.tag.cla{background:#fce6ea;color:#913952}
.tag.done{background:#dff5e8;color:#206542}.tag.review{background:#fff0d1;color:#845400}
.stat{background:white;padding:15px 18px;border:1px solid #dfe5ee;border-radius:15px;color:#52637d;font-size:13px}
.stat b{display:block;font-size:28px;color:#1d355c;line-height:1.5}
.week{font-weight:800;font-size:18px;color:#293f65;margin:18px 0 4px}
.note{border-left:4px solid #4779b6;background:#e9effa;border-radius:10px;padding:13px 16px;font-size:14px;color:#233d61;margin:8px 0;line-height:1.65}
.questionhead{border-left:5px solid #4676b8;background:white;border-radius:13px;padding:14px 18px;margin:10px 0}
.questionhead h2{margin:4px 0;font-size:22px;line-height:1.4}
button[kind="secondary"], [data-testid="stButton"] button{border-radius:12px!important;border:1px solid #cbd6e6!important;background:#fff!important;color:#1d355c!important;font-weight:650!important;min-height:44px;white-space:normal;line-height:1.35;box-shadow:0 2px 5px #142c5210}
[data-testid="stButton"] button:hover{border-color:#658cba!important;background:#e9f1ff!important}
[data-testid="stButton"] button[kind="primary"]{background:#284d83!important;color:#fff!important;border-color:#284d83!important}
[data-testid="stButton"] button p{color:inherit!important}
[data-testid="stImage"] img{background:white;border-radius:8px;border:1px solid #dce3ef}
[data-testid="stExpander"]{border-radius:13px;background:#fff}
[data-testid="stTextArea"] textarea,[data-testid="stTextInput"] input{background:#fff;color:#17233c}
footer{visibility:hidden}
@media(max-width:640px){.block-container{padding:1rem .75rem 3rem}.hero{padding:20px}.panel{padding:13px}.stat{padding:9px 12px}.stat b{font-size:21px} [data-testid="stHorizontalBlock"]{gap:.45rem}}
</style>
""",unsafe_allow_html=True)
def go(v,chapter=None,day=None,meeting=None):
 SS.view=v;SS.chapter=chapter;SS.day=day;SS.meeting=meeting;SS.question=None;st.rerun()
def status_icon(q):return {"done":"✓","review":"↻"}.get(SS.status.get(q),"○")
def qsource(row):
 path=ROOT/"data/pdfs"/row["file"]
 if row["file"] in SS.uploads:return SS.uploads[row["file"]]
 if path.is_file():return path.read_bytes()
 return None
@st.cache_data(show_spinner=False,max_entries=64)
def material(pdf_bytes,page,bbox,extra_pages,answer=False):
 with fitz.open(stream=pdf_bytes,filetype="pdf") as doc:
  p=doc[page]
  if not answer:
   # Read the original embedded exam image at its native pixel dimensions.
   images=p.get_image_info(xrefs=True)
   if images:
    image=max(images,key=lambda x:x["width"]*x["height"])
    if image["xref"]:
     try:
      x=doc.extract_image(image["xref"])
      if x and x.get("image"):return [x["image"]]
     except Exception:pass
   return [p.get_pixmap(matrix=fitz.Matrix(3,3),clip=fitz.Rect(bbox),alpha=False).tobytes("png")]
  out=[]
  # Crop only the answer column (excluding question image and footer).
  for n in [page]+list(extra_pages):
   p=doc[n];blocks=p.get_text("blocks")
   footer=[b[1] for b in blocks if "imyonggichul.net" in b[4] and b[1]>100]
   stop=min(footer)-5 if footer else p.rect.height-25
   if n==page:
    rect=fitz.Rect(330,82,568,max(170,stop))
   else:
    # Continuation page has answer only; preserve all text above original footer.
    rect=fitz.Rect(25,20,570,max(170,stop))
   out.append(p.get_pixmap(matrix=fitz.Matrix(3,3),clip=rect,alpha=False).tobytes("png"))
  return out
def booktag(key):
 c=CH[key]; b=c["book"];return f'<span class="tag {b.lower()}">{BOOKS[b][0]} · {b}</span>'
def show_header():
 box('<div class="eyebrow">2027년 1–2월 · 영어 임용 스터디</div><h1>원서 × 기출문제</h1><p>스터디 날짜 또는 원서 챕터를 골라 관련 기출을 풀어보세요.</p>',"hero")
 cols=st.columns(3)
 for col,num,label in zip(cols,[len(DATA),sum(x=="done" for x in SS.status.values()),sum(x=="review" for x in SS.status.values())],["전체 기출","학습 완료","다시 볼 문제"]):
  with col:box(f'<b>{num}</b>{label}',"stat")
 nav=st.columns(4)
 for c,v in zip(nav,["계획표","원서 챕터","전체 기출","복습함"]):
  with c:
   if st.button(v,key="nav"+v,type="primary" if SS.view==v else "secondary",use_container_width=True):go(v)
def meeting_questions(m):
    end=date.fromisoformat(m["date"])
    is_zoom=m["label"].startswith("Zoom")
    if not is_zoom:
        return ([q for k in m["chapters"] for q in CH[k]["direct"]],
                [q for k in m["chapters"] for q in CH[k]["related"]], [])
    start=end-timedelta(days=end.weekday())
    days=[x for x in SCHEDULE if start<=date.fromisoformat(x["date"])<=end]
    direct=[]; related=[]
    for x in days:
        c=CH[x["chapter"]]
        direct.extend(x["focus"] if x["focus"] is not None else c["direct"])
        related.extend(c["related"])
    # Presentation preparation is this week's assigned review, not a new chapter.
    if m["date"]=="2027-02-12":
        for k in ["A1","A2","A3","A4","A5"]:direct.extend(CH[k]["direct"])
    return list(dict.fromkeys(direct)),list(dict.fromkeys(related)),days

def show_calendar():
 st.subheader("스터디 계획표")
 cols=st.columns(2)
 for c,m in zip(cols,["01","02"]):
  with c:
   if st.button(f"2027년 {int(m)}월",key="month"+m,type="primary" if SS.month==m else "secondary",use_container_width=True):
    SS.month=m;st.rerun()
 st.markdown("### 금요일 Zoom 주간 기출")
 zooms=[m for m in MEET if m["label"].startswith("Zoom") and m["date"][5:7]==SS.month]
 for i in range(0,len(zooms),2):
  cs=st.columns(2)
  for col,m in zip(cs,zooms[i:i+2]):
   with col:
    qs,rs,ds=meeting_questions(m)
    scope_text=" · ".join(dict.fromkeys(CH[d["chapter"]]["book"]+" Ch "+str(CH[d["chapter"]]["num"]) for d in ds))
    if m["date"]=="2027-02-12":scope_text+=" · 음성학 발표 범위"
    box(f'<span class="tag">{m["date"][5:]} 금요일</span><h3>주간 기출 세트</h3><p>{esc(scope_text)}<br>우선 연결 {len(set(qs))}문항</p>')
    if st.button("주간 문제풀이 시작",key="zoom-"+m["date"],type="primary",use_container_width=True):go("계획표",meeting=m["date"])
 st.markdown("### 날짜별 공부 범위")
 items=[(x["date"],"study",x) for x in SCHEDULE]+[(x["date"],"meeting",x) for x in MEET]
 items=sorted((x for x in items if x[0][5:7]==SS.month),key=lambda x:x[0])
 weeks={}
 for d,typ,x in items:
  dd=date.fromisoformat(d);w=(dd-timedelta(days=(dd.weekday()+1)%7)).isoformat()
  # Calendar rows start Sunday; all study days in this plan fall Mon–Fri.
  weeks.setdefault(w,[]).append((d,typ,x))
 for w,entries in weeks.items():
  st.markdown(f'<div class="week">{entries[0][0][5:]} ~ {entries[-1][0][5:]}</div>',unsafe_allow_html=True)
  cols=st.columns(min(3,len(entries)))
  for i,(d,typ,x) in enumerate(entries):
   with cols[i%len(cols)]:
    if typ=="study":
     c=CH[x["chapter"]]; b=c["book"];count=len(x["focus"] if x["focus"] is not None else c["direct"])
     box(f'{booktag(x["chapter"])} <span class="tag">{d[5:]} · {"월화수목금토일"[date.fromisoformat(d).weekday()]}</span><h3>{esc(x["label"])}</h3><p>{esc(c["title"])} · pp. {esc(x["scope"])}<br>우선 연결 {count}문항</p>')
     if st.button("기출 풀기",key="day"+d,use_container_width=True):go("계획표",x["chapter"],d)
    else:
     box(f'<span class="tag">{d[5:]}</span><h3>{esc(x["label"])}</h3><p>관련 범위 통합 복습</p>')
     if st.button("주간 문제풀이" if x["label"].startswith("Zoom") else "복습하기",key="meet"+d,use_container_width=True):go("계획표",meeting=d)
 box("계획표 메모: 과제 제출 22:00–22:05 · 음성학 Ch 1 Sound Waves 및 p.23 생략. 발표 준비와 Zoom은 관련 챕터 복습으로 연결했습니다.","note")
def show_books():
 st.subheader("원서별 챕터")
 for b,(name,title,emoji) in BOOKS.items():
  box(f'<h3>{emoji} {esc(name)} · {b}</h3><p>{esc(title)}</p>')
  matches=[(k,c) for k,c in CH.items() if c["book"]==b]
  for i in range(0,len(matches),2):
   cols=st.columns(2)
   for col,(k,c) in zip(cols,matches[i:i+2]):
    with col:
     if st.button(f'Ch {c["num"]} · {c["title"]} ({len(c["direct"])}문항)',key="ch"+k,use_container_width=True):go("원서 챕터",k)
def list_questions(ids,related_ids=None,other_ids=None):
 direct=list(dict.fromkeys(ids));related=[i for i in dict.fromkeys(related_ids or []) if i not in direct]
 other=[i for i in dict.fromkeys(other_ids or []) if i not in direct and i not in related]
 allids=direct+related+other
 if not allids:st.info("해당 범위의 기출문제가 아직 없습니다.");return
 if not direct and related:st.info("직접 대응하는 문항을 찾지 못해 인접 개념의 응용 문제만 표시합니다.")
 mode=st.radio("문항 표시",["전체 연결","우선 연결","인접·확장"],horizontal=True,key="list_mode")
 keys=direct if mode=="우선 연결" else (related+other if mode=="인접·확장" else allids)
 c1,c2=st.columns([2,1])
 with c1:qtext=st.text_input("검색",placeholder="연도, 개념, 출제 분야",key="search")
 with c2:sort=st.selectbox("정렬",["연결 우선","최신순","오래된순","미완료 우선"],key="order")
 qtext=qtext.casefold().strip()
 keys=[i for i in keys if i in BY_ID and (not qtext or qtext in (BY_ID[i]["title"]+" "+BY_ID[i]["topic"]+" "+BY_ID[i]["category_name"]).casefold())]
 if sort=="최신순":keys.sort(key=lambda i:-BY_ID[i]["year"])
 if sort=="오래된순":keys.sort(key=lambda i:BY_ID[i]["year"])
 if sort=="미완료 우선":keys.sort(key=lambda i:SS.status.get(i)=="done")
 st.caption(f"{len(keys)}문항 · ○ 미학습  ✓ 완료  ↻ 복습")
 if not keys:st.info("조건에 해당하는 문항이 없습니다.");return
 idx=st.number_input("목록 페이지",min_value=1,max_value=max(1,(len(keys)+19)//20),value=1,key=f'listpage-{hashlib.md5("|".join(keys).encode()).hexdigest()[:12]}')
 visible=keys[(idx-1)*20:idx*20]
 for i in range(0,len(visible),2):
  cols=st.columns(2)
  for col,qid in zip(cols,visible[i:i+2]):
   row=BY_ID[qid];kind="우선 연결" if qid in direct else "관련·응용" if qid in related else "챕터 확장"
   with col:
    if st.button(f'{status_icon(qid)}  {row["title"]}\n\n{row["topic"]} · {kind}',key="question-"+qid,use_container_width=True):
     SS.question=qid;SS.last_list=keys;st.rerun()
def chapter_view():
 k=SS.chapter;c=CH[k];d=next((x for x in SCHEDULE if x["date"]==SS.day),None)
 if st.button("← 목록으로",key="backch"):go(SS.view)
 box(f'{booktag(k)} <span class="tag">Ch {c["num"]}</span><h3>{esc(c["title"])}</h3><p>{esc(d["date"])+" · " if d else ""}pp. {esc(d["scope"] if d else c["pages"])}</p><p><b>핵심 개념</b> · {esc(c["concepts"])}</p>')
 if d and d["focus"] is not None:
  direct=d["focus"];extra=c["direct"]
  box("이 날짜의 세부 범위와 우선 연결한 문항입니다. 챕터의 나머지 문항도 확장 문제로 열 수 있습니다.","note")
 else:direct=c["direct"];extra=[]
 list_questions(direct,c["related"],extra)
def meeting_view():
 m=next(x for x in MEET if x["date"]==SS.meeting)
 if st.button("← 계획표",key="backmeeting"):go("계획표")
 box(f'<h3>{esc(m["label"])}</h3><p>{esc(m["date"])} · {esc(" / ".join(CH[k]["book"]+" Ch "+str(CH[k]["num"]) for k in m["chapters"]))}</p>')
 direct,related,days=meeting_questions(m)
 if m["label"].startswith("Zoom"):
  box("금요일 문제풀이용 · 이번 주 월~목 학습 범위에서 중복 문항을 제거했습니다. 직접 대응 문항이 없거나 부족한 영역은 인접 문제를 별도로 제공합니다.","note")
  if days:
   for d in days:
    c=CH[d["chapter"]];st.caption(f'{d["date"][5:]} · {c["book"]} {d["label"]} · pp. {d["scope"]}')
  if m["date"]=="2027-02-12":st.caption("음성학 발표 준비 범위(ACP Ch 1–5)도 포함")
  if direct and st.button(f"첫 문제부터 순서대로 풀기 · {len(direct)}문항",type="primary",use_container_width=True):
   SS.last_list=direct;SS.question=direct[0];st.rerun()
 list_questions(direct,related)
def question_view():
 q=BY_ID[SS.question]
 if st.button("← 문제 목록",key="backquestion"):SS.question=None;st.rerun()
 box(f'<span class="tag">{esc(q["category_name"])}</span><span class="tag">{status_icon(q["id"])}</span><h2>{esc(q["title"])}</h2><p>{esc(q["category_name"])} · 원문 문제</p>',"questionhead")
 data=qsource(q)
 if data is None:
  st.warning("원본 PDF가 없습니다. 사이드바에서 해당 해설 PDF를 업로드하면 표시됩니다.");st.caption(q["file"]);return
 try:
  for im in material(data,q["page"],tuple(q["bbox"]),tuple(q["extra_pages"])):st.image(im,width="stretch")
 except Exception as e:
  st.error(f"PDF 페이지를 표시하지 못했습니다. 원본 파일을 다시 확인해주세요. ({type(e).__name__})");return
 st.caption(f'문항 출처: 한국교육과정평가원(KICE) · 제공 PDF {q["category_name"]} p.{q["page"]+1} · imyonggichul.net')
 st.text_area("나의 답안 / 메모",value=SS.draft.get(q["id"],""),key="draft-"+q["id"],height=120,on_change=lambda:SS.draft.update({q["id"]:SS["draft-"+q["id"]]}))
 answer_visible=q["id"] in SS.answers
 if st.button("참고답안 숨기기" if answer_visible else "참고답안 및 해설 보기",key="reveal",type="primary",use_container_width=True):
  if answer_visible:SS.answers.discard(q["id"])
  else:SS.answers.add(q["id"])
  st.rerun()
 if answer_visible:
  st.warning("제공 PDF의 AI 참고답안입니다. 평가원의 공식 정답 또는 채점 기준으로 확인된 것은 아닙니다.")
  for im in material(data,q["page"],tuple(q["bbox"]),tuple(q["extra_pages"]),True):st.image(im,width="stretch")
  st.caption("해설 출처: 임용기출.NET · 개인 학습용 참고 해설")
  st.link_button("관련 개념 추가 검색", "https://www.google.com/search?q="+quote_plus(q["title"]+" 영어 임용 "+q["topic"]+" 해설"))
 c1,c2,c3=st.columns(3)
 for col,s,label in [(c1,"done","✓ 완료"),(c2,"review","↻ 다시 보기"),(c3,"","○ 미학습")]:
  with col:
   if st.button(label,key="set"+s,use_container_width=True,type="primary" if SS.status.get(q["id"],"")==s else "secondary"):
    SS.status[q["id"]]=s;st.rerun()
 seq=SS.get("last_list",[]);idx=seq.index(q["id"]) if q["id"] in seq else -1
 if idx>=0:
  prev,mid,nxt=st.columns([1,1,1])
  with prev:
   if st.button("← 이전 문제",disabled=idx==0,use_container_width=True):SS.question=seq[idx-1];st.rerun()
  with mid:st.caption(f"{idx+1} / {len(seq)}")
  with nxt:
   if st.button("다음 문제 →",disabled=idx==len(seq)-1,use_container_width=True):SS.question=seq[idx+1];st.rerun()

with st.sidebar:
 st.header("학습 자료")
 st.caption("개인 학습용 PDF만 사용하세요. 공개 레포지토리에 올리지 마세요.")
 uploaded=st.file_uploader("해설 PDF 올리기 (선택)",type=["pdf"],accept_multiple_files=True)
 for f in uploaded:
  if f.name in {q["file"] for q in DATA}:SS.uploads[f.name]=f.getvalue()
  else:st.warning(f"파일명 불일치: {f.name}")
 st.caption("로컬 data/pdfs 폴더에 원본을 넣어도 됩니다.")
 st.download_button("학습 기록 내보내기",data=json.dumps({"status":SS.status,"draft":SS.draft},ensure_ascii=False),file_name="study_progress.json",mime="application/json",use_container_width=True)
 saved=st.file_uploader("이전 학습 기록 불러오기",type=["json"],key="progress_import")
 if saved and st.button("기록 적용"):
  try:
   rec=json.loads(saved.getvalue());SS.status={k:v for k,v in rec.get("status",{}).items() if k in BY_ID and v in ["done","review",""]};SS.draft={k:str(v) for k,v in rec.get("draft",{}).items() if k in BY_ID};st.success("적용 완료")
  except Exception:st.error("학습 기록 파일을 확인해주세요.")
 st.caption("학습 기록은 현재 세션에 저장되며, 내보낸 JSON으로 복원할 수 있습니다.")

show_header()
if SS.question:question_view()
elif SS.chapter:chapter_view()
elif SS.meeting:meeting_view()
elif SS.view=="계획표":show_calendar()
elif SS.view=="원서 챕터":show_books()
elif SS.view=="전체 기출":
 st.subheader("전체 기출문제")
 categories=st.multiselect("출제 분야",[v for v in dict.fromkeys(q["category_name"] for q in DATA)],default=[])
 list_questions([q["id"] for q in DATA if not categories or q["category_name"] in categories])
elif SS.view=="복습함":
 st.subheader("다시 볼 문제")
 list_questions([q["id"] for q in DATA if SS.status.get(q["id"])=="review"])
