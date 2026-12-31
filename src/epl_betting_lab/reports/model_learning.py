"""The model learns from its own opinions after every round (Cooper,
2026-12-31: "make sure the model is learning from itself after each matchweek
and self-improving").

The ratings already relearn every run from every final. What had stopped
learning was the card's judgement of ITSELF:

- live closing-line value scored only staked picks, and from 2026-12-07 the
  anchored 3.5% bar staked almost nothing, so the record stood still while
  every card printed leans nobody scored;
- a market the closing-line gate set aside became unstaked leans, which
  nothing scored, so it could never come back;
- the weight the card puts on the model against the books was a constant
  half for every market, whatever the close had said about that market.

This module scores EVERY opinion the card prints (best bets and leans), at
the first price it appeared at, against the last consensus before kick-off,
and re-measures each market's weight on the model from that record every run.

**The weight.** With `d` the model's disagreement with the books' fair price
when the card spoke and `m` the move of that fair price by the close, both in
logit space, the least-squares share of the disagreement the close confirmed
is ``sum(d*m) / sum(d*d)``. That share IS the weight a logit blend of model
and market should put on the model if the close is the better forecast. It is
shrunk toward the declared half as if `PRIOR_PICKS` opinions had said so, set
only from `MIN_OPINIONS` opinions, and held between `MIN_WEIGHT` and
`MAX_WEIGHT`. The floor is above zero on purpose: at zero the model's own
number cannot be recovered from a published blend and the market could never
earn its way back.

Opinions are chosen by the model's own disagreement with the price, so the
share reads low (the winner's curse): the bias is toward trusting the model
less, the safe side. The constants were fixed before any learnt weight was
read. A weight is a measurement of the model against the close. It is not
evidence of an edge, and no market here has a demonstrated edge.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from epl_betting_lab.models import anchor
from epl_betting_lab.reports.live_clv import CAPTURED

OPINIONS_FILENAME = "model_learning_opinions.csv"
WEIGHTS_FILENAME = "model_learning.json"
MARKDOWN_FILENAME = "model_learning.md"

#: The declared weight on the model: the anchor's own constant.
PRIOR_WEIGHT = anchor.ANCHOR_WEIGHT
#: The declared half counts as this many opinions.
PRIOR_PICKS = 50
#: Below this many scored opinions a market's weight is not moved.
MIN_OPINIONS = 20
MIN_WEIGHT = 0.1
MAX_WEIGHT = 0.75

#: How the closing-line gate's reason opens (`thursday_best_bets._apply_gate`).
SET_ASIDE = "Set aside:"

ALL_MARKETS = "all markets together"
SECTIONS = ("best_bets", "leans")


def _stake(row: Mapping[str, Any]) -> float:
    try:
        value = float(row.get("suggested_units"))
    except (TypeError, ValueError):
        return 0.0
    return value if value == value else 0.0


def _number(value: object) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if out == out else None


def opinions(cards: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Every best bet and lean, at the first price a card printed it.

    `staked` is whether any card staked it and `set_aside` whether the
    closing-line gate ever took its stake away: a pick the card wanted.
    """
    from epl_betting_lab.reports.card_scoreboard import _key

    seen: dict[tuple[str, ...], dict[str, Any]] = {}
    for card in cards:
        if not card.get("card_generated"):
            continue
        generated = str(card.get("generated_at", ""))
        for section in SECTIONS:
            for row in card.get(section) or []:
                if not isinstance(row, Mapping):
                    continue
                key = _key(row)
                staked = _stake(row) > 0
                set_aside = str(row.get("qualifies_reason") or "").startswith(SET_ASIDE)
                if key not in seen:
                    seen[key] = {**row, "first_seen": generated, "staked": staked, "set_aside": set_aside}
                else:
                    seen[key]["staked"] = seen[key]["staked"] or staked
                    seen[key]["set_aside"] = seen[key]["set_aside"] or set_aside
    return list(seen.values())


def _is_blend(row: Mapping[str, Any]) -> bool:
    return (
        "anchored" in str(row.get("market_prob_source") or "")
        or str(row.get("selection_rule") or "").strip() == "market_anchored"
        or str(row.get("market") or "") in anchor.ALREADY_ANCHORED
    )


