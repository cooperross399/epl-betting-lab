# CLAUDE.md — EPL Betting Lab Operating Instructions

This repository is the source of truth for the EPL Betting Lab / EPL Model.
Claude operates this repo directly; the older `AGENTS.md` and `codex/` files are
legacy ChatGPT/Codex material. When they conflict with this file, this file wins.

**Active repo path: `/Users/cooperross/Projects/epl-betting-lab`.** The old
`~/Downloads/epl-betting-lab` path is dead: macOS privacy controls (TCC) block
reads there and produce confusing `Operation not permitted` errors. Do not use
it.

## Odds API plan: 5,000,000 credits a month (from 2026-11-11)

Cooper upgraded The Odds API subscription on 2026-11-11: "i updated my
subscription to 5 million credits. let all the models/hubs know". One account
funds every lab (nhl, cbb, epl/soccer, football, ncaaf — separate secret names,
one shared quota), and the month starts on the 1st (the counter reset to 99,954
on 2026-11-01). Before the upgrade the plan was 100,000 a month, and the account
was burning about 6,000 a day (60,650 used 2026-11-01 to 11, read off the soccer
card's quota line), on course to run dry around 2026-11-17. **Any figure in this
file that measures a spend against 100,000 (or 20,000) is superseded by this
note.** Live gates still read `x-requests-remaining`, which is the truth on any
given day; check it before a large purchase.

## Read these first

**The card is produced by GitHub Actions, not by anything on Cooper's machine.**
`.github/workflows/matchday-refresh.yml` runs twenty-one times a week — three on
every day of the week (Tuesday and Wednesday since 2026-10-21, so the next
round reaches the card after a Monday finish) — and fetches results, fetches prices, rebuilds
every report, and renders the card on the run page. It needs no laptop, no
terminal, and no Claude routine. Read it at Actions → Matchday Refresh → latest
run.

The Claude routines — two are live, **SOCCER CARD** and **SOCCER WATCH**
(named EPL CARD and EPL WATCH until 2026-09-16, and EPL Model before that) —
are optional and read the **`card-feed` branch**, not email and
not the filesystem. Every run publishes `latest_card_comment.md` and
`latest_status.json` there, and the routine presents the card in Claude with a
PushNotification. A routine that did not run is not the card failing; the two
are independent and only the workflow is load-bearing. Never tell Cooper to
open a terminal to get a card.

Every session, in this order. They replace chat history as project memory, so no
prior conversation and no ChatGPT is needed to operate this repo.

1. `CLAUDE.md` (this file) — hard rules, which override everything.
2. `docs/claude_autonomy_operating_model.md` — how Claude works autonomously,
   what a hard stop means, and how to problem-solve instead of giving up.
3. `docs/soccer_scheduled_tasks_bridge.md` — the Claude routines (SOCCER CARD and
   SOCCER WATCH), and why they are a reading layer rather than how the card is
   made.
4. `docs/no_terminal_operations.md` — doing things from a browser.
5. `README.md` — full command reference.
6. Latest `data/outputs/` reports, then GitHub PRs, Actions runs, and the
   **“EPL Betting Lab — Claude Operating Home”** issue:
   <https://github.com/cooperross399/epl-betting-lab/issues/135>

**Never route Cooper to ChatGPT** for memory, next steps, status, or debugging.
Use the repo, the reports, and GitHub.

## Current operating state

- Provider **The Odds API is allowlisted for all eight priced markets** —
  `1x2`, `btts`, `total_2_5`, `double_chance`, `draw_no_bet`, `corners_1x2`,
  `corners_total_9_5`, `corners_total_10_5` — approved by Cooper on
  2026-08-21 (PR #224, receipt
  `odds_api-20260821T114655-0400-20ffa5677988`). The approval was made with
  the measurement evidence in view and against its recommendation; the next
  bullet is why that matters.
- `total_2_5` was excluded on 2026-08-17 and **reopened on 2026-08-19**. The
  original finding — that the complete 2.5 line existed only at William Hill,
  Betsson and Nordic Bet — was true of the bulk `totals` market, the only one
  examined. It was never true of `alternate_totals`, where BetRivers and
  FanDuel each carry 2.5 on every fixture. The market is sourced from there.
  - The lesson worth keeping: "no book offers this" was really "no book offers
    this *in the market we looked at*". Check coverage per bookmaker with
    `Provider Market Discovery` → `line_coverage` before concluding a market is
    unreachable.
- **Every market has now been measured against real prices** — the unpriced ones
  were bought per event. Not one interval excludes zero; `corners_total_10_5`
  is −18.82% and `double_chance` −6.47%; `draw_no_bet` is +8.24% on 68 bets.
  Only `corners_1x2` can never be measured, because the provider does not
  retain it historically. This line said "`draw_no_bet`'s positive number
  rests on thirteen bets" until 2026-09-29 — the best-price-across-books
  harvest, superseded. The measurement recommended enabling nothing; Cooper reviewed
  that evidence and enabled all eight markets anyway on 2026-08-21. Both the
  evidence and the decision stand on the record — say so plainly when asked
  what the card's picks rest on: `docs/every_market_measured.md`.
- **No market in this system has a demonstrated edge.** 1X2 measures +5.3% over
  500 bets (95% interval −3.4% to +14.1%); BTTS measures +0.66% over 31 bets
  (−34.2% to +34.7%), and every bought market together is −0.35% over 273
  (−14.7% to +15.6%). The BTTS figure here read +15.0% over 51 until
  2026-09-29 — the best-price-across-books harvest the repo had already ruled
  unusable. Quote the generated report, not a doc. Every interval includes
  zero. Separating a true +5% edge
  from zero would take about 1,537 bets — roughly twelve seasons at the rate
  this system bets. Say this plainly when asked whether it works:
  `docs/what_we_can_and_cannot_claim.md`.
- **The model has better ratings available, and the live card does not use
  them yet — on purpose.** Opponent-adjusted attack/defence, a 365-day
  half-life on match age, and ratings fitted on 70% Understat xG / 30% goals
  (`RatingConfig`, `src/epl_betting_lab/models/poisson_goals.py`) beat the old
  goals-ratio ratings on every threshold-free measure: 1X2 log loss 1.0014 →
  0.9835 against the market's 0.9654. The card still runs `CARD_RATINGS =
  RatingConfig.legacy()` because its bet rule was tuned to the old model and,
  under that rule, the new one bets draws and long-priced away sides for −74
  units. Do not switch the card's ratings without rebuilding the rule and
  passing a held-out-season test: `docs/no_edge_out_of_sample.md`.
- **1X2 is back on the card (2026-10-19), at the floor stake, on Cooper's
  direction and not on evidence.** It came off on 2026-08-28: with rules chosen
  on 2021/22–2024/25 and read on 2025/26–2026/27, every configuration of both
  models loses, and training-season CLV is negative in every cell; the
  historical +34 units was the calibration filter removing 272 of 774 raw bets
  on the same pass (`docs/no_edge_out_of_sample.md`). Cooper: "I want props and
  every other market we have looked into included in the model's card and on
  the website." `CARD_DISABLED_MARKETS` is empty and
  `thursday_best_bets.FLOOR_ONLY_MARKETS` holds 1X2 at 0.1u whatever its
  ranking score, so "every bet is 0.1 units" stays true. Say plainly that 1X2
  lost out of sample when asked what its picks rest on.
- **Player props are allowlisted (2026-10-19, PR #365, receipt
  `odds_api-20261019T064821+0000-5e5248a72a82`).** The props card, the card
  section and the board's Props tab (`web/build_board_json.props_block`, the
  shared `sports.js` EPL props adapter) all run from `player_props_card.json`;
  the live fetch buys only the selected round's fixtures that have not kicked
  off (`player_props_staging.slate_events`), about 4 credits per fixture per
  run. No edge is demonstrated. The public record grades every published prop
  (`web/settle_results.grade_prop`, first published price, 2026-10-19): shots,
  shots on target, goals, assists, booked, sent off and saves from ESPN's match
  summary, tackles from the FPL logs carried in `matchday-state`. A player the
  feed does not name stays ungraded, never void.
- **A player FPL says will probably not play is not priced (2026-10-26).** The
  props refresh reads FPL's bootstrap on every run (keyless) into
  `fpl_availability.csv`; a chance of playing the next round of 50% or less,
  or status injured/suspended/unavailable, withholds all that player's props,
  and the props card names them with FPL's news line. A 75% knock keeps his
  normal rate. The frozen Platt correction is NOT refitted: one graded week of
  live props cannot move a fit made on two months, and refitting on it would
  be fitting noise.
- **Cards, tackles and alternate goalkeeper saves are allowlisted
  (2026-10-19, Cooper: "dont forget about tackles/cards/goalie saves", "find
  goalie saves figure it out"; PR #372, receipt
  `odds_api-20261019T135739+0000-06088e72a437`).** `player_goalie_saves`
  (the plain line) stays held: no bettable book staged it. Guessed keys (`player_tackles`,
  `player_goalkeeper_saves`) returned nothing or 422; the provider's own
  event-markets listing (`Provider Market Discovery` -> `list_event_markets`)
  found `player_to_receive_card` / `_red_card` (Bovada, DraftKings),
  `player_tackles_alternate` (BetMGM, Caesars, DraftKings) and
  `player_goalie_saves` / `_alternate` (DraftKings, Fanatics). Bovada's own
  tackles are not relayed. Cards are rated from the Understat logs' yellow
  and red cards (`add_card_columns`: booked, sent off); tackles and saves
  from Fantasy Premier League's per-match Opta numbers
  (`providers/fpl_players`, keyless, fetched only once one is approved),
  last season's totals as extra evidence. Uncorrected (the shipped Platt
  correction is applied to the four volume markets; it was fitted on the
  outcomes the bought prices held, shots on target and the anytime scorer,
  which is also all the held-out backtest ever measured: this line said
  "fitted on the four volume markets" until 2026-10-27), and one stake per
  player per stat however many rungs clear the bar. Never measured against
  real prices: no demonstrated edge. Before writing "the provider does not
  offer X", run the event-markets listing; it is the `total_2_5` lesson a
  third time.
- **Team totals are allowlisted (2026-10-19, Cooper: "yes build team totals";
  PR #371, receipt `odds_api-20261019T131401+0000-968716f836e0`).** Six markets, one team at one half line
  each (`team_total_home_0_5` ... `team_total_away_2_5`,
  `strategies/team_totals.py`), priced off each side's Poisson marginal on
  `TOTALS_RATINGS`, settled on that team's goals. They were left out once
  because a book posts a different featured line per team; the alternate
  ladder (`alternate_team_totals`) carries 0.5/1.5/2.5 for both teams at
  BetMGM, BetRivers, Bovada, DraftKings and FanDuel (one-fixture probe,
  2026-10-19) - the `total_2_5` lesson again. The per-event request asks for
  the ladder because the policy approves team-total markets
  (`approved_team_total_markets`), at one credit per event per region per
  run, about 300 a week. Never measured against real prices: no
  demonstrated edge.
- **The card's ranking takes no reliability nudge from the backtest.**
  `_market_reliability_from_backtest` returns `{}`. It used to scale each
  market's in-sample ROI into a ±12 band, which handed `total_2_5` the maximum
  +12 from FIVE bets at +40.8% and `1x2` a bonus from the +34.41u that
  `docs/no_edge_out_of_sample.md` repudiates — while the markets that actually
  carry the card (corners 23 of the first 42 best bets, draw_no_bet and
  double_chance another 12) appeared in that file not at all. The mechanism and
  `MINIMUM_BETS_FOR_MARKET_RELIABILITY` remain for the day a forward record can
  fill it; at 33 settled selections it cannot.
- **The 2.5 line runs on `TOTALS_RATINGS` under the market-anchored rule
  (`evaluate_total_25_anchored`, weight 0.5, lift 0.03), capped at tier C.**
  Note the second gate: the card zeroes any row whose edge against the posted
  price is not positive, so the live rule is tighter than lift alone. That was
  an accident, and it is now the measured rule too — `score_rule` applies the
  price gate by default. Held out at the live setting: 95 bets, ROI +7.5%, CLV
  **−0.138 points**. Positive profit and negative closing-line value on 95 bets
  is not an edge, it is too small a sample for either proxy to speak.
  Held out by season it sits at zero CLV — no edge shown, none ruled out — so
  the stake stays at 0.1u until the forward CLV record says otherwise. The
  parameters were fixed before the test seasons were read; do not re-tune
  them on the test seasons. The matchday workflow fetches Understat xG each
  run (soft: a match without xG is rated on goals).
- **Closing odds and CLV are real now.** `AvgCH/AvgCD/AvgCA/AvgC>2.5/AvgC<2.5`
  are kept from Football-Data and reach every backtested bet; before
  2026-08-28 they were dropped at build time and every CLV figure was blank.
  `scripts/run_out_of_sample.py` regenerates the season-split tables.
- **Calibration is a precondition, not a goal.** It can rule a model out; it
  cannot rule one in. Never ship a model change on calibration evidence alone
  where a price-based backtest is available — Football-Data ships historical
  odds for 1X2 and the 2.5 line, so for those it always is. A change that
  improved calibration on every market cost about 140 units in the backtest:
  `docs/why_better_calibration_lost_money.md`.
- **BTTS's nine-point bias is measured out (2026-09-02), by the ratings rather
  than by a patch.** It runs on `BTTS_RATINGS` — the same opponent-adjusted,
  365-day, xG-blended configuration as the 2.5 line. Walk-forward over 1,540
  matches the overall gap goes +4.2 → −0.7 points and Brier and log loss
  improve with it, which is what separates this from the shrinkage that cost
  140 units: that improved calibration by saying less. It also bets fewer, not
  more. `docs/the_btts_bias_was_a_ratings_problem.md`,
  `scripts/run_btts_calibration.py`.
- **BTTS *can* be profit-backtested, and the claim that it never could was
  false (2026-09-02).** The provider serves historical `btts` — along with
  `draw_no_bet`, `double_chance` and `alternate_totals_corners` — at BetMGM,
  BetRivers, Bovada, DraftKings and FanDuel, all bettable books, verified by
  dispatching `Provider Capability Probe`. The tool to buy them has been in
  this repo the whole time, is *named after BTTS*, and had bought corners and
  player props and never one BTTS price. It could not: what counted as
  "already bought" was a fixture with no market in the key, so a BTTS harvest
  over the window already bought for corners skipped all 150 fixtures, spent
  nothing, and printed a green "already hold 150 fixtures". Fixed in
  `providers/historical_btts.holding_key`, with a misses ledger so a
  fixture/market pair that genuinely has no price is not re-bought forever.
  This is the same shape as every other fault found here: **a run that reports
  fine while nothing lands**. Before writing "no source this project can reach
  has X", dispatch the probe and read the answer.
- **BTTS does not produce most of the picks.** That was carried here for weeks
  and is false: from the `card-feed` branch, BTTS is 4 of the first 42 best
  bets and corners are 23. Check the feed, not `data/outputs/`, before making
  a claim about what the card stakes — the working tree holds stale runs.
- **Player props are built, measured, and calibration-corrected — not
  enabled.** The provider prices eight prop markets live and retains them
  historically (probed 2026-08-22). The pipeline has a player-data source
  (Understat match logs), a per-player Poisson model, a fitted Platt
  correction, a live staging fetch into its own file
  (`data/staging/player_props_staging.csv`, invisible to the card), and a
  walk-forward measurement with an honest split
  (`data/outputs/player_props_backtest.md`). Held out entirely, April–May
  2026 replicated the raw model's overconfidence (63.7% predicted, 52.7%
  happened) and the correction — fitted only on February–March — straightened
  every volume bucket (24.3 predicted vs 24.5 happened; 34.4 vs 34.9). The
  corrected model clears an 8% edge bar four times in two months: it almost
  never disagrees with the one-sided market prices by that much, no edge is
  demonstrated, and none can be at this sample size. The card and board
  integration is built (see the props bullet above); the reviewed policy
  approval is what is left, and the measurement above is what it weighs.
- **The card's fixture window moves with the calendar.** It is the round still
  to be played, derived in `src/epl_betting_lab/selected_slate.py` from the
  fixtures in hand, not a pair of dates written down. It used to be hardcoded
  to the opening round (2026-08-21 through 2026-08-24), which was correct for
  one week: after that every provider price fell outside it, every market read
  `unavailable`, and every card came back **Blocked** while the fetch, the
  mapping and the completeness checks all passed. A green run with no card is
  the signature of that class of fault — check the selected window in
  `data/outputs/automated_card_input.md` first.
- **A finished fixture reaches the model the day it is played (2026-10-19,
  Cooper: "make sure the model is learning from each fixture").** Football-Data
  publishes a round days after it is played; until then the ratings learnt
  nothing from it and every pick on it read "played, waiting on results data"
  (12:42 UTC on 2026-10-19: 60 of the season's matches on file, 69 finals at
  ESPN). `scripts/supplement_results_from_espn.py` runs after `fetch_data.py`
  and adds ESPN finals (score, corners, shots, fouls; `result_source = espn`)
  for fixtures Football-Data does not hold; Football-Data's row replaces each
  on the next run after it is published. No odds and no card counts come from
  ESPN, so card-count picks still wait for Football-Data. Football-Data
  fetches now retry a timeout, a dropped connection or a 5xx three times.
  ESPN writes "0" for every statistic of a final it holds none for (83 of
  2022/23's EPL finals); all-zero statistics are read as blank, never as a
  0-corner match that would settle every corner under (2026-10-26).
- **This season's European results reach the European ratings (2026-10-26).**
  The European pool's ties came from openfootball over a typed season list that
  stopped at 2025-26; openfootball has no 2025-26 Europa or Conference League
  and nothing of 2026-27, so the ratings behind the Champions League picks had
  learnt nothing from this season's 144 European matches or last season's 342
  Europa and Conference League ones. `european_results.SEASONS` now runs to
  `CURRENT_SEASON`, and ESPN's keyless scoreboard fills any season and
  competition openfootball does not publish (`espn_season_ties`, names through
  `european_clubs.ESPN_CLUB_NAMES`). The run log names every club whose ties
  the pool could not rate (`EuropeanPool.unrated_clubs`); a Football-Data
  spelling written wrong in that map shows up there. The bridge figures quoted
  on the card were measured before this and are regenerated by
  `scripts/european_ratings_report.py`.
- **The cup and European picks are graded (2026-10-26).** Every Beyond the
  Premier League selection is settled against ESPN finals (score and corners)
  by the card's own rules through `build_scoreboard`, on a record of its own:
  `reports/beyond_record.py`, `data/outputs/beyond_record.md`. A tie that went
  to extra time is ungradeable (markets settle on ninety minutes; the EFL Cup's
  straight-to-penalties shootouts are fine). The Premier League record's line
  about the section quotes that record instead of "nothing settles them".
- **A round the fixtures feed has not listed yet no longer blocks the card
  (2026-11-27).** Football-Data listed only the weekend (27-29 Nov, ten
  fixtures) while the provider priced the midweek round too; the selected
  window joins rounds two days apart, so five midweek prices hit
  `fixture_not_found` and blocked the whole Premier League card.
  `current_odds_validation.split_off_the_slate` now sets aside a priced
  pairing of two clubs the slate DOES list on a fixture it does not, and the
  card (`fixtures_not_on_slate`) and its comment name them; they return when
  the feed lists them. A club the slate does not know (a mapping fault) and a
  card input with nothing on the slate (a stale slate) still block. A club is
  known if the slate OR the historical results name it: on 2026-11-28 the
  Friday match had kicked off, the slate held eighteen clubs, and a midweek
  fixture of one of the other two blocked the card again (fixed the same day).
  `tests/test_a_round_the_slate_does_not_list_yet_does_not_block_the_card.py`.
- `data/manual/upcoming_fixtures.csv` is **fetched, not typed**. Every run
  refreshes it from Football-Data's public fixtures feed
  (`scripts/refresh_upcoming_fixtures.py`), so the slate advances on its own.
  Deliberately not sourced from the odds provider: this file is the denominator
  the shadow verifier uses to ask whether the provider covered the slate, and a
  provider checked against itself always passes. A failed fetch leaves the
  previous slate in place and marks the run degraded rather than emptying it.
  An *empty* feed is different: Football-Data lists only the coming round and
  goes empty around an international break, which is a quiet week, not a
  fault — the script then takes the provider's staged fixtures (noted as such
  in the file) so the card is not blocked against a stale committed slate,
  and the workflow runs it a second time after the price fetch because that
  staging does not exist on a fresh runner before it. That blocked the card on
  2026-09-01 with 160 `fixture_not_found` rows.
- **All four derived markets are now profit-backtested against real offered
  prices, and none of them shows an edge (2026-09-02).** A full 2025/26 season
  bought from the provider at T-3h, filtered to books Cooper can actually bet,
  run through the card's own `evaluate_*` rules walk-forward:
  `data/outputs/derived_market_backtest.md`,
  `scripts/run_derived_market_backtest.py`. **273 bets, ROI -0.35%, 95%
  interval -14.7% to +15.6%.** Per market: `draw_no_bet` +8.2% over 68 (18 of
  them pushes), `corners_total_9_5` +7.6% over 74, `btts` +0.7% over 31,
  `double_chance` -6.5% over 52, `corners_total_10_5` -18.8% over 48. Every
  interval includes zero.
  - The count is capped at the card's real limit of
    `MAX_BEST_BETS_DEFAULT` = 8 per round. Counting every BETTABLE row
    measured a population the card would never have bet - a median of ten a
    week, a maximum of twenty-four, over the cap in 24 weeks of 36. Even 273
    is an upper bound, because `total_2_5` competes for the same slots and is
    not in this backtest.
  - The half-season read +1.8% and the full season reads -1.51%. That is what
    213 bets buys you, and it is the reason to quote the interval and never
    the point.
  - Two numbers here were wrong for a few hours on 2026-09-02 and an
    adversarial review caught both. The runner passed `load_matches()`, and
    `PoissonGoalsModel` silently serves pure goals when `home_xg` is absent,
    so BTTS was measured on a model the card does not bet and read -1.5%
    instead of -10.6%; `build_backtest` now refuses a frame without xG rather
    than degrading quietly. And drawn draw-no-bets were dropped instead of
    counted as pushes, removing 33 of 115 bets from the denominator and
    reporting +7.1% for a rule that returned +5.1%. **A push is a bet.**
  - Two corner lines of the same market with the same model disagree by 17
    points of ROI. Treat that as the noise floor of a 370-bet sample, not as a
    reason to bet 9.5 and fade 10.5.
  - There is **no CLV here**: one snapshot per fixture means no close to
    compare against. Profit is the weaker instrument. `live_clv_report.md` is
    still where a market earns a bigger stake.
- **The corner markets are measured, and they are well calibrated.** Walk-forward
  gaps of -0.0, 0.0 and 0.0 points overall (`scripts/run_count_calibration.py`,
  `data/outputs/count_calibration.md`), which matters because corners are 23 of
  the first 42 best bets and their whole prior validation was synthetic unit
  tests plus six `@needs_dataset` checks that never ran in CI (since replaced
  by checks on a generated league that run everywhere). Good calibration
  is a precondition and cannot license a stake; a bad number there would be a
  reason to stake less, never a licence to fit the model until it moves.
  **Calibrated is not informative (2026-10-26):** held out on 2025/26-2026/27
  (460 ESPN matches), the corner model's log loss at 9.5 is 0.6908 against
  0.6916 for one league-wide rate for every match, and no variant tried
  (recency half-life, opponent adjustment, a shots blend) moved it by more
  than 0.003. Team corner rates barely beat the league average, so a corner
  pick's "edge" is mostly the price disagreeing with an average. Nothing was
  shipped: none beat the current model by more than noise.
- **Market review, 2026-11-21 (Cooper: "reevaluate any markets where we are
  losing money/bets and see how we can improve"): nothing passed, nothing
  changed on the card.** `scripts/run_market_review.py`, run by the
  dispatch-only **Market Review** workflow (restores `matchday-state`, reads
  the private odds-history, buys nothing), writes `market_review.md`. Live,
  180 settled picks: the losses sit in corner overs (9.5 over 8-13, 10.5 over
  7-13), the +200 to +500 band (4-23-3 against about 7 wins priced in), 1X2
  and draw-no-bet; the whole record is roughly the vig and inside noise.
  Three fixes were declared before reading and judged by one rule (no worse
  than the card on the bought 2025/26 derived prices AND on 1X2 in both the
  rule and held-out seasons, no CLV given up): a +200 cap, the 2.5 line's
  market anchor on the result markets, and a home/draw/away re-weighting of
  the old ratings (weights 1.000 / 1.007 / 0.841, fitted on 2021/22-2024/25).
  Every one failed on at least one set: the re-weighting improved log loss
  (held out 1.0526 -> 1.0439, market 1.0146) and the derived and held-out
  1X2 returns, but returned -13.2% over 348 rule-season bets against the
  card's +2.8%. The robust finding stands for the next model work: the old
  ratings price home sides about 2.4 points and draws about 1.3 under the
  de-vigged market, which is right, and away sides about 1 over, which
  pushes the card toward away sides and long prices. Cutting a market or
  capping prices is Cooper's call and was put to him; he left it to Claude
  ("do whatever is best and will lead to more profits"), and the card was
  kept as it is because no cut passed. **The tilt is not promoted clubs**
  (only 9 of 1,620 walk-forward matches had an unrated side; a
  relegation-level prior for them changed nothing and read worse held out)
  and not the early season: it is the same in August-October and
  November-May (home 0.423 against 0.442 market, away 0.354 against 0.322).
  It is a uniform home-advantage shortfall in the legacy ratings, and the
  one fix for it, the re-weighting above, lost on the rule seasons. A more
  accurate model is not a more profitable card here: the card bets where
  the model disagrees with the price, and that disagreement is mostly the
  model's own error.
- **Rest and fixture congestion were tested and add nothing (2026-10-26).**
  Days since each club's previous match in any competition (EPL, Champions,
  Europa and Conference League, EFL Cup, FA Cup; ESPN scoreboards), bucketed
  3 or fewer / 4-5 / 6+, as goal multipliers fitted on 2019/20-2024/25: 1X2
  log loss on 2025/26-2026/27 (440 matches) 1.0322 without, 1.0323 with. The
  tuning-season effects ran the wrong way for fatigue (a home side on short
  rest conceded 6% fewer than expected) and did not hold. Not shipped.
- **2026-12-31: the card learns from every opinion it prints (Cooper: "make
  sure the model is learning from itself after each matchweek and
  self-improving").** The ratings, form, home edge, absences and referee
  factor already refit every run from every final. What had stopped: live CLV
  scored only STAKED picks, and the anchored 3.5% bar had staked almost
  nothing since 12-07 (195 captured picks on 12-31, 193 on 12-15); a market
  the CLV gate set aside became leans nothing scored, so it could never come
  back (the gate's docstring said they were scored; they were not); and the
  weight on the model in the blend was a constant half. Now
  `reports/model_learning.py` (refresh step `model_learning`, after
  `live_clv`, before the card) scores every best bet and lean at its first
  printed price against the last consensus before kick-off
  (`model_learning_opinions.csv`), and re-measures each market's weight:
  the least-squares share of the model's logit disagreement with the books'
  fair price that the close confirmed, shrunk toward 0.5 as 50 opinions
  (`PRIOR_PICKS`), set from 20 (`MIN_OPINIONS`), held in [0.1, 0.75]. The
  card blends at that weight (`_apply_anchor(weights=)`, column
  `anchor_weight` on every row; the 2.5 line and corner totals are re-read
  from their own half blend), the Lineup Check recovers the model at the
  row's weight, and the gate reads staked picks plus the picks it set aside
  (anchor now runs before the gate, so "Set aside:" names only picks that
  cleared the bar). The floor is above zero so the model stays recoverable
  from a published blend. Selection biases the share low, the safe side. A
  weight above 0.5 cannot promote a lean; it only spares a best bet a
  demotion. The card's closing-line section adds a "What the model learnt"
  line; `model_learning.md` is in `matchday-reports` and printed by Market
  Review (`scripts/run_model_learning.py`, buys nothing). Constants fixed
  before any learnt weight was read. Not changed: `CARD_RATINGS`, the 3.5%
  bar, stakes, markets, the frozen props correction. No demonstrated edge.
  `tests/test_the_model_learns_from_each_round.py`.
- **2026-12-19 (72-hour upgrade): nothing on the card changed, because
  nothing measured passed.** Every run since 12-16 was green, the 12-13
  snapshot race fix held (two Closing Snapshots published), and the card
  staked nothing new: the 12-18 card held no best bet and no lean, and its
  one best-bet row (Man City v Hull under 2.5 at +198, +6.3% on the anchored
  rule) ranked below the C tier on the under-2.5 caution, so 0u (it was
  0.6u at +210 on 12-16, when its edge was +7.6%). No prop has cleared the
  3.5% bar since 12-13. Record: 247 settled, +0.49u (+0.2%) on 251.74u, one
  pending; Beyond 130 settled, -4.87u; team CLV -1.31 points over 193 picks
  (95% -1.76 to -0.86), behind the close. Two pages were wrong and are
  fixed: the Methods page's "bet down to" entry said a player prop needs 8
  points (it is `PROPS_EDGE_THRESHOLD`, 3.5 on the blend, since 12-13), and
  the hub's About page (cooperross399.github.io) said the EPL card picks
  only the 2.5 line, BTTS and draw no bet and "never" the match result. No
  bar, stake or market moved; no demonstrated edge.
  `tests/test_the_methods_page_states_the_props_bar_the_card_uses.py`.
- **2026-12-17: the site grades the team pick the card held at kick-off
  (Cooper, on a decision card: "Grade the kick-off card, restate past").** The
  record graded only the board frozen the first time a round's date was
  built, up to weeks before kick-off, while the card is rebuilt three times a
  day. Checked against the card feed: of 54 graded team picks, 33 were not on
  the card at kick-off (-4.97u) and 21 were (+0.79u); all 8 graded on 12-14
  December had been dropped on 7 December by the anchored 3.5% bar.
  `web/kickoff_picks.py` runs in Publish Board after `site_history.py` and
  before settlement: for each played fixture the last archived card that
  generated before kick-off (and whose window holds the fixture) decides the
  pick, at the price on the first card of the unbroken run that named it; a
  frozen pick that stood is untouched, a replaced one is kept as `firstPick`,
  and a decided game carries `pickBasis` and is never decided again. No card
  on file before kick-off: the frozen pick stands (`pickBasis: "first
  board"`). `GRADING = 4` restates every kept night. Props and the Due List
  keep the first-published rule. This supersedes "first publication wins"
  for team picks on the site only; the card-feed record (`card_scoreboard`)
  still scores every selection any card named, at its first price. No model,
  bar, stake or market moved; no demonstrated edge.
  `tests/test_the_site_grades_the_pick_the_card_held_at_kickoff.py`.
- **2026-12-16 (72-hour upgrade): a Closing Snapshot that loses the race to
  Matchday Refresh still publishes.** On 2026-12-13 a Matchday Refresh
  (19:22-19:31 UTC) pushed to the private feed between the 19:30 Closing
  Snapshot's restore and its publish; the snapshot's copy was 2 lines short
  of the new tip (1,025,172 against 1,025,174), the shrink guard refused, and
  that slot's 3,290 near-kickoff prices never reached the feed (the only
  failed snapshot of 95 since the token was fixed). The publish step now
  merges its copy onto the tip it parents on (`price_feed_branch.py merge`:
  every tip line kept, this run's new rows added) before the guard, which
  still runs and still refuses a shrink. Also: the card's closing-line
  section always carries a "Player props" line; with no staked prop on file
  it said nothing, which read as a step that never ran (from 12-13 no prop
  cleared the anchored 3.5% props bar; the props feed held 17,693 prices by
  12-16). Record at the time: 247 settled, +0.49u (+0.2%) on 251.74u; team
  CLV -1.31 points over 193 picks (95% -1.76 to -0.86), behind the close.
  No bar, stake or market moved; no demonstrated edge.
  `tests/test_a_feed_writer_race_loses_no_snapshot.py`.
- **2026-12-13: props answer to the books, and the Due List stakes only
  where the props model agrees (Cooper: "evaluate the profitability of our
  props and due lists and find a way for those to make money").** Graded on
  the site 2026-11-21 to 12-12: props 11-41, -9.92u on 35.8u (-27.7%), all
  Overs and Yeses, 35 of 52 at +200 or longer, 11 wins where the prices
  implied 14.4; Due List 1-19, -4.66u on 7u. Replayed on the bought shots on
  target and anytime prices (`reports/props_review.py`, run first by the
  Market Review workflow, `data/outputs/props_review.md`): those one-sided
  prices implied 1.70 (anytime) and 1.76 (shots on target) times the hits
  that happened, and the card's old rule (8 points on the model alone, best
  price) went 2 of 12 held out, -3.2u. So: every prop is now blended halfway
  in logit space with the books' fair probability (`models/prop_anchor.py`:
  two-sided de-vig where a book pairs the line, else the books' mean implied
  over `ONE_SIDED_OVERROUND` = 1.70) and must clear `PROPS_EDGE_THRESHOLD` =
  3.5% on that blend; held out, that bar bets nothing in two months, which is
  the honest answer at a 40% margin. A whole-number line ("1+", Over@1.0) is
  N or more: the backtest settled it as N+1 until today, and the card no
  longer prices one. The record grades one prop per player per match, the
  first published (`site_history.merge_late`, `settle_results.published_props`,
  `GRADING = 3` restates history): re-chosen props had put 52 stakes on 42
  player-matches. A Due List entry carries units only when the props card
  cleared its bar on that player in that market (`cleared` on the props
  card, `scripts/build_due_list.py cleared_ids`); others are graded for the
  hit rate only. No demonstrated edge anywhere.
  `tests/test_props_answer_to_the_books.py`,
  `tests/test_one_prop_per_player_on_the_record.py`,
  `tests/test_the_due_list_is_staked_only_where_the_props_model_agrees.py`.
