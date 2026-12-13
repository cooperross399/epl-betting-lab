"""Player-prop picks for the card, held by policy until a review says
otherwise.

This is the props counterpart of the automated card input: it reads the
props staging file, prices every staged outcome with the calibrated player
model, and emits picks — but only for prop markets the reviewed provider
policy lists in `required_markets`. Until an approval adds them, the report
states **Held by policy** and emits nothing, which is a decision on record,
never a "no value found".

The probability applied is the corrected one. The correction constants ship
here from the held-out validation of 2026-08-22 (PR #237): fitted on
February–March 2026 and proven on April–May it never saw, where it
straightened every volume bucket. Refit them when the measurement is rerun
on more history; do not tune them by hand.

Stakes are deliberately the smallest the card uses and the edge bar is
deliberately above the match-level bars, because the model prices the
morning and books reprice on the team sheet at T-75 minutes — a structural
deficit no fetch can close. The standing measurement demonstrates no edge
(about two qualifying picks a month); that sentence belongs in front of
every reader of this report, so the report carries it.

Never fabricates a price, never writes staging or manual files, never
places a bet, never applies settlement.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd

from epl_betting_lab.models.prop_anchor import anchored_probability, fair_probability, fair_table
from epl_betting_lab.models.value import bet_down_to_american
from epl_betting_lab.reports.pick_display import format_american_odds
from epl_betting_lab.books import bettable_only
from epl_betting_lab.staking import STAKE_RULE, staked_units
from epl_betting_lab.staging_provider_policy import entry_is_complete_approval
from epl_betting_lab.config import (
    PROPS_CARD_JSON,
    OUTPUTS_DIR,
    PROCESSED_DIR,
    PROJECT_ROOT,
    STAGING_DIR,
)
from epl_betting_lab.data.referee_appointments import APPOINTMENTS_FILENAME
from epl_betting_lab.providers.team_names import normalize_team_name
from epl_betting_lab.models.player_props import (
    CARD_STATS,
    FPL_STATS,
    PlayerPropsModel,
    PlayerRates,
    PropCalibration,
    add_card_columns,
)
from epl_betting_lab.providers.fpl_players import (
    FPL_AVAILABILITY_FILENAME,
    FPL_LOGS_FILENAME,
    FPL_PRIOR_FILENAME,
)
from epl_betting_lab.providers.player_props_staging import (
    PROP_EVENT_MARKETS,
    PROPS_STAGING_FILENAME,
)
from epl_betting_lab.reports.player_props_backtest import (
    SETTLEMENT_COLUMNS,
    YES_MARKETS,
    _implied_probability,
    _parse_selection,
    _player_key,
)


CARD_JSON_FILENAME = PROPS_CARD_JSON
CARD_MARKDOWN_FILENAME = "player_props_card.md"

HELD_STATUS = "Held by policy"
READY_STATUS = "Props card ready"
NO_STAGING_STATUS = "No props staging evidence"

#: The correction proven on held-out data (PR #237). Refit by rerunning the
#: measurement with a split; never hand-tune.
SHIPPED_CORRECTION = PropCalibration(
    intercept=-0.2383, slope=0.9133, fitted_on=7254
)

#: Markets the shipped correction does not touch. It was fitted on the
#: outcomes the bought prices held, which were shots on target and the
#: anytime scorer only (`data/outputs/player_props_backtest.md`); it is
#: applied to the four volume markets, and applying it to cards, tackles or
#: saves would borrow a measurement from markets they are not, so their
#: probabilities are the model's own, uncorrected.
UNCORRECTED_MARKETS = frozenset(
    {
        "player_to_receive_card",
        "player_to_receive_red_card",
        "player_tackles_alternate",
        "player_goalie_saves",
        "player_goalie_saves_alternate",
    }
)

#: The bar a prop's ANCHORED probability must clear against the posted price
#: (2026-12-13, `models.prop_anchor`). Until then the bar was 8 points on the
#: model alone, and 52 graded props went 11-41 for -9.92u: the model's
#: disagreement with the price was the model's own error. Chosen on the
#: props review (`reports/props_review.py`, `data/outputs/props_review.md`).
PROPS_EDGE_THRESHOLD = 0.035

#: The card's base stake, on the 1u Due List ladder since 2026-11-21 (Cooper:
#: "use the due list ladder style pricing but with 1u as the main instead of
#: .25u"): 1u, or to win 1u on a minus price, up to +199; 0.6u / 0.4u / 0.2u
#: from +200 (`staking`). Props have no demonstrated edge; they take the same
#: size as every other bet on the card, never more.
PROPS_UNITS = 1.0
UNITS_RULE = STAKE_RULE


def props_units(price: object) -> float:
    """Units to risk on one prop pick at `price` (the ladder)."""
    return staked_units(price)


@dataclass(frozen=True)
class PropPick:
    date: str
    #: The provider's exact kick-off timestamp, carried from the staging
    #: file. It was written there by `player_props_staging` and dropped
    #: here, so the only staleness filter this section had was the
    #: date-string compare `frame["date"] >= today` — under which a fixture
    #: that kicked off at 12:30 is still offered by the 15:00 run, because
    #: "2026-10-03" >= "2026-10-03". That is the defect that shipped eight
    #: already-played fixtures on 2026-09-28, for the one section that got
    #: neither the kickoff gate nor the freshness audit.
    #:
    #: Empty when the staging file predates this column: recorded as unknown
    #: rather than guessed, which `card_freshness` counts as unchecked.
    kickoff_time: str
    home_team: str
    away_team: str
    market: str
    player: str
    #: The player's side, from the model's own rates (the staging row has
    #: home and away but never says which the player is on).
    team: str
    selection: str
    model_probability: float
    implied_probability: float
    edge: float
    american_odds: float
    book: str
    units: float
    #: The appointed referee and his card factor, on booked and sent-off
    #: props only; blank and 1.0 before the appointment is announced.
    referee: str = ""
    referee_factor: float = 1.0
    #: The model's own name for the player (`player` is the listed book's
    #: spelling, which grading joins on). Two books spelling one player two
    #: ways are one outcome: `_one_stake_per_outcome` folds on this.
    model_player: str = ""
    #: The model's own probability and the books' fair probability the card's
    #: `model_probability` blends (2026-12-13).
    model_own_probability: float | None = None
    fair_probability: float | None = None
    #: The worst price at which this pick still clears the props bar
    #: (Cooper, 2026-11-01: every pick carries a "bet down to" number).
    bet_down_to_american: int | None = None


def approved_prop_markets(policy_path: Path | None = None) -> list[str]:
    """Prop markets the reviewed policy has approved. Empty means held."""
    path = (
        Path(policy_path)
        if policy_path
        else PROJECT_ROOT / "data" / "manual" / "staging_provider_policy.json"
    )
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return []
    entries = payload.get("provider_allowlist_entries")
    if not isinstance(entries, Mapping):
        return []
    approved: set[str] = set()
    for entry in entries.values():
        # The same envelope the match card reads: a market list under a
        # `proposed` or `revoked` entry, or one with no reviewer or receipt,
        # approves nothing here either.
        if not entry_is_complete_approval(entry):
            continue
        markets = entry.get("required_markets")
        if isinstance(markets, list):
            approved.update(str(item).strip() for item in markets)
    return [m for m in PROP_EVENT_MARKETS if m in approved]


def drop_started_fixtures(frame: pd.DataFrame, moment: datetime) -> pd.DataFrame:
    """Rows whose kick-off has not passed, by the provider's own timestamp.

    The only staleness filter this section had was the date-string compare
    `frame["date"] >= today`, which keeps a fixture on the card for the whole
    day it is played: `"2026-10-03" >= "2026-10-03"` is true at 15:00 for a
    match that kicked off at 12:30. `player_props_staging` has been writing
    `commence_time` into every row the whole time and nothing read it.

    A separate function so it can be tested on its own. Reaching this filter
    through `build_player_props_card` needs an approved policy, a staging
    file and player match logs, and a test that has to build all three to
    check a comparison is a test that will be deleted.

    An unparseable or missing timestamp is KEPT. The date compare still
    applies to it and `card_freshness` will count it unchecked, which is the
    honest answer; dropping a fixture because a column would not parse is the
    worse failure.
    """
    if "commence_time" not in frame.columns:
        return frame
    kickoff = pd.to_datetime(frame["commence_time"], errors="coerce", utc=True)
    cutoff = pd.Timestamp(moment)
    cutoff = cutoff.tz_localize("UTC") if cutoff.tzinfo is None else cutoff.tz_convert("UTC")
    return frame[~(kickoff <= cutoff)]


#: Markets whose pick is a goalkeeper. Cooper, 2026-10-23: "for goalie saves
#: just put the team name. Idk goalies names".
GOALKEEPER_MARKETS = frozenset({"player_goalie_saves", "player_goalie_saves_alternate"})


def display_player(pick: Mapping[str, object]) -> str:
    """The name a reader sees: "Brighton goalkeeper" for a saves pick, the
    player otherwise. The pick's `player` field is untouched, because
    settlement matches on it. With no team recorded the name stays."""
    team = str(pick.get("team") or "").strip()
    if str(pick.get("market")) in GOALKEEPER_MARKETS and team:
        return f"{team} goalkeeper"
    return str(pick.get("player") or "")


def needs_fpl_logs(markets: list[str]) -> bool:
    """Whether any of `markets` is rated on the Fantasy Premier League logs."""
    return any(SETTLEMENT_COLUMNS.get(m) in FPL_STATS for m in markets)


def canonical_clubs(logs: pd.DataFrame) -> pd.DataFrame:
    """`logs` with `team` and `opponent` in the project's spelling.

    Understat writes "Manchester United", "Newcastle United" and three more
    clubs its own way, and the staged prices carry "Man United" and
    "Newcastle". Until 2026-11-17 the logs were fitted as written, so a player
    of those five clubs matched neither side of his own fixture and was never
    priced, and their opponent factors were never read.
    """
    frame = logs.copy()
    for column in ("team", "opponent"):
        if column in frame.columns:
            frame[column] = frame[column].map(normalize_team_name)
    return frame


def _resolve_player(
    model: PlayerPropsModel, name: str, home: str, away: str
) -> PlayerRates | None:
    """The model's player for a book's spelling, on one of the two sides.

    The exact name first. Otherwise a name whose tokens contain, or are
    contained by, exactly one squad player's tokens on either side — books
    add or drop given names ("Iyenoma Destiny Udogie" against FPL's "Destiny
    Udogie"). Any ambiguity is no opinion, never a guess.
    """
    exact = model.players.get(name)
    if exact is not None:
        return exact
    tokens = frozenset(_player_key(name).split())
    if not tokens:
        return None
    found = [
        rates
        for rates in model.players.values()
        if rates.team in (home, away)
        and (
            (player_tokens := frozenset(_player_key(rates.player).split()))
            and (player_tokens <= tokens or tokens <= player_tokens)
        )
    ]
    return found[0] if len(found) == 1 else None


#: At or below this chance of playing the next round, a player is not priced.
#: FPL publishes 0, 25, 50 and 75: 75 is a knock the player usually plays
#: through, and pricing him down for it would be a guess about minutes.
UNAVAILABLE_CHANCE = 50
UNAVAILABLE_STATUSES = frozenset({"i", "s", "u", "n"})


def _load_unavailable(path: Path) -> list[dict[str, str]]:
    """Players FPL says will probably not play the round the fixtures belong to.

    While a gameweek is in progress (`round_in_progress`, recorded by the
    fetch) the fixtures still to play are THIS round and the stated chance
    read is `chance_this_round`; between gameweeks it is `chance_next_round`,
    as the match context reads it. Reading the next round's chance during a
    round in progress priced a player suspended for tonight, whose chance for
    the following week reads 100. `chance` is the one the decision used;
    `chance_next_round` is kept as the next round's figure.
    """
    if not path.is_file():
        return []
    try:
        table = pd.read_csv(path, dtype=str).fillna("")
    except (OSError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError):
        return []
    out = []
    for row in table.to_dict("records"):
        in_progress = str(row.get("round_in_progress") or "").strip().casefold() in ("true", "1")
        next_chance = pd.to_numeric(row.get("chance_next_round"), errors="coerce")
        this_chance = pd.to_numeric(row.get("chance_this_round"), errors="coerce")
        chance = this_chance if in_progress and not pd.isna(this_chance) else next_chance
        status = str(row.get("status") or "").strip().casefold()
        if (not pd.isna(chance) and chance <= UNAVAILABLE_CHANCE) or (
            pd.isna(chance) and status in UNAVAILABLE_STATUSES
        ):
            out.append({
                "player": str(row.get("player") or ""),
                "team": str(row.get("team") or ""),
                "status": status,
                "chance": "" if pd.isna(chance) else str(int(chance)),
                "chance_next_round": "" if pd.isna(next_chance) else str(int(next_chance)),
                "news": str(row.get("news") or ""),
            })
    return out


def _load_referees(path: Path) -> dict[tuple[str, str], tuple[str, float]]:
    """(home, away) -> (referee, card factor) from the appointments file."""
    if not path.is_file():
        return {}
    try:
        table = pd.read_csv(path, dtype=str).fillna("")
    except (OSError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError):
        return {}
    out: dict[tuple[str, str], tuple[str, float]] = {}
    for row in table.to_dict("records"):
        factor = pd.to_numeric(row.get("card_factor"), errors="coerce")
        referee = str(row.get("referee") or "").strip()
        if referee and not pd.isna(factor) and factor > 0:
            out[(str(row.get("home_team")), str(row.get("away_team")))] = (referee, float(factor))
    return out


def _unavailable_match(
    unavailable: list[dict[str, str]], name: str, home: str, away: str
) -> dict[str, str] | None:
    """The FPL entry for a book's spelling, by the same token rule as `_resolve_player`."""
    tokens = frozenset(_player_key(name).split())
    if not tokens:
        return None
    found = [
        entry for entry in unavailable
        if entry["team"] in (home, away)
        and (entry_tokens := frozenset(_player_key(entry["player"]).split()))
        and (entry_tokens <= tokens or tokens <= entry_tokens)
    ]
    return found[0] if len(found) == 1 else None


def _one_stake_per_outcome(picks: list[PropPick]) -> list[PropPick]:
    """Keep the best-edge rung of each player's outcome.

    A ladder (`Over@0.5`, `Over@1.5`, ...) and two markets on one stat (the
    saves line and the saves ladder) settle on one number: staking every
    rung that clears the bar is one position sized several times. Grouped on
    fixture, player, stat and side; the line is what is chosen between. The
    player is the model's own name where the pick carries it, so two books'
    spellings of one player ("Alexander Isak", "Isak") are one outcome and
    the better-edge spelling keeps the stake.
    """
    best: dict[tuple, PropPick] = {}
    for pick in picks:
        side, _ = _parse_selection(pick.selection)
        key = (
            pick.date,
            pick.home_team,
            pick.away_team,
            SETTLEMENT_COLUMNS.get(pick.market, pick.market),
            pick.model_player or pick.player,
            "over" if side.casefold() == "yes" else side.casefold(),
        )
        if key not in best or pick.edge > best[key].edge:
            best[key] = pick
    return list(best.values())


def _one_stake_per_player(picks: list[PropPick]) -> list[PropPick]:
    """Keep one prop per player per match: the best edge.

    The CBB lab's rule, applied to props: a player's goal is a shot on target
    is a shot, so anytime scorer, shots on target and shots on one player are
    one afternoon seen three ways, and staking all three triples one position.
    The 2026-10-31 card staked Jordan Henderson all three ways.
    """
    best: dict[tuple, PropPick] = {}
    for pick in picks:
        key = (pick.date, pick.home_team, pick.away_team, pick.model_player or pick.player)
        if key not in best or pick.edge > best[key].edge:
            best[key] = pick
    return list(best.values())


def build_player_props_card(
    *,
    props_staging_path: Path | None = None,
    logs_path: Path | None = None,
    fpl_logs_path: Path | None = None,
    fpl_prior_path: Path | None = None,
    availability_path: Path | None = None,
    referees_path: Path | None = None,
    policy_path: Path | None = None,
    run_at: datetime | None = None,
    edge_threshold: float = PROPS_EDGE_THRESHOLD,
    correction: PropCalibration = SHIPPED_CORRECTION,
) -> dict[str, object]:
    staging = (
        Path(props_staging_path)
        if props_staging_path
        else Path(STAGING_DIR) / PROPS_STAGING_FILENAME
    )
    logs_file = (
        Path(logs_path)
        if logs_path
        else Path(PROCESSED_DIR) / "player_match_logs.csv"
    )
    fpl_logs_file = (
        Path(fpl_logs_path)
        if fpl_logs_path
        else Path(PROCESSED_DIR) / FPL_LOGS_FILENAME
    )
    fpl_prior_file = (
        Path(fpl_prior_path)
        if fpl_prior_path
        else Path(fpl_logs_file).parent / FPL_PRIOR_FILENAME
    )
    availability_file = (
        Path(availability_path)
        if availability_path
        else Path(fpl_logs_file).parent / FPL_AVAILABILITY_FILENAME
    )
    referees_file = (
        Path(referees_path)
        if referees_path
        else Path(PROCESSED_DIR) / APPOINTMENTS_FILENAME
    )
    moment = run_at or datetime.now().astimezone()
    today = moment.strftime("%Y-%m-%d")

    approved = approved_prop_markets(policy_path)
    summary: dict[str, object] = {
        "generated_at": moment.isoformat(timespec="seconds"),
        "approved_prop_markets": approved,
        "held_prop_markets": [
            m for m in PROP_EVENT_MARKETS if m not in approved
        ],
        "edge_threshold": edge_threshold,
        "units_per_pick": PROPS_UNITS,
        "units_rule": UNITS_RULE,
        "correction": {
            "intercept": correction.intercept,
            "slope": correction.slope,
            "fitted_on": correction.fitted_on,
        },
        "markets_with_staged_prices": [],
        "picks": [],
        "cleared": [],
        "withheld_unavailable": [],
        "safety": {
            "prices_fabricated": False,
            "bets_placed": False,
            "settlement_applied": False,
            "protected_files_written": False,
        },
    }

    if not approved:
        # Held is not blind: which prop markets hold staged prices is
        # evidence a future approval binds to, so it is reported even while
        # nothing is priced.
        if staging.is_file():
            try:
                staged = pd.read_csv(staging, dtype=str)
                summary["markets_with_staged_prices"] = sorted(
                    set(staged.get("market", pd.Series(dtype=str)).dropna())
                    & set(PROP_EVENT_MARKETS)
                )
            except (OSError, UnicodeError, pd.errors.ParserError):
                pass
        summary["status"] = HELD_STATUS
        summary["note"] = (
            "Every prop market is held by the reviewed provider policy. "
            "Nothing here is a pass or a no-value call: no prop was priced "
            "because none is approved, and enabling one is a reviewed "
            "decision behind the policy gate."
        )
        return summary

    if not staging.is_file():
        summary["status"] = NO_STAGING_STATUS
        summary["note"] = (
            "Prop markets are approved but no props staging file exists for "
            "this run. No price was invented; run the props staging fetch."
        )
        return summary

    frame = pd.read_csv(staging, dtype=str)
    required_columns = {
        "date",
        "home_team",
        "away_team",
        "market",
        "player",
        "selection",
        "american_odds",
        "book",
    }
    missing = required_columns - set(frame.columns)
    if missing:
        summary["status"] = NO_STAGING_STATUS
        summary["note"] = (
            f"The props staging file is missing columns {sorted(missing)}; "
            "refusing to price from a partial schema."
        )
        return summary
    frame["american_odds"] = pd.to_numeric(
        frame["american_odds"], errors="coerce"
    )
    frame = frame.dropna(subset=["american_odds"])
    # Only a price Cooper can take, and before the staged-market evidence is
    # read: a market priced only at ReBet or Courtside is not on offer to him.
    frame = bettable_only(frame)
    frame = frame[frame["date"] >= today]
    frame = drop_started_fixtures(frame, moment)
    # Every prop market holding a live price, approved or not: a held
    # market's prices are the evidence its approval binds to.
    summary["markets_with_staged_prices"] = sorted(
        set(frame["market"]) & set(PROP_EVENT_MARKETS)
    )
    frame = frame[frame["market"].isin(approved)]

    if not logs_file.is_file():
        summary["status"] = NO_STAGING_STATUS
        summary["note"] = (
            "Prop markets are approved but the player match logs are "
            "missing, so no rate can be modelled and no pick is made."
        )
        return summary
    logs = canonical_clubs(add_card_columns(pd.read_csv(logs_file, dtype=str)))
    for stat in set(SETTLEMENT_COLUMNS.values()) | {"minutes"}:
        if stat in logs.columns:
            logs[stat] = pd.to_numeric(logs[stat], errors="coerce").fillna(0)
    model = PlayerPropsModel().fit(logs)

    # Tackles and saves are rated on the Fantasy Premier League logs. Absent
    # logs mean no opinion on those markets, never a baseline one.
    fpl_model: PlayerPropsModel | None = None
    if needs_fpl_logs(approved) and fpl_logs_file.is_file():
        fpl_logs = pd.read_csv(fpl_logs_file, dtype=str)
        if not fpl_logs.empty:
            for column in ("minutes", *FPL_STATS):
                fpl_logs[column] = pd.to_numeric(
                    fpl_logs[column], errors="coerce"
                ).fillna(0)
            prior = (
                pd.read_csv(fpl_prior_file, dtype=str)
                if fpl_prior_file.is_file()
                else None
            )
            fpl_model = PlayerPropsModel(stats=FPL_STATS).fit(
                fpl_logs, prior=prior
            )

    # The books' fair probability of every outcome, from every bettable
    # book's quote (two-sided de-vig, else one-sided over the run's own
    # overround): the anchor the card's probability is blended with.
    fairs = fair_table(frame)

    # Best price per outcome across books, matching the card's behaviour.
    best: dict[tuple, dict] = {}
    for _, row in frame.iterrows():
        key = (
            row["date"],
            row["home_team"],
            row["away_team"],
            row["market"],
            row["player"],
            row["selection"],
        )
        if key not in best or float(row["american_odds"]) > float(
            best[key]["american_odds"]
        ):
            best[key] = row.to_dict()

    # FPL's fitness flags: a player unlikely to play is not priced at all.
    unavailable = _load_unavailable(availability_file)
    # The appointed referee scales the booked and sent-off rates.
    referees = _load_referees(referees_file)
    withheld: dict[str, dict[str, str]] = {}

    picks: list[PropPick] = []
    # How many outcomes the model gave an opinion on, whether or not the
    # opinion cleared the bar: the board says how much the card priced
    # beside how much it lists. An outcome is counted once on the model's
    # own player, stat, side and line, however many books spell him or
    # however many provider markets carry the line.
    priced_outcomes: set[tuple] = set()
    no_fair = 0
    for row in best.values():
        flagged = _unavailable_match(
            unavailable, str(row["player"]), str(row["home_team"]), str(row["away_team"])
        )
        if flagged is not None:
            withheld.setdefault(flagged["player"], flagged)
            continue
        market = str(row["market"])
        stat = SETTLEMENT_COLUMNS.get(market)
        if stat is None:
            continue
        source = fpl_model if stat in FPL_STATS else model
        if source is None:
            continue
        # The player prices as a member of one of the two squads; venue
        # follows the team the logs last saw them with.
        rates = _resolve_player(
            source, str(row["player"]), str(row["home_team"]), str(row["away_team"])
        )
        if rates is None:
            continue
        if rates.team == str(row["home_team"]):
            venue, opponent = "home", str(row["away_team"])
        elif rates.team == str(row["away_team"]):
            venue, opponent = "away", str(row["home_team"])
        else:
            # The logs know this player under another team: a transfer the
            # data has not caught up with. No opinion is the honest answer.
            continue
        referee, multiplier = "", 1.0
        if stat in CARD_STATS:
            referee, multiplier = referees.get(
                (str(row["home_team"]), str(row["away_team"])), ("", 1.0)
            )
        name, point = _parse_selection(str(row["selection"]))
        # A whole-number line is a book's "N or more" ladder, which the board
        # would grade as over N: no opinion rather than a wrong one.
        if point is not None and float(point).is_integer():
            continue
        if name.casefold() == "over" and point is not None:
            raw = source.over_probability(
                rates.player, stat, point, opponent=opponent, venue=venue,
                multiplier=multiplier,
            )
        elif market in YES_MARKETS and name.casefold() == "yes":
            raw = source.over_probability(
                rates.player, stat, 0.5, opponent=opponent, venue=venue,
                multiplier=multiplier,
            )
        else:
            raw = None
        if raw is None:
            continue
        priced_outcomes.add((
            str(row["date"]), str(row["home_team"]), str(row["away_team"]), stat, rates.player,
            "over" if name.casefold() == "yes" else name.casefold(), 0.5 if point is None else point,
        ))
        own = raw if market in UNCORRECTED_MARKETS else correction.apply(raw)
        # No fair price, no anchored opinion: not staked, as on the team card.
        fair = fair_probability(fairs, row)
        probability = anchored_probability(own, fair)
        if probability is None:
            no_fair += 1
            continue
        american = float(row["american_odds"])
        implied = _implied_probability(american)
        edge = probability - implied
        if edge < edge_threshold:
            continue
        picks.append(
            PropPick(
                date=str(row["date"]),
                kickoff_time=str(row.get("commence_time") or "").strip(),
                home_team=str(row["home_team"]),
                away_team=str(row["away_team"]),
                market=market,
                player=str(row["player"]),
                team=rates.team,
                selection=str(row["selection"]),
                model_probability=round(probability, 4),
                implied_probability=round(implied, 4),
                edge=round(edge, 4),
                american_odds=american,
                book=str(row["book"]),
                units=props_units(american),
                referee=referee,
                referee_factor=round(multiplier, 4),
                model_player=rates.player,
                model_own_probability=round(own, 4),
                fair_probability=round(fair, 4) if fair is not None else None,
                bet_down_to_american=bet_down_to_american(probability, edge_threshold),
            )
        )

    # Every outcome that cleared the bar, before one stake per player is
    # kept: the Due List is tracked with units only where this card wanted
    # the bet itself (scripts/build_due_list.py `cleared_ids`).
    summary["cleared"] = [
        {"player": p.player, "model_player": p.model_player, "market": p.market,
         "selection": p.selection, "american_odds": p.american_odds}
        for p in picks
    ]
    picks = _one_stake_per_player(_one_stake_per_outcome(picks))
    picks.sort(key=lambda p: -p.edge)
    summary["status"] = READY_STATUS
    summary["picks"] = [p.__dict__ for p in picks]
    # `below_bar` is every priced outcome that is not a pick: short of the
    # bar, a rung folded into the one kept for its outcome, or another prop
    # on a player who already has one (`_one_stake_per_player`). Each kept
    # pick is one distinct priced outcome, so this is never negative.
    summary["priced"] = len(priced_outcomes)
    summary["below_bar"] = len(priced_outcomes) - len(picks)
    # Priced by the model but with no fair price from the books: never staked.
    summary["no_fair_price"] = no_fair
    summary["withheld_unavailable"] = sorted(withheld.values(), key=lambda e: e["player"])
    summary["note"] = (
        "The standing measurement demonstrates no edge in these markets. "
        "Each prop's probability is the model blended halfway with the books' "
        "fair price, and a pick must beat the posted price on that blend. "
        "Books reprice on the team sheet after this card is built."
    )
    return summary


def save_player_props_card(
    output_dir: Path | None = None, **kwargs: object
) -> dict[str, object]:
    outputs = Path(output_dir) if output_dir else Path(OUTPUTS_DIR)
    outputs.mkdir(parents=True, exist_ok=True)
    summary = build_player_props_card(**kwargs)  # type: ignore[arg-type]

    json_path = outputs / CARD_JSON_FILENAME
    json_path.write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    markdown_path = outputs / CARD_MARKDOWN_FILENAME
    markdown_path.write_text(render_player_props_markdown(summary), encoding="utf-8")

    return {
        "summary": summary,
        "json": str(json_path),
        "markdown": str(markdown_path),
    }


def render_player_props_markdown(summary: Mapping[str, object]) -> str:
    """The props card as markdown."""
    lines = [
        "# Player Props Card",
        "",
        f"- Status: **{summary['status']}**",
        f"- Approved prop markets: "
        f"{', '.join(summary.get('approved_prop_markets') or []) or 'none'}",
        f"- Held prop markets: "
        f"{', '.join(summary.get('held_prop_markets') or []) or 'none'}",
        "",
        str(summary.get("note", "")),
        "",
    ]
    picks = summary.get("picks") or []
    priced = summary.get("priced")
    if isinstance(priced, int) and not isinstance(priced, bool):
        below = summary.get("below_bar")
        lines += [
            f"- Priced: {priced} prop outcome{'s' if priced != 1 else ''} had a "
            f"model opinion; {len(picks)} {'are' if len(picks) != 1 else 'is'} "
            f"picked and {below if isinstance(below, int) else priced - len(picks)} "
            "not (short of the bar, or a rung folded into the one kept for its outcome).",
            "",
        ]
    if picks:
        lines += [
            "## Picks",
            "",
            "| Match | Market | Player | Selection | Model prob | Edge | "
            "Price | Bet down to | Book | Units |",
            "|:------|:-------|:-------|:----------|-----------:|-----:|"
            "------:|------------:|:-----|------:|",
        ]
        for pick in picks:
            lines.append(
                f"| {pick['home_team']} v {pick['away_team']} | "
                f"`{pick['market']}` | {display_player(pick)} | "
                f"{pick['selection']} | {pick['model_probability']:.1%} | "
                f"{pick['edge']:+.1%} | {pick['american_odds']:+.0f} | "
                f"{format_american_odds(pick.get('bet_down_to_american'))} | "
                f"{pick['book']} | {pick['units']} |"
            )
        lines.append("")
        refereed = sorted({
            (p["home_team"], p["away_team"], p.get("referee"), p.get("referee_factor"))
            for p in picks if p.get("referee")
        })
        if refereed:
            lines += [
                "Card props are priced with the appointed referee's card "
                "factor (his bookings against what the two sides usually "
                "collect, shrunk toward 1):",
                "",
            ]
            lines += [f"- {h} v {a}: {r}, x{f:.2f}" for h, a, r, f in refereed]
            lines.append("")
    withheld = summary.get("withheld_unavailable") or []
    if withheld:
        lines += [
            "## Not priced: unlikely to play",
            "",
            "Fantasy Premier League gives these players a 50% chance of "
            "playing or less, or lists them as injured, suspended or "
            "unavailable, so none of their props is priced.",
            "",
        ]
        for entry in withheld:
            chance = entry.get("chance", entry.get("chance_next_round"))
            lines.append(
                f"- {entry['player']} ({entry['team']})"
                + (f", {chance}%" if chance not in (None, "") else "")
                + (f": {entry['news']}" if entry.get("news") else "")
            )
        lines.append("")
    lines += [
        "## Safety",
        "",
        "- No price fabricated, no bet placed, no settlement applied, no "
        "protected file written.",
        "",
    ]
    return "\n".join(lines)
