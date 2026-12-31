"""Every market answers to the market's own fair price (Cooper, 2026-12-07).

The 2.5 line and the corner totals already run the market-anchored rule
(`strategies.totals`): the model's probability is blended with the de-vigged
consensus of the bettable books in logit space, weight `ANCHOR_WEIGHT` on the
model, and a bet must clear its bar against the posted price on that blend.
Every other market bet on the model alone, and the card's picks were 2.63
points behind the de-vigged close over 184 picks (2026-12-06): the model's
disagreement with the price was mostly the model's own error, and the close
took it back.

This module is the one place the card and the review compute the consensus
and the blend, so the rule measured is the rule that runs.

The constants are the 2.5 line's, fixed before any held-out season was read,
and are not re-tuned here.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

import pandas as pd

from epl_betting_lab.books import is_bettable
from epl_betting_lab.strategies.totals import MODEL_WEIGHT

#: Weight on the model in the logit blend: the 2.5 line's.
ANCHOR_WEIGHT = MODEL_WEIGHT

#: Selections a market must have priced before it has a fair price. A market
#: missing a side has none, and nothing anchored can be bet on it.
OUTCOMES: Mapping[str, int] = {"1x2": 3, "corners_1x2": 3, "double_chance": 3}

#: What the fair shares of a market's selections sum to. Double chance's three
#: selections cover each outcome twice.
SHARE_TOTAL: Mapping[str, float] = {"double_chance": 2.0}

#: Markets already graded on a blend by their own rule. Their
#: `calibrated_model_prob` IS the blend, so blending it again would halve the
#: model twice.
ALREADY_ANCHORED: frozenset[str] = frozenset(
    {"total_2_5", "corners_total_9_5", "corners_total_10_5"}
)


def implied(american: object) -> float | None:
    try:
        odds = float(american)
    except (TypeError, ValueError):
        return None
    if odds != odds or odds == 0:
        return None
    return 100.0 / (odds + 100.0) if odds > 0 else -odds / (-odds + 100.0)


def _logit(p: float) -> float:
    p = min(max(float(p), 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def blend(p_model: float, p_fair: float, weight: float = ANCHOR_WEIGHT) -> float:
    """The anchored probability: model and market in logit space."""
    return _sigmoid(weight * _logit(p_model) + (1 - weight) * _logit(p_fair))


def unblend(p_anchored: float, p_fair: float, weight: float = ANCHOR_WEIGHT) -> float:
    """The model's own probability, recovered from a blend and its fair price."""
    return _sigmoid((_logit(p_anchored) - (1 - weight) * _logit(p_fair)) / weight)


def fair_shares(rows: pd.DataFrame, market: str) -> dict[str, float]:
    """Selection -> de-vigged share, from every bettable book's price.

    `rows` is one fixture's one market at one moment. The mean implied
    probability of each selection across books, normalised so the shares sum
    to what the market's outcomes sum to. Empty when a side is missing: a
    market with a side unpriced has no fair price.
    """
    if rows.empty:
        return {}
    if "book" in rows.columns:
        rows = rows[rows["book"].map(is_bettable)]
    probs = rows.assign(_p=rows["american_odds"].map(implied)).dropna(subset=["_p"])
    if probs.empty:
        return {}
    keys = probs["selection"].astype(str).str.strip().str.lower()
    per = probs.groupby(keys)["_p"].mean()
    if len(per) < OUTCOMES.get(market, 2):
        return {}
    total = float(per.sum())
    if total <= 0:
        return {}
    share = SHARE_TOTAL.get(market, 1.0)
    return {str(k): float(v) / total * share for k, v in per.items()}


def consensus_table(market_odds: pd.DataFrame | None) -> dict[tuple[str, str, str], dict[str, float]]:
    """(home, away, market) -> fair shares, from the per-book staging."""
    if market_odds is None or market_odds.empty:
        return {}
    needed = {"home_team", "away_team", "market", "selection", "american_odds"}
    if not needed.issubset(market_odds.columns):
        return {}
    table: dict[tuple[str, str, str], dict[str, float]] = {}
    for (home, away, market), rows in market_odds.groupby(["home_team", "away_team", "market"]):
        shares = fair_shares(rows, str(market))
        if shares:
            table[(str(home), str(away), str(market))] = shares
    return table


def anchored_edge(
    market: str, p_model: float, p_fair: float | None, american: object,
    weight: float = ANCHOR_WEIGHT,
) -> tuple[float | None, float | None]:
    """(anchored probability, its edge against the posted price).

    A market already anchored by its own rule passes its probability through.
    (None, None) when there is no fair price or no usable price.
    """
    price = implied(american)
    if price is None:
        return None, None
    if market in ALREADY_ANCHORED:
        return float(p_model), float(p_model) - price
    if p_fair is None or not 0 < p_fair < 1:
        return None, None
    p = blend(float(p_model), float(p_fair), weight)
    return p, p - price
