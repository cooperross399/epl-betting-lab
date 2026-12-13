"""Replay the props rules on the bought prop prices (reports/props_review.py).

    PYTHONPATH=src python scripts/run_props_review.py

Reads data/processed/historical_market_odds.csv and player_match_logs.csv,
writes data/outputs/props_review.md and prints it. Buys nothing.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from epl_betting_lab.config import OUTPUTS_DIR, PROCESSED_DIR
from epl_betting_lab.providers.espn_player_logs import fetch_understat_shaped_logs
from epl_betting_lab.providers.understat_players import LOG_FIELDS
from epl_betting_lab.reports.props_review import DEFAULT_SPLIT, REPORT_FILENAME, build_props_review, render


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--odds-path", type=Path, default=Path(PROCESSED_DIR) / "historical_market_odds.csv")
    parser.add_argument("--logs-path", type=Path, default=Path(PROCESSED_DIR) / "player_match_logs.csv")
    parser.add_argument("--split", default=DEFAULT_SPLIT)
    parser.add_argument("--espn-seasons", type=int, nargs="*", default=[2024, 2025],
                        help="Build the player logs from ESPN (keyless) when the logs file is missing.")
    args = parser.parse_args()
    if not args.logs_path.is_file() and args.espn_seasons:
        rows: list[dict] = []
        for season in args.espn_seasons:
            result = fetch_understat_shaped_logs(season)
            rows += result.rows
            print(f"Player logs: ESPN season {season}, {result.fetched} match(es), {len(result.rows)} appearance(s).")
        if rows:
            args.logs_path.parent.mkdir(parents=True, exist_ok=True)
            with args.logs_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(LOG_FIELDS))
                writer.writeheader()
                for row in rows:
                    writer.writerow({f: row.get(f, "") for f in LOG_FIELDS})
    for path in (args.odds_path, args.logs_path):
        if not path.is_file():
            print(f"Props review: {path} is missing; nothing measured.")
            return 0
    text = render(build_props_review(odds_path=args.odds_path, logs_path=args.logs_path, split=args.split))
    out = Path(OUTPUTS_DIR)
    out.mkdir(parents=True, exist_ok=True)
    (out / REPORT_FILENAME).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
