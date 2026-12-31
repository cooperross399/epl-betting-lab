from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from epl_betting_lab.config import ANCHORED_MIN_EDGE, MIN_EDGE
from epl_betting_lab.staking import card_units
from epl_betting_lab.models.calibration import min_calibrated_edge
from epl_betting_lab.models.value import LEAN_EDGE, bet_down_to_american
from epl_betting_lab.strategies.count_markets import minimum_edge_for
from epl_betting_lab.reports.line_move import AGAINST_FACTOR, load_feed, move_against
from epl_betting_lab.reports.clv_gate import load_markets_behind
from epl_betting_lab.reports.selection_calibration import load_trust_weights

from epl_betting_lab.config import BANKROLL_UNIT_DOLLARS, MAX_DEFAULT_JUICE, OUTPUTS_DIR


REPORT_COLUMNS = [
    "section",
    "home_team",
    "away_team",
    "market",
    "selection",
    "status",
    "raw_model_prob",
    "calibrated_model_prob",
    "raw_edge",
    "calibrated_edge",
    "ranking_score",
    "confidence_tier",
    "fair_american",
    "american_odds",
    "bet_down_to_american",
    "suggested_units",
    "suggested_wager_$",
    "book",
    "risk_flags",
    "market_reliability_note",
    "qualifies_reason",
    "ranking_reason",
    "totals_note",
    "notes",
    # The market-anchored 2.5 rule. Blank for every other market. These are
    # what forward CLV tracking needs to tell an anchored bet from the rest,
    # and what the stake cap in _confidence_tier reads.
    "selection_rule",
    "market_prob",
    "market_prob_source",
    "anchor_lift",
    # The weight on the model the published blend was made at: the declared
    # half, or what the market has earned against the close since
    # (reports/model_learning.py). Needed to recover the model's own number.
    "anchor_weight",
]

ARCHIVE_COLUMNS = [
    "generated_at",
    "validation_status",
    "best_bets",
    "leans",
    "passes",
    "markdown",
    "csv",
    "metadata",
]


def missing_current_odds_message(path: Path) -> str:
    return (
        f"Missing {path}. Copy data/manual/current_odds_template.csv to "
        f"data/manual/current_odds.csv by running `cp data/manual/current_odds_template.csv "
        f"data/manual/current_odds.csv`, then enter real sportsbook odds before running "
        f"the Thursday best-bets report."
    )


def _value(row: pd.Series, column: str, fallback: object = pd.NA) -> object:
    if column not in row or pd.isna(row[column]):
        return fallback
    return row[column]


def _float_value(row: pd.Series, column: str, fallback: float = 0.0) -> float:
    value = _value(row, column, fallback)
    numeric = pd.to_numeric(value, errors="coerce")
    return fallback if pd.isna(numeric) else float(numeric)


#: A market needs at least this many settled bets before its measured return
#: may nudge the ranking at all.
#:
#: Not a significance threshold — CLAUDE.md's own arithmetic puts that near
#: 1,500 bets — but a floor below which a number is plainly noise. `total_2_5`
#: was drawing the maximum +12 adjustment from FIVE backtested bets at +40.8%.
MINIMUM_BETS_FOR_MARKET_RELIABILITY = 200


def _market_reliability_from_backtest(path: Path | None = None) -> dict[str, float]:
    """Measured per-market return, as points on the 0-100 ranking score.

    Empty in practice, and the emptiness is the point.

    This read `backtest_market_breakdown.csv` and scaled each market's ROI by
    50 into a +/-12 band. Three things were wrong with that at once. The
    `total_2_5` row is five bets at +40.8%, which pinned the maximum bonus to
    the noisiest number in the file. The `1x2` row is the +34.41 units over 502
    bets that `docs/no_edge_out_of_sample.md` repudiates — profit produced by a
    calibration filter tuned on the very pass it was scored on, and negative on
    every held-out season. And the file is an IN-SAMPLE backtest whichever row
    you read, so no row in it can justify moving a live ranking.

    Meanwhile the markets that actually carry the card got nothing: corners are
    23 of the first 42 best bets, with draw_no_bet and double_chance another
    12, and none of the five appears in the file at all. So the ranking was
    being nudged for markets that barely reach the card and left alone for the
    ones that dominate it.

    The mechanism stays — `build_thursday_best_bets` still takes an override,
    and `MINIMUM_BETS_FOR_MARKET_RELIABILITY` is here for the day a forward
    record earns one. The forward record is the only honest source, and at 33
    settled selections it is nowhere near able to fill this. Until then every
    market is treated alike, which is what "we do not know" looks like.
    """
    return {}


def _notes_for_totals(row: pd.Series) -> str:
    if row.get("market") != "total_2_5":
        return ""
    notes = []
    if bool(row.get("goal_environment_under_guardrail", False)):
        notes.append("Under guardrail triggered: recent goal environment looked hot.")
    reason = _value(row, "goal_environment_reason", "")
    if reason:
        notes.append(str(reason))
    pre_status = _value(row, "pre_goal_environment_calibrated_status", "")
    if pre_status:
        notes.append(f"Pre-adjustment status: {pre_status}.")
    return " ".join(notes)


