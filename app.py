from pathlib import Path
import json, html, re, hashlib, os, calendar, hmac
from datetime import date, timedelta
from urllib.parse import quote_plus
import fitz
import streamlit as st
from storage import Store, MEMBERS, now_seoul, stamp, submission_state, MAX_BYTES
from weekly_sets import WEEKLY, question_ids
from weekly_download import load_weekly_pdf, filename as weekly_filename

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="세 사람의 임용 스터디",page_icon="🌷",layout="wide",initial_sidebar_state="collapsed")
DATA=json.loads((ROOT/"data/questions.json").read_text(encoding="utf-8"))
PLAN=json.loads((ROOT/"data/plan.json").read_text(encoding="utf-8"))
CH=PLAN["chapters"]; SCHEDULE=PLAN["schedule"]; MEET=PLAN["meetings"]
BY_ID={q["id"]:q for q in DATA}
BOOKS={"PLLT":("영교론","Principles of Language Learning and Teaching · 6th","📘"),"TBP":("교방론","Teaching by Principles · 4th","📗"),"ACP":("음성학","A Course in Phonetics · 7th","📙"),"CLA":("영어학","Contemporary Linguistic Analysis · 9th","📕")}
for k,v in {"view":"계획표","month":"01","chapter":None,"day":None,"meeting":None,"question":None,"answers":set(),"status":{},"draft":{},"uploads":{},"member":None,"selected_pdf":None}.items():
    if k not in st.session_state:st.session_state[k]=v
SS=st.session_state
def config(key,default=None):
 try:return st.secrets.get(key,os.getenv(key,default))
 except Exception:return os.getenv(key,default)
DB_URL=config("DATABASE_URL")
PIN_MAP=config("MEMBER_PINS",{})
if isinstance(PIN_MAP,str):
 try:PIN_MAP=json.loads(PIN_MAP)
 except Exception:PIN_MAP={}
PIN_ENABLED=bool(PIN_MAP)
PIN_VALID=all(str(PIN_MAP.get(n,"")).strip() for n in MEMBERS) if PIN_ENABLED else not DB_URL
@st.cache_resource
def get_store(path,url):return Store(path,url)
try:
 STORE=get_store(str(config("SUBMISSIONS_DB_PATH",ROOT/"data/local_submissions.sqlite3")),DB_URL)
except Exception:
 STORE=None
STUDY_BY_DATE={x["date"]:x for x in SCHEDULE}
MEET_BY_DATE={x["date"]:x for x in MEET}
AVATARS={"민채":"🐰","주원":"🐻","든님":"🐱"}

