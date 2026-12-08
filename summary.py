"""Short, offline job-description summaries for the Job Board: what the role is,
years asked for, and which of its skills your resume has."""
import re

import ats
from jobs import strip_html

# Headings that usually start the "what you'll do" part of a JD.
_DUTY_HEADINGS = re.compile(
    r"(responsibilit|what you.?ll do|what you will do|the role|your role|role overview|"
    r"about the role|job description|key duties|you will|in this role)", re.I)
# Headings for parts that aren't about the job itself.
_SKIP_HEADINGS = re.compile(
    r"^(about (us|the company|[A-Z][\w&. ]+)$|who we are|benefits|perks|why join|what we offer|"
    r"equal opportunity|eeo)", re.I)
_YEARS = re.compile(r"(\d{1,2})\s*(?:\+|plus)?\s*(?:-|–|to)?\s*(\d{1,2})?\s*\+?\s*years?", re.I)

MAX_POINTS = 3
MAX_POINT_LEN = 160


def years_required(text: str) -> str:
    """'5+ yrs' or '4-7 yrs' from the first years-of-experience mention, else ''."""
    for m in _YEARS.finditer(text):
        lo, hi = int(m.group(1)), m.group(2)
        window = text[m.end():m.end() + 60].lower()
        if lo > 20 or "experience" not in window and "exp" not in window:
            continue
        return f"{lo}-{hi} yrs" if hi and int(hi) > lo else f"{lo}+ yrs"
    return ""


def _points(text: str) -> list:
    """Up to MAX_POINTS short lines describing the work, preferring the duties section."""
    lines = [l.strip(" -•*\t") for l in text.splitlines()]
    lines = [l for l in lines if l]
    start = next((i + 1 for i, l in enumerate(lines) if len(l) < 60 and _DUTY_HEADINGS.search(l)), 0)
    points = []
    for line in lines[start:]:
        if len(line) < 60 and _SKIP_HEADINGS.search(line):
            if points:
                break
            continue
        if len(line) < 25:          # headings, labels
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            if len(sentence) >= 25:
                points.append(sentence if len(sentence) <= MAX_POINT_LEN else sentence[:MAX_POINT_LEN - 1].rstrip() + "…")
                break
        if len(points) >= MAX_POINTS:
            break
    return points


def summarize(description: str, resume_skills: set) -> dict:
    """{'points': [...], 'years': '5+ yrs', 'have': [...], 'missing': [...]} for one job."""
    text = strip_html(description or "")
    skills = sorted(ats.find_skills(text).items(), key=lambda kv: -kv[1])
    names = [s for s, _ in skills]
    return {
        "points": _points(text),
        "years": years_required(text),
        "have": [s for s in names if s in resume_skills][:8],
        "missing": [s for s in names if s not in resume_skills][:6],
    }
