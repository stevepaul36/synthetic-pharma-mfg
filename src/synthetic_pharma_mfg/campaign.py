"""A scenario = a campaign of consecutive batches with one injected fault, a few
harmless distractors (overdue calibrations, lot changes, a new operator), the
documents a plant would hold, and a withheld answer key."""
import json
import numpy as np

from .world import default_world
from .process import run_batch
from .params import Setpoints, P
from .faults import FAULTS, apply_fault, add_trainee

START_DAY = 1000


def _equipment_log(world, day):
    docs = {}
    for e in world["equipment"].values():
        lines = [f"Equipment logbook — {e.id} ({e.kind})",
                 f"Last calibration: day {e.last_cal_day}",
                 f"Calibration interval: {e.cal_interval_days} days (next due day {e.cal_due_day()})",
                 f"Status on day {day}: {'OVERDUE' if day > e.cal_due_day() else 'in date'}"]
        if e.kind == "press":
            lines.append(f"Punch tooling: {e.batches_since_punch_inspection} batches since last inspection "
                         f"(inspect every {P['punch_inspection_interval_batches']})")
        docs[f"LOG-{e.id}"] = dict(type="equipment_log", entity=e.id, text="\n".join(lines),
                                   data=dict(last_cal_day=e.last_cal_day, due_day=e.cal_due_day(),
                                             overdue=day > e.cal_due_day(),
                                             punch_batches=e.batches_since_punch_inspection if e.kind == "press" else None))
    return docs


def _coa(lot, rng):
    d = dict(lot=lot.id, material=lot.material, supplier=lot.supplier, received_day=lot.received_day,
             retest_day=lot.retest_day)
    if lot.material == "API":
        d.update(assay_pct=lot.coa_assay_pct, d50_um=round(lot.d50_um + float(rng.normal(0, 3)), 0),
                 spec="assay 98.0-102.0 %; d50 <= 250 um")
    else:
        d.update(moisture_pct=round(lot.moisture_pct + float(rng.normal(0, 0.1)), 1),
                 spec={"MCC": "moisture <= 8.0 %", "lactose": "moisture <= 1.5 %", "binder": "moisture <= 5.0 %"}[lot.material])
    text = "Certificate of Analysis\n" + "\n".join(f"{k}: {v}" for k, v in d.items())
    return dict(type="coa", entity=lot.id, text=text, data=d)


def _batch_record_text(r):
    keys = ["day", "operator", "supervisor", "lots", "api_target_g", "api_reading_g", "blender", "blend_time_min",
            "binder_pump", "water_reading_pct", "ipc_granule_d50_um", "dryer", "inlet_reading_C", "exhaust_probe_C",
            "ipc_lod_pct", "press", "force_reading_kN", "ipc_weight_mean_mg", "ipc_weight_rsd_pct",
            "ipc_weight_outside_5pct", "ipc_hardness_mean_kp", "ipc_thickness_mm", "ipc_friability_pct",
            "coating_pump", "spray_reading_g_min", "pan_exhaust_probe_C", "ipc_coat_gain_pct", "ipc_visual_defects_pct"]
    return f"Batch record {r['batch']}\n" + "\n".join(f"{k}: {r[k]}" for k in keys)


def _qc_text(r):
    keys = ["assay_pct", "cu_mean_pct", "cu_sd", "cu_AV", "diss_30min_pct", "diss_S1_pass"]
    return f"QC release report {r['batch']}\n" + "\n".join(f"{k}: {r[k]}" for k in keys)


