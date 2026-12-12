# Synthetic Pharmaceutical Manufacturing Simulator for Agent Evaluation

> A causal simulator that writes the batch records a real plant would — with the root cause of every deviation kept as an answer key.

**Live page:** https://synthetic-pharma-mfg.onrender.com
**Guidebook:** [docs/GUIDEBOOK.md](docs/GUIDEBOOK.md)
**Status:** architecture and plan done; implementation in progress.

## Problem
Every out-of-range deviation in pharma manufacturing requires a root-cause investigation. AI agents for this need evaluation data with known causes, but real batch records are confidential and the ground truth is rarely certain.

## Goal
Build a structural causal model of a biologics process (cell culture → harvest → purification → fill), calibrated to published literature and public data, with a world model of people, equipment and materials. Inject faults, propagate their effects, and emit realistic documents (batch records, maintenance logs, deviation reports) while withholding the seeded cause for scoring.

## Repository layout
```
docs/GUIDEBOOK.md   architecture, data, evaluation plan, milestones
site/index.html     project page served on Render (static)
src/                implementation (added milestone by milestone)
experiments/        configs and run scripts
results/            outputs, tables and figures
render.yaml         Render static-site blueprint
```

## Quick start
```bash
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
```

## Attribution
Independent re-implementation by Allwin Steve Paul J, using public data only. Inspired by the public abstract of University of Toronto MScAC project 1513 (partner: Katalyze AI). Not affiliated with or endorsed by Katalyze AI or the original project team.