def esc(x):return html.escape(str(x))
def box(body,cls="panel"):st.markdown(f'<div class="{cls}">{body}</div>',unsafe_allow_html=True)
st.markdown("""
<style>
:root{color-scheme:light}
.stApp{background:#fff9f8;color:#3d344c;font-family:"Pretendard","Noto Sans KR",Arial,sans-serif}
[data-testid="stHeader"]{background:rgba(255,249,248,.96)}
.block-container{max-width:1050px;padding:1.6rem 1.6rem 4rem}
h1,h2,h3,p,label,div[data-testid="stMarkdownContainer"]{color:#3d344c}
.hero{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:17px 22px;border-radius:23px;background:#fff;border:1px solid #efdee7;box-shadow:0 4px 15px #6d4a7610;margin-bottom:10px}
.hero h1{font-size:clamp(21px,4vw,30px);margin:0;letter-spacing:-1.2px;color:#584471;font-weight:850}
.hero p{font-size:13px;color:#85758c;margin:5px 0 0}
.hero .friends{display:flex;gap:5px;align-items:center}
.hero .face{font-size:27px;width:46px;height:46px;border-radius:50%;display:grid;place-items:center;background:#f3e9fc;box-shadow:0 2px 0 #e7d9f2}
.hero .face:nth-child(2){background:#fff0d8;box-shadow:0 2px 0 #f4dfbe}
.hero .face:nth-child(3){background:#e3f4e9;box-shadow:0 2px 0 #d1e8d9}
.panel{background:#fff;border:1px solid #eadfe8;border-radius:18px;padding:17px 20px;margin:5px 0 10px;box-shadow:0 3px 10px #6d4a760b}
.panel h3{font-size:19px;margin:3px 0 5px;line-height:1.4}
.panel p{font-size:14px;color:#756783;margin:5px 0;line-height:1.6}
.tag{display:inline-block;padding:3px 9px;border-radius:10px;background:#f2ebfa;color:#634c83;font-weight:700;font-size:12px;margin-right:5px}
.tag.pllt,.legend.pllt{background:#f0e5fc;color:#63468b}.tag.tbp,.legend.tbp{background:#dff2e6;color:#386852}.tag.acp,.legend.acp{background:#ffe9d2;color:#855b32}.tag.cla,.legend.cla{background:#fce0ed;color:#913c68}.legend.zoom{background:#dfeaff;color:#4165a0}
.tag.done{background:#d9f1e2;color:#206542}.tag.review{background:#fff1d2;color:#845400}
.legendrow{display:flex;flex-wrap:wrap;gap:5px;margin:1px 0 13px}
.legend{font-size:12px;border-radius:9px;padding:4px 9px;font-weight:700}
.monthtitle{font-size:26px;font-weight:850;text-align:center;color:#594475;line-height:44px;letter-spacing:-.5px}
.weekday{text-align:center;font-size:12px;font-weight:800;color:#83728f;padding:2px 0}
.weekday.sun{color:#cc6b83}.weekday.sat{color:#718abd}
.dayempty{border:1px solid #f2e7ee;border-radius:12px;background:#fffdfd;min-height:84px;padding:10px;color:#afa0b1;font-size:13px;font-weight:700}
.dayempty.outside{opacity:.35;background:transparent;border-color:transparent}
.note{border-left:4px solid #c0a0e6;background:#f5edfc;border-radius:11px;padding:13px 16px;font-size:14px;color:#5c4878;margin:8px 0;line-height:1.65}
.questionhead{border-left:5px solid #b292d6;background:white;border-radius:13px;padding:14px 18px;margin:10px 0}
.questionhead h2{margin:4px 0;font-size:22px;line-height:1.4}
.membercard{border-radius:17px;background:white;border:1px solid #eadfe8;padding:15px 12px;text-align:center;min-height:132px}
.membercard .animal{font-size:30px;line-height:1.3}.membercard .name{font-weight:800;font-size:16px;margin:3px}
.membercard small{font-size:12px;color:#8b7a91;display:block;margin-top:7px}
.pill{font-weight:750;font-size:12px;display:inline-block;border-radius:12px;padding:4px 10px;background:#f2edf4;color:#85758b}
.pill.ok{background:#dcf4e5;color:#31704b}.pill.late{background:#ffedd5;color:#9b5a12}.pill.missing{background:#fce0e7;color:#a04463}
.deadline{background:#fff3d9;border:1px solid #f2e0bc;border-radius:13px;padding:11px 15px;color:#7e5d37;font-size:14px;margin:7px 0 13px}
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button{border-radius:12px!important;border:1px solid #e4d7e9!important;background:#fff!important;color:#594475!important;font-weight:700!important;min-height:42px;white-space:pre-line;line-height:1.35;box-shadow:0 2px 5px #6d4a760d}
[data-testid="stButton"] button:hover{border-color:#c09bdd!important;background:#f4eafe!important}
[data-testid="stButton"] button[kind="primary"],[data-testid="stDownloadButton"] button[kind="primary"]{background:#9474c4!important;color:white!important;border-color:#9474c4!important}
[data-testid="stButton"] button p{color:inherit!important}
[class*="st-key-cal_pllt_"] button{background:#f0e5fc!important;border-color:#e6d5fa!important;color:#63468b!important}
[class*="st-key-cal_tbp_"] button{background:#dff2e6!important;border-color:#d1ebdb!important;color:#386852!important}
[class*="st-key-cal_acp_"] button{background:#ffe9d2!important;border-color:#f6dfc4!important;color:#855b32!important}
[class*="st-key-cal_cla_"] button{background:#fce0ed!important;border-color:#f6d1e4!important;color:#913c68!important}
[class*="st-key-cal_zoom_"] button{background:#dfeaff!important;border-color:#d2e1f8!important;color:#4165a0!important}
[class*="st-key-cal_prep_"] button{background:#f8ebcf!important;border-color:#f0dfb9!important;color:#886637!important}
.st-key-cal_grid [data-testid="stButton"] button{min-height:84px;font-size:13px;padding:6px 3px;line-height:1.25;white-space:pre-line}
.st-key-cal_grid [data-testid="stHorizontalBlock"]{gap:6px;flex-wrap:nowrap}
.st-key-cal_grid [data-testid="stColumn"]{min-width:0!important;flex:1 1 0!important;width:0!important}
.st-key-cal_grid [data-testid="stVerticalBlock"]{gap:3px}
.st-key-cal_grid [data-testid="stMarkdownContainer"] p{margin:0}
[data-testid="stImage"] img{background:white;border-radius:10px;border:1px solid #eadfe8}
[data-testid="stExpander"]{border-radius:14px;background:#fff}
[data-testid="stTextArea"] textarea,[data-testid="stTextInput"] input{background:#fff;color:#3d344c}
footer{visibility:hidden}
@media(max-width:640px){.block-container{padding:1rem .55rem 3rem}.hero{padding:12px}.hero .face{font-size:19px;width:30px;height:30px}.hero p{font-size:11px}.panel{padding:13px}.st-key-cal_grid [data-testid="stHorizontalBlock"]{gap:3px}.st-key-cal_grid [data-testid="stButton"] button{min-height:70px;padding:2px;font-size:10px}.dayempty{min-height:70px;padding:5px;font-size:11px}.monthtitle{font-size:21px}.weekday{font-size:10px}}
</style>
""",unsafe_allow_html=True)
def go(v,chapter=None,day=None,meeting=None):
 SS.view=v;SS.chapter=chapter;SS.day=day;SS.meeting=meeting;SS.question=None;SS.selected_pdf=None;st.rerun()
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
 box('<div><h1>🌷 세 사람의 임용 스터디</h1><p>2027 · 1–2월</p></div><div class="friends"><span class="face">🐰</span><span class="face">🐻</span><span class="face">🐱</span></div>',"hero")
 if not PIN_VALID:
  st.error("공유 서버는 세 멤버의 MEMBER_PINS 설정이 필요합니다.")
 elif PIN_ENABLED:
  if SS.member:
   c1,c2=st.columns([3,1])
   with c1:st.caption(f"{AVATARS[SS.member]} {SS.member} 로그인 중")
   with c2:
    if st.button("로그아웃",key="logout"):SS.member=None;SS.selected_pdf=None;st.rerun()
  else:
   with st.expander("🔐 멤버 로그인",expanded=True):
    with st.form("login"):
     member=st.selectbox("이름",MEMBERS)
     pin=st.text_input("개인 비밀번호",type="password")
     if st.form_submit_button("로그인",type="primary"):
      expected=str(PIN_MAP.get(member,""))
      if expected and hmac.compare_digest(pin.encode("utf-8"),expected.encode("utf-8")):SS.member=member;st.rerun()
      else:st.error("비밀번호가 올바르지 않습니다.")
 else:
  selected=st.radio("멤버 선택",MEMBERS,index=MEMBERS.index(SS.member) if SS.member in MEMBERS else None,format_func=lambda n:f"{AVATARS[n]} {n}",horizontal=True,key="member_radio")
  if selected!=SS.member:SS.member=selected;SS.selected_pdf=None
 nav=st.columns(4)
 for c,v,label in zip(nav,["계획표","원서 챕터","전체 기출","복습함"],["📅 달력","📚 원서","📝 기출","♡ 복습"]):
  with c:
   if st.button(label,key="nav"+v,type="primary" if SS.view==v else "secondary",use_container_width=True):go(v)

