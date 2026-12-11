## Friday 11 December, 21:22 UTC — scheduled run

Already sent today; same selections (4 price move(s)).

Provider quota: 4891768 (about 1358 days at the observed burn)

Markets: **1x2, total_2_5, btts, double_chance, draw_no_bet, corners_1x2, corners_total_9_5, corners_total_10_5, team_total_home_0_5, team_total_home_1_5, team_total_home_2_5, team_total_away_0_5, team_total_away_1_5, team_total_away_2_5** (excluded: none)

### Best bets

_None._

### Leans

_None._

### Player props

- Hull v Tottenham — **Regan Slater** `player_shots` Over@0.5 at +110 (BetRivers), bet down to -130, 1.0u
- Arsenal v Bournemouth — **Noni Madueke** `player_to_receive_card` Yes at +1400 (DraftKings), bet down to +717, 0.4u
- Ipswich v Newcastle — **Newcastle goalkeeper** `player_goalie_saves_alternate` Over@3.5 at +167 (Bovada), bet down to +148, 1.0u
- Coventry v Aston Villa — **Aston Villa goalkeeper** `player_goalie_saves_alternate` Over@3.5 at +175 (Bovada), bet down to +163, 1.0u
- Coventry v Aston Villa — **Matty Cash** `player_to_receive_card` Yes at +400 (DraftKings), bet down to +362, 0.6u
- Fulham v Brentford — **Sander Berge** `player_shots_on_target` Over@0.5 at +380 (FanDuel), bet down to +347, 0.6u
- Crystal Palace v Man United — **Adam Wharton** `player_shots_on_target` Over@0.5 at +340 (BetRivers), bet down to +318, 0.6u
- Sunderland v Nott'm Forest — **Nott'm Forest goalkeeper** `player_goalie_saves_alternate` Over@2.5 at -103 (Bovada), bet down to -105, 1.03u
- Liverpool v Leeds — **Sean Longstaff** `player_shots_on_target` Over@0.5 at +200 (BetRivers), bet down to +199, 0.6u

_Props are staked on the same ladder as every other pick (1u, or to win 1u on a minus price, less from +200). The standing measurement demonstrates no edge, and books reprice on the team sheet after this card is built._


## Beyond the Premier League

Nothing below has been shown to beat a price. Some of it has been shown not to, and some of it cannot be tested at all. Each section says which. They are staked at the card's base size (1u, or to win 1u on a minus price; the ladder from +200) for that reason. See `data/outputs/unified_ratings.md` and `data/outputs/european_ratings.md`.

### UEFA Nations League

National teams, on a pool that shares no information with the club ratings — a country has never played any club in them, so nothing bridges the two and this is a second model. It **cannot be backtested**: no free archive carries international prices, so it can only be judged forward, at roughly 80 matches a year. **Only the result markets are bet here.** Measured against the de-vigged market across 45 live fixtures, the model put the chance of over 2.5 goals at 0.418 where the market said 0.499 — eight points low, the same way on every fixture — so `total_2_5` and `btts` are priced by a standing gap rather than by the fixture, and are withheld. Three of the first four selections this section ever made were low-scoring bets off that gap. The baselines are now this competition's own rather than the pool's, which halved a separate bias: it was applying +0.656 goals of home advantage where the Nations League's own is +0.346. Two expected problems measured out **not** to apply — seeding keeps League A away from League D, so 0.3% of fixtures have a favourite above 90% and none above 95%, and a rating survives squad turnover (r = +0.82 across seven years). One remains and cannot be fixed from the feed: 5.2% of these matches are at neutral venues and the price feed does not say which, so those carry a home advantage one side does not have.

| Match | Market | Selection | Bet down to | Edge | Price | Book | Units |
|:--|:--|:--|--:|--:|--:|:--|--:|
| Republic of Ireland v Croatia | `draw_no_bet` | home | +165 | +6.8% | +190 | BetMGM | 1.0 |
| Republic of Ireland v Croatia | `double_chance` | home_or_draw | -130 | +5.5% | -120 | BetRivers | 1.2 |
| Slovenia v Wales | `draw_no_bet` | home | -127 | +4.9% | -120 | BetMGM | 1.2 |

