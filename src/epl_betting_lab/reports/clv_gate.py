"""A market the close keeps beating is set aside (Cooper, 2026-12-07).

The card's picks were 2.63 points behind the de-vigged close over 184 picks
on 2026-12-06. Cooper asked for the markets that keep losing to the close to
be set aside until they close the gap ("do all 5"). This is that rule, and it
runs itself in both directions:

- a market is **behind** once it has `GATE_MIN_PICKS` captured picks and the
  whole 95% interval of their consensus CLV is below zero;
- its best bets are then shown as unstaked leans, with the reason;
- the leans are still captured and scored, so the market's record keeps
  growing, and the day its interval reaches zero it is back on the card.

`GATE_MIN_PICKS` is 20, not the report's 50: at 50 no market of this card
would be judged before the season ends (the most any had on 2026-12-06 was
31). An interval wholly below zero on 20 picks is a strong reading, not a
running mean. Fixed before the review was read.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from epl_betting_lab.reports.live_clv import CAPTURED

GATE_MIN_PICKS = 20
DETAIL_FILENAME = "live_clv_bets.csv"


def behind(values: pd.Series, *, min_picks: int = GATE_MIN_PICKS) -> bool:
    """True when the picks are behind the close by the gate's rule."""
    values = pd.to_numeric(values, errors="coerce").dropna()
    if len(values) < max(min_picks, 2):
        return False
    half = 1.96 * float(values.std(ddof=1)) / len(values) ** 0.5
    return float(values.mean()) + half < 0


def markets_behind(frame: pd.DataFrame, *, min_picks: int = GATE_MIN_PICKS) -> dict[str, dict[str, float]]:
    """market -> {picks, clv_mean, clv_high} for every market the gate sets aside."""
    if frame.empty or "market" not in frame.columns or "clv_points_consensus" not in frame.columns:
        return {}
    captured = frame[frame["state"] == CAPTURED] if "state" in frame.columns else frame
    out: dict[str, dict[str, float]] = {}
    for market, group in captured.groupby("market"):
        values = pd.to_numeric(group["clv_points_consensus"], errors="coerce").dropna()
        if behind(values, min_picks=min_picks):
            half = 1.96 * float(values.std(ddof=1)) / len(values) ** 0.5
            out[str(market)] = {
                "picks": int(len(values)),
                "clv_mean": round(float(values.mean()), 2),
                "clv_high": round(float(values.mean()) + half, 2),
            }
    return out


def _set_aside(path: Path | None) -> pd.DataFrame:
    """Picks the gate itself took the stake from, scored against the close
    (`reports/model_learning.py`). Without them a market set aside has no new
    pick on its record and could never come back (found 2026-12-31)."""
    if path is None or not Path(path).is_file():
        return pd.DataFrame()
    try:
        frame = pd.read_csv(path)
    except (OSError, UnicodeError, pd.errors.EmptyDataError, pd.errors.ParserError):
        return pd.DataFrame()
    needed = {"market", "clv_points_consensus", "staked", "set_aside"}
    if not needed.issubset(frame.columns):
        return pd.DataFrame()
    truthy = lambda column: frame[column].astype(str).str.strip().str.lower().eq("true")  # noqa: E731
    kept = frame[truthy("set_aside") & ~truthy("staked")]
    return kept[[c for c in ("market", "state", "clv_points_consensus") if c in kept.columns]]


def load_markets_behind(
    path: Path | None, opinions_path: Path | None = None
) -> dict[str, dict[str, float]]:
    """The gate read off this run's live CLV detail, plus the picks it set
    aside. Missing or unreadable: nothing set aside."""
    if path is None or not Path(path).is_file():
        return {}
    try:
        frame = pd.read_csv(path)
    except (OSError, UnicodeError, pd.errors.EmptyDataError, pd.errors.ParserError):
        return {}
    extra = _set_aside(opinions_path)
    if not extra.empty and {"market", "clv_points_consensus"}.issubset(frame.columns):
        columns = [c for c in ("market", "state", "clv_points_consensus") if c in frame.columns]
        frame = pd.concat([frame[columns], extra.reindex(columns=columns)], ignore_index=True)
    return markets_behind(frame)
