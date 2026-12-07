"""The whole card is judged by the close once its markets together have 50 picks.

On 2026-12-06 the card held 184 captured picks across fourteen markets and
printed fourteen lines of "N of 50 picks needed, not judged yet": the one
reading that could already say whether the card beats the close, the pooled
one, was never computed, and the running figure behind each count was hidden.
The pooled row is judged by the same rule as a market (the whole 95% interval
on one side of zero), and a market under 50 shows its running mean, labelled
as not judged.
"""

from __future__ import annotations

import pandas as pd

from epl_betting_lab.reports import live_clv
from epl_betting_lab.reports.live_clv import (
    ALL_MARKETS,
    BEHIND,
    NO_SIGNAL,
    TOO_FEW,
    market_verdicts,
    render_verdicts,
)


def _frame(market: str, clv: list[float]) -> pd.DataFrame:
    return pd.DataFrame({
        "market": market, "state": live_clv.CAPTURED,
        "clv_points_best": clv, "clv_points_consensus": clv,
    })


def test_markets_under_fifty_each_are_judged_together() -> None:
    frame = pd.concat([
        _frame("corners_1x2", [-1.5, -0.5] * 15),
        _frame("1x2", [-1.5, -0.5] * 15),
    ], ignore_index=True)
    rows = market_verdicts(frame)
    pooled = rows[0]
    assert pooled["market"] == ALL_MARKETS
    assert pooled["picks"] == 60 and pooled["verdict"] == BEHIND
    assert {r["verdict"] for r in rows[1:]} == {TOO_FEW}


def test_a_market_under_fifty_shows_its_running_figure_unjudged() -> None:
    (pooled, row) = market_verdicts(_frame("btts", [2.0] * 10))
    assert pooled["verdict"] == TOO_FEW
    assert row["verdict"] == TOO_FEW and row["clv_mean"] == 2.0
    text = "\n".join(render_verdicts([pooled, row]))
    assert "running +2.00" in text and "not judged yet" in text


def test_the_card_leads_with_the_whole_card() -> None:
    frame = pd.concat([
        _frame("corners_1x2", [3.0, -3.2] * 15),
        _frame("1x2", [3.0, -3.2] * 15),
    ], ignore_index=True)
    rows = market_verdicts(frame)
    assert rows[0]["verdict"] == NO_SIGNAL
    lines = render_verdicts(rows)
    first = next(line for line in lines if line.startswith("- "))
    assert "All markets together" in first and "60 picks" in first
    assert "cut" not in first.lower()


def test_nothing_captured_prints_nothing() -> None:
    assert market_verdicts(pd.DataFrame()) == []
