#!/usr/bin/env python
"""What the model has learnt from its own opinions. See reports/model_learning.py.

Reads the card archive and the price feed. Buys nothing. Writes
data/outputs/model_learning.{json,md} and model_learning_opinions.csv and
prints the report (aggregates only, never a captured price).
"""
from __future__ import annotations

import argparse
from pathlib import Path

from epl_betting_lab.config import OUTPUTS_DIR, PROCESSED_DIR


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", default=str(PROCESSED_DIR / "price_feed.csv"))
    parser.add_argument("--outputs", default=str(OUTPUTS_DIR))
    args = parser.parse_args()

    from epl_betting_lab.reports.card_scoreboard import load_archived_cards
    from epl_betting_lab.reports.model_learning import save_model_learning
    from epl_betting_lab.reports.price_feed import load_feed

    cards = load_archived_cards(OUTPUTS_DIR / "archive" / "automated_cards")
    paths = save_model_learning(cards, load_feed(Path(args.feed)), Path(args.outputs))
    print(paths["markdown"].read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
