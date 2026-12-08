"""Cover letter + ATS resume tailoring.

Backends (picked automatically, or set "ai_backend" in Settings):
  api       - Anthropic API via the official SDK (needs ANTHROPIC_API_KEY, billed per use)
  cli       - Claude Code CLI in headless mode (uses your logged-in Claude plan, no API key)
  template  - free offline fallback (templated cover letter, keyword suggestions only)
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import ats
from config import anthropic_key_present

CLAUDE_CLI = shutil.which("claude") or str(Path.home() / ".local" / "bin" / "claude.exe")

SYSTEM = """You are an expert technical recruiter and resume writer for senior data engineering roles \
(Spark, cloud data platforms, pipelines, warehousing, streaming). You write for an Indian candidate targeting \
senior, remote or hybrid roles.

Hard rules - never break them:
- Never invent employers, titles, dates, degrees, certifications, metrics or tools the resume does not support.
- You may rephrase, reorder, merge, tighten and re-emphasise what is already there, and use the job \
description's exact terminology for things the candidate demonstrably did.
- If an important JD skill is missing from the resume, do NOT add it to the resume; list it under \
"gaps" so the candidate can decide.
- Keep ATS-safe formatting: plain text, standard section headings, '-' bullets, no tables/columns/emojis."""

RESUME_SCHEMA = {
    "type": "object",
    "properties": {
        "tailored_resume": {"type": "string", "description": "Full rewritten resume, plain text, ATS-safe"},
        "changes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "section": {"type": "string"},
                    "before": {"type": "string"},
                    "after": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["section", "before", "after", "reason"],
                "additionalProperties": False,
            },
        },
        "keywords_added": {"type": "array", "items": {"type": "string"}},
        "gaps": {"type": "array", "items": {"type": "string"},
                 "description": "JD requirements the resume does not support - candidate should address honestly"},
    },
    "required": ["tailored_resume", "changes", "keywords_added", "gaps"],
    "additionalProperties": False,
}

COVER_SCHEMA = {
    "type": "object",
    "properties": {
        "cover_letter": {"type": "string"},
        "subject_line": {"type": "string", "description": "Email subject line for the application"},
    },
    "required": ["cover_letter", "subject_line"],
    "additionalProperties": False,
}


def active_backend(profile) -> str:
    choice = profile.get("ai_backend", "auto")
    if choice != "auto":
        return choice
    if anthropic_key_present():
        return "api"
    if os.path.exists(CLAUDE_CLI):
        return "cli"
    return "template"


# ---------------------------------------------------------------- backends

def _call_api(prompt, schema, profile):
    import anthropic

    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model=profile.get("ai_model") or "claude-opus-5-5",
        max_tokens=16000,
        system=SYSTEM,
        messages=[{"role": "user", "content": prompt}],
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": schema}},
        # if a safety classifier declines, let the API retry on a suitable fallback model
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("The model declined this request. Try rephrasing the job description.")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Response was cut off (resume too long). Try trimming the resume.")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


def _call_cli(prompt, schema, profile):
    full = (
        f"{prompt}\n\nRespond with ONLY a JSON object (no markdown fences, no commentary) "
        f"matching this JSON schema:\n{json.dumps(schema)}"
    )
    cmd = [CLAUDE_CLI, "-p", "--output-format", "json", "--tools", "",
           "--no-session-persistence", "--system-prompt", SYSTEM]
    if profile.get("ai_model"):
        cmd += ["--model", profile["ai_model"]]
    proc = subprocess.run(cmd, input=full, capture_output=True, text=True, encoding="utf-8",
                          timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        envelope = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"Claude CLI failed: {(proc.stderr or proc.stdout)[:500]}")
    if envelope.get("is_error"):
        raise RuntimeError(f"Claude CLI error: {envelope.get('result', '')[:500]}")
    result = envelope.get("result", "")
    match = re.search(r"\{.*\}", result, re.S)
    if not match:
        raise RuntimeError("Claude CLI did not return JSON.")
    return json.loads(match.group(0))


def _call(prompt, schema, profile):
    backend = active_backend(profile)
    if backend == "api":
        return _call_api(prompt, schema, profile), backend
    if backend == "cli":
        return _call_cli(prompt, schema, profile), backend
    return None, "template"


# ---------------------------------------------------------------- features

def _context(resume, jd, company, role, profile):
    me = ", ".join(f"{k}: {profile[k]}" for k in ("name", "email", "phone", "linkedin",
                                                    "current_location", "years_experience") if profile.get(k))
    return (f"<candidate_details>{me}</candidate_details>\n"
            f"<target_role>{role or 'see JD'} at {company or 'see JD'}</target_role>\n"
            f"<job_description>\n{jd}\n</job_description>\n"
            f"<resume>\n{resume}\n</resume>")


def tailor_resume(resume, jd, company, role, profile):
    before = ats.analyze(resume, jd, role)
    prompt = (
        _context(resume, jd, company, role, profile)
        + "\n\nA keyword ATS scan of the resume against this JD found:\n"
        + f"- missing skills: {', '.join(before['missing_skills']) or 'none'}\n"
        + f"- missing keywords: {', '.join(before['missing_keywords'][:15]) or 'none'}\n\n"
        "Rewrite the resume to maximise ATS match and recruiter appeal for THIS job:\n"
        "1. Headline + 3-4 line summary mirroring the job title, total years and the JD's top requirements.\n"
        "2. Skills section grouped (Languages / Big Data / Cloud / Orchestration / Warehousing / DevOps), "
        "JD terms first - only skills evidenced in the resume.\n"
        "3. Reorder and reword experience bullets so the most JD-relevant come first; start with strong "
        "verbs, keep every existing metric, and use the JD's wording where it truthfully applies.\n"
        "4. Emphasise seniority signals (ownership, architecture decisions, mentoring, stakeholder work) "
        "where the resume supports them.\n"
        "5. List each meaningful edit in 'changes' and every unsupported JD requirement in 'gaps'."
    )
    data, backend = _call(prompt, RESUME_SCHEMA, profile)
    if data is None:
        data = {
            "tailored_resume": resume,
            "changes": [],
            "keywords_added": [],
            "gaps": before["missing_skills"],
            "note": "No AI backend available - showing your original resume with keyword guidance only. "
                    "Install/log in to Claude Code or set ANTHROPIC_API_KEY for automatic rewriting.",
        }
    data["backend"] = backend
    data["ats_before"] = before
    data["ats_after"] = ats.analyze(data["tailored_resume"], jd, role)
    return data


def cover_letter(resume, jd, company, role, profile, tone="confident", extra=""):
    prompt = (
        _context(resume, jd, company, role, profile)
        + f"\n<tone>{tone}</tone>\n<extra_notes>{extra}</extra_notes>\n\n"
        "Write a cover letter for this application (250-350 words, 4 short paragraphs):\n"
        "- Opening: the exact role, and a one-line hook connecting the candidate's strongest relevant "
        "achievement to the company's need.\n"
        "- Body: 2-3 concrete, quantified accomplishments from the resume mapped to the JD's top "
        "requirements; show senior-level ownership.\n"
        "- Mention remote/hybrid readiness (async communication, overlapping time zones) if the role is remote.\n"
        "- Close: confident call to action. Sign off with the candidate's name and contact details.\n"
        "No clichés ('I am writing to express my interest'), no invented facts, no placeholders "
        "like [Company] - use the real names or omit."
    )
    data, backend = _call(prompt, COVER_SCHEMA, profile)
    if data is None:
        data = _template_cover_letter(resume, jd, company, role, profile)
    data["backend"] = backend
    return data


def _template_cover_letter(resume, jd, company, role, profile):
    report = ats.analyze(resume, jd, role)
    skills = ", ".join(report["matched_skills"][:6]) or "modern data engineering tooling"
    name = profile.get("name") or "Your Name"
    yrs = profile.get("years_experience")
    company = company or "your team"
    role = role or "Senior Data Engineer"
    letter = f"""Dear Hiring Team at {company},

I'm applying for the {role} role. {'With ' + yrs + ' years' if yrs else 'With several years'} of building and \
operating production data platforms, I've worked hands-on with {skills} - the same stack your team describes.

In my recent roles I have designed reliable batch and streaming pipelines, modelled data for analytics and \
reporting, and owned data quality and cost/performance tuning end to end. [Add 1-2 quantified wins from your \
resume here.]

I'm comfortable working remotely or hybrid with distributed teams - clear written communication, documented \
designs, and overlap with your core hours.

I'd welcome a conversation about how I can help {company} scale its data platform.

Best regards,
{name}
{profile.get('email', '')}  {profile.get('phone', '')}  {profile.get('linkedin', '')}"""
    return {"cover_letter": letter, "subject_line": f"Application - {role} - {name}",
            "note": "Template mode (no AI backend). Fill in the bracketed part."}
