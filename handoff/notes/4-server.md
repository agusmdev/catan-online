# Server and its tests

Branch `wip/murallas-server`, SHA a3ca8026839feba171299194ffe68954bab729d8: e716a6c (fix) and a3ca802 (tests, `wip:`) on 1b44e9a. **The fix and most tests never ran.**

One change in the server, `backend/app/modules/play/clocks.py`: `retreat` stops the clock of the turn, as the robber does. Before, a march that displaced a banner gave the active player a whole new clock. `contracts/socket.md` (WS-CLOCK-3) and `docs/ARCHITECTURE.md` say so. No migration, no model changed, `murallas` is not in `COMPLETE`.

| State | Tests |
|---|---|
| Passed, before the fix (17) | `test_murallas.py`: rooms for 3 to 6, changing a room, refusals (fixed board, 2 or 7 players, ranked), a raid gives everybody a clock, separate clocks in `sack`, time back after a chase, a 7 after a sack with goods, restart during `sack` and `retreat`; time-out, leaving and coming back only for `retreat` |
| Failed before the fix, not run again | `test_the_turn_gets_its_time_back_after_a_retreat`, both cases |
| Never ran | the rest of `test_murallas.py` (time-outs of 7 phases, leaving in `sack`, pauses of bots, statistics, replay), all of `test_murallas_games.py`, `test_bots_play_murallas_to_the_end`, `test_a_sack_and_a_retreat_wait_for_people_in_both`, the edited `test_expansions.py` |

What the test code does: `murallas.py` builds rare positions (checked against the engine); `count_from_states` counts goods, toll, barter, landmarks, laurels and ruins from the states alone; `audit.py` swaps the hidden cards of others and wants the same view; `whole_games.py --murallas` plays audited games. The whole game of murallas in `test_expansions.py` was taken out for the stricter one.

Left: run the two clock tests, then what never ran, then the suites that share the changed helpers (whole_games, replay, bots, play_processes, spectators, clocks, expansions, voyages, mareas, caravanas); in `backend/`: `uv run python -m tests.e2e.whole_games --murallas --games 100`; durations of the new tests; `make check`, `make test`.

Found elsewhere: no engine error. `contracts/examples/engine/State/murallas_retreat.json` is a position that the engine never writes: seat 1 must act and has no legal move. Fix the example; do not start a server game from it.

Traps: `retreat` never came up in 19 games of bots, only the built positions cover it. The fixture `past` searches up to 40 seeds for a game with landmarks, laurels and ruins: other bots may need more. Use `--show-capture=no`.