- 156 fixture(s) dropped as already kicked off: Albania v Belarus, Albania v Finland, Albania v San Marino, Andorra v Gibraltar, Andorra v Malta, Armenia v Cyprus, and 150 more.
- `btts` is not bet here: the model sits about 8 points below the market on the goals level for every fixture, so a selection in that market would be the gap rather than the fixture.
- `total_2_5` is not bet here: the model sits about 8 points below the market on the goals level for every fixture, so a selection in that market would be the gap rather than the fixture.
- Ratings include no result after 2026-11-17; the results archive runs about a month behind, so the current international window is not in the fit.
- No corner model: the pool carries no corner counts.

### UEFA Champions League

Priced on the European ratings, where 868 European ties bridge eleven leagues onto one scale — 7.45% better than a league-average prior on held-out ties. That scale **overrates clubs who dominate weak leagues**, and those are the clubs it will most often call value.

| Match | Market | Selection | Bet down to | Edge | Price | Book | Units |
|:--|:--|:--|--:|--:|--:|:--|--:|
| Inter v Liverpool | `draw_no_bet` | home | -141 | +5.6% | -130 | FanDuel | 1.3 |
| AEK v Roma | `btts` | no | +155 | +5.2% | +160 | DraftKings | 1.0 |
| Como v Paris SG | `draw_no_bet` | home | +137 | +4.8% | +144 | FanDuel | 1.0 |
| Aston Villa v Dortmund | `draw_no_bet` | away | +157 | +4.5% | +164 | FanDuel | 1.0 |

- 90 fixture(s) dropped as already kicked off: AEK Athens v Galatasaray, AEK Athens v Real Madrid, AS Roma v Real Madrid, AS Roma v Sporting Lisbon, AS Roma v ŠK Slovan Bratislava, Arsenal v Borussia Dortmund, and 84 more.
- 7 fixture(s) left out because a club has no rating in the pool: Bodø/Glimt v Ath Madrid, Lille v ŠK Slovan Bratislava, Porto v Slavia Praha, RB Leipzig v Shakhtar Donetsk, Real Madrid v LASK, Sabah FK v Napoli, Viking FK v PSV Eindhoven.
- 7 further selection(s) qualified and are not shown: this section prints at most 4 per competition, the highest edges first.

### UEFA Europa League

Same European ratings as the Champions League, and **thinner in both directions**: more clubs come from countries with no domestic feed, so more fixtures are declined, and the ones that are priced rest on a scale calibrated mostly by Champions League ties.

| Match | Market | Selection | Bet down to | Edge | Price | Book | Units |
|:--|:--|:--|--:|--:|--:|:--|--:|
| Celtic v Marseille | `total_2_5` | over | -150 | +3.7% | -129 | BetRivers | 1.29 |
| Anderlecht v Sunderland | `total_2_5` | under | -110 | +2.9% | +102 | BetRivers | 1.0 |

- 107 fixture(s) dropped as already kicked off: AC Milan v Benfica, AC Milan v Ferencváros TC, AC Milan v Sunderland, AZ Alkmaar v Hapoel Be'er Sheva, AZ Alkmaar v Juventus, AZ Alkmaar v SK Sturm Graz, and 101 more.
- 1 fixture(s) dropped because their kickoff could not be confirmed from the feed: Rennes v Olympiakos Piraeus.
- 16 fixture(s) left out because a club has no rating in the pool: AZ Alkmaar v Dinamo Zagreb, Besiktas JK v St. Gilloise, Crystal Palace v Sparta Prague, FC Ararat-Armenia v NK Celje, Ferencváros TC v Juventus, Hapoel Be'er Sheva v Celta Vigo, Jagiellonia Białystok v Lyon, Lech Poznań v Torreense, Leverkusen v Salzburg, Lillestrom v Bournemouth, NEC Nijmegen v Benfica, Olympiakos Piraeus v TSG Hoffenheim, PFC Levski Sofia v AC Milan, Rennes v Omonoia FC, SK Sturm Graz v OFI Crete, Sociedad v Viktoria Plzeň.

