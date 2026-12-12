# Guidebook — Synthetic Pharmaceutical Manufacturing Simulator for Agent Evaluation

_Living design doc. Update it as each milestone lands._

## 1. Problem
Every out-of-range deviation in pharma manufacturing requires a root-cause investigation. AI agents for this need evaluation data with known causes, but real batch records are confidential and the ground truth is rarely certain.

## 2. Goal and success criteria
Build a structural causal model of a biologics process (cell culture → harvest → purification → fill), calibrated to published literature and public data, with a world model of people, equipment and materials. Inject faults, propagate their effects, and emit realistic documents (batch records, maintenance logs, deviation reports) while withholding the seeded cause for scoring.

**Done means:** every milestone below is merged, results in `results/` are reproducible from one command, and the project page shows real numbers with confidence intervals.

## 3. Architecture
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

## 4. Components
| Component | Responsibility |
|---|---|
| Process SCM | Equations per unit operation, inputs = previous step outputs + exogenous noise. |
| World model | Personnel, equipment calibration, raw-material lots that faults can travel through. |
| Fault library | Documented faults with literature-backed downstream signatures. |
| Document writer | Templates + LLM paraphrase for realistic records; ground truth never leaks. |
| RCA benchmark | Agent tasks, scoring rubric, and a baseline agent. |

## 5. Data (public only)
- Published cell-culture growth/metabolism models and lot statistics from papers and regulatory filings (FDA, EMA public docs).
- Public industrial process datasets (e.g. IndPenSim penicillin simulation) for calibration checks.

## 6. Evaluation
- Calibration: simulated release tests vs published means/SDs
- Plausibility review checklist
- Agent RCA accuracy and evidence quality on the generated benchmark

Conventions shared across all my projects:
- Repeat each run (≥3 seeds or resamples) and report 95% confidence intervals.
- Log tokens, dollars and latency for every LLM call.
- Any LLM judge gets a human-labelled calibration sample and an agreement score.
- One command reproduces every table: `python -m experiments.run --config experiments/<name>.yaml`.

## 7. Milestones
1. **M1** – Process skeleton with 4 unit operations
2. **M2** – Calibration to published values + parameter source table
3. **M3** – World model + fault injection
4. **M4** – Document generator
5. **M5** – RCA benchmark + baseline agent
6. **M6** – Interactive demo: pick a fault, watch it propagate

## 8. Tech stack
Python, NumPy/SciPy, simpy (optional), pydantic, Jinja2 templates, LLM for paraphrase, pytest

## 9. Risks and mitigations
| Risk | Mitigation |
|---|---|
| Public data is easier than the real enterprise setting | Say so plainly; design the pipeline so data swaps in through one loader |
| LLM API cost grows with sweeps | Cache every call by hash; small pilot before full runs; local models where possible |
| Unfair baselines | Change one component at a time; give the baseline the same reranker/budget |

## 10. How this connects to my background
Combines my supply-chain traceability research (IAAI) with my agent-evaluation work; the answer-key design mirrors the deterministic grading in my benchmark suite.

## 11. Interview talking points
- What the bottleneck is and how I measured it, not just which model I used.
- The fairest baseline I could build, and what changed when I made it fair.
- Cost, latency and reliability numbers alongside accuracy.

## 12. Attribution
Inspired by the public abstract of University of Toronto MScAC project 1513 (partner: Katalyze AI). This is an independent re-implementation on public data; it is not affiliated with or endorsed by Katalyze AI.
