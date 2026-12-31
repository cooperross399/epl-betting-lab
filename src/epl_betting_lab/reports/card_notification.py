"""Decide whether this run's card is worth an email, and write it.

The schedule runs twenty-one times a week. Emailing every run would train the
reader to ignore the mail, which is the failure mode that matters most here: an alert
nobody opens is worse than no alert, because it looks like coverage.

So a run posts only when the *selections* changed — one added, dropped, or
moved between best bets and leans. A price drifting a few cents is not news; it
is already visible in the run summary for anyone who wants it.

That makes silence meaningful, and silence is only safe to read if a broken run
is loud. It is: GitHub emails the workflow's author when a scheduled run fails.
So no email means the run happened and the card did not change — not that
nothing ran.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from epl_betting_lab.reports.scheduled_task_bridge import CARD_TASK_JSON
from epl_betting_lab.config import AUTOMATED_CARD_JSON, OUTPUTS_DIR, PROPS_CARD_JSON
from epl_betting_lab.reports.player_props_card import display_player
from epl_betting_lab.reports.run_summary import _quota_line
from epl_betting_lab.due_list import DUE_LIST_MD
from epl_betting_lab.reports.pick_display import (
    format_american_odds,
    format_market_list,
    split_stakeable,
)


#: The delivery issue's title, and the only place it is written.
#:
#: Renamed from "EPL Card" on 2026-09-15: the card carries the EFL Cup, the
#: Champions League and the Europa League alongside the Premier League.
#:
#: Changing this string moves the card to a different issue. The workflow
#: matches it EXACTLY against open issues and creates one when nothing matches,
#: so a rename without renaming the issue itself starts a fresh thread and
#: leaves every previous card behind in the old one. Issue #162 was renamed in
#: the same change.
ISSUE_TITLE = "Soccer Card — this week's picks"

#: Deliberately nobody.
#:
#: This comment used to open "@cooperross399 —", because an @mention notifies
#: whatever the watch settings say and the issue was the delivery mechanism.
#: Delivery has moved: the card is published to the `card-feed` branch and the
#: SOCCER CARD routine reads it there and presents it in Claude. The comment stays
#: as the written record, and the mention would now do nothing except force an
#: email that was asked to stop — a mention overrides an ignored subscription,
#: so silencing notifications without removing this would not have worked.
#:
#: Anything that needs a person's attention belongs in the routine's message,
#: not in a mention here.
NOTIFY_HANDLE = ""


def _read(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def _rows(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    lines = [
        # "Bet down to" (Cooper, 2026-11-01): the worst price at which the pick
        # still clears its bar, so a moved line can be judged without the model.
        # It sits after Tier on purpose: the SOCCER CARD routine's kickoff
        # filter reads Tier as the fourth cell and Edge, Price, Book and Units
        # as the last four, by position, so those five places must not move.
        "| Match | Market | Selection | Tier | Bet down to | Edge | Price | Book | Units |",
        "|:------|:-------|:----------|:-----|------------:|-----:|------:|:-----|------:|",
    ]
    for row in rows:
        edge = row.get("calibrated_edge")
        lines.append(
            f"| {_clean(row.get('home_team'))} v {_clean(row.get('away_team'))} "
            f"| `{_clean(row.get('market'))}` | {_clean(row.get('selection'))} "
            f"| {_clean(row.get('confidence_tier')) or '—'} "
            f"| {format_american_odds(row.get('bet_down_to_american'))} "
            f"| {f'{float(edge):+.1%}' if isinstance(edge, (int, float)) else '—'} "
            f"| {format_american_odds(row.get('american_odds'))} "
            f"| {_clean(row.get('book')) or '—'} "
            f"| {_clean(row.get('suggested_units'))} |"
        )
    lines.append("")
    return lines


def decide(
    *,
    card: Mapping[str, Any],
    generated: Mapping[str, Any],
    comparison: Mapping[str, Any],
    degraded: Sequence[str] = (),
    last_sent: datetime | None = None,
    now: datetime | None = None,
) -> tuple[bool, str]:
    """Should this run be emailed, and why?

    Returns (should_post, reason). The reason is reported either way, so a run
    that stays quiet can still explain itself in its own job log.

    A degraded run always sends. The reader is being asked to treat silence as
    "nothing moved", and that is only safe if anything going wrong breaks the
    silence — otherwise a week of failures looks exactly like a quiet week.
    """
    if degraded:
        return True, "Something went wrong in this run."
    card_ready = bool(card.get("card_ready", False)) and bool(
        generated.get("card_generated", False)
    )
    removed = list(comparison.get("removed") or [])

    if not card_ready:
        # A card that existed and now does not is worth knowing about. A run
        # that was already blocked and stayed blocked is not news, and would
        # otherwise email on every run of a broken week.
        if removed:
            return True, "The card is blocked; the previous card's picks are gone."
        return False, "No card, and none previously — nothing new to report."

    if not comparison.get("comparable"):
        return True, "First card with nothing to compare against."


    # Counted as "What changed" names them: only rows the card prints. Until
    # 2026-12-01 this counted passes and zero-stake leans too, so the
    # 2026-11-30 card said "6 added, 3 dropped" above a list of one and one.
    named = what_changed(comparison)
    counts = {
        word: sum(1 for line in named if line.startswith(f"**{word}:**"))
        for word in ("Added", "Dropped", "Moved")
    }
    if any(counts.values()):
        parts = []
        if counts["Added"]:
            parts.append(f"{counts['Added']} added")
        if counts["Dropped"]:
            parts.append(f"{counts['Dropped']} dropped")
        if counts["Moved"]:
            parts.append(f"{counts['Moved']} moved section")
        return True, "Selections changed: " + ", ".join(parts) + "."

    # Nothing changed. Send anyway if nothing has gone out today.
    #
    # Sending only on change was right when a person read the mail: a price
    # drifting is not news. It is wrong for something that reads daily, which
    # then finds a message from days ago and reports it as the state of play —
    # exactly what the first routine run did. A card a day is at most five
    # messages a week and means whatever reads them is never looking at a stale
    # one. A change is still described as a change, because that is the more
    # useful sentence when there is one.
    moment = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    if last_sent is None or last_sent.astimezone(timezone.utc).date() < moment.date():
        return True, "First card of the day; the selections are unchanged."

    moved_prices = len(comparison.get("price_changed") or [])
    return False, (
        f"Already sent today; same selections ({moved_prices} price move(s))."
    )


def read_degraded(path: Path | str | None) -> list[str]:
    """The reasons this run was degraded, one per line, or none."""
    if not path:
        return []
    target = Path(path)
    if not target.is_file():
        return []
    try:
        text = target.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return []
    return [line.strip() for line in text.splitlines() if line.strip()]


def closing_line_check(outputs: Path) -> list[str]:
    """The per-market closing-line verdicts `live_clv` wrote, as card lines."""
    from epl_betting_lab.reports.live_clv import VERDICTS_FILENAME, render_verdicts

    from epl_betting_lab.reports.props_clv import (
        VERDICTS_FILENAME as PROPS_VERDICTS_FILENAME,
        render_props_verdicts,
    )

    path = Path(outputs) / VERDICTS_FILENAME
    try:
        verdicts = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        verdicts = []
    lines = render_verdicts(verdicts if isinstance(verdicts, list) else [])
    # The props, the only staked Premier League picks on every card from
    # 2026-12-07 to 2026-12-13, judged the same way on their own record
    # (reports/props_clv.py): one pooled line under the team markets.
    try:
        props = json.loads((Path(outputs) / PROPS_VERDICTS_FILENAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        props = []
    props_lines = render_props_verdicts(props if isinstance(props, list) else [])
    # What the card has learnt from every opinion it printed, staked or not
    # (reports/model_learning.py, 2026-12-31).
    from epl_betting_lab.reports.model_learning import card_lines

    props_lines = list(props_lines) + card_lines(Path(outputs))
    if not props_lines:
        return lines
    if not lines:
        lines = ["### Closing-line check by market", ""]
    elif lines[-1] == "":
        lines = lines[:-1]
    return lines + props_lines + [""]


#: The card's own words for the sections it prints.
SECTION_WORDS = {"best_bets": "best bet", "leans": "lean"}


def what_changed(comparison: Mapping[str, Any]) -> list[str]:
    """The card's changes since the last run, in terms of what it prints.

    The comparison also tracks passes and zero-stake rows, which the card
    does not print. Naming those ("Added: ... over" above tables without it)
    sent the reader looking for a bet that was not there, so a change is
    named only from the side the card shows: a row that left the printed
    tables is Dropped, one that entered them is Added. Rows written before
    `shown` existed are taken as shown.
    """
    def shown(row: Mapping[str, Any], key: str = "shown") -> bool:
        return row.get(key, True) is not False

    lines: list[str] = []
    for row in comparison.get("added") or []:
        if shown(row):
            lines.append(f"**Added:** {_clean(row.get('label'))}")
    for row in comparison.get("removed") or []:
        if shown(row):
            lines.append(f"**Dropped:** {_clean(row.get('label'))}")
    for row in comparison.get("moved_section") or []:
        was, now = shown(row, "from_shown"), shown(row, "to_shown")
        label = _clean(row.get("label"))
        if was and now:
            before = SECTION_WORDS.get(_clean(row.get("from_section")), "")
            after = SECTION_WORDS.get(_clean(row.get("to_section")), "")
            words = f" ({before} to {after})" if before and after else ""
            lines.append(f"**Moved:** {label}{words}")
        elif was:
            lines.append(f"**Dropped:** {label}")
        elif now:
            lines.append(f"**Added:** {label}")
    return lines


def build_notification(
    *,
    output_dir: Path | None = None,
    now: datetime | None = None,
    run_url: str = "",
    degraded: Sequence[str] = (),
    trigger: str = "",
    last_sent: datetime | None = None,
) -> dict[str, Any]:
    outputs = OUTPUTS_DIR if output_dir is None else Path(output_dir)
    card = _read(outputs / CARD_TASK_JSON)
    generated = _read(outputs / AUTOMATED_CARD_JSON)
    comparison = _read(outputs / "automated_card_comparison.json")

    should_post, reason = decide(
        card=card,
        generated=generated,
        comparison=comparison,
        degraded=degraded,
        last_sent=last_sent,
        now=now,
    )
    stamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    card_ready = bool(card.get("card_ready", False)) and bool(
        generated.get("card_generated", False)
    )

    # Every run says how it was started, not only the manual ones.
    #
    # Labelling manual runs alone left the other kind unlabelled, which is
    # ambiguous rather than informative: a health check reading an older
    # message could not tell whether "no label" meant scheduled or meant the
    # message predated labelling, and had to say so. Labelling both makes an
    # unlabelled message mean exactly one thing — that it is old.
    manual = trigger == "workflow_dispatch"
    label = {
        "workflow_dispatch": "manual run",
        "schedule": "scheduled run",
    }.get(trigger, "")
    heading = f"## {stamp.strftime('%A %d %B, %H:%M UTC')}"
    if label:
        heading += f" — {label}"
    lines = [
        heading,
        "",
        reason,
        "",
    ]
    if manual:
        lines += [
            "_This run was started by hand, not by the schedule. If you did not "
            "start it, someone was testing._",
            "",
        ]

    if degraded:
        lines += ["### What went wrong", ""]
        lines += [f"- {item}" for item in degraded]
        lines += [
            "",
            "The card below was still built, from whatever evidence was "
            "available. Treat it with that in mind.",
            "",
        ]

    # Quota belongs in the mail, not only in the run summary. The routine
    # prompts ask for it, and a routine reads email — so asking for something
    # the email does not carry made it report "quota: missing" every week.
    shadow = _read(outputs / "provider_shadow_verification.json")
    quota = shadow.get("api_quota") if isinstance(shadow.get("api_quota"), Mapping) else {}
    quota_line = _quota_line(quota)
    if quota_line != "unknown":
        lines += [f"Provider quota: {quota_line}", ""]

    if card_ready:
        best, _ = split_stakeable(card.get("best_bets") or [])
        leans, _ = split_stakeable(card.get("leans") or [])
        lines += [
            f"Markets: **{format_market_list(card.get('included_markets'))}** "
            f"(excluded: {format_market_list(card.get('excluded_markets'))})",
            "",
            "### Best bets",
            "",
        ]
        lines += _rows(best) if best else ["_None._", ""]
        lines += ["### Leans", ""]
        lines += _rows(leans) if leans else ["_None._", ""]

        # A round the fixtures feed has not listed yet is set aside rather
        # than blocking the card (2026-11-27); say which, so its absence is
        # not read as the model passing on it.
        off_slate = generated.get("fixtures_not_on_slate") or []
        if off_slate:
            lines += [
                "_Priced but not on the fixture slate yet, so not rated on "
                "this card: " + ", ".join(str(item) for item in off_slate)
                + ". They return once the fixtures feed lists them._",
                "",
            ]

        # Player props appear only when the reviewed policy has approved
        # them and a pick cleared their deliberately high bar. No section
        # means props are held by policy or found nothing — never a signal
        # either way.
        props = _read(outputs / PROPS_CARD_JSON)
        prop_picks = props.get("picks") or []
        if prop_picks:
            lines += ["### Player props", ""]
            for pick in prop_picks:
                lines.append(
                    f"- {_clean(pick.get('home_team'))} v "
                    f"{_clean(pick.get('away_team'))} — "
                    f"**{_clean(display_player(pick))}** "
                    f"`{_clean(pick.get('market'))}` "
                    f"{_clean(pick.get('selection'))} at "
                    f"{float(pick.get('american_odds', 0)):+.0f} "
                    f"({_clean(pick.get('book'))}), "
                    f"bet down to {format_american_odds(pick.get('bet_down_to_american'))}, "
                    f"{pick.get('units')}u"
                )
            lines += [
                "",
                "_Props are staked on the same ladder as every other pick "
                "(1u, or to win 1u on a minus price, less from +200). The "
                "standing measurement demonstrates no edge, and books reprice "
                "on the team sheet after this card is built._",
                "",
            ]

        changes = what_changed(comparison)
        if changes:
            lines += ["### What changed", ""]
            lines += [f"- {change}" for change in changes]
            lines.append("")
    else:
        lines += [
            "### No card was produced",
            "",
            "This is a **blocked** card, not a card with no value: nothing was "
            "generated, so nothing is being withheld as a judgement.",
            "",
        ]
        root = _clean(generated.get("root_blocker"))
        if root:
            lines += [f"**Start here:** {root}", ""]

    # Competitions beyond the Premier League, written by
    # `scripts/build_extra_card.py` before the reports are rebuilt. Read from a
    # file rather than built here, so the card never depends on fourteen league
    # datasets and a results repository being reachable.
    extra = outputs / "extra_competitions_card.md"
    try:
        if extra.is_file():
            section = extra.read_text(encoding="utf-8").strip()
            if section:
                lines += ["", section, ""]
    except OSError as exc:
        # Named rather than swallowed: a section that silently stops appearing
        # looks exactly like a week with no cup fixtures.
        lines += ["", f"_The cup and European section could not be read: {exc}._", ""]

    # The Due List (anytime goalscorers on a drought), written by
    # `scripts/build_due_list.py`. A list beside the card, never part of it:
    # read from a file for the same reason as the section above.
    due = outputs / DUE_LIST_MD
    try:
        if due.is_file():
            section = due.read_text(encoding="utf-8").strip()
            if section:
                lines += ["", section, ""]
    except OSError as exc:
        lines += ["", f"_The Due List could not be read: {exc}._", ""]

    try:
        # OUTPUTS_DIR is imported at module scope. Importing it here as well
        # made it local to this whole function, so the very first line that
        # used it raised UnboundLocalError — before reaching this block.
        from epl_betting_lab.data.loaders import load_matches
        from epl_betting_lab.reports.card_scoreboard import (
            build_scoreboard,
            load_archived_cards,
            render_scoreboard,
        )

        archived = load_archived_cards(outputs / "archive" / "automated_cards")
        if archived:
            # The Beyond section's staked rows are printed above this
            # record and are not in it. Said out loud rather than left for a
            # reader to notice by adding the card up.
            from epl_betting_lab.reports.extra_competitions_card import (
                uncounted_beyond,
            )

            beyond = uncounted_beyond(outputs)
            lines += render_scoreboard(
                build_scoreboard(archived, load_matches()),
                uncounted=[beyond] if beyond else [],
            )
    except Exception:
        pass

    lines += closing_line_check(outputs)

    lines += [
        "---",
        "",
        "Recommendations only. No bet was placed and no settlement was applied.",
        "",
        "You get one card a day while the schedule runs, plus a message "
        "whenever a run goes wrong. So **a day with no message at all means a "
        "run did not happen.**",
        "",
    ]
    if run_url:
        lines += [f"[Full run summary]({run_url})", ""]

    return {"should_post": should_post, "reason": reason, "body": "\n".join(lines)}