def allowed():
 return PIN_VALID and (not PIN_ENABLED or SS.member in MEMBERS)

def show_calendar():
 c1,c2,c3=st.columns([1,2.5,1])
 with c1:
  if st.button("‹ 1월",key="month01",disabled=SS.month=="01",use_container_width=True):SS.month="01";st.rerun()
 with c2:box(f'2027년 {int(SS.month)}월',"monthtitle")
 with c3:
  if st.button("2월 ›",key="month02",disabled=SS.month=="02",use_container_width=True):SS.month="02";st.rerun()
 box('<span class="legend pllt">📘 영교론</span><span class="legend tbp">📗 교방론</span><span class="legend acp">🎧 음성학</span><span class="legend cla">📕 영어학</span><span class="legend zoom">🎥 Zoom</span>',"legendrow")
 rows=[]
 if STORE and allowed():
  try:rows=STORE.list_month("2027-"+SS.month)
  except Exception:st.warning("제출 현황을 불러오지 못했습니다. 잠시 후 새로고침해 주세요.")
 counts={}
 for r in rows:counts.setdefault(r["study_date"],[]).append(r)
 month=int(SS.month)
 with st.container(key="cal_grid"):
  for col,label,idx in zip(st.columns(7),["일","월","화","수","목","금","토"],range(7)):
   with col:box(label,"weekday "+("sun" if idx==0 else "sat" if idx==6 else ""))
  for week in calendar.Calendar(firstweekday=6).monthdatescalendar(2027,month):
   for col,dd in zip(st.columns(7),week):
    with col:
     ds=dd.isoformat()
     if dd.month!=month:box(str(dd.day),"dayempty outside");continue
     if ds in STUDY_BY_DATE:
      d=STUDY_BY_DATE[ds];c=CH[d["chapter"]];b=c["book"]
      compact=(f"Ch{c['num']}" if b!="CLA" else {"C2":"Phonetics","C3":"Phonology","C4":"Morphology","C5":d["label"],"C6":d["label"]}[d["chapter"]])
      submitted=len(counts.get(ds,[]));has_late=any(submission_state(r,ds)=="지각" for r in counts.get(ds,[]))
      emoji={"PLLT":"📘","TBP":"📗","ACP":"🎧","CLA":"📕"}[b]
      label=f"{dd.day}\n{emoji} {compact}\n"+(f"{submitted}/3"+(" ⏰" if has_late else "") if allowed() else "🔒")
      if st.button(label,key=f"cal_{b.lower()}_{ds}",use_container_width=True):go("계획표",d["chapter"],ds)
     elif ds in MEET_BY_DATE:
      m=MEET_BY_DATE[ds];zoom=ds in WEEKLY
      label=f"{dd.day}\n"+("🎥 Zoom\n6문제" if zoom else "🎤 발표 준비")
      if st.button(label,key=f"cal_{'zoom' if zoom else 'prep'}_{ds}",use_container_width=True):go("계획표",meeting=ds)
     else:box(str(dd.day),"dayempty")
 st.caption("날짜를 누르면 학습 범위와 PDF 제출함이 열립니다. · 마감 22:05 (한국 서울 기준 KST)")
 st.caption("🎥 금요일: 주간 선별 기출 6문제 · ⏰ 지각 제출 포함")
 if not STORE:st.warning("제출 저장소에 연결하지 못했습니다. 설정을 확인해 주세요.")

