"""Free, offline ATS-style comparison of a resume against a job description.

Approximates what keyword-based applicant tracking systems check: hard-skill
coverage, other recurring JD keywords, title alignment, standard sections,
contact info and quantified achievements.
"""
import re
from collections import Counter

# canonical skill -> aliases (all lowercase). Tuned for data engineering roles.
SKILLS = {
    "python": ["python"], "sql": ["sql"], "scala": ["scala"], "java": ["java"], "go": ["golang"],
    "bash": ["bash", "shell scripting"],
    "spark": ["spark", "apache spark"], "pyspark": ["pyspark"], "spark sql": ["spark sql", "sparksql"],
    "hadoop": ["hadoop", "hdfs", "mapreduce"], "hive": ["hive"], "presto": ["presto"], "trino": ["trino"],
    "flink": ["flink"], "kafka": ["kafka"], "kinesis": ["kinesis"], "pub/sub": ["pub/sub", "pubsub"],
    "airflow": ["airflow"], "dagster": ["dagster"], "prefect": ["prefect"], "luigi": ["luigi"],
    "oozie": ["oozie"], "nifi": ["nifi"], "dbt": ["dbt"], "fivetran": ["fivetran"], "airbyte": ["airbyte"],
    "informatica": ["informatica"], "talend": ["talend"], "ssis": ["ssis"],
    "snowflake": ["snowflake"], "databricks": ["databricks"], "bigquery": ["bigquery", "big query"],
    "redshift": ["redshift"], "synapse": ["synapse"], "teradata": ["teradata"],
    "delta lake": ["delta lake", "delta tables"], "iceberg": ["iceberg"], "hudi": ["hudi"],
    "unity catalog": ["unity catalog"],
    "aws": ["aws", "amazon web services"], "azure": ["azure"], "gcp": ["gcp", "google cloud"],
    "s3": ["s3"], "glue": ["aws glue", "glue"], "emr": ["emr"], "lambda": ["lambda"], "athena": ["athena"],
    "adf": ["azure data factory", "adf"], "adls": ["adls", "data lake storage"], "dataflow": ["dataflow"],
    "dataproc": ["dataproc"], "cloud composer": ["cloud composer"],
    "postgresql": ["postgresql", "postgres"], "mysql": ["mysql"], "sql server": ["sql server", "mssql"],
    "oracle": ["oracle"], "mongodb": ["mongodb", "mongo"], "cassandra": ["cassandra"],
    "dynamodb": ["dynamodb"], "elasticsearch": ["elasticsearch", "opensearch"], "redis": ["redis"],
    "clickhouse": ["clickhouse"], "druid": ["druid"],
    "docker": ["docker"], "kubernetes": ["kubernetes", "k8s"], "terraform": ["terraform"],
    "ci/cd": ["ci/cd", "cicd", "continuous integration"], "git": ["git", "github", "gitlab"],
    "jenkins": ["jenkins"],
    "etl": ["etl"], "elt": ["elt"], "data modeling": ["data modeling", "data modelling", "dimensional model"],
    "data warehouse": ["data warehouse", "data warehousing", "dwh"], "data lake": ["data lake"],
    "lakehouse": ["lakehouse"], "star schema": ["star schema", "snowflake schema"],
    "batch processing": ["batch processing", "batch pipelines"],
    "streaming": ["streaming", "real-time", "real time", "stream processing"],
    "cdc": ["cdc", "change data capture", "debezium"],
    "data quality": ["data quality", "great expectations", "data validation"],
    "data governance": ["data governance", "data catalog", "lineage"],
    "data mesh": ["data mesh"], "medallion architecture": ["medallion"],
    "pandas": ["pandas"], "numpy": ["numpy"], "polars": ["polars"],
    "machine learning": ["machine learning", "ml pipelines"], "mlops": ["mlops", "mlflow"],
    "tableau": ["tableau"], "power bi": ["power bi", "powerbi"], "looker": ["looker"],
    "rest api": ["rest api", "restful", "apis"], "microservices": ["microservices"],
    "agile": ["agile", "scrum"], "performance tuning": ["performance tuning", "query optimization"],
    "distributed systems": ["distributed systems", "distributed computing"],
    "stakeholder management": ["stakeholder"], "mentoring": ["mentor", "mentoring", "mentorship"],
    "leadership": ["team lead", "led a team", "leadership"],
    "llm": ["llm", "generative ai", "genai"], "vector database": ["vector database", "vector db"],
}

STOPWORDS = set("""
a about above across after again against all also am an and any are as at be because been before being
below between both but by can could did do does doing down during each etc few for from further had has
have having he her here hers him his how i if in into is it its itself just me more most my no nor not
of off on once only or other our ours out over own same she should so some such than that the their them
then there these they this those through to too under until up very was we were what when where which
while who whom why will with would you your yours within across per via including include includes
ability able experience experienced years year strong excellent good great work working team teams
role responsibilities requirements required preferred plus bonus must nice candidate candidates
company join us we're you'll you're looking opportunity position job new using use used build building
help across well like make ensure knowledge understanding skills skill familiarity proficiency proficient
hands-on hands environment based including deliver delivering key high level highly join day days
equal employer benefits salary apply applicants status gender disability veteran race religion
""".split())

SECTION_PATTERNS = {
    "summary": r"\b(summary|profile|objective|about me)\b",
    "experience": r"\b(experience|employment|work history|professional background)\b",
    "skills": r"\b(skills|technical skills|technologies|tech stack|core competencies)\b",
    "education": r"\b(education|academic|degree|university|b\.?tech|b\.?e\.?|m\.?tech|bachelor|master)\b",
    "projects": r"\b(projects?)\b",
    "certifications": r"\b(certifications?|certified)\b",
}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower())


