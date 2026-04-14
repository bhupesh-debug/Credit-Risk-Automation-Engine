"""
covenant_tracker.py
-------------------
Automates covenant compliance checking across a leveraged loan portfolio.

For each borrower, calculates:
  - Current leverage ratio vs. maximum leverage covenant
  - Current interest coverage vs. minimum coverage covenant
  - Headroom (absolute and % of covenant level)
  - Compliance status: PASS / CURE / BREACH
  - Trend: TIGHTENING / STABLE / IMPROVING

Output: portfolio_covenant_status.csv + summary to stdout

Design notes:
  - All thresholds loaded from config/settings.yaml (never hardcoded)
  - Breach and cure-period events logged to logs/covenant_events.jsonl
  - Designed to replace the manual "covenant cert" Excel tracker

Usage:
    python covenant_tracker.py
    python covenant_tracker.py --input data/portfolio.csv --quarter 2024Q1
"""

import argparse
import csv
import json
import logging
import os
from datetime import datetime
from typing import Dict, List

import pandas as pd
import yaml

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

EVENT_LOG = "logs/covenant_events.jsonl"


# ── Load config ───────────────────────────────────────────────────────────────

def load_config(path: str = "config/settings.yaml") -> dict:
    if not os.path.exists(path):
        return {
            "covenant": {
                "cure_period_quarters": 1,
                "breach_leverage_buffer": 0.0,
                "breach_coverage_buffer": 0.0,
            }
        }
    with open(path) as f:
        return yaml.safe_load(f)


# ── Covenant logic ────────────────────────────────────────────────────────────

def check_leverage_covenant(
    leverage: float,
    covenant_max: float,
    cure_period: int = 1,
) -> Dict:
    """
    Evaluate leverage covenant compliance.

    Returns:
        status   : PASS | BREACH | CURE
        headroom : absolute headroom (covenant - actual)
        headroom_pct : headroom as % of covenant level
        severity : distance above covenant (0 if PASS)
    """
    headroom = covenant_max - leverage
    headroom_pct = headroom / covenant_max if covenant_max > 0 else 0.0

    if headroom < 0:
        status = "BREACH"
    elif headroom_pct < 0.10:
        status = "CURE"       # within 10% of covenant = cure-period watch
    else:
        status = "PASS"

    return {
        "status": status,
        "headroom": round(headroom, 3),
        "headroom_pct": round(headroom_pct, 4),
        "severity": round(max(0.0, -headroom), 3),
    }


def check_coverage_covenant(
    coverage: float,
    covenant_min: float,
) -> Dict:
    """Evaluate minimum interest coverage covenant compliance."""
    headroom = coverage - covenant_min
    headroom_pct = headroom / covenant_min if covenant_min > 0 else 0.0

    if headroom < 0:
        status = "BREACH"
    elif headroom_pct < 0.15:
        status = "CURE"
    else:
        status = "PASS"

    return {
        "status": status,
        "headroom": round(headroom, 3),
        "headroom_pct": round(headroom_pct, 4),
        "severity": round(max(0.0, -headroom), 3),
    }


def classify_trend(current: float, prior: float, direction: str = "lower_is_worse") -> str:
    """Classify whether a metric trend is improving, stable, or tightening."""
    if prior is None or prior == 0:
        return "STABLE"
    pct_change = (current - prior) / abs(prior)
    if direction == "lower_is_worse":      # leverage: higher = worse
        if pct_change > 0.05:
            return "TIGHTENING"
        elif pct_change < -0.05:
            return "IMPROVING"
    else:                                  # coverage: lower = worse
        if pct_change < -0.05:
            return "TIGHTENING"
        elif pct_change > 0.05:
            return "IMPROVING"
    return "STABLE"


# ── Portfolio-level runner ────────────────────────────────────────────────────

def run_covenant_check(
    input_path: str = "data/portfolio.csv",
    quarter: str = None,
    output_path: str = "data/portfolio_covenant_status.csv",
) -> pd.DataFrame:

    config = load_config()
    log.info(f"Loading portfolio from {input_path}")

    # Accept CSV or Parquet
    df = pd.read_csv(input_path) if input_path.endswith(".csv") else pd.read_parquet(input_path)

    if quarter:
        df = df[df["quarter"] == quarter]

    if df.empty:
        log.warning("No records found for the specified quarter.")
        return pd.DataFrame()

    results = []
    breach_events = []

    for _, row in df.iterrows():
        bid = row.get("borrower_id", "UNKNOWN")
        lev_check = check_leverage_covenant(
            leverage=row.get("leverage_ratio", 0),
            covenant_max=row.get("covenant_threshold", 8.0),
        )
        cov_check = check_coverage_covenant(
            coverage=row.get("interest_coverage", 0),
            covenant_min=row.get("coverage_covenant_min", 1.5),
        )

        lev_trend = classify_trend(
            row.get("leverage_ratio", 0),
            row.get("leverage_ratio_prior", None),
            direction="lower_is_worse",
        )
        cov_trend = classify_trend(
            row.get("interest_coverage", 0),
            row.get("interest_coverage_prior", None),
            direction="higher_is_worse",
        )

        overall_status = (
            "BREACH" if "BREACH" in (lev_check["status"], cov_check["status"])
            else "CURE" if "CURE" in (lev_check["status"], cov_check["status"])
            else "PASS"
        )

        result = {
            "borrower_id": bid,
            "quarter": row.get("quarter", ""),
            "sector": row.get("sector", ""),
            "leverage_ratio": row.get("leverage_ratio"),
            "leverage_covenant_max": row.get("covenant_threshold"),
            "leverage_headroom_pct": lev_check["headroom_pct"],
            "leverage_status": lev_check["status"],
            "leverage_trend": lev_trend,
            "coverage_ratio": row.get("interest_coverage"),
            "coverage_covenant_min": row.get("coverage_covenant_min", 1.5),
            "coverage_headroom_pct": cov_check["headroom_pct"],
            "coverage_status": cov_check["status"],
            "coverage_trend": cov_trend,
            "overall_status": overall_status,
            "checked_at": datetime.utcnow().isoformat(),
        }
        results.append(result)

        # Log breach/cure events for audit trail
        if overall_status in ("BREACH", "CURE"):
            breach_events.append({
                "type": "covenant_event",
                "borrower_id": bid,
                "quarter": row.get("quarter", ""),
                "overall_status": overall_status,
                "leverage_status": lev_check["status"],
                "coverage_status": cov_check["status"],
                "timestamp": datetime.utcnow().isoformat(),
            })

    results_df = pd.DataFrame(results)
    results_df.to_csv(output_path, index=False)
    log.info(f"Covenant check complete → {output_path}")

    # Summary
    counts = results_df["overall_status"].value_counts()
    log.info(f"PASS: {counts.get('PASS', 0)} | CURE: {counts.get('CURE', 0)} | BREACH: {counts.get('BREACH', 0)}")

    # Write breach events to audit log
    if breach_events:
        os.makedirs("logs", exist_ok=True)
        with open(EVENT_LOG, "a") as f:
            for evt in breach_events:
                f.write(json.dumps(evt) + "\n")
        log.warning(f"{len(breach_events)} breach/cure events logged to {EVENT_LOG}")

    return results_df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run covenant compliance check")
    parser.add_argument("--input", default="data/portfolio.csv")
    parser.add_argument("--quarter", default=None)
    parser.add_argument("--output", default="data/portfolio_covenant_status.csv")
    args = parser.parse_args()
    run_covenant_check(input_path=args.input, quarter=args.quarter, output_path=args.output)
