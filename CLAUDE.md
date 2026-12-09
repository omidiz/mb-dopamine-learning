# CLAUDE.md — mb-dopamine-learning

## Project goal

Find out why connectome-constrained models of the *Drosophila* mushroom body (MB)
disagree about whether they can learn, by reconciling two 2026 preprints:

| ID | Claim (as stated in the task brief; not yet verified by reading) | Status |
|----|------------------------------------------------------------------|--------|
| arXiv:2611.09930 | Odour learning works in a whole-brain FlyWire leaky integrate-and-fire (LIF) model with plasticity only at Kenyon cell (KC) → mushroom body output neuron (MBON) synapses. | Preprint, **unreviewed** |
| arXiv:2611.14508 | The connectome-constrained model learns poorly under physiology-consistent settings. | Preprint, **unreviewed** |

Background: Huang et al., *Nature* 2024; Jiang & Litwin-Kumar 2021.
(Citations not yet opened; see `notes/lit_review.md`. Do not cite until verified.)

### Research question

Which modelling assumptions, among all those that differ between the two
preprints, decide whether a connectome-constrained MB model learns an odour
association, and are the deciding assumptions physiologically justified?

### Approach

1. Reproduce the key result of each preprint (as close to their stated setup as
   the papers allow).
2. List every modelling assumption that differs between them (connectome
   version and thresholds, neuron model and parameters, KC sparseness / APL
   inhibition, odour input model, dopamine (DAN) signal, plasticity rule and
   learning rate, readout, task and learning criterion, etc.) in
   `notes/decisions.md` → "Assumption matrix".
3. Switch the assumptions one at a time (and in small combinations where they
   interact) from one paper's setting to the other's, and measure which
   switches flip learning on or off. Every comparison includes null models and
   held-out evaluation.

## Rules (must be followed in every session)

1. **Never invent data, numbers, results or citations.** If a download fails or a
   host is blocked, stop and tell the user which host failed. Do not substitute
   synthetic data unless the user explicitly asks for it.
2. **Citations:** every cited paper must have a DOI or an arXiv/bioRxiv link that
   was actually opened. Preprints are marked as **unreviewed**. Unverified
   references stay in the "To verify" section of `notes/lit_review.md` and are
   not cited anywhere else.
3. **Reproducibility:** every result must be reproducible from a script in
   `scripts/` with a fixed random seed (passed as `--seed`, default recorded).
   Record the exact command that produced each result in
   `notes/research_log.md`.
4. **Controls:** compare every model against null models (e.g. shuffled
   connectomes: degree-preserving rewiring, weight shuffles within cell-type
   pairs, KC-identity shuffles). Evaluate on held-out data (held-out odours /
   trials / seeds) whenever parameters are added or fitted.
5. **End of each work phase:** update `notes/research_log.md` (what was done,
   results with numbers, open questions, next step), then commit and push.
6. **Language:** explain reasoning and results to the user in **Persian**; keep
   code, comments, notes and commit messages in **English**.
7. Git authorship comes from the `GIT_*` environment variables (Hossein Omidi).
   No AI attribution (`Co-Authored-By`, "Generated with …", etc.) in commits or
   PRs. Never use `--no-verify` and never change `core.hooksPath`.

## Folder layout

```
.
├── CLAUDE.md            # this file: goal, rules, layout, how to run
├── README.md
├── requirements.txt     # pinned Python dependencies
├── data/                # raw downloads (gitignored); recreate with scripts/download_data.py
├── scripts/             # runnable entry points (download, simulate, analyse, plot)
│   └── download_data.py
├── src/mbrecon/         # importable library code (model, connectome loading, nulls, metrics)
├── tests/               # pytest unit tests for src/ (config: pytest.ini)
├── notebooks/           # Kaggle / exploratory notebooks (thin: call scripts/ and src/)
├── results/             # small result files (csv/json) that are committed
│   └── figures/         # final figures (png/pdf/svg)
├── notes/
│   ├── lit_review.md    # verified references + per-paper notes
│   ├── research_log.md  # dated log: what was done, commands, numbers, next step
│   └── decisions.md     # design decisions + assumption matrix between the preprints
└── paper/               # manuscript drafts
```

Conventions:
- Library code goes in `src/mbrecon/`; scripts in `scripts/` parse arguments
  (`--seed`, `--data-dir`, `--out`) and call into it.
- Large outputs (`*.npy`, `*.npz`, `*.h5`, `*.parquet`, `*.feather`, `*.pkl`, …)
  are gitignored everywhere. Commit only small summaries and figures.
- Each result file and figure records the script, arguments, seed and git commit
  that produced it.

## How to run

### Locally / in this container

```bash
pip install -r requirements.txt
python scripts/download_data.py --data-dir data      # fetch raw data (see sources inside)
pytest -q
```

### On Kaggle (Notebooks) — the main compute

1. New notebook → Settings: **Internet on**; GPU/CPU as needed.
2. If the repo is private, store a GitHub token as a Kaggle Secret (e.g.
   `GITHUB_TOKEN`) and read it with `kaggle_secrets.UserSecretsClient`.
3. In the first cell:

```bash
git clone https://github.com/omidiz/mb-dopamine-learning.git /kaggle/working/mb-dopamine-learning
cd /kaggle/working/mb-dopamine-learning && pip install -q -r requirements.txt
python --version   # record in research_log.md; pins assume Python >= 3.11
python scripts/download_data.py --data-dir /kaggle/working/data
```

4. Run experiment scripts with `PYTHONPATH=src python scripts/<name>.py --seed <n> --data-dir /kaggle/working/data --out results/...`.
5. Download the small result files / figures (or commit them from the notebook)
   and record the exact command, Kaggle image/Python version and runtime in
   `notes/research_log.md`.

Kaggle notes: `/kaggle/working` is the only persistent output folder;
sessions time out, so long sweeps must write partial results and be resumable.
