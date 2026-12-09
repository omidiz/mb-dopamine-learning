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
6. **Compute on Kaggle:** run real computation (simulations, sweeps, fits) as
   Kaggle jobs (see "Compute workflow"), not in the Claude Code container.
   Locally run only unit tests and tiny checks.
7. **Language:** explain reasoning and results to the user in **Persian**; keep
   code, comments, notes and commit messages in **English**.
8. Git authorship comes from the `GIT_*` environment variables (Hossein Omidi).
   No AI attribution (`Co-Authored-By`, "Generated with …", etc.) in commits or
   PRs. Never use `--no-verify` and never change `core.hooksPath`.

## Folder layout

```
.
├── CLAUDE.md            # this file: goal, rules, layout, how to run
├── README.md
├── requirements.txt     # pinned Python dependencies
├── data/                # raw downloads (gitignored); recreate with scripts/download_data.py
├── jobs/
│   ├── queue/           # job specs waiting to run on Kaggle (*.yaml)
│   └── done/            # finished job specs with status
├── scripts/             # runnable entry points (download, simulate, analyse, plot)
│   ├── download_data.py
│   ├── kaggle_run.py    # job runner used by the Kaggle notebook (runs, commits, pushes)
│   └── smoke_test.py    # pipeline / hardware check
├── src/mbrecon/         # importable library code (compute.py: CPU/GPU helpers, repro.py: seeds/metadata)
├── tests/               # pytest unit tests for src/ (config: pytest.ini)
├── notebooks/           # kaggle_runner.ipynb (runs the job queue on Kaggle)
├── results/             # results/<job_id>/: outputs, log, run_meta.json (committed, small files only)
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

### Compute workflow: all real computation runs on Kaggle, not in Claude Code

To save Claude Code usage, simulations, sweeps and analyses run in a Kaggle
notebook (4 CPU cores + GPU). Claude Code only writes code, runs unit tests on
tiny inputs, queues jobs and reads results.

1. **Claude writes a job** `jobs/queue/<NNNN_short_name>.yaml` (id = file stem,
   unique, never reused) and commits + pushes it:
   ```yaml
   id: 0002_reproduce_paperA
   description: what and why
   command: python scripts/<script>.py --seed {seed} --data-dir {data_dir} --out {out}
   seed: 0
   timeout_min: 120
   needs_gpu: false
   ```
   Placeholders: `{out}` = `results/<id>`, `{data_dir}`, `{seed}`, `{n_workers}`, `{device}`.
   Split long sweeps into several jobs so each finished job is saved.
2. **User runs** `notebooks/kaggle_runner.ipynb` on Kaggle (Run All, or Save
   Version → Save & Run All to run in the background). It clones the branch,
   installs `requirements.txt` and runs `scripts/kaggle_run.py`, which for each
   queued job: runs it with live output, saves `results/<id>/log.txt`,
   `run_meta.json` (command, seed, status, runtime, git commit, Python,
   CPU/GPU, Kaggle run type) and `pip_freeze.txt`, moves the job to
   `jobs/done/` with its status, then commits and pushes right away.
3. **Claude reads results** with `git pull` (`results/<id>/`, `jobs/done/`) and
   records them in `notes/research_log.md` with the exact command from
   `run_meta.json`.

One-time Kaggle setup (details in the notebook's first cell): Internet on, GPU
accelerator, and a Kaggle Secret `GITHUB_TOKEN` = fine-grained GitHub token for
this repo only with *Contents: Read and write*. The token is passed to git as
an HTTP header in environment variables: never written to disk or logs, and
removed from the jobs' environment. Commits from Kaggle are authored as
Hossein Omidi (noreply address).

### Writing scripts so they use the hardware fully

Every job script takes `--seed` and `--out` (and `--data-dir` if it reads data)
and uses `src/mbrecon/compute.py`:
- **Many independent runs** (seeds, conditions, null-model shuffles):
  `parallel_map(fn, tasks)` runs them on all cores (`MB_N_WORKERS`, 4 on
  Kaggle), one BLAS/torch thread per worker, results in task order. Give each
  task a seed from `spawn_seeds(base_seed, n)` so results do not depend on
  scheduling. `fn` must be a module-level function.
- **Large vectorised simulations**: write them in torch with a batch dimension
  (trials x seeds x conditions) on `get_device()` (GPU if present, else CPU with
  all cores). An explicit `MB_DEVICE=cuda` with no GPU raises an error; there is
  no silent fallback.
- Save results with `mbrecon.repro.run_metadata(seed, args)`. Files over 50 MB
  are not committed (listed in `run_meta.json`); write compact summaries
  (json/csv) and figures to `--out`.
- `scripts/smoke_test.py` (job `0001_smoke_test`) checks the pipeline: CPU
  speed-up with parallel == serial results, and GPU vs CPU timing.

Kaggle notes: sessions have a time limit, so set `TIME_BUDGET_H` in the
notebook below it; jobs that would not finish in the budget stay queued.
