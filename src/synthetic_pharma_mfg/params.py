"""Process parameters and release specifications, each with an honest source label.

kind:
  "spec"       - a pharmacopeial acceptance rule (USP general chapter)
  "model"      - the functional form of a published, widely used equation
  "assumption" - an engineering assumption chosen to be plausible; replace with
                 product data when available. Every assumption is listed in
                 docs/PARAMETERS.md so nobody mistakes it for a measured value.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Param:
    name: str
    value: object
    unit: str
    kind: str
    source: str


# --- Product: a 100 mg immediate-release film-coated tablet (hypothetical) ---
PRODUCT = dict(
    label_claim_mg=100.0,
    tablet_weight_mg=400.0,            # 25% drug load
    batch_tablets=200_000,
    diameter_mm=10.0,
    target_thickness_mm=4.2,
)

PARAMS = [
    # Specifications (USP general chapters; acceptance logic implemented in qc.py)
    Param("assay_limits", (95.0, 105.0), "% label claim", "assumption",
          "Typical monograph range for an IR tablet; product-specific in practice."),
    Param("uniformity_AV_max", 15.0, "acceptance value", "spec",
          "USP <905> Uniformity of Dosage Units, stage L1: AV = |M - X| + k*s with k = 2.4 (n = 10), AV <= L1 = 15.0."),
    Param("dissolution_Q", 80.0, "% dissolved at 30 min", "assumption",
          "Q is set per monograph; 80% at 30 min is a common IR value. Stage S1 rule (each unit >= Q + 5) is from USP <711>."),
    Param("friability_max", 1.0, "% weight loss", "spec",
          "USP <1216> Tablet Friability: a maximum mean weight loss of not more than 1.0% is considered acceptable for most products."),
    Param("lod_limits", (1.0, 3.0), "% w/w", "assumption",
          "In-process loss-on-drying target for wet granules; product-specific."),
    Param("hardness_limits", (8.0, 16.0), "kp", "assumption",
          "In-process breaking-force range; product-specific."),
    Param("coating_gain_limits", (2.5, 3.5), "% weight gain", "assumption",
          "Typical target for a cosmetic film coat."),

    # Process models (functional forms from the literature; coefficients are assumptions)
    Param("drying_model", "M(t) = Me + (M0 - Me) * exp(-k t)", "", "model",
          "Lewis (Newton) thin-layer drying model; k depends on inlet air temperature (Arrhenius-style, coefficients assumed)."),
    Param("compaction_model", "ln(1/(1-D)) = K*P + A", "", "model",
          "Heckel (1961) equation relating relative density D to compaction pressure P; K and A assumed."),
    Param("strength_model", "sigma = sigma0 * exp(-b * porosity)", "", "model",
          "Ryshkewitch-Duckworth relation between tensile strength and porosity; sigma0 and b assumed."),
    Param("breaking_force", "F = sigma * pi * D * t / 2", "", "model",
          "Fell & Newton (1970) diametral-compression relation for flat-faced tablets."),
    Param("dissolution_model", "F(t) = Fmax * (1 - exp(-(t/td)^beta))", "", "model",
          "Weibull dissolution profile; td grows with hardness, granule size and coat thickness (coefficients assumed)."),

    # Nominal setpoints (assumptions)
    Param("blend_time_min", 12.0, "min", "assumption", "Pre-blend time; blend RSD decays with time."),
    Param("granulation_water_pct", 22.0, "% of dry mass", "assumption", "Binder solution amount."),
    Param("dryer_inlet_C", 60.0, "C", "assumption", "Fluid-bed inlet air setpoint."),
    Param("drying_time_min", 45.0, "min", "assumption", "Fluid-bed drying time."),
    Param("compression_kN", 15.0, "kN", "assumption", "Main compression force setpoint."),
    Param("spray_rate_g_min", 80.0, "g/min", "assumption", "Coating spray rate."),
    Param("pan_temp_C", 42.0, "C", "assumption", "Coating pan exhaust temperature."),
    Param("calibration_interval_days", 180, "days", "assumption", "Instrument calibration interval."),
    Param("punch_inspection_interval_batches", 40, "batches", "assumption", "Tooling inspection interval."),
]

P = {p.name: p.value for p in PARAMS}


@dataclass
class Setpoints:
    blend_time_min: float = 12.0
    granulation_water_pct: float = 22.0
    dryer_inlet_C: float = 60.0
    drying_time_min: float = 45.0
    compression_kN: float = 15.0
    spray_rate_g_min: float = 80.0
    pan_temp_C: float = 42.0
    extras: dict = field(default_factory=dict)
