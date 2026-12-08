# Plan: Highest-Paying Data Engineering Jobs

Goal: get the **highest total compensation** for a senior data engineer based in India, applying to remote and hybrid roles.

Written 2026-10-06, after checking the code and the first fetch in `data/jobs.db`.

For interview preparation, offers and negotiation, see **[ROADMAP.md](ROADMAP.md)**.

---

## 1. Where things stand

The first fetch pulled 2,228 listings and kept **73**. Those 73 don't support a pay-first search yet:

| Problem | Evidence | Effect |
|---|---|---|
| Almost no salary data | 3 of 73 jobs show a salary | The tool can't rank by pay |
| Score ignores how much a job pays | Salary adds a flat +15. Verisma (₹123–141 LPA) and NTT DATA (salary not listed) both score 80 | High-paying jobs don't rise to the top |
| Mostly low-paying employers | Srijan, NTT DATA, PradeepIT, Photon, TechBiz and similar IT-services firms make up much of the list | Their salary bands are low |
| Long-open big-tech jobs are dropped | Greenhouse `first_published` holds the *original* post date. Databricks Staff/Senior Data Platform roles (open since 2024) fail the "older than 45 days" check | Some of the best-paying jobs in India are filtered out |
| Office-based roles are always dropped | Sarvam "Staff Data Engineer" was dropped as onsite. Most top product companies in Bengaluru are hybrid or onsite | Many of the best-paying Indian roles are excluded |
| Lever boards return nothing useful | Paytm (173), Palantir (318), Meesho (59) and others respond, but none have a data-engineering title that passes the filters | These boards make requests but add no matches |
| No resume or profile | `data/resume.txt` and `data/profile.json` don't exist, and `years_experience` is empty | Resume-match scoring is always 0, and AI tailoring has nothing to work from |
| No Indian job-board source | Adzuna keys are empty | No hybrid listings with salaries from India |
| No UI | `config.py` mentions a "Settings tab", but there is no app file | Only `python jobs.py --fetch` works |

---

## 2. Where the money is (pay tiers)

These are rough market bands for **senior / lead data engineers in India**, as total yearly pay. Check them on levels.fyi, AmbitionBox or Glassdoor before you negotiate.

| Tier | Employer type | Typical total pay | Examples |
|---|---|---|---|
| **S** | US/EU companies hiring remotely in India, paid in USD (through a contractor or employer-of-record arrangement) | ₹60 – 150+ LPA | Verisma-type listings, remote-first startups, Toptal, Turing, and Mercor/micro1 contract work |
| **A** | Global tech companies with India engineering offices | ₹50 – 120 LPA (incl. stock) | Databricks, Stripe, Uber, Atlassian, Rippling, Confluent, Snowflake, LinkedIn, Google, Microsoft, Coinbase, Okta, Zscaler, Rubrik, MongoDB |
| **B** | Well-funded Indian product companies and fintech | ₹35 – 80 LPA | CRED, Razorpay, Zerodha, Groww, Meesho, Swiggy, Zepto, PhonePe, Atlan, Sarvam, Hevo |
| **C** | Mid-size SaaS, global in-house tech centers of non-tech firms | ₹25 – 50 LPA | Cummins, ServiceTitan, Porch, Resilinc |
| **D** | IT services and consulting | ₹15 – 35 LPA | NTT DATA, Srijan, Photon, PradeepIT, TechBiz |

**Strategy:** put about 80% of your effort into tiers S and A, use B as a fallback, and apply to C and D only to practice interviewing.

---

## 3. Your profile (the biggest lever, and not code)

1. **Pick a specialisation that pays more.** Lakehouse (Databricks/Spark/Delta/Iceberg), streaming (Kafka/Flink), and data platforms for AI/ML (feature stores, vector databases, LLM data pipelines) pay noticeably more than general ETL work.
2. **Aim for "Staff" or "Data Platform Software Engineer" titles**, not just "Data Engineer." The best-paying roles at Databricks, Stripe and Notion are titled *Software Engineer, Data Platform*.
3. **Show results with numbers in every bullet:** terabytes per day, cost saved, latency, SLAs, number of pipelines, team size. `ats.py` already checks for this.
4. **Get one credential that matches the target employers:** Databricks Data Engineer Professional, or the AWS/GCP data certification. Do this before brushing up on LeetCode.
5. **Prepare for the interview format top companies use:** data-intensive system design, SQL and Spark tuning, and medium-level DSA in Python. Tier-S remote roles add a take-home and async-communication checks.
6. **Negotiate:** always get a competing offer. Quote numbers in total yearly pay including stock, and for USD roles, in USD.

