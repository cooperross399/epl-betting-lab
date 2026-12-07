# Closing-line review

Cooper, 2026-12-07: "do all 5". Consensus CLV is the de-vigged closing consensus minus the implied probability of the price taken, in points; negative means the close says the price was worse than fair. Best-price CLV compares best price to best price. No rule here is evidence of an edge.

## The card's own picks, replayed

| rule                                            |   picks |   clv_mean |   clv_low |   clv_high |   best_price_clv |
|:------------------------------------------------|--------:|-----------:|----------:|-----------:|-----------------:|
| card as it ran                                  |     184 |      -1.17 |     -1.61 |      -0.73 |             0.27 |
| card, taken at the earliest captured price      |     184 |      -3.62 |     -4.35 |      -2.89 |           nan    |
| CLV gate (20+ picks, interval below zero)       |     173 |      -1.04 |     -1.49 |      -0.59 |             0.38 |
| anchored, bar 0.0%                              |     176 |      -0.89 |     -1.3  |      -0.48 |             0.46 |
| anchored, bar 0.0%, plus gate                   |     168 |      -0.86 |     -1.28 |      -0.44 |             0.52 |
| anchored, bar 2.0%                              |     124 |      -0.2  |     -0.66 |       0.26 |             0.95 |
| anchored, bar 2.0%, plus gate                   |     122 |      -0.22 |     -0.69 |       0.25 |             1    |
| anchored, bar 3.5%                              |      46 |       0.42 |     -0.23 |       1.07 |             1.78 |
| anchored, bar 3.5%, plus gate                   |      46 |       0.42 |     -0.23 |       1.07 |             1.78 |
| anchored, bar 5.0%                              |      18 |       0.33 |     -0.67 |       1.33 |             2.18 |
| anchored, bar 5.0%, plus gate                   |      18 |       0.33 |     -0.67 |       1.33 |             2.18 |
| anchored, bar 7.0%                              |       1 |      -0.97 |    nan    |     nan    |             0    |
| anchored, bar 7.0%, plus gate                   |       1 |      -0.97 |    nan    |     nan    |             0    |
| no fair price at pick time (cannot be anchored) |       0 |     nan    |    nan    |     nan    |           nan    |

## By market (anchored at a 5.0% bar; this run predates the 3.5% choice)

| market              |   picks |   clv |   best_price_clv |   clv_if_earliest |   kept_at_0.050 |   kept_clv |
|:--------------------|--------:|------:|-----------------:|------------------:|----------------:|-----------:|
| corners_1x2         |      31 | -2.98 |            -1.21 |             -5.62 |               0 |     nan    |
| team_total_home_1_5 |      26 | -0.84 |             0.68 |             -1.93 |               0 |     nan    |
| team_total_away_1_5 |      22 | -2.33 |            -0.68 |             -3.01 |               0 |     nan    |
| 1x2                 |      21 | -0.86 |             0.11 |             -0.58 |               0 |     nan    |
| corners_total_9_5   |      19 |  0.09 |             2.41 |             -5.2  |               8 |       0.33 |
| corners_total_10_5  |      19 |  0.66 |             2.09 |             -6.16 |               8 |       0.83 |
| draw_no_bet         |      18 | -0.39 |             0.33 |             -2.59 |               0 |     nan    |
| double_chance       |      11 | -1.02 |             0.36 |             -4.35 |               0 |     nan    |
| team_total_away_0_5 |       5 | -2.86 |            -2.44 |             -3.88 |               0 |     nan    |
| btts                |       4 | -0.77 |             0.63 |             -2.49 |               0 |     nan    |
| team_total_home_2_5 |       3 | -2.58 |            -1.37 |             -3.03 |               0 |     nan    |
| team_total_home_0_5 |       2 |  0.11 |             0.85 |             -2.54 |               0 |     nan    |
| total_2_5           |       2 | -1.69 |            -0.47 |             -4.28 |               2 |      -1.69 |
| team_total_away_2_5 |       1 | -0.35 |            -0.54 |             -1.53 |               0 |     nan    |

## 1X2 on Football-Data's history (old ratings, with CLV)

| block        | rule               |   bets |   roi_pct |   ci_low_pct |   ci_high_pct |   ladder_units |   ladder_risked |   clv_points |
|:-------------|:-------------------|-------:|----------:|-------------:|--------------:|---------------:|----------------:|-------------:|
| rule seasons | card               |    384 |      4.35 |        -10.9 |          19.2 |          13.23 |          319.07 |       -0.36  |
| rule seasons | anchored, bar 0.0% |    580 |     -1.73 |        -14.3 |          11   |           1.26 |          451.46 |       -0.262 |
| rule seasons | anchored, bar 2.0% |    109 |     -4.34 |        -32.7 |          26.7 |          -3.39 |           84.09 |       -0.327 |
| rule seasons | anchored, bar 3.5% |      0 |    nan    |        nan   |         nan   |         nan    |          nan    |      nan     |
| rule seasons | anchored, bar 5.0% |      0 |    nan    |        nan   |         nan   |         nan    |          nan    |      nan     |
| rule seasons | anchored, bar 7.0% |      0 |    nan    |        nan   |         nan   |         nan    |          nan    |      nan     |
| held out     | card               |    160 |      0.32 |        -23.7 |          25.4 |           0.3  |          119.69 |        0.165 |
| held out     | anchored, bar 0.0% |    261 |      9.51 |        -11.4 |          30.7 |          14.06 |          182    |        0.157 |
| held out     | anchored, bar 2.0% |     29 |     -5.72 |        -66.3 |          54.7 |          -1.11 |           18.31 |       -0.314 |
| held out     | anchored, bar 3.5% |      0 |    nan    |        nan   |         nan   |         nan    |          nan    |      nan     |
| held out     | anchored, bar 5.0% |      0 |    nan    |        nan   |         nan   |         nan    |          nan    |      nan     |
| held out     | anchored, bar 7.0% |      0 |    nan    |        nan   |         nan   |         nan    |          nan    |      nan     |

## Bought 2025/26 draw-no-bet, double chance and BTTS

| rule               |   bets |   roi_pct |   ci_low_pct |   ci_high_pct |   ladder_units |   ladder_risked |
|:-------------------|-------:|----------:|-------------:|--------------:|---------------:|----------------:|
| card               |    215 |     -2.21 |        -20.3 |          18.3 |          -5.26 |          201.81 |
| anchored, bar 0.0% |    282 |      4.87 |        -11.4 |          22.1 |          15.92 |          263.47 |
| anchored, bar 2.0% |     98 |     -7.52 |        -31.5 |          19.5 |          -3.59 |           82.2  |
| anchored, bar 3.5% |      3 |     28.17 |       -100   |         107   |           1.07 |            3.29 |
| anchored, bar 5.0% |      0 |    nan    |        nan   |         nan   |         nan    |          nan    |
| anchored, bar 7.0% |      0 |    nan    |        nan   |         nan   |         nan    |          nan    |

## Notes

- Live: 321 archived cards, 887,494 feed rows, 184 captured picks.
- Picks with a fair price at pick time: 184.
- Picks with a model probability on file: 184.

