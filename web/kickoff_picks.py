#!/usr/bin/env python3
"""Make each played fixture's frozen pick the one the card held at kick-off.

    python web/kickoff_picks.py --lab . --data dist/data

Run after `site_history.py` and before `settle_results.py`.

A round's board is frozen the first time its date is built, which can be a
week or more before kick-off, and the record graded only that copy. The card
is rebuilt three times a day until then, so the record was grading picks the
card had already dropped: of 54 graded team picks on 2026-12-17, 33 were not
on the card at kick-off. Cooper chose that day, on a decision card, to grade
the card as it stood at kick-off and to restate the past the same way.

The rule, for every fixture that has kicked off and is not yet decided:

  * Only archived cards that generated, were made before the kick-off, and
    whose window holds the fixture's date are read
    (`data/outputs/archive/automated_cards/<date>/<time>/automated_card.json`).
    A card that did not generate, or one about another round, decides nothing:
    the board showed the last good card through those runs.
  * The last such card decides the pick (`build_board_json.pick_for`, the
    function the live board uses).
  * Its price is the one on the FIRST card of the unbroken run of cards that
    named that same pick, so a price nobody saw first is never graded. Where
    the frozen pick is that same pick, the frozen copy stands untouched.
  * A replaced pick is kept on the game as `firstPick`. Nothing is deleted.
  * With no usable card before kick-off the frozen pick stands and the game
    is marked `pickBasis: "first board"`.

A decided game carries `pickBasis` and is never decided again, so a later
change to the archive cannot move a graded pick. Every input predates the
kick-off; no result is read here. Team picks only: props and the Due List
keep the first-published rule (`site_history.merge_late`). Nothing here
fetches odds, spends a credit, or places a bet.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
from datetime import datetime, timezone
from pathlib import Path

BOARD_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:_\w+)?\.json$")
ARCHIVE = Path("data") / "outputs" / "archive" / "automated_cards"


def _board_builder():
    spec = importlib.util.spec_from_file_location(
        "build_board_json_for_kickoff", Path(__file__).resolve().parent / "build_board_json.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _moment(text: object) -> datetime | None:
    try:
        when = datetime.fromisoformat(str(text or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def archived_cards(lab: Path) -> list[tuple[datetime, dict]]:
    """Every archived card that generated, oldest first, with when it was made."""
    out: list[tuple[datetime, dict]] = []
    for path in sorted((lab / ARCHIVE).glob("*/*/automated_card.json")):
        try:
            made = datetime.strptime(f"{path.parent.parent.name} {path.parent.name}", "%Y-%m-%d %H%M%S")
            card = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError, UnicodeError, json.JSONDecodeError):
            continue
        if isinstance(card, dict) and card.get("card_generated"):
            out.append((made.replace(tzinfo=timezone.utc), card))
    return out


def identity(pick: dict | None) -> tuple | None:
    if not isinstance(pick, dict):
        return None
    return (pick.get("kind", "bet"), pick.get("market"), pick.get("label"))


def standing_pick(cards: list[tuple[datetime, dict]], home: str, away: str, kickoff: datetime,
                  builder) -> tuple[bool, dict | None]:
    """(a card decided, the pick it held at kick-off at its first-shown price)."""
    decided, run_id, run_pick = False, None, None
    for made, card in cards:
        if made >= kickoff:
            break
        window = builder.card_window(card)
        if window is None or not (window[0] <= kickoff.date() <= window[1]):
            continue
        pick = builder.pick_for(card, home, away)
        if not decided or identity(pick) != run_id:
            run_id, run_pick = identity(pick), pick
        decided = True
    return decided, run_pick


def restate(hist: Path, lab: Path, now: datetime | None = None) -> dict:
    """Decide every played, undecided fixture on every frozen board. Returns counts."""
    now = now or datetime.now(timezone.utc)
    builder = _board_builder()
    cards = archived_cards(lab)
    counts = {"kept": 0, "changed": 0, "no card": 0}
    for path in sorted(hist.glob("*.json")):
        if not BOARD_NAME.match(path.name):
            continue
        try:
            board = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        if not isinstance(board, dict):
            continue
        teams = board.get("teams") if isinstance(board.get("teams"), dict) else {}
        touched = False
        for game in board.get("games") or []:
            if not isinstance(game, dict) or game.get("pickBasis"):
                continue
            kickoff = _moment(game.get("kickoff"))
            if kickoff is None or kickoff > now:
                continue
            names = [(teams.get((game.get(side) or {}).get("abbr")) or {}).get("name") for side in ("home", "away")]
            decided, pick = (False, None)
            if all(names):
                decided, pick = standing_pick(cards, names[0], names[1], kickoff, builder)
            touched = True
            if not decided:
                game["pickBasis"] = "first board"
                counts["no card"] += 1
                continue
            game["pickBasis"] = "kickoff"
            if identity(pick) == identity(game.get("pick")):
                counts["kept"] += 1
                continue
            if game.get("pick") is not None:
                game["firstPick"] = game["pick"]
            game["pick"] = pick
            counts["changed"] += 1
        if touched:
            path.write_text(json.dumps(board, indent=1, ensure_ascii=False), encoding="utf-8")
    return counts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lab", default=".")
    ap.add_argument("--data", default="dist/data")
    args = ap.parse_args(argv)
    counts = restate(Path(args.data) / "history", Path(args.lab))
    print("kick-off picks: " + ", ".join(f"{n} {k}" for k, n in counts.items()) + ". No bet was placed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