### UEFA Europa Conference League

The thinnest of the three. Only 24 Conference League ties survive club resolution across five seasons, against 701 for the Champions League — both resolved counts, and together with the Europa League's 143 they are the 868-tie bridge. So this competition contributes almost nothing to the scale it is priced on, and most of its fixtures involve a club the pool cannot rate at all.

| Match | Market | Selection | Bet down to | Edge | Price | Book | Units |
|:--|:--|:--|--:|--:|--:|:--|--:|
| Ajax v Getafe | `btts` | no | +106 | +5.5% | +110 | BetMGM | 1.0 |
| Ajax v Getafe | `total_2_5` | under | -104 | +3.3% | +110 | BetMGM | 1.0 |

- 90 fixture(s) dropped as already kicked off: AGF Aarhus v FC Twente Enschede, AGF Aarhus v KF Egnatia, AGF Aarhus v SC Braga, AS Monaco v FC Nordsjaelland, AS Monaco v SC Freiburg, Ajax v Atalanta BC, and 84 more.
- 15 fixture(s) left out because a club has no rating in the pool: AS Monaco v Lincoln Red Imps FC, Atalanta BC v Mjällby AIF, FC Lugano v Sint Truiden, FC Midtjylland v Hajduk Split, FC Nordsjaelland v KuPS Kuopio, FK Jablonec v FC Iberia 1999, FK Kauno Žalgiris v SC Freiburg, Gent v SK Brann, Inter Club d'Escaldes v AGF Aarhus, PFC CSKA Sofia v FC Thun, Pafos FC v Hearts, Panathinaikos FC v Brighton, Red Star Belgrade v Trabzonspor, SC Braga v KF Egnatia, Universitatea Craiova v FC Copenhagen.

_Fitted but not bet: EFL Cup (Carabao) (0 of 0 fixtures rateable). Their results still bridge the countries in the rating pool — which is most of their value — and they return to the card on their own the run they can price something._


### Due List · goals and assists

Context only: no units, nothing here is a selection, and no edge is shown.

**Anytime goalscorer, over 0.5.** Listed: 10+ Premier League goals last season and a run of league appearances without a goal at the bar his total sets (20+ goals -> 4, 15-19 goals -> 6, 10-14 goals -> 8 straight games).

**Being due has meant scoring less often, not more.** Seasons 2022/23 to 2025/26: listed players had a goal in 18.7% of 380 next appearances, against 28.8% for the same qualifiers when not due (n = 2,270; difference -10.2%, 95% -14.5% to -5.8%). No price-based measurement exists: historical player-prop prices were never bought.

| Player | Team | Opp | Kickoff (UTC) | Last season | Drought (bar) | 1 in N for him | Status | Price |
|:--|:--|:--|:--|--:|:--|--:|:--|:--|
| Harry Wilson | Leeds United | Liverpool | 2026-12-12 15:00 | 10 goals, 28% of apps | 19 (8) | 1 in 484 | — | +475 (DraftKings) |
| Danny Welbeck | Chelsea | Manchester City | 2026-12-12 17:30 | 13 goals, 27% of apps | 16 (8) | 1 in 155 | — | +280 (Fanatics) |
| Viktor Gyökeres | Arsenal | AFC Bournemouth | 2026-12-13 14:00 | 14 goals, 28% of apps | 14 (8) | 1 in 95 | — | +200 (DraftKings) |
| Junior Kroupi | AFC Bournemouth | Arsenal | 2026-12-13 14:00 | 13 goals, 36% of apps | 8 (8) | 1 in 37 | — | not posted |