def _has(term: str, text: str) -> bool:
    # word-boundary match that also works for terms like "ci/cd" or "pub/sub"
    return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text) is not None


def find_skills(text: str) -> dict:
    """Return {canonical_skill: occurrence_count} for skills present in text."""
    t = _norm(text)
    found = {}
    for skill, aliases in SKILLS.items():
        terms = aliases or [skill]
        count = sum(len(re.findall(r"(?<![a-z0-9])" + re.escape(a) + r"(?![a-z0-9])", t)) for a in terms)
        if count:
            found[skill] = count
    return found


def _keywords(text: str, top: int = 25) -> list:
    """Recurring non-skill words/bigrams from the JD (likely domain terms an ATS would index)."""
    words = [w for w in re.findall(r"[a-z][a-z0-9+#./-]{2,}", _norm(text)) if w not in STOPWORDS]
    skill_terms = {a for s, al in SKILLS.items() for a in (al or [s])}
    counts = Counter(w for w in words if w not in skill_terms)
    bigrams = Counter(
        f"{a} {b}" for a, b in zip(words, words[1:]) if f"{a} {b}" not in skill_terms
    )
    picks = [(w, c) for w, c in counts.items() if c >= 2]
    picks += [(b, c * 1.5) for b, c in bigrams.items() if c >= 2]
    picks.sort(key=lambda x: -x[1])
    out, seen = [], set()
    for term, _ in picks:
        if any(term in s or s in term for s in seen):
            continue
        seen.add(term)
        out.append(term)
        if len(out) >= top:
            break
    return out


def _title_from_jd(jd: str) -> str:
    for line in (jd or "").splitlines():
        line = line.strip()
        if 3 < len(line) < 90 and re.search(r"engineer|architect|developer|lead|manager|analyst", line, re.I):
            return line
    return ""


def analyze(resume: str, jd: str, job_title: str = "") -> dict:
    r, j = _norm(resume), _norm(jd)
    jd_skills = find_skills(jd)
    res_skills = find_skills(resume)

    # weight skills by how often the JD mentions them (more mentions = more important)
    total_w = sum(min(c, 3) for c in jd_skills.values()) or 1
    matched_skills = sorted([s for s in jd_skills if s in res_skills], key=lambda s: -jd_skills[s])
    missing_skills = sorted([s for s in jd_skills if s not in res_skills], key=lambda s: -jd_skills[s])
    skill_score = sum(min(jd_skills[s], 3) for s in matched_skills) / total_w if jd_skills else 0.5

    kws = _keywords(jd)
    matched_kw = [k for k in kws if _has(k, r)]
    missing_kw = [k for k in kws if not _has(k, r)]
    kw_score = len(matched_kw) / len(kws) if kws else 0.5

    title = (job_title or _title_from_jd(jd)).lower()
    title_words = [w for w in re.findall(r"[a-z]+", title) if w not in STOPWORDS and len(w) > 2]
    title_score = (sum(1 for w in title_words if _has(w, r)) / len(title_words)) if title_words else 0.5

    sections = {name: bool(re.search(p, r)) for name, p in SECTION_PATTERNS.items()}
    core = ["summary", "experience", "skills", "education"]
    section_score = sum(sections[s] for s in core) / len(core)

    has_email = bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", resume or ""))
    has_phone = bool(re.search(r"(\+?\d[\d\s-]{8,}\d)", resume or ""))
    bullets = [ln for ln in (resume or "").splitlines() if ln.strip()]
    quantified = sum(1 for ln in bullets if re.search(r"\d+\s*(%|x|tb|gb|pb|m\b|k\b|million|hrs?|hours|users|pipelines)", ln, re.I))
    word_count = len(re.findall(r"\w+", resume or ""))
    fmt_score = (
        (0.25 if has_email else 0) + (0.25 if has_phone else 0)
        + min(quantified / 6, 1) * 0.3 + (0.2 if 350 <= word_count <= 1100 else 0.1)
    )

    jd_years = re.findall(r"(\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*)?years", j)
    score = round(100 * (0.5 * skill_score + 0.2 * kw_score + 0.1 * title_score
                         + 0.1 * section_score + 0.1 * fmt_score))

    tips = []
    if missing_skills:
        tips.append("Add these JD skills if you genuinely have them (skills section + a bullet that shows usage): "
                    + ", ".join(missing_skills[:8]))
    if title_score < 0.6 and title:
        tips.append(f"Mirror the job title '{title.strip()}' in your summary/headline.")
    for s in core:
        if not sections[s]:
            tips.append(f"Add a clearly labelled '{s.title()}' section - ATS parsers look for standard headings.")
    if quantified < 4:
        tips.append("Quantify more bullets (data volumes, latency/cost reductions, # pipelines, SLAs).")
    if not has_email or not has_phone:
        tips.append("Put email and phone as plain text at the top (not in a header/footer image).")
    if word_count > 1100:
        tips.append("Resume is long - trim older/irrelevant bullets to keep it to ~2 pages.")
    if word_count < 350:
        tips.append("Resume looks thin - expand experience bullets with tools used and impact.")
    if jd_years:
        tips.append(f"JD asks for ~{max(map(int, jd_years))}+ years - state your total years explicitly in the summary.")

    return {
        "score": max(0, min(100, score)),
        "breakdown": {
            "hard_skills": round(skill_score * 100), "keywords": round(kw_score * 100),
            "title_match": round(title_score * 100), "sections": round(section_score * 100),
            "format_impact": round(fmt_score * 100),
        },
        "matched_skills": matched_skills, "missing_skills": missing_skills,
        "matched_keywords": matched_kw, "missing_keywords": missing_kw,
        "sections": sections, "quantified_bullets": quantified, "word_count": word_count,
        "tips": tips,
    }