def submission_panel(day):
 st.markdown("### 📎 요약본 제출함")
 if not allowed():st.info("멤버 로그인 후 제출 및 열람할 수 있어요.");return
 if not STORE:st.error("제출 저장소에 연결할 수 없습니다.");return
 try:rows=STORE.day(day)
 except Exception:st.error("제출 현황을 불러오지 못했습니다.");return
 now=now_seoul()
 box(f'⏰ <b>{day[5:]} 22:05까지</b> · 서울 시간(KST)<br><small>현재 {now.strftime("%Y-%m-%d %H:%M:%S")} · 22:06부터 지각</small>',"deadline")
 c1,c2,c3=st.columns(3)
 for col,n in zip((c1,c2,c3),MEMBERS):
  r=rows.get(n);state=submission_state(r,day,now)
  cls={"제출 완료":"ok","지각":"late","미제출":"missing","제출 전":""}[state]
  when=stamp(r["submitted_at"]).strftime("%m/%d %H:%M:%S") if r else "아직 파일 없음"
  with col:
   box(f'<div class="animal">{AVATARS[n]}</div><div class="name">{n}</div><span class="pill {cls}">{state}</span><small>{when}</small>',"membercard")
   if r and st.button("PDF 열람",key=f"read-{day}-{n}",use_container_width=True):SS.selected_pdf=(day,n)
 if SS.member:
  own=rows.get(SS.member)
  with st.form(f"submit-{day}-{SS.member}",clear_on_submit=True):
   st.markdown(f"**{AVATARS[SS.member]} {SS.member} 요약본**")
   upload=st.file_uploader("PDF 파일 (최대 20MB)",type=["pdf"],key=f"up-{day}-{SS.member}")
   if own:st.caption("다시 제출하면 최신 파일로 교체되며, 교체 시각을 기준으로 지각 여부를 표시합니다.")
   if st.form_submit_button("PDF 다시 제출" if own else "PDF 제출하기",type="primary",use_container_width=True):
    if upload is None:st.warning("먼저 PDF 파일을 선택하세요.")
    else:
     try:
      row=STORE.submit(day,SS.member,upload.name,upload.getvalue())
      SS.submit_notice=f"{SS.member} · {submission_state(row,day)}"
      st.rerun()
     except ValueError as e:st.error(str(e))
     except Exception:st.error("저장에 실패했습니다. 연결을 확인하고 다시 시도해 주세요.")
 else:st.info("상단에서 본인의 이름을 선택한 뒤 제출해 주세요.")
 if SS.get("submit_notice"):
  st.success(SS.pop("submit_notice"))
 if st.button("↻ 제출 현황 새로고침",key="refresh-"+day,use_container_width=True):st.rerun()
 if SS.selected_pdf and SS.selected_pdf[0]==day:
  n=SS.selected_pdf[1]
  try:r=STORE.load(day,n)
  except Exception:r=None;st.error("PDF를 불러오지 못했습니다.")
  if r:
   st.markdown(f"#### {AVATARS[n]} {n} · 제출 PDF")
   st.caption(f'{r["filename"]} · {r["page_count"]}페이지 · 최초 제출 {stamp(r["first_submitted_at"]).strftime("%m/%d %H:%M:%S")}')
   raw=bytes(r["pdf"])
   st.download_button("⬇ 제출 PDF 다운로드",raw,file_name=r["filename"],mime="application/pdf",key=f"download-{day}-{n}",use_container_width=True)
   page=st.number_input("미리보기 페이지",min_value=1,max_value=r["page_count"],value=1,key=f"preview-{day}-{n}-{r['submitted_at']}")
   try:
    with fitz.open(stream=raw,filetype="pdf") as pdf:st.image(pdf[page-1].get_pixmap(matrix=fitz.Matrix(1.6,1.6),alpha=False).tobytes("png"),width="stretch")
   except Exception:st.warning("미리보기 실패. PDF 파일을 다운로드하여 확인하세요.")
   if st.button("미리보기 닫기",key="close-preview"):SS.selected_pdf=None;st.rerun()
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
 if d:
  submission_panel(d["date"])
  if allowed():
   with st.expander("📝 해당 챕터 기출문제 보기"):list_questions(direct,c["related"],extra)
 elif allowed():list_questions(direct,c["related"],extra)