- **2026-12-13 (72-hour upgrade): the staked props have a closing-line
  record.** On every card from 2026-12-07 to 12-13 no team market cleared
  the anchored 3.5% bar (0 best bets; the 12-13 card's best lean was +3.0%
  on the blend), so the props were the only Premier League picks staked, and
  the only staked picks with no CLV at all: the props refresh threw its
  prices away each run and the props card was overwritten. Matchday
  Refresh's "Record the props prices and their closing line" step
  (`scripts/record_props_prices.py`, `reports/props_clv.py`) now keeps
  every staged prop price in `price_feed_props/` on the PRIVATE feed only
  (merged with the branch's rows, never replacing them; never uploaded),
  archives each props card in `matchday-state`
  (`archive/props_cards/<day>/<time>/`), and scores each staked prop at its
  first published price against the last price before kick-off: the same
  book's later price (the headline, judged by the team markets' rule at 50
  picks), the best across books, and the de-vigged two-sided consensus where
  a book posts both sides. The close is the last Matchday Refresh, not a
  near-kickoff snapshot (the Closing Snapshot buys no props), so the report
  states the lead. The card's closing-line section adds one "Player props"
  line. Starts empty: props before this run were never kept. Team record at
  the time: 241 settled, +4.49u (+1.8%) on 245.65u; team CLV -1.21 points
  over 187 picks (95% -1.66 to -0.76), behind the close. No bar, stake or
  market moved; no demonstrated edge.
  `tests/test_props_have_a_closing_line_record.py`.