def _qualifies_reason(row: pd.Series, section: str) -> str:
    status = str(row["status"])
    if section == "Best bets":
        return f"Calibrated status is {status} with positive calibrated edge, playable price, and {row['confidence_tier']}-tier ranking."
    if section == "Leans":
        return "Positive but thinner edge; keep smaller unless the price improves."
    if "too much juice" in status.lower():
        return "Avoid: price is worse than the default max-juice rule around -160."
    if "hot goal environment" in status.lower():
        return "Avoid: totals under protection flagged a hot goal environment."
    if "pre-adjustment edge" in status.lower():
        return "Avoid: totals needed stronger edge before goal-environment adjustment."
    return f"Pass: calibrated status is {status}."


def _market_reliability_note(row: pd.Series, market_reliability: dict[str, float]) -> str:
    market = str(row.get("market", ""))
    adjustment = market_reliability.get(market, 0.0)
    if market == "1x2":
        trust = "1X2 is currently the most trusted market in this report."
    elif market == "total_2_5":
        trust = "Totals are treated cautiously because recent backtests showed leakage."
    elif market == "btts":
        trust = "BTTS is allowed, but ranked between 1X2 and totals until more evidence builds."
    else:
        trust = "Market reliability is neutral."
    return f"{trust} Reliability adjustment: {adjustment:+.1f} points."


def _risk_flags(row: pd.Series) -> str:
    flags = []
    market = str(row.get("market", ""))
    selection = str(row.get("selection", "")).lower()
    odds = _float_value(row, "american_odds")
    if odds <= MAX_DEFAULT_JUICE:
        flags.append("heavy juice")
    if odds > 100:
        flags.append("plus-money variance")
    if market == "total_2_5":
        flags.append("totals market caution")
    if market == "total_2_5" and selection == "under":
        flags.append("totals under caution")
    if bool(row.get("goal_environment_under_guardrail", False)):
        flags.append("goal-environment under guardrail")
    return "; ".join(flags)


def _ranking_components(row: pd.Series, market_reliability: dict[str, float]) -> tuple[float, list[str]]:
    market = str(row.get("market", ""))
    selection = str(row.get("selection", "")).lower()
    status = str(row.get("status", ""))
    status_upper = status.upper()
    odds = _float_value(row, "american_odds")
    calibrated_edge = _float_value(row, "calibrated_edge", _float_value(row, "edge"))
    calibrated_prob = _float_value(row, "calibrated_model_prob", _float_value(row, "model_prob"))

    score = 0.0
    reasons: list[str] = []

    edge_points = max(0.0, min(40.0, calibrated_edge * 500))
    prob_points = max(0.0, min(15.0, calibrated_prob * 22))
    score += edge_points + prob_points
    reasons.append(f"calibrated edge adds {edge_points:.1f}")
    reasons.append(f"calibrated probability adds {prob_points:.1f}")

    if status_upper == "BETTABLE":
        score += 15.0
        reasons.append("BETTABLE status adds 15.0")
    elif status_upper == "LEAN":
        score += 5.0
        reasons.append("LEAN status adds 5.0")
    else:
        score -= 25.0
        reasons.append("PASS/Avoid status subtracts 25.0")

    reliability = market_reliability.get(market, 0.0)
    score += reliability
    reasons.append(f"market reliability adds {reliability:+.1f}")

    if odds <= MAX_DEFAULT_JUICE:
        score -= 15.0
        reasons.append(f"heavy juice {int(odds):+d} subtracts 15.0")
    if odds > 100:
        score -= 4.0
        reasons.append("plus-money variance subtracts 4.0")

    if market == "total_2_5":
        score -= 8.0
        reasons.append("totals caution subtracts 8.0")
        if selection == "under":
            score -= 12.0
            reasons.append("totals under caution subtracts 12.0")
        if bool(row.get("goal_environment_under_guardrail", False)):
            score -= 15.0
            reasons.append("goal-environment under guardrail subtracts 15.0")

    return round(max(0.0, min(100.0, score)), 1), reasons


#: Leans are shown and not staked. The card already separates zero-unit rows
#: under "Ranked but not stakeable", so this needs no new presentation — a lean
#: simply stops arriving with a stake attached to it.
LEAN_TIER = "Lean (no stake)"


#: Markets a bet rule can be profit-backtested on, because a historical price
#: source exists. Football-Data ships odds for these two and nothing else, and
#: the bought provider history covers props and corner totals only.
PROFIT_BACKTESTABLE_MARKETS: frozenset[str] = frozenset({"1x2", "total_2_5"})

#: Markets that CAN be profit-backtested and lost when they were. `1x2` lost
#: on every held-out season (docs/no_edge_out_of_sample.md) and is on the card
#: at Cooper's direction of 2026-10-19, not on evidence, so its ranking score
#: orders it and never sizes it.
FLOOR_ONLY_MARKETS: frozenset[str] = frozenset({"1x2"})

