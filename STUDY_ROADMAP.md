# Senior Data Engineer: job plan and study roadmap

Written 2026-10-18. Based on `data/resume.txt` compared with the 89 job descriptions in `data/jobs.db`.

Target: Senior Data Engineer in India (remote or hybrid in Bengaluru), **₹25 LPA or more**. Current pay is ₹15 LPA, with 4 years of experience.

---

## 1. What the market asks for

Share of the 89 saved job descriptions that mention each skill:

| Skill | % of jobs | Your status |
|---|---|---|
| SQL, Python, ETL, data quality, CI/CD | 43–75% | ✅ Strong |
| AWS / Azure / Spark / Databricks / Airflow | 32–40% | ✅ Strong |
| **Data modeling** (dimensional, Kimball, SCDs) | **40%** | ❌ Not on resume |
| **Streaming** (Kafka, Spark Structured Streaming) | **37%** (Kafka alone: 19%) | ❌ Real gap |
| **Data governance** | **35%** | ⚠️ You have done it (Unity Catalog, RBAC provisioning) but the resume doesn't say so |
| **dbt** | **30%** | ❌ Real gap |
| Leadership / stakeholder management | 15–28% | ⚠️ You have done it (mentoring, leading production support) but the resume doesn't say so |
| **Snowflake** | **24%** | ❌ Real gap |
| GCP / BigQuery | 15–22% | ❌ Gap, lower priority |
| Performance tuning | 20% | ⚠️ You have done it (23 h → 15 min) but the resume doesn't say so |
| Lakehouse / Delta Lake | 12–17% | ⚠️ You use Databricks, but the resume doesn't mention these terms |
| Terraform / Docker / Kubernetes | 8–14% | ❌ Gap, lower priority |
| LLM / GenAI for data | 14% | ⚠️ Partly covered by your hackathon project |

**What this means:** about half of your gaps only need rewording. The skills you actually need to learn are **dimensional modeling, dbt, Kafka/streaming and Snowflake**. Data-engineering system design is the interview skill you need most to be hired as a senior.

---

## 2. Resume fixes (this week, before you apply)

1. **Add a two-line summary** at the top, for example: "Data Engineer with 5 years building and migrating PySpark/Databricks pipelines on AWS and Azure for banking and healthcare. Strong in performance tuning, data quality automation and data governance (Unity Catalog, RBAC)."
2. **Retitle the Moody's role** as `Data Engineer (Data Operations)`, but only if it matches what HR will confirm in a background check. The work you list there is data engineering.
3. **Use the market's keywords** in bullets you already have:
   - S3 transfer: "…performance tuning…reduced runtime from 23 h to 15 min"
   - Databricks migration: "…to a Databricks **Lakehouse** (Delta Lake, Unity Catalog)…"
   - Access provisioning: "…automated **data governance** and RBAC…"
   - "One of two India-based engineers" → "**Led** India-side production support and releases; worked with US **stakeholders**"
4. **Fix the typos:** "to5 minutes", "reliabilityand", "criticalenterprise", "toMicrosoft", "for25+ ETLpipelinesacross 5projects, includinganInvestigative Auditto", "in30%", "ininfrastructure", "theirneeds", "aConvolutional", "formalaria", "to93%", "Built ina", "inComputer", "tested,and", "Git,GitHub", and the extra comma in "AWS Glue,)".
5. **Be ready to explain the Dec 2023 – Jul 2024 gap** in one line, or name it on the resume (for example a career break, study or relocation).
6. **Add skills to the resume only after you finish the matching project in section 4.**

---

## 3. Where to apply

### Two tracks: product companies (the goal) and service companies (practice and backup)

**Product companies** pay more: ₹35–80 LPA against ₹15–35 LPA for a senior DE. They also give you work that leads to Staff and Lead roles. **Service companies** usually interview in fewer, easier rounds and decide faster. That makes them good for:
- **Practice:** schedule service-company interviews first, in weeks 1–6. They let you practise SQL, Spark and your project stories before your product interviews.
- **A backup offer:** a written offer gives you leverage when you negotiate with product companies.
- **Watch out:** don't accept a service offer at about ₹20 LPA just because it comes first. Your floor is ₹25 LPA.

The board now marks 35 service, consulting and staffing firms and ranks them 15 points lower, so product companies come first. You can edit the list, or hide those firms completely, under **Settings → Service companies**.

### Apply now: from the board, with requirements of 6 years or less

Before you apply to any "Worldwide" job, check that the company hires in India.

**Product companies (priority):**

| Job | Company | Required years | Pay |
|---|---|---|---|
| Senior Data Engineer (India) | Karat | 5 | not listed |
| Sr Data Engineer | Porch Group | 5 | ₹24.75–34.65 LPA |
| Senior Data Analytics Engineer | Ultimus Fund Solutions | 3 | USD 115–165k (check India eligibility) |
| Senior Data Engineer | Correlation One | 4 | not listed |
| Senior Data Analytics Engineer | Trafilea | 4 | not listed |
| Staff Analytics Engineer | Alpaca | 4 | not listed (this role needs dbt) |
| Senior Data Engineer | Unifonic | 6 | not listed |
| Staff Data Platform Engineer | Kargo | not stated | not listed (a stretch) |

**Service companies (practice and backup):**

