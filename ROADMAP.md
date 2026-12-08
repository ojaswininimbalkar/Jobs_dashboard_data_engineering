# Roadmap: from "applying" to "getting hired"

Jobs Apply already covers the start of the job search: it **finds jobs**, scores them, tailors your resume and writes cover letters. Once a job reaches `interview`, it stops helping.

This roadmap adds the rest of the process:

```
 Find ─► Prioritise ─► Apply ─► Prepare ─► Interview ─► Offer ─► Negotiate ─► Join
 (done)   (pay, fit)   (done)    (new)       (new)       (new)     (new)
```

It builds on `PLAN.md`. That file covers the job-search strategy and the fixes for how jobs are found and ranked. Those fixes are Phase 0 below.

Written 2026-10-06.

---

## What exists today

| Area | Status |
|---|---|
| Job discovery (APIs + career pages, daily fetch) | ✅ `jobs.py`. It has the filter problems listed in PLAN.md §1 |
| ATS keyword match | ✅ `ats.py`, works offline |
| Resume tailoring and cover letters | ✅ `ai.py` (Claude CLI / API / templates) |
| Status tracking | ⚠️ a single status per job (`new / saved / applied / interview / rejected / ignored`). No dates, rounds, contacts or follow-ups |
| Salary data | ⚠️ kept separately in `salary_tracker` (port 8765). Not shown in Jobs Apply |
| Interview preparation | ❌ none |
| Skill-gap analysis across jobs | ❌ the ATS scan works one job at a time and doesn't add up gaps across jobs |
| Offers and negotiation | ❌ none |

---

## Phase 0: Foundations (week 1)

1. **Make the PLAN.md P0 fixes:** the age filter, onsite/hybrid roles in your city, wider title matching, and adding your resume and profile.
2. **Show salaries in the Job Board.** Jobs Apply asks `salary_tracker`'s local API (`/api/salary?company=&title=&location=`) for each job and shows estimated pay. Then the board can be sorted by pay. If salary_tracker isn't running, the board still loads, just without pay.
3. **Track each application through its stages:**
   - **New statuses:** `new → saved → applied → screening → technical → system design → hiring manager → final → offer → accepted`, plus `rejected`, `ghosted` and `withdrawn`.
   - **Stage dates:** every status change is logged with a date, so you can see how long each stage takes.
   - **What you sent:** which resume version and cover letter went with each application. Each tailored resume is saved against its job.
   - **Next step:** a "next action" and its date for each job, such as "follow up with recruiter on 14 Oct".

---

## Phase 1: Know your gaps (weeks 1–2)

### 1.1 Skill gaps across the market (offline, free)
- Run `ats.find_skills` over every saved job description, giving extra weight to high-paying ones. Compare the result with your resume.
- **Output:** a ranked table, for example "Kafka: in 64% of ₹50L+ jobs, missing from your resume", "dbt: 41%", "Iceberg: 22%".
- Split the gaps into two kinds:
  - **Resume gaps:** you have the skill but your resume doesn't show it. The fix is to reword.
  - **Real gaps:** you need to learn the skill.

### 1.2 Learning plan
- For the top 5 real gaps, the AI suggests:
  - a 1–2 week learning path,
  - **one small portfolio project** that proves the skill. For example: a Kafka → Spark Structured Streaming → Iceberg pipeline running in Docker, pushed to GitHub.
- Each completed project becomes a resume bullet. Re-running the ATS score shows how much it helped.
- Progress is tracked in a **Skills** tab with a status for each skill: learning, practised, or on resume.

### 1.3 Story bank (for behavioural rounds)
- The AI pulls 8–12 situation–task–action–result (STAR) stories out of your resume. You edit them to make them accurate and add numbers.
- Each story is tagged with what it shows: ownership, conflict, failure, leadership, ambiguity, influence, impact at scale, or mentoring.
- The app warns about missing topics, for example "No 'failure' story. Every top-tier behavioural round asks for one."

---

## Phase 2: Prepare for each interview (weeks 2–4)

### 2.1 Prep pack for each job
This is created automatically when a job moves to `screening`. It uses Claude with web search, like salary_tracker does. A **Prepare** button on each job opens it.

