from mbrecon.compute import n_cpus, parallel_map, spawn_seeds


def _square(x):
    return x * x


def test_spawn_seeds_reproducible_and_distinct():
    a, b = spawn_seeds(1, 8), spawn_seeds(1, 8)
    assert a == b and len(set(a)) == 8


def test_parallel_map_keeps_order():
    tasks = list(range(10))
    assert parallel_map(_square, tasks, n_workers=2, progress=False) == [t * t for t in tasks]


def test_n_cpus_env_override(monkeypatch):
    monkeypatch.setenv("MB_N_WORKERS", "3")
    assert n_cpus() == 3