- **2026-12-10: every EPL prop on the site shows its "bet down to" (Cooper,
  "okay fix it", on the shared-page item the upgrade summaries kept listing
  as his).** board.json carried `betDownTo` on prop rows since 2026-11-01,
  but the shared props adapter (`lib/sports.js` `nhlProps`) built the price
  line from price and book alone, so the Props tab never printed it. Fixed
  at publish in `web/smooth_pages.EPL_PATCHES`, like the 1u ladder, NOT in
  betting-lab-shared: the shared pages arrive from Claude Design byte for
  byte, and a hand edit there is overwritten by the next drop. With this
  the EPL site needs nothing from betting-lab-shared: team picks already
  print bet-down-to (shared `pick` line) and the ladder is patched, so the
  "shared re-pin owed" lines above are closed for this site. A drop that
  changes a patched line fails the publish loudly (`smooth_pages.patch`).
  `tests/test_epl_props_show_bet_down_to.py`.
- **2026-12-10 (72-hour upgrade): a lean shows the edge the card judged it
  on.** The 12-07 anchor turned a best bet under 3.5% on the blend into a
  lean but left its `calibrated_edge` and `calibrated_model_prob` the
  model's own, and leans that were leans from the start were never anchored
  at all. The 2026-12-09 card held no best bet and 43 unstaked leans printed
  at the model's edges (Man City v Chelsea `btts` no at "+6.2%", a pick the
  blend put under the bar), and the board, which picks each fixture's top
  lean by that edge and publishes `edgePct` and grades leans on the site,
  showed the same numbers. `_apply_anchor` now writes the blend onto every
  best bet and lean with a fair price (probability, edge at its own price,
  consensus, `market_prob_source`), reads a lean's bet-down-to at the lean
  bar, keeps the model's figure in the reason, and makes a lean the blend
  gives no edge at all a pass. No bar, stake or market moved; nothing here
  can add a stake. `tests/test_a_lean_shows_the_edge_the_card_judged.py`.
