#!/usr/bin/env python
"""Would the card's five closing-line changes have helped? See reports/clv_review.py.

Reads the card archive, the price feed, the bought historical prices and
Football-Data's history. Buys nothing and changes nothing the card reads.
Writes data/outputs/clv_review.md and prints it.
"""
from __future__ import annotations

import argparse
import traceback
from pathlib import Path

import pandas as pd

from epl_betting_lab.config import OUTPUTS_DIR, PROCESSED_DIR
from epl_betting_lab.reports import clv_review as review


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", default=str(PROCESSED_DIR / "price_feed.csv"))
    parser.add_argument("--odds", default=str(PROCESSED_DIR / "historical_market_odds.csv"))
    parser.add_argument("--bar", type=float, default=None)
    parser.add_argument("--output", default=str(OUTPUTS_DIR / "clv_review.md"))
    args = parser.parse_args()
    notes: list[str] = []
    live = live_market = one_x_two = derived = None

    try:
        from epl_betting_lab.reports.card_scoreboard import load_archived_cards
        from epl_betting_lab.reports.price_feed import load_feed

        cards = load_archived_cards(OUTPUTS_DIR / "archive" / "automated_cards")
        feed = load_feed(Path(args.feed))
        replay = review.live_replay(cards, feed)
        notes.append(f"Live: {len(cards)} archived cards, {len(feed):,} feed rows, {len(replay)} captured picks.")
        if not replay.empty:
            notes.append(f"Picks with a fair price at pick time: {int(replay['fair_at_pick'].notna().sum())}.")
            notes.append(f"Picks with a model probability on file: {int(replay['calibrated_model_prob'].notna().sum())}.")
        live = review.live_rules(replay)
        from epl_betting_lab.config import ANCHORED_MIN_EDGE

        live_market = review.live_by_market(replay, ANCHORED_MIN_EDGE if args.bar is None else args.bar)
    except Exception:  # noqa: BLE001 - each part is reported, never fatal
        notes.append("Live replay failed: " + traceback.format_exc(limit=3).replace("\n", " "))

    try:
        from epl_betting_lab.data.loaders import load_matches_with_xg
        from epl_betting_lab.models.poisson_goals import RatingConfig
        from epl_betting_lab.reports.out_of_sample import walk_forward_probabilities

        one_x_two = review.one_x_two_history(walk_forward_probabilities(load_matches_with_xg(), RatingConfig.legacy()))
    except Exception:  # noqa: BLE001
        notes.append("1X2 history failed: " + traceback.format_exc(limit=3).replace("\n", " "))

    try:
        from epl_betting_lab.data.loaders import load_matches_with_xg
        from epl_betting_lab.reports.derived_market_backtest import build_backtest

        odds_path = Path(args.odds)
        if odds_path.is_file():
            derived = review.derived_history(build_backtest(pd.read_csv(odds_path), load_matches_with_xg()).scored)
        else:
            notes.append(f"No bought prices at {odds_path}; that part was not run.")
    except Exception:  # noqa: BLE001
        notes.append("Bought-price part failed: " + traceback.format_exc(limit=3).replace("\n", " "))

    report = review.render(live, live_market, one_x_two, derived, notes)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
