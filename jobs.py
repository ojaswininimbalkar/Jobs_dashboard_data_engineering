"""Daily job finder: pulls data-engineering roles from free job APIs, filters them to
your preferences (salary, seniority, remote/hybrid, location eligibility), scores
them and stores them in SQLite so each day's finds are kept.

Run standalone (e.g. from Task Scheduler):  python jobs.py --fetch
"""
import argparse
import html
import json
import re
import sqlite3
import time
from datetime import datetime, timezone
from urllib.parse import quote_plus

import requests

import ats
from config import DB_PATH, load_profile, load_resume

HEADERS = {"User-Agent": "Mozilla/5.0 (JobsApply personal job finder)"}
TIMEOUT = 30


# ---------------------------------------------------------------- storage

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY, source TEXT, title TEXT, company TEXT, location TEXT,
        work_mode TEXT, salary_text TEXT, salary_min_lpa REAL, salary_max_lpa REAL,
        url TEXT, posted_at TEXT, description TEXT, is_senior INTEGER, score INTEGER,
        first_seen TEXT, last_seen TEXT, status TEXT DEFAULT 'new', notes TEXT DEFAULT '')""")
    conn.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
    return conn


def get_meta(key, default=None):
    with db() as conn:
        row = conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def set_meta(key, value):
    with db() as conn:
        conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES(?, ?)", (key, value))


def list_jobs():
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM jobs ORDER BY first_seen DESC, score DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_job(job_id):
    with db() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    return dict(row) if row else None


def update_job(job_id, status=None, notes=None):
    with db() as conn:
        if status is not None:
            conn.execute("UPDATE jobs SET status=? WHERE id=?", (status, job_id))
        if notes is not None:
            conn.execute("UPDATE jobs SET notes=? WHERE id=?", (notes, job_id))


def upsert(jobs):
    today = datetime.now().strftime("%Y-%m-%d")
    new = 0
    with db() as conn:
        for j in jobs:
            exists = conn.execute("SELECT 1 FROM jobs WHERE id=?", (j["id"],)).fetchone()
            if exists:
                conn.execute(
                    """UPDATE jobs SET title=?, company=?, location=?, work_mode=?, salary_text=?,
                       salary_min_lpa=?, salary_max_lpa=?, url=?, posted_at=?, description=?,
                       is_senior=?, score=?, last_seen=? WHERE id=?""",
                    (j["title"], j["company"], j["location"], j["work_mode"], j["salary_text"],
                     j["salary_min_lpa"], j["salary_max_lpa"], j["url"], j["posted_at"],
                     j["description"], j["is_senior"], j["score"], today, j["id"]))
            else:
                new += 1
                conn.execute(
                    """INSERT INTO jobs (id, source, title, company, location, work_mode, salary_text,
                       salary_min_lpa, salary_max_lpa, url, posted_at, description, is_senior, score,
                       first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (j["id"], j["source"], j["title"], j["company"], j["location"], j["work_mode"],
                     j["salary_text"], j["salary_min_lpa"], j["salary_max_lpa"], j["url"],
                     j["posted_at"], j["description"], j["is_senior"], j["score"], today, today))
    return new


# ---------------------------------------------------------------- helpers

