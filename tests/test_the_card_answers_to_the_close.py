"""The card answers to the closing line (Cooper, 2026-12-07: "do all 5").

The 2026-12-06 card was 2.63 points behind the de-vigged close over 184
picks. Five changes, each pinned here:

0. A measurement defect first: double chance's three selections cover each
   outcome twice, so their de-vigged shares sum to two, not one. The consensus
   close divided by the sum of all three, halving every double-chance close:
   11 picks read -25.3 points and carried more than half the pooled deficit.
1. A market whose picks are behind the close is set aside (unstaked lean).
2. Every market is anchored to the de-vigged consensus of the bettable books.
3. The edge bar a best bet must clear is raised.
4. Every bettable book the provider returns is shopped, and books it returns
   that are not on the list are named.
5. After lineups, a pick the confirmed eleven moves under the bar is withdrawn.
"""

from __future__ import annotations

import pandas as pd
import pytest

from epl_betting_lab.reports.live_clv import CAPTURED, build_live_clv

from epl_betting_lab.reports.price_feed import snapshot_rows

# Helpers copied from tests/test_price_feed_and_live_clv.py: the suite runs
# under PYTHONSAFEPATH, so one test module cannot import another.
NOTES = "the_odds_api event 1a2b3c4d; bookmaker betmgm; fetched 2026-08-17T16:39:44-04:00"
NOW = pd.Timestamp("2026-09-06T00:00:00Z")


def _staged(rows):
    return pd.DataFrame(
        [{"date": "2026-09-05", "home_team": "H", "away_team": "A", "market": m,
          "selection": s, "american_odds": o, "book": b, "notes": NOTES}
         for m, s, o, b in rows]
    )


def _feed(rows, when="2026-09-05T13:40:00+00:00"):
    return snapshot_rows(_staged(rows), {"generated_at": when, "provider_name": "the_odds_api"})


def _card(market="btts", selection="yes", odds=-110, kickoff="2026-09-05T14:00:00+00:00",
          event="1a2b3c4d", generated="2026-09-05T08:00:00+00:00"):
    return {
        "card_generated": True,
        "generated_at": generated,
        "best_bets": [{
            "home_team": "H", "away_team": "A", "market": market, "selection": selection,
            "american_odds": odds, "suggested_units": 0.25,
            "kickoff_time": kickoff, "provider_event_id": event,
        }],
    }


def test_a_double_chance_close_is_de_vigged_to_two_not_one() -> None:
    feed = _feed([
        ("double_chance", "home_draw", -380, "X"),
        ("double_chance", "draw_away", -105, "X"),
        ("double_chance", "home_away", -300, "X"),
    ])
    row = build_live_clv(
        [_card(market="double_chance", selection="home_draw", odds=-380)], feed, now=NOW
    ).iloc[0]
    assert row.state == CAPTURED
    # Taken at the close's own price, the consensus CLV is about half the
    # book's margin, a point or two, never -25.
    assert -4.0 < row.clv_points_consensus < 0.0


# --- 1. the CLV gate ----------------------------------------------------------

from pathlib import Path  # noqa: E402

from epl_betting_lab.config import ANCHORED_MIN_EDGE, MIN_EDGE  # noqa: E402
from epl_betting_lab.models import anchor  # noqa: E402
from epl_betting_lab.reports.clv_gate import GATE_MIN_PICKS, markets_behind  # noqa: E402
from epl_betting_lab.reports.thursday_best_bets import LEAN_TIER, build_thursday_best_bets  # noqa: E402


def _detail(tmp_path: Path, market: str, clv: list[float]) -> Path:
    path = tmp_path / "live_clv_bets.csv"
    pd.DataFrame({"market": market, "state": CAPTURED, "clv_points_consensus": clv}).to_csv(path, index=False)
    return path


def _bet(market="draw_no_bet", p=0.62, american=-110, home="Newcastle", away="Everton", selection="home"):
    edge = p - anchor.implied(american)
    return {
        "home_team": home, "away_team": away, "market": market, "selection": selection,
        "status": "BETTABLE", "american_odds": american, "raw_model_prob": p,
        "calibrated_model_prob": p, "model_prob": p, "raw_edge": edge,
        "calibrated_edge": edge, "edge": edge, "fair_american": -150, "book": "FanDuel",
    }


