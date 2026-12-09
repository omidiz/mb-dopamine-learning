#!/usr/bin/env python3
"""Run queued jobs and push their results to GitHub (built for Kaggle Notebooks).

Workflow
--------
1. A job is a YAML file in jobs/queue/<id>.yaml, committed and pushed:

       id: 0001_smoke_test            # must equal the file name stem; unique
       description: what this job does and why
       command: python scripts/smoke_test.py --seed {seed} --out {out}
       seed: 0                         # required (fixed random seed)
       timeout_min: 60                 # optional, default 120
       needs_gpu: false                # optional; job fails early if true and no GPU

   Placeholders in ``command``: {out} (results/<id>), {data_dir}, {seed},
   {n_workers}, {device}. A leading ``python`` is replaced by this interpreter.

2. The Kaggle notebook (notebooks/kaggle_runner.ipynb) clones the repo, installs
   requirements.txt and runs this script. For every queued job, in name order:
   - runs the command with PYTHONPATH=src, MB_N_WORKERS (all cores), MB_DEVICE,
     MB_DATA_DIR, MB_SEED, MB_JOB_ID set; output is shown live and saved to
     results/<id>/log.txt
   - writes results/<id>/run_meta.json (command, seed, status, runtime, git
     commit, Python, hardware incl. GPU, Kaggle run type) and pip_freeze.txt
   - moves the job file to jobs/done/ with its status
   - commits results/<id>/ and jobs/ and pushes to the branch, right after the
     job (so finished jobs are saved even if the session dies later).

3. Read the results on GitHub or with ``git pull``.

Git authentication uses GITHUB_TOKEN from the environment via an HTTP header
passed in environment variables: the token is never written to disk or the
log, and it is removed from the jobs' environment.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import platform
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
QUEUE = REPO / "jobs" / "queue"
DONE = REPO / "jobs" / "done"
MAX_FILE_MB = 50      # files above this are not committed (GitHub limit is 100 MB)
MAX_LOG_MB = 5        # longer logs keep only head and tail
SECRET_VARS = ("GITHUB_TOKEN",)

sys.path.insert(0, str(REPO / "src"))
from mbrecon.compute import hardware_info, n_cpus  # noqa: E402


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ----------------------------------------------------------------------------- git
def git_env() -> dict:
    env = dict(os.environ)
    token = env.get("GITHUB_TOKEN")
    if token:
        auth = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        env.update(GIT_CONFIG_COUNT="1",
                   GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",
                   GIT_CONFIG_VALUE_0=f"AUTHORIZATION: basic {auth}")
    env["GIT_TERMINAL_PROMPT"] = "0"
    for key, var in (("MB_GIT_NAME", "GIT_AUTHOR_NAME"), ("MB_GIT_NAME", "GIT_COMMITTER_NAME"),
                     ("MB_GIT_EMAIL", "GIT_AUTHOR_EMAIL"), ("MB_GIT_EMAIL", "GIT_COMMITTER_EMAIL")):
        if env.get(key):
            env[var] = env[key]
    return env


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=REPO, env=git_env(), text=True,
                          capture_output=True, check=check)


def commit_and_push(paths: list[str], message: str, branch: str | None, push: bool) -> str:
    git("add", "-A", "--", *paths)
    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        print("[git] nothing to commit")
        return git("rev-parse", "HEAD").stdout.strip()
    git("commit", "-q", "-m", message)
    sha = git("rev-parse", "HEAD").stdout.strip()
    if not push:
        print(f"[git] committed {sha[:8]} (push disabled)")
        return sha
    for attempt in range(5):
        pull = git("pull", "-q", "--rebase", "origin", branch, check=False)
        res = git("push", "-q", "origin", f"HEAD:{branch}", check=False)
        if pull.returncode == 0 and res.returncode == 0:
            sha = git("rev-parse", "HEAD").stdout.strip()
            print(f"[git] pushed {sha[:8]} to {branch}")
            return sha
        if pull.returncode != 0:
            git("rebase", "--abort", check=False)
        wait = 5 * 2 ** attempt
        print(f"[git] push attempt {attempt + 1} failed: {(pull.stderr + res.stderr).strip()[-300:]}; "
              f"retrying in {wait}s")
        time.sleep(wait)
    raise SystemExit(f"[git] could not push to {branch}; results are committed locally at {sha[:8]}")


# ----------------------------------------------------------------------------- jobs
def load_job(path: Path) -> dict:
    spec = yaml.safe_load(path.read_text())
    if not isinstance(spec, dict):
        raise ValueError(f"{path.name}: not a YAML mapping")
    for field in ("id", "command", "seed"):
        if field not in spec:
            raise ValueError(f"{path.name}: missing required field '{field}'")
    if spec["id"] != path.stem:
        raise ValueError(f"{path.name}: id '{spec['id']}' must equal file name stem")
    spec.setdefault("timeout_min", 120)
    spec.setdefault("needs_gpu", False)
    spec.setdefault("description", "")
    return spec


def truncate_log(log: Path) -> None:
    limit = MAX_LOG_MB * 1024 * 1024
    if log.stat().st_size <= limit:
        return
    data = log.read_bytes()
    half = limit // 2
    log.write_bytes(data[:half] + b"\n\n[... log truncated by kaggle_run.py ...]\n\n" + data[-half:])


def large_files(folder: Path) -> list[str]:
    limit = MAX_FILE_MB * 1024 * 1024
    return [str(p.relative_to(REPO)) for p in folder.rglob("*") if p.is_file() and p.stat().st_size > limit]


def pip_freeze() -> str:
    res = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True)
    return res.stdout


def run_job(spec: dict, data_dir: Path, device: str) -> dict:
    job_id = spec["id"]
    out = REPO / "results" / job_id
    if out.exists() and any(out.iterdir()):
        return {"status": "failed", "error": f"results/{job_id} already exists; use a new job id"}
    out.mkdir(parents=True, exist_ok=True)
    hw = hardware_info()
    if spec["needs_gpu"] and not hw.get("cuda_available"):
        return {"status": "failed", "error": "needs_gpu is true but no CUDA GPU is available", "hardware": hw}

    workers = n_cpus()
    cmd_str = spec["command"].format(out=f"results/{job_id}", data_dir=data_dir, seed=spec["seed"],
                                     n_workers=workers, device=device)
    cmd = shlex.split(cmd_str)
    if cmd and cmd[0] in ("python", "python3"):
        cmd[0] = sys.executable

    env = {k: v for k, v in os.environ.items() if k not in SECRET_VARS}
    env.update(PYTHONPATH=str(REPO / "src"), PYTHONUNBUFFERED="1", MB_N_WORKERS=str(workers),
               MB_DEVICE=device, MB_DATA_DIR=str(data_dir), MB_SEED=str(spec["seed"]), MB_JOB_ID=job_id)

    print(f"\n=== job {job_id} === {cmd_str}\n    workers={workers} device={device} "
          f"timeout={spec['timeout_min']} min", flush=True)
    start, t0 = utc_now(), time.monotonic()
    timed_out = threading.Event()
    log_path = out / "log.txt"
    with log_path.open("w") as log:
        log.write(f"# {cmd_str}\n# started {start}\n")
        proc = subprocess.Popen(cmd, cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1, start_new_session=True)

        def kill() -> None:
            timed_out.set()
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

        timer = threading.Timer(spec["timeout_min"] * 60, kill)
        timer.start()
        for line in proc.stdout:
            print(line, end="", flush=True)
            log.write(line)
        rc = proc.wait()
        timer.cancel()
    truncate_log(log_path)
    runtime = time.monotonic() - t0
    status = "timeout" if timed_out.is_set() else ("ok" if rc == 0 else "failed")
    print(f"=== job {job_id}: {status} (exit {rc}, {runtime / 60:.1f} min)", flush=True)

    (out / "pip_freeze.txt").write_text(pip_freeze())
    too_big = large_files(out)
    meta = {
        "job": spec, "command": cmd_str, "seed": spec["seed"], "status": status, "exit_code": rc,
        "started_utc": start, "finished_utc": utc_now(), "runtime_s": round(runtime, 1),
        "git_commit_at_start": git("rev-parse", "HEAD").stdout.strip(),
        "python": sys.version.split()[0], "platform": platform.platform(),
        "kaggle_run_type": os.environ.get("KAGGLE_KERNEL_RUN_TYPE"),
        "n_workers": workers, "device": device, "hardware": hw, "data_dir": str(data_dir),
        "files_not_committed_over_50MB": too_big,
    }
    (out / "run_meta.json").write_text(json.dumps(meta, indent=2))
    for f in too_big:  # keep them out of git
        with (out / ".gitignore").open("a") as gi:
            gi.write(Path(f).name + "\n")
    return meta


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--branch", help="branch to push results to (default: current branch)")
    p.add_argument("--data-dir", type=Path, default=Path(os.environ.get("MB_DATA_DIR", REPO / "data")))
    p.add_argument("--device", default=os.environ.get("MB_DEVICE", "auto"), help="auto|cpu|cuda|cuda:N")
    p.add_argument("--only", nargs="*", help="job ids to run (default: all queued)")
    p.add_argument("--time-budget-h", type=float, default=8.0,
                   help="do not start a job whose timeout would end after this many hours")
    p.add_argument("--no-push", action="store_true", help="commit locally but do not push")
    p.add_argument("--list", action="store_true", help="list queued jobs and exit")
    args = p.parse_args()

    branch = args.branch or git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    jobs = sorted(QUEUE.glob("*.yaml"))
    if args.only:
        jobs = [j for j in jobs if j.stem in args.only]
    print(f"[runner] branch={branch} queued={[j.stem for j in jobs]} cpus={n_cpus()}")
    if args.list or not jobs:
        return
    if not args.no_push and not os.environ.get("GITHUB_TOKEN"):
        sys.exit("[runner] GITHUB_TOKEN not set: cannot push results. Use --no-push for a local test.")

    args.data_dir.mkdir(parents=True, exist_ok=True)
    DONE.mkdir(parents=True, exist_ok=True)
    t_start = time.monotonic()
    for path in jobs:
        try:
            spec = load_job(path)
        except (ValueError, yaml.YAMLError) as exc:
            print(f"[runner] skipping invalid job: {exc}")
            continue
        elapsed_h = (time.monotonic() - t_start) / 3600
        if elapsed_h + spec["timeout_min"] / 60 > args.time_budget_h:
            print(f"[runner] stop: {spec['id']} (timeout {spec['timeout_min']} min) would exceed the "
                  f"{args.time_budget_h} h budget; it stays queued")
            break
        meta = run_job(spec, args.data_dir, args.device)
        done_spec = dict(spec, status=meta["status"], finished_utc=utc_now(),
                         runtime_s=meta.get("runtime_s"), error=meta.get("error"))
        (DONE / path.name).write_text(yaml.safe_dump(done_spec, sort_keys=False))
        path.unlink()
        if meta.get("error"):
            print(f"[runner] {spec['id']} failed before running: {meta['error']}")
        commit_and_push(["jobs", f"results/{spec['id']}"],
                        f"Kaggle job {spec['id']}: {meta['status']} ({(meta.get('runtime_s') or 0) / 60:.1f} min)",
                        branch, push=not args.no_push)
    print("[runner] finished")


if __name__ == "__main__":
    main()