def strip_html(text):
    text = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", text or "", flags=re.I)
    text = re.sub(r"<li[^>]*>", "\n- ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def to_iso(value):
    if value in (None, "", 0):
        return ""
    try:
        if isinstance(value, (int, float)) or str(value).isdigit():
            return datetime.fromtimestamp(int(value), tz=timezone.utc).strftime("%Y-%m-%d")
        return str(value)[:10]
    except (ValueError, OSError):
        return ""


def to_lpa(amount, currency, period, fx):
    """Convert a salary figure to INR lakhs per annum."""
    if not amount:
        return None
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return None
    period = (period or "year").lower()
    if period.startswith("hour"):
        amount *= 2000
    elif period.startswith("month"):
        amount *= 12
    elif period.startswith("week"):
        amount *= 50
    rate = fx.get((currency or "USD").upper(), fx.get("USD", 88))
    return round(amount * rate / 100000, 1)


def parse_salary_text(text, fx):
    """Parse strings like '$120k - $150k', '€70,000', '30-40 LPA', '₹25,00,000'. Returns (min_lpa, max_lpa)."""
    if not text:
        return None, None
    t = text.lower().replace(",", "")
    if re.search(r"lpa|lakh|lac", t):
        nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", t)]
        return (nums[0], nums[-1]) if nums else (None, None)
    currency = "INR" if ("₹" in t or "inr" in t) else "EUR" if ("€" in t or "eur" in t) else \
        "GBP" if ("£" in t or "gbp" in t) else "USD"
    period = "hour" if re.search(r"/\s*h(ou)?r|hourly|per hour", t) else \
        "month" if re.search(r"/\s*mo|monthly|per month", t) else "year"
    vals = []
    for num, k in re.findall(r"(\d+(?:\.\d+)?)\s*(k)?", t):
        v = float(num) * (1000 if k else 1)
        if v >= 10:
            vals.append(v)
    if not vals:
        return None, None
    lo, hi = min(vals), max(vals)
    return to_lpa(lo, currency, period, fx), to_lpa(hi, currency, period, fx)


def detect_work_mode(*texts):
    t = " ".join(x or "" for x in texts).lower()
    if "hybrid" in t:
        return "hybrid"
    if re.search(r"\bremote\b|work from home|wfh|anywhere", t):
        return "remote"
    if re.search(r"on-?site|in-office|work from office|\bwfo\b", t):
        return "onsite"
    return "unknown"


# ---------------------------------------------------------------- sources
# Each source returns a list of raw dicts with common keys; filtering happens later.

def _get(url, **kw):
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, **kw)
    r.raise_for_status()
    return r.json()


def src_remotive(profile):
    out = []
    for q in ("category=data", "search=data%20engineer"):
        for j in _get(f"https://remotive.com/api/remote-jobs?{q}").get("jobs", []):
            out.append(dict(
                id=f"remotive:{j['id']}", source="Remotive", title=j.get("title", ""),
                company=j.get("company_name", ""), location=j.get("candidate_required_location", ""),
                work_mode="remote", salary_text=j.get("salary", ""), salary_lpa=None,
                url=j.get("url", ""), posted_at=to_iso(j.get("publication_date")),
                description=j.get("description", "")))
    return out


def src_remoteok(profile):
    out = []
    fx = profile["fx_to_inr"]
    for tag in ("data", "data-engineer", "big-data"):
        for j in _get(f"https://remoteok.com/api?tag={tag}"):
            if "legal" in j or not j.get("position"):
                continue
            lo, hi = j.get("salary_min"), j.get("salary_max")
            out.append(dict(
                id=f"remoteok:{j['id']}", source="RemoteOK", title=j.get("position", ""),
                company=j.get("company", ""), location=j.get("location", "") or "Worldwide",
                work_mode="remote",
                salary_text=f"${int(lo):,} - ${int(hi):,}" if lo and hi else "",
                salary_lpa=(to_lpa(lo, "USD", "year", fx), to_lpa(hi, "USD", "year", fx)) if lo else None,
                url=j.get("apply_url") or j.get("url", ""), posted_at=to_iso(j.get("date")),
                description=j.get("description", "")))
        time.sleep(1)
    return out


def src_jobicy(profile):
    out = []
    fx = profile["fx_to_inr"]
    for tag in ("data engineer", "data engineering", "big data"):
        data = _get(f"https://jobicy.com/api/v2/remote-jobs?count=100&tag={quote_plus(tag)}")
        for j in data.get("jobs", []):
            cur, per = j.get("salaryCurrency") or "USD", j.get("salaryPeriod") or "yearly"
            lo, hi = j.get("salaryMin"), j.get("salaryMax")
            out.append(dict(
                id=f"jobicy:{j['id']}", source="Jobicy", title=html.unescape(j.get("jobTitle", "")),
                company=j.get("companyName", ""), location=j.get("jobGeo", ""), work_mode="remote",
                salary_text=f"{cur} {int(float(lo)):,} - {int(float(hi or lo)):,} ({per})" if lo else "",
                salary_lpa=(to_lpa(lo, cur, per, fx), to_lpa(hi or lo, cur, per, fx)) if lo else None,
                url=j.get("url", ""), posted_at=to_iso(j.get("pubDate")),
                description=j.get("jobDescription", "")))
    return out


