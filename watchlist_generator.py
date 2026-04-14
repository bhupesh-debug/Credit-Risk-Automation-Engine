"""
watchlist_generator.py
----------------------
Builds a ranked credit watchlist from model scoring output.

Reads the latest score file from data/scores/, applies tier thresholds,
adds sector breakdown, and outputs a structured watchlist CSV.

Can also pull live scores from the FastAPI endpoint if available.

Usage:
    python watchlist_generator.py
    python watchlist_generator.py --quarter 2024Q1 --threshold 0.40
    python watchlist_generator.py --api http://localhost:8000
"""

import argparse
import logging
import os
from datetime import datetime

import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)


def load_latest_scores(scores_dir: str = "data/scores") -> pd.DataFrame:
    if not os.path.exists(scores_dir):
        raise FileNotFoundError(f"Scores directory not found: {scores_dir}")
    files = sorted([f for f in os.listdir(scores_dir) if f.endswith(".parquet")], reverse=True)
    if not files:
        raise FileNotFoundError("No score files found. Run the scoring pipeline first.")
    path = os.path.join(scores_dir, files[0])
    log.info(f"Loading scores from {path}")
    return pd.read_parquet(path)


def assign_tier(score: float, thresholds: dict) -> str:
    if score >= thresholds["red"]:
        return "🔴 RED"
    elif score >= thresholds["amber"]:
        return "🟡 AMBER"
    return "🟢 GREEN"


def generate_watchlist(
    threshold: float = 0.40,
    quarter: str = None,
    output_path: str = "data/watchlist_current.csv",
) -> pd.DataFrame:

    thresholds = {"red": 0.60, "amber": threshold}

    scores = load_latest_scores()
    if quarter:
        scores = scores[scores["quarter"] == quarter]

    scores["tier"] = scores["score"].apply(lambda x: assign_tier(x, thresholds))
    scores["rank"] = scores["score"].rank(ascending=False, method="first").astype(int)

    watchlist = scores[scores["score"] >= threshold].sort_values("score", ascending=False)
    watchlist["score_pct"] = watchlist["score"].apply(lambda x: f"{x:.1%}")
    watchlist["generated_at"] = datetime.utcnow().isoformat()

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    watchlist.to_csv(output_path, index=False)

    log.info(f"Watchlist: {len(watchlist)} credits (of {len(scores)} total) above {threshold:.0%} threshold")
    log.info(f"  🔴 Red:   {(watchlist['tier'] == '🔴 RED').sum()}")
    log.info(f"  🟡 Amber: {(watchlist['tier'] == '🟡 AMBER').sum()}")
    log.info(f"Saved to {output_path}")

    return watchlist


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--threshold", type=float, default=0.40)
    parser.add_argument("--quarter", default=None)
    parser.add_argument("--output", default="data/watchlist_current.csv")
    args = parser.parse_args()
    generate_watchlist(threshold=args.threshold, quarter=args.quarter, output_path=args.output)
