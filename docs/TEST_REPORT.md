# Verification — local v0.1, 2026-12-03

Tested source: `2c5ffa9be187466dd7bb8899b102bac5c4ecfeb7`. Subsequent evidence/CI-only commits do not change runtime source, tests or dependencies. [Acceptance gate](ACCEPTANCE.md) and [specification](SPECIFICATION.md) define this bounded release.

| Check | Observed result |
| --- | --- |
| Unit/contract tests | 7 passed |
| Statement coverage | 98.50% (required ≥90%) |
| Locked Ruff lint/format | Passed |
| Actual installed CLI smoke | Passed |
| 100 synthetic operations | 39.476 ms / 15000 ms budget |
| Resolved dependency audit | No known vulnerabilities reported at verification time |
| Source/wheel builds | Passed; MIT license file/expression and owner metadata verified |

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=platform_matching --cov-report=term-missing --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv run pip-audit --skip-editable --format json
uv build
```

Raw evidence: [tests](test-results.txt), [CLI smoke](smoke-results.txt), [benchmark/environment](benchmark.json), [audit JSON](dependency-audit.json), [original audit output](dependency-audit-results.txt), [build](build-results.txt), [lint](lint-results.txt), [format](format-results.txt). Journal benchmarks measure exact idempotent replay, not sustained ingestion capacity. The 15,000 ms budget was defined before measurement.

Synthetic annotations and independent calculations verify software invariants and error boundaries. Statement coverage is not branch coverage, security certification, factual truth, causal identification, calibrated forecasting or financial predictive validity. No third-party dataset/API coverage or trading profitability is established. Audits do not exclude unknown vulnerabilities. GitHub Actions repeats locked checks on Python 3.12/3.13; consult Actions for exact commit results.
