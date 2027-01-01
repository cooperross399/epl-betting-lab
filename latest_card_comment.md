## Friday 01 January, 17:20 UTC — scheduled run

Already sent today; same selections (21 price move(s)).

Provider quota: 4997152 (about 1388 days at the observed burn)

Markets: **1x2, total_2_5, btts, double_chance, draw_no_bet, corners_1x2, corners_total_9_5, corners_total_10_5, team_total_home_0_5, team_total_home_1_5, team_total_home_2_5, team_total_away_0_5, team_total_away_1_5, team_total_away_2_5** (excluded: none)

### Best bets

_None._

### Leans

_None._

_Priced but not on the fixture slate yet, so not rated on this card: Arsenal v Brentford (2027-01-05), Brighton v Bournemouth (2027-01-05), Everton v Aston Villa (2027-01-05), Nott'm Forest v Hull (2027-01-05), Sunderland v Liverpool (2027-01-05), Crystal Palace v Chelsea (2027-01-06), Fulham v Tottenham (2027-01-06), Ipswich v Coventry (2027-01-06), Leeds v Man City (2027-01-06), Man United v Newcastle (2027-01-07). They return once the fixtures feed lists them._

### Player props

- Chelsea v Newcastle — **Moises Caicedo** `player_goal_scorer_anytime` Yes at +1400 (Fanatics), bet down to +1377, 0.4u

_Props are staked on the same ladder as every other pick (1u, or to win 1u on a minus price, less from +200). The standing measurement demonstrates no edge, and books reprice on the team sheet after this card is built._


## Beyond the Premier League

Nothing below has been shown to beat a price. Some of it has been shown not to, and some of it cannot be tested at all. Each section says which. They are staked at the card's base size (1u, or to win 1u on a minus price; the ladder from +200) for that reason. See `data/outputs/unified_ratings.md` and `data/outputs/european_ratings.md`.

### UEFA Nations League

National teams, on a pool that shares no information with the club ratings — a country has never played any club in them, so nothing bridges the two and this is a second model. It **cannot be backtested**: no free archive carries international prices, so it can only be judged forward, at roughly 80 matches a year. **Only the result markets are bet here.** Measured against the de-vigged market across 45 live fixtures, the model put the chance of over 2.5 goals at 0.418 where the market said 0.499 — eight points low, the same way on every fixture — so `total_2_5` and `btts` are priced by a standing gap rather than by the fixture, and are withheld. Three of the first four selections this section ever made were low-scoring bets off that gap. The baselines are now this competition's own rather than the pool's, which halved a separate bias: it was applying +0.656 goals of home advantage where the Nations League's own is +0.346. Two expected problems measured out **not** to apply — seeding keeps League A away from League D, so 0.3% of fixtures have a favourite above 90% and none above 95%, and a rating survives squad turnover (r = +0.82 across seven years). One remains and cannot be fixed from the feed: 5.2% of these matches are at neutral venues and the price feed does not say which, so those carry a home advantage one side does not have.

| Match | Market | Selection | Bet down to | Edge | Price | Book | Units |
|:--|:--|:--|--:|--:|--:|:--|--:|
| Republic of Ireland v Croatia | `double_chance` | home_or_draw | -130 | +5.5% | -120 | BetRivers | 1.2 |
| Republic of Ireland v Croatia | `draw_no_bet` | home | +163 | +5.1% | +175 | BetRivers | 1.0 |
| Slovenia v Wales | `draw_no_bet` | home | -127 | +4.5% | -122 | BetRivers | 1.22 |

- 156 fixture(s) dropped as already kicked off: Albania v Belarus, Albania v Finland, Albania v San Marino, Andorra v Gibraltar, Andorra v Malta, Armenia v Cyprus, and 150 more.
- `btts` is not bet here: the model sits about 8 points below the market on the goals level for every fixture, so a selection in that market would be the gap rather than the fixture.
- `total_2_5` is not bet here: the model sits about 8 points below the market on the goals level for every fixture, so a selection in that market would be the gap rather than the fixture.
- Ratings include no result after 2026-11-17; the results archive runs about a month behind, so the current international window is not in the fit.
- No corner model: the pool carries no corner counts.

### EFL Cup (Carabao)

Priced on the unified English ratings. Measured out of sample, a club's rating does **not** survive a division change — carrying it across is worse than calling the club average for its new division. What transfers is the division, which the market also knows.

| Match | Market | Selection | Bet down to | Edge | Price | Book | Units |
|:--|:--|:--|--:|--:|--:|:--|--:|
| Everton v Man City | `total_2_5` | under | +104 | +2.5% | +115 | BetMGM | 1.0 |

- 18 fixture(s) dropped as already kicked off: Bournemouth v Aston Villa, Bradford City v Peterborough United, Coventry v Aston Villa, Everton v Newcastle, Everton v Wolves, Fleetwood Town v Arsenal, and 12 more.
- 4 fixture(s) dropped because their kickoff could not be confirmed from the feed: Crystal Palace v Sunderland, Fleetwood Town v Everton, Liverpool v Bournemouth, Man City v Bradford City.

### UEFA Champions League