- **2026-12-07: the card answers to the close (Cooper: "do all 5").** The
  card read 2.63 points behind the de-vigged close over 184 picks; 1.46 of
  that was a measurement defect: double chance's three selections sum to two
  and the consensus divided by one, so 11 picks read -25.3 (fixed,
  `live_clv.SHARE_TOTAL`). Corrected: **-1.17 points (95% -1.61 to -0.73),
  best-price CLV +0.27.** Replayed on those picks
  (`reports/clv_review.py`, `scripts/run_clv_review.py`, run by Market
  Review, buys nothing; `data/outputs/clv_review.md`):
  1. **Betting earlier is worse**, -3.62 at the earliest captured price, so
     the card's timing did not move. Instead a market whose captured picks'
     whole 95% interval is below zero at 20+ picks is set aside (best bets
     become unstaked leans; `reports/clv_gate.py`, read off this run's
     `live_clv_bets.csv`); it lifts itself when the interval reaches zero.
  2. **Every market is anchored** (`models/anchor.py`): model and the
     bettable books' de-vigged consensus blended halfway in logit space, the
     2.5 line's constants. A market with no fair price is not staked. The
     2.5 line and corner totals are not blended twice. Anchored rows skip
     the trust weight (it measured the same disagreement).
  3. **The bar is `ANCHORED_MIN_EDGE` = 3.5% on the blend** against the
     posted price, for every market: the model must now disagree with fair
     by about twice as much. Kept picks: +0.42 (46 picks, -0.23 to +1.07) at
     3.5%, +0.33 (18) at 5%, -0.20 (124) at 2%. On Football-Data 1X2 and the
     bought derived prices no bar of 3.5%+ fires (those prices ARE the
     consensus), so there is no return evidence for the bar, and none of
     this is an edge.
  4. **The card shops the us2 books too** (Cooper chose it on a decision
     card the same day): Matchday Refresh and the Closing Snapshot fetch
     `us,us2` unless the repository variable `EPL_ODDS_REGIONS` says
     otherwise, and `books.US2_BOOKS` are on `BETTABLE_BOOKS`. Roughly
     doubles the price fetch's credits.
  5. **The Lineup Check reprices each team pick** against the Closing
     Snapshot's prices (posted after the team sheets; read from the private
     feed, no credits): the model is recovered from the published blend,
     re-blended with the fresh consensus and read against the best bettable
     price; under the bar it is named "do not bet" (`withdrawn_team_picks`).
     The record still grades the first published price.
  `tests/test_the_card_answers_to_the_close.py`.
- **2026-12-07 (72-hour upgrade): the card judges itself by the close, not
  only market by market.** The 2026-12-06 card held 184 picks with a closing
  consensus across fourteen markets and printed fourteen "N of 50 picks
  needed, not judged yet" lines: no market had 50 alone (`corners_1x2` the
  most, 31), so the one reading the record could already give, all markets
  pooled, was never computed. `live_clv.market_verdicts` now leads with an
  "all markets together" row judged by the same rule (whole 95% interval on
  one side of zero), and a market under 50 shows its running mean, labelled
  not judged. No model, bar, stake or market moved; a pooled reading behind
  the close is evidence for Cooper, not a cut.
  `tests/test_the_whole_card_is_judged_by_the_close.py`.
