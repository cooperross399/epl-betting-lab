"""The staked props get a closing-line record (2026-12-13).

From 2026-12-07 no team market cleared the anchored 3.5% bar, so the props
were the only Premier League picks staked, and the only staked picks with no
closing-line record: the props refresh threw its prices away each run and the
props card was overwritten. These pin the three halves: the prices are kept
(privately), the cards are archived, and each staked prop is scored against
the last price before kick-off.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

from epl_betting_lab.reports import props_clv
from epl_betting_lab.reports.card_notification import closing_line_check
from epl_betting_lab.reports.live_clv import CAPTURED, NOT_PLAYED

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "matchday-refresh.yml"

KICKOFF = "2026-12-13T15:00:00Z"


def _staging(fetched: str, rows: list[tuple[str, str, float, str]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "date": "2026-12-13",
                "commence_time": KICKOFF,
                "home_team": "Arsenal",
                "away_team": "Bournemouth",
                "market": "player_shots_on_target",
                "player": player,
                "selection": selection,
                "american_odds": price,
                "book": book,
                "notes": f"the_odds_api event abcdef1234; fetched {fetched}",
            }
            for player, selection, price, book in rows
        ]
    )


def _card(generated: str, price: float, book: str = "BetRivers") -> dict:
    return {
        "generated_at": generated,
        "picks": [
            {
                "date": "2026-12-13",
                "kickoff_time": KICKOFF,
                "home_team": "Arsenal",
                "away_team": "Bournemouth",
                "market": "player_shots_on_target",
                "player": "Bukayo Saka",
                "model_player": "Bukayo Saka",
                "selection": "Over@0.5",
                "american_odds": price,
                "book": book,
                "units": 1.0,
                "edge": 0.09,
            }
        ],
    }


def _feed() -> pd.DataFrame:
    early = props_clv.props_snapshot(_staging("2026-12-12T20:00:00Z", [
        ("Bukayo Saka", "Over@0.5", 120.0, "BetRivers"),
        ("Bukayo Saka", "Under@0.5", -150.0, "BetRivers"),
    ]))
    late = props_clv.props_snapshot(_staging("2026-12-13T12:00:00Z", [
        ("Bukayo Saka", "Over@0.5", 100.0, "BetRivers"),
        ("Bukayo Saka", "Under@0.5", -130.0, "BetRivers"),
        ("Bukayo Saka", "Over@0.5", 105.0, "FanDuel"),
    ]))
    after_kickoff = props_clv.props_snapshot(_staging("2026-12-13T16:00:00Z", [
        ("Bukayo Saka", "Over@0.5", 500.0, "BetRivers"),
    ]))
    feed = props_clv.append_snapshot(props_clv.load_feed(Path("/nonexistent")), early)
    feed = props_clv.append_snapshot(feed, late)
    return props_clv.append_snapshot(feed, after_kickoff)


def test_a_staged_props_price_becomes_a_feed_row_stamped_by_its_fetch():
    snap = props_clv.props_snapshot(_staging("2026-12-12T20:00:00Z", [
        ("Bukayo Saka", "Over@0.5", 120.0, "BetRivers"),
    ]))
    assert list(snap.columns) == list(props_clv.FEED_COLUMNS)
    row = snap.iloc[0]
    assert row["provider_event_id"] == "abcdef1234"
    assert row["observed_at"].startswith("2026-12-12T20:00:00")
    # Append-only: the same observation twice is one row.
    again = props_clv.append_snapshot(snap, snap)
    assert len(again) == 1


def test_a_staked_prop_is_scored_against_the_last_price_before_kickoff():
    cards = [_card("2026-12-12T20:05:00+00:00", 120.0)]
    frame = props_clv.build_props_clv(cards, _feed(), now=pd.Timestamp("2026-12-14", tz="UTC"))
    assert len(frame) == 1
    row = frame.iloc[0]
    assert row["state"] == CAPTURED
    # +120 taken, the same book closed +100: the price shortened, about +4.5 points.
    assert row["closing_book_odds"] == 100.0
    assert round(row["clv_points_book"], 1) == round((0.5 - 100 / 220) * 100, 1)
    # Best across books at the close is FanDuel +105.
    assert row["closing_best_odds"] == 105.0
    # Consensus from the one book quoting both sides at 0.5.
    assert row["clv_points_consensus"] is not None and row["clv_points_consensus"] > 0
    # The 16:00 observation is after kick-off and is ignored.
    assert row["lead_minutes"] == 180.0


def test_the_first_published_price_is_the_one_scored():
    cards = [_card("2026-12-12T20:05:00+00:00", 120.0), _card("2026-12-12T23:00:00+00:00", 110.0)]
    frame = props_clv.build_props_clv(cards, _feed(), now=pd.Timestamp("2026-12-14", tz="UTC"))
    assert len(frame) == 1
    assert frame.iloc[0]["opening_american_odds"] == 120.0


def test_a_prop_not_yet_played_is_counted_apart():
    frame = props_clv.build_props_clv(
        [_card("2026-12-12T20:05:00+00:00", 120.0)], _feed(), now=pd.Timestamp("2026-12-13T10:00", tz="UTC")
    )
    assert frame.iloc[0]["state"] == NOT_PLAYED


def test_one_sided_markets_carry_no_consensus_rather_than_a_false_one():
    feed = props_clv.props_snapshot(_staging("2026-12-13T12:00:00Z", [
        ("Bukayo Saka", "Yes", 400.0, "DraftKings"),
    ]))
    feed["market"] = "player_to_receive_card"
    card = _card("2026-12-12T20:05:00+00:00", 450.0, book="DraftKings")
    card["picks"][0].update({"market": "player_to_receive_card", "selection": "Yes"})
    frame = props_clv.build_props_clv([card], feed, now=pd.Timestamp("2026-12-14", tz="UTC"))
    row = frame.iloc[0]
    assert row["state"] == CAPTURED
    assert pd.isna(row["clv_points_consensus"])
    assert row["clv_points_book"] > 0


def test_the_card_is_archived_and_the_card_comment_carries_the_props_line(tmp_path):
    card = _card("2026-12-12T20:05:00+00:00", 120.0)
    path = props_clv.archive_props_card(card, tmp_path, now=datetime(2026, 12, 12, 20, 5, tzinfo=timezone.utc))
    assert path is not None and path.is_file()
    assert props_clv.load_props_cards(tmp_path / props_clv.ARCHIVE_ROOT)[0]["picks"][0]["player"] == "Bukayo Saka"
    # A card that staked nothing is not archived.
    assert props_clv.archive_props_card({"picks": []}, tmp_path) is None

    feed_path = tmp_path / "price_feed_props.csv"
    _feed().to_csv(feed_path, index=False)
    paths = props_clv.save_props_clv_reports(tmp_path, feed_path=feed_path, now=pd.Timestamp("2026-12-14", tz="UTC"))
    verdicts = json.loads(paths["verdicts"].read_text())
    assert verdicts[0]["market"] == props_clv.ALL_PROPS and verdicts[0]["picks"] == 1
    lines = closing_line_check(tmp_path)
    assert any(line.startswith("- **Player props**") and "1 of 50" in line for line in lines)
    assert "no demonstrated edge" in paths["markdown"].read_text()


def test_the_workflow_keeps_the_prices_privately_and_the_cards_in_state():
    doc = yaml.safe_load(WORKFLOW.read_text())
    steps = doc["jobs"]["refresh"]["steps"] if "refresh" in doc["jobs"] else next(iter(doc["jobs"].values()))["steps"]
    names = [s.get("name") for s in steps]
    record = names.index("Record the props prices and their closing line")
    assert names.index("Refresh the props card") < record < names.index("Email the card")
    for step in steps:
        if "upload-artifact" in str(step.get("uses", "")):
            assert "price_feed_props" not in str(step["with"]["path"])
            assert "props_clv_bets" not in str(step["with"]["path"])
        if step.get("name") == "Upload the state for the next run" or (
            "upload-artifact" in str(step.get("uses", "")) and step["with"]["name"] == "matchday-state"
        ):
            assert "data/outputs/archive/props_cards" in step["with"]["path"]
    text = WORKFLOW.read_text()
    assert "price_feed.csv price_feed_extra.csv price_feed_props.csv" in text
    assert 'REPLACING="price_feed.csv|price_feed|price_feed_props.csv|price_feed_props"' in text
    assert "record_props_prices.py --merge-from" in text


def test_no_staked_prop_still_puts_a_line_on_the_card(tmp_path):
    """From 2026-12-13 nothing cleared the props bar, and an absent line read
    as a step that never ran."""
    feed_path = tmp_path / "price_feed_props.csv"
    _feed().to_csv(feed_path, index=False)
    props_clv.save_props_clv_reports(tmp_path, feed_path=feed_path)
    lines = closing_line_check(tmp_path)
    assert any(line.startswith("- **Player props**") for line in lines)
