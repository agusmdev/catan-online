# Handoff: "Aguas sin nombre" (code `voyages`)

Written on 2026-12-31, 09:15 (Buenos Aires). You have this file, the repo and the original brief. The brief calls the expansion "Horizontes". Its final name is **Aguas sin nombre**, because "Horizontes" is close to published games. Rule ids are `R-VOY-*`, `O-VOY-*` and `INV-VOY-*`.

## New orders from the user (they replace older ones)

1. The work goes on in a new thread on another machine, a MacBook.
2. **Nothing of an expansion merges to `main` until that expansion is complete.** Integrate in `expansion/voyages` on origin. It is equal to `main` at `3295a48`: I merged nothing into it.
3. The coordinating thread is `9193008f-073f-49f2-8254-718956e36784`. It wants one message when the expansion is complete by "Done means", or when you are blocked, and no progress messages. In it: merged pull requests, what you proved and how, what is not finished, and a last check of originality.

The rest of the brief still holds. Among it: an original game, no deploy, no weaker guard or test, ranked games stay base only, reports to the user in Spanish.

## What is done

All of this is in `main`, and so in `expansion/voyages`:

| Pull request | What |
|---|---|
| #4 | Rules, five scenarios, ten maps: `contracts/voyages.md`. `contracts/voyages.py` proves the maps |
| #5, #26 | Flat art, icons, sounds, the open sea and the shore |
| #13 | `MainButtons`, `Shop` and `SeatNote`, for every expansion |
| #15 | Engine and bots |
| #17 | Server: clocks, statistics, replay, the audit of what is hidden |
| #18 | 3D models |
| #20, #24, #28 | The whole screen on the flat board: silver, shop, voyage, raid, pieces, sea, fleet, missions, cargo overboard, help, sounds, description for screen readers |

**Rooms do not offer the expansion yet.** No pull request of this expansion is open.

## Branches with work that is not in main

| Branch | Head | State |
|---|---|---|
| `feat/voyages-3d-board` | `13cb63bbf6310762ac7e1183fb1db1e551329f93` | On `3295a48`. The 3D board, its sea, and a `wip:` commit. **Broken until you build one file**: see below |
| `feat/voyages-game` | `11013f821d79fc82bb2072d60a12e1ea12880c9f` | On `3295a48`. `e2e/voyages-game.spec.ts` and `e2e/support/by-hand.ts`: two people play by hand in two browsers against two bots. Lint passes. **It has never been run**, and I did not see the result of a type check |
| `feat/voyages-3d-sea` | `f372b46003c64ea65dd48e6d22a1d0360beedb8a` | History only: the 3D work in small steps, before I joined it with main. Its content is in `feat/voyages-3d-board` |
| `handoff/voyages` | this branch | Notes, scripts and pictures. Never merge it |

Older local branches (`feat/voyages-board`, `feat/voyages-server`, `t3/40afbeef`) are on the old machine only. The first two are superseded by what is in main, and the third is contained in `feat/voyages-3d-sea`.

### The 3D board: what to do first

`assets/pack3d --check` said `voyages_shore.glb: shore is also in mareas.glb`: names of nodes must be unique over all families. I renamed ours to `shore_voyages` in `assets/src3d/voyages_shore/build.py`, in `contract.json` and in `Scene3D.tsx`. The build was still in the queue when I stopped, so the two `frontend/public/assets3d/voyages_shore*.glb` still have the old name.

