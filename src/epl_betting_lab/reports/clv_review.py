"""Would the card's five closing-line changes have helped? (Cooper, 2026-12-07)

The 2026-12-06 card was 2.63 points behind the de-vigged close over 184
picks. Cooper: "do all 5". This scores each change three ways, reading only
prices the card did not choose:

1. **The card's own picks against the close** (`live_replay`): every staked
   pick with a closing consensus, at the price it was first published, with
   the model probability the card held. Each rule is replayed on those picks
   and the kept picks' consensus CLV is reported. The same picks taken at the
   EARLIEST price the feed holds for them answers "bet earlier".
2. **1X2 on Football-Data's history** (old ratings, as the card runs), by
   season block, with closing-line value against the closing average.
3. **The bought 2025/26 draw-no-bet, double-chance and BTTS prices**, for
   return, capped at eight a round.

The CLV gate is replayed walk-forward: a pick is set aside only on picks of
its market that had kicked off before it was published.

Nothing here buys a price. None of it is evidence of an edge.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
import pandas as pd

from epl_betting_lab.models import anchor
from epl_betting_lab.reports import live_clv
from epl_betting_lab.reports.clv_gate import GATE_MIN_PICKS, behind

#: Price-edge bars tried on the anchored probability. 0.035 is today's MIN_EDGE.
BARS: tuple[float, ...] = (0.0, 0.02, 0.035, 0.05, 0.07)

#: How far after publication the card's own run may have recorded its prices.
PICK_WINDOW = pd.Timedelta(hours=3)


def _observed_moment(window: pd.DataFrame, at: pd.Timestamp) -> pd.DataFrame:
    """The observation nearest a pick's publication: the latest at or before
    it plus `PICK_WINDOW`, the card's own run recording its prices after the
    card was built."""
    eligible = window[window["observed"] <= at + PICK_WINDOW]
    if eligible.empty:
        return eligible
    last = eligible["observed"].max()
    return eligible[eligible["observed"] == last]


def live_replay(
    cards: Sequence[Mapping[str, Any]], feed: pd.DataFrame, *, now: pd.Timestamp | None = None,
    picks: Sequence[Mapping[str, Any]] | None = None,
) -> pd.DataFrame:
    """The card's captured picks with what each rule needs to replay them."""
    frame = live_clv.build_live_clv(cards, feed, now=now, picks=picks)
    if frame.empty:
        return frame
    frame = frame[frame["state"] == live_clv.CAPTURED].copy()
    if frame.empty or feed.empty:
        return frame
    keyed = live_clv._feed_keys(feed)
    fair_open, earliest_clv, earliest_at = [], [], []
    for _, row in frame.iterrows():
        identity, market, selection = live_clv._key(row)
        opened = pd.to_datetime(row.get("first_seen"), errors="coerce", utc=True)
        kickoff = pd.to_datetime(row.get("kickoff_time"), errors="coerce", utc=True)
        window = keyed[
            (keyed["identity"] == identity)
            & (keyed["market_key"] == market)
            & (keyed["observed"] < kickoff)
        ]
        moment = _observed_moment(window, opened) if not pd.isna(opened) else window.iloc[0:0]
        shares = anchor.fair_shares(moment, market) if not moment.empty else {}
        fair_open.append(shares.get(selection))
        mine = window[window["selection_key"] == selection]
        if mine.empty:
            earliest_clv.append(None)
            earliest_at.append(None)
            continue
        first = mine["observed"].min()
        best_first = float(mine.loc[mine["observed"] == first, "implied"].min())
        close = row.get("clv_points_consensus")
        opening = row.get("opening_implied")
        if close is None or pd.isna(close) or opening is None or pd.isna(opening):
            earliest_clv.append(None)
        else:
            consensus_close = float(opening) + float(close) / 100.0
            earliest_clv.append(round((consensus_close - best_first) * 100, 3))
        earliest_at.append(first.isoformat())
    frame["fair_at_pick"] = fair_open
    frame["clv_if_earliest"] = earliest_clv
    frame["earliest_observed_at"] = earliest_at
    for column in ("clv_points_consensus", "clv_points_best", "calibrated_model_prob", "opening_implied"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame.reset_index(drop=True)


def anchored_keep(frame: pd.DataFrame, bar: float) -> pd.Series:
    """Which picks the anchored rule at `bar` keeps."""
    kept = []
    for _, row in frame.iterrows():
        p = row.get("calibrated_model_prob")
        if p is None or pd.isna(p):
            kept.append(False)
            continue
        fair = row.get("fair_at_pick")
        fair = None if fair is None or pd.isna(fair) else float(fair)
        if "anchored" in str(row.get("market_prob_source") or ""):
            # Published already blended (from 2026-12-07): not blended twice.
            price = anchor.implied(row.get("opening_american_odds"))
            edge = None if price is None else float(p) - price
        else:
            _, edge = anchor.anchored_edge(str(row["market"]), float(p), fair, row.get("opening_american_odds"))
        kept.append(edge is not None and edge >= bar)
    return pd.Series(kept, index=frame.index, dtype=bool)


def gate_keep(frame: pd.DataFrame, *, min_picks: int = GATE_MIN_PICKS) -> pd.Series:
    """Walk-forward: set aside a pick whose market was behind the close on the
    picks that had kicked off before it was published."""
    opened = pd.to_datetime(frame["first_seen"], errors="coerce", utc=True)
    kickoff = pd.to_datetime(frame["kickoff_time"], errors="coerce", utc=True)
    kept = []
    for index, row in frame.iterrows():
        prior = frame[
            (frame["market"] == row["market"]) & (kickoff < opened.loc[index])
        ]["clv_points_consensus"].dropna()
        kept.append(not behind(prior, min_picks=min_picks))
    return pd.Series(kept, index=frame.index, dtype=bool)


def _summary(name: str, picks: pd.DataFrame, column: str = "clv_points_consensus") -> dict[str, Any]:
    values = picks[column].dropna()
    row: dict[str, Any] = {"rule": name, "picks": int(len(values))}
    if len(values):
        row["clv_mean"] = round(float(values.mean()), 2)
    if len(values) > 1:
        half = 1.96 * float(values.std(ddof=1)) / len(values) ** 0.5
        row["clv_low"] = round(row["clv_mean"] - half, 2)
        row["clv_high"] = round(row["clv_mean"] + half, 2)
    if "clv_points_best" in picks and column == "clv_points_consensus":
        best = picks["clv_points_best"].dropna()
        if len(best):
            row["best_price_clv"] = round(float(best.mean()), 2)
    return row


def live_rules(frame: pd.DataFrame) -> pd.DataFrame:
    """Every rule's kept picks and their consensus CLV."""
    if frame.empty:
        return pd.DataFrame()
    rows = [_summary("card as it ran", frame)]
    rows.append(_summary("card, taken at the earliest captured price", frame, "clv_if_earliest"))
    gate = gate_keep(frame)
    rows.append(_summary(f"CLV gate ({GATE_MIN_PICKS}+ picks, interval below zero)", frame[gate]))
    for bar in BARS:
        keep = anchored_keep(frame, bar)
        rows.append(_summary(f"anchored, bar {bar:.1%}", frame[keep]))
        rows.append(_summary(f"anchored, bar {bar:.1%}, plus gate", frame[keep & gate]))
    rows.append(_summary("no fair price at pick time (cannot be anchored)", frame[frame["fair_at_pick"].isna()]))
    return pd.DataFrame(rows)


def live_by_market(frame: pd.DataFrame, bar: float) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame()
    keep = anchored_keep(frame, bar)
    out = []
    for market, group in frame.groupby("market"):
        kept = group[keep.loc[group.index]]
        out.append({
            "market": market,
            "picks": int(group["clv_points_consensus"].notna().sum()),
            "clv": round(float(group["clv_points_consensus"].mean()), 2),
            "best_price_clv": round(float(group["clv_points_best"].mean()), 2),
            "clv_if_earliest": round(float(group["clv_if_earliest"].mean()), 2) if group["clv_if_earliest"].notna().any() else None,
            f"kept_at_{bar:.3f}": int(len(kept)),
            "kept_clv": round(float(kept["clv_points_consensus"].mean()), 2) if len(kept) else None,
        })
    return pd.DataFrame(out).sort_values("picks", ascending=False)


# --- history -----------------------------------------------------------------


def _anchored_columns(frame: pd.DataFrame, model_column: str) -> pd.DataFrame:
    frame = frame.copy()
    price = np.array([anchor.implied(a) for a in frame["american_odds"]], dtype=float)
    blended = np.array([
        anchor.blend(p, f) if f == f else np.nan
        for p, f in zip(frame[model_column].astype(float), frame["p_market"].astype(float))
    ])
    frame["anchored_edge"] = blended - price
    return frame


def history_rules(frame: pd.DataFrame, *, model_column: str = "calibrated_model_prob") -> list[tuple[str, pd.DataFrame]]:
    """(rule, bets) for the card's rule and each anchored bar, capped per round."""
    from epl_betting_lab.config import MAX_DEFAULT_JUICE
    from epl_betting_lab.reports.market_review import cap_per_round

    frame = _anchored_columns(frame, model_column)
    price = frame["american_odds"].astype(float)
    in_range = (price >= MAX_DEFAULT_JUICE) & (price <= 600)
    out = [("card", cap_per_round(frame[frame["status"].astype(str).str.upper() == "BETTABLE"].copy(), "calibrated_edge"))]
    for bar in BARS:
        chosen = in_range & frame["anchored_edge"].notna() & (frame["anchored_edge"] >= max(bar, 1e-9))
        out.append((f"anchored, bar {bar:.1%}", cap_per_round(frame[chosen].copy(), "anchored_edge")))
    return out


def one_x_two_history(probs: pd.DataFrame) -> pd.DataFrame:
    from epl_betting_lab.reports.market_review import one_x_two_frame, score
    from epl_betting_lab.reports.out_of_sample import TEST_SEASONS, TRAIN_SEASONS

    frame = one_x_two_frame(probs)
    rows = []
    for block, seasons in (("rule seasons", TRAIN_SEASONS), ("held out", TEST_SEASONS)):
        part = frame[frame["season"].isin(set(seasons))]
        for rule, bets in history_rules(part):
            rows.append({"block": block, "rule": rule, **score(bets)})
    return pd.DataFrame(rows)


def derived_history(scored: pd.DataFrame) -> pd.DataFrame:
    from epl_betting_lab.reports.derived_market_backtest import american_to_profit
    from epl_betting_lab.reports.market_review import score, with_market_probability

    frame = with_market_probability(
        scored[scored["market"].isin(["draw_no_bet", "double_chance", "btts"])]
    )
    frame["profit"] = [
        0.0 if bool(p) else american_to_profit(float(a), bool(w))
        for a, w, p in zip(frame["american_odds"], frame["won"], frame["push"])
    ]
    rows = []
    for rule, bets in history_rules(frame):
        rows.append({"rule": rule, **score(bets)})
    return pd.DataFrame(rows)


def _table(frame: pd.DataFrame | None) -> list[str]:
    if frame is None or frame.empty:
        return ["_Nothing to show._", ""]
    return [frame.to_markdown(index=False), ""]


def render(live: pd.DataFrame, live_market: pd.DataFrame, one_x_two: pd.DataFrame | None,
           derived: pd.DataFrame | None, notes: Sequence[str]) -> str:
    lines = [
        "# Closing-line review",
        "",
        "Cooper, 2026-12-07: \"do all 5\". Consensus CLV is the de-vigged "
        "closing consensus minus the implied probability of the price taken, "
        "in points; negative means the close says the price was worse than "
        "fair. Best-price CLV compares best price to best price. No rule here "
        "is evidence of an edge.",
        "",
        "## The card's own picks, replayed",
        "",
        *_table(live),
        "## By market (anchored at the shipped bar)",
        "",
        *_table(live_market),
        "## 1X2 on Football-Data's history (old ratings, with CLV)",
        "",
        *_table(one_x_two),
        "## Bought 2025/26 draw-no-bet, double chance and BTTS",
        "",
        *_table(derived),
        "## Notes",
        "",
        *[f"- {note}" for note in notes],
        "",
    ]
    return "\n".join(lines)
