import hashlib
import json
from datetime import datetime
from pathlib import Path

from matcher.data_gen import (
    N_APPLICATIONS, N_CANDIDATES, N_JOBS, generate_dataset, write_dataset,
)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_two_runs_same_seed_are_identical_in_memory():
    assert generate_dataset(42) == generate_dataset(42)


def test_two_runs_same_seed_are_byte_identical_on_disk(tmp_path):
    a = write_dataset(tmp_path / "run1", seed=42)
    b = write_dataset(tmp_path / "run2", seed=42)
    for name in a:
        assert _sha(a[name]) == _sha(b[name]), f"{name}.jsonl differs between runs"


def test_different_seed_changes_output():
    assert generate_dataset(42) != generate_dataset(7)


def test_row_counts_and_schema():
    d = generate_dataset(42)
    assert len(d["candidates"]) == N_CANDIDATES == 300
    assert len(d["jobs"]) == N_JOBS == 60
    assert len(d["applications"]) == N_APPLICATIONS == 1200
    assert set(d["candidates"][0]) == {"candidate_id", "city", "years_exp", "raw_skills", "resume_text"}
    assert set(d["jobs"][0]) == {"job_id", "title", "required_skills", "preferred_skills", "created_at"}
    assert set(d["applications"][0]) == {"candidate_id", "job_id", "applied_at", "shortlisted"}


def test_referential_integrity_and_unique_pairs():
    d = generate_dataset(42)
    cids = {c["candidate_id"] for c in d["candidates"]}
    jids = {j["job_id"] for j in d["jobs"]}
    pairs = [(a["candidate_id"], a["job_id"]) for a in d["applications"]]
    assert all(c in cids and j in jids for c, j in pairs)
    assert len(set(pairs)) == len(pairs)
    assert {a["shortlisted"] for a in d["applications"]} == {0, 1}


def test_timestamps_span_about_six_months_and_follow_job_creation():
    d = generate_dataset(42)
    created = {j["job_id"]: datetime.fromisoformat(j["created_at"]) for j in d["jobs"]}
    applied = [datetime.fromisoformat(a["applied_at"]) for a in d["applications"]]
    assert all(datetime.fromisoformat(a["applied_at"]) > created[a["job_id"]] for a in d["applications"])
    assert (max(applied) - min(applied)).days >= 150


def test_realistic_messiness_present():
    d = generate_dataset(42)
    skills = [s for c in d["candidates"] for s in c["raw_skills"]]
    assert any(s != s.strip() for s in skills), "expected stray whitespace"
    assert {"Python", "python"} <= set(skills) | {s.strip() for s in skills}
    assert {"Node.js", "NodeJS"} <= set(skills) or {"Node.js", "nodejs"} <= set(skills)


def test_sparse_fresh_grad_profiles_exist():
    d = generate_dataset(42)
    fresh = [c for c in d["candidates"] if c["years_exp"] == 0 and len(c["raw_skills"]) <= 3]
    assert len(fresh) >= 10


def test_jsonl_files_are_valid_json_lines(tmp_path):
    paths = write_dataset(tmp_path, seed=42)
    for p in paths.values():
        lines = p.read_text(encoding="utf-8").splitlines()
        assert lines and all(isinstance(json.loads(l), dict) for l in lines)
