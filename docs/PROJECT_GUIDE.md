# Project guide: use case, what is built, and how each module works

This guide explains the finished MVP. [GUIDEBOOK.md](GUIDEBOOK.md) is the design plan; this document describes what actually exists in the code today.

---

## 1. The use case

### The problem in a real plant
In regulated manufacturing (pharma, food, chemicals), every result outside its specification opens a **deviation**. Someone must investigate it and name a **root cause** before the batch can be released or rejected. Investigators work from the plant's paperwork: batch records, lab results, equipment logbooks, supplier certificates and training records. The work is slow, repetitive and expensive, so it's an obvious target for AI agents.

### Why a simulator is needed
To know whether an AI investigator is any good, you need cases where the **true cause is known**. Real plants can't provide that:
- Their records are confidential and never leave the company.
- Even internally, the "true" cause is only what the human investigator concluded, and that can be wrong.
- There are too few cases of each fault type to measure accuracy properly.

### What this project provides
A simulator of a tablet factory that:
1. **makes** batches with a cause-and-effect model of each process step,
2. **breaks** them on purpose with one of ten realistic faults,
3. **writes** the paperwork a real plant would hold, including misleading but harmless events,
4. **hides** the true cause in a separate answer key,
5. **scores** any investigator, human, rule-based or AI, against that key.

