"""A night with one prop the feed cannot answer still reaches All results.

Found 2026-12-02 (Cooper: "make sure our props are being graded and recorded
on the website"). The site's All results (tracker.json) and Track record
(record.json) read only nights kept under `history/settled/`, and a night is
kept only once nothing on it is unread, or once it is fourteen days old.
On 29 November Declan Rice's shots prop was published and Rice was not in
Arsenal's matchday squad; on 28 November the props feed wrote "Florentino
Luis" where ESPN writes "Florentino". Each left one prop ungraded, so every
graded team pick and prop of both rounds was missing from All results for a
fortnight while the season line on the board counted them.

Two fixes, each pinned here:
* a night settled but still waiting is written to `history/pending/<day>.json`
  and the pages read it until the kept copy replaces it;
* a prop whose player the feed names by part of the name (one player on that
  side, and only one, whose words are all in the other's) is graded on him.
  A player the feed does not name at all still stays ungraded, never void.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import date
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[1] / "web"
DAY = date(2026, 11, 29)
GID = "401878753"


def _load(name: str, alias: str):
    spec = importlib.util.spec_from_file_location(alias, WEB / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _player(pid, name, appeared=1, **stats):
    base = {"appearances": float(appeared), "totalShots": 0.0, "shotsOnTarget": 0.0, "totalGoals": 0.0,
            "goalAssists": 0.0, "yellowCards": 0.0, "redCards": 0.0, "saves": 0.0}
    base.update({k: float(v) for k, v in stats.items()})
    return {"athlete": {"id": pid, "displayName": name}, "stats": [{"name": k, "value": v} for k, v in base.items()]}


SUMMARY = {"rosters": [
    {"homeAway": "home", "roster": [_player("1", "Florentino", totalShots=2, shotsOnTarget=1),
                                    _player("2", "Martin Ødegaard", totalShots=1)]},
    {"homeAway": "away", "roster": [_player("10", "Erling Haaland", totalShots=5),
                                    _player("11", "Nico O'Reilly", totalShots=1),
                                    _player("12", "Nico González", totalShots=0)]},
]}


def _prop(player, market, line, team="ARS", price=150):
    return {"gameId": GID, "player": player, "team": team, "opp": "MNC" if team == "ARS" else "ARS",
            "market": market, "side": "over", "line": line, "price": price, "book": "DraftKings",
            "kind": "bet", "units": 1}


def _board(rows):
    return {"season": "2026-27", "generatedAt": "2026-11-28T09:00:00Z", "windowLabel": "2026-11-29",
            "teams": {"ARS": {"name": "Arsenal"}, "MNC": {"name": "Man City"}},
            "games": [{"id": GID, "kickoff": "2026-11-29T16:30Z",
                       "home": {"abbr": "ARS", "winProb": 0.45}, "away": {"abbr": "MNC", "winProb": 0.3},
                       "drawProb": 0.25, "total": {"overProb": 0.5},
                       "pick": {"kind": "bet", "market": "corners_1x2", "label": "Man City most corners", "price": 150}}],
            "props": {"status": "ok", "note": "", "rows": rows}}


@pytest.fixture
def settle(monkeypatch):
    module = _load("settle_results.py", "settle_pending_nights")
    monkeypatch.setattr(module, "finals", lambda sport, day: {GID: {"home": 1, "away": 1, "finish": "REG"}})
    summary = {**SUMMARY, "boxscore": {"teams": [
        {"homeAway": "home", "statistics": [{"name": "wonCorners", "displayValue": "4"}]},
        {"homeAway": "away", "statistics": [{"name": "wonCorners", "displayValue": "7"}]}]}}
    monkeypatch.setattr(module, "match_summary", lambda sport, gid: summary)
    return module


def _row(props, player):
    (row,) = [r for r in props["rows"] if r["player"] == player]
    return row


def test_a_player_the_feed_names_by_part_of_his_name_is_graded(settle) -> None:
    latest, _ = settle.settle_day("epl", DAY, [_board([_prop("Florentino Luis", "shots", 1.5)])])
    assert (_row(latest["props"], "Florentino Luis")["actual"], _row(latest["props"], "Florentino Luis")["result"]) == (2, "win")


def test_a_partial_name_two_players_share_is_not_guessed(settle) -> None:
    latest, waiting = settle.settle_day("epl", DAY, [_board([_prop("Nico", "shots", 0.5, team="MNC")])])
    assert _row(latest["props"], "Nico")["result"] is None and waiting is True


def test_a_player_not_in_the_squad_stays_ungraded_never_void(settle) -> None:
    latest, waiting = settle.settle_day("epl", DAY, [_board([_prop("Declan Rice", "shots", 1.5)])])
    assert _row(latest["props"], "Declan Rice")["result"] is None and waiting is True


def test_a_waiting_night_reaches_the_tracker_and_record_until_it_is_kept(settle, tmp_path: Path) -> None:
    pages = _load("build_site_pages.py", "bsp_pending_nights")
    boards = [_board([_prop("Declan Rice", "shots", 1.5), _prop("Martin Ødegaard", "shots", 0.5)])]
    hist = tmp_path / "history"
    today = date(2026, 12, 2)
    # Settled on a later morning: the 29th is three days old and still waiting on Rice.
    latest, waiting = settle.settle_day("epl", today, boards)
    settle.season_record("epl", today, hist, boards, latest, waiting)
    assert not (hist / "settled" / f"{DAY.isoformat()}.json").exists(), "still waiting, so not kept"
    assert (hist / "pending" / f"{DAY.isoformat()}.json").is_file()

    tracker = pages.tracker(hist, "2026-12-02T09:00:00Z")
    got = {(r["group"], r.get("player"), r["result"]) for r in tracker["rows"]}
    assert ("team", None, "win") in got, "the graded corner pick is on All results"
    assert ("props", "Martin Ødegaard", "win") in got, "the graded prop is on All results"
    assert pages.track_record(hist, "2026-12-02T09:00:00Z")["games"] == 1

    # Once the night is kept, the pending copy goes, and nothing is counted twice.
    later = date(2026, 12, 20)
    latest, waiting = settle.settle_day("epl", later, boards)
    settle.season_record("epl", later, hist, boards, latest, waiting)
    assert (hist / "settled" / f"{DAY.isoformat()}.json").is_file()
    assert not (hist / "pending" / f"{DAY.isoformat()}.json").exists()
    assert len(pages.tracker(hist, "2026-12-20T09:00:00Z")["rows"]) == 2