**1+ assist, over 0.5.** Listed: 7+ Premier League assists last season and a run of league appearances without an assist at the bar his total sets (12+ assists -> 8, 9-11 assists -> 10, 7-8 assists -> 13 straight games).

**Being due has meant assisting less often, not more.** Seasons 2022/23 to 2025/26: listed players had an assist in 10.3% of 448 next appearances, against 17.8% for the same qualifiers when not due (n = 2,484; difference -7.5%, 95% -10.7% to -4.3%). No price-based measurement exists: historical player-prop prices were never bought.

| Player | Team | Opp | Kickoff (UTC) | Last season | Drought (bar) | 1 in N for him | Status | Price |
|:--|:--|:--|:--|--:|:--|--:|:--|:--|
| James Garner | Everton | Brighton & Hove Albion | 2026-12-13 14:00 | 7 assists, 18% of apps | 17 (13) | 1 in 32 | — | +650 (FanDuel) |
| Erling Haaland | Manchester City | Chelsea | 2026-12-12 17:30 | 8 assists, 20% of apps | 15 (13) | 1 in 28 | — | not posted |
| Rayan Cherki | Manchester City | Chelsea | 2026-12-12 17:30 | 12 assists, 27% of apps | 10 (8) | 1 in 24 | — | +165 (FanDuel) |

### How the recommendations have done

- Settled: **238** selections, 102 won, 8 returned the stake
- Staked: 242.31 units
- Profit: **+0.94 units** (+0.4% on turnover)
- Still pending: 9

- Stake returned (void): 8 — counted in the settled total above at zero profit, because a push is a bet

Each selection is scored at the first price a card offered it, and only rows the card staked are counted — a lean carries no stake and is not a recommendation.

**Beyond the Premier League is not in these numbers.** 11 staked selection(s) from that section are on this card. It is graded on a record of its own (`beyond_record.md`): 127 settled, 48 won, 9 returned the stake, -1.87 units. The rule above is stated by stake, so without this line the only way to notice would be to total the card by hand.

This is the only out-of-sample evidence this project has. It will take a long time to mean anything: separating a real 5% edge from zero needs roughly 1,500 settled bets.

### Closing-line check by market

Consensus CLV on each market's picks, judged once it has 50 with a closing price. Cutting or raising a market is your call; this says where the evidence points.

- **All markets together**: **behind the close**, -1.17 points over 184 picks (95% -1.61 to -0.73).
- `corners_1x2`: 31 of 50 picks needed, running -2.98 points, not judged yet.
- `team_total_home_1_5`: 26 of 50 picks needed, running -0.84 points, not judged yet.
- `team_total_away_1_5`: 22 of 50 picks needed, running -2.33 points, not judged yet.
- `1x2`: 21 of 50 picks needed, running -0.86 points, not judged yet.
- `corners_total_10_5`: 19 of 50 picks needed, running +0.66 points, not judged yet.
- `corners_total_9_5`: 19 of 50 picks needed, running +0.09 points, not judged yet.
- `draw_no_bet`: 18 of 50 picks needed, running -0.39 points, not judged yet.
- `double_chance`: 11 of 50 picks needed, running -1.02 points, not judged yet.
- `team_total_away_0_5`: 5 of 50 picks needed, running -2.86 points, not judged yet.
- `btts`: 4 of 50 picks needed, running -0.77 points, not judged yet.
- `team_total_home_2_5`: 3 of 50 picks needed, running -2.58 points, not judged yet.
- `team_total_home_0_5`: 2 of 50 picks needed, running +0.11 points, not judged yet.
- `total_2_5`: 2 of 50 picks needed, running -1.69 points, not judged yet.
- `team_total_away_2_5`: 1 of 50 picks needed, running -0.35 points, not judged yet.

---

Recommendations only. No bet was placed and no settlement was applied.

You get one card a day while the schedule runs, plus a message whenever a run goes wrong. So **a day with no message at all means a run did not happen.**

[Full run summary](https://github.com/cooperross399/epl-betting-lab/actions/runs/48877414347)
