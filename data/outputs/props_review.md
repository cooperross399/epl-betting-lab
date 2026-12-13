# Props review: anchoring to the books, replayed on bought prices

Held-out window: 2026-04-01 onward. Correction fitted before it. Outcomes priced: 13812 (7156 held out). One flat unit at the best bettable price; a void returns the stake.

Overround measured before the split (one-sided prices): `player_goal_scorer_anytime` x1.700, `player_shots_on_target` x1.757.

## Every rule

| Rule | Bets | Settled | Won | Price expected | Units | ROI | 95% interval |
|:--|--:|--:|--:|--:|--:|--:|:--|
| card today (raw, 8%) | 17 | 12 | 2 | 2.7 | -3.20 | -26.7% | -124.6% to +71.3% |
| anchored, bar 2.0% | 2 | 1 | 1 | 0.2 | +4.00 | +400.0% | - |
| anchored, bar 3.5% | 0 | 0 | 0 | 0.0 | +0.00 | - | - |
| anchored, bar 5.0% | 0 | 0 | 0 | 0.0 | +0.00 | - | - |
| anchored, bar 8.0% | 0 | 0 | 0 | 0.0 | +0.00 | - | - |

## By price band

| Rule | Band | Settled | Won | Price expected | Units |
|:--|:--|--:|--:|--:|--:|
| card today (raw, 8%) | minus price | 1 | 0 | 0.5 | -1.00 |
| card today (raw, 8%) | +200 to +500 | 8 | 2 | 1.8 | +0.80 |
| card today (raw, 8%) | +501 and longer | 3 | 0 | 0.4 | -3.00 |
| anchored, bar 2.0% | +200 to +500 | 1 | 1 | 0.2 | +4.00 |

## By market

| Rule | Market | Settled | Won | Units |
|:--|:--|--:|--:|--:|
| card today (raw, 8%) | `player_goal_scorer_anytime` | 4 | 0 | -4.00 |
| card today (raw, 8%) | `player_shots_on_target` | 8 | 2 | +0.80 |
| anchored, bar 2.0% | `player_shots_on_target` | 1 | 1 | +4.00 |

## Every held-out outcome by price band (bet or not)

| Band | Outcomes | Won | Best price implied | Model said |
|:--|--:|--:|--:|--:|
| minus price | 475 | 196 | 293.1 | 184.5 |
| +100 to +199 | 459 | 123 | 188.0 | 118.1 |
| +200 to +500 | 1767 | 256 | 417.1 | 242.1 |
| +501 and longer | 2778 | 102 | 219.0 | 113.7 |

No rule here demonstrates an edge: an interval that includes zero is no demonstrated edge, and separating a real one from zero takes about 1,500 bets.