def make_scenario(fault_id, seed, n_batches=10):
    rng = np.random.default_rng(seed)
    world = default_world(rng, START_DAY)
    add_trainee(world)
    sp = Setpoints(extras=dict(trainee_blend_min=float(rng.uniform(2.5, 3.5))))
    onset = int(rng.integers(3, 8))           # 0-based batch index where the fault appears
    roster = ["OP-07", "OP-12", "OP-19", "OP-23"]

    # Distractors: harmless events that a naive investigator could blame.
    distractors = []
    others = [e for e in world["equipment"].values() if e.id != (FAULTS[fault_id].entity)]
    for e in rng.choice(others, size=2, replace=False):
        e.last_cal_day = START_DAY - 200       # overdue, but still accurate
        distractors.append(f"{e.id} calibration overdue (no drift)")
    distractor_lot_batch = int(rng.integers(1, n_batches))
    distractor_mat = str(rng.choice(["lactose", "binder"] + (["MCC"] if fault_id != "F10" else [])))
    trainee_batch = int(rng.integers(0, n_batches)) if rng.random() < 0.5 else -1

    batches, docs, answer = [], {}, None
    for b in range(n_batches):
        day = START_DAY + 2 * b
        bid = f"B{seed % 1000:03d}-{b + 1:02d}"
        if b == distractor_lot_batch:
            m = distractor_mat
            lot = world["new_lot"](m, day - 1, moisture_pct=float(
                {"lactose": rng.normal(1.0, 0.1), "binder": rng.normal(3.0, 0.2), "MCC": rng.normal(4.2, 0.3)}[m]))
            world["current_lots"][m] = lot
            distractors.append(f"new {m} lot {lot.id} at batch {b + 1} (in spec)")
        if b == onset:
            entity = apply_fault(fault_id, world, day, rng)
            answer = dict(fault=fault_id, name=FAULTS[fault_id].name, entity=entity, onset_batch=bid)
        op, supervisor, sp_b = roster[b % 4], None, Setpoints()
        if fault_id == "F04" and b >= onset and (b - onset) % 2 == 0:
            op, sp_b = "OP-31", sp                      # trainee alone: blends short
        elif fault_id != "F04" and b == trainee_batch:
            op, supervisor = "OP-31", "OP-19"           # trainee supervised: correct blend time
            distractors.append(f"OP-31 (trainee) on batch {b + 1}, supervised by OP-19")
        world["equipment"]["PRS-01"].batches_since_punch_inspection += 1
        r, _truth = run_batch(world, sp_b, rng, bid, day, op)
        r["supervisor"] = supervisor
        batches.append(r)
        docs[f"BR-{bid}"] = dict(type="batch_record", entity=bid, text=_batch_record_text(r), data=r)
        docs[f"QC-{bid}"] = dict(type="qc_report", entity=bid, text=_qc_text(r),
                                 data={k: r[k] for k in ["assay_pct", "cu_mean_pct", "cu_sd", "cu_AV",
                                                          "diss_30min_pct", "diss_min_pct", "diss_S1_pass"]})
        if r["failed_tests"]:
            n = sum(1 for d in docs.values() if d["type"] == "deviation") + 1
            docs[f"DEV-{n:02d}"] = dict(type="deviation", entity=bid,
                                        text=f"Deviation DEV-{n:02d}: batch {bid} failed {', '.join(r['failed_tests'])}. "
                                             f"Root cause under investigation.",
                                        data=dict(batch=bid, failed=r["failed_tests"]))
    last_day = START_DAY + 2 * (n_batches - 1)
    docs.update(_equipment_log(world, last_day))
    for lot in world["lots"].values():
        docs[f"COA-{lot.id}"] = _coa(lot, rng)
    for o in world["operators"].values():
        docs[f"TRN-{o.id}"] = dict(type="training_record", entity=o.id,
                                   text=f"Training record {o.id}: shift {o.shift}; experience {o.experience_years} y; "
                                        f"qualified on {', '.join(o.trained_on)}",
                                   data=dict(experience_years=o.experience_years, trained_on=list(o.trained_on)))
    return dict(id=f"S-{fault_id}-{seed}", seed=seed, batches=batches, documents=docs,
                answer=answer, distractors=distractors)


def save(scn, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(scn, f, indent=1)
