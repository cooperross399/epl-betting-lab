"""Closing-line value for the player props the card stakes.

Since 2026-12-07 the Premier League card's team markets are anchored to the
books' consensus with a 3.5% bar, and on every card from then to 2026-12-13
none of them cleared it: the props were the only Premier League picks staked.
They were also the only staked picks with no closing-line record at all. The
team markets' prices go to the private price feed and `live_clv` scores every
pick against them; the props refresh bought four prices per fixture per run
and threw every one away at the end of the run, and the props card was
overwritten each run, so even the picks themselves were one run deep.

This keeps both halves, as `live_clv` and `beyond_clv` do for the others:

* `archive_props_card` files each run's props card under
  `archive/props_cards/<day>/<time>/`, carried in `matchday-state` like the
  match card archive. The published card is public already (the board shows
  every pick and its price); the archive is the half that cannot be recovered.
* `props_snapshot` turns the run's staged prop prices into feed rows for
  `price_feed_props.csv`, which goes ONLY to the private price-feed
  repository (CLAUDE.md, 2026-10-31: the captured odds are never public).
* `build_props_clv` scores each staked prop, at the first price a card
  published it, against the last observation strictly before kick-off.

Three comparators, each named. `clv_points_book` is the same book's later
price: did the price this pick was taken at shorten. `clv_points_best` is the
best price across books at that moment, like for like with how the card picks
its book. `clv_points_consensus` is the de-vigged two-sided price (Over and
Under, or Yes and No, at one line, averaged over every book quoting both), the
stricter measure the team markets are judged on; most prop markets are posted
one-sided, so it is often absent, and the report counts how often.

The close here is the last Matchday Refresh before kick-off (the Closing
Snapshot does not buy props), so each row carries `lead_minutes` and the
report states the median. A reading hours out is a later price, not a close.
Nothing here moves a bar, a stake or a market; it is evidence for Cooper.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import pandas as pd

from epl_betting_lab.config import OUTPUTS_DIR, PROPS_CARD_JSON
from epl_betting_lab.reports.live_clv import (
    AHEAD,
    BEHIND,
    CAPTURED,
    MIN_PICKS_FOR_VERDICT,
    NO_KICKOFF,
    NO_LATER_PRICE,
    NOT_PLAYED,
    TOO_FEW,
    _implied,
    _judge,
)

ARCHIVE_ROOT = Path("archive") / "props_cards"
CARD_FILENAME = PROPS_CARD_JSON
FEED_FILENAME = "price_feed_props.csv"
REPORT_FILENAME = "props_clv_report.md"
DETAIL_FILENAME = "props_clv_bets.csv"
VERDICTS_FILENAME = "props_clv_verdicts.json"
ALL_PROPS = "all props together"

#: One row is one price at one book at one moment, for one player.
FEED_COLUMNS = (
    "observed_at",
    "provider_event_id",
    "commence_time",
    "home_team",
    "away_team",
    "market",
    "player",
    "selection",
    "book",
    "american_odds",
)
IDENTITY = ("observed_at", "provider_event_id", "market", "player", "selection", "book")

_EVENT = re.compile(r"event\s+([0-9a-f]{8,})", re.IGNORECASE)
_FETCHED = re.compile(r"fetched\s+(\S+)")


def _fold(value: object) -> str:
    return "" if value is None else str(value).strip().casefold()


def _side_and_line(selection: object) -> tuple[str, str]:
    text = _fold(selection)
    side, _, line = text.partition("@")
    return side, line


OPPOSITE = {"over": "under", "under": "over", "yes": "no", "no": "yes"}


# --------------------------------------------------------------------- archive
def archive_props_card(
    summary: Mapping[str, Any],
    output_dir: Path | None = None,
    *,
    now: datetime | None = None,
) -> Path | None:
    """File this run's props card under the archive, if it staked anything."""
    picks = [p for p in summary.get("picks") or [] if isinstance(p, Mapping)]
    if not picks:
        return None
    outputs = Path(OUTPUTS_DIR if output_dir is None else output_dir)
    moment = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    directory = outputs / ARCHIVE_ROOT / moment.strftime("%Y-%m-%d") / moment.strftime("%H%M%S")
    directory.mkdir(parents=True, exist_ok=True)
    record = dict(summary)
    record.setdefault("generated_at", moment.isoformat(timespec="seconds"))
    path = directory / CARD_FILENAME
    path.write_text(json.dumps(record, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    return path


def load_props_cards(archive_root: Path) -> list[dict[str, Any]]:
    """Every archived props card, oldest first."""
    if not archive_root.is_dir():
        return []
    cards = []
    for path in sorted(archive_root.glob(f"*/*/{CARD_FILENAME}")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        if isinstance(payload, Mapping):
            cards.append(dict(payload))
    return cards


def _outcome(pick: Mapping[str, Any]) -> tuple[str, ...]:
    """One outcome is one player, stat, side and line in one fixture."""
    return (
        _fold(pick.get("home_team")),
        _fold(pick.get("away_team")),
        _fold(pick.get("date")),
        _fold(pick.get("market")),
        _fold(pick.get("model_player") or pick.get("player")),
        _fold(pick.get("selection")),
    )


def first_props(cards: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Each staked prop at the first price a card published it."""
    seen: dict[tuple[str, ...], dict[str, Any]] = {}
    for card in cards:
        generated = str(card.get("generated_at") or "")
        for pick in card.get("picks") or []:
            if not isinstance(pick, Mapping):
                continue
            try:
                if float(pick.get("units") or 0) <= 0:
                    continue
            except (TypeError, ValueError):
                continue
            key = _outcome(pick)
            if key not in seen:
                seen[key] = {**pick, "first_seen": generated}
    return list(seen.values())


# ------------------------------------------------------------------------ feed
def props_snapshot(staging: pd.DataFrame) -> pd.DataFrame:
    """Feed rows from the staged props prices, stamped by their own fetch time.

    The staging notes read "the_odds_api event <id>; fetched <time>"; that
    fetch time is when the price was true, so it is the observation time.
    A row without one is not an observation and is dropped.
    """
    empty = pd.DataFrame(columns=list(FEED_COLUMNS))
    required = {"home_team", "away_team", "market", "player", "selection", "american_odds"}
    if staging is None or staging.empty or not required.issubset(staging.columns):
        return empty
    frame = staging.copy()
    notes = frame.get("notes", pd.Series("", index=frame.index)).fillna("").astype(str)
    frame["provider_event_id"] = notes.map(lambda n: (m.group(1) if (m := _EVENT.search(n)) else ""))
    fetched = notes.map(lambda n: (m.group(1) if (m := _FETCHED.search(n)) else ""))
    stamp = pd.to_datetime(fetched, errors="coerce", utc=True)
    frame["observed_at"] = stamp.map(lambda t: "" if pd.isna(t) else t.isoformat())
    frame["american_odds"] = pd.to_numeric(frame["american_odds"], errors="coerce")
    if "commence_time" not in frame.columns:
        frame["commence_time"] = ""
    if "book" not in frame.columns:
        frame["book"] = ""
    frame["book"] = frame["book"].fillna("").astype(str).str.strip()
    frame = frame[(frame["observed_at"] != "") & frame["american_odds"].notna()]
    return frame[list(FEED_COLUMNS)].reset_index(drop=True)


def load_feed(path: Path) -> pd.DataFrame:
    if not Path(path).is_file():
        return pd.DataFrame(columns=list(FEED_COLUMNS))
    try:
        frame = pd.read_csv(path)
    except (OSError, UnicodeError, pd.errors.EmptyDataError, pd.errors.ParserError):
        return pd.DataFrame(columns=list(FEED_COLUMNS))
    for column in FEED_COLUMNS:
        if column not in frame.columns:
            frame[column] = pd.NA
    return frame[list(FEED_COLUMNS)]


def append_snapshot(feed: pd.DataFrame, snapshot: pd.DataFrame) -> pd.DataFrame:
    """Append-only: a repeat observation adds nothing, an old row is never replaced."""
    if snapshot.empty:
        return feed
    combined = pd.concat([feed, snapshot], ignore_index=True) if not feed.empty else snapshot.copy()
    combined = combined.drop_duplicates(subset=list(IDENTITY), keep="first")
    return combined.sort_values(list(IDENTITY)).reset_index(drop=True)


# ------------------------------------------------------------------------- CLV
def _keyed(feed: pd.DataFrame) -> pd.DataFrame:
    frame = feed.copy()
    frame["home_key"] = frame["home_team"].map(_fold)
    frame["away_key"] = frame["away_team"].map(_fold)
    frame["market_key"] = frame["market"].map(_fold)
    frame["player_key"] = frame["player"].map(_fold)
    frame["selection_key"] = frame["selection"].map(_fold)
    frame["book_key"] = frame["book"].map(_fold)
    frame["observed"] = pd.to_datetime(frame["observed_at"], errors="coerce", utc=True)
    frame["implied"] = frame["american_odds"].map(_implied)
    return frame.dropna(subset=["observed", "implied"])


def _consensus(at_close: pd.DataFrame, selection: str) -> float | None:
    """De-vigged probability of `selection`, from books quoting both sides at its line."""
    side, line = _side_and_line(selection)
    other = OPPOSITE.get(side)
    if not other:
        return None
    mine_key = selection
    other_key = f"{other}@{line}" if line else other
    fair = []
    for _, quotes in at_close.groupby("book_key"):
        here = quotes.set_index("selection_key")["implied"]
        if mine_key in here.index and other_key in here.index:
            a, b = float(here.loc[[mine_key]].iloc[0]), float(here.loc[[other_key]].iloc[0])
            if a + b > 0:
                fair.append(a / (a + b))
    return sum(fair) / len(fair) if fair else None


def build_props_clv(
    cards: Sequence[Mapping[str, Any]],
    feed: pd.DataFrame,
    *,
    now: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """One row per staked prop, with whatever the feed can say about its close."""
    moment = now or pd.Timestamp.now(tz="UTC")
    keyed = _keyed(feed) if feed is not None and not feed.empty else pd.DataFrame()
    rows = []
    for pick in first_props(cards):
        opened = pd.to_datetime(pick.get("first_seen"), errors="coerce", utc=True)
        kickoff = pd.to_datetime(pick.get("kickoff_time") or None, errors="coerce", utc=True)
        selection = _fold(pick.get("selection"))
        record: dict[str, Any] = {
            "date": pick.get("date"),
            "home_team": pick.get("home_team"),
            "away_team": pick.get("away_team"),
            "market": _fold(pick.get("market")),
            "player": pick.get("player"),
            "selection": pick.get("selection"),
            "book": pick.get("book"),
            "units": pick.get("units"),
            "edge": pick.get("edge"),
            "opening_american_odds": pick.get("american_odds"),
            "first_seen": pick.get("first_seen"),
            "kickoff_time": pick.get("kickoff_time"),
            "closing_book_odds": None,
            "closing_best_odds": None,
            "closing_observed_at": None,
            "lead_minutes": None,
            "clv_points_book": None,
            "clv_points_best": None,
            "clv_points_consensus": None,
            "state": NO_LATER_PRICE,
        }
        if pd.isna(kickoff):
            record["state"] = NO_KICKOFF
            rows.append(record)
            continue
        if kickoff > moment:
            record["state"] = NOT_PLAYED
            rows.append(record)
            continue
        opening = _implied(pick.get("american_odds"))
        if keyed.empty or opening is None:
            rows.append(record)
            continue
        window = keyed[
            (keyed["home_key"] == _fold(pick.get("home_team")))
            & (keyed["away_key"] == _fold(pick.get("away_team")))
            & (keyed["market_key"] == record["market"])
            & (keyed["player_key"] == _fold(pick.get("player")))
            & (keyed["observed"] < kickoff)
        ]
        if not pd.isna(opened):
            window = window[window["observed"] > opened]
        mine = window[window["selection_key"] == selection]
        if mine.empty:
            rows.append(record)
            continue
        last_seen = mine["observed"].max()
        at_close = window[window["observed"] == last_seen]
        mine_close = mine[mine["observed"] == last_seen]
        best = mine_close.loc[mine_close["implied"].idxmin()]
        record.update({
            "closing_best_odds": best["american_odds"],
            "closing_observed_at": last_seen.isoformat(),
            "lead_minutes": round((kickoff - last_seen).total_seconds() / 60.0, 1),
            "clv_points_best": round((float(best["implied"]) - opening) * 100, 3),
            "state": CAPTURED,
        })
        own = mine[mine["book_key"] == _fold(pick.get("book"))]
        if not own.empty:
            latest = own.loc[own["observed"].idxmax()]
            record["closing_book_odds"] = latest["american_odds"]
            record["clv_points_book"] = round((float(latest["implied"]) - opening) * 100, 3)
        consensus = _consensus(at_close, selection)
        if consensus is not None:
            record["clv_points_consensus"] = round((consensus - opening) * 100, 3)
        rows.append(record)
    return pd.DataFrame(rows)


def props_verdicts(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """All props together first, then each market: same-book CLV, judged by the team markets' rule.

    The same book's later price is the headline because it is the one every
    captured prop has: consensus needs both sides at one line and most prop
    markets are posted one-sided. A market is behind or ahead of the close
    only when the whole 95% interval is on one side of zero, from
    `MIN_PICKS_FOR_VERDICT` picks; under that it carries its running mean.
    """
    if frame.empty:
        # Said on the card rather than left out: an absent line reads as a
        # step that did not run (it read that way from 2026-12-13, when the
        # props bar moved to 3.5% on the blend and nothing cleared it).
        return [{"market": ALL_PROPS, "picks": 0, "verdict": TOO_FEW}]
    captured = frame[frame["state"] == CAPTURED].copy()
    captured["clv_points_book"] = pd.to_numeric(captured["clv_points_book"], errors="coerce")
    captured = captured.dropna(subset=["clv_points_book"])
    out = []
    for market in sorted(frame["market"].dropna().unique()):
        values = captured.loc[captured["market"] == market, "clv_points_book"]
        out.append({"market": str(market), **_judge(values)})
    out.sort(key=lambda r: (-r["picks"], r["market"]))
    out.insert(0, {"market": ALL_PROPS, **_judge(captured["clv_points_book"])})
    return out


def render_props_verdicts(verdicts: Sequence[Mapping[str, Any]]) -> list[str]:
    """The props check, as card lines: the pooled row only. Empty when nothing is on file."""
    pooled = next((v for v in verdicts if v.get("market") == ALL_PROPS), None)
    if not pooled:
        return []
    if pooled["verdict"] == TOO_FEW:
        if not pooled.get("picks"):
            return ["- **Player props**: no staked prop with a price before kick-off on file yet."]
        return [
            f"- **Player props** (same book's later price): {pooled['picks']} of "
            f"{MIN_PICKS_FOR_VERDICT} picks needed, running {pooled['clv_mean']:+.2f} "
            "points, not judged yet."
        ]
    reading = {BEHIND: "**behind the close**", AHEAD: "**ahead of the close**"}.get(
        pooled["verdict"], "no signal yet"
    )
    return [
        f"- **Player props** (same book's later price): {reading}, "
        f"{pooled['clv_mean']:+.2f} points over {pooled['picks']} picks "
        f"(95% {pooled['clv_low']:+.2f} to {pooled['clv_high']:+.2f})."
    ]


def _mean(series: pd.Series) -> str:
    values = pd.to_numeric(series, errors="coerce").dropna()
    return f"{values.mean():+.2f} ({len(values)})" if len(values) else "—"


def render_props_clv(frame: pd.DataFrame, verdicts: Sequence[Mapping[str, Any]], *, feed_rows: int) -> str:
    captured = frame[frame["state"] == CAPTURED] if not frame.empty else frame
    lines = [
        "# Player props — closing-line value",
        "",
        "Each staked prop at the first price a card published it, against the last "
        "price observed before kick-off. Positive points mean the price shortened "
        "after the card took it.",
        "",
        f"Staked props on file: **{len(frame)}**. With a later price captured: "
        f"**{len(captured)}**. Prop observations in the private feed on this runner: "
        f"**{feed_rows:,}**.",
        "",
    ]
    if not frame.empty:
        counts = frame["state"].value_counts()
        lines += [f"- {state}: {int(n)}" for state, n in counts.items()] + [""]
    lead = pd.to_numeric(captured.get("lead_minutes", pd.Series(dtype=float)), errors="coerce").dropna()
    if len(lead):
        lines += [
            f"The last observation was a median **{lead.median():.0f} minutes** before "
            f"kick-off (range {lead.min():.0f}–{lead.max():.0f}). The Closing Snapshot "
            "does not buy props, so this is the last Matchday Refresh: a later price, "
            "and at a long lead not a close.",
            "",
        ]
    lines += [
        "`book` is the same book's later price, `best` the best price across books, "
        "`consensus` the de-vigged two-sided price where a book quotes both sides "
        "(count in brackets).",
        "",
        "| Market | Picks | Captured | Book | Best | Consensus |",
        "|:--|--:|--:|--:|--:|--:|",
    ]
    for market, group in frame.groupby("market") if not frame.empty else []:
        got = group[group["state"] == CAPTURED]
        lines.append(
            f"| `{market}` | {len(group)} | {len(got)} | {_mean(got['clv_points_book'])} | "
            f"{_mean(got['clv_points_best'])} | {_mean(got['clv_points_consensus'])} |"
        )
    lines += ["", "## Reading", ""]
    for row in verdicts:
        name = "All props together" if row["market"] == ALL_PROPS else f"`{row['market']}`"
        if row["verdict"] == TOO_FEW:
            running = f", running {row['clv_mean']:+.2f}" if row.get("clv_mean") is not None else ""
            lines.append(f"- {name}: {row['picks']} of {MIN_PICKS_FOR_VERDICT} needed{running}, not judged.")
        else:
            lines.append(
                f"- {name}: {row['verdict']}, {row['clv_mean']:+.2f} points over {row['picks']} "
                f"(95% {row['clv_low']:+.2f} to {row['clv_high']:+.2f})."
            )
    lines += [
        "",
        "Every prop market: no demonstrated edge. This is closing-line evidence "
        "for Cooper; it moves no bar, stake or market on its own.",
        "",
    ]
    return "\n".join(lines)


def save_props_clv_reports(
    output_dir: Path | None = None,
    *,
    feed_path: Path,
    now: pd.Timestamp | None = None,
) -> dict[str, Path]:
    outputs = Path(OUTPUTS_DIR if output_dir is None else output_dir)
    outputs.mkdir(parents=True, exist_ok=True)
    cards = load_props_cards(outputs / ARCHIVE_ROOT)
    feed = load_feed(feed_path)
    frame = build_props_clv(cards, feed, now=now)
    verdicts = props_verdicts(frame)
    paths = {
        "detail": outputs / DETAIL_FILENAME,
        "markdown": outputs / REPORT_FILENAME,
        "verdicts": outputs / VERDICTS_FILENAME,
    }
    frame.to_csv(paths["detail"], index=False)
    paths["verdicts"].write_text(json.dumps(verdicts, indent=2) + "\n", encoding="utf-8")
    paths["markdown"].write_text(render_props_clv(frame, verdicts, feed_rows=len(feed)), encoding="utf-8")
    return paths
