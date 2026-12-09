# Decisions

Each decision: ID, date, decision, reason, alternatives considered, status.

## D-001 (2026-12-09) — Compute on Kaggle Notebooks
- Decision: heavy simulations run on Kaggle Notebooks; this repo is cloned
  into `/kaggle/working` and scripts are run from there.
- Reason: user's available compute.
- Consequence: long sweeps must checkpoint and be resumable (session time
  limits); record Kaggle image / Python version per run.

## D-002 (2026-12-09) — Defer simulator choice
- Decision: no spiking simulator pinned yet.
- Reason: should match (or be justified against) what the preprints used,
  which has not been read yet.
- Candidates: brian2, a custom NumPy/PyTorch LIF integrator.

## D-003 (2026-12-09) — No synthetic data substitution
- Decision: if a data source is unavailable, stop and report the host; never
  replace with synthetic data unless the user asks (CLAUDE.md rule 1).

## D-004 (2026-12-09) — Git-based job queue for Kaggle
- Decision: Claude queues jobs as `jobs/queue/*.yaml`; the Kaggle notebook
  `notebooks/kaggle_runner.ipynb` runs them with `scripts/kaggle_run.py` and
  pushes `results/<id>/` + `jobs/done/` after each job.
- Reason: user wants all computation on Kaggle to save Claude Code usage, and
  to read results on GitHub. Pushing after each job keeps finished work if the
  session ends.
- Alternatives: Kaggle API from Claude (needs Kaggle credentials in this
  container); manual download/upload of outputs (not reproducible).

## D-005 (2026-12-09) — Use all 4 cores and the GPU; torch from the Kaggle image
- Decision: independent runs go through `parallel_map` (spawn, 1 thread per
  worker, deterministic per-task seeds); large simulations use torch batched
  on `get_device()`. torch is not pinned in requirements.txt: the CUDA build
  preinstalled on Kaggle is used and its version is recorded per job.
- Reason: pinning torch would download a large wheel that may not match the
  Kaggle CUDA driver.

---

## Assumption matrix (to be filled after reading both preprints)

| # | Assumption | arXiv:2611.09930 | arXiv:2611.14508 | Physiological evidence (verified ref) | Tested? / result |
|---|-----------|------------------|------------------|----------------------------------------|------------------|
| A1 | Connectome release / version & synapse threshold | | | | |
| A2 | Neuron model & parameters (LIF constants) | | | | |
| A3 | Synaptic weight scaling / sign assignment | | | | |
| A4 | PN→KC input & odour representation | | | | |
| A5 | KC sparseness / APL feedback inhibition | | | | |
| A6 | DAN signal (source, timing, compartment specificity) | | | | |
| A7 | Plasticity rule at KC→MBON (form, sign, learning rate, bounds) | | | | |
| A8 | Other plastic or fixed recurrent pathways (MBON→DAN, KC→KC, …) | | | | |
| A9 | Readout / behavioural decision variable | | | | |
| A10 | Task protocol (trials, CS/US timing, odour set) | | | | |
| A11 | Learning criterion & statistics | | | | |
| A12 | Noise, seeds, number of runs | | | | |
