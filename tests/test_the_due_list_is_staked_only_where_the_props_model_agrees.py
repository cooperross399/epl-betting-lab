"""The Due List is staked only where the props model agrees with the price (2026-12-13).

Cooper: "evaluate the profitability of our props and due lists and find a way
for those to make money". The site tracked every priced Due List entry as a
1u-ladder bet: 1 won, 19 lost, -4.66u on 7u risked (2026-11-21 to
2026-12-12). That is what the lab measured before the list was ever shown:
over 2022/23-2025/26 a listed player scored in 18.7% of his next 380
appearances, against 28.8% for the same qualifiers when not due, an interval
that excludes zero (`data/outputs/due_list_backtest.md`). Being due is a
reason NOT to back a player. So the list stays as a list, and an entry is
tracked with units only when the props card itself (the anchored props
model) cleared its bar on that player in that market; every other entry is
graded for the hit rate and posts no units. An entry kept before this rule
carries no `staked` key and keeps the units it was tracked at.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pandas as pd

from epl_betting_lab import due_list as d

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _row(season, date, event, team, pid, *, goals=0, player=None):
    return {"season": season, "date": date, "event_id": event, "team": team, "opponent": "X",
            "player_id": pid, "player": player or f"P{pid}", "appeared": 1, "goals": goals}


def _season(season, pid, team, flags, *, player):
    start = pd.Timestamp(f"{season}-08-01") if season == 2026 else pd.Timestamp(f"{season}-08-10")
    return [_row(season, (start + pd.Timedelta(days=7 * i)).strftime("%Y-%m-%d"), f"e{season}-{i}", team, pid,
                 goals=g, player=player) for i, g in enumerate(flags)]


LOGS = (_season(2025, "1", "Arsenal", [0] * 26 + [1] * 12, player="Due Striker")
        + _season(2026, "1", "Arsenal", [0] * 8, player="Due Striker")
        + _season(2025, "3", "Chelsea", [0] * 26 + [1] * 12, player="Other Striker")
        + _season(2026, "3", "Chelsea", [0] * 8, player="Other Striker"))
FIXTURES = [
    {"event_id": "next1", "home": "Arsenal", "away": "Everton", "kickoff": "2026-10-03T14:00Z"},
    {"event_id": "next2", "home": "Chelsea", "away": "Fulham", "kickoff": "2026-10-03T16:30Z"},
]


def test_an_entry_is_staked_only_when_the_props_card_cleared_him() -> None:
    rows = d.build_due_list(pd.DataFrame(LOGS), FIXTURES, season=2026, before="2026-10-03",
                            prices={"1": (250.0, "FanDuel"), "3": (260.0, "FanDuel")}, staked_ids={"3"})
    staked = {r.player: r.staked for r in rows}
    assert staked == {"Due Striker": False, "Other Striker": True}
    assert all("staked" in r.as_dict() for r in rows)


def test_the_build_reads_who_the_props_card_cleared(tmp_path: Path) -> None:
    script = _load("build_due_list_gate", ROOT / "scripts" / "build_due_list.py")
    card = tmp_path / "player_props_card.json"
    card.write_text(json.dumps({"cleared": [
        {"player": "Other Striker", "model_player": "Other Striker", "market": "player_goal_scorer_anytime"},
        {"player": "Due Striker", "model_player": "Due Striker", "market": "player_shots_on_target"},
    ]}), encoding="utf-8")
    names = {"1": "Due Striker", "3": "Other Striker"}
    assert script.cleared_ids(card, names, "player_goal_scorer_anytime") == {"3"}
    assert script.cleared_ids(tmp_path / "missing.json", names, "player_goal_scorer_anytime") == set()


def test_the_board_carries_the_flag() -> None:
    board = _load("build_board_json_gate", ROOT / "web" / "build_board_json.py")
    rows = d.build_due_list(pd.DataFrame(LOGS), FIXTURES, season=2026, before="2026-10-03",
                            prices={"3": (260.0, "FanDuel")}, staked_ids={"3"})
    payload = d.payload(rows, removed=[], season=2026, before="2026-10-03",
                        generated_at="2026-10-02T09:00:00+00:00", headline=None)
    (entry,) = board.due_rows_for(payload, "next2")
    assert entry["staked"] is True
    (other,) = board.due_rows_for(payload, "next1")
    assert other["staked"] is False


def _settle():
    return _load("settle_due_gate", ROOT / "web" / "settle_results.py")


def _game(goals: int):
    stats = {"appearances": 1, "totalGoals": goals}
    return {"home": {"abbr": "NEW"}, "away": {"abbr": "EVE"}}, {"home": [{"id": "9", "name": "isak", "stats": stats}], "away": []}


def _entry(**extra):
    return {"player": "Isak", "playerId": "9", "team": "NEW", "market": "goals", "line": 0.5, "price": 250, **extra}


def test_an_unstaked_entry_is_graded_but_posts_no_units() -> None:
    S = _settle()
    g, lines = _game(1)
    row = S.grade_due_entry(_entry(staked=False), g, lines)
    assert row["result"] == "win" and row["units"] is None
    assert S.due_tallies([row])["units"] == 0.0


def test_a_staked_entry_and_one_kept_before_the_rule_keep_their_units() -> None:
    S = _settle()
    g, lines = _game(0)
    assert S.grade_due_entry(_entry(staked=True), g, lines)["units"] == -0.6
    assert S.grade_due_entry(_entry(), g, lines)["units"] == -0.6


def test_a_late_price_brings_its_flag_onto_the_frozen_board() -> None:
    hist = _load("site_history_gate", ROOT / "web" / "site_history.py")
    entry = {"player": "Isak", "playerId": "9", "team": "NEW", "market": "goals", "line": 0.5,
             "price": None, "book": "", "staked": False}
    game = {"id": "1", "kickoff": "2099-01-01T15:00Z", "started": False, "home": {"abbr": "NEW"}, "away": {"abbr": "EVE"}}
    kept = {"games": [{**game, "drought": [dict(entry)]}]}
    live = {"games": [{**game, "drought": [{**entry, "price": 250, "book": "FanDuel", "staked": True}]}]}
    hist.merge_late(kept, live, "2026-12-13T10:00:00+00:00")
    held = kept["games"][0]["drought"][0]
    assert held["price"] == 250 and held["staked"] is True