1. Run `assets/pack3d voyages_shore`, then `assets/pack3d --check`.
2. Add `shore_voyages`, `sea_voyages_<size>` and `frame_voyages_<size>` to the list of nodes in `docs/ART3D.md`.
3. Type check. It passed before the rename, on the same code over the flat screen of #28.
4. Run the specs of the 3D board. **None ran since I joined it with the screens of Mareas (#23) and with #28.** The author ran the Voyages specs, the 3D budgets, `board3d` and `look3d` before that, and never `loading3d`, `opening`, `six-players`, `expansion-pieces`, `make test` or the backend suite.
5. Look at it again. The pictures here are from before the join.
6. Have it reviewed. No independent review has read it.

Weak points that its author reported:
- If the 3D table takes more than 4 s to load, the flat board stays until that move is done, because sailing offers its places at once.
- Nobody saw a pale ship or raider that leaves, nor a wharf being placed, in a picture.
- With 6 players on a phone, signs and crews are a few pixels until you zoom in.
- The window glares strongly on the water at the left.
- Measured at the fullest table: 231,422 triangles of 250,000 (large, high), 236,917 (small, high), 74,326 of 80,000 (large, low). Download 5,173 KB of 6,000 (high) and 1,507 of 2,200 (low).

## What is left, by "Done means"

- [ ] **The 3D board**: the list above, then into `expansion/voyages`.
- [ ] **A whole game in real browsers, with pictures that you looked at.** Run the short one first (24 moves, what CI would play): the spec is new, so expect to fix the spec. Then a whole one:
  `VOYAGES_GAME=whole_horizon VOYAGES_GAME_FOLDER=/some/folder`, about 20 minutes on a free machine (a guess from the one of Mareas). `tools-voyages/game.sh` builds first and then plays.
- [ ] **Rooms offer it.** #25 of Mareas (open, head `5640c71`) is the example: `OFFERED` in `frontend/src/features/expansions/registry.ts`, `COMPLETE` in `backend/app/modules/rooms/expansions.py`, `ProtocolVersion` with its examples and `contracts/socket.md` (WS-VER-3), the README, `test_expansions.py` and `expansions.spec.ts`, which name what is offered. Every expansion raises the same version number, so look at what main has when you do it.
- [ ] **`make check` and `make test`, whole.** Never run here from start to end: the machine was too loaded. CI ran only what `tools/select-tests` chose for each pull request.
- [ ] **Docs**: the README does not name the expansion yet. Check AGENTS.md and `docs/ARCHITECTURE.md` too.
- [ ] **Listen to the sounds in a game.** They are wired (`voyages/events.ts`), and nobody has heard them there.
- [ ] **Bots**: strength and length were measured before the engine was joined with those of Mareas and Caravanas (hard against 3 medium won 44 to 55 %, medium against 3 easy 63 to 78 %, 9 to 15 rounds on average). Measure again with `tools-voyages/arena.sh`.
- [x] Whole games of every scenario by bots in the engine. After the join with Mareas, `verify.sh` plays 6 games against a second implementation of the rules (`engine/play/voyages.py`), and 115 agreed before it. 20 games, five scenarios with 3, 4, 5 and 6 players each, passed the strict checks of the server: 18 of them before the join, 2 after.
- [ ] Final report to the coordinating thread.

## Reviews

GPT Sol (`codex` / `gpt-6.2-sol`) reviewed #15, #17, #18, #20, #24, #26 and #28. Every finding is fixed or answered. Two things that no test covers:
- The second tap after cargo goes overboard (`Overboard.tsx`): the fix is reasoned, and a real update between two taps was never played.
- While a raider is being moved the action bar is empty. It is only ugly.

Passed on to their owners, not ours to fix:
- Mareas: the clock of a turn after `steal_at_sea`. They fixed it in #23.
- Caravanas: `caravanas.spec.ts:729` fails now and then, on `main` too (runs 52958078627 and 52959635776).

## Traps

**The machine**
- **`tools/setup-machine` stops on a Mac**: "only Linux on x86-64 is supported". It installs Blood 0.0.23, clang, wasm-ld, node, uv and Blender. For the engine, `engine/verify.sh` falls back to a Docker image when a tool is missing. I do not know whether that image works on Apple silicon. For Blender (`assets/pack3d`, `render.sh`) you need another way.
- Rendering the two flat pages took 14 minutes each here. They are done: do not render them again without need.
- `tools/slot --help` is not help: it queues a command called `--help`.
- On a loaded machine Playwright gives up after 120 s while the site builds. Run `e2e/support/stack.sh prebuild` first, as `tools/whole-game` does.
- `vite dev` wants port 42069 for its devtools. With another one running, start it with `E2E_RUNNER_PID=1`. The first load of a page can take a minute.

**CI**
- `checks` and `e2e` are **not** required checks, and they found real mistakes. Wait for all of it, not for "required checks passed".
- A pull request with conflicts gets no CI at all.

**The code**
- Generated: `contracts/*.json` types, `frontend/src/lib/engine/contract.ts`, `frontend/src/lib/art.ts`, `engine/contract/*`, `voyages/rules.json`, `tables.blood`. Never let prettier touch `rules.json` or `voyages/dev/*.json`.
- Examples in `contracts/examples/engine`: `View/voyages_N` must be the view of `State/voyages_N`, and `NewOutput` the answer to its `NewInput`. `tools-voyages/harvest.py` makes them that way. Then run `tools/contracts`.
- Limits in the schema come from the maps. A roll can produce on 6 hexes here. The base limit of 3 made the server refuse real games.
- Words in `i18n/terms.ts` are shared: a new one may flag texts of other expansions (`i18n.spec.ts`, "no other text spells a game word by hand"). `tools-voyages/words.ts` checks it in a second.
- `partsOf()` works only under `<WithExpansion>` since #29. What other files import of our folder goes to every page: only `board/names.ts` imports `voyages/hex-name`.
- In `Overboard.tsx` all buttons get a new key when any cargo changes. Do not make that key narrower: a second tap would throw away the cargo of another ship.
- `blood lint` fails on a public function that only tests use.
- `adviser.py` in `feat/voyages-game` is a copy of the one in #25. `by-hand.ts` holds what `mareas-game.spec.ts` has too, so one of them should use the other in the end.

## In this branch

- `tools-voyages/`: my scripts. **Their paths are those of the old machine**, and some read `/tmp/voyages-look/views` or `/tmp/voy-eng`. The comments at the top say what each does. The useful ones: `stage.sh` (engine/verify.sh in parts), `strict.py` (games through the strict checks of the server), `voy-look.mjs` (pictures of the game screen in a real position), `game.sh`, `words.ts`, `harvest.py`. In `3d/` are those of the author of the 3D board.
- `tools-voyages/TODO.md`: my running notes. Older lines are out of date. Where they differ, this file is right.
- `pictures/`: the flat screen and the 3D table as they looked today.
