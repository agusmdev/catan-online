# The independent referee

Branch `wip/murallas-referee`, SHA 3615cb5f4f218b4e7fb85192d0b2c26f86920b2e: 8 commits on 1b44e9a. The most finished of the five. **The engine of PR 35 and the referee agree in every game compared.** `engine/play/murallas/`, Python against the real exports, bytes against bytes; described in `engine/README.md`, "Random games of Murallas".

| Check | Result |
|---|---|
| Finished engine | no difference in 10 games (6,702 moves), in 42 games of seeds 121 to 163 (33,721 moves) and in seed 163 after a fix of the player |
| 240 games | not finished |
| `verify.sh` with the engine without rules | passed. The random player changed afterwards |
| `verify.sh` with the finished engine | stopped before the games |
| Faults planted in copies of the referee | 81 of 81 found, before the last change of the player |
| Situations worked out by hand | 28 of 28 |

No engine error was found. Still unclear in the contract, to be written down: base moves such as `build_road` in `sack` and `retreat` (reading: R-TURN-3; the first error table of engine.md does not name these phases); the default of the robber with two deserts when he stands on one (reading: the other desert; not probed); the same proposal again (reading: legal).

Left: follow R-MWIN-3 and `points_to_win` (from the contract, see 3-balance.md); the 240 games; `verify.sh`; at least ten faults planted in a scratch copy of the engine. Not covered: the bots as players, the impossible states of engine.md.

Commands (after the build line of `engine/verify.sh` for `dist/libengine.so`): `python3 engine/play/murallas/main.py run 1 240 --cores 2 --show`, `... run 1 20 --go-on`, `... faults --cores 2`, `python3 engine/play/murallas/hand_made.py`.

Traps: change the referee from the contract, never from the engine. `faults.py` finds its lines by exact text in `referee.py` and `sight.py`. A change of `player.py` changes all games: prove the faults again. One game in five stops at 1,500 moves with no winner, which is no failure. Give a long run its own library with `ENGINE=`, because `verify.sh` overwrites `dist/`.
