"""The Methods page's bet-down-to entry names the props bar the card uses.

It said "8 for a player prop" after 2026-12-13, when the props card moved to
3.5 points on the blend with the books (`PROPS_EDGE_THRESHOLD`), so the page
described a bar four and a half points stricter than the one that prices
every prop's "bet down to".
"""

from __future__ import annotations

import re
from pathlib import Path

from epl_betting_lab.reports.player_props_card import PROPS_EDGE_THRESHOLD

METHODS = Path(__file__).resolve().parents[1] / "web" / "Methods.dc.html"


def test_the_bet_down_to_entry_names_the_cards_props_bar():
    text = METHODS.read_text(encoding="utf-8")
    stated = re.findall(r"([0-9.]+) (?:points )?for a player prop", text)
    assert stated, "the Methods page no longer states the props bar"
    expected = f"{PROPS_EDGE_THRESHOLD * 100:g}"
    assert set(stated) == {expected}, stated