def src_himalayas(profile):
    out = []
    fx = profile["fx_to_inr"]
    queries = [(q, "&country=India") for q in ("data engineer", "senior data engineer", "lead data engineer",
                                              "data architect", "analytics engineer")]
    queries += [(q, "&worldwide=true") for q in ("data engineer", "data platform engineer")]
    for q, extra in queries:
        for offset in (0, 20, 40, 60):
            data = _get(f"https://himalayas.app/jobs/api/search?q={quote_plus(q)}{extra}&limit=20&offset={offset}")
            jobs = data.get("jobs", [])
            for j in jobs:
                locs = j.get("locationRestrictions") or []
                lo, hi, cur = j.get("minSalary"), j.get("maxSalary"), j.get("currency") or "USD"
                out.append(dict(
                    id=f"himalayas:{j.get('guid') or j.get('applicationLink')}", source="Himalayas",
                    title=j.get("title", ""), company=j.get("companyName", ""),
                    location=", ".join(locs) if locs else "Worldwide", work_mode="remote",
                    salary_text=f"{cur} {int(lo):,} - {int(hi or lo):,}" if lo else "",
                    salary_lpa=(to_lpa(lo, cur, "year", fx), to_lpa(hi or lo, cur, "year", fx)) if lo else None,
                    url=j.get("applicationLink") or j.get("guid", ""), posted_at=to_iso(j.get("pubDate")),
                    description=j.get("description", "")))
            if len(jobs) < 20:
                break
            time.sleep(0.5)
    return out


def src_adzuna_india(profile):
    """Indian listings (hybrid/on-site/remote) with salary floor. Needs a free Adzuna key."""
    app_id, app_key = profile.get("adzuna_app_id"), profile.get("adzuna_app_key")
    if not (app_id and app_key):
        return []
    out = []
    floor = int(profile["min_salary_lpa"] * 100000)
    for what in ("data engineer", "senior data engineer", "lead data engineer", "data architect"):
        for page in (1, 2):
            url = (f"https://api.adzuna.com/v1/api/jobs/in/search/{page}?app_id={app_id}&app_key={app_key}"
                   f"&what={quote_plus(what)}&salary_min={floor}&results_per_page=50&max_days_old=14"
                   f"&content-type=application/json")
            for j in _get(url).get("results", []):
                lo, hi = j.get("salary_min"), j.get("salary_max")
                desc = j.get("description", "")
                out.append(dict(
                    id=f"adzuna:{j['id']}", source="Adzuna IN", title=j.get("title", ""),
                    company=(j.get("company") or {}).get("display_name", ""),
                    location=(j.get("location") or {}).get("display_name", "India"),
                    work_mode=detect_work_mode(j.get("title"), desc),
                    salary_text=f"INR {int(lo):,} - {int(hi or lo):,}" if lo else "",
                    salary_lpa=(round(lo / 100000, 1), round((hi or lo) / 100000, 1)) if lo else None,
                    url=j.get("redirect_url", ""), posted_at=to_iso(j.get("created")),
                    description=desc))
    return out


def src_workingnomads(profile):
    out = []
    for j in _get("https://www.workingnomads.com/api/exposed_jobs/"):
        out.append(dict(
            id=f"wn:{j.get('url')}", source="Working Nomads", title=j.get("title", ""),
            company=j.get("company_name", ""), location=j.get("location", ""), work_mode="remote",
            salary_text="", salary_lpa=None, url=j.get("url", ""), posted_at=to_iso(j.get("pub_date")),
            description=j.get("description", "")))
    return out


def _title_ok(title, profile):
    return _matches_any(title, profile["target_roles"]) and not _matches_any(title, profile["exclude_title_keywords"])


