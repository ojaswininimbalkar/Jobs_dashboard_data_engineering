# Jobs Apply

A personal web app for applying to senior data engineering jobs. It runs locally on your computer at http://127.0.0.1:5055.

## Start it

Double-click `run.bat`. It opens the app in your browser.

## Tabs

**Tailor & Apply**
- Upload your resume (PDF, DOCX or TXT) once. It's saved in `data/resume.txt`.
- Paste a job description, then choose one of:
  - **Check ATS score (free, offline):** shows a 0-100 match score, matched and missing skills, missing keywords, and tips.
  - **Tailor resume:** rewrites your resume for that job using the job's keywords. It never adds experience or skills you don't have; anything the job asks for that your resume doesn't show is listed under "gaps". It also shows the ATS score before and after.
  - **Write cover letter:** writes a 250-350 word cover letter and an email subject line.
- Copy the results or download them as .docx.

**Job Board**
- Collects data engineering jobs automatically once a day. Each job is kept only if:
  - the title matches your target roles and isn't junior,
  - it's remote or hybrid,
  - a remote job is open to hiring in India,
  - the salary is at least your minimum (25 LPA by default), or the salary isn't listed,
  - it was posted in the last 45 days.
- Each job gets a match score based on seniority, remote vs hybrid, salary, how recent it is, and how well it overlaps with your resume's skills.
- **Apply ↗** opens the job posting. **Tailor** loads that job's description into the Tailor tab. Use the Status column to track saved, applied, interviewing and so on.
- Links at the bottom open pre-filtered searches on LinkedIn, Naukri, Instahyre, Wellfound and Cutshort, which have no free API.

**Settings**: your details, salary floor, keywords, accepted locations, company watchlist, Adzuna key, and AI engine.

## Job sources (all free)

Remotive, RemoteOK, Jobicy, Himalayas (including its India-only listings), Working Nomads, and the careers pages of the companies on your watchlist (Greenhouse, Lever and Ashby). With a free key from https://developer.adzuna.com, it also uses Adzuna India, which adds hybrid roles in India with a salary floor.

## AI engine

| Backend | Cost | Needs |
|---|---|---|
| Claude Code CLI (default) | Uses your Claude plan | `claude` installed and logged in |
| Anthropic API | Pay per use | `ANTHROPIC_API_KEY` environment variable |
| Templates | Free | Nothing (cover letter template and keyword tips only) |

The ATS scoring is always free and runs offline.

## Daily fetch when the app is closed

The app fetches jobs on startup if the last fetch was more than about 20 hours ago, then checks every hour while it's running. To also fetch at 09:00 every day when the app is closed, run this once:

```powershell
powershell -ExecutionPolicy Bypass -File register_daily_task.ps1
```

## Files

- `app.py`: the web server
- `jobs.py`: job sources, filters, scoring and storage. Running `python jobs.py --fetch` fetches jobs without the web app.
- `ats.py`: the free ATS scorer
- `ai.py`: resume tailoring and cover letters
- `resume_io.py`: reads PDF/DOCX files and exports .docx
- `data/`: your resume, settings and jobs database (local only)
