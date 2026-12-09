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
