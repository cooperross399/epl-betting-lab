"""The card's headline counts the same changes its "What changed" names.

On 2026-11-30 the card opened "Selections changed: 6 added, 3 dropped." above
a "What changed" that named one addition and one drop: the headline counted
passes and zero-stake leans the card does not print, while the list (since
2026-11-17) names only printed rows. A reader counted six new bets and found
one. The props footnote also still said props carry "the smallest stake the
card uses" after the 1u ladder made them 0.4u to 1.5u like everything else.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from epl_betting_lab.reports.card_notification import build_notification, decide

NOW = datetime(2026, 11, 30, 22, 23, tzinfo=timezone.utc)
READY = {"card_ready": True}
GENERATED = {"card_generated": True}


def _comparison() -> dict:
    return {
        "comparable": True,
        "added": [
            {"label": "Coventry v Ipswich corners_1x2 home", "shown": True},
            {"label": "Hull v Leeds total_2_5 over", "shown": False},
            {"label": "Wolves v Fulham btts yes", "shown": False},
        ],
        "removed": [
            {"label": "Chelsea v Crystal Palace team_total_home_1_5 under", "shown": True},
            {"label": "Spurs v Everton 1x2 draw", "shown": False},
        ],
        "moved_section": [
            {"label": "Arsenal v Brentford btts no", "from_shown": False, "to_shown": False},
        ],
    }


def test_the_headline_counts_only_printed_rows():
    _, reason = decide(card=READY, generated=GENERATED, comparison=_comparison(), now=NOW)
    assert reason == "Selections changed: 1 added, 1 dropped."


def test_a_moved_row_counts_as_the_card_sees_it():
    comparison = {"comparable": True, "added": [], "removed": [], "moved_section": [
        {"label": "a", "from_shown": True, "to_shown": True},
        {"label": "b", "from_shown": True, "to_shown": False},
        {"label": "c", "from_shown": False, "to_shown": True},
    ]}
    _, reason = decide(card=READY, generated=GENERATED, comparison=comparison, now=NOW)
    assert reason == "Selections changed: 1 added, 1 dropped, 1 moved section."


def test_only_unprinted_changes_read_as_unchanged():
    comparison = {"comparable": True, "added": [{"label": "x", "shown": False}],
                  "removed": [], "moved_section": []}
    should, reason = decide(card=READY, generated=GENERATED, comparison=comparison,
                            now=NOW, last_sent=None)
    assert should is True
    assert reason == "First card of the day; the selections are unchanged."


def test_rows_written_before_shown_existed_still_count():
    comparison = {"comparable": True, "added": [{"label": "x"}], "removed": [],
                  "moved_section": []}
    _, reason = decide(card=READY, generated=GENERATED, comparison=comparison, now=NOW)
    assert reason == "Selections changed: 1 added."


def test_the_props_footnote_does_not_call_props_the_smallest_stake(tmp_path: Path):
    (tmp_path / "soccer_card_task.json").write_text(json.dumps({
        "card_ready": True, "included_markets": ["1x2"], "excluded_markets": [],
        "best_bets": [], "leans": [],
    }), encoding="utf-8")
    (tmp_path / "automated_card.json").write_text(
        json.dumps({"card_generated": True, "root_blocker": ""}), encoding="utf-8")
    (tmp_path / "automated_card_comparison.json").write_text(
        json.dumps({"comparable": False}), encoding="utf-8")
    (tmp_path / "player_props_card.json").write_text(json.dumps({"picks": [{
        "home_team": "Aston Villa", "away_team": "Everton", "player": "Boubacar Kamara",
        "market": "player_shots", "selection": "Over@0.5", "american_odds": 102,
        "book": "BetRivers", "bet_down_to_american": -104, "units": 1.0,
    }]}), encoding="utf-8")
    body = build_notification(output_dir=tmp_path, now=NOW)["body"]
    assert "Player props" in body
    assert "smallest stake" not in body
    assert "same ladder" in body