- **2026-12-04 (72-hour upgrade): a refused price-feed token turns the run
  red and says why.** From the 2026-12-01 20:07 UTC Matchday Refresh the
  private `epl-price-feed` repository refused `EPL_PRICE_FEED_TOKEN` (expired
  or revoked): no captured price has been saved since, live CLV reads 0 of 50
  in every market, and every run stayed green. The health step now runs
  `feed_health` (`scripts/price_feed_remote.sh`, one `git ls-remote`, never
  prints the token) and writes the refusal, or a missing token, into
  `run_degraded.txt`, so the run is marked degraded until Cooper replaces the
  secret (fine-grained, Contents read and write on that repository only).
  No model, bar, stake or market moved.
  `tests/test_a_refused_price_feed_token_degrades_the_run.py`. Cooper
  replaced the secret the same day.
  **Later the same day: midweek rounds get a closing price.** The Closing
  Snapshot fired only Friday, Saturday, Sunday and Monday (cut to five a week
  for the old 100,000 plan), so a Tuesday to Thursday round's picks had no
  observation nearer than that morning's Matchday Refresh and no live CLV.
  Three crons (`10 10 * * 2/3/4`) hold for an 18:10 UTC slot, twenty minutes
  before a 19:30 UK kick-off in summer time and eighty in winter; a 20:00 or
  20:15 kick-off reads the same firing. Eight runs a week at about 500
  requests: about 28,500 a month scheduled against 5,000,000
  (`request_budget.CLOSING_SNAPSHOTS_PER_WEEK = 8`).
  `tests/test_the_closing_snapshot_waits_for_its_slot.py`.
