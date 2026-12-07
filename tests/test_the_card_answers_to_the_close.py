"""The card answers to the closing line (Cooper, 2026-12-07: "do all 5").

The 2026-12-06 card was 2.63 points behind the de-vigged close over 184
picks. Five changes, each pinned here:

0. A measurement defect first: double chance's three selections cover each
   outcome twice, so their de-vigged shares sum to two, not one. The consensus
   close divided by the sum of all three, halving every double-chance close:
   11 picks read -25.3 points and carried more than half the pooled deficit.
1. A market whose picks are behind the close is set aside (unstaked lean).
2. Every market is anchored to the de-vigged consensus of the bettable books.
3. The edge bar a best bet must clear is raised.
4. Every bettable book the provider returns is shopped, and books it returns
   that are not on the list are named.
5. After lineups, a pick the confirmed eleven moves under the bar is withdrawn.
"""

from __future__ import annotations

import pandas as pd
import pytest

from epl_betting_lab.reports.live_clv import CAPTURED, build_live_clv

from tests.test_price_feed_and_live_clv import NOW, _card, _feed


def test_a_double_chance_close_is_de_vigged_to_two_not_one() -> None:
    feed = _feed([
        ("double_chance", "home_draw", -380, "X"),
        ("double_chance", "draw_away", -105, "X"),
        ("double_chance", "home_away", -300, "X"),
    ])
    row = build_live_clv(
        [_card(market="double_chance", selection="home_draw", odds=-380)], feed, now=NOW
    ).iloc[0]
    assert row.state == CAPTURED
    # Taken at the close's own price, the consensus CLV is about half the
    # book's margin, a point or two, never -25.
    assert -4.0 < row.clv_points_consensus < 0.0
