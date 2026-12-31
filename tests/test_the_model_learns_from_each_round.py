"""The model learns from its own opinions after every round (Cooper,
2026-12-31: "make sure the model is learning from itself after each matchweek
and self-improving").

What already relearnt every run: the ratings (each final, the day it is
played), each club's form and home edge, who is missing, the referee factor.
What did not, found on 2026-12-31:

1. **The card's record of itself had stopped growing.** Live closing-line
   value read only STAKED picks, and from 2026-12-07 the anchored 3.5% bar
   staked almost nothing (195 captured picks on 12-31 against 193 on 12-15),
   while every card kept printing leans nobody scored.
2. **A market the closing-line gate set aside could never come back.** Its
   picks became unstaked leans "still captured and scored", but nothing
   scored a lean, so its interval never moved again.
3. **How far the card trusts the model against the books was a constant.**
   Half, for every market, whatever the close had said about that market.

Pinned here: every best bet and lean is scored against the close
(`reports/model_learning.py`), the gate reads the picks it set aside, and each
market's weight on the model is re-measured every run from that record,
shrunk toward the declared half and bounded.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from epl_betting_lab.models import anchor
from epl_betting_lab.reports import model_learning
from epl_betting_lab.reports.clv_gate import GATE_MIN_PICKS, load_markets_behind
from epl_betting_lab.reports.live_clv import CAPTURED
from epl_betting_lab.reports.price_feed import snapshot_rows
from epl_betting_lab.reports.thursday_best_bets import build_thursday_best_bets

NOW = pd.Timestamp("2026-09-06T00:00:00Z")
REPO = Path(__file__).resolve().parents[1]


def _feed(prices, when, event="1a2b3c4d", home="H", away="A", market="btts"):
    notes = f"the_odds_api event {event}; bookmaker betmgm; fetched {when}"
    staged = pd.DataFrame(
        [{"date": "2026-09-05", "home_team": home, "away_team": away, "market": market,
          "selection": s, "american_odds": o, "book": "BetMGM", "notes": notes}
         for s, o in prices]
    )
    return snapshot_rows(staged, {"generated_at": when, "provider_name": "the_odds_api"})


def _row(units=0.0, reason="A lean, unstaked.", event="1a2b3c4d", home="H", away="A", **extra):
    row = {
        "home_team": home, "away_team": away, "market": "btts", "selection": "yes",
        "american_odds": -110, "suggested_units": units, "qualifies_reason": reason,
        "calibrated_model_prob": 0.56, "calibrated_edge": 0.036,
        "kickoff_time": "2026-09-05T14:00:00+00:00", "provider_event_id": event,
    }
    row.update(extra)
    return row


def _card(best=(), leans=(), generated="2026-09-05T08:00:00+00:00"):
    return {"card_generated": True, "generated_at": generated,
            "best_bets": list(best), "leans": list(leans)}


def _two_feeds(close_yes=-130, close_no=110, **where):
    return pd.concat([
        _feed([("yes", -110), ("no", -110)], "2026-09-05T08:05:00+00:00", **where),
        _feed([("yes", close_yes), ("no", close_no)], "2026-09-05T13:40:00+00:00", **where),
    ], ignore_index=True)


# --- 1. a lean is scored ------------------------------------------------------


def test_an_unstaked_lean_is_scored_against_the_close() -> None:
    frame = model_learning.build_opinions([_card(leans=[_row()])], _two_feeds(), now=NOW)
    assert len(frame) == 1
    row = frame.iloc[0]
    assert row["state"] == CAPTURED
    assert not row["staked"]
    # The close moved toward "yes": the lean beat it.
    assert row["clv_points_consensus"] > 0
    # What the books' fair price was when the card spoke, read off the feed.
    assert row["fair_open"] == pytest.approx(0.5, abs=0.01)


def test_an_opinion_is_counted_once_at_its_first_appearance() -> None:
    cards = [
        _card(leans=[_row(american_odds=-110)], generated="2026-09-05T08:00:00+00:00"),
        _card(best=[_row(units=1.1, american_odds=-120, reason="")], generated="2026-09-05T11:00:00+00:00"),
    ]
    frame = model_learning.build_opinions(cards, _two_feeds(), now=NOW)
    assert len(frame) == 1
    assert frame.iloc[0]["opening_american_odds"] == -110
    assert frame.iloc[0]["staked"]  # staked on a later card


# --- 2. the gate reads what it set aside -------------------------------------


def _detail(tmp_path: Path, clv: list[float]) -> Path:
    path = tmp_path / "live_clv_bets.csv"
    pd.DataFrame({"market": "btts", "state": CAPTURED, "clv_points_consensus": clv}).to_csv(path, index=False)
    return path


def _opinions_file(tmp_path: Path, clv: list[float], *, set_aside: bool) -> Path:
    path = tmp_path / model_learning.OPINIONS_FILENAME
    pd.DataFrame({
        "market": "btts", "state": CAPTURED, "clv_points_consensus": clv,
        "staked": False, "set_aside": set_aside,
    }).to_csv(path, index=False)
    return path


def test_a_market_set_aside_comes_back_when_its_set_aside_picks_beat_the_close(tmp_path: Path) -> None:
    detail = _detail(tmp_path, [-3.0, -2.0] * (GATE_MIN_PICKS // 2))
    assert "btts" in load_markets_behind(detail)
    opinions = _opinions_file(tmp_path, [4.0, 5.0] * GATE_MIN_PICKS, set_aside=True)
    assert "btts" not in load_markets_behind(detail, opinions)


def test_an_ordinary_lean_does_not_move_the_gate(tmp_path: Path) -> None:
    # A lean the card never wanted to stake is not a pick the gate judges.
    detail = _detail(tmp_path, [-3.0, -2.0] * (GATE_MIN_PICKS // 2))
    opinions = _opinions_file(tmp_path, [4.0, 5.0] * GATE_MIN_PICKS, set_aside=False)
    assert "btts" in load_markets_behind(detail, opinions)


def test_a_set_aside_pick_is_one_the_anchor_would_have_staked() -> None:
    # Anchor first, gate second: "Set aside" then names only picks that
    # cleared the bar, so the gate's own record is of would-be bets.
    p = 0.70
    bet = {
        "home_team": "Newcastle", "away_team": "Everton", "market": "draw_no_bet",
        "selection": "home", "status": "BETTABLE", "american_odds": -110,
        "raw_model_prob": p, "calibrated_model_prob": p, "model_prob": p,
        "raw_edge": 0.17, "calibrated_edge": 0.17, "edge": 0.17,
        "fair_american": -150, "book": "FanDuel",
    }
    weak = dict(bet, home_team="Chelsea", away_team="Fulham",
                raw_model_prob=0.56, calibrated_model_prob=0.56, model_prob=0.56)
    odds = pd.DataFrame([
        {"home_team": h, "away_team": a, "market": "draw_no_bet", "selection": s,
         "american_odds": -110, "book": "DraftKings"}
        for h, a in (("Newcastle", "Everton"), ("Chelsea", "Fulham")) for s in ("home", "away")
    ])
    detail = pd.DataFrame({"market": "draw_no_bet", "state": CAPTURED,
                           "clv_points_consensus": [-3.0, -2.0] * (GATE_MIN_PICKS // 2)})
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "live_clv_bets.csv"
        detail.to_csv(path, index=False)
        report = build_thursday_best_bets(pd.DataFrame([bet, weak]), market_odds=odds, clv_detail_path=path)
    strong = report[report["home_team"] == "Newcastle"].iloc[0]
    under = report[report["home_team"] == "Chelsea"].iloc[0]
    assert strong["section"] == "Leans" and str(strong["qualifies_reason"]).startswith(model_learning.SET_ASIDE)
    assert under["section"] == "Leans" and not str(under["qualifies_reason"]).startswith(model_learning.SET_ASIDE)


# --- 3. the weight on the model is learnt ------------------------------------


def _opinion_frame(n: int, share: float, market: str = "btts") -> pd.DataFrame:
    """`n` opinions where the close moved `share` of the way from the books'
    fair price to the model's own."""
    rows = []
    for i in range(n):
        fair = 0.45 + 0.002 * (i % 10)
        model = fair + 0.08
        close = anchor.blend(model, fair, share) if share >= 0 else anchor.blend(2 * fair - model, fair, -share)
        rows.append({"market": market, "state": CAPTURED, "model_prob": model,
                     "fair_open": fair, "fair_close": close, "clv_points_consensus": 1.0,
                     "staked": False, "set_aside": False})
    return pd.DataFrame(rows)


