"""Load a prebuilt Friday PDF without needing any original exam PDF at runtime."""
from pathlib import Path
import re
import zipfile
import fitz
from weekly_sets import WEEKLY, question_ids, build_pdf

ROOT = Path(__file__).resolve().parent

def filename(day: str) -> str:
    if day not in WEEKLY:
        raise ValueError("Not a scheduled Friday")
    return f"Zoom_{day}_6_questions.pdf"

def validate_weekly_pdf(day: str, raw: bytes) -> bytes:
    """Verify the date and all six selected question IDs in sequence."""
    expected = question_ids(day)
    numbers = []
    with fitz.open(stream=raw, filetype="pdf") as doc:
        for page in doc:
            text = page.get_text()
            m = re.search(r"FRIDAY STUDY\s*/\s*(\d{4}-\d{2}-\d{2})\s*/\s*Q(\d{2})", text)
            if not m or m[1] != day:
                raise ValueError("Wrong Friday or invalid PDF header")
            n = int(m[2])
            if n < 1 or n > 6 or not re.search(r"\b"+re.escape(expected[n-1])+r"\b", text):
                raise ValueError("Unexpected question in packet")
            numbers.append(n)
    if list(dict.fromkeys(numbers)) != list(range(1,7)) or numbers != sorted(numbers):
        raise ValueError("The packet must contain exactly the six selected questions")
    return raw

def load_weekly_pdf(day, by_id=None, get_source=None, root=ROOT):
    """Prefer the deployment bundle; fall back to standalone file or original data."""
    root = Path(root)
    name = filename(day)
    bundle = root / "weekly_assets.zip"
    standalone = root / "data" / "weekly_pdfs" / name
    errors = []
    if bundle.is_file():
        try:
            with zipfile.ZipFile(bundle) as archive:
                return validate_weekly_pdf(day, archive.read(name))
        except (OSError, KeyError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
            errors.append(exc)
    if standalone.is_file():
        try:
            return validate_weekly_pdf(day, standalone.read_bytes())
        except (OSError, ValueError, RuntimeError) as exc:
            errors.append(exc)
    if by_id is not None and get_source is not None:
        try:
            return validate_weekly_pdf(day, build_pdf(day, by_id, get_source))
        except FileNotFoundError as exc:
            errors.append(exc)
    raise FileNotFoundError(f"Missing or invalid asset: {name}. Add weekly_assets.zip to the private app repository.") from (errors[-1] if errors else None)