def test_a_market_behind_the_close_is_set_aside(tmp_path: Path) -> None:
    path = _detail(tmp_path, "corners_1x2", [-3.0, -2.0] * (GATE_MIN_PICKS // 2))
    report = build_thursday_best_bets(
        pd.DataFrame([_bet("corners_1x2"), _bet(home="Chelsea", away="Fulham")]),
        clv_detail_path=path,
    )
    corners = report[report["market"] == "corners_1x2"].iloc[0]
    assert corners["section"] == "Leans" and corners["confidence_tier"] == LEAN_TIER
    assert corners["suggested_units"] == 0
    assert "behind the close" in corners["qualifies_reason"]
    assert report[report["market"] == "draw_no_bet"].iloc[0]["section"] == "Best bets"


def test_the_gate_needs_its_floor_and_a_whole_interval_below_zero() -> None:
    few = pd.DataFrame({"market": "btts", "state": CAPTURED,
                        "clv_points_consensus": [-3.0] * (GATE_MIN_PICKS - 1)})
    assert markets_behind(few) == {}
    noisy = pd.DataFrame({"market": "btts", "state": CAPTURED,
                          "clv_points_consensus": [4.0, -6.0] * GATE_MIN_PICKS})
    assert markets_behind(noisy) == {}


# --- 2 and 3. the anchor and the bar -----------------------------------------


def _consensus(home="Newcastle", away="Everton", market="draw_no_bet", home_price=-110, away_price=-110):
    return pd.DataFrame([
        {"home_team": home, "away_team": away, "market": market, "selection": "home",
         "american_odds": home_price, "book": "DraftKings"},
        {"home_team": home, "away_team": away, "market": market, "selection": "away",
         "american_odds": away_price, "book": "DraftKings"},
    ])


def test_the_bar_is_raised() -> None:
    # The same number as before, read on a blend that keeps half the model's
    # disagreement: a pick the old rule staked at exactly the bar is now a lean.
    assert ANCHORED_MIN_EDGE >= MIN_EDGE
    at_the_old_bar = _bet(p=anchor.implied(-110) + MIN_EDGE)
    report = build_thursday_best_bets(pd.DataFrame([at_the_old_bar]), market_odds=_consensus())
    assert report.iloc[0]["section"] == "Leans"


def test_an_anchored_market_needs_the_bar_too() -> None:
    bet = _bet(market="corners_total_9_5", p=0.53, american=+100, selection="over")
    bet["selection_rule"] = "market_anchored"
    report = build_thursday_best_bets(pd.DataFrame([bet]), market_odds=_consensus(market="nothing"))
    assert report.iloc[0]["section"] == "Leans"


def test_a_pick_the_market_disagrees_with_is_pulled_halfway_back() -> None:
    # Model 60%, a fair market at 50%: the blend is about 55%, so against a
    # -110 price (52.4%) the edge falls from 7.6 points to about 2.6, under
    # the bar. Shown as a lean, unstaked, with the reason.
    report = build_thursday_best_bets(pd.DataFrame([_bet(p=0.60)]), market_odds=_consensus())
    row = report.iloc[0]
    assert row["section"] == "Leans" and row["suggested_units"] == 0
    assert "consensus" in row["qualifies_reason"]


def test_a_pick_that_still_clears_the_bar_on_the_blend_is_staked_at_the_blend() -> None:
    # A soft price: the market's fair is 58% while one book offers +100.
    report = build_thursday_best_bets(
        pd.DataFrame([_bet(p=0.66, american=+100)]),
        market_odds=_consensus(home_price=-150, away_price=+130),
    )
    row = report.iloc[0]
    assert row["section"] == "Best bets"
    p = anchor.blend(0.66, anchor.fair_shares(_consensus(home_price=-150, away_price=+130), "draw_no_bet")["home"])
    assert row["calibrated_model_prob"] == pytest.approx(p, abs=1e-4)
    assert row["calibrated_edge"] == pytest.approx(p - 0.5, abs=1e-4)
    assert row["calibrated_edge"] >= ANCHORED_MIN_EDGE


def test_a_pick_with_no_fair_price_is_not_staked() -> None:
    report = build_thursday_best_bets(
        pd.DataFrame([_bet(p=0.70)]), market_odds=_consensus(home="Arsenal", away="Leeds"),
    )
    row = report.iloc[0]
    assert row["section"] == "Leans"
    assert "no fair price" in row["qualifies_reason"]


def test_an_already_anchored_market_is_not_blended_twice() -> None:
    bet = _bet(market="total_2_5", p=0.60, american=+100, selection="over")
    bet["selection_rule"] = "market_anchored"
    report = build_thursday_best_bets(pd.DataFrame([bet]), market_odds=_consensus(market="nothing"))
    row = report.iloc[0]
    assert row["section"] == "Best bets"
    assert row["calibrated_model_prob"] == pytest.approx(0.60)


def test_double_chance_shares_sum_to_two() -> None:
    rows = pd.DataFrame([
        {"selection": s, "american_odds": a, "book": "FanDuel"}
        for s, a in (("home_or_draw", -380), ("draw_or_away", -105), ("home_or_away", -300))
    ])
    assert sum(anchor.fair_shares(rows, "double_chance").values()) == pytest.approx(2.0)


# --- 5. repriced after the lineups --------------------------------------------

from datetime import datetime, timezone  # noqa: E402

from epl_betting_lab.reports import lineup_check  # noqa: E402

# Lineup fixtures copied from tests/test_picks_checked_against_lineups.py.
LINEUP_NOW = datetime(2026, 10, 31, 11, 50, tzinfo=timezone.utc)
KICKOFF = "2026-10-31T12:30:00Z"
TEAM_PICK = {"home_team": "Chelsea", "away_team": "Man United", "market": "1x2",
             "selection": "home", "kickoff_time": KICKOFF}
ELEVEN = ["Robert Sánchez", "Reece James", "Wesley Fofana", "Levi Colwill", "Marc Cucurella",
          "Moisés Caicedo", "Enzo Fernández", "Cole Palmer", "Pedro Neto", "Noni Madueke",
          "Nicolas Jackson"]


def _roster(team: str, starters: list, bench: list) -> dict:
    return {"team": {"displayName": team}, "roster": [
        *({"starter": True, "athlete": {"displayName": n}} for n in starters),
        *({"starter": False, "athlete": {"displayName": n}} for n in bench),
    ]}


def _event(event_id: str, home: str, away: str, when: str, completed: bool = False) -> dict:
    return {"id": event_id, "date": when, "status": {"type": {"completed": completed}},
            "competitions": [{"competitors": [
                {"homeAway": "home", "team": {"displayName": home}},
                {"homeAway": "away", "team": {"displayName": away}}]}]}


_TODAY = {"events": [_event("1", "Chelsea", "Manchester United", KICKOFF)]}
_LAST_WEEK = {"events": [_event("0", "Chelsea", "Everton", "2026-10-24T14:00Z", completed=True)]}
_SUMMARY = {"rosters": [_roster("Chelsea", ELEVEN, []),
                        _roster("Manchester United", ["United " + str(i) for i in range(11)], [])]}
_LAST_SUMMARY = {"rosters": [_roster("Chelsea", ELEVEN, []), _roster("Everton", ["E"] * 11, [])]}


def _fetch(url: str) -> dict:
    if "summary?event=1" in url:
        return _SUMMARY
    if "summary?event=0" in url:
        return _LAST_SUMMARY
    if "dates=20261031" in url:
        return _TODAY
    if "dates=20261024" in url:
        return _LAST_WEEK
    return {"events": []}


def _closing_feed(home: int, draw: int, away: int) -> pd.DataFrame:
    return pd.DataFrame([
        {"observed_at": "2026-10-31T12:10:00+00:00", "provider_event_id": "e1", "date": "2026-10-31",
         "home_team": "Chelsea", "away_team": "Man United", "market": "1x2", "selection": s,
         "book": "DraftKings", "american_odds": a}
        for s, a in (("home", home), ("draw", draw), ("away", away))
    ])


def _anchored_pick() -> dict:
    return {**TEAM_PICK, "calibrated_model_prob": 0.55, "market_prob": 0.50,
            "market_prob_source": "consensus of the bettable books (anchored)",
            "american_odds": 110}


def test_a_pick_the_lineups_moved_under_the_bar_is_withdrawn() -> None:
    check = lineup_check.build_lineup_check(
        [], [_anchored_pick()], now=LINEUP_NOW, fetch=_fetch,
        feed=_closing_feed(-150, 260, 400),
    )
    row = check.team_picks[0]
    assert row["repriced_edge"] is not None and row["repriced_edge"] < ANCHORED_MIN_EDGE
    assert check.withdrawn_team_picks == [row]
    assert "Do not bet" in lineup_check.render(check)


def test_a_pick_the_market_did_not_move_keeps_its_stake() -> None:
    check = lineup_check.build_lineup_check(
        [], [_anchored_pick()], now=LINEUP_NOW, fetch=_fetch,
        feed=_closing_feed(120, 230, 260),
    )
    row = check.team_picks[0]
    assert row["repriced_edge"] >= ANCHORED_MIN_EDGE
    assert check.withdrawn_team_picks == []


def test_no_closing_price_means_no_repricing() -> None:
    check = lineup_check.build_lineup_check([], [_anchored_pick()], now=LINEUP_NOW, fetch=_fetch)
    assert check.team_picks[0]["repriced_edge"] is None
    assert check.withdrawn_team_picks == []


# --- 4. the us2 books ---------------------------------------------------------


def test_the_us2_books_are_bettable() -> None:
    # Cooper, 2026-12-07, on the decision card: "Yes, I can bet at the us2 books".
    from epl_betting_lab.books import BETTABLE_BOOKS, US2_BOOKS

    assert {"Hard Rock Bet", "Fliff", "betPARX"} <= US2_BOOKS
    assert US2_BOOKS <= BETTABLE_BOOKS