Priced on the European ratings, where 868 European ties bridge eleven leagues onto one scale — 7.45% better than a league-average prior on held-out ties. That scale **overrates clubs who dominate weak leagues**, and those are the clubs it will most often call value.

| Match | Market | Selection | Bet down to | Edge | Price | Book | Units |
|:--|:--|:--|--:|--:|--:|:--|--:|
| Inter v Liverpool | `draw_no_bet` | home | -152 | +7.4% | -130 | FanDuel | 1.3 |
| AEK v Roma | `btts` | no | +151 | +5.9% | +160 | DraftKings | 1.0 |
| Stuttgart v Club Brugge | `corners_1x2` | away | +137 | +5.7% | +150 | BetRivers | 1.0 |
| Aston Villa v Dortmund | `draw_no_bet` | away | +151 | +5.4% | +164 | FanDuel | 1.0 |

- 90 fixture(s) dropped as already kicked off: AEK Athens v Galatasaray, AEK Athens v Real Madrid, AS Roma v Real Madrid, AS Roma v Sporting Lisbon, AS Roma v ŠK Slovan Bratislava, Arsenal v Borussia Dortmund, and 84 more.
- 7 fixture(s) left out because a club has no rating in the pool: Bodø/Glimt v Ath Madrid, Lille v ŠK Slovan Bratislava, Porto v Slavia Praha, RB Leipzig v Shakhtar Donetsk, Real Madrid v LASK, Sabah FK v Napoli, Viking FK v PSV Eindhoven.
- 7 further selection(s) qualified and are not shown: this section prints at most 4 per competition, the highest edges first.

### UEFA Europa League

Same European ratings as the Champions League, and **thinner in both directions**: more clubs come from countries with no domestic feed, so more fixtures are declined, and the ones that are priced rest on a scale calibrated mostly by Champions League ties.

| Match | Market | Selection | Bet down to | Edge | Price | Book | Units |
|:--|:--|:--|--:|--:|--:|:--|--:|
| Anderlecht v Sunderland | `btts` | no | +113 | +6.7% | +124 | FanDuel | 1.0 |
| Celtic v Marseille | `draw_no_bet` | home | -152 | +5.8% | -138 | FanDuel | 1.38 |
| Anderlecht v Sunderland | `total_2_5` | under | -109 | +2.7% | +102 | BetRivers | 1.0 |

- 107 fixture(s) dropped as already kicked off: AC Milan v Benfica, AC Milan v Ferencváros TC, AC Milan v Sunderland, AZ Alkmaar v Hapoel Be'er Sheva, AZ Alkmaar v Juventus, AZ Alkmaar v SK Sturm Graz, and 101 more.
- 1 fixture(s) dropped because their kickoff could not be confirmed from the feed: Rennes v Olympiakos Piraeus.
- 16 fixture(s) left out because a club has no rating in the pool: AZ Alkmaar v Dinamo Zagreb, Besiktas JK v St. Gilloise, Crystal Palace v Sparta Prague, FC Ararat-Armenia v NK Celje, Ferencváros TC v Juventus, Hapoel Be'er Sheva v Celta Vigo, Jagiellonia Białystok v Lyon, Lech Poznań v Torreense, Leverkusen v Salzburg, Lillestrom v Bournemouth, NEC Nijmegen v Benfica, Olympiakos Piraeus v TSG Hoffenheim, PFC Levski Sofia v AC Milan, Rennes v Omonoia FC, SK Sturm Graz v OFI Crete, Sociedad v Viktoria Plzeň.

_Fitted but not bet: UEFA Europa Conference League (0 of 0 fixtures rateable). Their results still bridge the countries in the rating pool — which is most of their value — and they return to the card on their own the run they can price something._


### Due List · goals and assists

Context only: nothing here is a selection, and no edge is shown. Being due has meant scoring less, so an entry is tracked with units only where the props card itself cleared its bar on that player (marked *staked*).

**Anytime goalscorer, over 0.5.** Listed: 10+ Premier League goals last season and a run of league appearances without a goal at the bar his total sets (20+ goals -> 4, 15-19 goals -> 6, 10-14 goals -> 8 straight games).

**Being due has meant scoring less often, not more.** Seasons 2022/23 to 2025/26: listed players had a goal in 18.7% of 380 next appearances, against 28.8% for the same qualifiers when not due (n = 2,270; difference -10.2%, 95% -14.5% to -5.8%). No price-based measurement exists: historical player-prop prices were never bought.

