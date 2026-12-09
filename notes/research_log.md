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

---

## 2026-12-09 — Phase 1: read and compare the two preprints

**Done**
- Read arXiv:2611.09930v1 (A) and arXiv:2611.14508v1 (B) in full (PDF text).
- Read B's MB code (ancillary `fly_mb.py`, `mb_sweep.py`, `mb_build.py`,
  `mb_analyze.py`, prediction files) and A's repository (v0.3.0:
  `learn/plastic.py`, `learn/condition.py`, `learn/compartments.json`, README,
  lab notes on APL).
- Found A v3 on Zenodo (2026-10-18; adds MaleCNS replication) and the author's
  follow-up rate-model preprint (Zenodo 23120920). No comments or responses
  found; B does not cite A. Semantic Scholar lookup refused (HTTP 429).
- Wrote `notes/paper_comparison.md` (side-by-side table with section/figure
  citations, main numbers, versions, candidate deciding assumptions).

**Commands**
- None that produce results (reading only). Sources downloaded to the session
  scratchpad: arXiv PDFs, B ancillary files, A repo clone, Zenodo v3 PDF.

**Key numbers (quoted from the papers, not reproduced yet)**
- A: paired DC2 avoidance-index shift +11.05 ± 0.20 Hz (5 noise seeds), unpaired
  +1.43, rule off −0.73; approach MBONs 11.3 → 0.3 Hz; second odour 85.5% of naive.
- B: KC→MBON vs identity shuffle P1 +0.091, P2 +0.093, P3 −0.092; at α′β′ share
  0.34–0.50 real retention 0.512 (chance 0.5), learns in 1/120 θ.

**Open questions**
- What is the α′β′ share of active KCs in A's LIF model? (Not reported.)
- Does B's model learn A's task (one odour, 30 pairings)? Does A's model learn
  B's task (60 odours, 1 pairing each, random valence)?
- Are B's imaging numbers (Chan et al. 2026) correct as used? (Not yet opened.)

**Next step**
- Phase 2 job (Kaggle): download FlyWire v783 annotations, map A's shipped
  `lif_ref.npz` rates to KC subtypes, report the α′β′ share of active KCs per
  odour, with a KC-label shuffle null.
