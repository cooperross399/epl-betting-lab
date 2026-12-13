#!/usr/bin/env python
"""Keep the props prices this run bought, archive the props card, score props CLV.

Runs after "Refresh the props card" in Matchday Refresh. Spends nothing: the
prices were bought by the props refresh and were thrown away at the end of
every run until 2026-12-13. Soft in every direction: a missing staging file or
card is a quiet run, never a failure.

The feed it appends to, `data/processed/price_feed_props.csv`, is published
ONLY to the private price-feed repository by the workflow; never upload it.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from epl_betting_lab.config import OUTPUTS_DIR, PROCESSED_DIR, STAGING_DIR
from epl_betting_lab.providers.player_props_staging import PROPS_STAGING_FILENAME
from epl_betting_lab.reports.props_clv import (
    ARCHIVE_ROOT,
    CARD_FILENAME,
    FEED_FILENAME,
    append_snapshot,
    archive_props_card,
    load_feed,
    load_props_cards,
    props_snapshot,
    save_props_clv_reports,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staging", type=Path, default=Path(STAGING_DIR) / PROPS_STAGING_FILENAME)
    parser.add_argument("--feed", type=Path, default=Path(PROCESSED_DIR) / FEED_FILENAME)
    parser.add_argument("--outputs", type=Path, default=Path(OUTPUTS_DIR))
    parser.add_argument(
        "--merge-from", type=Path, default=None,
        help="merge another copy of the props feed into --feed (append-only) and stop",
    )
    args = parser.parse_args(argv)

    if args.merge_from is not None:
        before = load_feed(args.feed)
        after = append_snapshot(before, load_feed(args.merge_from))
        if len(after):
            args.feed.parent.mkdir(parents=True, exist_ok=True)
            after.to_csv(args.feed, index=False)
        print(f"Props feed merged: {len(before)} -> {len(after)} row(s).")
        return 0

    if args.staging.is_file():
        try:
            staging = pd.read_csv(args.staging)
        except (OSError, UnicodeError, ValueError, pd.errors.ParserError) as exc:
            print(f"Staged props could not be read ({exc}); the props feed is unchanged.")
            staging = pd.DataFrame()
        snapshot = props_snapshot(staging)
        before = load_feed(args.feed)
        after = append_snapshot(before, snapshot)
        if len(after):
            args.feed.parent.mkdir(parents=True, exist_ok=True)
            after.to_csv(args.feed, index=False)
        print(f"Props prices: {len(snapshot)} observed, {len(after) - len(before)} new, feed now {len(after)} row(s).")
    else:
        print("No props prices staged this run; the props feed is unchanged.")

    card_path = args.outputs / CARD_FILENAME
    if card_path.is_file():
        try:
            summary = json.loads(card_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            summary = {}
        stamps = {str(c.get("generated_at")) for c in load_props_cards(args.outputs / ARCHIVE_ROOT)}
        if isinstance(summary, dict) and str(summary.get("generated_at")) not in stamps:
            archived = archive_props_card(summary, args.outputs)
            print(f"Props card archived: {archived}" if archived else "Props card staked nothing; not archived.")
        else:
            print("Props card already archived.")

    paths = save_props_clv_reports(args.outputs, feed_path=args.feed)
    print(paths["markdown"].read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
