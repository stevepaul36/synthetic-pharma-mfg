"""Reproduce every result:  python -m experiments.run   (from the repo root, after `pip install -e .`)

Writes results/*.json, results/*.png, docs/PARAMETERS.md and site/data.json.
"""
import collections
import json
import os

import numpy as np

from synthetic_pharma_mfg.benchmark import run as run_benchmark
from synthetic_pharma_mfg.campaign import make_scenario
from synthetic_pharma_mfg.faults import FAULTS
from synthetic_pharma_mfg.investigator import rule_based, naive
from synthetic_pharma_mfg.params import PARAMS, Setpoints
from synthetic_pharma_mfg.process import run_batch, SPECS
from synthetic_pharma_mfg.world import default_world

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
os.makedirs(RES, exist_ok=True)

TRACKED = ["assay_pct", "cu_AV", "ipc_lod_pct", "ipc_granule_d50_um", "ipc_hardness_mean_kp", "diss_min_pct",
           "ipc_weight_outside_5pct", "ipc_coat_gain_pct", "ipc_visual_defects_pct", "exhaust_probe_C",
           "pan_exhaust_probe_C", "blend_time_min"]


def validation(n=500):
    """Nominal process: how often does a fault-free batch pass, and where do values sit vs limits?"""
    vals, fails = collections.defaultdict(list), collections.Counter()
    for s in range(n):
        rng = np.random.default_rng(10_000 + s)
        w = default_world(rng)
        r, _ = run_batch(w, Setpoints(), rng, f"N{s}", 1000, "OP-07")
        for k in TRACKED:
            vals[k].append(r[k])
        fails.update(r["failed_tests"])
    rows = {k: dict(mean=round(float(np.mean(v)), 2), sd=round(float(np.std(v, ddof=1)), 2),
                    p1=round(float(np.percentile(v, 1)), 2), p99=round(float(np.percentile(v, 99)), 2),
                    spec=SPECS.get(k)) for k, v in vals.items()}
    return dict(n=n, batches_failing=sum(fails.values()), failures=dict(fails), metrics=rows)


def detection(n=40):
    """Per fault: share of campaigns where the fault ever raises a deviation, and false alarms before onset."""
    out = {}
    for f in FAULTS:
        hit = pre = 0
        for s in range(n):
            scn = make_scenario(f, 50_000 + s)
            ids = [b["batch"] for b in scn["batches"]]
            k = ids.index(scn["answer"]["onset_batch"])
            hit += any(b["failed_tests"] for b in scn["batches"][k:])
            pre += sum(bool(b["failed_tests"]) for b in scn["batches"][:k])
        out[f] = dict(detected=hit / n, false_alarms_before_onset=pre)
    return out


def parameters_md():
    lines = ["# Parameter sources", "",
             "Every number the simulator uses, with an honest label:", "",
             "- **spec**: a pharmacopeial acceptance rule (USP general chapter).",
             "- **model**: the functional form of a published equation (coefficients are assumptions).",
             "- **assumption**: a plausible engineering value I chose; replace with product data when available.", "",
             "| Parameter | Value | Unit | Kind | Source / note |", "|---|---|---|---|---|"]
    for p in PARAMS:
        lines.append(f"| {p.name} | {p.value} | {p.unit} | {p.kind} | {p.source} |")
    lines += ["", "Model coefficients in `process.py` (Heckel K and A, Ryshkewitch sigma0 and b, drying rate, "
              "Weibull td scaling, blend-RSD decay) are assumptions tuned so that fault-free batches sit inside "
              "the limits; see `results/validation.json`. They are not fitted to any real product."]
    with open(os.path.join(ROOT, "docs", "PARAMETERS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def figure(bench):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    faults = list(FAULTS)
    rb = [bench["rule_based"]["by_fault"][f] for f in faults]
    nv = [bench["naive"]["by_fault"][f] for f in faults]
    x = np.arange(len(faults))
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.bar(x - 0.2, rb, 0.4, label="Rule-based investigator", color="#1f5fbf")
    ax.bar(x + 0.2, nv, 0.4, label="Naive: blame the last change", color="#b9c3d3")
    ax.set_xticks(x, faults); ax.set_ylim(0, 1.05); ax.set_ylabel("Root cause entity correct")
    ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False, fontsize=9, loc="lower left")
    fig.tight_layout(); fig.savefig(os.path.join(RES, "rca_by_fault.png"), dpi=160)


def site_data(bench, scns):
    examples = {}
    for scn in scns:
        f = scn["answer"]["fault"]
        if f not in examples:
            rb, nv = rule_based(scn), naive(scn)
            examples[f] = dict(id=scn["id"], fault=f, name=FAULTS[f].name, description=FAULTS[f].description,
                               answer=scn["answer"], distractors=scn["distractors"],
                               batches=[{k: b[k] for k in TRACKED + ["batch", "operator", "failed_tests"]}
                                        for b in scn["batches"]],
                               documents={k: dict(type=d["type"], text=d["text"]) for k, d in scn["documents"].items()},
                               rule_based=dict(fault=rb["fault"], entity=rb["entity"], evidence=rb["evidence"],
                                               ranked=rb["ranked"]),
                               naive=dict(entity=nv["entity"]))
    data = dict(specs={k: v for k, v in SPECS.items()},
                summary={k: {m: bench[k][m] for m in ["cause_ok", "entity_ok", "onset_ok", "evidence_ok"]}
                         for k in ["rule_based", "naive"]},
                by_fault={k: bench[k]["by_fault"] for k in ["rule_based", "naive"]},
                n_scenarios=bench["n_scenarios"], examples=examples)
    with open(os.path.join(ROOT, "site", "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f)


def main():
    v = validation(); print("validation: failing batches", v["batches_failing"], "/", v["n"])
    d = detection(); print("detection:", {k: x["detected"] for k, x in d.items()})
    bench, scns = run_benchmark(n_per_fault=5)
    for k in ["rule_based", "naive"]:
        print(k, {m: tuple(round(x, 2) for x in bench[k][m]) for m in ["cause_ok", "entity_ok", "onset_ok"]})
    json.dump(v, open(os.path.join(RES, "validation.json"), "w"), indent=1)
    json.dump(d, open(os.path.join(RES, "detection.json"), "w"), indent=1)
    json.dump(bench, open(os.path.join(RES, "benchmark.json"), "w"), indent=1)
    parameters_md(); figure(bench); site_data(bench, scns)


if __name__ == "__main__":
    main()
