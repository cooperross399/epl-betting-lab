"""Would anchoring the props to the books have helped? Replayed on bought prices.

Cooper, 2026-12-13: "evaluate the profitability of our props and due lists and
find a way for those to make money". The live record (52 graded props,
2026-11-21 to 2026-12-12) is too small to choose a rule on, so the rules are
replayed here on the only bought prop prices the lab holds: shots on target
and the anytime scorer, February to May 2026, every bettable book's row
(`historical_market_odds.csv` on the private odds-history branch), priced
walk-forward by the props model exactly as `player_props_backtest` does.

The rules, declared before this report was first read:

- ``card today``: the best price across books, the shipped correction (here
  refitted before the split, applied after it), a bet when the model's
  probability beats the posted price's implied probability by 8 points.
- ``anchored, bar X``: the same model probability blended halfway in logit
  space with the books' fair probability (`models.prop_anchor`), a bet when
  the blend beats the best posted price by X. X in 2, 3.5, 5 and 8 points.

The historical prices are one-sided (Over/Yes only), so the fair probability
here is the mean implied probability across books over each market's
overround measured on the outcomes BEFORE the split (sum of implied over sum
of hits): never on the window it is scored on. Live, the card measures the
overround on the run's own two-sided pairs instead.

Every rule is scored on the held-out window only, one flat unit, a void
returns the stake. ROI carries a 95% interval from the per-bet profits. None
of this can demonstrate an edge: the lab's own arithmetic puts that at about
1,500 bets. What it can show is whether a rule bets where the price was wrong
or where the model was.

Read-only: buys nothing, writes one markdown report.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from epl_betting_lab.models.anchor import blend
from epl_betting_lab.reports.player_props_backtest import (
    _implied_probability,
    _profit,
    build_player_props_backtest,
)

REPORT_FILENAME = "props_review.md"
DEFAULT_SPLIT = "2026-04-01"
ANCHORED_BARS = (0.02, 0.035, 0.05, 0.08)
CARD_BAR = 0.08

#: Price bands the report splits every rule by (the staking ladder's).
BANDS = (("minus price", -10_000, 99), ("+100 to +199", 100, 199), ("+200 to +500", 200, 500),
         ("+501 and longer", 501, 1_000_000))


def _band(american: float) -> str:
    for label, low, high in BANDS:
        if low <= american <= high:
            return label
    return BANDS[0][0]


def outcomes(records: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """One row per priced outcome: every book's price folded, the best kept."""
    grouped: dict[tuple, dict[str, Any]] = {}
    for r in records:
        side, _, point = str(r["selection"]).casefold().partition("@")
        try:
            line = float(point) - (0.5 if float(point).is_integer() else 0.0) if point else 0.5
        except ValueError:
            line = point
        # "1+" written Over@1.0 at one book is Over@0.5 at another: one outcome.
        key = (r["date"], str(r.get("home_team", "")).casefold(), str(r.get("away_team", "")).casefold(),
               r["market"], str(r["player"]).casefold(), side.strip(), line)
        row = grouped.get(key)
        american = float(r["american"])
        if row is None:
            row = grouped[key] = {
                "date": r["date"], "market": r["market"], "player": r["player"], "selection": r["selection"],
                "probability": float(r["probability"]), "settled": bool(r["settled"]), "won": r["won"],
                "actual": r.get("actual"), "minutes": r.get("minutes"), "model_player": r.get("model_player"),
                "implied": [], "best": american, "books": set(),
            }
        row["implied"].append(_implied_probability(american))
        row["books"].add(str(r.get("book", "")))
        if american > row["best"]:
            row["best"] = american
    for row in grouped.values():
        row["consensus"] = sum(row["implied"]) / len(row["implied"])
        row["books"] = len(row["books"])
    return list(grouped.values())


def market_overround(rows: Sequence[Mapping[str, Any]], before: str) -> dict[str, float]:
    """Market -> sum of consensus implied over hits, on settled outcomes before `before`."""
    out: dict[str, float] = {}
    for market in sorted({r["market"] for r in rows}):
        settled = [r for r in rows if r["market"] == market and r["settled"] and str(r["date"]) < before]
        hits = sum(1 for r in settled if r["won"])
        implied = sum(r["consensus"] for r in settled)
        if hits > 0 and implied > 0:
            out[market] = max(1.0, implied / hits)
    return out


def _score(bets: list[tuple[Mapping[str, Any], float]]) -> dict[str, Any]:
    """Flat one unit per bet at the best price; a void returns the stake."""
    profits: list[float] = []
    wins = 0
    expected = 0.0
    voids = 0
    for row, _edge in bets:
        if not row["settled"]:
            voids += 1
            continue
        expected += _implied_probability(row["best"])
        if row["won"]:
            wins += 1
            profits.append(_profit(row["best"]))
        else:
            profits.append(-1.0)
    n = len(profits)
    out: dict[str, Any] = {"bets": len(bets), "settled": n, "voids": voids, "wins": wins,
                           "price_expected_wins": round(expected, 1), "units": round(sum(profits), 2)}
    if n:
        mean = sum(profits) / n
        out["roi"] = mean
        if n > 1:
            sd = math.sqrt(sum((p - mean) ** 2 for p in profits) / (n - 1))
            half = 1.96 * sd / math.sqrt(n)
            out["low"], out["high"] = mean - half, mean + half
    return out