---

## 4. Code changes to make the tool pay-first

In priority order:

### P0: fix what currently loses good jobs
- [ ] **Age filter:** only apply the 45-day cutoff to job-board aggregators, not to company career boards. Those boards only list open jobs, so their old post dates don't mean a job is closed. (`jobs.py` `evaluate`)
- [ ] **Allow onsite and hybrid roles in your city** for tier A/B companies. Add `allowed_onsite_cities` to the profile (for example `["bengaluru", "bangalore"]`) and keep onsite roles there.
- [ ] **Widen the title matching:** add "software engineer, data", "data platform", "data infrastructure", "ml platform" and "feature store" to `target_roles`, plus "staff" variants. Title variations are why the Lever boards return nothing.
- [ ] **Create `data/resume.txt` and `data/profile.json`** (years of experience, name, contact details) so resume matching and AI tailoring work.

### P1: rank by expected pay
- [ ] Add a **`company_tiers`** map to the profile (company name → S/A/B/C/D) and an **estimated pay range** per tier.
- [ ] Add an **`est_pay_lpa`** column: the actual salary when the listing gives one; otherwise the tier estimate; otherwise a guess from title words (staff/principal > lead > senior).
- [ ] **Change the score so pay counts most.** Pay should be about 50% of the score (scaled linearly from your minimum up to ₹150 LPA). Seniority and remote status should be about 20%, and resume fit about 30%. Sort by `est_pay_lpa`.
- [ ] **Remove listings from IT-services firms (tier D) by default.** Add an `exclude_companies` list with a toggle to show them.

### P2: get more high-paying listings
- [ ] Add to the career-board watchlist:
  - **Greenhouse:** `confluent`, `rippling`, `razorpay`, `phonepe`, `samsara`, `datadog`, `cloudflare`, `dbtlabsinc`, `postman`, `chargebee`, `harness`, `thoughtspot`
  - **Ashby:** `zepto`, `deel`, `remote`, `vercel`, `supabase`, `hightouch`
  - **Lever:** `swiggy`, `upstox`, `jupiter`

  Confirm each name with a test request; one that doesn't exist is skipped quietly.
- [ ] **Add remote-pay sources:** Wellfound (formerly AngelList), plus the public Workday job feeds for Uber, Atlassian and Salesforce.
- [ ] **Turn on Adzuna India** (free key) with `salary_min` set to ₹40 LPA.
- [ ] **Run a daily automatic fetch** with Windows Task Scheduler: `.venv\Scripts\python.exe jobs.py --fetch`.

### P3: apply faster and track results
- [ ] A small UI (Flask/Streamlit) showing a ranked list → AI-tailored resume → cover letter → "applied" status. `ai.py` and `ats.py` already do the tailoring and scoring.
- [ ] Track each application through `status` (new → applied → screen → interview → offer) and keep notes in `notes`. Add a weekly count of how many applications lead to interviews.

---

## 5. Weekly routine

| Day | Action |
|---|---|
| Daily (automatic) | Fetch runs; review the top 10 by expected pay |
| Mon / Wed / Fri | Apply to 5 tier S/A roles, each with a tailored resume aiming for an ATS score of 75 or more |
| Tue / Thu | Ask for referrals: message 3–5 engineers at tier S/A target companies on LinkedIn (referrals get many more interviews than cold applications) |
| Weekends | 1 system design + 1 Spark/SQL deep-dive + DSA practice |
| Monthly | Update `company_tiers` and pay bands based on interviews and offers |

**Targets:** about 15 good applications a week, at least a 10% interview rate, and at least 2 offers running in parallel to negotiate with.
