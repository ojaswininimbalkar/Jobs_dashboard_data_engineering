"""Jobs Apply - local web app.  Run:  python app.py   then open http://127.0.0.1:5055"""
import io
import json
import threading
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import requests
from flask import Flask, jsonify, render_template, request, send_file

import ai
import ats
import jobs
import resume_io
import summary
from config import load_profile, load_resume, save_profile, save_resume

app = Flask(__name__)
PORT = 5055
SALARY_TRACKER = "http://127.0.0.1:8765"   # salary_tracker app, for pay estimates
_fetch_lock = threading.Lock()


# ---------------------------------------------------------------- pages

@app.get("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------- resume + profile

@app.get("/api/state")
def state():
    profile = load_profile()
    return jsonify(resume=load_resume(), profile=profile, backend=ai.active_backend(profile),
                   last_fetch=json.loads(jobs.get_meta("last_fetch", "null") or "null"),
                   search_links=jobs.search_links(profile))


@app.post("/api/resume/upload")
def upload_resume():
    f = request.files.get("file")
    if not f:
        return jsonify(error="No file uploaded"), 400
    text = resume_io.extract_text(f.filename, f.read())
    if not text:
        return jsonify(error="Couldn't read text from that file (scanned PDF?). Paste the text instead."), 400
    save_resume(text)
    return jsonify(resume=text)


@app.post("/api/resume")
def put_resume():
    save_resume(request.json.get("resume", ""))
    return jsonify(ok=True)


@app.post("/api/profile")
def put_profile():
    profile = save_profile(request.json or {})
    return jsonify(profile=profile, backend=ai.active_backend(profile))


# ---------------------------------------------------------------- tailoring

def _inputs():
    body = request.json or {}
    resume = body.get("resume") or load_resume()
    jd = body.get("jd", "")
    if not resume.strip() or not jd.strip():
        raise ValueError("Add your resume and the job description first.")
    return resume, jd, body.get("company", ""), body.get("role", ""), body


@app.post("/api/ats")
def ats_score():
    try:
        resume, jd, _, role, _ = _inputs()
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ats.analyze(resume, jd, role))


@app.post("/api/tailor")
def tailor():
    try:
        resume, jd, company, role, _ = _inputs()
        return jsonify(ai.tailor_resume(resume, jd, company, role, load_profile()))
    except Exception as e:
        return jsonify(error=str(e)), 400


@app.post("/api/cover")
def cover():
    try:
        resume, jd, company, role, body = _inputs()
        return jsonify(ai.cover_letter(resume, jd, company, role, load_profile(),
                                       body.get("tone", "confident"), body.get("extra", "")))
    except Exception as e:
        return jsonify(error=str(e)), 400


@app.post("/api/export")
def export_docx():
    body = request.json or {}
    data = resume_io.to_docx(body.get("text", ""))
    return send_file(io.BytesIO(data), as_attachment=True,
                     download_name=(body.get("filename") or "document") + ".docx",
                     mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


# ---------------------------------------------------------------- jobs

@app.get("/api/jobs")
def get_jobs():
    rows = jobs.list_jobs()
    resume_skills = set(ats.find_skills(load_resume()))
    for r in rows:
        r["summary"] = summary.summarize(r.pop("description", None), resume_skills)  # full JD loaded on demand
    return jsonify(jobs=rows)


# ---------------------------------------------------------------- pay estimates (salary_tracker)

def _estimate(job):
    r = requests.get(f"{SALARY_TRACKER}/api/salary", timeout=3,
                     params={"company": job["company"], "title": job["title"], "location": job["location"] or ""})
    row = r.json().get("salary")
    if not row:
        return None
    res = row.get("result") or {}
    return {"status": row["status"], "min": res.get("min_lpa"), "median": res.get("median_lpa"),
            "max": res.get("max_lpa"), "confidence": res.get("confidence"), "summary": res.get("summary", ""),
            "error": row.get("error", "")}


@app.get("/api/estimates")
def get_estimates():
    """Pay estimates for every job, from salary_tracker. Empty (online=False) if it isn't running."""
    try:
        requests.get(f"{SALARY_TRACKER}/api/health", timeout=1)
    except requests.RequestException:
        return jsonify(online=False, estimates={})
    rows = jobs.list_jobs()
    with ThreadPoolExecutor(8) as pool:
        found = pool.map(lambda j: (j["id"], _estimate(j)), rows)
        return jsonify(online=True, estimates={i: e for i, e in found if e})


@app.post("/api/estimates")
def request_estimates():
    """Ask salary_tracker to research pay for the given job ids (runs in its background queue)."""
    wanted = set((request.json or {}).get("ids") or [])
    queued = 0
    for j in jobs.list_jobs():
        if j["id"] in wanted:
            try:
                requests.post(f"{SALARY_TRACKER}/api/salary", timeout=10,
                              json={"company": j["company"], "title": j["title"], "location": j["location"] or ""})
                queued += 1
            except requests.RequestException as e:
                return jsonify(error=f"Salary Tracker isn't running ({e.__class__.__name__}). Start it with salary_tracker/start_app.bat."), 503
    return jsonify(queued=queued)


@app.get("/api/jobs/<path:job_id>")
def get_job(job_id):
    job = jobs.get_job(job_id)
    return (jsonify(job), 200) if job else (jsonify(error="not found"), 404)


@app.post("/api/jobs/<path:job_id>")
def patch_job(job_id):
    body = request.json or {}
    jobs.update_job(job_id, status=body.get("status"), notes=body.get("notes"))
    return jsonify(ok=True)


@app.post("/api/fetch")
def fetch_now():
    if not _fetch_lock.acquire(blocking=False):
        return jsonify(error="A fetch is already running"), 409
    try:
        return jsonify(jobs.fetch_all())
    finally:
        _fetch_lock.release()


def _daily_fetcher():
    """Fetch on startup if stale, then re-check hourly; fetches once per ~day while the app runs."""
    while True:
        try:
            last = json.loads(jobs.get_meta("last_fetch", "null") or "null")
            stale = not last or datetime.now() - datetime.strptime(last["at"], "%Y-%m-%d %H:%M") > timedelta(hours=20)
            if stale and _fetch_lock.acquire(blocking=False):
                try:
                    jobs.fetch_all()
                finally:
                    _fetch_lock.release()
        except Exception as e:
            print("daily fetch failed:", e)
        time.sleep(3600)


if __name__ == "__main__":
    threading.Thread(target=_daily_fetcher, daemon=True).start()
    threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
    app.run(host="127.0.0.1", port=PORT, debug=False)
