"""World model: equipment, material lots and operators that faults travel through.

Every object has a *true* hidden state (used by the physics) and an *observable*
record (what ends up in documents). Faults change the true state; investigators
only ever see the records.
"""
from dataclasses import dataclass, field


@dataclass
class Equipment:
    id: str
    kind: str                     # balance, blender, binder_pump, dryer, press, coating_pump
    bias: float = 0.0             # hidden: multiplicative (or additive for dryer, in C) error
    last_cal_day: int = 0         # day of last calibration (observable)
    cal_interval_days: int = 180
    punch_wear: float = 0.1       # press only: 0 new, 1 worn out (hidden)
    batches_since_punch_inspection: int = 5   # press only (observable)

    def cal_due_day(self) -> int:
        return self.last_cal_day + self.cal_interval_days


@dataclass
class Lot:
    id: str
    material: str                 # API, MCC, lactose, binder
    supplier: str
    received_day: int
    retest_day: int
    true_assay_pct: float = 100.0  # API only (hidden truth)
    coa_assay_pct: float = 100.0   # API only (as tested by supplier at release)
    moisture_pct: float = 4.0      # excipients (CoA reports truth +- test noise)
    d50_um: float = 50.0           # API particle size (CoA reports truth +- test noise)
    coa: dict = field(default_factory=dict)


@dataclass
class Operator:
    id: str
    shift: str
    experience_years: float
    trained_on: tuple = ("blending", "granulation", "drying", "compression", "coating")


def default_world(rng, start_day: int = 1000):
    """A small plant: one line, its instruments, a roster and the opening lots."""
    eq = {
        "BAL-01": Equipment("BAL-01", "balance"),
        "BLN-01": Equipment("BLN-01", "blender"),
        "PMP-G1": Equipment("PMP-G1", "binder_pump"),
        "FBD-01": Equipment("FBD-01", "dryer"),
        "PRS-01": Equipment("PRS-01", "press"),
        "PMP-C1": Equipment("PMP-C1", "coating_pump"),
    }
    for e in eq.values():  # calibrated at staggered dates, all currently in date
        e.last_cal_day = start_day - int(rng.integers(20, 120))
    ops = {
        "OP-07": Operator("OP-07", "A", 6.0),
        "OP-12": Operator("OP-12", "B", 3.5),
        "OP-19": Operator("OP-19", "C", 9.0),
        "OP-23": Operator("OP-23", "A", 1.5),
    }
    lots = {}
    def new_lot(material, day, **kw):
        n = sum(1 for l in lots.values() if l.material == material) + 1
        lid = f"{material[:3].upper()}-{day % 1000:03d}{n:02d}"
        base = dict(API=dict(supplier="Supplier A"), MCC=dict(supplier="Supplier B"),
                    lactose=dict(supplier="Supplier C"), binder=dict(supplier="Supplier D"))[material]
        lot = Lot(lid, material, base["supplier"], day, day + 365, **kw)
        lots[lid] = lot
        return lot
    current = {
        "API": new_lot("API", start_day - 30, true_assay_pct=float(rng.normal(99.6, 0.3)),
                       d50_um=float(rng.normal(50, 4))),
        "MCC": new_lot("MCC", start_day - 25, moisture_pct=float(rng.normal(4.2, 0.3))),
        "lactose": new_lot("lactose", start_day - 40, moisture_pct=float(rng.normal(1.0, 0.1))),
        "binder": new_lot("binder", start_day - 60, moisture_pct=float(rng.normal(3.0, 0.2))),
    }
    current["API"].coa_assay_pct = round(current["API"].true_assay_pct + float(rng.normal(0, 0.2)), 1)
    return dict(equipment=eq, operators=ops, lots=lots, current_lots=current, new_lot=new_lot)
