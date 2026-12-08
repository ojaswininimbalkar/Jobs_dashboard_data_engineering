"""User profile / preferences, stored in data/profile.json and editable from the Settings tab."""
import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
PROFILE_PATH = DATA_DIR / "profile.json"
RESUME_PATH = DATA_DIR / "resume.txt"
DB_PATH = DATA_DIR / "jobs.db"

DEFAULT_PROFILE = {
    # About you (used in cover letters)
    "name": "",
    "email": "",
    "phone": "",
    "linkedin": "",
    "current_location": "India",
    "years_experience": "",

    # Job search preferences
    "target_roles": [
        "data engineer", "data engineering", "data platform", "analytics engineer",
        "big data", "etl developer", "etl engineer", "data architect", "data infrastructure",
        "dataops", "lakehouse", "databricks engineer", "spark engineer", "snowflake engineer",
        "data pipeline", "cloud data engineer",
    ],
    "seniority_keywords": [
        "senior", "sr.", "sr ", "lead", "staff", "principal", "architect",
        "manager", "head of", "director", " ii", " iii",
    ],
    "exclude_title_keywords": [
        "intern", "internship", "junior", "jr.", "jr ", "entry level", "trainee",
        "graduate", "freelance", "annotator", "contract-to-hire",
    ],
    # IT-services, consulting, staffing and outsourcing firms. Their jobs are kept but ranked below
    # product companies, or hidden when hide_service_companies is on. Matched as whole words in
    # the company name, so "ey" won't hit "Disney".
    "hide_service_companies": False,
    "service_company_penalty": 15,
    "service_companies": [
        # Big IT services and consulting
        "tcs", "tata consultancy", "infosys", "wipro", "hcl", "tech mahindra", "cognizant",
        "accenture", "capgemini", "ltimindtree", "lti", "mindtree", "mphasis", "hexaware",
        "ntt data", "persistent systems", "coforge", "birlasoft", "zensar", "cyient", "sonata software",
        "l&t technology", "ltts", "virtusa", "ust", "ust global", "genpact", "ibm", "dxc", "atos",
        "deloitte", "ey", "ernst & young", "kpmg", "pwc", "pricewaterhousecoopers", "kpit",
        "mastek", "happiest minds", "tavant", "quantiphi", "tiger analytics", "fractal", "mu sigma",
        "latentview", "sigmoid", "thoughtworks", "globant", "epam", "endava", "publicis sapient",
        "nagarro", "incedo", "impetus", "tredence", "affine", "brillio", "concentrix", "teleperformance",
        "taskus", "kbr", "transperfect",
        # Smaller services, staffing and agencies seen on the board
        "photon", "srijan", "pradeepit", "techbiz", "jimmy technologies", "lingaro", "ishir",
        "iwconnect", "opinov8", "nucleusteq", "dura digital", "dvt", "blend360", "addepto",
        "joyful craftsmen", "opsbrasil", "vrinda international", "xperteez", "vizx", "allshore",
        "r.s.consultants", "proximity works", "precision aq", "curvion", "digital forms", "lumiq",
        "deep dsg", "mercor", "micro1", "turing", "toptal",
    ],
    # Any company whose name contains one of these words is treated as services too.
    "service_company_keywords": [
        "consult", "consultancy", "consulting", "staffing", "recruit", "outsourc", "manpower",
        "talent", "infotech", "it services", "it solutions", "technology services",
    ],
    "min_salary_lpa": 25,                  # 25 LPA = 25,00,000 INR / year
    "include_undisclosed_salary": True,    # most remote listings hide pay; keep them, flagged
    "remote_only": False,                  # False = remote + hybrid
    "allow_onsite": True,                  # also keep on-site jobs (scored lowest)
    # A remote job is kept only if its location restriction mentions one of these (or has none)
    "allowed_locations": [
        "worldwide", "anywhere", "global", "india", "asia", "apac",
        "bengaluru", "bangalore", "hyderabad", "pune", "mumbai", "gurgaon", "gurugram",
        "noida", "chennai", "delhi", "kolkata", "ahmedabad",
    ],
    # Company career boards to watch (public Greenhouse / Lever / Ashby feeds, no key needed).
    # Add a company by its board slug, e.g. jobs.lever.co/<slug> or boards.greenhouse.io/<slug>.
    "company_boards": {
        "greenhouse": ["databricks", "rubrik", "druva", "groww", "mongodb", "sumologic", "coinbase",
                       "stripe", "twilio", "okta", "gitlab", "elastic", "airbnb", "zscaler",
                       "fivetran", "sigmacomputing"],
        "lever": ["meesho", "cred", "paytm", "zeta", "palantir", "hevodata"],
        "ashby": ["atlan", "notion", "ramp", "sarvam", "clickhouse", "astronomer", "airbyte"],
    },
    "fx_to_inr": {"USD": 88, "EUR": 103, "GBP": 118, "CAD": 64, "AUD": 58, "SGD": 68, "INR": 1},

    # Optional free API key for Indian (hybrid/on-site) listings: https://developer.adzuna.com/
    "adzuna_app_id": "",
    "adzuna_app_key": "",

    # AI backend: "auto" -> Anthropic API if ANTHROPIC_API_KEY is set, else Claude Code CLI, else templates
    "ai_backend": "auto",
    "ai_model": "claude-opus-5-5",
}


def load_profile() -> dict:
    profile = dict(DEFAULT_PROFILE)
    if PROFILE_PATH.exists():
        try:
            profile.update(json.loads(PROFILE_PATH.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            pass
    return profile


def save_profile(updates: dict) -> dict:
    profile = load_profile()
    for key, value in updates.items():
        if key in DEFAULT_PROFILE:
            profile[key] = value
    PROFILE_PATH.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    return profile


def load_resume() -> str:
    return RESUME_PATH.read_text(encoding="utf-8") if RESUME_PATH.exists() else ""


def save_resume(text: str) -> None:
    RESUME_PATH.write_text(text, encoding="utf-8")


def anthropic_key_present() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))
