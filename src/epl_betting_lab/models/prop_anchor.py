"""Player props answer to the books' own price (Cooper, 2026-12-13).

Cooper: "evaluate the profitability of our props and due lists and find a way
for those to make money". From 2026-11-21 to 2026-12-12 the site graded 52
staked props: 11 won where the posted prices implied 14.4, for -9.92u on
35.8u risked (-27.7%). Every one was an Over or a Yes, 35 of 52 at +200 or
longer, and the model's edge on them was its disagreement with the price:
the board's "bet down to" sat a median of about two points of probability
under the posted price, so the model was claiming double the book's chance on
a +800 booking. That is the team markets' story of 2026-12-07 again
(`models.anchor`): where the model disagrees most with the price, it is the
model that is wrong, and the props card was the one staked section with no
anchor at all.

This module gives props the same rule the team markets run. The model's
probability is blended with the books' fair probability in logit space at
`anchor.ANCHOR_WEIGHT` (the 2.5 line's constant, not re-tuned here), and a
pick must clear its bar against the posted price on that blend.

The fair probability of an outcome:

- **Two-sided**: where a bettable book posts both sides of the same line
  (Over and Under), each such book's pair is de-vigged proportionally and the
  shares are averaged (the props closing-line record's consensus,
  `reports.props_clv`).
- **One-sided** (a Yes, or an Over no book pairs): the mean implied
  probability across bettable books, divided by `ONE_SIDED_OVERROUND`, the
  overround the bought one-sided prices carried: on the shots-on-target and
  anytime-scorer outcomes before the props review's split, the posted prices
  implied 1.76 and 1.70 times as many hits as happened
  (`data/outputs/props_review.md`). A one-sided ladder is not a two-sided
  line, so the run's two-sided pairs (about 1.08) do not stand in for it;
  `staging_overround` reports theirs.

An outcome with no fair price has no anchored opinion and is not staked, as
on the team card.
"""

from __future__ import annotations

from collections.abc import Iterable
from statistics import median

import pandas as pd

from epl_betting_lab.books import is_bettable
from epl_betting_lab.models.anchor import ANCHOR_WEIGHT, blend, implied

__all__ = [
    "ANCHOR_WEIGHT",
    "OPPOSITE",
    "anchored_probability",
    "fair_probability",
    "fair_table",
    "outcome_key",
    "staging_overround",
]

OPPOSITE = {"over": "under", "under": "over", "yes": "no", "no": "yes"}

#: An overround below this is not a book's margin, it is a stale or crossed
#: pair, and an overround above the ceiling is not a market anyone prices.
_OVERROUND_FLOOR = 1.0

#: The one-sided overround the bought prop prices carried before the props
#: review's split, the smaller of the two markets measured (anytime scorer
#: x1.700, shots on target x1.757): the smaller one leaves more of the price
#: standing as fair, so it is the one that stakes more, never less.
ONE_SIDED_OVERROUND = 1.70
_OVERROUND_CEILING = 1.5


def _fold(value: object) -> str:
    return "" if value is None else str(value).strip().casefold()


def _side_and_line(selection: object) -> tuple[str, str]:
    side, _, line = _fold(selection).partition("@")
    return side.strip(), line.strip()


def outcome_key(row: dict | pd.Series) -> tuple[str, str, str, str, str]:
    """(home, away, market, player, line): both sides of one prop line."""
    _, line = _side_and_line(row.get("selection"))
    return (
        _fold(row.get("home_team")),
        _fold(row.get("away_team")),
        _fold(row.get("market")),
        _fold(row.get("player")),
        line,
    )


def _bettable_quotes(frame: pd.DataFrame) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    needed = {"home_team", "away_team", "market", "player", "selection", "american_odds", "book"}
    if not needed.issubset(frame.columns):
        return pd.DataFrame()
    quotes = frame[frame["book"].map(is_bettable)].copy()
    quotes["_p"] = quotes["american_odds"].map(implied)
    quotes = quotes.dropna(subset=["_p"])
    quotes["_side"] = quotes["selection"].map(lambda s: _side_and_line(s)[0])
    quotes["_key"] = [outcome_key(r) for r in quotes.to_dict("records")]
    return quotes


def _pairs(quotes: pd.DataFrame) -> Iterable[tuple[tuple, str, str, float, float]]:
    """(outcome key, book, side, p_side, p_other) for every two-sided book pair."""
    if quotes.empty:
        return
    for (key, book), rows in quotes.groupby(["_key", "book"]):
        per_side = rows.groupby("_side")["_p"].mean()
        for side, other in OPPOSITE.items():
            if side in per_side.index and other in per_side.index:
                yield key, str(book), side, float(per_side[side]), float(per_side[other])


def staging_overround(frame: pd.DataFrame) -> float | None:
    """The median overround of every two-sided prop pair at a bettable book.

    None when no bettable book posts both sides of any line in `frame`.
    """
    quotes = _bettable_quotes(frame)
    sums = [
        a + b
        for _, _, side, a, b in _pairs(quotes)
        if side in ("over", "yes") and _OVERROUND_FLOOR <= a + b <= _OVERROUND_CEILING
    ]
    return float(median(sums)) if sums else None


def fair_table(frame: pd.DataFrame) -> dict[tuple, dict[str, float]]:
    """(outcome key) -> {side: fair probability} for every priced prop.

    Two-sided where a bettable book pairs the line; otherwise the mean implied
    probability across bettable books over `ONE_SIDED_OVERROUND`.
    """
    quotes = _bettable_quotes(frame)
    if quotes.empty:
        return {}
    two: dict[tuple, dict[str, list[float]]] = {}
    for key, _book, side, a, b in _pairs(quotes):
        if a + b > 0:
            two.setdefault(key, {}).setdefault(side, []).append(a / (a + b))
    table: dict[tuple, dict[str, float]] = {}
    for (key, side), rows in quotes.groupby(["_key", "_side"]):
        shares = two.get(key, {}).get(side)
        if shares:
            fair = sum(shares) / len(shares)
        else:
            fair = float(rows["_p"].mean()) / ONE_SIDED_OVERROUND
        if 0 < fair < 1:
            table.setdefault(key, {})[str(side)] = fair
    return table


def fair_probability(table: dict[tuple, dict[str, float]], row: dict | pd.Series) -> float | None:
    side, _ = _side_and_line(row.get("selection"))
    return table.get(outcome_key(row), {}).get(side)


def anchored_probability(p_model: float, p_fair: float | None) -> float | None:
    """The card's probability for a prop: model and fair, blended. None without a fair price."""
    if p_fair is None or not 0 < p_fair < 1:
        return None
    return blend(float(p_model), float(p_fair), ANCHOR_WEIGHT)
