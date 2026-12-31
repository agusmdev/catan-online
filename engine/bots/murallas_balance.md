# Balance of Murallas: work in progress

Notes of 2026-12-31, for whoever goes on. Base: `1b44e9a` (`feat/murallas-engine-rules`). Delete this file when section 16 of `contracts/murallas.md` has the final numbers.

**The new bot and arena pass `blood check` and nothing else: they were never built or run, and no test ran.** All numbers below are of the code of the base commit.

## Measured at the base commit

Margins are 95%, with a game as the unit. Medium bots alone, unless it says otherwise. The seed is the one of `dist/arena`.

| | 3 players | 4 | 5 | 6 |
|---|---|---|---|---|
| Games, seed | 150, 1 | 200, 1 | 80, 1 | 60, 1 |
| Turns: average, 95% under, longest | 68.4, 91, 104 | 79.5, 112, 191 | 139.5, 188, 263 | 150.9, 226, 392 |
| Moves, average | 336 | 450 | 554 | 649 |
| Attacks in a game, held | 4.9, 40% | 5.7, 44% | 5.0, 30% | 5.5, 44% |
| Winners with settlements | 74% | 86% | 81% | 88% |
| with landmarks | 96% | 88% | 85% | 76% |
| with laurels | 38% | 40% | 26% | 28% |
| with the longest road | 80% | 71% | 70% | 78% |
| First player wins | 58 of 150, 39% ± 7.8 | 54 of 200, 27% ± 6.2 | 19 of 80, 24% ± 9.3 | 18 of 60, 30% ± 11.6 |

The base game, medium bots alone, seed 1, for the aim "1.3 to 1.6 games of the base game":

| | 3 players | 4 | 5 | 6 |
|---|---|---|---|---|
| Games | 100 | 200 | 60 | 40 |
| Turns, average | 70.7 | 76.6 | 122.2 | 139.1 |
| Moves, average | 275 | 334 | 388 | 468 |
| Winners with the longest road | 66% | 52% | 62% | 48% |

So a game of 4 has 1.04 times the turns and 1.35 times the moves of the base game. The aim is 100 to 123 turns, or 434 to 534 moves.

| Strength, 4 players | Wins (chance is 25%) |
|---|---|
| hard among three medium, 200 games, seed 3 | 45, 22.5% ± 5.8 |
| hard with `route_value=1700 ore=0 ports=100 contested=50` among three medium, 400 games, seeds 11 and 12 | 117, 29.3% ± 4.5 |

The numbers that make `hard` in the base game are wrong here: they value the longest road at 900 of 2,000.

Action cards played in a game of 4 (200 games, seed 1): road_crew 2.6, masons 3.2, good_seam 3.1, new_route 0.9, full_kilns 3.1, market_day 4.5, toll 3.6, forced_barter 3.4, town_feast 3.6, caravan 3.7, alarm_bell 2.0, levy 4.5, ambush 2.5, scouts 1.6, safe_conduct 1.6. Marches: 0.1.

`engine_legal`, 4 games of 6 players: the longest real answer had 44,124 bytes and 363 moves. With the richest hand that `sizes` builds it was 58,752 bytes and 522 moves, and 0 of 2,097 places passed 64 KB. No need for limits of `forced_barter` is shown yet, but 4 games are few.

Time of `engine_bot`: 137 us at the median and some 4 ms at p99, on the clock of a machine with a load of 30. That is no measurement of processor time. `times` in the arena is meant to give one.

## Changed so far, not measured

- **R-MWIN-3, new.** Before: 14 points win, for ever. Now each attack after the 8th lowers that by 1. Why: a full table could stall. Six faces `forced_march` in a row bring an attack whatever anybody plays (12 days against the 6 that the three `scouts` can take back), and nobody ever has fewer than 2 points, so at most 20 attacks end every game. The 8 (`MURALLAS_PATIENCE`) is a first guess.
- `points_to_win` in `MurallasView`, so that no screen works it out. Schema, examples and generated types are done. `engine/play` and any referee must follow the rule.
- No other number or rule changed.
