"""Structural causal model of one batch of a film-coated IR tablet.

dispense -> blend -> wet granulate -> fluid-bed dry -> compress -> coat -> QC release

Each step takes the previous step's outputs plus equipment/lot/operator state and
noise. Instrument faults bias the *true* value while the instrument's own reading
stays at the setpoint; independent probes and in-process checks (IPC) are where
the fault leaves a trace.
"""
import math
import numpy as np

from .params import PRODUCT, P, Setpoints

AREA_MM2 = math.pi * (PRODUCT["diameter_mm"] / 2) ** 2
TRUE_DENSITY_G_CM3 = 1.5          # assumption
HECKEL_K, HECKEL_A = 0.0060, 0.85  # assumptions (1/MPa, -)
SIGMA0_MPA, RD_B = 5.3, 8.0        # Ryshkewitch-Duckworth coefficients (assumptions)
N_PER_KP = 9.80665


def _r(x, nd=2):
    return round(float(x), nd)


def dispense(world, rng):
    api = world["current_lots"]["API"]
    bal = world["equipment"]["BAL-01"]
    n = PRODUCT["batch_tablets"]
    target_g = PRODUCT["label_claim_mg"] * n / 1000 / (api.coa_assay_pct / 100)   # assay-corrected
    reading_g = target_g * (1 + rng.normal(0, 0.0005))
    actual_g = reading_g * (1 + bal.bias)
    content_pct = actual_g * api.true_assay_pct / 100 / (PRODUCT["label_claim_mg"] * n / 1000) * 100
    return dict(api_target_g=_r(target_g, 1), api_reading_g=_r(reading_g, 1)), dict(content_pct=content_pct)


def blend(world, sp: Setpoints, rng, op):
    api = world["current_lots"]["API"]
    unsupervised_trainee = op.experience_years < 1 and "trainee_blend_min" in sp.extras
    actual_min = sp.extras["trainee_blend_min"] if unsupervised_trainee else sp.blend_time_min
    rsd = 1.0 + 12.0 * (api.d50_um / 50) ** 1.5 * math.exp(-actual_min / 4.0) + abs(rng.normal(0, 0.15))
    return dict(blend_time_min=_r(actual_min, 1), blender="BLN-01"), dict(blend_rsd=rsd)


def granulate(world, sp: Setpoints, rng):
    pump = world["equipment"]["PMP-G1"]
    water = sp.granulation_water_pct * (1 + pump.bias)
    d50 = 250 * (water / 22.0) ** 2.5 * math.exp(rng.normal(0, 0.04))
    obs = dict(binder_pump="PMP-G1", water_reading_pct=_r(sp.granulation_water_pct * (1 + rng.normal(0, 0.003)), 2),
               ipc_granule_d50_um=_r(d50 * (1 + rng.normal(0, 0.02)), 0))
    return obs, dict(water_pct=water, granule_d50=d50)


def dry(world, sp: Setpoints, rng, water_pct, granule_d50):
    dryer = world["equipment"]["FBD-01"]
    mcc = world["current_lots"]["MCC"]
    t_true = sp.dryer_inlet_C + dryer.bias
    me = 0.6 + 0.4 * mcc.moisture_pct
    m0 = 0.85 * water_pct + me
    k = 0.10 * math.exp(0.045 * (t_true - 60)) * (250 / granule_d50) ** 0.5
    lod = me + (m0 - me) * math.exp(-k * sp.drying_time_min) + rng.normal(0, 0.08)
    obs = dict(dryer="FBD-01", inlet_reading_C=_r(sp.dryer_inlet_C + rng.normal(0, 0.3), 1),
               exhaust_probe_C=_r(t_true - 18 + rng.normal(0, 0.6), 1),
               ipc_lod_pct=_r(lod, 2))
    return obs, dict(lod=lod)


def compress(world, sp: Setpoints, rng, lod, granule_d50, n=20):
    press = world["equipment"]["PRS-01"]
    force_kN = sp.compression_kN * (1 + press.bias)
    p_mpa = force_kN * 1000 / AREA_MM2
    a = HECKEL_A + 0.06 * (lod - 2.4)
    w_rsd = 0.8 * (1 + 4.6 * press.punch_wear) * (1 + 0.5 * max(0.0, lod - 2.8))
    weights = PRODUCT["tablet_weight_mg"] * (1 + rng.normal(0, w_rsd / 100, n))
    # per-tablet pressure varies with fill weight
    p_i = p_mpa * (weights / PRODUCT["tablet_weight_mg"]) ** 1.5
    porosity = np.exp(-(HECKEL_K * p_i + a))
    sigma = SIGMA0_MPA * np.exp(-RD_B * porosity) * (250 / granule_d50) ** 0.15
    vol_cm3 = weights / 1000 / (TRUE_DENSITY_G_CM3 * (1 - porosity))
    thick_mm = vol_cm3 / (AREA_MM2 / 100) * 10
    f_n = sigma * math.pi * PRODUCT["diameter_mm"] * thick_mm / 2
    hard_kp = f_n / N_PER_KP * (1 + rng.normal(0, 0.03, n))
    friab = 0.25 * (12 / hard_kp.mean()) ** 2 + 0.6 * max(0.0, lod - 3.0) + abs(rng.normal(0, 0.03))
    obs = dict(press="PRS-01", force_reading_kN=_r(sp.compression_kN * (1 + rng.normal(0, 0.004)), 2),
               ipc_weight_mean_mg=_r(weights.mean(), 1), ipc_weight_rsd_pct=_r(weights.std(ddof=1) / weights.mean() * 100, 2),
               ipc_weight_outside_5pct=int(np.sum(np.abs(weights / PRODUCT["tablet_weight_mg"] - 1) > 0.05)),
               ipc_hardness_mean_kp=_r(hard_kp.mean(), 1), ipc_hardness_min_kp=_r(hard_kp.min(), 1),
               ipc_hardness_max_kp=_r(hard_kp.max(), 1), ipc_thickness_mm=_r(thick_mm.mean(), 2),
               ipc_friability_pct=_r(friab, 2))
    return obs, dict(weight_rsd=w_rsd, hardness=float(hard_kp.mean()))