def test_a_market_the_close_keeps_agreeing_with_earns_more_weight() -> None:
    learned = model_learning.learn(_opinion_frame(200, 0.9))["markets"]["btts"]
    assert learned["weight"] > model_learning.PRIOR_WEIGHT
    assert learned["weight"] <= model_learning.MAX_WEIGHT


def test_a_market_the_close_keeps_taking_back_loses_weight() -> None:
    learned = model_learning.learn(_opinion_frame(200, -0.5))["markets"]["btts"]
    assert model_learning.MIN_WEIGHT <= learned["weight"] < model_learning.PRIOR_WEIGHT


def test_too_few_opinions_move_nothing() -> None:
    learned = model_learning.learn(_opinion_frame(model_learning.MIN_OPINIONS - 1, -0.5))
    assert learned["markets"]["btts"]["weight"] is None
    assert model_learning.weights_from(learned) == {}


def test_the_weight_is_shrunk_toward_the_declared_half() -> None:
    raw_zero = model_learning.learn(_opinion_frame(model_learning.MIN_OPINIONS, 0.0))["markets"]["btts"]
    # 20 opinions saying "no weight at all" against 50 prior picks at a half.
    assert 0.3 < raw_zero["weight"] < model_learning.PRIOR_WEIGHT


def test_the_floor_keeps_the_model_recoverable() -> None:
    # At a weight of zero the model's own number could never be recovered
    # from a published blend, and the market could never earn its way back.
    assert model_learning.MIN_WEIGHT > 0
    p = anchor.blend(0.60, 0.50, model_learning.MIN_WEIGHT)
    assert anchor.unblend(p, 0.50, model_learning.MIN_WEIGHT) == pytest.approx(0.60, abs=1e-6)