#: The stake for a market whose profit can never be verified: the smallest one.
#:
#: This was written as "one tier down, not a floor - the ranking still says
#: which of these are better than the others". That claim was false the moment
#: it shipped, and the numbers were there to check it. Of the markets the card
#: can stake, only `total_2_5` is profit-backtestable, and it is separately
#: capped at C by the anchored rule. Every other market steps down. Across the
#: first 162 archived best bets the card issued B 69 times and C 93 times and A
#: never once - so "one tier down" from an unreachable A is B->C, and every
#: stakeable row lands on C. It is a floor. Saying otherwise made the card
#: print eight rows of "C" while the commit message claimed the ranking still
#: moved the stake.
#:
#: So it is a floor, deliberately and in the open. Nothing on this card has a
#: demonstrated edge; the honest position is that every bet is the same small
#: size until the forward record says one of them deserves more.
#:
#: NOT a calibration judgement. The corner models are well calibrated - gaps of
#: -0.0, 0.0 and 0.0 points over 924 and 616 walk-forward predictions - and
#: BTTS's bias has been measured out. The reason is narrower: for these markets
#: no historical price exists at any source, so no rule on them can ever be
#: shown to make money however well the probabilities are calibrated.
#:
#: The tier is still computed and still shown, because it orders the card and
#: says which bets the model likes most. It just no longer changes the stake,
#: and the card now says so rather than leaving a column of Cs to be puzzled
#: over. Reversible: `data/outputs/live_clv_report.md` is where a market earns
#: its way back to a bigger stake.
UNVERIFIABLE_MARKET_TIER = "C"


#: The shortest price at which a pick is still worth taking.
#:
#: Named for the convention Cooper's golf cards already use — model fair odds
#: quoted with a "bet down to" threshold. A card that only shows the price at
#: one book at one moment answers the wrong question: by the time he looks, the
#: line has usually moved. What he needs is the number it stops being a bet at.
#:
#: It is NOT the fair price. Fair is break-even — zero edge — and taking a bet
#: at fair is taking a coin flip with the vig still to pay. The limit is the
#: price at which the edge falls to the bar this market has to clear, which is
#: strictly longer than fair. Cross it and the bet is off, not marginal.
def _bet_down_to_bar(row: pd.Series) -> float:
    """The edge this row has to keep for the card to still take it."""
    market = str(row.get("market", "")).strip()
    selection = str(row.get("selection", "")).strip().lower()
    if market == "total_2_5" or str(row.get("selection_rule", "")).strip() == "market_anchored":
        # The anchored rule replaced the lift floor for this market (and for
        # the anchored corner totals). What governs whether it is staked is
        # the edge against the POSTED price — `_confidence_tier` returns
        # Pass/Avoid at edge <= 0 — so the limit is where that edge reaches
        # zero, which is fair odds.
        #
        # Using the lift floor here printed a limit the row's own price had
        # already passed: at p = 0.58 the card recommended the bet at −130
        # and said "bet down to −108" in the same row. A reader following
        # that instruction would decline a bet the card had just made.
        #
        # From 2026-12-07 a best bet on this rule must clear the raised bar
        # (`ANCHORED_MIN_EDGE`) against its posted price, so that is where
        # it stops; a lean on it is still read at fair.
        if str(row.get("section", "")) == "Best bets":
            return ANCHORED_MIN_EDGE
        return 0.0
    if str(row.get("market_prob_source", "")).strip() == CONSENSUS_ANCHORED:
        # Anchored by the card (models/anchor.py): the bar is the raised one,
        # read against the blend this row now carries. A lean on the blend
        # is read at the lean bar, as any lean is.
        if str(row.get("section", "")) != "Best bets":
            return LEAN_EDGE
        return max(
            ANCHORED_MIN_EDGE,
            min_calibrated_edge(market, selection, MIN_EDGE),
            minimum_edge_for(market, MIN_EDGE),
        )
    if str(row.get("status", "")).strip().upper() == "LEAN":
        # A lean cleared the lean bar, not the bet bar: quoting the bet bar
        # would print a price better than the one the lean is listed at.
        return LEAN_EDGE
    # Card-count markets demand more edge than their calibrated floor
    # (`count_markets.minimum_edge_for`); the limit has to honour the higher.
    return max(
        min_calibrated_edge(market, selection, MIN_EDGE),
        minimum_edge_for(market, MIN_EDGE),
    )


def _bet_down_to(row: pd.Series, *, trust: float = 1.0) -> float | str:
    """See the note above. `trust` is the multiplier `_apply_trust` puts on
    the edge: a best bet that keeps its stake only at `trust x edge >= bar`
    stops clearing at `implied = p - bar / trust`: it needs a better price."""
    probability = _float_value(row, "calibrated_model_prob", _float_value(row, "model_prob"))
    if not probability or not 0 < probability < 1:
        return ""
    bar = _bet_down_to_bar(row)
    if 0 < trust < 1:
        bar = bar / trust
    # A stake is only advised while edge >= bar, so implied must not exceed
    # probability - bar. Above that the price has stopped paying for the risk.
    # Never printed shorter than the juice limit, because no shorter price is
    # ever bet (`grade_edge`'s "PASS - too much juice").
    limit = bet_down_to_american(probability, bar, floor=MAX_DEFAULT_JUICE)
    return "" if limit is None else limit