def replay(rows: Sequence[Mapping[str, Any]], *, split: str, overround: Mapping[str, float]) -> dict[str, dict[str, Any]]:
    """Rule name -> its bets on the held-out window, scored, and by price band."""
    held = [r for r in rows if str(r["date"]) >= split]
    rules: dict[str, list[tuple[Mapping[str, Any], float]]] = {"card today (raw, 8%)": []}
    for bar in ANCHORED_BARS:
        rules[f"anchored, bar {bar:.1%}"] = []
    for r in held:
        price = _implied_probability(r["best"])
        edge = r["probability"] - price
        if edge >= CARD_BAR:
            rules["card today (raw, 8%)"].append((r, edge))
        ratio = overround.get(r["market"])
        if not ratio:
            continue
        fair = r["consensus"] / ratio
        if not 0 < fair < 1:
            continue
        anchored = blend(r["probability"], fair) - price
        for bar in ANCHORED_BARS:
            if anchored >= bar:
                rules[f"anchored, bar {bar:.1%}"].append((r, anchored))
    out: dict[str, dict[str, Any]] = {}
    for name, bets in rules.items():
        scored = _score(bets)
        scored["by_band"] = {label: _score([b for b in bets if _band(b[0]["best"]) == label])
                             for label, _, _ in BANDS}
        scored["by_market"] = {m: _score([b for b in bets if b[0]["market"] == m])
                               for m in sorted({b[0]["market"] for b in bets})}
        out[name] = scored
    return out


def price_calibration(rows: Sequence[Mapping[str, Any]], *, split: str) -> dict[str, dict[str, Any]]:
    """By price band, every held-out outcome: how often it won against what the best price implied."""
    held = [r for r in rows if str(r["date"]) >= split and r["settled"]]
    out = {}
    for label, _, _ in BANDS:
        inside = [r for r in held if _band(r["best"]) == label]
        if inside:
            out[label] = {"n": len(inside), "won": sum(1 for r in inside if r["won"]),
                          "best_price_implied": round(sum(_implied_probability(r["best"]) for r in inside), 1),
                          "model": round(sum(r["probability"] for r in inside), 1)}
    return out


def _pct(value: Any) -> str:
    return "-" if value is None else f"{value:+.1%}"


def render(review: Mapping[str, Any]) -> str:
    lines = ["# Props review: anchoring to the books, replayed on bought prices", ""]
    lines.append(f"Held-out window: {review['split']} onward. Correction fitted before it. "
                 f"Outcomes priced: {review['outcomes']} ({review['held_out']} held out). "
                 "One flat unit at the best bettable price; a void returns the stake.")
    lines.append("")
    lines.append("Overround measured before the split (one-sided prices): " + ", ".join(
        f"`{m}` x{v:.3f}" for m, v in review["overround"].items()) + ".")
    lines += ["", "## Every rule", "",
              "| Rule | Bets | Settled | Won | Price expected | Units | ROI | 95% interval |",
              "|:--|--:|--:|--:|--:|--:|--:|:--|"]
    for name, s in review["rules"].items():
        interval = f"{_pct(s.get('low'))} to {_pct(s.get('high'))}" if "low" in s else "-"
        lines.append(f"| {name} | {s['bets']} | {s['settled']} | {s['wins']} | {s['price_expected_wins']} | "
                     f"{s['units']:+.2f} | {_pct(s.get('roi'))} | {interval} |")
    lines += ["", "## By price band", "", "| Rule | Band | Settled | Won | Price expected | Units |", "|:--|:--|--:|--:|--:|--:|"]
    for name, s in review["rules"].items():
        for band, b in s["by_band"].items():
            if b["bets"]:
                lines.append(f"| {name} | {band} | {b['settled']} | {b['wins']} | {b['price_expected_wins']} | {b['units']:+.2f} |")
    lines += ["", "## By market", "", "| Rule | Market | Settled | Won | Units |", "|:--|:--|--:|--:|--:|"]
    for name, s in review["rules"].items():
        for market, b in s["by_market"].items():
            lines.append(f"| {name} | `{market}` | {b['settled']} | {b['wins']} | {b['units']:+.2f} |")
    lines += ["", "## Every held-out outcome by price band (bet or not)", "",
              "| Band | Outcomes | Won | Best price implied | Model said |", "|:--|--:|--:|--:|--:|"]
    for band, c in review["calibration"].items():
        lines.append(f"| {band} | {c['n']} | {c['won']} | {c['best_price_implied']} | {c['model']} |")
    lines += ["", "## Spot check: the shortest held-out prices", "",
              "| Date | Market | Book name | Matched to | Selection | Best | Books | Minutes | Actual | Won |",
              "|:--|:--|:--|:--|:--|--:|--:|--:|--:|:--|"]
    for r in review.get("spot", []):
        lines.append(f"| {r['date']} | `{r['market']}` | {r['player']} | {r.get('model_player')} | {r['selection']} | "
                     f"{r['best']:+.0f} | {r['books']} | {r.get('minutes')} | {r.get('actual')} | {r['won']} |")
    lines += ["", "No rule here demonstrates an edge: an interval that includes zero is no demonstrated edge, "
              "and separating a real one from zero takes about 1,500 bets.", ""]
    return "\n".join(lines)


def build_props_review(*, odds_path: Path | None = None, logs_path: Path | None = None,
                       split: str = DEFAULT_SPLIT) -> dict[str, Any]:
    summary = build_player_props_backtest(odds_path=odds_path, logs_path=logs_path,
                                          calibration_split=split, keep_records=True)
    rows = outcomes(summary["records"])  # type: ignore[arg-type]
    overround = market_overround(rows, split)
    return {
        "split": split,
        "outcomes": len(rows),
        "held_out": sum(1 for r in rows if str(r["date"]) >= split),
        "overround": overround,
        "rules": replay(rows, split=split, overround=overround),
        "calibration": price_calibration(rows, split=split),
        "spot": sorted((r for r in rows if str(r["date"]) >= split and r["settled"]), key=lambda r: r["best"])[:30],
    }