### Who would use it
| User | How |
|---|---|
| A company building AI investigation agents (the original project's partner works in this space) | Benchmark agent versions before trying them on confidential data |
| A quality team | Train new investigators on realistic cases with known answers |
| A data-science team | Test process-monitoring and anomaly-detection methods on labelled faults |
| Me, in interviews | Show causal modelling, careful evaluation design and honest reporting in one project |

---

## 2. What is done

| Milestone | Status | Where |
|---|---|---|
| Six-step process model + QC release tests | Done | `process.py` |
| Parameters with honest source labels | Done | `params.py`, [PARAMETERS.md](PARAMETERS.md) |
| World model: instruments, lots, operators | Done | `world.py` |
| 10 fault types + distractors | Done | `faults.py`, `campaign.py` |
| Plant document generator + hidden answer key | Done | `campaign.py` |
| Rule-based and naive investigators | Done | `investigator.py` |
| 50-case benchmark with bootstrap CIs | Done | `benchmark.py` |
| Validation + detection experiments | Done | `experiments/run.py`, `results/` |
| Tests (5) | Done | `tests/test_sim.py` |
| Interactive puzzle demo | Done | `site/demo.html` |
| LLM investigator agent | **Not started** (next milestone) | — |
| Trend-based onset detection | **Not started** | — |
| Tennessee Eastman validation | **Not started** | — |

### Results
| Check | Result |
|---|---|
| Fault-free batches passing every test (500 simulated) | **500 / 500** |
| Fault campaigns that raise a deviation (40 per fault) | 100% for 8 faults; 95% coarse drug lot; 90% trainee short blend |
| False alarms before the fault starts (400 campaigns) | **0** |
| Rule-based investigator: correct root cause (50 cases) | **98%** (95% CI 94–100%) |
| Rule-based investigator: cites the proving document | **98%** (94–100%) |
| Rule-based investigator: first deviation = true onset | **92%** (84–98%); the fault sometimes starts a batch or two before anything fails |
| Naive "blame the last change": correct entity | **46%** (32–60%); 0% correct cause, because it doesn't reason about causes |

**What these numbers mean.** The rule-based investigator was written by someone who knows the simulator, so 98% is a **ceiling**: proof that the cases can be solved from the documents alone. The naive investigator is a **floor**. A real AI agent should land between the two, and measuring that gap is the point of the benchmark.

---

## 3. How it works end to end

```mermaid
flowchart TB
  subgraph Setup
    P[params.py<br/>specs, model forms, setpoints] --> W[world.py<br/>instruments · lots · operators]
  end
  subgraph Campaign["campaign.py: one case = 10 batches"]
    W --> F[faults.py<br/>inject 1 fault at a random batch]
    W --> X[distractors<br/>overdue-but-accurate instrument,<br/>in-spec lot change, supervised trainee]
    F --> B[process.py<br/>run each batch through 6 steps + QC]
    X --> B
    B --> D[documents<br/>batch records · QC · deviations ·<br/>logbooks · CoAs · training records]
    F --> K[(answer key<br/>kept separate)]
  end
  D --> I[investigator.py<br/>rule-based · naive · future LLM agent]
  I --> S[benchmark.py<br/>compare with answer key,<br/>bootstrap 95% CIs]
  K --> S
  S --> R[experiments/run.py<br/>results/ · figure · site/data.json]
  R --> UI[site/demo.html<br/>interactive puzzle]
```

**The key design rule:** a fault never edits a test result. It only changes the hidden state of the world, such as an instrument's true error or a lot's real potency, and the physics carries the effect downstream. Instruments keep reporting their setpoints, as a drifting sensor would. Faults show up only where a real plant would see them: independent probes, in-process checks, lab tests and paperwork.

---

## 4. The modules

### `params.py`: what the numbers are and where they come from
- `Param(name, value, unit, kind, source)`: every number carries a label:
  - **spec**: a USP acceptance rule (content uniformity <905>, friability <1216>),
  - **model**: a published equation form (Heckel, Ryshkewitch-Duckworth, Fell-Newton, Lewis drying, Weibull dissolution),
  - **assumption**: a plausible value I chose (setpoints, product limits, coefficients).
- `PRODUCT`: a hypothetical 100 mg tablet, 400 mg total weight, 10 mm diameter, 200,000 tablets per batch.
- `Setpoints`: the recipe (blend time, binder water, dryer temperature, compression force, spray rate).
- `experiments/run.py` turns this list into [PARAMETERS.md](PARAMETERS.md), so the documentation can't drift from the code.

### `world.py`: the factory's hidden truth vs its records
- `Equipment`: six instruments (balance, blender, binder pump, dryer, press, coating pump). Each has a **hidden** `bias` and **visible** calibration dates; the press also tracks punch wear and batches since its last inspection.
- `Lot`: material lots (drug, MCC, lactose, binder). Each has **true** potency, moisture and particle size, plus a **certificate of analysis**, which can be out of date.
- `Operator`: roster with shift and experience.
- `default_world(rng)`: builds a healthy plant, with every instrument in calibration and normal lots.

### `process.py`: the six steps and the lab
| Function | Step | What drives the output | What a fault can change |
|---|---|---|---|
| `dispense` | Weigh the drug, corrected for lot assay | Balance error × lot's true potency → real drug content | Balance bias (F01), degraded lot (F02) |
| `blend` | Pre-blend | Blend uniformity worsens with coarse particles and short blend time | Coarse lot (F03), trainee short blend (F04) |
| `granulate` | Wet granulation | More binder water → bigger granules | Pump over-delivery (F06) |
| `dry` | Fluid-bed drying (Lewis model) | Air temperature, granule size and excipient moisture → final moisture (LOD); separate exhaust probe | Sensor drift (F05), wet excipient (F10) |
| `compress` | Tableting (Heckel + Ryshkewitch + Fell-Newton) | Real force → porosity → strength → hardness; punch wear → weight spread | Force drift (F07), worn punches (F08) |
| `coat` | Film coating | Real spray rate → coat weight gain, defects, pan cooling | Coating pump over-delivery (F09) |
| `qc_release` | Lab release | Assay (20 tablets), USP <905> acceptance value (10 tablets), Weibull dissolution at 30 min (6 tablets, stage S1) | Effects of every upstream fault |
| `check_specs` | Pass/fail | Compares results with `SPECS` (release + in-process limits) | — |
| `run_batch` | Whole batch | Chains the steps; returns the **visible record** and, separately, the **hidden truth** | — |

### `faults.py`: the ten failure modes
| ID | Fault | What actually changes | What fails | Where the proof is |
|---|---|---|---|---|
| F01 | Balance drifts high | Balance adds 6–8% more drug than recorded | Assay high | Balance logbook: calibration overdue |
| F02 | Degraded drug lot | Lot potency ~92–93%, but the certificate still says ~99.5% | Assay low | Certificate: retest date passed |
| F03 | Coarse drug lot | Particle size 210–240 µm (in supplier spec ≤ 250) | Content uniformity | Certificate: d50; lot changed at onset |
| F04 | Trainee short blend | Unqualified operator blends ~3 min instead of 12 on some batches | Content uniformity (intermittent) | Batch record blend time; training record |
| F05 | Dryer sensor drift | Air 12–15 °C cooler than displayed | Moisture (LOD) high | Exhaust probe drops; dryer logbook overdue |
| F06 | Binder pump over-delivers | +20–25% water | Granule size high | Pump logbook overdue |
| F07 | Press force drift | +35–45% real force | Hardness high, dissolution fails | Press logbook overdue |
| F08 | Worn punches | Fill weight spread rises | Tablets outside ±5% weight | Press logbook: 61+ batches since punch inspection (limit 40) |
| F09 | Coating pump over-delivers | +38–45% spray | Coat gain high, sticking defects | Coater exhaust drops; pump logbook overdue |
| F10 | Wet excipient lot | MCC moisture 7.4–7.9% (in supplier spec ≤ 8%) | Moisture (LOD) high | Certificate: moisture; lot changed at onset |

Pairs that look alike on purpose, so an investigator must check evidence rather than the symptom alone:
- **F05 vs F10:** both make granules wet; only the dryer fault cools the exhaust probe.
- **F03 vs F04:** both break content uniformity; one is a lot, the other a person.
- **F07 vs F08:** both happen on the press; one is a calibration problem, the other worn tooling.

### `campaign.py`: building one case
`make_scenario(fault_id, seed)`:
1. Builds a healthy world and picks a random onset batch (4th to 8th of 10).
2. Adds **distractors**: two other instruments made overdue but still accurate, an in-spec lot change on a random batch, and sometimes a supervised trainee.
3. Runs 10 batches, injecting the fault at onset.
4. Writes the documents (below) and the answer key `{fault, entity, onset_batch}`.

Documents per case (~40):
| Prefix | Document |
|---|---|
| `BR-` | Batch record: lots, operator, recipe readings, probe readings, in-process checks |
| `QC-` | QC release report: assay, uniformity, dissolution |
| `DEV-` | Deviation report: which tests failed; cause "under investigation" |
| `LOG-` | Equipment logbook: calibration dates, overdue status, punch inspections |
| `COA-` | Certificate of analysis for every lot ever used |
| `TRN-` | Operator training record |

Same seed → identical case, so everything is reproducible.

### `investigator.py`: two baselines that read documents only
- **`rule_based`**
  1. Finds the first deviation and treats the earlier batches as "normal".
  2. Computes how far each metric moved (a z-score against normal).
  3. Generates hypotheses from the symptoms: assay high → balance; LOD high → dryer sensor or wet lot; and so on.
  4. Scores each hypothesis by corroborating evidence: overdue calibration, a lot change at onset, a certificate value, a probe shift, operator training.
  5. Returns the top cause, the entity, the evidence documents and the full ranking.
- **`naive`**: blames whatever changed most recently before the first deviation. This is the shortcut the distractors are built to catch.

### `benchmark.py`: fair scoring
- `build`: 5 cases per fault (50 total). Cases where the fault never caused a deviation are skipped, because there would be nothing to investigate.
- `score`: four checks per case: right **cause**, right **entity**, right **onset batch**, proving **evidence** cited.
- `ci`: bootstrap 95% confidence interval (2,000 resamples).

### `experiments/run.py`: reproduce everything
One command, `python -m experiments.run`, about a minute on a laptop:
- `validation()`: 500 fault-free batches → `results/validation.json`
- `detection()`: 40 campaigns per fault → `results/detection.json`
- the benchmark → `results/benchmark.json` and `results/rca_by_fault.png`
- `parameters_md()` → `docs/PARAMETERS.md`
- `site_data()` → `site/data.json`, one example case per fault, for the demo

### `tests/test_sim.py`
Determinism; healthy batches pass; no deviation before the fault starts; the answer key never appears in the documents; the rule-based investigator solves clear cases.

### `site/`
- `index.html`: project page with results.
- `demo.html` + `data.json`: the puzzle. Pick a numbered case, follow the trend from the first failed test, read the documents, then reveal both investigators' verdicts and the answer key. No libraries; plain JavaScript and SVG.

---

## 5. How to extend it

| To… | Do this |
|---|---|
| Add a fault | Add an entry to `FAULTS` and a branch to `apply_fault` that changes the world (not results), then a hypothesis in `rule_based` |
| Add an investigator | Write `def my_agent(scn) -> {fault, entity, onset_batch, evidence}` that reads only `scn["documents"]`, then pass it to `benchmark.score` |
| Plug in an LLM agent (next milestone) | Give the model the document index, a tool to open documents, and the fault list; cache every call; score with `benchmark.score` |
| Change the product | Edit `PRODUCT`, `Setpoints` and limits in `params.py`; re-run validation until healthy batches pass |

---

## 6. Limits, stated plainly
- Simulated data: the model forms are published, but the **coefficients are assumptions**, not fitted to a real product.
- One fault per case; real investigations can involve several causes at once.
- Documents are structured templates; real records are messier (handwriting, free text, missing fields).
- The rule-based investigator is a ceiling written with knowledge of the simulator, not an AI result.

---

## 7. Two-minute interview walkthrough
1. **Problem:** AI investigators can't be evaluated without cases whose true cause is known, and real records are confidential.
2. **Build:** a causal simulator of tablet manufacturing (published equation forms, USP release rules) with ten realistic faults that change only hidden state, so the effects emerge downstream.
3. **Evaluation design:** distractors that look like causes, lookalike fault pairs, and an answer key kept apart from the documents.
4. **Result:** healthy batches 500/500 pass; no false alarms; a knowledgeable rule-based investigator scores 98%, while "blame the last change" scores 46%. The benchmark separates real reasoning from shortcuts.
5. **Next:** score an LLM agent between that floor and ceiling, and add trend-based onset detection for drifts that start before the first failure.