| Job | Company | Required years |
|---|---|---|
| Lead Data Engineer | Lumiq (BFSI data, which suits your banking background) | 6 |
| Senior Data Engineer | Deep DSG | 5 |
| Senior Data Engineer | Opinov8 | 5 |
| Senior Data Engineer – Databricks | Srijan Technologies | 5 |
| Principal Engineer (Big Data) | PradeepIT | 6 |

Skip the Director, Architect and 8–12-year roles for now: Grüns, Vrinda, Verisma, NTT DATA, ISHIR, Precision Medicine and Lingaro.

**Large service firms that hire senior DEs in Bengaluru** (apply on their career sites or Naukri): Tiger Analytics, Fractal, Sigmoid, Tredence, LatentView and Quantiphi. These data-focused consultancies pay better than general IT services. Also try Thoughtworks, EPAM and Publicis Sapient.

### Where the best-paying jobs are (tiers from PLAN.md §2)

The board only searches remote-job feeds. Most Bengaluru jobs paying ₹35 LPA or more are hybrid roles at product companies. You will find those on LinkedIn, Naukri, Instahyre, Cutshort and company career pages:

- **Tier B (₹35–80 LPA), the best fit for 4–5 years:** Razorpay, CRED, PhonePe, Groww, Meesho, Swiggy, Zepto, Atlan, Hevo, Sarvam
- **Tier A (₹50–120 LPA), a stretch now, realistic after this roadmap:** Databricks, Atlassian, Uber, Rippling, Confluent, Snowflake, Okta, Zscaler
- **Fintech and banking teams** value your Moody's banking-platform experience.

**Weekly target:** 10–15 tailored applications (about 70% product, 30% service) and 3 referral requests. Ask former Optum and Moody's colleagues who now work at Tier A/B companies. Referrals get far more callbacks than cold applications.

---

## 4. Study roadmap (12 weeks, about 10–12 hours a week next to your job)

Each block ends with something you can show: a GitHub project, a resume bullet or interview practice. Keep applying while you study. Don't wait until you finish.

### Weeks 1–2: Interview basics and resume
- **SQL (daily, 45 min):** window functions, gaps and islands, sessionization, running totals, dedup, SCD queries. Use the DataLemur and LeetCode SQL 50 and Hard sets.
- **Python:** arrays, hashmaps, strings, sorting and heaps at LeetCode easy/medium level, about 30 problems. Also practise data-wrangling problems such as parsing logs and merging intervals.
- Finish the resume fixes from section 2 and start applying.

### Weeks 3–4: Data modeling (your biggest gap, in 40% of jobs)
- Read Kimball's *The Data Warehouse Toolkit*, chapters 1–6: star schema, fact types, SCD types 1/2/6, conformed dimensions. Then learn Data Vault basics and one-big-table (OBT) design, and when to use each.
- Practise: model 3 business cases (ride-hailing, e-commerce orders, a payments ledger) on paper, then explain them out loud.

### Weeks 5–6: dbt and Snowflake (30% and 24% of jobs)
- Do the free dbt Fundamentals course and the Snowflake free trial (hands-on essentials).
- **Project 1, "Modern ELT warehouse":** public data such as NYC Taxi → Snowflake → dbt (staging, intermediate and marts layers; SCD2 snapshots; tests; docs) → Airflow orchestration → GitHub Actions CI.
- Resume bullet you can add after: dbt, Snowflake, dimensional modeling.

### Weeks 7–8: Streaming with Kafka (37% of jobs)
- Learn Kafka basics: topics, partitions, consumer groups, offsets, exactly-once delivery, schema registry. Learn Spark Structured Streaming: watermarks, stateful aggregations, checkpointing.
- **Project 2, "Real-time pipeline":** Docker Compose running Kafka → Spark Structured Streaming → Delta Lake or Iceberg, with late-data handling and a small dashboard. Write a README that explains your design choices.

### Weeks 9–10: Spark in depth and data-engineering system design
- Spark internals: the DAG, stages, shuffles, partitioning, skew (salting, AQE), broadcast joins, file sizing, Z-order and liquid clustering. Interviews will ask how you got 23 h down to 15 min, so prepare the numbers.
- Read the first half of *Designing Data-Intensive Applications*, plus Joe Reis's *Fundamentals of Data Engineering*.
- **Practise designing 6 systems out loud:** a clickstream analytics platform, CDC from Postgres to a lakehouse, a fraud-detection feature pipeline, a data quality framework, backfill strategy, and multi-tenant governance.

### Weeks 11–12: Platform skills, polish and mock interviews
- Terraform basics (deploy Project 1's S3 and IAM) and Docker. That covers the 8–14% asks.
- Optional: GCP/BigQuery basics, or the **Databricks Data Engineer Professional** certification. The certification builds on work you already do and shows on your resume.
- Do 2 mock interviews a week, for example on Pramp or with friends. Prepare 8 STAR stories: the migration, the 23 h→15 min fix, the 2.3M-record validation, the purge pipeline, mentoring, the 1.2M-record incident, a conflict, and a failure.

### Ongoing
- Ask for at least ₹25 LPA. With your current ₹15 LPA, ₹28–35 LPA is a realistic first ask at Tier B/C companies. Check bands on levels.fyi and AmbitionBox before you name a number.
- Each time you finish a project, re-run the ATS match on the board to see how much your score improves.

---

## 5. Weekly checklist

- [ ] 5 SQL problems and 5 Python problems
- [ ] Roadmap block for the week (about 6 h)
- [ ] 10–15 applications and 3 referral requests
- [ ] Update each application's status on the board (127.0.0.1:5055)
- [ ] 1 mock interview (from week 9)
