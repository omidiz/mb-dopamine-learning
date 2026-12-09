from mbrecon.repro import make_rng, run_metadata


def test_same_seed_same_stream():
    assert (make_rng(7).random(5) == make_rng(7).random(5)).all()


def test_different_seed_different_stream():
    assert not (make_rng(7).random(5) == make_rng(8).random(5)).all()


def test_metadata_has_seed():
    assert run_metadata(3)["seed"] == 3