- **Company brief:** what the company does, its data scale, the tech stack (from the job description and its engineering blog), recent news, and its values.
- **Interview process:** the usual rounds for this company and level, from Glassdoor / LeetCode Discuss / Blind, with sources cited. Marked as "unknown" when it can't be found.
- **Likely questions:** about 20, grouped by round (SQL, Spark/data processing, data modelling, system design, coding, behavioural). Weighted toward this job description's must-haves.
- **Your matching stories:** which story-bank story answers each behavioural question.
- **Gaps to address honestly:** for example, "JD wants Flink; you've used Spark Streaming. Say how you'd transfer that experience."
- **Questions to ask them** at each round.
- **Pay context:** the salary_tracker band for this company and level, so you know your range before the recruiter call.
- **Export:** download the pack as .docx, using the existing `resume_io.to_docx`.

### 2.2 Question bank
- Store about 200 questions in `data/question_bank.json`. Generate them once with AI, then check them. Tag each one with topic, sub-topic, difficulty, type and a grading rubric. Topics for data engineering:

| Topic | Examples |
|---|---|
| SQL | window functions, gaps & islands, sessionisation, dedup, top-N per group, query plans |
| Spark | shuffles, skew and salting, partitioning, AQE, broadcast joins, caching, small-file problem |
| Data modelling | star vs snowflake schemas, SCD type 2, data vault, modelling events vs entities |
| Streaming | exactly-once, watermarks, late data, Kafka partitions and consumer groups, CDC with Debezium |
| Lakehouse | Delta/Iceberg internals, compaction, time travel, merge/upsert patterns |
| Orchestration & quality | Airflow design, idempotency, backfills, data contracts, testing |
| Cloud | AWS/GCP/Azure data services, cost optimisation, IAM |
| System design | clickstream analytics, CDC to lakehouse, feature store, real-time fraud pipeline, metrics platform |
| Coding | Python DSA at medium difficulty (arrays, hashing, heaps, intervals, graphs) |
| Behavioural | mapped to the story-bank tags |

- Questions specific to a job's description are added to the bank from its prep pack.

### 2.3 Practice
- **AI mock interviewer (Practice tab):**
  - Pick a topic or a job's prep pack. The AI asks one question at a time, asks follow-ups, then scores your answer against the rubric (1–5 for correctness, depth, communication and seniority signals). It shows a model answer and what was missing.
  - **Timed mode** and **round mode** (a 45-minute "technical round" with 4–5 questions).
  - **Optional voice:** answer out loud using the browser's speech-to-text (Web Speech API, free in Edge and Chrome), which is closer to a real interview.
- **SQL lab (offline, free):**
  - A local DuckDB database with realistic sample datasets (orders, events, users, sessions).
  - The SQL questions have expected outputs, and your query is checked by comparing results. There's no AI cost and you get instant feedback.
- **System design practice:**
  - A structured answer form: requirements → scale estimates → architecture → storage choices → failure modes → cost.
  - The AI reviews it against a rubric. It can draw the architecture as a Mermaid diagram from your answer.
- **Spaced repetition:**
  - Every attempt is stored. Questions you scored ≤3 on come back after 1, 3 and 7 days, and topics you're strong at come back less often.
  - Each day's practice set is chosen from the topics your active interviews need.

---

## Phase 3: Readiness and focus (weeks 4–5)

### 3.1 Readiness score for each job
A score out of 100 on each job in the interview stages. It combines:
- **ATS match:** the existing `ats.py` score.
- **Skill coverage:** the share of the job's must-have skills that you've practised or have on your resume.
- **Practice scores:** your average score in the topics this job's interview will cover.
- **Story coverage:** how many of the expected behavioural topics have a story.

It comes with a short to-do list, for example: "Interview in 4 days: do 2 Spark-skew questions, 1 CDC design, and write a 'conflict' story."

### 3.2 Daily digest
This is the first screen when the app opens.
- New jobs at ₹40 LPA or more since yesterday.
- Follow-ups due (applied 7+ days ago with no reply, and no thank-you sent after an interview).
- Upcoming interviews with their readiness score.
- Today's practice set (about 30 minutes).

Interview dates can be exported as `.ics` files for your calendar.

