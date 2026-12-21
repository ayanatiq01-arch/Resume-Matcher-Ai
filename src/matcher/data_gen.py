"""Seeded synthetic data generator for candidates, jobs and application outcomes.

Determinism guarantees (same seed => byte-identical files):
  * a private ``random.Random(seed)`` instance is used (no global state);
  * no wall-clock time is read: all timestamps derive from a fixed anchor date;
  * JSON is serialised with sorted keys and a fixed UTF-8 / "\\n" encoding;
  * all iteration happens over lists/tuples (never over unordered sets).

Usage:
    python -m matcher.data_gen --seed 42 --out data/synthetic
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

DEFAULT_SEED = 42
N_CANDIDATES = 300
N_JOBS = 60
N_APPLICATIONS = 1200

# Fixed window (6 months). Never use datetime.now() here: it breaks reproducibility.
WINDOW_START = datetime(2026, 1, 1, 0, 0, 0)
WINDOW_DAYS = 181  # 1 Jan .. 30 Jun 2026

CITIES = [
    "Karachi", "Lahore", "Islamabad", "Rawalpindi", "Faisalabad",
    "Peshawar", "Multan", "Hyderabad", "Quetta", "Sialkot",
]

# canonical skill -> messy surface forms seen in real resumes
SKILL_ALIASES: dict[str, list[str]] = {
    "Python": ["Python", "python", "PYTHON", "py", "Python3"],
    "JavaScript": ["JavaScript", "javascript", "JS", "Javascript"],
    "TypeScript": ["TypeScript", "typescript", "TS"],
    "Node.js": ["Node.js", "NodeJS", "node js", "nodejs", "Node"],
    "React": ["React", "ReactJS", "React.js", "react"],
    "SQL": ["SQL", "sql", "Sql"],
    "PostgreSQL": ["PostgreSQL", "Postgres", "postgres", "psql"],
    "MongoDB": ["MongoDB", "mongo", "Mongo DB"],
    "Docker": ["Docker", "docker", "Docker "],
    "Kubernetes": ["Kubernetes", "k8s", "K8s"],
    "AWS": ["AWS", "aws", "Amazon Web Services"],
    "Git": ["Git", "git", "GIT"],
    "FastAPI": ["FastAPI", "fastapi", "Fast API"],
    "Django": ["Django", "django"],
    "Flask": ["Flask", "flask"],
    "Machine Learning": ["Machine Learning", "machine learning", "ML"],
    "Deep Learning": ["Deep Learning", "deep learning", "DL"],
    "scikit-learn": ["scikit-learn", "sklearn", "Scikit-Learn"],
    "PyTorch": ["PyTorch", "pytorch", "torch"],
    "TensorFlow": ["TensorFlow", "tensorflow", "TF"],
    "Pandas": ["Pandas", "pandas"],
    "NumPy": ["NumPy", "numpy", "Numpy"],
    "NLP": ["NLP", "nlp", "Natural Language Processing"],
    "Java": ["Java", "java"],
    "C++": ["C++", "cpp", "c++"],
    "Spark": ["Spark", "PySpark", "pyspark", "Apache Spark"],
    "Airflow": ["Airflow", "airflow", "Apache Airflow"],
    "Linux": ["Linux", "linux"],
    "REST APIs": ["REST APIs", "REST", "restful api", "rest api"],
}
CANONICAL_SKILLS = list(SKILL_ALIASES)  # insertion-ordered => deterministic

# job title -> core skill pool
TITLE_POOLS: dict[str, list[str]] = {
    "Machine Learning Engineer": ["Python", "Machine Learning", "scikit-learn", "PyTorch", "Pandas", "NumPy", "Docker", "Git", "SQL"],
    "Data Engineer": ["Python", "SQL", "Spark", "Airflow", "PostgreSQL", "AWS", "Docker", "Linux", "Git"],
    "Backend Developer": ["Python", "FastAPI", "Django", "Flask", "PostgreSQL", "REST APIs", "Docker", "Git", "SQL"],
    "Full Stack Developer": ["JavaScript", "TypeScript", "React", "Node.js", "MongoDB", "REST APIs", "Git", "SQL"],
    "NLP Engineer": ["Python", "NLP", "Deep Learning", "PyTorch", "TensorFlow", "Pandas", "Git", "Docker"],
    "DevOps Engineer": ["Docker", "Kubernetes", "AWS", "Linux", "Git", "Python", "PostgreSQL"],
    "Data Analyst": ["SQL", "Python", "Pandas", "NumPy", "PostgreSQL", "Git"],
    "Software Engineer": ["Java", "C++", "Python", "SQL", "Git", "Linux", "REST APIs", "Docker"],
}
TITLES = list(TITLE_POOLS)
SENIORITY = ["Junior ", "", "", "Senior "]

# ----------------------------------------------------------------------------
# Candidates
# ----------------------------------------------------------------------------

def _mess_up(rng: random.Random, canonical: str) -> str:
    """Return a messy surface form of a skill (alias, casing, stray whitespace)."""
    form = rng.choice(SKILL_ALIASES[canonical])
    r = rng.random()
    if r < 0.12:
        form = form.upper()
    elif r < 0.24:
        form = form.lower()
    r = rng.random()
    if r < 0.10:
        form = form + " "
    elif r < 0.17:
        form = " " + form
    return form


def _candidate_profile(rng: random.Random) -> tuple[int, list[str]]:
    """Pick (years_exp, canonical_skills). ~20% are sparse fresh-grad profiles."""
    kind = rng.random()
    if kind < 0.20:  # fresh grad: 0-1 yrs, very few skills
        years = rng.choice([0, 0, 0, 1])
        n_skills = rng.randint(0, 3)
    elif kind < 0.65:  # early career
        years = rng.randint(1, 4)
        n_skills = rng.randint(3, 6)
    else:  # experienced
        years = rng.randint(4, 15)
        n_skills = rng.randint(5, 10)
    skills = rng.sample(CANONICAL_SKILLS, n_skills)
    return years, skills


def _resume_text(rng: random.Random, years: int, skills: list[str], raw: list[str]) -> str:
    if years == 0 and len(skills) <= 2:
        # sparse fresh-grad resume
        base = "Recent graduate seeking entry-level opportunities."
        if raw:
            base += " Familiar with " + ", ".join(r.strip() for r in raw) + "."
        return base
    role = rng.choice(TITLES)
    opener = rng.choice([
        f"{years} years of experience as a {role}.",
        f"Results-driven {role.lower()} with {years}+ years in industry.",
        f"{role} with {years} yrs hands-on experience.",
    ])
    body = " Worked with " + ", ".join(r.strip() for r in raw) + "." if raw else ""
    closer = rng.choice([
        " Strong communicator and team player.",
        " Passionate about clean, testable code.",
        " Delivered several production projects end to end.",
        "",
    ])
    return opener + body + closer


def generate_candidates(rng: random.Random, n: int = N_CANDIDATES) -> list[dict[str, Any]]:
    candidates = []
    for i in range(n):
        years, skills = _candidate_profile(rng)
        raw = [_mess_up(rng, s) for s in skills]
        candidates.append({
            "candidate_id": f"C{i + 1:04d}",
            "city": rng.choice(CITIES),
            "years_exp": years,
            "raw_skills": raw,
            "resume_text": _resume_text(rng, years, skills, raw),
            # _truth is NOT emitted; kept out of the schema on purpose
        })
        candidates[-1]["_canon"] = skills
    return candidates

# ----------------------------------------------------------------------------
# Jobs
# ----------------------------------------------------------------------------

def generate_jobs(rng: random.Random, n: int = N_JOBS) -> list[dict[str, Any]]:
    jobs = []
    for i in range(n):
        title = rng.choice(TITLES)
        pool = TITLE_POOLS[title]
        n_req = rng.randint(2, min(5, len(pool)))
        required = rng.sample(pool, n_req)
        rest = [s for s in CANONICAL_SKILLS if s not in required]
        preferred = rng.sample(rest, rng.randint(1, 4))
        # jobs are posted in the first ~5 months so applications can follow
        created = WINDOW_START + timedelta(days=rng.randint(0, 150), hours=rng.randint(0, 23))
        jobs.append({
            "job_id": f"J{i + 1:03d}",
            "title": rng.choice(SENIORITY) + title,
            "required_skills": [_mess_up(rng, s) for s in required],
            "preferred_skills": [_mess_up(rng, s) for s in preferred],
            "created_at": created.isoformat(),
            "_req": required,
            "_pref": preferred,
        })
    return jobs

# ----------------------------------------------------------------------------
# Application outcomes
# ----------------------------------------------------------------------------

def generate_applications(
    rng: random.Random,
    candidates: list[dict[str, Any]],
    jobs: list[dict[str, Any]],
    n: int = N_APPLICATIONS,
) -> list[dict[str, Any]]:
    window_end = WINDOW_START + timedelta(days=WINDOW_DAYS)
    seen: set[tuple[str, str]] = set()
    apps: list[dict[str, Any]] = []
    while len(apps) < n:
        cand = rng.choice(candidates)
        job = rng.choice(jobs)
        key = (cand["candidate_id"], job["job_id"])
        if key in seen:
            continue
        seen.add(key)

        created = datetime.fromisoformat(job["created_at"])
        span = int((window_end - created).total_seconds())
        applied = created + timedelta(seconds=rng.randint(3600, max(3601, span)))

        have = set(cand["_canon"])
        req_cov = sum(s in have for s in job["_req"]) / len(job["_req"])
        pref_cov = sum(s in have for s in job["_pref"]) / len(job["_pref"])
        p = 0.03 + 0.55 * req_cov + 0.10 * pref_cov + 0.01 * min(cand["years_exp"], 8)
        shortlisted = 1 if rng.random() < min(p, 0.95) else 0

        apps.append({
            "candidate_id": cand["candidate_id"],
            "job_id": job["job_id"],
            "applied_at": applied.isoformat(),
            "shortlisted": shortlisted,
        })
    apps.sort(key=lambda a: (a["applied_at"], a["candidate_id"], a["job_id"]))
    return apps

# ----------------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------------

def _public(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]


def generate_dataset(seed: int = DEFAULT_SEED) -> dict[str, list[dict[str, Any]]]:
    """Generate the full dataset deterministically from ``seed``."""
    rng = random.Random(seed)
    candidates = generate_candidates(rng)
    jobs = generate_jobs(rng)
    applications = generate_applications(rng, candidates, jobs)
    return {
        "candidates": _public(candidates),
        "jobs": _public(jobs),
        "applications": applications,
    }


def write_jsonl(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")


def write_dataset(out_dir: Path | str, seed: int = DEFAULT_SEED) -> dict[str, Path]:
    out = Path(out_dir)
    data = generate_dataset(seed)
    paths = {name: out / f"{name}.jsonl" for name in data}
    for name, rows in data.items():
        write_jsonl(rows, paths[name])
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate seeded synthetic matcher data.")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--out", default="data/synthetic")
    args = parser.parse_args()
    paths = write_dataset(args.out, args.seed)
    for name, p in paths.items():
        print(f"wrote {p}")


if __name__ == "__main__":
    main()
