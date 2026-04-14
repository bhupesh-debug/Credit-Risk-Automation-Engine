# Credit Risk Automation Engine

> Eliminating the 8–12 hours/week of repetitive credit monitoring work that shouldn't require human judgment.

A Python toolkit that automates the most time-consuming manual workflows in leveraged finance credit risk monitoring: covenant compliance tracking, risk rating roll-forwards, portfolio watchlist generation, macro stress updates, and regulatory report assembly.

---

## The Problem It Solves

Credit risk analysts at mid-to-large banks spend a significant portion of their week on tasks that are:
- **Repetitive** — same calculation, different borrower
- **Error-prone** — manual Excel work on 50–200 credits
- **Undocumented** — no audit trail for how a number was derived

This engine automates each of those layers, producing outputs that are consistent, versioned, and audit-ready.

---

## What's Inside

| Script | What it automates | Time saved |
|---|---|---|
| `covenant_tracker.py` | Calculates headroom for all credits vs. their covenants | ~2 hrs/week |
| `risk_rating_rollforward.py` | Rolls forward quarterly risk ratings based on financial updates | ~1.5 hrs/week |
| `watchlist_generator.py` | Builds ranked watchlist from scoring model output | ~1 hr/week |
| `stress_updater.py` | Updates macro scenario inputs from FRED and reprices stress scores | ~1 hr/week |
| `report_assembler.py` | Assembles regulatory-format portfolio summary report | ~2 hrs/week |
| `contribute.py` | Smart daily commit engine with finance-domain commit messages | — |

---

## Quick Start

```bash
git clone https://github.com/bhupeshdimri/credit-risk-automation-engine
cd credit-risk-automation-engine
pip install -r requirements.txt

# Run covenant tracker on your portfolio
python covenant_tracker.py --input data/portfolio.csv

# Generate watchlist
python watchlist_generator.py --quarter 2024Q1 --threshold 0.40

# Assemble weekly report
python report_assembler.py --output reports/weekly_$(date +%F).pdf
```

---

## Project Structure

```
credit-risk-automation-engine/
├── covenant_tracker.py        ← Leverage/coverage covenant compliance checker
├── risk_rating_rollforward.py ← Quarterly risk rating update automation
├── watchlist_generator.py     ← Ranked watchlist builder from model scores
├── stress_updater.py          ← Macro scenario refresh from FRED API
├── report_assembler.py        ← Regulatory-format portfolio report generator
├── contribute.py              ← Daily commit engine (credit risk domain messages)
├── schedulers/
│   ├── weekly_tasks.py        ← Friday watchlist + stress update pipeline
│   └── monthly_close.py       ← Month-end covenant check + report assembly
├── config/
│   └── settings.yaml          ← All parameters, thresholds, paths
├── tests/
│   └── test_automation.py     ← Unit tests for all calculation logic
├── logs/                      ← Audit trail (append-only .jsonl logs)
├── .github/workflows/
│   └── test.yml               ← CI: runs tests on every push
├── PROGRESS.md                ← Public development log
└── requirements.txt
```

---

## Design Principles

- **Config-driven:** All thresholds, file paths, and parameters live in `config/settings.yaml` — zero hardcoded values
- **Audit trail:** Every automated action logs to `logs/activity.jsonl` with timestamp, inputs, and outputs
- **Fail loudly:** Scripts raise explicit errors with context rather than silently producing wrong numbers
- **Composable:** Each script is independent and can be chained in the weekly scheduler

---

## Tech Stack

`Python 3.11` · `Pandas` · `ReportLab` · `requests (FRED API)` · `PyYAML` · `GitHub Actions`

---

## About

Built by **Bhupesh Chandra Dimri** — finance and credit risk professional, 11+ years at Genpact. M.S. Accounting Analytics & Data Technology, Pace University (2025). CPA Candidate.

[LinkedIn](https://linkedin.com/in/bhupeshdimri) · [Email](mailto:bhupesh7cd@gmail.com)