### 3.3 Results by source and stage
- How many applications move from applied → screening → onsite → offer.
- Broken down by **source** (LinkedIn, career pages, referral, recruiter), by **company tier** and by **resume version**.
- **Purpose:** these numbers show where to spend your time. For example, if referrals get a 30% response rate and cold applications get 4%, ask for more referrals.

### 3.4 Referrals and outreach
- **Contacts for each company:** name, role, LinkedIn URL, how you know them, and when you last contacted them.
- **AI message drafts:** a referral request, a recruiter follow-up and a post-interview thank-you, each tailored to the job.

---

## Phase 4: Offers and negotiation (week 6+)

- **Offer comparison:**
  - Enter the pay parts: base, variable %, joining bonus, relocation, and ESOPs/RSUs with their vesting schedule and cliff. Also notice-period buyout, benefits and remote policy.
  - The app works out **first-year pay** and **yearly pay at steady state**, and compares them with the salary_tracker band for that company and level.
- **Negotiation helper:**
  - Shows where the offer sits in the market range.
  - Suggests a counter-offer backed by a competing offer or market data.
  - Writes negotiation emails and call talking points.
  - Tracks deadlines.
- **India-specific:**
  - Tracks your **notice period**: 60–90 days is common and many companies prefer 30 days or less. It also prepares answers for "can you join early?" and buyout negotiation.
  - Handles the hike question ("expected % over current CTC") with a script that points to market value instead of your current salary.

---

## Technical design

| Piece | Where |
|---|---|
| Applications, stage history, contacts, offers | New tables in `data/jobs.db`, created with `CREATE TABLE IF NOT EXISTS` in a new `pipeline.py` |
| Skill gaps and learning plan | `skills_gap.py` (reuses `ats.SKILLS` and `ats.find_skills`) |
| Prep packs and story bank | `prep.py`. Adds a **research mode** to `ai._call_cli` that allows `WebSearch,WebFetch`, as salary_tracker does. Today it runs with `--tools ""` |
| Question bank, attempts, spaced repetition | `practice.py` + `data/question_bank.json` + `attempts` table |
| SQL lab | `sql_lab.py` with `duckdb` (one new pip package) and sample data in `data/sql_lab/` |
| Offers | `offers.py` |
| Salary data | an HTTP client to `http://127.0.0.1:8765` (salary_tracker), with a timeout and no hard dependency |
| UI | New tabs in `templates/index.html` / `static/app.js`: **Pipeline** (board view by stage), **Prepare** (per job), **Practice**, **Skills**, **Offers**, plus the digest on the home screen |

**New tables:**

```
applications(job_id PK, applied_at, channel, referrer_contact_id, resume_version, cover_letter,
             next_action, next_action_at)
events(id, job_id, type, at, details_json)          -- each status change, interview round, follow-up or note
contacts(id, company, name, role, url, relation, last_contacted, notes)
stories(id, title, situation, task, action, result, metrics, tags_json)
prep_packs(job_id PK, created_at, model, content_json)
attempts(id, question_id, job_id, answer, scores_json, feedback, at, next_due, interval_days)
offers(id, job_id, base, variable_pct, joining, esop_json, notice_days, deadline, status, notes)
```

**AI costs (Claude plan):**
- Prep packs: one research call per job, using `opus` because it's worth the depth.
- Grading mock answers: one call per answer, using `sonnet`.
- The SQL lab, skill-gap analysis, readiness score and results numbers are **offline and free**.
- A daily AI limit, like salary_tracker's `daily_cap`, protects your plan.

---

## Build order and how to know it's working

| Step | Build | Done when |
|---|---|---|
| 0 | PLAN.md P0 fixes, salary on the board, stages and history | The board sorts by estimated pay, and every application has a stage history |
| 1 | Skill gaps + learning plan + story bank | You have the top 5 gaps, a project idea for each, and at least 8 stories |
| 2 | Prep pack + question bank + mock interviewer + SQL lab | One click gives a full prep pack, and every practice answer is graded |
| 3 | Readiness score + daily digest + results numbers + contacts | The app opens on today's plan, and response rates show by source |
| 4 | Offer comparison + negotiation helper | Two offers can be compared side by side against market pay |

**Targets for the job search itself:**
- At least 10% of applications get a response.
- At least 40% of screening calls lead to an onsite.
- Average practice score of 4/5 or higher in the topics your active interviews need.
- At least 2 offers running in parallel when you negotiate.