def meeting_view():
 m=MEET_BY_DATE[SS.meeting];day=m["date"]
 if st.button("← 달력",key="backmeeting"):go("계획표")
 if day not in WEEKLY:
  box(f'<span class="tag">🎤 {day[5:]}</span><h3>{esc(m["label"])}</h3><p>{esc(" / ".join(CH[k]["book"]+" Ch "+str(CH[k]["num"]) for k in m["chapters"]))}</p>')
  submission_panel(day)
  with st.expander("관련 기출"):
   list_questions([q for k in m["chapters"] for q in CH[k]["direct"]],[q for k in m["chapters"] for q in CH[k]["related"]])
  return
 w=WEEKLY[day];six=question_ids(day)
 box(f'<span class="tag">🎥 {day[5:]} 금요일</span><h3>Zoom 주간 기출 6문제</h3><p>{esc(w["scope"])}</p><p>{esc(w["note"])}</p>')
 if not allowed():st.info("멤버 로그인 후 기출 PDF를 열람할 수 있습니다.");return
 try:
  problem_pdf=load_weekly_pdf(day,BY_ID,qsource,ROOT)
  st.download_button(
   label="📥 이번 주 6문제 PDF 다운로드",
   data=problem_pdf,
   file_name=weekly_filename(day),
   mime="application/pdf",
   key=f"weekly_pdf_{day}",
   on_click="ignore",
   type="primary",
   use_container_width=True,
  )
  st.caption(f"{day[5:]} 금요일 · 문제 6개 / 해설 제외 · PDF {len(problem_pdf)/1024:.0f} KB")
 except FileNotFoundError:
  st.error("주간 PDF 자료 파일(weekly_assets.zip)이 배포 폴더에 없습니다. 수정본의 파일을 app.py와 같은 위치에 넣어 주세요.")
 except Exception as e:
  st.error(f"주간 PDF를 열지 못했습니다. 자료 파일을 확인해 주세요. ({type(e).__name__})")
 if st.button("▶ 첫 문제부터 풀기",key="firstweek",use_container_width=True):
  SS.last_list=six;SS.question=six[0];st.rerun()
 count=0
 for group,ids in w["groups"]:
  st.markdown(f"#### {group} · 3문제")
  for qid in ids:
   count+=1;q=BY_ID[qid]
   if st.button(f"{count}. {q['title']}  {status_icon(qid)}",key="weekly-"+qid,use_container_width=True):
    SS.last_list=six;SS.question=qid;st.rerun()
 st.caption("문제 PDF에는 해설이 들어가지 않습니다. 앱에서 문항을 열고 해설 보기 버튼을 누르세요.")
def question_view():
 if not allowed():st.info("멤버 로그인 후 열람할 수 있습니다.");return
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
 st.caption("공유 DB: PostgreSQL" if DB_URL else "저장소: 로컬 SQLite (같은 실행 서버에서 공유)")
 if not PIN_ENABLED:st.caption("이름 선택 방식입니다. 온라인 공유 시 비밀번호를 설정하세요.")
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
elif SS.view=="원서 챕터":
 if allowed():show_books()
 else:st.info("멤버 로그인 후 열람할 수 있습니다.")
elif SS.view=="전체 기출":
 if not allowed():st.info("멤버 로그인 후 열람할 수 있습니다.");st.stop()
 st.subheader("전체 기출문제")
 categories=st.multiselect("출제 분야",[v for v in dict.fromkeys(q["category_name"] for q in DATA)],default=[])
 list_questions([q["id"] for q in DATA if not categories or q["category_name"] in categories])
elif SS.view=="복습함":
 if not allowed():st.info("멤버 로그인 후 열람할 수 있습니다.");st.stop()
 st.subheader("다시 볼 문제")
 list_questions([q["id"] for q in DATA if SS.status.get(q["id"])=="review"])
