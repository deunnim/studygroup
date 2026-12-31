"""Shared study submissions. SQLite for one persistent host; PostgreSQL for hosted teams."""
from pathlib import Path
from datetime import datetime, date, time, timezone
from zoneinfo import ZoneInfo
import sqlite3
import fitz

SEOUL = ZoneInfo("Asia/Seoul")
MEMBERS = ("민채", "주원", "든님")
MAX_BYTES = 20 * 1024 * 1024

def now_seoul():
    return datetime.now(SEOUL)

def deadline(day):
    return datetime.combine(date.fromisoformat(day), time(22, 6), SEOUL)

def stamp(value):
    return datetime.fromisoformat(value).astimezone(SEOUL)

def submission_state(row, day, now=None):
    now = now or now_seoul()
    if row:
        return "지각" if stamp(row["submitted_at"]) >= deadline(day) else "제출 완료"
    return "미제출" if now >= deadline(day) else "제출 전"

def validate_pdf(data):
    if not data or len(data)>MAX_BYTES:
        raise ValueError("PDF 용량은 20MB 이하여야 합니다.")
    try:
        with fitz.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass or not doc.is_pdf or doc.page_count < 1:
                raise ValueError("암호가 없고 열 수 있는 PDF만 제출할 수 있습니다.")
            doc[0].get_pixmap(matrix=fitz.Matrix(.3,.3), alpha=False)
            return doc.page_count
    except ValueError: raise
    except Exception as e: raise ValueError("PDF 파일을 열 수 없습니다.") from e

class Store:
    def __init__(self, path, url=None):
        self.path=Path(path);self.url=url
        if not url:self.path.parent.mkdir(parents=True,exist_ok=True)
        self.init()
    def connect(self):
        if self.url:
            import psycopg
            from psycopg.rows import dict_row
            return psycopg.connect(self.url, row_factory=dict_row,connect_timeout=10)
        con=sqlite3.connect(str(self.path),timeout=15)
        con.row_factory=sqlite3.Row
        return con
    def sql(self,query):
        return query.replace("?", "%s") if self.url else query
    def init(self):
        typ="BYTEA" if self.url else "BLOB"
        con=self.connect()
        try:
            if not self.url:con.execute("PRAGMA journal_mode=WAL")
            con.execute(f"""CREATE TABLE IF NOT EXISTS study_submissions (
              study_date TEXT NOT NULL, member TEXT NOT NULL,
              filename TEXT NOT NULL, pdf {typ} NOT NULL, page_count INTEGER NOT NULL,
              first_submitted_at TEXT NOT NULL, submitted_at TEXT NOT NULL,
              PRIMARY KEY (study_date,member)
            )""")
            con.commit()
        finally:con.close()
    def list_month(self,month):
        con=self.connect()
        try:
            rows=con.execute(self.sql("""SELECT study_date,member,filename,page_count,first_submitted_at,submitted_at
                FROM study_submissions WHERE study_date LIKE ? ORDER BY study_date,member"""),(month+"%",)).fetchall()
            return [dict(r) for r in rows]
        finally:con.close()
    def day(self,day):
        return {r["member"]:r for r in self.list_month(day) if r["study_date"]==day}
    def load(self,day,member):
        con=self.connect()
        try:
            r=con.execute(self.sql("SELECT * FROM study_submissions WHERE study_date=? AND member=?"),(day,member)).fetchone()
            return dict(r) if r else None
        finally:con.close()
    def submit(self,day,member,filename,data,now=None):
        if member not in MEMBERS:raise ValueError("등록된 멤버를 선택해 주세요.")
        date.fromisoformat(day)
        pages=validate_pdf(data)
        # The real server timestamp is captured after file validation.
        utc=(now or now_seoul()).astimezone(timezone.utc).isoformat(timespec="microseconds")
        filename=Path(filename.replace("\\","/")).name[:200] or "summary.pdf"
        con=self.connect()
        try:
            con.execute(self.sql("""INSERT INTO study_submissions
               (study_date,member,filename,pdf,page_count,first_submitted_at,submitted_at)
               VALUES (?,?,?,?,?,?,?)
               ON CONFLICT (study_date,member) DO UPDATE SET
               filename=excluded.filename,pdf=excluded.pdf,page_count=excluded.page_count,submitted_at=excluded.submitted_at"""),
               (day,member,filename,data,pages,utc,utc))
            con.commit()
        finally:con.close()
        return self.day(day)[member]