- **2026-12-01 (72-hour upgrade): the card's headline counts what it
  prints.** The 2026-11-30 card opened "Selections changed: 6 added, 3
  dropped" above a "What changed" naming one and one: `card_notification.
  decide` counted passes and zero-stake leans, which the list stopped naming
  on 2026-11-17. It now counts the list's own lines. The props footnote said
  props carry "the smallest stake the card uses", false since the 1u ladder
  (props run 0.4u to 1.5u); it now says they are on the same ladder. No
  model, bar, stake or market moved.
  `tests/test_the_card_headline_counts_what_the_card_shows.py`.
- **2026-11-24 (weekly upgrade): a Pages deploy that cannot see its own
  artifact is retried once.** Four Publish Board runs 2026-11-21..24 (of
  about 25) failed at "Deploy to GitHub Pages": `github-pages` was
  finalised, and under a second later `deploy-pages` listed the run's
  artifacts, found only `board-history` and stopped with "No artifacts named
  github-pages". Each left the public board a build behind until the next
  publish. The first deploy is now `continue-on-error`, and only because a
  second, unguarded deploy follows it after 30 seconds; the job still fails
  if both do. Nothing the site shows changed.
  `tests/test_a_pages_deploy_that_misses_its_artifact_is_retried.py`.
- **2026-11-17 (weekly upgrade): Understat has been down since 2026-11-02,
  and the card no longer depends on it.** Understat's league data has
  answered 200 with a non-JSON page on every run since 2 November, so the
  ratings ran on goals alone, every Matchday Refresh was marked degraded
  (red), and the props refresh died before buying a price: no props on the
  card and the Due List never re-priced for two weeks. Four fixes, no
  measurement, bar, stake or market moved, no edge claimed:
  1. **Player logs fall back to ESPN.** When Understat cannot be read,
     `run_props_card_refresh._player_logs_from_espn` rebuilds the props
     model's logs from ESPN's keyless match summaries
     (`espn_player_logs.fetch_understat_shaped_logs`): goals, assists,
     shots, shots on target, cards, first-goal minute, and minutes read off
     the substitution and red-card clocks. Both down: the refresh says so
     and carries on, never raises.
  2. **Team xG is filled from Fantasy Premier League's Opta xG.**
     `fetch_understat_xg.fetch_and_fill_team_xg` keeps every match already
     on file and fills the missing ones from the FPL per-appearance
     `expected_goals` (now kept in `fpl_match_logs.csv`), summed per team
     and scaled to Understat's level on the matches both hold (at least 20,
     else unscaled; ratio clipped 0.8-1.25). The step fails only when it
     filled nothing **and** something was missing: a run that finds every
     match FPL holds already on file (a week with no round) is fine. As
     first shipped it failed there too, so from 2026-11-17 13:44 UTC every
     run during the international break read "ratings used goals alone"
     while every played match had xG on file (fixed 2026-11-18). With FPL
     unreadable as well, a held table proves nothing and the step fails.
  3. **Props logs use the card's club names** (`player_props_card.
     canonical_clubs`): Understat spells Manchester United, Manchester City,
     Newcastle United, Nottingham Forest and Wolverhampton Wanderers in full,
     the staged prices do not, and no prop on those five clubs was ever
     priced.
  4. **"What changed" names only rows the card prints**
     (`card_notification.what_changed`): an unstaked lean or a pass moving
     no longer appears as Added/Dropped. The 2026-11-12 card named picks in
     no table.
  `tests/test_the_props_and_xg_survive_understat.py`,
  `tests/test_what_changed_names_only_what_the_card_shows.py`.
- **Five changes on 2026-10-26 (Cooper: "What else ... to make the model more
  current and good", then "Yes do all 5").**
  1. The better ratings were re-tested held out (2025/26-2026/27) and still
     lose on 1X2 in every cell (-5.5% to -16% ROI, training CLV negative), so
     `CARD_RATINGS` stays legacy. Nothing switched.
  2. Corner totals run under the 2.5 line's market-anchored rule
     (`count_markets.ANCHORED_EVENTS`, weight 0.5, lift 0.03, constants not
     re-tuned): on the bought 2025/26 corner prices the blend was the most
     accurate probability (log loss 0.6819 vs market 0.6826, model 0.6840)
     and bet 181 times at +6.6% against the old rule's 178 at +5.4%, both
     intervals wide. Not evidence of edge.
  3. A **Lineup Check** runs after each Closing Snapshot
     (`.github/workflows/lineup-check.yml`, `reports/lineup_check.py`, ESPN
     only, no credits, no push): a prop on a player not in the eleven is
     withdrawn from the board, a team pick on a side with 4+ changes is named.
     It also runs on its own clock (every two hours 06:00-18:00 UTC, Cooper:
     "Do 2 and 3"), each run waiting for the next pick's kick-off, so midweek
     rounds are covered. A run with nothing due uploads nothing; the board
     reads every recent check, not only the newest.
  4. `live_clv_report.md` and the card judge each market by consensus CLV
     once it has 50 captured picks: behind the close (cut candidate), ahead
     (may earn more than 0.1u) or no signal. Cutting or raising stays
     Cooper's call.
  5. Booked and sent-off props are scaled by the appointed referee's card
     factor (`models/referee.py`, K=20; appointments from the Premier
     League's keyless feed, `data/referee_appointments.py`). Held out on 450
     matches it improved every bookings forecast (o4.5 log loss 0.6641 ->
     0.6557). No appointment, no adjustment. Football-Data's `Referee`
     column is kept in the processed results for it.
- **The match context is on the card, and the site has every page the NHL
  site has (2026-10-26, Cooper: "transform the EPL and CBB sections of the
  website like we have for the NHL portion ... Both models should be evolved
  in a way that the NHL one was"; the scope here is EPL).** What the model
  gained, each a multiplier on the two expected-goal figures and nothing else
  (`models/match_context.py`), so every market priced off the score matrix
  moves together: each club's own **home edge** against the league's (its
  last 76 league matches, shrunk at 40 home matches, clamped 0.9-1.1); its
  **last five** against its own level over the fit window (venue-normalised,
  shrunk at 15 games so five keep a quarter of the move, clamped 0.9-1.1);
  and **who is missing** (the fantasy game's injury and suspension list,
  `scripts/fetch_fpl_availability.py`, written to
  `data/processed/fpl_availability.csv` by Matchday Refresh's "Fetch who is
  missing" step and carried in `matchday-state`), weighted by each regular's
  share of his club's expected goal involvement (attackers) or minutes
  (defenders and goalkeepers): half the missing share comes off the attack,
  floored at 0.85, and half the defensive share goes onto what the club
  concedes, capped at 1.15. `run_thursday_best_bets_report(match_context=True)`
  builds one context from the xG matches and the list and hands it to both
  fits (`PoissonGoalsModel.project_fixtures(fixtures, context=...)`, which
  also records `home_context`/`away_context` on each row); `match_context=False`
  prices on the ratings alone, as every committed measurement was made.
  Constants are this lab's choice, made before any price was read, and the
  walk-forwards do not apply the context, so every committed measurement
  stands; whether it helps is a backtest away. (Rest and fixture congestion
  were tested the same day and are deliberately not in it, above.) The
  public board prices the same context (`web/build_board_json.Projector`,
  `games[].factors` priced one layer at a time ending at the board's own
  number, `games[].ratings`, and `ratings.json` from the same fit).
  **Site:** five pages beside the shared four, EPL-themed, in `web/`:
  `Game.dc.html` (one match: the call in plain words, the three-way bar, the
  main reasons, the step table, head to head, who is missing, the odds with
  the pick tagged, the result once settled, `?id=`/`?date=`),
  `Record.dc.html` (calibration of the published favourite by bucket, over
  2.5 and both teams to score the same way, Brier against the frozen no-vig
  market, whether the 1X2 line moved toward our picks, the Due List as a hit
  rate and never a stake), `Tracker.dc.html` ("All results": every graded
  best bet at the card's stake, by group, market, prop type, club, player,
  price band and month, with units and return), `Methods.dc.html` (club
  ratings table, who is missing, twelve entries in the card's order, a
  changelog) and `Season.dc.html` (the table and a 5,000-run projection of
  the remaining fixtures on the board's own goal expectations). Their feeds:
  `web/settle_results.py` keeps `graded` and `bets` on every settled night
  (`night_record`, `graded_entry`, `bet_rows`) and writes
  `history/graded/<day>.json`; `web/build_site_pages.py` writes record.json,
  tracker.json and season.json after settlement; Publish Board runs it in
  "Build the board" and writes `dist/site.json` as
  `{"sport":"epl","pages":[...]}` so the shared tab strip can list the pages
  (the shared pages read `pages` from betting-lab-shared v5 onward; until the
  lock moves, the new pages link each other directly). No page names a
  reference site, and every one states that no market shows a demonstrated
  edge. `tests/test_the_epl_site_has_every_page_the_nhl_site_has.py`.
- **2026-10-26, later: an adversarial review of that change found defects in
  the model's inputs and the pages, fixed forward in one PR
  (`tests/test_the_review_findings_stay_fixed.py`).** In the model's inputs:
  the fantasy game spells Manchester United "Man Utd", which no alias
  mapped, so United's injury list keyed a club no fixture asks for and every
  United fixture was priced at full strength while every other club was
  adjusted (`team_names.PROVIDER_TEAM_ALIASES`; a test now runs every
  current club's fantasy spelling through the mapper). The availability
  list had no age: the fetch is soft and the file is carried from run to
  run, so a list fetched a week ago priced the card as today's. Every row
  now carries `retrieved_at`, `match_context.read_availability` refuses a
  list older than `AVAILABILITY_MAX_AGE_HOURS` (48) or without a stamp, and
  returns the reason (`availability_note`), which the card's context and the
  board's notes carry; the card's own markdown does not yet print it (an
  owner item). The list is read for the round the fixtures belong to: after
  a gameweek's deadline FPL's "next round" is the following week's, so the
  fetch records `round_in_progress` (the current gameweek has passed its
  deadline and is not finished) and `chance_this_round`, and the context
  reads this round's chance when so. An attacker's weight is his expected
  goal involvement floored at `ATTACK_WEIGHT_FLOOR` (0.05), never his
  fantasy points: the points fallback let a regular with 0.00 involvement
  outweigh the striker five to one. Not changed, an owner's call: a long-term
  absentee is removed twice, by the ratings that no longer see him and again
  by the context. On the site: `homeEdge` is published as the deviation from
  one (the multiplier read as "+98.4%" on every club); a postponed fixture,
  which ESPN files as "post" with "0" on both sides, is no longer a played
  0-0 (`fetch_fixtures` records `completed` and only a completed match
  carries a score; `season_table` simulates the rest); the Game page reads
  each kickoff day's `graded` file, since a board spans a round and a Sunday
  final lived in Sunday's file; a pick frozen before `kind` existed is a best
  bet; line movement counts best bets and leans and never a pass; a Due List
  void is counted apart from a push (`due_tallies` and `season_record` carry
  `void`, record.json's `voids` reads it); clubs level on points, goal
  difference and goals scored split a simulated finish at random instead of
  the first-named always winning; `ratings.json` carries
  `availabilityListed`, which the Methods page reads, and
  `availabilitySource` (the list's fetch time, for the record; no page reads
  it yet); no builder note names an outside site; a re-settlement that grades
  fewer matches than a kept night does not replace it; and the smaller page
  defects the review named (the calibration table coloured the observed
  rate against its own interval, so it could never fire; the Methods prop
  bar said 6 where the card's is 8; a bet without a price fell in the
  "−110 to +110" band and printed "−NaN"; the results chart's axis printed
  whole weekday names; a descending-first column could not be reversed; an
  unreachable feed showed the "nothing settled yet" copy; "TV —"). No
  measurement, bar, stake or market moved.
  **2026-10-27, the review of that fix found one more:** the availability
  file has TWO producers, and the fix stamped one. The props-card refresh
  (`run_props_card_refresh.py` -> `fetch_fpl_player_data` -> `write_fpl_data`)
  runs AFTER "Fetch who is missing" and rewrote `fpl_availability.csv`
  without `retrieved_at`, so the card read a stamped list and the public
  board, built from the carried state, read an unstamped one the reader
  refuses: every club at full strength on the board, with a note saying the
  list was unusable. Both producers now stamp through `fpl_players.fetch_stamp`,
  and a test runs the fetch with a stubbed requester and reads the written
  file back through `read_availability`. The club-spelling test now runs the
  2026-27 twenty (it ran 2025-26's, so Coventry, Hull and Ipswich were never
  checked), the season's void sum is pinned by behaviour and not by a
  source grep, and two docstrings were brought back to what the code does.
  The props card, the list's second READER, read `chance_next_round`
  whatever the round, so during a gameweek in progress a player out
  tonight and back next week (0 / 100) was priced; it now reads this
  round's chance while the round is in progress, as the context does
  (`player_props_card._load_unavailable`). Still open, an owner's call:
  the props card applies no age bound to the list, where the context
  refuses one older than 48 hours.
- **2026-10-27: every staked player prop is posted and tracked on the site,
  as the NHL site does it (Cooper: "We want all the player props posted and
  tracked on the website as well just like the NHL").** The board's Props
  tab (`web/build_board_json.props_block`, from `player_props_card.json`)
  already carried the card's picks; it now also carries, as the NHL board
  does, one `marketNotes` line per market restating the card's own
  measurement and never an edge (shots on target and the anytime goal:
  measured on two months of live prices, no demonstrated edge; shots,
  assists, booked, sent off, tackles and goalkeeper saves: never measured
  against real prices, no demonstrated edge, because the bought price
  window held no shots or assists price, see the correction line above;
  saves are priced on the keeper the books post, a keeper in the squad who
  never comes on is void and one the match summary does not name stays
  ungraded, the grader's rule), a note saying how many props the card
  priced and how many are listed, or why none is (nothing cleared the bar,
  every pick withdrawn at the lineup check, or picks on fixtures the board
  does not carry; the shared page shows the note only as the tab's empty
  state), and the players the card withheld as unlikely to play, by name,
  with the stated chance or, for a status-only withhold, the status in
  words. The card now records `priced` and `below_bar` in
  `player_props_card.json` and on its markdown: an outcome is counted once
  on the model's own player, stat, side and line, however many books spell
  him. **One defect fix rode along:** two books' spellings of one player
  ("Alexander Isak", "Isak") were two picks and two stakes on one outcome,
  against the one-stake-per-player-per-stat rule; each pick now carries
  `model_player` and `_one_stake_per_outcome` folds on it, so the better
  edge keeps the stake (`player` stays the book's spelling, which grading
  joins on). Every EPL page
  (Game, Record, Tracker, Season, Methods) links the tab from its strip, so
  the props are reachable from every page. Each pick is graded the morning
  after from the match summary and the per-match tackle counts, as before,
  and shows on Results (`props.summary`, `props.season`), on All results
  (tracker rows in group `props`, by prop type and by player) and now on
  the board's record strip: `settle_results.write_season` writes the
  season's props (W-L-P, units, nights) to board.json's `record.props`,
  which the shared board shows as "Props best bets · season" and had read
  nothing. Unchanged: the props model, the 8% bar, the 0.1u stake, the
  approved markets and the first-published-price grading rule. The shared
  tab bar's rule (a Props tab wherever the adapter prices props) is a
  betting-lab-shared change and lands here through the NHL lab's Design
  Drop as a `shared-sync/<tag>` pull request; until it does, the shared
  Results, Archive and Graphic pages still show the tab for the NHL only.
  `tests/test_props_are_posted_and_tracked_like_nhl.py`.
- **2026-10-31: six lessons from the NHL and CBB labs (Cooper chose "All
  six" after a comparison of the three labs).**
  1. **The captured odds are private.** The Odds API's terms forbid
     redistributing its data as downloadable files, and this repository is
     public: `price-feed` (79 day files of book-by-book prices) and
     `odds-history` (the bought season) were exactly that, and Harvest
     Historical BTTS also uploaded the bought odds as an artifact. Every step
     now reads and writes through `scripts/price_feed_remote.sh`, which
     writes only to the PRIVATE `cooperross399/epl-price-feed` with the
     secret `EPL_PRICE_FEED_TOKEN` (a fine-grained token, Contents read and
     write, that repository only; Cooper creates both). Without the token
     nothing is written anywhere. The public branches are read once as a
     legacy source so the first write carries the history across; delete
     them after that. `price-feed` reached the private repository on the
     first run (2026-11-01); `odds-history` is carried across by
     `feed_carry_across` in "Measure calibration on the picks", because only
     the harvest writes it and the harvest buys. `tests/test_the_price_feed_is_never_public.py`.
  2. **One match is one bet.** The card keeps the highest-ranked best bet per
     match (DNB home and 1X2 home, or one side's team-total under and the
     other's over, are one result seen two ways) and shows the rest as
     unstaked leans with the reason; the props card keeps one prop per player
     per match (`_one_stake_per_player`). The derived-market backtest's
     8-per-round cap does not apply this yet, so its counts are an upper
     bound twice over. `tests/test_one_bet_per_match.py`.
  3. **Calibration on the picks, and a trust weight.** Both sister labs found
     the model calibrated overall and 9-12 points overconfident on the rows
     it picks. `reports/selection_calibration.py` reads both per market from
     the derived backtest and the props backtest and writes
     `selection_calibration.json/.md`: the trust weight is the share of the
     model's disagreement with the price the picks earned, clipped to [0, 1],
     unset under 30 settled picks. The card multiplies a pick's edge by it
     (not the 2.5 line, already anchored); a pick under its bar becomes an
     unstaked lean. Matchday Refresh re-measures it weekly from the private
     odds-history branch; the weights ride in `matchday-state`. Not evidence
     of an edge. `tests/test_calibration_on_the_picks.py`.
  4. **A low quota sheds the extras first** (`providers/quota_gate.py`): below
     10,000 credits the props refresh and the cup/European/Championship price
     collection are skipped; below 3,000 the Closing Snapshot buys nothing, so
     what is left buys the matchday card. The reading is the free credential
     check's (`provider_quota.json`); an unknown quota sheds nothing.
  5. **The card does not fight the move** (`reports/line_move.py`, CBB's
     rule): a pick whose median implied probability across books fell a
     point or more between its first and latest capture before kick-off is
     halved before the bar reads it. It can only remove a stake.
  6. **The Due List is tracked at 0.25u an entry** (the 1u ladder since 2026-11-21) (`web/settle_results.
     DUE_STAKE`), as the NHL site does: units at the staged price, a push 0,
     a void or an entry with no price graded but not posted. The Due List is
     re-priced after the props prices are bought. Nothing is bet.
  No measurement, bar, stake size or market moved; items 2, 3 and 5 can only
  turn a 0.1u best bet into an unstaked lean.
- **The European sections vanished on 2026-10-19 because four league feeds
  timed out (Serie A, Ligue 1, Greece, Scotland).** The European pool needs
  every domestic league, so Champions, Europa and Conference League could not
  be built and the card dropped them with the reason only in the run log.
  The leagues' datasets now travel in `matchday-state`, so a failed feed falls
  back to the previous run's file, and a competition that still cannot be
  built is named on the card with the reason (`render_extra_card(unbuilt=)`).
- **Each pick carries a "bet down to" price, and the card shows it instead of
  the tier.** `_bet_down_to` in `reports/thursday_best_bets.py`: the price at
  which the edge falls to that market's own bar, so the line can drift that far
  and the bet still stands. It is NOT the fair price — fair is break-even, and
  taking a bet there is paying the vig for a coin flip. The tier column was
  dropped from the table because every bet is the same size, so it printed the
  same letter on every row.
  **Since 2026-11-01 every pick everywhere carries it** (Cooper: "always
  include a 'bet down to' number ... across all models/cards"): the card
  comment the routines read, the props card (against the 8% props bar), the
  cup and European section, `board.json` picks and prop rows (`betDownTo`), the
  Game page, and `tracker.json` rows (the Tracker's "Down to" column). A lean
  is read against the 1.5% lean bar, card-count markets against their 6% bar,
  anchored corner totals at fair like the 2.5 line, and a best bet shrunk by
  its trust weight or a line move against the shrunk edge; never printed
  worse than −160 (`MAX_DEFAULT_JUICE`). In the card comment and the Beyond
  section the column sits where the SOCCER CARD kickoff filter's positional
  read cannot see it (Tier stays fourth; Edge, Price, Book, Units stay last),
  pinned in `tests/test_every_pick_carries_a_bet_down_to.py`. The shared Board
  (`betting-lab-shared`) does not print `betDownTo` yet; that is a shared-page
  change, not this repo's.
- **Every stake on the card and every record on the site is the Due List
  ladder on a 1u base (2026-11-21, Cooper: "use the due list ladder style
  pricing but with 1u as the main instead of .25u" and "records/profits on
  the website for EPL"; the CBB lab adopted the same rule the same day).**
  Up to +199: 1u on a plus price, or enough to win 1u on a minus price (at
  -150, risk 1.5u to win 1u); +200 to +500 0.6u; +501 to +1500 0.4u; longer
  than +1500 0.2u. A push or a void returns 0 and is neither a win nor a
  loss; a pick with no usable price is graded and counted `unpriced`, staked
  nothing. The rule lives in `src/epl_betting_lab/staking.py`; the publish
  scripts (`web/settle_results.py`, `web/build_site_pages.py`) spell it out
  because they import nothing from `src/`, and `tests/test_the_1u_ladder.py`
  pins all three and the card to the same numbers (-150, +300, +1000, void).
  **The card:** the Units column (`suggested_units`) is units to RISK at the
  pick's own price, at the tiers' old proportions (C, every bet the card has
  staked, was 0.1u and is the ladder's size; B 2.5x; A 5x), so it differs by
  price and is no longer one number; the props card and the Beyond section
  use the same ladder (`props_units`, `extra_units`), and the card-feed record
  (`card_scoreboard._stake`, so `beyond_record` too) restates every archived
  staked pick at its price. Trust weights and line moves still only turn a
  best bet into an unstaked lean. **The site:** every night's `summary.money`
  and the season's `money` (on results.json's `seasonRecord` and board.json's
  `record.season`) carry `{w, l, p, units, staked, priced, unpriced,
  returnPct, stake}` for best bets, leans, the favoured side (`straightUp`,
  graded on the favoured outcome's own frozen 1X2 price, risked 1u FLAT
  under +200, a draw it did not name a loss) and the 2.5 line (`totals`, on
  the frozen over/under price), with props and the Due List beside them;
  tracker.json's rows and every breakdown (market, prop type, club, player,
  price band split at the ladder's brackets, month) carry units and staked.
  1X2 and double-chance picks are graded now (`grade_pick` returned None for
  both, so 1X2 picks never reached the record). `GRADING = 2` (and the new
  `STAKE_RULE`) re-settles every kept night once, so history is restated;
  a night that cannot be re-settled keeps its W-L-P and adds units only from
  its kept bet rows. Shared pages (Board, Results, Graphic, `lib/sports.js`)
  are pinned from `betting-lab-shared`, which this lab's sessions cannot
  reach: `web/smooth_pages.EPL_PATCHES` changes only the published copies
  (the night's and season's units under each Results record, every `0.25`
  stake fallback read as 1). A shared-repo change and re-pin is still owed.
  The two 0.25u bullets below are superseded by this one.
- **Props and Due List prices reach the site's record (2026-11-21, Cooper:
  "we need to be tracking profit/record on the website for props and the due
  list").** The record grades only the board frozen the first time a round's
  date is built (`web/site_history.py`), and props and Due List prices are
  bought later in the week, so every frozen board since 2026-10-25 read props
  `no_lines` and every Due List entry unpriced: props never tallied and the
  Due List posted 0.00u. `site_history.merge_late` now ADDS to the frozen copy
  on every later build, for fixtures not yet kicked off only: prop rows it
  does not hold, Due List entries it does not hold, and a price on an entry
  frozen without one. Nothing already frozen is replaced, so the first
  published price still wins. Props and Due List picks on fixtures played
  before this cannot be recovered: they were never on a frozen board.
  `tests/test_late_props_and_due_prices_reach_the_frozen_board.py`.
- **A round with one ungraded prop still reaches All results (2026-12-02,
  Cooper: "make sure our props are being graded and recorded on the
  website").** tracker.json and record.json read only nights kept under
  `history/settled/`, and a night is kept only once nothing on it is unread
  or it is 14 days old. Declan Rice's shots prop on 29 Nov (Rice not in
  Arsenal's squad) and "Florentino Luis" on 28 Nov (ESPN: "Florentino") each
  left one prop ungraded, so every graded pick and prop after 27 Nov was
  missing from the pages while the board's season line counted them. A
  waiting night is now written to `history/pending/<day>.json` and read
  until the kept copy replaces it (`settle_results._write_pending`,
  `build_site_pages.settled_nights`), and a prop matches the one player on
  his side whose name words are a subset of the feed's or the other way
  round (`settle_results.find_player`; two candidates match none). A player
  the feed does not name stays ungraded, never void.
  `tests/test_a_night_with_an_ungraded_prop_still_reaches_the_record.py`.
- **Every tracked bet on the site is counted at 0.25u, or to win 0.25u on a
  minus price (2026-11-04, Cooper: "Make it so every bet weve tracked on the
  website in records and stuff is all .25u or to win .25u for -odds").** Site
  only: `web/settle_results.quarter` and `restake`, and `web/build_site_pages.
  restake`, restate each graded best bet, prop and priced Due List entry from
  its own price and result (a plus price risks 0.25u; a minus price risks
  0.25 x |price| / 100 to win 0.25u; a push is 0). `staked` is the amount
  risked, never a count. Rows kept at the card's stake are restated when
  tracker.json is built, and a kept night without `stakeRule` is settled
  again once, so Results, the season records, props and the Due List read
  the same rule. The Record page says so. The card, tonight's stakes, the
  model, the ledger and the policy are unchanged.
- **The card may only price a bet at a book on `books.BETTABLE_BOOKS`, and the
  filter runs BEFORE market eligibility.** `bettable_only` fails closed — a
  frame with no `book` column returns empty, because "I cannot tell whose price
  this is" must never mean "price it anyway". Filtering only at pricing let
  eligibility certify a market at 10 of 10 fixtures while the card quietly
  priced fewer, since uncovered selections just produce no row: demonstrated
  2026-09-02, eligibility said 2/2 and the card priced 1. The anchored totals
  consensus is filtered too, or an unusable book would move the anchor and
  change which bets fire. `_best_quote` keeps its own check as defence in
  depth. A price that cannot be taken is
  worse than no price, because on the card it looks like the ones that can.
  Bookmakers the provider returns that are not on the list are NAMED in the
  card input report rather than dropped quietly — if one is a book Cooper can
  use, adding it is a decision about where he holds money, not a heuristic.
- **Every bet on the card is the same size: 0.1 units** (until 2026-11-21;
  now the 1u ladder at the pick's price, bullet above).
  `PROFIT_BACKTESTABLE_MARKETS` is `{1x2, total_2_5}` — the only two
  Football-Data ships odds for — and `1x2` is held at C by
  `FLOOR_ONLY_MARKETS` while the anchored rule caps `total_2_5` at C anyway. Tier A was never reached across 162
  archived best bets, so `UNVERIFIABLE_MARKET_TIER` is a **floor**, not the
  "one tier down, ranking still moves the stake" an earlier commit of mine
  claimed. The tier orders the card; it does not size the bet, and the card
  now prints a line saying so above the table. NOT a calibration judgement —
  see the bullet above — it is that no market here can be profit-backtested,
  so none has earned more. `live_clv_report.md` is where one earns its way
  back to a bigger stake.
- **Fading the public was tested and is not in the static prices.**
  Football-Data ships Pinnacle on 1,730 matches. Held out by date, fading the
  public returns −34.6% and *following* it −41.4% — a signal and its inverse
  both losing means the sample has nothing to say — and a fair-probability
  disagreement over two points fires on **0.0%** of selections: once each
  margin is removed properly the bookmaker average already sits on the sharpest
  book. Two dead ends are recorded in `docs/fading_the_public.md` because both
  looked like findings: normalising the margin away manufactures longshot
  edges, and "the best price beats a sharp book" is true of 93% of selections
  and so measures nothing. The live signal worth testing is reverse line
  movement, which needs the price feed to accumulate.
- **Pinnacle IS reachable: `bookmakers=pinnacle` overrides `regions`
  (2026-09-02).** Probed live — 20 events, one credit, Pinnacle returned. The
  repo said for weeks that `--regions us` does not return it and treated the
  sharp reference as out of reach; that was never tested against the provider.
  Pinnacle is a reference book, NOT on `BETTABLE_BOOKS`: it anchors and
  measures, and the card may never price a bet at it.
- **Every backtest breakdown is stamped `in_sample_backtest_not_evidence_of_edge`.**
  `backtest_market_breakdown.csv` carried `1x2 ... +34.41 units` for weeks and
  the ranking scaled it into a bonus. The ranking no longer reads those files;
  the stamp is for whoever opens one anyway.
- **The Closing Snapshot workflow is watched, twice.** The weekly check fails
  when it has not run in 14 days, and `live_clv_report.md` shouts when fewer
  than half of played picks have a price captured — because a snapshot that
  never fires and one that always fires late look identical in the record, and
  only the first leaves a missing run.
- **Live closing-line value is real from 2026-09-02, and empty until the feed
  fills.** Every CLV figure before that date came from `run_backtest.py`
  measuring backtested bets against Football-Data closes — in-sample, and a
  different population from the card. The live card's `closing_american_odds`
  is written as `""` by its only producer and 0 of 448 staged rows ever carried
  one. Now every run appends its observed prices to `refs/heads/price-feed`
  (`reports/price_feed.py`), the **Closing Snapshot** workflow adds readings
  ~20 minutes before each kick-off slot, and `reports/live_clv.py` scores the
  card's own picks against them. Read `data/outputs/live_clv_report.md`, not
  `clv_report.md`, for anything about the live card.
  - Live CLV is the only *closing-line* feedback corners have — but it is no
    longer their only feedback at all. "No source retains their historical
    prices" was false: the provider sells them, they have been bought for a
    full season, and `data/outputs/derived_market_backtest.md` measures the
    corner rule against money. Corners are 23 of the first 42 best bets, so
    this mattered more than any other wrong claim here.
  - The 42 picks archived before this date carry no kickoff or event id and
    report as `kickoff unknown` forever. Information not captured on the day is
    not recoverable.
  - A late snapshot is safe: `live_clv` only reads observations strictly before
    kick-off, so a delayed cron is ignored rather than trusted.
  - The branch keeps each feed as one file per observation day
    (`price_feed/2026-10-26.csv`, `price_feed_extra/...`) through
    `scripts/price_feed_branch.py` (`show` to restore, `entry` to publish).
    The single `price_feed.csv` reached 52 MB of GitHub's 100 MB file limit on
    2026-10-26. Locally it is still one `data/processed/price_feed.csv`. Never
    `git show` a feed off the branch directly: the day files are not there.
- **The Due List (goals and assists) sits beside the card, never in it
  (2026-10-18, Cooper: "a due goalscorer feature ... like we have our Due
  list for nhl and the nfl TD scorers", then "Add assists to that due list",
  parameters left to Claude).** `src/epl_betting_lab/due_list.py`: 10+ league
  goals last season and a run of appearances without a goal at the band's
  bar (20+ -> 4, 15-19 -> 6, 10-14 -> 8); 7+ assists and a run without an
  assist (12+ -> 8, 9-11 -> 10, 7-8 -> 13). Keyless ESPN squads, built each
  Matchday Refresh by `scripts/build_due_list.py` into the card and the board,
  and posted to the project chat each Friday by the EPL DUE LIST routine.
  **Measured, being due has meant LESS, not more:** goals 18.7% of 380 listed
  appearances against 28.8% not due; assists 10.3% of 448 against 17.8%;
  2022/23-2025/26, both intervals excluding zero
  (`data/outputs/due_list_backtest.md`). No units, no prop price is ever
  bought for it, and the card prints those headlines beside the list. Do not
  present it as an edge.
- **Card delivery is the `card-feed` branch, and no email.** Each run publishes
  `latest_card_comment.md` + `latest_status.json` there; the issue #162 comment
  remains as the written record but mentions nobody, and the repository's
  notifications are set to ignored. Changed 2026-08-28 at Cooper's request
  ("i dont want emails anymore"). An @mention overrides an ignored
  subscription, so putting one back into the comment would resume the emails.
- The active odds source is the **provider-derived automated card input**.
  Manual odds entry is not required.
- `data/manual/current_odds.csv` is **legacy** and must not become active again.
- **SOCCER CARD is live**, generated from eligible trusted markets only.
- **SOCCER SETTLE (IGNORE) is preview-only, permanently.**
- Production credential is the GitHub secret `EPL_ODDS_API_KEY`. `.env` is
  local-only and optional.

## Main commands

```bash
# API-first card flow (current)
PYTHONPATH=src .venv/bin/python scripts/run_api_first_card_workflow.py
PYTHONPATH=src .venv/bin/python scripts/run_automated_card.py