def _confidence_tier(row: pd.Series) -> str:
    section = row.get("section")
    status = str(row.get("status", "")).upper()
    market = str(row.get("market", ""))
    selection = str(row.get("selection", "")).lower()
    score = _float_value(row, "ranking_score")
    edge = _float_value(row, "calibrated_edge", _float_value(row, "edge"))

    if section == "Passes / notable avoids" or "PASS" in status or edge <= 0:
        return "Pass/Avoid"
    if status == "LEAN":
        # A lean is information, not a bet. It fires at a 1.5% modelled edge,
        # which is smaller than this model's own demonstrated error — the
        # calibration work found it off by four to fifteen points depending on
        # the band — and smaller than a typical book margin of four to six per
        # cent. A threshold below the noise floor cannot be selecting for skill.
        #
        # Measured: 1X2 leans returned -18.6% over 65 bets, positive in one
        # season of four; BTTS leans -1.0% over 85. Combined, 150 bets at -8.6%.
        # Not significant on its own, and pointing the same way as the reason
        # to expect it.
        return LEAN_TIER
    if score >= 72:
        tier = "A"
    elif score >= 55:
        tier = "B"
    elif score >= 35:
        tier = "C"
    else:
        tier = "Pass/Avoid"
    if market == "total_2_5" and selection == "under" and tier == "A":
        tier = "B"
    # The market-anchored 2.5 rule has no demonstrated edge — held out by
    # season it sits at zero CLV — so it is tracked forward at the smallest
    # stake the card uses, whatever its ranking score says. Raising this is a
    # decision for the CLV record to earn, not for a score to grant.
    if str(row.get("selection_rule", "")) == "market_anchored" and tier in {"A", "B"}:
        return "C"
    if market in FLOOR_ONLY_MARKETS and tier in {"A", "B"}:
        return "C"
    if market and market not in PROFIT_BACKTESTABLE_MARKETS and tier in {"A", "B"}:
        return UNVERIFIABLE_MARKET_TIER
    return tier


def _suggested_units(tier: str, price: object = -100) -> float:
    """Units to RISK on a row: the 1u Due List ladder (Cooper, 2026-11-21: "use
    the due list ladder style pricing but with 1u as the main instead of
    .25u"), at the tier's old proportion (C was 0.1u and is the ladder's size;
    B 2.5 times it, A 5 times). At -150 tier C risks 1.5u to win 1u; at +300
    it is 0.6u. A lean, a pass or a row with no usable price is 0.
    `staking.card_units` is the rule; with no price given it reads an even
    -100, where the ladder's size is 1u."""
    return card_units(tier, price)


def _section(status: object) -> str:
    status_text = "" if pd.isna(status) else str(status)
    if status_text == "BETTABLE":
        return "Best bets"
    if status_text == "LEAN":
        return "Leans"
    return "Passes / notable avoids"


#: How many best bets one card publishes. Named so the backtest can measure
#: the same limit the card applies; as an inline default the two would drift
#: apart silently, and the backtest counted every BETTABLE row for a while.
MAX_BEST_BETS_DEFAULT = 8


#: `market_prob_source` on a row the card anchored to the bettable books'
#: de-vigged consensus (models/anchor.py).
CONSENSUS_ANCHORED = "consensus of the bettable books (anchored)"


def _to_lean(df: pd.DataFrame, index: object, reason: str) -> None:
    df.at[index, "section"] = "Leans"
    df.at[index, "confidence_tier"] = LEAN_TIER
    df.at[index, "suggested_units"] = 0.0
    df.at[index, "suggested_wager_$"] = 0.0
    df.at[index, "qualifies_reason"] = reason


def _apply_gate(df: pd.DataFrame, behind: dict[str, dict[str, float]]) -> pd.DataFrame:
    """A market behind the close is set aside (reports/clv_gate.py).

    Its best bets become unstaked leans: still published, still captured
    and scored, so the market's record keeps growing and the gate lifts
    itself the day the interval reaches zero.
    """
    if not behind:
        return df
    df = df.copy()
    for index, row in df[df["section"] == "Best bets"].iterrows():
        reading = behind.get(str(row.get("market", "")))
        if not reading:
            continue
        _to_lean(
            df, index,
            f"Set aside: {row.get('market')}'s picks are behind the close, "
            f"{reading['clv_mean']:+.2f} points over {reading['picks']} picks "
            f"(95% interval up to {reading['clv_high']:+.2f}). It returns when "
            "that interval reaches zero.",
        )
    return df


