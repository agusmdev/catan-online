# Bots and balance

Branch `wip/murallas-balance`, SHA ea79f4c56fdf40736029e4e95fd898f4f919bbe4, one `wip:` commit on 1b44e9a. Its own notes with all tables: `engine/bots/murallas_balance.md` there. **It passes `blood check` and nothing more: never built, run or tested.** All numbers were measured on 1b44e9a, before the change.

**One rule changed, not measured.** R-MWIN-3 (new): each attack after the 8th lowers the points to win by 1. Reason: a full table could stall for ever. Nobody ever has fewer than 2 points, so 20 attacks end any game at the latest. The 8 is a guess (`MURALLAS_PATIENCE` in `murallas.blood`). `MurallasView` has a new key `points_to_win`. The referee and the screens must follow both.

| Medium bots, base | 3 | 4 | 5 | 6 |
|---|---|---|---|---|
| Games | 150 | 200 | 80 | 60 |
| Turns (base game) | 68 (71) | 80 (77) | 140 (122) | 151 (139) |
| Moves (base game) | 336 (275) | 450 (334) | 554 (388) | 649 (468) |
| Attacks held | 40% | 44% | 30% | 44% |
| Winners with landmarks | 96% | 88% | 85% | 76% |
| with laurels | 38% | 40% | 26% | 28% |
| with the longest road | 80% | 71% | 70% | 78% |
| First player wins | 39% ± 7.8 | 27% ± 6.2 | 24% ± 9.3 | 30% ± 11.6 |

Aims not reached: attacks held about half; a game of 4 at 1.3 to 1.6 times the turns of the base game (now 1.04, in moves 1.35); landmarks and road less of a must; the first seat with 3 players.

Levels on the base: hard wins 22.5% ± 5.8 among three medium (chance is 25%); with `route_value=1700 ore=0 ports=100 contested=50` 29.3% ± 4.5. Medium against easy: not measured. New bots are written and never ran: own numbers for hard and medium, banners for laurels, marches that cut a rival's road, offers of goods.

Left: build the arena, tests, fix; the bots of the base game must play exactly as before (`bot.blood`, `bot_plan.blood` were refactored); prove that games end with `dddd` (only pass), `gggg` (only defend), `rrrr` (random) and mixes; tune levels, then numbers; players who ignore something: `shun=N` (1 works, 2 fair, 4 watch, 8 banners, 16 walls, 32 cards, 64 road); time of `engine_bot` with `times` (README: 0.1 ms median, 0.8 ms p99, 1.5 ms at most); tests for R-MWIN-3; `engine/phases/murallas.blood` still assumes 14 points; section 16 of the contract; delete `murallas_balance.md`; `verify.sh`, `tools/contracts --check`, `engine/generate --check`, size of the browser module.

`forced_barter` as a limit in `engine_legal`: no need shown. Largest answer of a real game 44,124 bytes, richest hand 60,881.

Repeat, in `engine/`: `blood build engine.arena.main --release -o dist/arena`, then `../tools/slot --light python3 bots/series.py hmmm 400 --seed 1 murallas`. `x` is hard and `y` medium with the numbers you name, for example `xmmm 400 --seed 1 murallas glory=150`. `series.py` never ran to the end. For the base numbers: `dist/arena mmmm 200 1 murallas` on 1b44e9a.

Traps: `bot_choose` needs the style of `expansion_bot_style`. A refused offer made twice in a turn fails the arena, so offers of goods are the last move of a turn.
