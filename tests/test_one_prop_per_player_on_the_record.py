"""One prop per player per match on the public record (2026-12-13).

The card stakes one prop per player per match (`_one_stake_per_player`), but
the record grades the frozen board plus every prop a later build adds
(`site_history.merge_late`), keyed on player, market, side AND line. Each
props refresh re-chose the player's best prop, so the record carried every
one of them: Vitaly Janelt on 5 Dec held shots 1.5, shots on target, anytime
goal and shots 0.5, four stakes on one afternoon, and 52 graded props came
from 42 player-matches. A later build may now add a prop only for a player
the frozen board holds none for in that match; the first one published wins.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from epl_betting_lab.config import PROJECT_ROOT

SCRIPT = PROJECT_ROOT / "web" / "site_history.py"
FUTURE = "2099-01-01T15:00Z"


def _module():
    spec = importlib.util.spec_from_file_location("site_history_one_prop", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _prop(player: str, market: str, line: float, price: int) -> dict:
    return {"gameId": "1", "player": player, "team": "BRE", "market": market, "side": "over",
            "line": line, "price": price, "book": "FanDuel", "kind": "bet", "units": 1}


def _board(rows: list[dict]) -> dict:
    return {"windowStart": "2026-12-05", "generatedAt": "2026-12-05T09:00:00+00:00",
            "props": {"status": "ok", "rows": rows},
            "games": [{"id": "1", "kickoff": FUTURE, "started": False, "home": {"abbr": "BRE"},
                       "away": {"abbr": "AVL"}, "drought": []}]}


def test_a_later_build_adds_no_second_prop_on_a_player_already_staked(tmp_path) -> None:
    kept = _board([_prop("Vitaly Janelt", "shots", 1.5, 550)])
    later = _board([_prop("Vitaly Janelt", "goals", 0.5, 1200), _prop("Vitaly Janelt", "shots", 0.5, 107),
                    _prop("Matty Cash", "booked", 0.5, 425)])
    added = _module().merge_late(kept, later, "2026-12-05T10:00:00+00:00")
    rows = kept["props"]["rows"]
    assert [(r["player"], r["market"]) for r in rows] == [("Vitaly Janelt", "shots"), ("Matty Cash", "booked")]
    assert added["props"] == 1


def test_two_props_on_one_new_player_in_one_build_keep_the_first(tmp_path) -> None:
    kept = _board([])
    later = _board([_prop("Jordan Henderson", "shots_on_target", 0.5, 380),
                    _prop("Jordan Henderson", "goals", 0.5, 1300)])
    _module().merge_late(kept, later, "2026-12-05T10:00:00+00:00")
    assert [r["market"] for r in kept["props"]["rows"]] == ["shots_on_target"]


SETTLE = PROJECT_ROOT / "web" / "settle_results.py"


def _settle():
    spec = importlib.util.spec_from_file_location("settle_one_prop", SETTLE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_grader_restates_history_at_one_prop_per_player_per_match() -> None:
    """Frozen boards already hold the duplicates; grading reads the first only, and every kept night is re-settled."""
    mod = _settle()
    boards = [_board([_prop("Vitaly Janelt", "shots", 1.5, 550), _prop("Vitaly Janelt", "goals", 0.5, 1200)]),
              _board([_prop("Vitaly Janelt", "shots", 0.5, 107), _prop("Matty Cash", "booked", 0.5, 425)])]
    rows = mod.published_props(boards, {"1": None})
    assert [(r["player"], r["market"], r["line"]) for r in rows] == [("Vitaly Janelt", "shots", 1.5), ("Matty Cash", "booked", 0.5)]
    assert mod.GRADING >= 3
