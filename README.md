# Synthetic Pharmaceutical Manufacturing Simulator for Agent Evaluation

> A causal simulator that writes the batch records a real plant would — with the root cause of every deviation kept as an answer key.

**Live page:** https://synthetic-pharma-mfg.onrender.com
**Guidebook:** [docs/GUIDEBOOK.md](docs/GUIDEBOOK.md)
**Status:** architecture and plan done; implementation in progress.

## What this project is
When something goes out of spec in a regulated factory, investigators must find the root cause from batch records, maintenance logs and lab results. AI agents could help, but you can't test them without records where you know the true cause, and real records are confidential. This project builds a simulator that generates realistic manufacturing records from a cause-and-effect model of the process. You can inject a fault (a mis-calibrated scale, a bad raw-material lot, a tired operator) and the simulator keeps the true cause as an answer key, so an agent's investigation can be scored exactly.

## How my version differs from the original
The original simulated a biologics (cell-culture) process. Mine simulates oral solid-dose tablet manufacturing (dispensing → granulation → drying → compression → coating → release testing), a different and very common process, and validates fault detection on the open Tennessee Eastman chemical-process benchmark.

## Plan
Start here: it's pure Python, has no cost and no downloads, and gives a visual demo (pick a fault, watch it propagate) within a week.

**First deliverable (MVP):** Simulator with 6 unit operations, a parameter-source table, 10 fault types, generated documents and a scored rule-based RCA baseline, plus an interactive page.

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
Independent project by Allwin Steve Paul J on different open data. Inspired by the public abstract of University of Toronto MScAC project 1513 (partner: Katalyze AI). Not affiliated with or endorsed by Katalyze AI or the original project team.
