"""Hardware-aware helpers: use every CPU core and the GPU when present.

Two ways to use the hardware (pick per script):

1. Many independent runs (seeds, conditions, null-model shuffles):
   ``parallel_map(fn, tasks)`` runs them in ``n_cpus()`` worker processes
   (4 on Kaggle), each limited to one BLAS/torch thread so the cores are not
   oversubscribed. Results come back in task order, so output does not depend
   on scheduling.
2. One large vectorised simulation: write it in torch with a batch dimension
   (trials x seeds x conditions) and run it on ``get_device()``: the GPU when
   available, otherwise the CPU with all cores as torch threads.

Seeds for parallel tasks come from ``spawn_seeds(base_seed, n)`` so every
task's random stream is fixed by the base seed.

Environment overrides (set by scripts/kaggle_run.py, optional elsewhere):
``MB_N_WORKERS`` (number of CPU workers), ``MB_DEVICE`` (auto|cpu|cuda|cuda:N).
"""
from __future__ import annotations

import multiprocessing as mp
import os
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Callable, Iterable

import numpy as np


def n_cpus() -> int:
    """Number of CPU cores this process may use (or MB_N_WORKERS)."""
    env = os.environ.get("MB_N_WORKERS")
    if env:
        return max(1, int(env))
    try:
        return len(os.sched_getaffinity(0))
    except AttributeError:  # non-Linux
        return os.cpu_count() or 1


def spawn_seeds(seed: int, n: int) -> list[int]:
    """n independent, reproducible child seeds derived from one base seed."""
    children = np.random.SeedSequence(seed).spawn(n)
    return [int(c.generate_state(1, dtype=np.uint32)[0]) for c in children]


def _limit_threads(threads: int) -> None:
    """Worker initializer: cap BLAS/OpenMP and torch threads per process."""
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "NUMEXPR_NUM_THREADS"):
        os.environ[var] = str(threads)
    from threadpoolctl import threadpool_limits
    threadpool_limits(limits=threads)
    if "torch" in sys.modules:
        sys.modules["torch"].set_num_threads(threads)


def parallel_map(fn: Callable[[Any], Any], tasks: Iterable[Any], n_workers: int | None = None,
                 threads_per_worker: int = 1, chunksize: int = 1, progress: bool = True) -> list[Any]:
    """Apply ``fn`` to every task on all CPU cores; results in task order.

    ``fn`` must be a module-level function (picklable) and ``tasks`` picklable.
    Uses the 'spawn' start method so it is safe after CUDA or torch is loaded.
    Workers do not use the GPU; GPU work belongs in the main process.
    """
    tasks = list(tasks)
    n = min(n_workers or n_cpus(), len(tasks))
    if n <= 1:
        return [fn(t) for t in tasks]
    from tqdm import tqdm
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(max_workers=n, mp_context=ctx, initializer=_limit_threads,
                             initargs=(threads_per_worker,)) as ex:
        it = ex.map(fn, tasks, chunksize=chunksize)
        return list(tqdm(it, total=len(tasks), disable=not progress, desc=f"{n} workers"))


def get_device(prefer: str | None = None):
    """torch.device to run on: MB_DEVICE / ``prefer`` or auto (GPU if present).

    On CPU, torch is set to use all cores. Raises if a GPU is requested
    explicitly but not available (never silently falls back).
    """
    import torch
    pref = (prefer or os.environ.get("MB_DEVICE", "auto")).lower()
    if pref == "auto":
        dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    elif pref.startswith("cuda"):
        if not torch.cuda.is_available():
            raise RuntimeError(f"Device '{pref}' requested but CUDA is not available")
        dev = torch.device(pref)
    else:
        dev = torch.device("cpu")
    if dev.type == "cpu":
        torch.set_num_threads(n_cpus())
    return dev


def hardware_info() -> dict:
    """CPU / GPU / library description stored with every result."""
    info: dict[str, Any] = {"n_cpus": n_cpus(), "os_cpu_count": os.cpu_count(),
                            "numpy": np.__version__}
    try:
        import torch
        info["torch"] = torch.__version__
        info["torch_cuda"] = torch.version.cuda
        info["cuda_available"] = torch.cuda.is_available()
        info["gpus"] = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    except ImportError:
        info["torch"] = None
    if shutil.which("nvidia-smi"):
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version",
                                  "--format=csv,noheader"], capture_output=True, text=True, timeout=30)
            info["nvidia_smi"] = out.stdout.strip().splitlines()
        except (OSError, subprocess.SubprocessError):
            pass
    return info
