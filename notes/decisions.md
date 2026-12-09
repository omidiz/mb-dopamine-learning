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
