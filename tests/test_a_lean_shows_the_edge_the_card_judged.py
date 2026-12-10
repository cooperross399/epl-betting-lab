"""A lean shows the edge the card judged it on, not the model's own.

From 2026-12-07 every best bet is anchored: the model is blended halfway with
the bettable books' de-vigged consensus and must clear 3.5% on the blend. A
pick that fails was turned into a lean with the blend's figures only in its
reason; its `calibrated_edge` and `calibrated_model_prob` stayed the model's
own. The 2026-12-09 card then listed Man City v Chelsea `btts` no as a lean at
"+6.2%" while the card had judged it under 3.5%, and the board (which picks
each fixture's top lean by `calibrated_edge` and prints `edgePct`) published
the model's number. A lean the card never anchored (status LEAN from the
start) printed the model's edge too.

Now every lean with a fair price carries the blend: its probability, its edge
against its own price, the consensus it was blended with, and a bet-down-to
read against the lean bar. A lean the blend gives no edge at all is a pass.
Nothing here can add a stake.
"""

from __future__ import annotations

import pandas as pd
import pytest

from epl_betting_lab.models import anchor
from epl_betting_lab.reports.thursday_best_bets import (
    CONSENSUS_ANCHORED,
    LEAN_TIER,
    build_thursday_best_bets,
)


def _row(p, american, status="BETTABLE", market="draw_no_bet", selection="home"):
    edge = p - anchor.implied(american)
    return {
        "home_team": "Newcastle", "away_team": "Everton", "market": market,
        "selection": selection, "status": status, "american_odds": american,
        "raw_model_prob": p, "calibrated_model_prob": p, "model_prob": p,
        "raw_edge": edge, "calibrated_edge": edge, "edge": edge,
        "fair_american": -150, "book": "FanDuel",
    }


def _consensus(home_price=-110, away_price=-110, market="draw_no_bet"):
    return pd.DataFrame([
        {"home_team": "Newcastle", "away_team": "Everton", "market": market,
         "selection": "home", "american_odds": home_price, "book": "DraftKings"},
        {"home_team": "Newcastle", "away_team": "Everton", "market": market,
         "selection": "away", "american_odds": away_price, "book": "DraftKings"},
    ])


def test_a_best_bet_the_anchor_turned_into_a_lean_carries_the_blend() -> None:
    # Model 60% against a fair 50%: the blend is about 55%, 2.6 points over
    # a -110 price. The lean shows 2.6, not the model's 7.6.
    report = build_thursday_best_bets(pd.DataFrame([_row(0.60, -110)]), market_odds=_consensus())
    row = report.iloc[0]
    p = anchor.blend(0.60, 0.5)
    assert row["section"] == "Leans" and row["suggested_units"] == 0
    assert row["calibrated_model_prob"] == pytest.approx(p, abs=1e-4)
    assert row["calibrated_edge"] == pytest.approx(p - anchor.implied(-110), abs=1e-4)
    assert row["market_prob"] == pytest.approx(0.5, abs=1e-4)
    assert row["market_prob_source"] == CONSENSUS_ANCHORED
    # The model's own figure stays in the reason, for whoever wants it.
    assert "60.0%" in row["qualifies_reason"]


def test_a_lean_from_the_start_is_anchored_too() -> None:
    report = build_thursday_best_bets(
        pd.DataFrame([_row(0.56, -110, status="LEAN")]), market_odds=_consensus(),
    )
    row = report.iloc[0]
    p = anchor.blend(0.56, 0.5)
    assert row["section"] == "Leans" and row["confidence_tier"] == LEAN_TIER
    assert row["calibrated_edge"] == pytest.approx(p - anchor.implied(-110), abs=1e-4)
    assert row["market_prob_source"] == CONSENSUS_ANCHORED


def test_a_lean_the_blend_gives_no_edge_is_a_pass() -> None:
    # Model 54% at -110 (52.4%) is a lean on the model alone; against a fair
    # 50% the blend is about 52%, under the price.
    report = build_thursday_best_bets(
        pd.DataFrame([_row(0.54, -110, status="LEAN")]), market_odds=_consensus(),
    )
    row = report.iloc[0]
    assert row["section"] == "Passes / notable avoids"
    assert row["calibrated_edge"] <= 0
    assert "consensus" in row["qualifies_reason"]


def test_a_lean_bet_down_to_is_read_at_the_lean_bar_not_the_bet_bar() -> None:
    report = build_thursday_best_bets(pd.DataFrame([_row(0.60, -110)]), market_odds=_consensus())
    row = report.iloc[0]
    limit = float(row["bet_down_to_american"])
    # The price the lean is listed at (-110) must still be inside its limit:
    # a limit shorter than -110 would mean "do not take the price shown".
    assert anchor.implied(limit) >= anchor.implied(-110)


def test_a_lean_with_no_fair_price_keeps_the_model_figures() -> None:
    report = build_thursday_best_bets(
        pd.DataFrame([_row(0.56, -110, status="LEAN")]), market_odds=_consensus(market="nothing"),
    )
    row = report.iloc[0]
    assert row["section"] == "Leans"
    assert row["calibrated_model_prob"] == pytest.approx(0.56)


def test_without_per_book_prices_nothing_is_restated() -> None:
    report = build_thursday_best_bets(pd.DataFrame([_row(0.56, -110, status="LEAN")]))
    assert report.iloc[0]["calibrated_model_prob"] == pytest.approx(0.56)
