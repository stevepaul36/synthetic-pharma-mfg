import numpy as np

from synthetic_pharma_mfg.campaign import make_scenario
from synthetic_pharma_mfg.faults import FAULTS
from synthetic_pharma_mfg.params import Setpoints
from synthetic_pharma_mfg.process import run_batch
from synthetic_pharma_mfg.world import default_world
from synthetic_pharma_mfg.investigator import rule_based


def test_deterministic():
    a, b = make_scenario("F05", 7), make_scenario("F05", 7)
    assert a["batches"] == b["batches"]


def test_nominal_batches_pass():
    fails = 0
    for s in range(100):
        rng = np.random.default_rng(s)
        r, _ = run_batch(default_world(rng), Setpoints(), rng, "B", 1000, "OP-07")
        fails += bool(r["failed_tests"])
    assert fails <= 2


def test_no_deviation_before_onset():
    for f in FAULTS:
        scn = make_scenario(f, 3)
        ids = [b["batch"] for b in scn["batches"]]
        k = ids.index(scn["answer"]["onset_batch"])
        assert not any(b["failed_tests"] for b in scn["batches"][:k]), f


def test_answer_key_not_in_documents():
    scn = make_scenario("F07", 11)
    text = " ".join(d["text"] for d in scn["documents"].values())
    assert "bias" not in text and scn["answer"]["name"] not in text


def test_rule_based_solves_clear_cases():
    ok = sum(rule_based(make_scenario(f, 21))["fault"] == f for f in FAULTS if f != "F04")
    assert ok >= 8
