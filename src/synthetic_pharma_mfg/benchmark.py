"""Generate the RCA benchmark, run the investigators, score them with bootstrap CIs."""
import numpy as np

from .campaign import make_scenario
from .faults import FAULTS
from .investigator import rule_based, naive

KEY_DOC = {  # the document that proves the cause
    "F01": "LOG-BAL-01", "F05": "LOG-FBD-01", "F06": "LOG-PMP-G1", "F07": "LOG-PRS-01",
    "F08": "LOG-PRS-01", "F09": "LOG-PMP-C1", "F02": "COA", "F03": "COA", "F10": "COA", "F04": "TRN",
}


def build(n_per_fault=5, seed0=100):
    scns, undetected = [], {f: 0 for f in FAULTS}
    for i, f in enumerate(FAULTS):
        s, got = seed0 + 1000 * i, 0
        while got < n_per_fault:
            scn = make_scenario(f, s)
            s += 1
            if any(d["type"] == "deviation" for d in scn["documents"].values()):
                scns.append(scn); got += 1
            else:
                undetected[f] += 1
    return scns, undetected


def score(scns, investigator):
    rows = []
    for scn in scns:
        a, p = scn["answer"], investigator(scn)
        key = KEY_DOC[a["fault"]]
        rows.append(dict(id=scn["id"], fault=a["fault"], pred=p["fault"], pred_entity=p["entity"],
                         cause_ok=p["fault"] == a["fault"], entity_ok=p["entity"] == a["entity"],
                         onset_ok=p["onset_batch"] == a["onset_batch"],
                         evidence_ok=any(e.startswith(key) for e in p["evidence"])))
    return rows


def ci(xs, n=2000, seed=0):
    xs = np.asarray(xs, float)
    rng = np.random.default_rng(seed)
    boots = rng.choice(xs, size=(n, len(xs))).mean(axis=1)
    return float(xs.mean()), float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


def summarize(rows):
    out = {}
    for m in ["cause_ok", "entity_ok", "onset_ok", "evidence_ok"]:
        out[m] = ci([r[m] for r in rows])
    out["by_fault"] = {f: float(np.mean([r["entity_ok"] for r in rows if r["fault"] == f])) for f in FAULTS}
    out["cause_by_fault"] = {f: float(np.mean([r["cause_ok"] for r in rows if r["fault"] == f])) for f in FAULTS}
    return out


def run(n_per_fault=5):
    scns, undetected = build(n_per_fault)
    rb, nv = score(scns, rule_based), score(scns, naive)
    return dict(n_scenarios=len(scns), undetected_skipped=undetected,
                rule_based=summarize(rb), naive=summarize(nv), rows=dict(rule_based=rb, naive=nv)), scns
