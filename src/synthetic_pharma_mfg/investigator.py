"""Two baseline investigators. Both read ONLY the documents, never the answer key.

rule_based: symptom -> hypotheses -> look for corroborating evidence, scores each.
naive:      blames whatever changed most recently before the first deviation
            (a lot change, an overdue instrument, a new operator) - the classic
            "last change did it" shortcut that distractors are designed to catch.
"""
import numpy as np

NUMERIC = ["assay_pct", "cu_AV", "ipc_lod_pct", "exhaust_probe_C", "ipc_granule_d50_um", "ipc_hardness_mean_kp",
           "diss_min_pct", "ipc_weight_rsd_pct", "ipc_weight_outside_5pct", "ipc_coat_gain_pct",
           "ipc_visual_defects_pct", "pan_exhaust_probe_C", "blend_time_min"]
FLOOR = dict(assay_pct=0.6, cu_AV=1.2, ipc_lod_pct=0.15, exhaust_probe_C=0.6, ipc_granule_d50_um=12,
             ipc_hardness_mean_kp=0.3, diss_min_pct=1.5, ipc_weight_rsd_pct=0.2, ipc_weight_outside_5pct=0.5,
             ipc_coat_gain_pct=0.08, ipc_visual_defects_pct=0.05, pan_exhaust_probe_C=0.5, blend_time_min=0.5)


def _context(scn):
    docs = scn["documents"]
    batches = sorted((d["data"] for d in docs.values() if d["type"] == "batch_record"), key=lambda r: r["day"])
    devs = [d for d in docs.values() if d["type"] == "deviation"]
    if not devs:
        return None
    dev_batches = {d["data"]["batch"] for d in devs}
    k = next(i for i, b in enumerate(batches) if b["batch"] in dev_batches)
    base, after = batches[:k], [b for b in batches[k:] if b["batch"] in dev_batches]
    z = {}
    for m in NUMERIC:
        bv = np.array([b[m] for b in base], float)
        mu, sd = (bv.mean(), max(bv.std(ddof=1) if len(bv) > 1 else 0, FLOOR[m])) if len(bv) else (None, FLOOR[m])
        av = np.array([b[m] for b in after], float)
        z[m] = 0.0 if mu is None else float((av.mean() - mu) / sd)
    failed = set(t for d in devs for t in d["data"]["failed"])
    return dict(docs=docs, batches=batches, k=k, onset=batches[k], base=base, after=after, z=z, failed=failed)


def _lot_change_at_onset(c, material):
    prev = c["batches"][c["k"] - 1]["lots"][material] if c["k"] > 0 else None
    return c["onset"]["lots"][material] != prev


def _overdue(c, eq):
    d = c["docs"].get(f"LOG-{eq}")
    return bool(d and d["data"]["overdue"])


def rule_based(scn):
    c = _context(scn)
    if c is None:
        return None
    z, f, docs, on = c["z"], c["failed"], c["docs"], c["onset"]
    api_lot, mcc_lot = on["lots"]["API"], on["lots"]["MCC"]
    api_coa, mcc_coa = docs[f"COA-{api_lot}"]["data"], docs[f"COA-{mcc_lot}"]["data"]
    br = f"BR-{on['batch']}"
    H = {}

    def add(fid, entity, score, ev):
        H[fid] = dict(fault=fid, entity=entity, score=score, evidence=ev)

    if z["assay_pct"] > 3 or ("assay_pct" in f and z["assay_pct"] > 0):
        add("F01", "BAL-01", 2 + _overdue(c, "BAL-01"), [f"QC-{on['batch']}", "LOG-BAL-01"])
    if z["assay_pct"] < -3 or ("assay_pct" in f and z["assay_pct"] < 0):
        past = api_coa["retest_day"] < on["day"]
        add("F02", api_lot, 2 + 2 * past + 0.5 * _lot_change_at_onset(c, "API"), [f"QC-{on['batch']}", f"COA-{api_lot}"])
    if "cu_AV" in f or z["cu_AV"] > 3:
        coarse = api_coa["d50_um"] > 150
        add("F03", api_lot, 2 + 2 * coarse + _lot_change_at_onset(c, "API"), [f"QC-{on['batch']}", f"COA-{api_lot}"])
        short = [b for b in c["after"] if "cu_AV" in b["failed_tests"] and b["blend_time_min"] < 8]
        if short:
            op = short[0]["operator"]
            trainee = docs[f"TRN-{op}"]["data"]["experience_years"] < 1
            add("F04", op, 4 + trainee, [f"BR-{short[0]['batch']}", f"TRN-{op}"])
    if "ipc_lod_pct" in f or z["ipc_lod_pct"] > 3:
        cool = z["exhaust_probe_C"] < -3
        add("F05", "FBD-01", 2 + 2 * cool + _overdue(c, "FBD-01"), [br, "LOG-FBD-01"])
        wet = mcc_coa["moisture_pct"] > 6.5
        add("F10", mcc_lot, 2 + 2 * wet + _lot_change_at_onset(c, "MCC") + (not cool), [br, f"COA-{mcc_lot}"])
    if "ipc_granule_d50_um" in f or z["ipc_granule_d50_um"] > 3:
        add("F06", "PMP-G1", 3 + _overdue(c, "PMP-G1"), [br, "LOG-PMP-G1"])
    if z["ipc_hardness_mean_kp"] > 3 and ("dissolution_S1" in f or "ipc_hardness_mean_kp" in f):
        add("F07", "PRS-01", 3 + _overdue(c, "PRS-01"), [br, f"QC-{on['batch']}", "LOG-PRS-01"])
    if "ipc_weight_outside_5pct" in f and z["ipc_weight_rsd_pct"] > 3:
        punch = docs["LOG-PRS-01"]["data"]["punch_batches"]
        add("F08", "PRS-01", 2 + 2 * (punch > 40), [br, "LOG-PRS-01"])
    if "ipc_coat_gain_pct" in f or "ipc_visual_defects_pct" in f:
        add("F09", "PMP-C1", 2 + (z["pan_exhaust_probe_C"] < -3) + _overdue(c, "PMP-C1"), [br, "LOG-PMP-C1"])
    if not H:
        return dict(fault=None, entity=None, onset_batch=on["batch"], evidence=[], ranked=[])
    ranked = sorted(H.values(), key=lambda h: -h["score"])
    top = ranked[0]
    return dict(fault=top["fault"], entity=top["entity"], onset_batch=on["batch"], evidence=top["evidence"],
                ranked=[(h["fault"], h["score"]) for h in ranked])


def naive(scn):
    """Blame the most recent change at or before the first deviation."""
    c = _context(scn)
    if c is None:
        return None
    events = []
    for i, b in enumerate(c["batches"][: c["k"] + 1]):
        if i > 0:
            for m, lot in b["lots"].items():
                if lot != c["batches"][i - 1]["lots"][m]:
                    events.append((b["day"], lot))
        if c["docs"].get(f"TRN-{b['operator']}", {}).get("data", {}).get("experience_years", 9) < 1:
            events.append((b["day"], b["operator"]))
    overdue = [d["entity"] for d in c["docs"].values() if d["type"] == "equipment_log" and d["data"]["overdue"]]
    if events:
        entity = max(events)[1]
    elif overdue:
        entity = overdue[0]
    else:
        entity = None
    return dict(fault=None, entity=entity, onset_batch=c["onset"]["batch"], evidence=[])