def test_the_model_is_recovered_at_the_weight_the_card_used() -> None:
    # Published at a learned 0.3, not the declared half.
    published = anchor.blend(0.60, 0.50, 0.3)
    card = _card(leans=[_row(calibrated_model_prob=published, market_prob=0.50, anchor_weight=0.3,
                             market_prob_source="consensus of the bettable books (anchored)")])
    row = model_learning.build_opinions([card], _two_feeds(), now=NOW).iloc[0]
    assert row["model_prob"] == pytest.approx(0.60, abs=1e-3)


# --- 4. the card reads it -----------------------------------------------------


def _bet(p=0.62):
    edge = p - anchor.implied(-110)
    return {
        "home_team": "Newcastle", "away_team": "Everton", "market": "draw_no_bet",
        "selection": "home", "status": "BETTABLE", "american_odds": -110,
        "raw_model_prob": p, "calibrated_model_prob": p, "model_prob": p,
        "raw_edge": edge, "calibrated_edge": edge, "edge": edge,
        "fair_american": -150, "book": "FanDuel",
    }


def _odds():
    return pd.DataFrame([
        {"home_team": "Newcastle", "away_team": "Everton", "market": "draw_no_bet",
         "selection": s, "american_odds": -110, "book": "DraftKings"} for s in ("home", "away")
    ])


def _learning(tmp_path: Path, weight: float) -> Path:
    path = tmp_path / model_learning.WEIGHTS_FILENAME
    path.write_text(json.dumps({"markets": {"draw_no_bet": {"weight": weight, "opinions": 60}}}), encoding="utf-8")
    return path


