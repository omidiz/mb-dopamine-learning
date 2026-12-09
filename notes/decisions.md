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

## Assumption matrix

Filled with what each paper states; full table with citations in
`notes/paper_comparison.md` §1. A = arXiv:2611.09930, B = arXiv:2611.14508.

| # | Assumption | arXiv:2611.09930 | arXiv:2611.14508 | Physiological evidence (verified ref) | Tested? / result |
|---|-----------|------------------|------------------|----------------------------------------|------------------|
| A1 | Connectome release / version & synapse threshold | FlyWire v783, floor 5 | FlyWire v783, no floor, row-normalised | | |
| A2 | Neuron model & parameters (LIF constants) | LIF, Shiu et al. 2024 constants | rate; binary KCs, rectified MBON/DAN | | |
| A3 | Synaptic weight scaling / sign assignment | 0.275 mV/synapse; NT signs; 44 AL LNs negated; PN→KC ×8 | synapse counts, normalised; NT signs | | |
| A4 | PN→KC input & odour representation | 1 ORN class at 80 Hz through AL | random 5–30% of PNs; claw count | | |
| A5 | KC sparseness / APL feedback inhibition | emergent 5.5–8.9%; spiking APL neuron | top-k 3–15%; fixed α′β′ share 0.02–0.35 | | |
| A6 | DAN signal (source, timing, compartment specificity) | 12 PPL1 at 100 Hz, pooled, punishment only | PAM/PPL1 by US sign, compartment map, MBON→DAN feedback | | |
| A7 | Plasticity rule at KC→MBON (form, sign, learning rate, bounds) | −η e d w₀, η 5e-6, floor 0.1, recovery λ 0.01; timing rule for relearning | W(1−ηDr), η 0.1–0.9, ≥0, no recovery | | |
| A8 | Other plastic or fixed recurrent pathways (MBON→DAN, KC→KC, …) | whole brain fixed | MBON–MBON and MBON→DAN gains swept | | |
| A9 | Readout / behavioural decision variable | avoid − approach MBON rate; walking speed | Σ valence × MBON rate, sign vs naive | | |
| A10 | Task protocol (trials, CS/US timing, odour set) | 1 paired + 1 unpaired odour, 30 trials | 60 odours × 1 pairing, random valence | | |
| A11 | Learning criterion & statistics | Hz shift, sign over 5 noise seeds | retention accuracy; plausible if learn ≥ 0.8 | | |
| A12 | Noise, seeds, number of runs | 5 noise replicates of one brain | 200 θ × 10 seeds, 10 null instances | | |
| A13 | KC subtype composition of active KCs (α′β′ share) | n.r. (emergent) | swept; decides B's verdict | imaging-derived ≈0.44 per B (Chan et al. 2026, not yet opened) | |