# Scheduled-routine bridges
PYTHONPATH=src .venv/bin/python scripts/run_soccer_watch_task.py
PYTHONPATH=src .venv/bin/python scripts/run_soccer_card_task.py
PYTHONPATH=src .venv/bin/python scripts/run_soccer_settle_preview_task.py

# Legacy weekly command (manual-odds era; kept for reference)
python scripts/run_epl_weekly_pipeline.py

# Week 1 setup command
python scripts/run_week1_launch_readiness.py

# Claude Thursday handoff packet (runs the safe weekly pipeline by default;
# add --read-latest to reuse the latest pipeline summary)
python scripts/run_claude_thursday_epl_model.py

# Dashboard
streamlit run app.py

# Tests
PYTHONPATH=src python -m pytest -q

# Compile smoke check after structural changes
python -m compileall -q -f src scripts app.py
```

## Hard rules (never break these)

- **Never fabricate odds.** A missing price stays missing. An incomplete market
  is excluded, and an excluded market is never described as a pass, an avoid, or
  a no-value call.
- **Never place bets** or automate betting in any form.
- **Never bypass validation.** The gates exist so a bad card is not generated.
- **Never use force mode** (`--force` or equivalent) unless the user explicitly
  requests it in this conversation.
- **Never enable cron** or any automatic scheduling unless explicitly requested.
- **Never run live providers** (`--live` provider modes, odds APIs) unless
  explicitly requested.
- **Never add `total_2_5` or alternate totals** as official markets without a
  separate reviewed approval.
- **Never print, write, compare, or commit an API key.** The secrets guard in
  `tests/test_no_secrets_committed.py` enforces this; do not weaken it. It
  scans every tracked path, symlink target and body — no file is exempt for
  what it is called — and it lists the shapes it still cannot see in
  `test_the_gaps_this_guard_still_has_are_the_ones_written_down`.
- **Never delete, rename, narrow around, or run around a hard-rule guard.**
  `tests/test_the_guards_exist.py` names them (the secrets guard, the
  sibling-import guard, `tests/test_workflows.py`, and itself) and
  `tests/conftest.py` ends any run in which one of them contributed no test.
  `tests/conftest.py` also ends any run that SKIPPED anything — including a
  module-level `pytest.skip` or `importorskip`, which arrive as collection
  reports and never reach a test-report hook — and any run pytest parsed a
  `-k`, `-m`, `--deselect`, `--ignore` or an `addopts` into while a guard was
  enforced. The floor is per TEST, not per module: deselecting one guard test
  is as red as deleting the file.
  `tests/test_workflows.py` parses and executes `.github/workflows/tests.yml`,
  and the list of what it refuses is in that module's docstring — a renamed
  job, `needs:`/`strategy:` on the gate, an `if:` on any other job in the
  file, a pytest argument outside the whitelist, a missing `PYTHONSAFEPATH`,
  a bound `PYTEST_ADDOPTS`, a filtered trigger, a secret, a condition, a
  swallowed failure. What no test here covers: branch protection itself is a
  repository setting, a commit that deletes the guards and the conftest
  together is green, and a plugin in `requirements.txt` loads before the
  guards are counted.
- **Never weaken the Provider Policy PR Gate** or sign a human acceptance
  receipt on Cooper's behalf.
- **Never merge with failing CI**, and never force-merge or force-push.
- **Never edit protected manual files** unless the requested workflow
  explicitly allows it (for example, a Terminal-only `--apply` step the user
  asked for). Protected files:
  - `data/manual/current_odds.csv`
  - `data/manual/current_odds_import.csv`
  - `data/manual/bet_ledger.csv`
  - `data/manual/odds_import_profiles.json`
  - `data/manual/staging_provider_policy.json`

## Operating flow

The weekly pipeline (`python scripts/run_epl_weekly_pipeline.py`) is the main
operating flow. It checks data freshness, validates and completeness-checks
current odds, generates and archives the gated Thursday card, compares runs,
builds the decision queue, refreshes ledger reports, and seals/verifies its
own archive receipts. It is report-only and never edits manual files.

If `data/manual/current_odds.csv` is missing or incomplete, the pipeline stops
with `Needs odds`. Report that clearly and do **not** generate or invent picks.
The fix is always a human entering real sportsbook prices.

## Model and betting discipline

- The model uses calibrated probabilities and protects totals unders.
- The user avoids heavy juice, roughly worse than `-160`, and prefers alternate
  angles (DNB/PK, team totals, corners, shots/SOT, BTTS, win + under/over,
  plus-money props) instead of forcing heavy prices.
- Never present a model edge as a guaranteed winner. Separate best bets, leans,
  and passes/avoids.
- Do not change model logic because one slate lost; require backtest evidence.

## Provider automation

Provider automation is **not trusted yet** unless the provider policy
(`data/manual/staging_provider_policy.json`), acceptance checklist, and human
acceptance receipt system say it is. The default policy is manual-only. Shadow
runs, checklists, receipts, evidence bundles, and the PR gate are evidence for
a human decision — none of them allowlist a provider, promote staging, or
enable cron on their own.

## Where to look

- `docs/project_status_for_claude.md` — current project status and priorities.
- `docs/claude_thursday_task_prompt.md` — the standing Thursday task prompt.
- `README.md` — full command reference for every workflow.

## Design drops

- Branches named design/** come from Claude Design, in nhl-betting-lab only; there they may change only page files (see nhl-betting-lab/.github/workflows/design-drop-guard.yml) and auto-merge on green. Never rebase or edit them by hand; ask Claude Design for a new drop instead. The shared pages reach this repository as a `shared-sync/<tag>` pull request opened by nhl-betting-lab's Design Drop workflow, copying a tag of `cooperross399/betting-lab-shared` byte for byte and re-pinning the lock; it merges itself when every check passes and starts this repository's publish. Do not edit those branches either.
