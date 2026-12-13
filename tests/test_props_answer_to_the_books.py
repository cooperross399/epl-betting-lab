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


def test_a_one_sided_yes_is_divided_by_the_runs_own_overround():
    frame = pd.DataFrame([
        _quote("A", "Over@1.5", 150), _quote("A", "Under@1.5", -190),
        _quote("B", "Yes", 400, market="player_to_receive_card"),
        _quote("B", "Yes", 300, market="player_to_receive_card", book="FanDuel"),
    ])
    ratio = staging_overround(frame)
    assert ratio == pytest.approx(100 / 250 + 190 / 290)
    mean = (100 / 500 + 100 / 400) / 2
    got = fair_probability(fair_table(frame), _quote("B", "Yes", 400, market="player_to_receive_card"))
    assert got == pytest.approx(mean / ratio)


def test_no_two_sided_pair_means_no_fair_price_for_a_one_sided_prop():
    frame = pd.DataFrame([_quote("B", "Yes", 400, market="player_to_receive_card")])
    assert staging_overround(frame) is None
    assert fair_probability(fair_table(frame), _quote("B", "Yes", 400, market="player_to_receive_card")) is None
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
