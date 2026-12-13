# Parameter sources

Every number the simulator uses, with an honest label:

- **spec**: a pharmacopeial acceptance rule (USP general chapter).
- **model**: the functional form of a published equation (coefficients are assumptions).
- **assumption**: a plausible engineering value I chose; replace with product data when available.

| Parameter | Value | Unit | Kind | Source / note |
|---|---|---|---|---|
| assay_limits | (95.0, 105.0) | % label claim | assumption | Typical monograph range for an IR tablet; product-specific in practice. |
| uniformity_AV_max | 15.0 | acceptance value | spec | USP <905> Uniformity of Dosage Units, stage L1: AV = |M - X| + k*s with k = 2.4 (n = 10), AV <= L1 = 15.0. |
| dissolution_Q | 80.0 | % dissolved at 30 min | assumption | Q is set per monograph; 80% at 30 min is a common IR value. Stage S1 rule (each unit >= Q + 5) is from USP <711>. |
| friability_max | 1.0 | % weight loss | spec | USP <1216> Tablet Friability: a maximum mean weight loss of not more than 1.0% is considered acceptable for most products. |
| lod_limits | (1.0, 3.0) | % w/w | assumption | In-process loss-on-drying target for wet granules; product-specific. |
| hardness_limits | (8.0, 16.0) | kp | assumption | In-process breaking-force range; product-specific. |
| coating_gain_limits | (2.5, 3.5) | % weight gain | assumption | Typical target for a cosmetic film coat. |
| drying_model | M(t) = Me + (M0 - Me) * exp(-k t) |  | model | Lewis (Newton) thin-layer drying model; k depends on inlet air temperature (Arrhenius-style, coefficients assumed). |
| compaction_model | ln(1/(1-D)) = K*P + A |  | model | Heckel (1961) equation relating relative density D to compaction pressure P; K and A assumed. |
| strength_model | sigma = sigma0 * exp(-b * porosity) |  | model | Ryshkewitch-Duckworth relation between tensile strength and porosity; sigma0 and b assumed. |
| breaking_force | F = sigma * pi * D * t / 2 |  | model | Fell & Newton (1970) diametral-compression relation for flat-faced tablets. |
| dissolution_model | F(t) = Fmax * (1 - exp(-(t/td)^beta)) |  | model | Weibull dissolution profile; td grows with hardness, granule size and coat thickness (coefficients assumed). |
| blend_time_min | 12.0 | min | assumption | Pre-blend time; blend RSD decays with time. |
| granulation_water_pct | 22.0 | % of dry mass | assumption | Binder solution amount. |
| dryer_inlet_C | 60.0 | C | assumption | Fluid-bed inlet air setpoint. |
| drying_time_min | 45.0 | min | assumption | Fluid-bed drying time. |
| compression_kN | 15.0 | kN | assumption | Main compression force setpoint. |
| spray_rate_g_min | 80.0 | g/min | assumption | Coating spray rate. |
| pan_temp_C | 42.0 | C | assumption | Coating pan exhaust temperature. |
| calibration_interval_days | 180 | days | assumption | Instrument calibration interval. |
| punch_inspection_interval_batches | 40 | batches | assumption | Tooling inspection interval. |

Model coefficients in `process.py` (Heckel K and A, Ryshkewitch sigma0 and b, drying rate, Weibull td scaling, blend-RSD decay) are assumptions tuned so that fault-free batches sit inside the limits; see `results/validation.json`. They are not fitted to any real product.