def build_opinions(
    cards: Sequence[Mapping[str, Any]], feed: pd.DataFrame, *, now: pd.Timestamp | None = None
) -> pd.DataFrame:
    """Every opinion with a close on file, and what the learning reads off it:
    the model's own probability, the books' fair price when the card spoke
    and at the close."""
    from epl_betting_lab.reports.clv_review import live_replay

    frame = live_replay(cards, feed, now=now, picks=opinions(cards))
    if frame.empty:
        return frame
    model, fair_open, fair_close = [], [], []
    for _, row in frame.iterrows():
        published = _number(row.get("calibrated_model_prob"))
        fair = _number(row.get("market_prob")) if _is_blend(row) else None
        if fair is None or not 0 < fair < 1:
            fair = _number(row.get("fair_at_pick"))
        p_model = published
        if published is not None and _is_blend(row) and fair is not None and 0 < fair < 1:
            weight = _number(row.get("anchor_weight")) or anchor.ANCHOR_WEIGHT
            p_model = anchor.unblend(published, fair, weight) if weight > 0 else None
        opening, clv = _number(row.get("opening_implied")), _number(row.get("clv_points_consensus"))
        close = None if opening is None or clv is None else opening + clv / 100.0
        model.append(p_model)
        fair_open.append(fair)
        fair_close.append(close)
    frame["model_prob"] = model
    frame["fair_open"] = fair_open
    frame["fair_close"] = fair_close
    for column in ("staked", "set_aside"):
        frame[column] = frame[column].fillna(False).astype(bool)
    return frame