def _apply_anchor(
    df: pd.DataFrame, market_odds: pd.DataFrame | None,
    weights: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Every best bet answers to the market's fair price (models/anchor.py).

    The model's probability is blended halfway, in logit space, with the
    de-vigged consensus of the bettable books, and the pick must clear
    `ANCHORED_MIN_EDGE` against its posted price on that blend. A market the
    2.5 line's or the corner totals' rule already anchored is not blended
    twice, and keeps its own rule. A pick whose market has no fair price (a
    side unpriced at every bettable book) is not staked. Without the per-book
    prices at all nothing is anchored, and the card says so upstream.

    The weight on the model is the declared half unless the market's own
    opinions have earned another against the close (`weights`, from
    reports/model_learning.py, Cooper 2026-12-31): re-measured every run,
    shrunk toward the half and bounded.

    Only best bets are read, and nothing here can add a stake.
    """
    if market_odds is None:
        return df
    from epl_betting_lab.models import anchor

    weights = weights or {}
    table = anchor.consensus_table(market_odds)
    df = df.copy()
    df["anchor_weight"] = df["anchor_weight"].astype(object)
    if "bet_down_to_american" in df.columns:
        # "" (no limit) sits beside whole prices in this column.
        df["bet_down_to_american"] = df["bet_down_to_american"].astype(object)
    for index, row in df[df["section"].isin(["Best bets", "Leans"])].iterrows():
        market = str(row.get("market", ""))
        is_bet = row.get("section") == "Best bets"
        if market in anchor.ALREADY_ANCHORED or str(row.get("selection_rule", "")).strip() == "market_anchored":
            # Already a blend by its own rule: not blended twice, but held to
            # the same raised bar against its posted price. Its rule blends at
            # the declared half; a learnt weight re-reads that blend.
            edge = _float_value(row, "calibrated_edge")
            df.at[index, "anchor_weight"] = anchor.ANCHOR_WEIGHT
            learnt = weights.get(market)
            fair = pd.to_numeric(row.get("market_prob"), errors="coerce")
            price = anchor.implied(row.get("american_odds"))
            if learnt is not None and fair == fair and 0 < fair < 1 and price is not None:
                own = anchor.unblend(_float_value(row, "calibrated_model_prob"), float(fair))
                p = anchor.blend(own, float(fair), learnt)
                edge = p - price
                df.at[index, "calibrated_model_prob"] = round(p, 4)
                df.at[index, "calibrated_edge"] = round(edge, 4)
                df.at[index, "anchor_lift"] = round(p - float(fair), 4)
                df.at[index, "anchor_weight"] = learnt
                if is_bet and edge < ANCHORED_MIN_EDGE:
                    _to_lean(
                        df, index,
                        f"An edge of {edge:+.1%} once the model carries the "
                        f"{learnt:.0%} weight this market has learnt against the "
                        f"close, under the {ANCHORED_MIN_EDGE:.1%} bar.",
                    )
                continue
            if is_bet and edge < ANCHORED_MIN_EDGE:
                _to_lean(
                    df, index,
                    f"An edge of {edge:+.1%} on this market's anchored rule, under "
                    f"the {ANCHORED_MIN_EDGE:.1%} bar every best bet now clears.",
                )
            continue
        selection = str(row.get("selection", "")).strip().lower()
        p_model = _float_value(row, "calibrated_model_prob")
        shares = table.get((str(row.get("home_team", "")), str(row.get("away_team", "")), market), {})
        p_fair = shares.get(selection)
        weight = weights.get(market, anchor.ANCHOR_WEIGHT)
        p, edge = anchor.anchored_edge(market, p_model, p_fair, row.get("american_odds"), weight)
        if p is None:
            if is_bet:
                _to_lean(
                    df, index,
                    "Not staked: no fair price for this market from the bettable "
                    "books, so it cannot be anchored to the market.",
                )
            continue
        # Every row read here carries the blend from now on, staked or not:
        # a lean printed with the model's own edge showed a number the card
        # had just judged too small (2026-12-09: "+6.2%" on a pick the blend
        # put under 3.5%), and the board chooses and prints leans by it.
        df.at[index, "market_prob"] = round(float(p_fair), 4)
        df.at[index, "market_prob_source"] = CONSENSUS_ANCHORED
        df.at[index, "anchor_lift"] = round(p - float(p_fair), 4)
        df.at[index, "anchor_weight"] = weight
        df.at[index, "calibrated_model_prob"] = round(p, 4)
        df.at[index, "calibrated_edge"] = round(edge, 4)
        judged = (
            f"The model says {p_model:.1%} and the bettable books' "
            f"consensus says {p_fair:.1%}; "
            + (
                "blended halfway"
                if market not in weights
                else f"blended at the {weight:.0%} weight on the model this "
                     "market has learnt against the close,"
            )
            + f" that is {p:.1%}, an edge of {edge:+.1%} at this price"
        )
        if edge <= 0:
            # No edge at all on the blend: not a lean, a pass.
            df.at[index, "section"] = "Passes / notable avoids"
            df.at[index, "confidence_tier"] = "Pass/Avoid"
            df.at[index, "suggested_units"] = 0.0
            df.at[index, "suggested_wager_$"] = 0.0
            df.at[index, "qualifies_reason"] = f"{judged}: no edge once anchored to the market."
            df.at[index, "bet_down_to_american"] = ""
            continue
        if not is_bet:
            df.at[index, "qualifies_reason"] = f"{judged}. A lean, unstaked."
            df.at[index, "bet_down_to_american"] = _bet_down_to(df.loc[index])
            continue
        bar = max(
            ANCHORED_MIN_EDGE,
            min_calibrated_edge(market, selection, MIN_EDGE),
            minimum_edge_for(market, MIN_EDGE),
        )
        if edge < bar:
            _to_lean(df, index, f"{judged}, under the {bar:.1%} bar.")
        df.at[index, "bet_down_to_american"] = _bet_down_to(df.loc[index])
    return df


def _apply_trust(
    df: pd.DataFrame, weights: dict[str, float], feed: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Shrink each best bet's edge by what the evidence says, then re-read the bar.

    Two multipliers, each from a sister lab:

    - the market's trust weight (CBB's `models/trust.py`, read from
      `reports/selection_calibration`): ``p' = implied + w (p - implied)``, so
      the edge becomes ``w x edge``. The 2.5 line is left alone: its anchored
      rule already blends toward the market.
    - the line move (CBB's `models/line_move.py`, `reports/line_move`): a pick
      the market has moved against since its first captured price is halved.

    A best bet whose shrunk edge no longer clears its market's bar is shown as
    an unstaked lean with the reason. Nothing here can add a stake.
    """
    if not weights and (feed is None or feed.empty):
        return df
    df = df.copy()
    for index, row in df[df["section"] == "Best bets"].iterrows():
        market = str(row.get("market", ""))
        selection = str(row.get("selection", "")).strip().lower()
        edge = _float_value(row, "calibrated_edge")
        factor = 1.0
        reasons = []
        weight = weights.get(market)
        anchored = str(row.get("market_prob_source", "")).strip() == CONSENSUS_ANCHORED
        if weight is not None and weight < 1 and market != "total_2_5" and not anchored:
            factor *= weight
            reasons.append(
                f"{market}'s picks earned a trust weight of {weight:.2f} "
                "(selection_calibration.md)"
            )
        if feed is not None and not feed.empty:
            moved, first, latest = move_against(
                feed, str(row.get("home_team", "")), str(row.get("away_team", "")), market, selection
            )
            if moved:
                factor *= AGAINST_FACTOR
                reasons.append(
                    f"the market moved against it since its first price "
                    f"({first:.1%} to {latest:.1%} implied), so it is halved"
                )
        if factor >= 1:
            continue
        bar = _bet_down_to_bar(row) if anchored else min_calibrated_edge(market, selection, MIN_EDGE)
        shrunk = factor * edge
        if shrunk >= bar:
            # Still a best bet, but only at the shrunk edge: its bet-down-to
            # is where THAT edge reaches the bar.
            df.at[index, "bet_down_to_american"] = _bet_down_to(row, trust=factor)
            continue
        df.at[index, "section"] = "Leans"
        df.at[index, "confidence_tier"] = LEAN_TIER
        df.at[index, "suggested_units"] = 0.0
        df.at[index, "suggested_wager_$"] = 0.0
        df.at[index, "qualifies_reason"] = (
            f"Cleared the bar at {edge:+.1%}, but {'; and '.join(reasons)}: "
            f"that leaves {shrunk:+.1%}, under the {bar:.1%} bar."
        )
    return df


def build_thursday_best_bets(
    candidates: pd.DataFrame,
    max_best_bets: int = MAX_BEST_BETS_DEFAULT,
    max_passes: int = 12,
    market_reliability: dict[str, float] | None = None,
    trust_weights_path: Path | None = None,
    price_feed_path: Path | None = None,
    market_odds: pd.DataFrame | None = None,
    clv_detail_path: Path | None = None,
    learning_path: Path | None = None,
    opinions_path: Path | None = None,
) -> pd.DataFrame:
    if candidates.empty:
        return pd.DataFrame(columns=REPORT_COLUMNS)

    df = candidates.copy()
    if "status" not in df.columns:
        return pd.DataFrame(columns=REPORT_COLUMNS)
    df["section"] = df["status"].apply(_section)
    df["raw_model_prob"] = df.apply(lambda row: _value(row, "raw_model_prob", _value(row, "model_prob")), axis=1)
    df["calibrated_model_prob"] = df.apply(
        lambda row: _value(row, "calibrated_model_prob", _value(row, "model_prob")),
        axis=1,
    )
    df["raw_edge"] = df.apply(lambda row: _value(row, "raw_edge", _value(row, "edge")), axis=1)
    df["calibrated_edge"] = df.apply(lambda row: _value(row, "calibrated_edge", _value(row, "edge")), axis=1)
    df["book"] = df.apply(lambda row: _value(row, "book", ""), axis=1)
    df["notes"] = df.apply(lambda row: _value(row, "notes", ""), axis=1)
    df["totals_note"] = df.apply(_notes_for_totals, axis=1)
    market_reliability = market_reliability or _market_reliability_from_backtest()
    scores_and_reasons = df.apply(lambda row: _ranking_components(row, market_reliability), axis=1)
    df["ranking_score"] = scores_and_reasons.apply(lambda item: item[0])
    df["ranking_reason"] = scores_and_reasons.apply(lambda item: "; ".join(item[1]))
    df["bet_down_to_american"] = df.apply(_bet_down_to, axis=1)
    df["confidence_tier"] = df.apply(_confidence_tier, axis=1)
    df["risk_flags"] = df.apply(_risk_flags, axis=1)
    df["market_reliability_note"] = df.apply(lambda row: _market_reliability_note(row, market_reliability), axis=1)
    df["qualifies_reason"] = df.apply(lambda row: _qualifies_reason(row, row["section"]), axis=1)
    df["suggested_units"] = df.apply(
        lambda row: _suggested_units(row["confidence_tier"], row.get("american_odds")), axis=1
    )
    # Only the anchored 2.5 rule carries these; every other market's rows are
    # blank for them rather than absent, so the column selection below holds.
    for column in ("selection_rule", "market_prob", "market_prob_source", "anchor_lift", "anchor_weight"):
        if column not in df.columns:
            df[column] = pd.NA
    df["suggested_wager_$"] = (df["suggested_units"] * BANKROLL_UNIT_DOLLARS).round(2)

    # Cooper, 2026-12-07 ("do all 5"): a market behind the close is set
    # aside, and every other best bet is anchored to the bettable books'
    # fair price and must clear the raised bar on the blend.
    # Anchor first, gate second (2026-12-31): "Set aside" then names only
    # picks that cleared the bar, which are the ones the gate's own record
    # scores so that a market set aside can come back.
    from epl_betting_lab.reports.model_learning import load_weights

    df = _apply_anchor(df, market_odds, load_weights(learning_path))
    df = _apply_gate(df, load_markets_behind(clv_detail_path, opinions_path))
    df = _apply_trust(df, load_trust_weights(trust_weights_path), load_feed(price_feed_path))
    best = df[df["section"] == "Best bets"].sort_values(["ranking_score", "calibrated_edge"], ascending=False)
    # One match is one bet (the CBB lab's rule): draw-no-bet home and 1X2 home,
    # or one side's team total under and the other's over, are one result seen
    # two ways. Keep the highest-ranked best bet per match; show the rest as
    # leans, unstaked, so the slots go to other matches.
    same_match = best.duplicated(["home_team", "away_team"], keep="first")
    moved = best[same_match].copy()
    moved["section"] = "Leans"
    moved["confidence_tier"] = LEAN_TIER
    moved["suggested_units"] = 0.0
    moved["suggested_wager_$"] = 0.0
    moved["qualifies_reason"] = (
        "Cleared the bar, but a higher-ranked best bet is on the same match: "
        "one result seen two ways is one bet, not two."
    )
    best = best[~same_match].head(max_best_bets)
    leans = pd.concat([moved, df[df["section"] == "Leans"]]).sort_values(["ranking_score", "calibrated_edge"], ascending=False)
    passes = df[df["section"] == "Passes / notable avoids"].sort_values(["ranking_score", "calibrated_edge"], ascending=False).head(max_passes)
    report = pd.concat([best, leans, passes], ignore_index=True)
    return report[REPORT_COLUMNS]


def _validation_warning(validation_issues: pd.DataFrame | None, forced: bool = False) -> list[str]:
    if validation_issues is None or validation_issues.empty or "severity" not in validation_issues.columns:
        return []
    serious = validation_issues[validation_issues["severity"] == "error"]
    if serious.empty:
        return []
    prefix = "Generated with `--force` despite" if forced else "`data/manual/current_odds.csv` has"
    return [
        "## Current odds validation warning",
        "",
        f"{prefix} {len(serious)} serious validation issue(s). Run `python scripts/validate_current_odds.py` and fix serious issues before trusting this card.",
        "",
    ]


def render_thursday_best_bets(
    report: pd.DataFrame,
    validation_issues: pd.DataFrame | None = None,
    forced: bool = False,
) -> str:
    lines = [
        "# EPL Thursday Best Bets Report",
        "",
        "This report uses only the manual odds in `data/manual/current_odds.csv`. It does not fetch live odds, fabricate prices, or place bets.",
        "",
        "## Wednesday/Thursday checklist",
        "",
        "1. Copy `data/manual/current_odds_template.csv` to `data/manual/current_odds.csv` if needed.",
        "2. Enter real sportsbook prices in `american_odds` and the book name in `book`.",
        "3. Leave `closing_american_odds` blank until after the market closes.",
        "4. Run `python scripts/generate_thursday_best_bets.py`.",
        "5. Review best bets, leans, and passes before deciding manually.",
        "",
        "## Ranking and confidence guide",
        "",
        "The ranking score is a transparent 0-100 helper for sorting candidates. It rewards calibrated edge, calibrated probability, BETTABLE status, and historically stronger markets. It penalizes totals, totals unders, goal-environment under warnings, heavy juice worse than about -160, plus-money variance, and pass/avoid statuses.",
        "",
        "- Sizes are units to risk on the 1u Due List ladder: 1u on a plus price, or to win 1u on a minus price, up to +199; +200 to +500 0.6u; +501 to +1500 0.4u; longer 0.2u.",
        "- A: strongest best-bet profile, five times the ladder's size.",
        "- B: playable but not top tier, two and a half times it.",
        "- C: the ladder's size (every bet the card has staked lands here).",
        "- Pass/Avoid: no bet, suggested 0u.",
        "",
        "Totals unders cannot receive A-tier in this conservative version because they have been a historical leak; the report can still show them as B/C only when the existing protections leave them playable.",
        "",
    ]
    lines.extend(_validation_warning(validation_issues, forced=forced))
    if report.empty:
        lines.extend([
            "No candidate plays were produced from the current odds file.",
            "",
            "Check that upcoming fixtures and current odds use matching home/away team names.",
        ])
        return "\n".join(lines)

    for section in ["Best bets", "Leans", "Passes / notable avoids"]:
        subset = report[report["section"] == section]
        lines.extend([f"## {section}", ""])
        if subset.empty:
            lines.extend(["No rows in this section.", ""])
            continue
        for _, row in subset.iterrows():
            matchup = f"{row['home_team']} vs {row['away_team']}"
            price = int(float(row["american_odds"]))
            fair = int(float(row["fair_american"]))
            lines.append(f"### {matchup}")
            lines.append(f"- Play: {row['market']} {row['selection']} at {price:+d}")
            lines.append(f"- Status: {row['status']}")
            lines.append(f"- Confidence tier: {row['confidence_tier']} | Ranking score: {float(row['ranking_score']):.1f}/100")
            lines.append(f"- Suggested size: {row['suggested_units']}u")
            lines.append(
                f"- Probability: raw {float(row['raw_model_prob']):.1%}, "
                f"calibrated {float(row['calibrated_model_prob']):.1%}"
            )
            lines.append(
                f"- Edge: raw {float(row['raw_edge']):.1%}, "
                f"calibrated {float(row['calibrated_edge']):.1%}"
            )
            lines.append(f"- Fair price: {fair:+d}")
            if row["book"]:
                lines.append(f"- Book: {row['book']}")
            lines.append(f"- Why: {row['qualifies_reason']}")
            lines.append(f"- Ranking notes: {row['ranking_reason']}")
            lines.append(f"- Market reliability: {row['market_reliability_note']}")
            if row["risk_flags"]:
                lines.append(f"- Risk flags: {row['risk_flags']}")
            if row["totals_note"]:
                lines.append(f"- Totals note: {row['totals_note']}")
            if row["notes"]:
                lines.append(f"- Notes: {row['notes']}")
            lines.append("")
    return "\n".join(lines)


def _archive_generated_at(generated_at: datetime | None = None) -> tuple[datetime, str, str]:
    timestamp = generated_at or datetime.now()
    return timestamp, timestamp.strftime("%Y-%m-%d"), timestamp.strftime("%H%M%S")


def _validation_status(validation_issues: pd.DataFrame | None) -> str:
    if validation_issues is None:
        return "not_checked"
    if validation_issues.empty or "severity" not in validation_issues.columns:
        return "ready"
    severities = validation_issues["severity"].astype(str).str.lower()
    if (severities == "error").any():
        return "blocked"
    if (severities == "warning").any():
        return "warnings_only"
    return "ready"


def _section_count(report: pd.DataFrame, section: str) -> int:
    if report.empty or "section" not in report.columns:
        return 0
    return int((report["section"] == section).sum())


def _archive_paths(
    output_dir: Path,
    generated_at: datetime | None = None,
    overwrite: bool = False,
) -> tuple[datetime, dict[str, Path], str]:
    timestamp, date_label, time_label = _archive_generated_at(generated_at)
    archive_dir = output_dir / "archive" / "thursday_best_bets" / date_label
    archive_dir.mkdir(parents=True, exist_ok=True)

    suffix = ""
    while True:
        stem = f"{time_label}{suffix}_thursday_best_bets"
        paths = {
            "archive_csv": archive_dir / f"{stem}.csv",
            "archive_markdown": archive_dir / f"{stem}.md",
            "archive_metadata": archive_dir / f"{stem}_metadata.json",
        }
        if overwrite or not any(path.exists() for path in paths.values()):
            return timestamp, paths, suffix
        suffix = "_2" if not suffix else f"_{int(suffix.strip('_')) + 1}"


def archive_thursday_best_bets(
    report: pd.DataFrame,
    markdown: str,
    output_dir: Path,
    validation_issues: pd.DataFrame | None = None,
    forced: bool = False,
    generated_at: datetime | None = None,
    overwrite: bool = False,
) -> dict[str, Path]:
    timestamp, paths, _ = _archive_paths(output_dir, generated_at=generated_at, overwrite=overwrite)
    report.to_csv(paths["archive_csv"], index=False)
    paths["archive_markdown"].write_text(markdown, encoding="utf-8")

    metadata = {
        "generated_at": timestamp.isoformat(timespec="seconds"),
        "best_bets": _section_count(report, "Best bets"),
        "leans": _section_count(report, "Leans"),
        "passes": _section_count(report, "Passes / notable avoids"),
        "validation_status": _validation_status(validation_issues),
        "forced": bool(forced),
        "csv": str(paths["archive_csv"]),
        "markdown": str(paths["archive_markdown"]),
    }
    paths["archive_metadata"].write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return paths


def list_recent_thursday_archives(output_dir: Path | None = None, limit: int = 8) -> pd.DataFrame:
    output_dir = output_dir or OUTPUTS_DIR
    archive_root = output_dir / "archive" / "thursday_best_bets"
    if not archive_root.exists():
        return pd.DataFrame(columns=ARCHIVE_COLUMNS)

    rows = []
    for metadata_path in archive_root.glob("*/*_metadata.json"):
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        rows.append({
            "generated_at": metadata.get("generated_at", ""),
            "validation_status": metadata.get("validation_status", ""),
            "best_bets": metadata.get("best_bets", 0),
            "leans": metadata.get("leans", 0),
            "passes": metadata.get("passes", 0),
            "markdown": metadata.get("markdown", ""),
            "csv": metadata.get("csv", ""),
            "metadata": str(metadata_path),
        })

    if not rows:
        return pd.DataFrame(columns=ARCHIVE_COLUMNS)
    archives = pd.DataFrame(rows, columns=ARCHIVE_COLUMNS)
    return archives.sort_values("generated_at", ascending=False).head(limit).reset_index(drop=True)


def save_thursday_best_bets(
    report: pd.DataFrame,
    output_dir: Path,
    validation_issues: pd.DataFrame | None = None,
    forced: bool = False,
    archive: bool = True,
    generated_at: datetime | None = None,
    overwrite_archive: bool = False,
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "thursday_best_bets.csv"
    markdown_path = output_dir / "thursday_best_bets.md"
    markdown = render_thursday_best_bets(report, validation_issues=validation_issues, forced=forced)
    report.to_csv(csv_path, index=False)
    markdown_path.write_text(markdown, encoding="utf-8")
    paths = {"csv": csv_path, "markdown": markdown_path}
    if archive:
        paths.update(
            archive_thursday_best_bets(
                report,
                markdown,
                output_dir,
                validation_issues=validation_issues,
                forced=forced,
                generated_at=generated_at,
                overwrite=overwrite_archive,
            )
        )
    return paths
