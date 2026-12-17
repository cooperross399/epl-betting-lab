"""The site grades the pick the card held at kick-off, not the first board built.

A round's board is frozen the first time its date is built, sometimes a week
before kick-off, and the record graded only that copy. Checked on 2026-12-17
against the card feed: of 54 graded team picks, 33 were no longer on the card
at kick-off (-4.97u) and 21 still were (+0.79u); every team pick graded on
12-14 December had been dropped on 7 December. Cooper chose, on a decision
card the same day, "Grade the kick-off card, restate past".

`web/kickoff_picks.py` reads the archived cards: the last generated card
before a fixture's kick-off decides its pick, at the price of the first card
in the unbroken run that named that pick. The pick first frozen is kept beside
it as `firstPick`. A fixture with no archived card before kick-off, or one not
yet kicked off, is left alone.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

from epl_betting_lab.config import PROJECT_ROOT

SCRIPT = PROJECT_ROOT / "web" / "kickoff_picks.py"
NOW = datetime(2026, 12, 15, tzinfo=timezone.utc)


def _module():
    spec = importlib.util.spec_from_file_location("kickoff_picks_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _row(market: str, selection: str, price: int, home="Arsenal", away="Bournemouth") -> dict:
    return {"home_team": home, "away_team": away, "market": market, "selection": selection,
            "american_odds": price, "book": "FanDuel", "calibrated_edge": 0.05,
            "calibrated_model_prob": 0.5, "suggested_units": 1.0, "bet_down_to_american": price - 10}


def _card(lab: Path, day: str, time: str, best=(), leans=(), passes=(), generated=True,
          window="2026-12-12 through 2026-12-14") -> None:
    folder = lab / "data" / "outputs" / "archive" / "automated_cards" / day / time
    folder.mkdir(parents=True)
    (folder / "automated_card.json").write_text(json.dumps({
        "card_generated": generated, "window_label": window,
        "best_bets": list(best), "leans": list(leans), "passes_or_avoids": list(passes)}))


def _frozen(tmp: Path, pick: dict | None, kickoff="2026-12-13T14:00Z", gid="1") -> Path:
    hist = tmp / "dist" / "history"
    hist.mkdir(parents=True, exist_ok=True)
    path = hist / "2026-12-12.json"
    path.write_text(json.dumps({
        "generatedAt": "2026-12-07T10:00:00Z", "windowStart": "2026-12-12",
        "teams": {"ARS": {"name": "Arsenal"}, "BOU": {"name": "Bournemouth"}},
        "games": [{"id": gid, "kickoff": kickoff, "home": {"abbr": "ARS"}, "away": {"abbr": "BOU"},
                   "pick": pick}]}))
    return path


def _first(price=125) -> dict:
    return {"kind": "bet", "market": "team_total_home_1_5", "label": "Arsenal under 1.5 goals", "price": price}


def _game(path: Path) -> dict:
    return json.loads(path.read_text())["games"][0]


def test_a_pick_the_card_dropped_before_kickoff_is_not_graded_as_a_bet(tmp_path):
    _card(tmp_path, "2026-12-07", "090000", best=[_row("team_total_home_1_5", "under", 125)])
    _card(tmp_path, "2026-12-07", "220000", passes=[_row("team_total_home_1_5", "under", 120)])
    _card(tmp_path, "2026-12-13", "010000", passes=[_row("team_total_home_1_5", "under", 118)])
    path = _frozen(tmp_path, _first())
    _module().restate(path.parent, tmp_path, NOW)
    game = _game(path)
    assert game["pick"]["kind"] == "pass"
    assert game["firstPick"] == _first()
    assert game["pickBasis"] == "kickoff"


def test_a_pick_that_stood_keeps_the_price_first_published(tmp_path):
    _card(tmp_path, "2026-12-07", "090000", best=[_row("team_total_home_1_5", "under", 125)])
    _card(tmp_path, "2026-12-13", "010000", best=[_row("team_total_home_1_5", "under", 105)])
    path = _frozen(tmp_path, _first(125))
    _module().restate(path.parent, tmp_path, NOW)
    game = _game(path)
    assert game["pick"] == _first(125)
    assert "firstPick" not in game
    assert game["pickBasis"] == "kickoff"


def test_a_pick_the_card_added_later_is_graded_at_the_price_it_first_showed(tmp_path):
    _card(tmp_path, "2026-12-07", "090000", passes=[_row("1x2", "home", -150)])
    _card(tmp_path, "2026-12-10", "090000", best=[_row("total_2_5", "under", 120)])
    _card(tmp_path, "2026-12-12", "090000", best=[_row("total_2_5", "under", 104)])
    _card(tmp_path, "2026-12-13", "150000", best=[_row("1x2", "home", -140)])  # after kick-off: ignored
    path = _frozen(tmp_path, None)
    _module().restate(path.parent, tmp_path, NOW)
    game = _game(path)
    assert (game["pick"]["kind"], game["pick"]["market"], game["pick"]["price"]) == ("bet", "total_2_5", 120)


def test_a_card_that_did_not_generate_or_names_another_round_decides_nothing(tmp_path):
    _card(tmp_path, "2026-12-07", "090000", best=[_row("team_total_home_1_5", "under", 125)])
    _card(tmp_path, "2026-12-11", "090000", generated=False)
    _card(tmp_path, "2026-12-12", "090000", window="2026-08-21 through 2026-08-24")
    path = _frozen(tmp_path, _first())
    _module().restate(path.parent, tmp_path, NOW)
    assert _game(path)["pick"] == _first()


def test_a_fixture_not_yet_kicked_off_or_with_no_card_on_file_is_left_alone(tmp_path):
    _card(tmp_path, "2026-12-07", "220000", passes=[_row("team_total_home_1_5", "under", 120)])
    path = _frozen(tmp_path, _first(), kickoff="2026-12-20T14:00Z")
    _module().restate(path.parent, tmp_path, NOW)
    assert "pickBasis" not in _game(path) and _game(path)["pick"] == _first()

    other = tmp_path / "other"
    path = _frozen(other, _first())
    _module().restate(path.parent, other, NOW)
    assert _game(path)["pick"] == _first()
    assert _game(path)["pickBasis"] == "first board"


def test_a_fixture_already_decided_is_never_decided_again(tmp_path):
    _card(tmp_path, "2026-12-07", "220000", passes=[_row("team_total_home_1_5", "under", 120)])
    path = _frozen(tmp_path, _first())
    board = json.loads(path.read_text())
    board["games"][0]["pickBasis"] = "kickoff"
    path.write_text(json.dumps(board))
    _module().restate(path.parent, tmp_path, NOW)
    assert _game(path)["pick"] == _first()


def test_every_kept_night_is_settled_again_under_the_new_rule():
    spec = importlib.util.spec_from_file_location("settle_for_grading", PROJECT_ROOT / "web" / "settle_results.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.GRADING >= 4


def test_the_publish_runs_it_before_settlement():
    text = (PROJECT_ROOT / ".github" / "workflows" / "publish-board.yml").read_text()
    assert text.index("web/site_history.py --data") < text.index("web/kickoff_picks.py") < text.index("web/settle_results.py --data")