| Player | Team | Opp | Kickoff (UTC) | Last season | Drought (bar) | 1 in N for him | Status | Price |
|:--|:--|:--|:--|--:|:--|--:|:--|:--|
| Harry Wilson | Leeds United | Everton | 2027-01-01 20:00 | 10 goals, 28% of apps | 23 (8) | 1 in 1,781 | — | +333 (BetMGM) |
| Danny Welbeck | Chelsea | Newcastle United | 2027-01-03 14:00 | 13 goals, 27% of apps | 19 (8) | 1 in 398 | not in Chelsea's squad for their last league match | +160 (Fanatics) |
| Viktor Gyökeres | Arsenal | Ipswich Town | 2027-01-02 15:00 | 14 goals, 28% of apps | 17 (8) | 1 in 253 | — | +185 (Fanatics) |
| Junior Kroupi | AFC Bournemouth | Aston Villa | 2027-01-02 17:30 | 13 goals, 36% of apps | 12 (8) | 1 in 227 | — | not posted |
| Zian Flemming | Ipswich Town | Arsenal | 2027-01-02 15:00 | 11 goals, 34% of apps | 10 (8) | 1 in 69 | — | +600 (FanDuel) |
| Antoine Semenyo | Manchester City | Tottenham Hotspur | 2027-01-03 16:30 | 17 goals, 41% of apps | 8 (6) | 1 in 64 | — | +280 (Fanatics) |

**1+ assist, over 0.5.** Listed: 7+ Premier League assists last season and a run of league appearances without an assist at the bar his total sets (12+ assists -> 8, 9-11 assists -> 10, 7-8 assists -> 13 straight games).

**Being due has meant assisting less often, not more.** Seasons 2022/23 to 2025/26: listed players had an assist in 10.3% of 448 next appearances, against 17.8% for the same qualifiers when not due (n = 2,484; difference -7.5%, 95% -10.7% to -4.3%). No price-based measurement exists: historical player-prop prices were never bought.

| Player | Team | Opp | Kickoff (UTC) | Last season | Drought (bar) | 1 in N for him | Status | Price |
|:--|:--|:--|:--|--:|:--|--:|:--|:--|
| Rayan Cherki | Manchester City | Tottenham Hotspur | 2027-01-03 16:30 | 12 assists, 27% of apps | 14 (8) | 1 in 86 | — | +180 (FanDuel) |

### How the recommendations have done

- Settled: **250** selections, 107 won, 8 returned the stake
- Staked: 254.34 units
- Profit: **+0.14 units** (+0.1% on turnover)
- Still pending: 0

- Stake returned (void): 8 — counted in the settled total above at zero profit, because a push is a bet

Each selection is scored at the first price a card offered it, and only rows the card staked are counted — a lean carries no stake and is not a recommendation.

**Beyond the Premier League is not in these numbers.** 11 staked selection(s) from that section are on this card. It is graded on a record of its own (`beyond_record.md`): 130 settled, 48 won, 9 returned the stake, -4.87 units. The rule above is stated by stake, so without this line the only way to notice would be to total the card by hand.

This is the only out-of-sample evidence this project has. It will take a long time to mean anything: separating a real 5% edge from zero needs roughly 1,500 settled bets.

### Closing-line check by market

Consensus CLV on each market's picks, judged once it has 50 with a closing price. Cutting or raising a market is your call; this says where the evidence points.

- **All markets together**: **behind the close**, -1.29 points over 196 picks (95% -1.74 to -0.85).
- `corners_1x2`: 35 of 50 picks needed, running -3.63 points, not judged yet.
- `team_total_home_1_5`: 29 of 50 picks needed, running -0.73 points, not judged yet.
- `team_total_away_1_5`: 23 of 50 picks needed, running -2.34 points, not judged yet.
- `1x2`: 22 of 50 picks needed, running -0.80 points, not judged yet.
- `corners_total_10_5`: 19 of 50 picks needed, running +0.66 points, not judged yet.
- `corners_total_9_5`: 19 of 50 picks needed, running +0.09 points, not judged yet.
- `draw_no_bet`: 19 of 50 picks needed, running -0.37 points, not judged yet.
- `double_chance`: 11 of 50 picks needed, running -1.02 points, not judged yet.
- `team_total_away_0_5`: 5 of 50 picks needed, running -2.86 points, not judged yet.
- `btts`: 4 of 50 picks needed, running -0.77 points, not judged yet.
- `total_2_5`: 4 of 50 picks needed, running -1.06 points, not judged yet.
- `team_total_home_2_5`: 3 of 50 picks needed, running -2.58 points, not judged yet.
- `team_total_home_0_5`: 2 of 50 picks needed, running +0.11 points, not judged yet.
- `team_total_away_2_5`: 1 of 50 picks needed, running -0.35 points, not judged yet.
- **Player props** (same book's later price): 7 of 50 picks needed, running +1.57 points, not judged yet.
- **What the model learnt**: 857 opinions (best bets and leans, 202 staked) scored against the close, -0.94 points on average; the close confirmed +7% of the model's disagreement with the books. Trusted less from here: 1x2 (0.23), btts (0.24), corners_1x2 (0.14), corners_total_10_5 (0.29), corners_total_9_5 (0.28), double_chance (0.31), draw_no_bet (0.28), team_total_away_0_5 (0.25), team_total_away_1_5 (0.21), team_total_home_0_5 (0.36), team_total_home_1_5 (0.25), team_total_home_2_5 (0.33), total_2_5 (0.27). Not evidence of an edge.

---

Recommendations only. No bet was placed and no settlement was applied.

You get one card a day while the schedule runs, plus a message whenever a run goes wrong. So **a day with no message at all means a run did not happen.**

[Full run summary](https://github.com/cooperross399/epl-betting-lab/actions/runs/53171271777)
