# Research log

One entry per work phase, newest at the bottom. Each entry: what was done,
exact commands (with seeds), results with numbers, open questions, next step.

---

## 2026-12-09 — Phase 0: project setup

**Done**
- Created repository layout, `CLAUDE.md` (goal, rules, layout, how to run),
  `.gitignore` (data/ and large binaries excluded), pinned `requirements.txt`,
  notes files, `scripts/download_data.py` skeleton (no data sources registered
  yet), `src/mbrecon/` package with seeding helper, and a unit test.

**Commands**
```bash
pip install --dry-run -r requirements.txt --ignore-installed   # resolved OK on Python 3.13 (container)
pytest -q
```

**Results**
- No research results yet (setup only).

**Open questions**
- Python version of the current Kaggle image (pins assume >= 3.11).
- Exact data sources (FlyWire release/version, any MB-specific tables) used by
  each preprint, and whether their code is public.
- Which simulator each preprint used.

**Next step**
- Open and read both preprints; fill `notes/lit_review.md` and the assumption
  matrix in `notes/decisions.md`; register verified data sources in
  `scripts/download_data.py`.

---

## 2026-12-09 — Phase 0b: Kaggle compute pipeline

**Done**
- `scripts/kaggle_run.py`: runs `jobs/queue/*.yaml`, live log, `run_meta.json`
  (command, seed, status, runtime, commit, Python, CPU/GPU), `pip_freeze.txt`,
  moves job to `jobs/done/`, commits and pushes after each job; token passed
  via env header only; per-job timeout; session time budget.
- `notebooks/kaggle_runner.ipynb`: clone branch, install requirements, run the
  queue.
- `src/mbrecon/compute.py`: `parallel_map` (all cores), `spawn_seeds`,
  `get_device` (GPU if present), `hardware_info`.
- `scripts/smoke_test.py` + queued job `0001_smoke_test`.

**Commands (local check, tiny sizes, no push)**
```bash
pytest -q                                   # 6 passed
python scripts/kaggle_run.py --no-push      # in a scratch clone, with --quick added to the job: status ok, results committed locally
```

**Results**
- Local container only: parallel_map results identical to serial; runner
  commit/move/metadata logic works. No Kaggle run yet.

**Open questions**
- Python / torch / CUDA versions in the Kaggle image (job 0001 will record them).

**Next step**
- User: set up the Kaggle secret and run the notebook once (job 0001_smoke_test).
- Phase 1: read and compare the two preprints.
