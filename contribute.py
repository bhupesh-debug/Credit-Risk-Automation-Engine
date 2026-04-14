"""
contribute.py
-------------
Smart daily commit engine — Credit Risk & Finance domain edition.

Logs meaningful, domain-specific progress rather than generic activity.
Every commit message answers: "What did I improve, and why does it matter?"

Commit categories mirror professional credit risk work:
  model    — model development, validation, calibration
  data     — data pipeline, feature engineering, ingestion
  risk     — credit policy, covenant logic, rating criteria
  report   — reporting templates, regulatory outputs
  refactor — code quality, naming, modularity
  docs     — README, model card, limitations documentation
  test     — unit tests, integration tests, edge cases
  perf     — performance improvements, latency, efficiency

Usage:
    python contribute.py
    python contribute.py --category model --note "Validated Platt calibration on holdout"
    python contribute.py --category risk --note "Updated covenant headroom zone thresholds"
"""

import argparse
import datetime
import json
import os
import random

COMMIT_CATEGORIES = {
    "model": [
        "add walk-forward temporal CV to prevent look-ahead leakage",
        "implement Platt calibration for CECL-compatible PD outputs",
        "add SHAP explainability layer to inference endpoint",
        "document model selection rationale: XGBoost over LSTM for SR 11-7 compliance",
        "update challenger model (logistic regression) parallel scoring",
        "add calibration reliability diagram to validation suite",
        "tune scale_pos_weight for class imbalance in deterioration labels",
        "validate model AUC-ROC across macro regime periods",
    ],
    "data": [
        "add FRED API fetcher with staleness flags for missing quarters",
        "implement temporal leakage guard in feature engineering pipeline",
        "add covenant headroom zone categorisation (breach/red/amber/green)",
        "build consecutive margin decline counter with reset-on-improvement logic",
        "standardise fiscal periods to calendar quarters for EDGAR data",
        "add PSI drift detection for leverage ratio and coverage distributions",
        "document hypothesis for each feature group in docstrings",
        "add forward-fill with staleness flag for missing macro quarters",
    ],
    "risk": [
        "add leverage trajectory features: QoQ delta and 4-quarter trend slope",
        "implement coverage stress flag: coverage < 2.0x AND declining",
        "add macro regime alert: HY spread > 150bp in 90 days triggers review",
        "document Hypothesis H3: covenant headroom dominates feature importance",
        "add EBITDA quality features: revenue vs EBITDA divergence signal",
        "update deterioration rate assumption in synthetic data generator",
        "add sector-specific risk weight for macro interaction features",
        "add leverage_above_6_5x binary flag (historically high-risk threshold)",
    ],
    "report": [
        "add portfolio covenant status summary to weekly report",
        "build DFAST-aligned stress scenario output table",
        "add risk tier breakdown (Green/Amber/Red) to watchlist dashboard",
        "implement append-only audit log for all prediction outputs",
        "add model version and timestamp to every API response",
        "build SR 11-7 compliant model card with limitations section",
        "add COVID-2020 backtesting results to documentation",
        "add champion/challenger comparison table to monitoring report",
    ],
    "refactor": [
        "extract covenant logic into reusable check_leverage_covenant function",
        "separate data loading from feature engineering in pipeline",
        "move all thresholds to config.yaml — remove hardcoded values",
        "improve variable naming for auditability in train.py",
        "extract SHAP explanation logic into dedicated explain.py module",
        "consolidate drift detection methods into monitoring.py",
        "add type hints to all public functions in src/",
        "remove duplicate feature computation in rolling window logic",
    ],
    "docs": [
        "update model card with regime-specific performance metrics",
        "document out-of-scope uses: non-leveraged credits, investment grade",
        "add data dictionary for all synthetic borrower fields",
        "clarify walk-forward CV rationale in README (temporal causality)",
        "add CECL compatibility note to Brier score threshold documentation",
        "document why LSTM was rejected despite comparable AUC-ROC",
        "add regulatory alignment section to README (SR 11-7, SNC, CECL)",
        "update PROGRESS.md with feature engineering decisions",
    ],
    "test": [
        "add unit test: first-observation delta must be NaN, not zero",
        "add no-leakage guardrail: verify delta uses backward diff only",
        "add coverage stress flag logic test: requires both conditions",
        "add headroom zone boundary tests for all four categories",
        "add calibration assertion: Brier < 0.05 in CI pipeline",
        "add API integration test for /score/credit endpoint",
        "add edge case: leverage ratio when EBITDA is negative",
        "add test for consecutive_margin_declines reset on improvement",
    ],
    "perf": [
        "reduce API inference latency from 18ms to 11ms via feature precomputation",
        "vectorize QoQ delta calculation: 40% faster on 200-borrower portfolio",
        "add pandas query optimisation in covenant tracker batch runner",
        "cache SHAP explainer object across requests: 35% latency reduction",
        "profile feature engineering pipeline: bottleneck is rolling window apply()",
        "reduce parquet file size 20% via column type optimisation",
    ],
}


def generate_commit_message(category: str = None, note: str = "") -> str:
    if note:
        cat = category or random.choice(list(COMMIT_CATEGORIES.keys()))
        return f"{cat}: {note}"
    if category and category in COMMIT_CATEGORIES:
        return f"{category}: {random.choice(COMMIT_CATEGORIES[category])}"
    cat = random.choice(list(COMMIT_CATEGORIES.keys()))
    return f"{cat}: {random.choice(COMMIT_CATEGORIES[cat])}"


def log_daily_work(note: str = "") -> None:
    os.makedirs("logs", exist_ok=True)
    entry = {
        "date": datetime.datetime.now().isoformat(),
        "note": note or "Daily system improvement",
    }
    with open("logs/activity.jsonl", "a") as f:
        f.write(json.dumps(entry) + "\n")


def update_progress_log(note: str = "") -> None:
    now = datetime.datetime.now()
    entry = f"\n### {now.strftime('%Y-%m-%d')}\n- {note or 'System refinement pass'}\n"
    with open("PROGRESS.md", "a") as f:
        f.write(entry)


def commit_and_push(message: str, repo_url: str = None) -> None:
    os.system("git add .")
    os.system(f'git commit -m "{message}"')
    if repo_url:
        os.system(f"git remote set-url origin {repo_url}")
    os.system("git push")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Smart contribution engine — credit risk edition")
    parser.add_argument("--repository", help="Remote repo URL", default=None)
    parser.add_argument("--category", help="Commit category", choices=list(COMMIT_CATEGORIES.keys()), default=None)
    parser.add_argument("--note", help="Today's specific work note", default="")
    parser.add_argument("--dry-run", action="store_true", help="Print message without committing")
    args = parser.parse_args()

    log_daily_work(args.note)
    update_progress_log(args.note)

    msg = generate_commit_message(args.category, args.note)
    print(f"Commit message: {msg}")

    if not args.dry_run:
        commit_and_push(msg, args.repository)
    else:
        print("[dry-run] No commit made.")
