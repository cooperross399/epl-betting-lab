"""Props answer to the books' own price (Cooper, 2026-12-13).

52 graded props, 11-41, -9.92u: every one an Over or a Yes, most at long
prices, where the model claimed about double the book's chance. The props card
now blends the model with the books' fair probability, as the team markets do
(models.anchor), and the review replays that rule on the bought prices.
"""

from __future__ import annotations

import pandas as pd
import pytest

from epl_betting_lab.models.anchor import blend
from epl_betting_lab.models.prop_anchor import (
    ONE_SIDED_OVERROUND,
    anchored_probability,
    fair_probability,
    fair_table,
    staging_overround,
)
from epl_betting_lab.reports.props_review import market_overround, outcomes, replay


def _quote(player, selection, american, book="DraftKings", market="player_shots"):
    return {"home_team": "Arsenal", "away_team": "Chelsea", "market": market, "player": player,
            "selection": selection, "american_odds": american, "book": book}


def test_a_two_sided_line_is_devigged_at_each_book():
    frame = pd.DataFrame([_quote("A", "Over@1.5", 150), _quote("A", "Under@1.5", -190)])
    table = fair_table(frame)
    over = 100 / 250
    under = 190 / 290
    assert fair_probability(table, _quote("A", "Over@1.5", 150)) == pytest.approx(over / (over + under))


def test_a_one_sided_yes_is_divided_by_the_measured_one_sided_overround():
    """Not by the run's two-sided pairs (about 1.08): the bought one-sided
    ladders implied 1.70-1.76 times the hits that happened."""
    frame = pd.DataFrame([
        _quote("A", "Over@1.5", 150), _quote("A", "Under@1.5", -190),
        _quote("B", "Yes", 400, market="player_to_receive_card"),
        _quote("B", "Yes", 300, market="player_to_receive_card", book="FanDuel"),
    ])
    assert staging_overround(frame) == pytest.approx(100 / 250 + 190 / 290)
    assert ONE_SIDED_OVERROUND == pytest.approx(1.70)
    mean = (100 / 500 + 100 / 400) / 2
    got = fair_probability(fair_table(frame), _quote("B", "Yes", 400, market="player_to_receive_card"))
    assert got == pytest.approx(mean / ONE_SIDED_OVERROUND)


def test_a_run_with_no_two_sided_pair_still_prices_a_one_sided_prop():
    frame = pd.DataFrame([_quote("B", "Yes", 400, market="player_to_receive_card")])
    assert staging_overround(frame) is None
    got = fair_probability(fair_table(frame), _quote("B", "Yes", 400, market="player_to_receive_card"))
    assert got == pytest.approx(0.2 / ONE_SIDED_OVERROUND)
    assert anchored_probability(0.3, None) is None


def test_a_book_the_card_cannot_bet_does_not_move_the_fair_price():
    frame = pd.DataFrame([_quote("A", "Over@1.5", 150), _quote("A", "Under@1.5", -190),
                          _quote("A", "Over@1.5", 900, book="Pinnacle"), _quote("A", "Under@1.5", -2000, book="Pinnacle")])
    only = pd.DataFrame([_quote("A", "Over@1.5", 150), _quote("A", "Under@1.5", -190)])
    row = _quote("A", "Over@1.5", 150)
    assert fair_probability(fair_table(frame), row) == pytest.approx(fair_probability(fair_table(only), row))


def test_the_anchor_halves_the_models_disagreement_in_logit_space():
    assert anchored_probability(0.30, 0.12) == pytest.approx(blend(0.30, 0.12))
    assert 0.12 < anchored_probability(0.30, 0.12) < 0.30


def _outcome(date, price, probability, won, market="player_shots_on_target", book="DraftKings"):
    return {"date": date, "market": market, "home_team": "Arsenal", "away_team": "Chelsea", "book": book,
            "player": f"P{date}{price}{probability}", "selection": "Over@0.5", "american": price,
            "probability": probability, "settled": True, "won": won}


def test_the_review_scores_the_card_rule_and_the_anchored_rules_on_the_held_out_window_only():
    records = [
        _outcome("2026-03-01", 300, 0.25, True), _outcome("2026-03-02", 300, 0.25, False),
        _outcome("2026-03-03", 300, 0.25, False), _outcome("2026-03-04", 300, 0.25, False),
        # Held out: the model says 40% at +400 (implied 20%), the card bets it.
        _outcome("2026-04-02", 400, 0.40, False),
        # Before the split: never scored, even though it clears every bar.
        _outcome("2026-03-20", 900, 0.60, True),
    ]
    rows = outcomes(records)
    ratio = market_overround(rows, "2026-04-01")
    # Implied 1.1 over 2 hits: a market that beat its prices is floored at no overround.
    assert ratio["player_shots_on_target"] == pytest.approx(1.0)
    rules = replay(rows, split="2026-04-01", overround=ratio)
    assert rules["card today (raw, 8%)"]["bets"] == 1
    assert rules["card today (raw, 8%)"]["units"] == pytest.approx(-1.0)


