# Guidebook — Synthetic Pharmaceutical Manufacturing Simulator for Agent Evaluation

_Living design doc. Update it as each milestone lands._

## 0. Status (December 2026)
- [x] **M1** Process skeleton: six unit operations, not four (`process.py`)
- [x] **M2** Parameter-source table with spec / model / assumption labels ([PARAMETERS.md](PARAMETERS.md)); 500/500 fault-free batches pass
- [x] **M3** World model + 10 faults + distractors (`world.py`, `faults.py`, `campaign.py`)
- [x] **M4** Document generator: batch records, QC reports, deviations, logbooks, CoAs, training records
- [x] **M5** RCA benchmark (50 cases) + rule-based (98%) and naive (46%) baselines with bootstrap CIs
- [x] **M6** Interactive demo ([demo.html](https://synthetic-pharma-mfg.onrender.com/demo.html))
- [ ] Stretch: LLM investigator agent (local Qwen3 via Ollama), scored between the naive floor and the rule-based ceiling
- [ ] Stretch: trend-based onset detection (fixes the one rule-based miss)
- [ ] Stretch: Tennessee Eastman validation of the scoring method

Design change from the plan: documents are plain-text templates rather than Jinja2 (one less dependency); Tennessee Eastman moved to stretch.

## 1. The project in plain words
When something goes out of spec in a regulated factory, investigators must find the root cause from batch records, maintenance logs and lab results. AI agents could help, but you can't test them without records where you know the true cause, and real records are confidential. This project builds a simulator that generates realistic manufacturing records from a cause-and-effect model of the process. You can inject a fault (a mis-calibrated scale, a bad raw-material lot, a tired operator) and the simulator keeps the true cause as an answer key, so an agent's investigation can be scored exactly.

## 2. What I'm building
Build a structural causal model of oral solid-dose tablet manufacturing (dispensing → granulation → drying → compression → coating → release testing), calibrated to public literature and regulatory specs, with a world model of people, equipment and materials. Inject faults, propagate their effects, and emit realistic records while withholding the true cause for scoring.

## 3. How my version differs from the original
The original simulated a biologics (cell-culture) process. Mine simulates oral solid-dose tablet manufacturing (dispensing → granulation → drying → compression → coating → release testing), a different and very common process, and validates fault detection on the open Tennessee Eastman chemical-process benchmark.

The original project (University of Toronto MScAC, partner Katalyze AI) is the inspiration only. **Datasets, domain and implementation here are my own choices**, and no results from the original are reused or claimed.

## 4. Approach options
| Option | What it is |
|---|---|
| **Structural causal model (recommended core)** | One function per unit operation: outputs = f(inputs from the previous step, equipment state, material lot, operator, noise). Use plain Python + NumPy, which is fully deterministic with a seed. |
| **World model** | Equipment with calibration drift, material lots with certificates of analysis, an operator roster with shifts. Faults spread through these objects. |
| **Document generator** | Jinja2 templates for batch records, deviation reports, maintenance logs and QC results; optional LLM paraphrase. The answer key is stored separately. |
| **RCA benchmark** | ~50 fault scenarios; score = correct root cause + cited evidence. Baseline: a simple rule-based investigator; optional LLM agent. |

**Recommended path:** Start here: it's pure Python, has no cost and no downloads, and gives a visual demo (pick a fault, watch it propagate) within a week.

## 5. Architecture
```mermaid
flowchart LR
  P[Literature-calibrated<br/>parameters] --> S[Structural causal model<br/>one equation per process step]
  W[World model<br/>operators · equipment · lots] --> S
  F[Fault injector<br/>known root cause] --> S
  S --> D[Document generator<br/>batch records · logs · QC results]
  D --> A[Agent under test<br/>RCA investigation]
  F --> K[(Answer key)]
  A --> E[Scorer<br/>cause found? evidence cited?]
  K --> E
```

| Component | Responsibility |
|---|---|
| Process SCM | Equations per unit operation, inputs = previous step outputs + exogenous noise. |
| World model | Personnel, equipment calibration, raw-material lots that faults can travel through. |
| Fault library | Documented faults with literature-backed downstream signatures. |
| Document writer | Templates + LLM paraphrase for realistic records; ground truth never leaks. |
| RCA benchmark | Agent tasks, scoring rubric, and a baseline agent. |

## 6. Open data
- Parameter ranges from public literature and regulatory guidance (USP/ICH tablet specs such as hardness, friability, dissolution and content uniformity; granulation and drying models from textbooks and papers). Every number gets a citation in a parameter table.
- The Tennessee Eastman Process dataset (open, 20+ labelled fault types), as an external check that the RCA scoring method works on a known benchmark.

Check each dataset's licence before redistributing anything. Keep raw data out of git (`data/raw/` is ignored) and commit only download scripts.

## 7. Zero-cost plan
Free: no API needed for the simulator or the rule-based baseline. An LLM agent baseline is optional (local Ollama).

Shared rules across my projects:
- **Local first.** Ollama with Qwen3-4B / Llama-3.2-3B (Q4) fits the 6 GB RTX 3060. Install the CUDA build of torch for GPU work.
- **Free tiers second.** Gemini API free tier or OpenRouter `:free` models, with a hard cap on calls in code. Check current free-tier limits before a run.
- **Cache every LLM call** (hash of model + prompt → response on disk), so reruns cost nothing.
- **Pilot first**: 20 questions end to end before any full run.

## 8. How it's measured
- Calibration: simulated release tests vs published means/SDs
- Plausibility review checklist
- Agent RCA accuracy and evidence quality on the generated benchmark

Conventions:
- Repeat runs (≥3 seeds or bootstrap resamples) and report 95% confidence intervals.
- Log tokens and latency for every model call.
- Any LLM judge gets a human-checked sample and an agreement score.
- One command reproduces every table: `python -m experiments.run --config experiments/<name>.yaml`.

## 9. Scope and timeline (about 5 working days)
**MVP, the version I show companies:** Simulator with 6 unit operations, a parameter-source table, 10 fault types, generated documents and a scored rule-based RCA baseline, plus an interactive page.

**Stretch, only if time remains:** LLM investigator agent and its score; Tennessee Eastman validation.

Full milestone list:
1. **M1** – Process skeleton with 4 unit operations
2. **M2** – Calibration to published values + parameter source table
3. **M3** – World model + fault injection
4. **M4** – Document generator
5. **M5** – RCA benchmark + baseline agent
6. **M6** – Interactive demo: pick a fault, watch it propagate

## 10. Tech stack
Python, NumPy/SciPy, simpy (optional), pydantic, Jinja2 templates, LLM for paraphrase, pytest

## 11. Risks and mitigations
| Risk | Mitigation |
|---|---|
| Open data is easier than a real enterprise setting | Say so plainly; one loader interface so other data swaps in |
| Free-tier limits or rate limits | Cache, pilot small, local model as fallback |
| Unfair baselines | Change one component at a time; give baselines the same reranker/budget |
| Running out of time | Ship the MVP first; stretch goals are optional |

## 12. How this connects to my background
Combines my supply-chain traceability research (IAAI) with my agent-evaluation work; the answer-key design mirrors the deterministic grading in my benchmark suite.

## 13. Interview talking points
- What the bottleneck was and how I measured it, not just which model I used.
- The fairest baseline I could build, and what changed when I made it fair.
- Cost, latency and reliability alongside accuracy.
- What I'd do with the company's real data, and why my open-data result is still informative.

## 14. Attribution
Inspired by the public abstract of University of Toronto MScAC project 1513 (partner: Katalyze AI). This is an independent implementation on different open data; it is not affiliated with or endorsed by Katalyze AI.
