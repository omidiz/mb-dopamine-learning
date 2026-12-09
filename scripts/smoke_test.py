#!/usr/bin/env python3
"""Pipeline and hardware smoke test (NOT research data).

Checks that a Kaggle job can (a) use all CPU cores via parallel_map with
results identical to a serial run, and (b) run a batched LIF integration on
the GPU and compare it with the same run on CPU. The networks are random benchmark
matrices used only to time the hardware; nothing here is a model result.

Usage:
    python scripts/smoke_test.py --seed 0 --out results/<job_id> [--quick]
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from mbrecon.compute import get_device, hardware_info, n_cpus, parallel_map, spawn_seeds
from mbrecon.repro import run_metadata


def lif_numpy(args: tuple[int, int, int]) -> float:
    """Random-network LIF benchmark on CPU; returns mean firing rate (Hz)."""
    seed, n, steps = args
    rng = np.random.default_rng(seed)
    w = (rng.random((n, n)) < 0.05) * rng.normal(0.0, 0.5, (n, n))
    dt, tau, v_th, v_reset = 1e-4, 0.02, 1.0, 0.0
    v = np.zeros(n)
    spikes = np.zeros(n)
    count = 0
    for _ in range(steps):
        i_in = 1.05 + w @ spikes + 0.3 * rng.standard_normal(n)
        v += dt / tau * (-v + i_in)
        spikes = (v >= v_th).astype(float)
        v[spikes > 0] = v_reset
        count += spikes.sum()
    return float(count / (n * steps * dt))


def lif_torch(seed: int, batch: int, n: int, steps: int, device) -> tuple[float, float]:
    """Batched LIF benchmark in torch; returns (mean rate Hz, seconds)."""
    import torch
    g = torch.Generator(device="cpu").manual_seed(seed)
    w = ((torch.rand(n, n, generator=g) < 0.05) * torch.randn(n, n, generator=g) * 0.5).to(device)
    noise_g = torch.Generator(device=device).manual_seed(seed)
    dt, tau, v_th = 1e-4, 0.02, 1.0
    v = torch.zeros(batch, n, device=device)
    s = torch.zeros(batch, n, device=device)
    count = torch.zeros((), device=device)
    if device.type == "cuda":
        torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(steps):
        i_in = 1.05 + s @ w.T + 0.3 * torch.randn(batch, n, device=device, generator=noise_g)
        v = v + dt / tau * (-v + i_in)
        s = (v >= v_th).float()
        v = v * (1 - s)
        count += s.sum()
    if device.type == "cuda":
        torch.cuda.synchronize()
    return float(count) / (batch * n * steps * dt), time.perf_counter() - t0


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--quick", action="store_true", help="tiny sizes for a local check")
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    n, steps, n_tasks = (300, 200, 4) if args.quick else (2000, 2000, 8)
    report: dict = {"note": "hardware benchmark on random networks; not research data",
                    "meta": run_metadata(args.seed, vars(args) | {"out": str(args.out)}),
                    "hardware": hardware_info()}
    print(json.dumps(report["hardware"], indent=2))

    # CPU: serial vs all cores, same seeds -> identical results required
    tasks = [(s, n, steps) for s in spawn_seeds(args.seed, n_tasks)]
    t0 = time.perf_counter()
    serial = parallel_map(lif_numpy, tasks, n_workers=1, progress=False)
    t_serial = time.perf_counter() - t0
    t0 = time.perf_counter()
    parallel = parallel_map(lif_numpy, tasks)
    t_parallel = time.perf_counter() - t0
    report["cpu"] = {"n_tasks": n_tasks, "n": n, "steps": steps, "n_workers": n_cpus(),
                     "serial_s": round(t_serial, 2), "parallel_s": round(t_parallel, 2),
                     "speedup": round(t_serial / t_parallel, 2),
                     "parallel_equals_serial": serial == parallel, "rates_hz": serial}
    print("CPU:", report["cpu"])

    # GPU vs CPU (torch), if torch is installed
    try:
        import torch  # noqa: F401
        batch = 4 if args.quick else 64
        cpu_rate, cpu_s = lif_torch(args.seed, batch, n, steps, get_device("cpu"))
        res = {"batch": batch, "cpu_rate_hz": cpu_rate, "cpu_s": round(cpu_s, 2)}
        dev = get_device()
        if dev.type == "cuda":
            gpu_rate, gpu_s = lif_torch(args.seed, batch, n, steps, dev)
            res |= {"gpu_rate_hz": gpu_rate, "gpu_s": round(gpu_s, 2), "gpu_speedup": round(cpu_s / gpu_s, 2)}
        else:
            res["gpu"] = "not available"
        report["torch"] = res
        print("torch:", res)
    except ImportError:
        report["torch"] = "torch not installed"

    (args.out / "smoke_test.json").write_text(json.dumps(report, indent=2))
    assert report["cpu"]["parallel_equals_serial"], "parallel results differ from serial"
    print(f"wrote {args.out / 'smoke_test.json'}")


if __name__ == "__main__":
    main()