def test_the_card_blends_at_the_learnt_weight(tmp_path: Path) -> None:
    declared = build_thursday_best_bets(pd.DataFrame([_bet()]), market_odds=_odds()).iloc[0]
    assert declared["section"] == "Best bets"
    assert declared["anchor_weight"] == pytest.approx(anchor.ANCHOR_WEIGHT)

    learnt = build_thursday_best_bets(
        pd.DataFrame([_bet()]), market_odds=_odds(), learning_path=_learning(tmp_path, 0.2)
    ).iloc[0]
    assert learnt["anchor_weight"] == pytest.approx(0.2)
    assert learnt["calibrated_model_prob"] == pytest.approx(anchor.blend(0.62, 0.5, 0.2), abs=1e-3)
    assert learnt["section"] == "Leans"
    assert "learn" in str(learnt["qualifies_reason"]).lower()


def test_a_missing_or_broken_learning_file_moves_nothing(tmp_path: Path) -> None:
    broken = tmp_path / model_learning.WEIGHTS_FILENAME
    broken.write_text("not json", encoding="utf-8")
    for path in (tmp_path / "absent.json", broken):
        row = build_thursday_best_bets(pd.DataFrame([_bet()]), market_odds=_odds(), learning_path=path).iloc[0]
        assert row["section"] == "Best bets"
        assert row["anchor_weight"] == pytest.approx(anchor.ANCHOR_WEIGHT)


def test_a_weight_outside_the_bounds_is_not_believed(tmp_path: Path) -> None:
    assert model_learning.load_weights(_learning(tmp_path, 1.4)) == {}
    assert model_learning.load_weights(_learning(tmp_path, 0.0)) == {}


def test_the_lineup_reprice_recovers_the_model_at_the_cards_weight() -> None:
    from datetime import datetime, timezone

    from epl_betting_lab.reports.lineup_check import reprice

    published = anchor.blend(0.62, 0.50, 0.2)
    pick = {
        "home_team": "H", "away_team": "A", "market": "btts", "selection": "yes",
        "calibrated_model_prob": published, "market_prob": 0.50, "anchor_weight": 0.2,
        "market_prob_source": "consensus of the bettable books (anchored)",
        "kickoff_time": "2026-09-05T14:00:00+00:00",
    }
    feed = _feed([("yes", -110), ("no", -110)], "2026-09-05T13:40:00+00:00")
    out = reprice(pick, feed, datetime(2026, 9, 5, 13, 45, tzinfo=timezone.utc))
    # Same fair price, same weight: the same blend the card published.
    assert out["repriced_edge"] == pytest.approx(published - anchor.implied(-110), abs=1e-3)


# --- 5. it runs every round, and the card says what it learnt ---------------


def test_the_report_and_the_card_line(tmp_path: Path) -> None:
    cards = [_card(leans=[_row()])]
    paths = model_learning.save_model_learning(cards, _two_feeds(), tmp_path, now=NOW)
    assert paths["opinions"].is_file() and paths["weights"].is_file() and paths["markdown"].is_file()
    payload = json.loads(paths["weights"].read_text(encoding="utf-8"))
    assert payload["markets"]["btts"]["opinions"] == 1
    text = paths["markdown"].read_text(encoding="utf-8")
    assert "no demonstrated edge" in text.lower()
    lines = model_learning.card_lines(tmp_path)
    assert lines and "1 " in " ".join(lines)


def test_the_card_comment_carries_the_learning_line(tmp_path: Path) -> None:
    from epl_betting_lab.reports.card_notification import closing_line_check

    model_learning.save_model_learning([_card(leans=[_row()])], _two_feeds(), tmp_path, now=NOW)
    assert any("learn" in line.lower() for line in closing_line_check(tmp_path))


def test_the_refresh_learns_after_the_close_is_scored_and_before_the_card() -> None:
    from epl_betting_lab.reports import refresh_all

    names = [name for name, _, _ in refresh_all._steps()]
    assert names.index("live_clv") < names.index("model_learning") < names.index("automated_card")


def test_the_market_review_prints_what_was_learnt() -> None:
    workflow = (REPO / ".github" / "workflows" / "market-review.yml").read_text(encoding="utf-8")
    assert "run_model_learning.py" in workflow
