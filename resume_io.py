"""Read resumes from PDF/DOCX/TXT and export text to ATS-friendly .docx."""
import io
import re

from docx import Document
from docx.shared import Pt
from pypdf import PdfReader


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        # Some PDFs (e.g. from Word with tight kerning) lose every space in the default mode,
        # which hides multi-word skills like "Apache Spark". Layout mode keeps them.
        if text and text.count(" ") < len(text) / 20:
            text = "\n".join(page.extract_text(extraction_mode="layout") or "" for page in reader.pages)
            text = "\n".join(re.sub(r"[ \t]{2,}", " ", line).strip() for line in text.splitlines())
    elif name.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:  # many resume templates put content in tables
            for row in table.rows:
                parts.append(" | ".join(c.text for c in row.cells))
        text = "\n".join(parts)
    else:
        text = data.decode("utf-8", errors="ignore")
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _is_heading(line: str) -> bool:
    s = line.strip()
    return bool(s) and len(s) < 45 and (s.isupper() or s.startswith("#")) and not s.startswith("-")


def to_docx(text: str) -> bytes:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if _is_heading(line):
            p = doc.add_paragraph()
            run = p.add_run(line.lstrip("# ").upper())
            run.bold = True
            run.font.size = Pt(12)
        elif re.match(r"^\s*[-•*]\s+", line):
            doc.add_paragraph(re.sub(r"^\s*[-•*]\s+", "", line), style="List Bullet")
        else:
            doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