def test_outcomes_fold_every_books_row_and_keep_the_best_price():
    records = [_outcome("2026-04-02", 300, 0.3, True), _outcome("2026-04-02", 350, 0.3, True, book="FanDuel")]
    records[1]["player"] = records[0]["player"]
    (row,) = outcomes(records)
    assert row["best"] == 350 and row["books"] == 2
    assert row["consensus"] == pytest.approx((0.25 + 100 / 450) / 2)


def _card(tmp_path, staging_rows):
    """The props card on a one-player fixture (a striker with ~3 shots on target a match)."""
    import csv
    import json
    from datetime import datetime, timezone

    from epl_betting_lab.reports.player_props_card import build_player_props_card

    logs = tmp_path / "logs.csv"
    fields = ["season", "date", "match_id", "team", "opponent", "venue", "player", "player_id", "position",
              "minutes", "goals", "assists", "shots", "shots_on_target", "yellow_cards", "red_cards",
              "first_goal_minute"]
    with logs.open("w", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=fields)
        w.writeheader()
        for m in range(20):
            for team, opp, venue, who, sot in (("Newcastle", "Liverpool", "home", "Alexander Isak", 3),
                                                ("Liverpool", "Newcastle", "away", "Mo Salah", 1)):
                w.writerow({"season": "2025", "date": f"2026-0{m % 7 + 1}-{m + 1:02d}", "match_id": f"m{m}",
                            "team": team, "opponent": opp, "venue": venue, "player": who, "player_id": who,
                            "position": "FW", "minutes": 90, "goals": 0, "assists": 0, "shots": sot + 1,
                            "shots_on_target": sot, "yellow_cards": 0, "red_cards": 0, "first_goal_minute": ""})
            for p in range(500 // 20):
                w.writerow({"season": "2025", "date": f"2026-0{m % 7 + 1}-{m + 1:02d}", "match_id": f"f{m}-{p}",
                            "team": "Everton", "opponent": "Fulham", "venue": "home", "player": f"F{p}",
                            "player_id": f"F{p}", "position": "MF", "minutes": 90, "goals": 0, "assists": 0,
                            "shots": 1, "shots_on_target": 0, "yellow_cards": 0, "red_cards": 0,
                            "first_goal_minute": ""})
    staging = tmp_path / "props.csv"
    cols = ["date", "commence_time", "home_team", "away_team", "market", "player", "selection",
            "american_odds", "book", "notes"]
    with staging.open("w", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=cols)
        w.writeheader()
        for row in staging_rows:
            w.writerow({"date": "2026-08-23", "commence_time": "2026-08-23T15:00:00Z", "home_team": "Newcastle",
                        "away_team": "Liverpool", "market": "player_shots_on_target", "book": "FanDuel",
                        "notes": "", **row})
    policy = tmp_path / "policy.json"
    policy.write_text(json.dumps({"provider_allowlist_entries": {"the_odds_api": {
        "allowlist_status": "allowed", "reviewer_name": "cooperross399",
        "evidence_receipt_id": "odds_api-20260821T114655-0400-20ffa5677988",
        "required_markets": ["player_shots_on_target"]}}}), encoding="utf-8")
    return build_player_props_card(props_staging_path=staging, logs_path=logs, policy_path=policy,
                                   run_at=datetime(2026, 8, 22, 12, tzinfo=timezone.utc))


def test_the_card_stakes_on_the_blend_and_says_what_it_blended(tmp_path):
    summary = _card(tmp_path, [{"player": "Alexander Isak", "selection": "Over@0.5", "american_odds": 150},
                               {"player": "Alexander Isak", "selection": "Under@0.5", "american_odds": -200}])
    assert summary["status"] == "Props card ready", summary.get("note")
    (pick,) = summary["picks"]
    fair = (100 / 250) / (100 / 250 + 200 / 300)
    assert pick["fair_probability"] == pytest.approx(fair, abs=1e-4)
    assert pick["model_probability"] == pytest.approx(blend(pick["model_own_probability"], fair), abs=1e-3)
    assert pick["edge"] == pytest.approx(pick["model_probability"] - 0.4, abs=1e-4)
    assert summary["cleared"] and summary["cleared"][0]["player"] == "Alexander Isak"


def test_a_model_that_doubles_a_long_price_no_longer_clears_the_bar():
    """Noni Madueke booked at +800 with the model near double the book: the live props' shape.

    The old rule (8 points on the model alone) staked it; on the blend with the
    books' fair price it is far short of the bar.
    """
    from epl_betting_lab.reports.player_props_card import PROPS_EDGE_THRESHOLD

    price = 100 / 900
    model = 0.22
    assert model - price >= 0.08  # the old rule's bet
    frame = pd.DataFrame([_quote("Noni Madueke", "Yes", 800, market="player_to_receive_card")])
    fair = fair_probability(fair_table(frame), _quote("Noni Madueke", "Yes", 800, market="player_to_receive_card"))
    assert anchored_probability(model, fair) - price < PROPS_EDGE_THRESHOLD
