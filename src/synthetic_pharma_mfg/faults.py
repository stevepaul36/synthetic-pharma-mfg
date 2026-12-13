"""Fault library. A fault only changes the *world* (an instrument's hidden bias, a
lot's true properties, an operator assignment); the process model carries the
effect downstream. Each fault also leaves the kind of paper trail a real one
would: an overdue calibration, a new lot, a trainee on shift.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Fault:
    id: str
    name: str
    category: str      # equipment | material | people
    entity: str        # equipment id, material name, or "operator"
    description: str


FAULTS = {
    "F01": Fault("F01", "Dispensing balance reads low", "equipment", "BAL-01",
                 "Balance drifted out of calibration, so more API is dispensed than recorded; assay high."),
    "F02": Fault("F02", "Degraded API lot past retest date", "material", "API",
                 "API lot used beyond its retest date has lost potency, but the CoA still shows release assay; assay low."),
    "F03": Fault("F03", "Coarse API lot", "material", "API",
                 "New API lot within supplier spec but much coarser; blend uniformity worsens; content uniformity fails."),
    "F04": Fault("F04", "Short blend by untrained operator", "people", "operator",
                 "A trainee runs the blender for a fraction of the set time; content uniformity fails."),
    "F05": Fault("F05", "Dryer inlet temperature sensor drift", "equipment", "FBD-01",
                 "Inlet sensor reads high, so air is cooler than the setpoint; granules leave wet (LOD high)."),
    "F06": Fault("F06", "Binder pump over-delivers", "equipment", "PMP-G1",
                 "Granulation pump delivers more binder than recorded; granules grow (IPC d50 high), dissolution slows."),
    "F07": Fault("F07", "Press force transducer drift", "equipment", "PRS-01",
                 "Force reading is low, so actual compression force is higher than setpoint; tablets too hard, dissolution fails."),
    "F08": Fault("F08", "Worn punch tooling", "equipment", "PRS-01",
                 "Tooling overdue for inspection is worn; fill weight varies; weight checks and uniformity degrade."),
    "F09": Fault("F09", "Coating pump over-delivers", "equipment", "PMP-C1",
                 "Coating pump sprays more than recorded; coat gain high, pan cools, sticking defects."),
    "F10": Fault("F10", "Wet excipient lot", "material", "MCC",
                 "New MCC lot at the top of its moisture spec; granules end drying wet (LOD high)."),
}


def apply_fault(fid, world, day, rng):
    """Mutate the world at the onset batch. Returns the answer-key entity id."""
    eq, lots, cur = world["equipment"], world["lots"], world["current_lots"]
    if fid == "F01":
        e = eq["BAL-01"]; e.bias = float(rng.uniform(0.06, 0.08)); e.last_cal_day = day - 200; return e.id
    if fid == "F05":
        e = eq["FBD-01"]; e.bias = float(-rng.uniform(12, 15)); e.last_cal_day = day - 205; return e.id
    if fid == "F06":
        e = eq["PMP-G1"]; e.bias = float(rng.uniform(0.2, 0.25)); e.last_cal_day = day - 210; return e.id
    if fid == "F07":
        e = eq["PRS-01"]; e.bias = float(rng.uniform(0.35, 0.45)); e.last_cal_day = day - 199; return e.id
    if fid == "F08":
        e = eq["PRS-01"]; e.punch_wear = float(rng.uniform(0.95, 1.1)); e.batches_since_punch_inspection = 61; return e.id
    if fid == "F09":
        e = eq["PMP-C1"]; e.bias = float(rng.uniform(0.38, 0.45)); e.last_cal_day = day - 202; return e.id
    if fid == "F02":
        old = cur["API"]
        lot = world["new_lot"]("API", day - 420, true_assay_pct=float(rng.uniform(92.0, 93.5)),
                               d50_um=float(rng.normal(50, 4)))
        lot.coa_assay_pct = round(float(rng.normal(99.5, 0.2)), 1)   # tested at release, 14 months ago
        lot.retest_day = day - 55
        cur["API"] = lot
        return lot.id
    if fid == "F03":
        lot = world["new_lot"]("API", day - 3, true_assay_pct=float(rng.normal(99.6, 0.3)),
                               d50_um=float(rng.uniform(210, 240)))
        lot.coa_assay_pct = round(lot.true_assay_pct + float(rng.normal(0, 0.2)), 1)
        cur["API"] = lot
        return lot.id
    if fid == "F10":
        lot = world["new_lot"]("MCC", day - 2, moisture_pct=float(rng.uniform(7.4, 7.9)))
        cur["MCC"] = lot
        return lot.id
    if fid == "F04":
        world["trainee"] = True
        return "OP-31"
    raise KeyError(fid)


def add_trainee(world):
    from .world import Operator
    world["operators"]["OP-31"] = Operator("OP-31", "B", 0.2, trained_on=("dispensing",))
