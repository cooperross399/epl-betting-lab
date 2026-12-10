"""Every EPL prop on the site shows its "bet down to" price.

Cooper, 2026-11-01: "always include a 'bet down to' number ... across all
models/cards". board.json has carried `betDownTo` on every prop row since
then, but the shared props adapter (`lib/sports.js` `nhlProps`, pinned from
betting-lab-shared) builds each row's price line from the price and the book
only, so the Props tab never printed it. Team picks already show it (the
shared `pick` line reads `betDownTo`).

The shared pages arrive from Claude Design byte for byte, and a hand edit in
betting-lab-shared would be overwritten by the next drop, so the EPL site
adds it at publish time the way it adds the 1u ladder: a patch in
`web/smooth_pages.EPL_PATCHES` on the published copy only. A drop that changes
the patched line fails the publish loudly instead of dropping the price.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _smooth():
    spec = importlib.util.spec_from_file_location("smooth_pages_bdt", ROOT / "web" / "smooth_pages.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_epl_props_price_line_carries_bet_down_to() -> None:
    smooth = _smooth()
    js = (ROOT / "web" / "lib" / "sports.js").read_text(encoding="utf-8")
    patched = smooth.patch("lib/sports.js", js, "epl")
    props_line = [line for line in patched.splitlines() if "priceLine:" in line and "proj:" in line]
    assert len(props_line) == 1
    assert "betDownTo" in props_line[0] and "bet down to" in props_line[0]


def test_the_nhl_site_is_left_alone() -> None:
    smooth = _smooth()
    js = (ROOT / "web" / "lib" / "sports.js").read_text(encoding="utf-8")
    patched = smooth.patch("lib/sports.js", js, "nhl")
    props_line = [line for line in patched.splitlines() if "priceLine:" in line and "proj:" in line]
    assert "bet down to" not in props_line[0]