def coat(world, sp: Setpoints, rng):
    pump = world["equipment"]["PMP-C1"]
    ratio = 1 + pump.bias
    eff = 0.92 - 0.004 * max(0.0, sp.spray_rate_g_min * ratio - 80)
    gain = 3.0 * ratio * eff / 0.92 + rng.normal(0, 0.06)
    exhaust = sp.pan_temp_C - 30 * (ratio - 1) + rng.normal(0, 0.5)
    defects = 0.2 + 6.0 * max(0.0, ratio - 1) ** 2 * 10 + abs(rng.normal(0, 0.05))
    obs = dict(coating_pump="PMP-C1", spray_reading_g_min=_r(sp.spray_rate_g_min * (1 + rng.normal(0, 0.004)), 1),
               pan_exhaust_probe_C=_r(exhaust, 1), ipc_coat_gain_pct=_r(gain, 2), ipc_visual_defects_pct=_r(defects, 2))
    return obs, dict(coat_gain=gain)


def qc_release(rng, content_pct, blend_rsd, weight_rsd, hardness, granule_d50, coat_gain):
    s_unit = math.sqrt(blend_rsd ** 2 + weight_rsd ** 2) / 100
    # Assay (composite of 20)
    units20 = content_pct * (1 + rng.normal(0, s_unit, 20))
    assay = units20.mean() + rng.normal(0, 0.3)
    # Uniformity of dosage units, USP <905> L1 (n=10, k=2.4)
    cu = content_pct * (1 + rng.normal(0, s_unit, 10))
    xbar, s = cu.mean(), cu.std(ddof=1)
    m = min(max(xbar, 98.5), 101.5)
    av = abs(m - xbar) + 2.4 * s
    # Dissolution (Weibull), 6 units at 30 min; S1: each >= Q + 5
    td = 10 * (hardness / 12) ** 2 * (granule_d50 / 250) ** 1.0 + 4 * max(0.0, coat_gain - 3.0)
    td_i = td * np.exp(rng.normal(0, 0.08, 6))
    diss = cu[:6] * (1 - np.exp(-(30 / td_i) ** 1.3))
    q = P["dissolution_Q"]
    return dict(assay_pct=_r(assay, 1), cu_mean_pct=_r(xbar, 1), cu_sd=_r(s, 2), cu_AV=_r(av, 1),
                diss_30min_pct=[_r(x, 0) for x in diss], diss_min_pct=_r(diss.min(), 0),
                diss_S1_pass=bool(np.all(diss >= q + 5)))


SPECS = dict(  # (low, high); None = open
    assay_pct=(95.0, 105.0), cu_AV=(None, 15.0), ipc_lod_pct=(1.0, 3.0),
    ipc_hardness_mean_kp=(8.0, 16.0), ipc_friability_pct=(None, 1.0), ipc_coat_gain_pct=(2.5, 3.5),
    ipc_granule_d50_um=(180.0, 320.0), ipc_weight_outside_5pct=(None, 0), ipc_visual_defects_pct=(None, 1.0),
)


def check_specs(rec):
    fails = []
    for k, (lo, hi) in SPECS.items():
        v = rec[k]
        if (lo is not None and v < lo) or (hi is not None and v > hi):
            fails.append(k)
    if not rec["diss_S1_pass"]:
        fails.append("dissolution_S1")
    return fails


def run_batch(world, sp: Setpoints, rng, batch_id, day, operator_id):
    op = world["operators"][operator_id]
    rec = dict(batch=batch_id, day=day, operator=operator_id,
               lots={m: l.id for m, l in world["current_lots"].items()})
    o, t1 = dispense(world, rng); rec.update(o)
    o, t2 = blend(world, sp, rng, op); rec.update(o)
    o, t3 = granulate(world, sp, rng); rec.update(o)
    o, t4 = dry(world, sp, rng, t3["water_pct"], t3["granule_d50"]); rec.update(o)
    o, t5 = compress(world, sp, rng, t4["lod"], t3["granule_d50"]); rec.update(o)
    o, t6 = coat(world, sp, rng); rec.update(o)
    rec.update(qc_release(rng, t1["content_pct"], t2["blend_rsd"], t5["weight_rsd"], t5["hardness"],
                          t3["granule_d50"], t6["coat_gain"]))
    rec["failed_tests"] = check_specs(rec)
    truth = {**t1, **t2, **t3, **t4, **t5, **t6}
    return rec, truth