def src_company_boards(profile):
    """Public ATS feeds of companies on your watchlist. Pre-filters by title so we only
    pull full descriptions for relevant roles."""
    out = []
    boards = profile.get("company_boards") or {}
    for slug in boards.get("greenhouse", []):
        try:
            data = _get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
        except Exception:
            continue
        for j in data.get("jobs", []):
            loc = (j.get("location") or {}).get("name", "")
            if not _title_ok(j.get("title", ""), profile) or not location_ok(loc.lower(), profile["allowed_locations"]):
                continue
            try:
                detail = _get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{j['id']}")
                desc = html.unescape(detail.get("content", ""))
            except Exception:
                desc = ""
            out.append(dict(
                id=f"gh:{slug}:{j['id']}", source=f"{j.get('company_name') or slug} (careers)",
                title=j.get("title", ""), company=j.get("company_name") or slug, location=loc,
                work_mode="unknown", salary_text="", salary_lpa=None, url=j.get("absolute_url", ""),
                posted_at=to_iso(j.get("first_published") or j.get("updated_at")), description=desc))
    for slug in boards.get("lever", []):
        try:
            data = _get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
        except Exception:
            continue
        for j in data:
            cats = j.get("categories") or {}
            loc = cats.get("location", "") or ""
            mode = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite"}.get(j.get("workplaceType"), "unknown")
            sal = j.get("salaryRange") or {}
            lo, hi, cur = sal.get("min"), sal.get("max"), sal.get("currency") or "INR"
            out.append(dict(
                id=f"lever:{slug}:{j['id']}", source=f"{slug.title()} (careers)", title=j.get("text", ""),
                company=slug.title(), location=loc, work_mode=mode,
                salary_text=f"{cur} {lo:,} - {hi:,}" if lo and hi else "",
                salary_lpa=(to_lpa(lo, cur, sal.get("interval", "year"), profile["fx_to_inr"]),
                            to_lpa(hi, cur, sal.get("interval", "year"), profile["fx_to_inr"])) if lo and hi else None,
                url=j.get("hostedUrl", ""), posted_at=to_iso((j.get("createdAt") or 0) // 1000),
                description=j.get("descriptionPlain", "") + "\n" + j.get("additionalPlain", "")))
    for slug in boards.get("ashby", []):
        try:
            data = _get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")
        except Exception:
            continue
        for j in data.get("jobs", []):
            locs = [j.get("location") or ""] + [s.get("location", "") for s in j.get("secondaryLocations") or []]
            wt = (j.get("workplaceType") or "").lower()
            mode = "remote" if (j.get("isRemote") or wt == "remote") else "hybrid" if wt == "hybrid" else \
                "onsite" if wt == "onsite" else "unknown"
            comp = (j.get("compensation") or {}).get("scrapeableCompensationSalarySummary") or ""
            out.append(dict(
                id=f"ashby:{slug}:{j['id']}", source=f"{slug.title()} (careers)", title=j.get("title", ""),
                company=slug.title(), location=", ".join(l for l in locs if l), work_mode=mode,
                salary_text=comp, salary_lpa=None, url=j.get("jobUrl", ""),
                posted_at=to_iso(j.get("publishedAt")), description=j.get("descriptionPlain", "")))
    return out


SOURCES = {
    "Remotive": src_remotive, "RemoteOK": src_remoteok, "Jobicy": src_jobicy,
    "Himalayas": src_himalayas, "Working Nomads": src_workingnomads,
    "Company boards": src_company_boards, "Adzuna IN": src_adzuna_india,
}


# ---------------------------------------------------------------- filter + score

def _matches_any(text, terms):
    t = f" {text.lower()} "
    return any(term.lower() in t for term in terms)


def is_service_company(company, profile):
    """True for IT-services, consulting and staffing firms (ranked below product companies)."""
    name = (company or "").lower()
    if any(re.search(rf"(?<![a-z0-9]){re.escape(c.lower())}(?![a-z0-9])", name)
           for c in profile.get("service_companies", [])):
        return True
    return any(k.lower() in name for k in profile.get("service_company_keywords", []))


def location_ok(loc, allowed):
    """True if a remote job's hiring-location text is open to you.
    'Remote' alone counts as open; 'Remote - USA only' does not."""
    generic = re.sub(r"\b(remote|fully|100%|work from home|wfh|only|job|position)\b|[^a-z ]", " ", loc).strip()
    if not generic:
        return True
    return _matches_any(loc, allowed)


def evaluate(job, profile, resume_skills):
    """Return (keep, enriched_job). Applies the user's hard filters, then scores 0-100."""
    title = job["title"] or ""
    if not _matches_any(title, profile["target_roles"]):
        return False, job
    if _matches_any(title, profile["exclude_title_keywords"]):
        return False, job
    is_service = is_service_company(job["company"], profile)
    if is_service and profile.get("hide_service_companies"):
        return False, job

    desc_text = strip_html(job["description"])
    mode = job["work_mode"]
    if mode == "unknown":
        mode = detect_work_mode(title, job["location"], desc_text[:3000])
    if (mode == "onsite" and not profile.get("allow_onsite")) or (profile.get("remote_only") and mode != "remote"):
        return False, job

    # Remote roles often restrict hiring countries ("USA only"). Keep only ones open to you.
    loc = (job["location"] or "").lower()
    if job["source"] != "Adzuna IN" and not location_ok(loc, profile["allowed_locations"]):
        return False, job

    fx = profile["fx_to_inr"]
    lo, hi = job.get("salary_lpa") or parse_salary_text(job.get("salary_text"), fx)
    floor = float(profile["min_salary_lpa"])
    if hi is not None and hi < floor:
        return False, job
    if hi is None and not profile.get("include_undisclosed_salary", True):
        return False, job

    is_senior = _matches_any(title, profile["seniority_keywords"])

    score = 30
    score += 20 if is_senior else 0
    score += 15 if mode == "remote" else 8 if mode == "hybrid" else 0
    if hi is not None:
        score += 15 if (lo or hi) >= floor else 8
    if "india" in loc or "apac" in loc or "asia" in loc:
        score += 5
    if job["posted_at"]:
        try:
            age = (datetime.now() - datetime.strptime(job["posted_at"], "%Y-%m-%d")).days
            if age > 45:
                return False, job
            score += 10 if age <= 3 else 5 if age <= 10 else 0
        except ValueError:
            pass
    if resume_skills:
        jd_skills = set(ats.find_skills(desc_text))
        if jd_skills:
            score += round(15 * len(jd_skills & resume_skills) / len(jd_skills))
    if is_service:
        score -= int(profile.get("service_company_penalty", 15))

    job.update(
        work_mode=mode, description=desc_text[:12000], is_senior=int(is_senior),
        salary_min_lpa=lo, salary_max_lpa=hi, score=min(score, 100))
    return True, job


def fetch_all():
    profile = load_profile()
    resume_skills = set(ats.find_skills(load_resume()))
    raw, errors = [], {}
    for name, fn in SOURCES.items():
        try:
            raw.extend(fn(profile))
        except Exception as e:  # one broken source shouldn't stop the others
            errors[name] = str(e)[:200]

    kept, seen = [], set()
    for job in raw:
        if job["id"] in seen or not job.get("url"):
            continue
        seen.add(job["id"])
        keep, job = evaluate(job, profile, resume_skills)
        if keep:
            kept.append(job)

    new = upsert(kept)
    summary = {
        "fetched": len(raw), "matched": len(kept), "new": new, "errors": errors,
        "at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    set_meta("last_fetch", json.dumps(summary))
    return summary


def search_links(profile):
    """Pre-filtered searches on boards that have no free API (opened in the browser)."""
    kw = "senior data engineer"
    lpa = int(profile["min_salary_lpa"])
    return [
        {"name": "LinkedIn (India, remote+hybrid, senior, last 24h)",
         "url": f"https://www.linkedin.com/jobs/search/?keywords={quote_plus(kw)}&location=India"
                f"&f_WT=2%2C3&f_E=4%2C5&f_TPR=r86400&sortBy=DD"},
        {"name": "LinkedIn (Worldwide remote, senior)",
         "url": f"https://www.linkedin.com/jobs/search/?keywords={quote_plus(kw)}&location=Worldwide"
                f"&f_WT=2&f_E=4%2C5&f_TPR=r604800&sortBy=DD"},
        {"name": f"Naukri (remote+hybrid, {lpa}+ LPA)",
         "url": f"https://www.naukri.com/senior-data-engineer-jobs?wfhType=2&wfhType=3"
                f"&ctcFilter=25to50&ctcFilter=50to75&ctcFilter=75to100&jobAge=3"},
        {"name": "Instahyre (data engineer)",
         "url": "https://www.instahyre.com/search-jobs/?designation=Data%20Engineer"},
        {"name": "Wellfound (remote data engineer)",
         "url": "https://wellfound.com/role/r/data-engineer"},
        {"name": "Cutshort (data engineer)",
         "url": "https://cutshort.io/jobs/data-engineer-jobs"},
    ]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true", help="fetch today's jobs and exit")
    args = ap.parse_args()
    if args.fetch:
        print(json.dumps(fetch_all(), indent=2))
