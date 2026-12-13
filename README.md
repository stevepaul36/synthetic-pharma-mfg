# Synthetic Pharmaceutical Manufacturing Simulator for Agent Evaluation

> A causal simulator of tablet manufacturing that writes the records a real plant would, with the root cause of every deviation kept as a hidden answer key, so an AI investigator can be scored exactly.

**Live page:** https://synthetic-pharma-mfg.onrender.com · **Interactive demo:** https://synthetic-pharma-mfg.onrender.com/demo.html  
**Project guide (use case, what's built, every module):** [docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md)  
**Design plan:** [docs/GUIDEBOOK.md](docs/GUIDEBOOK.md) · **Parameter sources:** [docs/PARAMETERS.md](docs/PARAMETERS.md)  
**Status:** MVP done (simulator, 10 fault types, 50-case benchmark, two baseline investigators). Next: an LLM investigator agent.

## Results

| | Result |
|---|---|
| Fault-free batches passing every check | **500 / 500** |
| Faults that raise a deviation | 8 of 10 types in every campaign; coarse API lot 95%, trainee short blend 90% (intermittent by design) |
| False alarms before fault onset | **0** in 400 campaigns |
| Rule-based investigator, root cause correct | **98%** (95% CI 94–100%) on 50 cases, citing the proving document |
| Naive "blame the last change", entity correct | **46%** (95% CI 32–60%) |

![Root-cause accuracy by fault](results/rca_by_fault.png)

**How to read this.** I wrote the rule-based investigator knowing how the simulator works, so its 98% shows the cases are *solvable from the documents alone*. It is a ceiling, not a claim about AI. The naive investigator is the floor: the distractors (an overdue but accurate instrument, an in-spec lot change, a supervised trainee) are designed to catch "the last thing that changed". An LLM agent will be scored between the two.

**Known failure mode.** In one case the press drifted before the first deviation, so the investigator's "normal" baseline was already contaminated and it found no cause. Real investigations hit the same problem; trend-based onset detection is a planned improvement.

## What is simulated

```
dispense -> blend -> wet granulate -> fluid-bed dry -> compress -> film coat -> QC release
```

- **Physics:** published model forms (Lewis drying, Heckel compaction, Ryshkewitch-Duckworth strength, Fell-Newton breaking force, Weibull dissolution) with assumed coefficients.
- **Release tests:** assay, USP <905> content uniformity (acceptance value, L1), USP <711> dissolution stage S1, USP <1216> friability, plus in-process checks.
- **World model:** six instruments with hidden bias and calibration records, material lots with certificates of analysis, operators with training records.
- **Ten faults** across equipment, materials and people; each changes the world, never the results directly.
- **Documents per case:** batch records, QC reports, deviation reports, equipment logbooks, CoAs, training records. The answer key is kept separately.

Every number is labelled in [docs/PARAMETERS.md](docs/PARAMETERS.md) as a USP spec, a published model form, or my own assumption.

## Reproduce

```bash
python -m venv .venv && . .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q                     # 5 tests
python -m experiments.run     # writes results/, docs/PARAMETERS.md, site/data.json
```

Runs in about a minute on a laptop; no API keys, no downloads.

## Layout
```
src/synthetic_pharma_mfg/
  params.py        parameters + honest source labels
  world.py         equipment, lots, operators (hidden truth vs records)
  process.py       six unit operations + QC release + spec checks
  faults.py        fault library
  campaign.py      10-batch scenarios, distractors, documents, answer key
  investigator.py  rule-based and naive investigators (documents only)
  benchmark.py     scenario set, scoring, bootstrap CIs
experiments/run.py reproduce everything
site/              project page + interactive demo (Render static site)
```

## Attribution
Independent project by Allwin Steve Paul J. Inspired by the public abstract of University of Toronto MScAC project 1513 (partner: Katalyze AI), which simulated a biologics process; this project simulates oral solid-dose tablets and shares no data, code or results with it. Not affiliated with or endorsed by Katalyze AI.