def _logit(p: float) -> float:
    p = min(max(float(p), 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def _measure(group: pd.DataFrame) -> dict[str, Any]:
    usable = group.dropna(subset=["model_prob", "fair_open", "fair_close"])
    usable = usable[(usable["fair_open"] > 0) & (usable["fair_open"] < 1)
                    & (usable["fair_close"] > 0) & (usable["fair_close"] < 1)]
    d = usable["model_prob"].map(_logit) - usable["fair_open"].map(_logit)
    m = usable["fair_close"].map(_logit) - usable["fair_open"].map(_logit)
    clv = pd.to_numeric(group.get("clv_points_consensus"), errors="coerce").dropna()
    out: dict[str, Any] = {
        "opinions": int(len(group)),
        "staked": int(group["staked"].sum()) if "staked" in group.columns else 0,
        "measured": int(len(usable)),
        "clv_mean": round(float(clv.mean()), 2) if len(clv) else None,
        "share": None,
        "weight": None,
    }
    denominator = float((d * d).sum())
    if len(usable) and denominator > 0:
        share = float((d * m).sum()) / denominator
        out["share"] = round(share, 3)
        if len(usable) >= MIN_OPINIONS:
            n = len(usable)
            shrunk = (n * share + PRIOR_PICKS * PRIOR_WEIGHT) / (n + PRIOR_PICKS)
            out["weight"] = round(min(max(shrunk, MIN_WEIGHT), MAX_WEIGHT), 3)
    return out


def learn(frame: pd.DataFrame) -> dict[str, Any]:
    """Each market's learnt weight on the model, and the pooled reading."""
    payload: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "prior_weight": PRIOR_WEIGHT, "prior_picks": PRIOR_PICKS,
        "min_opinions": MIN_OPINIONS, "bounds": [MIN_WEIGHT, MAX_WEIGHT],
        "markets": {}, "all": None,
    }
    if frame is None or frame.empty or "market" not in frame.columns:
        return payload
    captured = frame[frame["state"] == CAPTURED] if "state" in frame.columns else frame
    for market, group in captured.groupby("market"):
        payload["markets"][str(market)] = _measure(group)
    if len(captured):
        payload["all"] = _measure(captured)
    return payload


def weights_from(payload: Mapping[str, Any]) -> dict[str, float]:
    """market -> weight, for the markets whose weight is set and believable."""
    out: dict[str, float] = {}
    markets = payload.get("markets") if isinstance(payload, Mapping) else None
    if not isinstance(markets, Mapping):
        return out
    for market, reading in markets.items():
        weight = _number(reading.get("weight")) if isinstance(reading, Mapping) else None
        if weight is not None and MIN_WEIGHT <= weight <= MAX_WEIGHT:
            out[str(market)] = weight
    return out


def load_weights(path: Path | None) -> dict[str, float]:
    """The learnt weights the card reads. Missing, unreadable or out of
    bounds: nothing, and the card blends at the declared half."""
    if path is None or not Path(path).is_file():
        return {}
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return {}
    return weights_from(payload)


def _direction(weight: float | None) -> str:
    if weight is None:
        return "not moved"
    if weight > PRIOR_WEIGHT + 0.005:
        return "trusted more"
    if weight < PRIOR_WEIGHT - 0.005:
        return "trusted less"
    return "unchanged"


def render(payload: Mapping[str, Any]) -> str:
    lines = [
        "# What the model has learnt from its own opinions",
        "",
        "Every best bet and lean the card printed, staked or not, at the first",
        "price it appeared at, against the books' de-vigged consensus at the last",
        "observation before kick-off. The **share** is how much of the model's",
        "disagreement with the books the close confirmed; the **weight** is that",
        f"share shrunk toward the declared {PRIOR_WEIGHT:.0%} as if {PRIOR_PICKS} opinions had said",
        f"so, set from {MIN_OPINIONS} opinions, held between {MIN_WEIGHT:.0%} and {MAX_WEIGHT:.0%}. The card",
        "blends the model with the books at that weight on the next run.",
        "",
        "Opinions are chosen by the model's own disagreement with the price, so",
        "the share reads low. A weight is a measurement against the close, not",
        "evidence of an edge. **No demonstrated edge in any market.**",
        "",
    ]
    markets = payload.get("markets") or {}
    if not markets:
        return "\n".join(lines + ["_No opinion with a closing price on file yet._", ""])
    lines += [
        "| Market | Opinions | Staked | CLV (points) | Share confirmed | Weight on the model | |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]

    def _row(name: str, r: Mapping[str, Any], weight: bool = True) -> str:
        clv = "" if r.get("clv_mean") is None else f"{r['clv_mean']:+.2f}"
        share = "" if r.get("share") is None else f"{r['share']:+.2f}"
        w = r.get("weight")
        shown = (f"{w:.2f}" if w is not None else f"{PRIOR_WEIGHT:.2f} (declared)") if weight else ""
        return (f"| {name} | {r.get('opinions', 0)} | {r.get('staked', 0)} | {clv} | {share} | "
                f"{shown} | {_direction(w) if weight else ''} |")

    for market in sorted(markets, key=lambda k: -int(markets[k].get("opinions", 0))):
        lines.append(_row(market, markets[market]))
    if payload.get("all"):
        lines.append(_row(f"**{ALL_MARKETS}**", payload["all"], weight=False))
    return "\n".join(lines + [""])


def card_lines(outputs: Path) -> list[str]:
    """One line for the card's closing-line section."""
    try:
        payload = json.loads((Path(outputs) / WEIGHTS_FILENAME).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return []
    pooled = payload.get("all") if isinstance(payload, Mapping) else None
    if not isinstance(pooled, Mapping) or not pooled.get("opinions"):
        return ["- **What the model learnt**: no opinion with a closing price on file yet."]
    learnt = weights_from(payload)
    less = sorted(m for m, w in learnt.items() if w < PRIOR_WEIGHT - 0.005)
    more = sorted(m for m, w in learnt.items() if w > PRIOR_WEIGHT + 0.005)
    parts = [
        f"- **What the model learnt**: {pooled['opinions']} opinions (best bets and "
        f"leans, {pooled.get('staked', 0)} staked) scored against the close"
    ]
    if pooled.get("clv_mean") is not None:
        parts.append(f", {pooled['clv_mean']:+.2f} points on average")
    if pooled.get("share") is not None:
        parts.append(f"; the close confirmed {pooled['share']:+.0%} of the model's disagreement with the books")
    parts.append(". ")
    if less:
        parts.append("Trusted less from here: " + ", ".join(f"{m} ({learnt[m]:.2f})" for m in less) + ". ")
    if more:
        parts.append("Trusted more: " + ", ".join(f"{m} ({learnt[m]:.2f})" for m in more) + ". ")
    if not less and not more:
        parts.append(f"No market has {MIN_OPINIONS} scored opinions that move its weight off {PRIOR_WEIGHT:.2f} yet. ")
    parts.append("Not evidence of an edge.")
    return ["".join(parts)]


def save_model_learning(
    cards: Sequence[Mapping[str, Any]], feed: pd.DataFrame, output_dir: Path,
    *, now: pd.Timestamp | None = None,
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    frame = build_opinions(cards, feed, now=now)
    payload = learn(frame)
    paths = {
        "opinions": output_dir / OPINIONS_FILENAME,
        "weights": output_dir / WEIGHTS_FILENAME,
        "markdown": output_dir / MARKDOWN_FILENAME,
    }
    frame.to_csv(paths["opinions"], index=False)
    paths["weights"].write_text(json.dumps(payload, indent=2), encoding="utf-8")
    paths["markdown"].write_text(render(payload), encoding="utf-8")
    return paths
