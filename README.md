# resume-matcher-ai

Reproducible resume-to-job matching toolkit. Runs on a normal laptop CPU with **zero paid API keys**.

## Quickstart (3 steps)

```bash
# 1. Clone and enter the repo
git clone https://github.com/<your-username>/resume-matcher-ai.git && cd resume-matcher-ai

# 2. Create a virtualenv and install pinned dependencies
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Generate the synthetic dataset and run the tests
PYTHONPATH=src python -m matcher.data_gen --seed 42 --out data/synthetic
pytest -q
```

Generated files (`data/synthetic/`): `candidates.jsonl` (300), `jobs.jsonl` (60), `applications.jsonl` (1,200).

## Reproducibility

- A private `random.Random(seed)` instance is used; no global RNG state.
- No wall-clock time is read; all timestamps derive from a fixed window (1 Jan – 30 Jun 2026).
- JSON is written with sorted keys, UTF-8 and `\n` line endings.
- `tests/test_data_gen.py` proves two runs with `seed=42` are byte-identical (SHA-256 on disk).

## Data realism

Mixed casing and stray whitespace (`"Python"`, `"python "`), aliases (`"Node.js"` / `"NodeJS"`, `"Postgres"`, `"k8s"`), and sparse fresh-grad profiles.

## Roadmap

| Week | Module |
|------|--------|
| 2 | `taxonomy/` skill normalizer |
| 3 | `ranking/` hybrid matcher, `api/` FastAPI routes |
| 4 | `safety/` fairness checks and prompt guardrails |

## Configuration

Copy `.env.example` to `.env`. Never commit real keys.
