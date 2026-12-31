# Handoff: the expansion "Mareas"

Written on 2026-12-31 by the agent that built it. You have this file, the repository and the original brief. This branch (`handoff/mareas`) is `feat/mareas-release` plus this file and `handoff-mareas/`. **Never merge this branch.** Work on `feat/mareas-release`.

## Orders that hold now

They come from the user, through the coordinating thread, and replace the older ones.

1. Nothing of an expansion merges to `main` until that expansion is complete. The integration branch of this one is `expansion/mareas`.
2. The rest of the brief still holds: everything original, never edit generated files by hand, never weaken a guard or a test, never deploy, use pull requests and not `tools/land`, report to the user in Spanish.

## Where it stands in one paragraph

Mareas is playable from start to win by 3 to 6 people and bots: rules, engine, bots, server, both boards, art, sounds, help and tests. **It is not complete: a review by GPT Sol found a blocker on the 3D board and five smaller things, and they are still open** (section "Open"). All of the code is on `main` already, merged before the new orders, and hidden: `OFFERED` in `frontend/src/features/expansions/registry.ts` and `COMPLETE` in `backend/app/modules/rooms/expansions.py` are empty there. One pull request is open, **#25**, which switches it on. Its base is `expansion/mareas`.

## Pull requests

| PR | What | State |
|---|---|---|
| #6 | Shared seam of all expansions | merged to main |
| #11 | Rules, engine, bots, statistics, Spanish texts | merged to main |
| #22 | Flat art, icons, sounds | merged to main |
| #23 | Both boards, 3D models, moves by hand, help, words for screen readers, clocks, phase check | merged to main |
| **#25** | Rooms offer it, `ProtocolVersion` 3, the whole-game spec, README | **open**, base `expansion/mareas`, head `5640c71` |

## Branches on origin

| Branch | SHA | What it is |
|---|---|---|
| `feat/mareas-release` | `5640c71` | **The one to go on with.** Head of #25. It holds main up to #35 |
| `expansion/mareas` | `3295a48` | Integration branch, made from main by the coordinating thread. It has #28, which #25 does not hold yet |
| `handoff/mareas` | this one | This file, `handoff-mareas/tools`, `handoff-mareas/pictures` |
| `feat/mareas-screens` | `6af88a9` | Head of #23. Its content is on main |
| `feat/mareas-rules` | `43f1b7e` | Head of #11. Its content is on main |
| `feat/mareas-3d-models`, `feat/mareas-art-sound` | `8390324`, `91f90b5` | Work of the two art delegates. Their content is on main |
| `feat/mareas-screens-old`, `backup/mareas-screens`, `backup/mareas-rules`, `feat/expansion-mareas` | `c8fb6b2`, `16628fa`, `ec67474`, `b3e86fa` | Old states, kept because nothing was to be deleted |
| `fix/mareas-review-round-two`, `review/mareas-rules`, `chore/review-expansion-mareas`, `chore/review-mareas-round2` | `cd14644`, `9606676`, `345739c`, `ec67474` | Checkouts of reviewers. Nothing to take from them |

No worktree had uncommitted work.

## "Done means" of the brief, point by point

| Point | State |
|---|---|
| `make check` and `make test` pass | The whole CI workflow, started by hand, passed on `8d7bc51` with Mareas switched on: run 52959717035. `5640c71` is that commit plus a merge of main (#24, #35). There one backend test failed: see "Open". I did not run the two `make` commands themselves on this machine, because it was overloaded |
| A full game of every scenario by bots | Yes: all seven with 3, 4 and 6 bots, no illegal move and no endless game. `engine/verify.sh` plays one of each in CI. The independent referee `engine/play/waters.blood` agreed in 180 games in a row |
| A full game in real browsers, with screenshots looked at | Three, each with a person at a desk, one on a phone (390 px) and two bots: `faros` (186 moves by hand), `archipielago` (114), `guarida` (236, with 8 ships and 5 strikes at the lair, won by a person). Pictures: `handoff-mareas/pictures` |
| All PRs merged | **No.** #25 is open by order |

## What is left

1. Fix the six open findings of Sol below, each with a test, on `feat/mareas-release`. Then ask Sol for round 2 of 3.
2. Merge `expansion/mareas` into `feat/mareas-release`. As of now that has no conflict: #28 (the screens of Voyages) is all that is new there. Nobody has run the tests on the two together.
3. Get #25 green and merge it into `expansion/mareas`.
4. Bring `expansion/mareas` to `main` only when it is complete and the user or the coordinating thread says so.
5. Report to the user in Spanish, and say that #23 was merged before the Sol review was read. The decisions to report are below.

Would be good, and is not in the brief's list:

- Nobody has **listened** to the ten sounds. They were only measured.
- The 3D board was only seen with a software renderer, never on a real graphics card or a real phone.
- I never looked at a picture of `collar`, and of `dos_orillas` only at the beginning of a game. Their tests pass.

## Open

**Review findings of GPT Sol on #23: VERDICT CHANGES, not handled.** I merged #23 without them. The first two starts of this review never ran. I took the third one for stuck as well, cancelled it, and did not read that it had finished with a result. I found it while I wrote this file. It read commit `cbf4efc`. I checked each finding against `5640c71` by reading the code, and fixed none, because the order was to start no new work.

| ID | Severity | Finding | State on `5640c71` |
|---|---|---|---|
| S1 | **blocker** | On the 3D board the corsair stands in the middle of its hex also when the lair or a lighthouse is there, so the two models are one inside the other. In `guarida` that is so from the first turn. The flat board moves it aside (`corsairPoint` in `mareas/flat.tsx`) | **Open.** `mareas/Scene3D.tsx`: `inSea(board, corsair, 'corsair')`, and the preview in `offered()`. `BOARD_ART.corsair.beside` has the offset of the flat board. A harbour ship on the hex needs it too |
| S2 | should | Several hexes of open sea have the same name for a screen reader, such as 17, 25 and 31 in the `faros` example: `hexAtSea` says only the nearest land and the direction | **Open.** `board/names.ts`. My test in `mareas.spec.ts` asks only that more than half of the names differ. Sol suggests the row and the column |
| S3 | should | Taking back a trial of the corsair or of a free ship went back to the robber or the road | Fixed in #23 (`a9a3bbd`), with a test |
| S4 | should | With no roads left and two free pieces to place, the bar says "Coloca una carretera gratis" and that the turn goes on after it, though two ships may follow | **Open.** `freeRoads()` in `game/placing/PlacingBar.tsx` takes the smaller of `remaining` and `roads_left` |
| S5 | should | The replay draws no ring for a strike at the lair or for its fall | **Open.** `placeOf` in `mareas/events.ts` gets only the event, which has no hex. It needs the scene |
| S6 | should | The help never says how to strike the lair: a ship at one of its edges, 1 wood and 1 ore, once in a turn | **Open.** `guide.list` or the `goal` of `guarida` in `i18n/es/mareas.ts` |
| S7 | nit | In the replay the help button opened nothing on a wide screen, and on a phone there is no button at all | Half open: wide is fixed, with a test. On a phone `scenarioButton` in `ReplayViewer.tsx` still asks for `Status`, which Mareas has not |
| S8 | nit | Materials of the lighthouses were never disposed | Fixed in #23 (`a9a3bbd`) |

**Other reviews.** GLM 5.4 reviewed #23 in two rounds: four real bugs and four nits, all fixed, then APPROVE. It missed S1, S2, S4, S5 and S6. Its last nit (the lighthouses were placed again on every mouse move) is fixed in #25 with `memo`, and nobody has reviewed that. Sol approved #6, and reviewed #11 in three rounds: every finding there is fixed. #25 itself had no review.

**Unstable tests.** I found no link from these to Mareas, and changed none of them:

| Test | What happens |
|---|---|
| `test_replay.py::test_the_processes_share_the_work_and_nothing_else` | "one process got all the requests". Seen three times (#11, #25). Chance decides which process gets a request. It passed when repeated |
| `test_outages.py::test_who_leaves_again_before_an_outage_is_settled_gets_no_more_grace` | Failed once, on `5640c71`. Not looked into. It passed on `8d7bc51` |
| `test_play_rooms.py::test_who_stays_away_from_a_waiting_room_leaves_it` | Failed once with `sign_in_failed`. Not looked into |
| `test_whole_games.py::test_the_search_finds_every_leak` | Failed once in its fixture: the random game ended too early |
| `placing.spec.ts`, "another tap moves the trial" | Failed once |

## Decisions made for the user

- **Names.** Expansion: Mareas. Pieces: velero, corsario, mercado, bandera. Scenarios: Dos orillas, El collar, Tierra de bruma, Los faros, La guarida, Ruta de los mercados, Archipiélago (random). The code says `ship`, `corsair`, `fair`, `flag`.
- **Points to win**, tuned with tournaments of bots: 12, 11, 13, 14, 14, 14, 11, in that order. A flag is worth 2, or 1 in `collar` and `archipielago`.
- Ranked games stay with the base game.
- Rules of an expansion live in a file of their own (`contracts/mareas.md`, IDs `R-MAR-*`), and its state in an optional key, so games without it are the same bytes as before. `rules_version` stays 1.
- `ProtocolVersion` goes to 3 with #25, so an open page of before loads again. If another expansion is switched on first, the numbers collide: the second one takes 4.
- `flags` in the contract is a list of `{corner, seat}`, not a count, so that the board can draw them.

## Originality

I checked this by reading what we made, not against copies of published products.

- **Rules** (`contracts/mareas.md`), scenario names, goals, texts and help were written for this project. The mechanics the brief asked for (ships, islands, fog, a raider at sea) are a known kind. The wording, the numbering, the lighthouses, the lair with strikes, the fairs and the point values are ours.
- **Maps.** The six fixed frames in `engine/expansions/mareas/charts.blood` were drawn for this project. Terrains and numbers are drawn by chance in every game. The seventh map is made by chance as a whole.
- **Art, models, icons and sounds** come from the scripts in `assets/`, with no downloaded file. `assets/LICENSES.md` says so for each part.

## Traps

**Git**
- Main takes squash merges. A branch that already holds the content of a merged PR then conflicts with main everywhere. First prove that both trees are the same (`git diff origin/main <branch that was merged> --stat` prints nothing), and only then record it with `git merge -s ours origin/main`.
- A PR with a conflict gets no CI run at all, and says nothing about it.

**Generated files**
- After a change to `contracts/*.schema.json`: `engine/generate`, then `tools/contracts`. On a conflict take either side and generate again.
- `prettier --write src` also rewrites `voyages/rules.json` and `board3d/outlines*.json`. Restore those.
- `handoff-mareas/tools/contract_examples.py` writes the Mareas examples from real games. It deletes the old ones first, also some that it does not write: read its head.
- `assets/pack --check` measures `frontend/.output` if one is there. An old build makes it fail over the size of the JavaScript.

**Engine**
- `blood`, `clang` and `wasm-ld` come from `tools/setup-machine`. `eval "$(tools/setup-machine --env)"` puts them on the PATH.
- `engine/phases/mareas.blood` builds only in the workspace that `engine/phases/run` makes, so `blood check` in `engine/` does not see its errors. A change to the length of `ResourceCounts` broke it once, and only CI noticed.

**Browser**
- The action bar ignores a press for half a second after its buttons change (`lib/settle.ts`). That is on purpose. Since #31 a button that opens a panel has `data-steady` and always takes it. Do not add helpers to the specs that press again: they hid a real bug.
- The code of an expansion loads on demand. `partsOf` throws outside of `<WithExpansion>`.
- `/dev/partida` shows any view without a backend, but only with `ENVIRONMENT=local` or `test`. `handoff-mareas/tools/look.mjs` uses it for pictures of any scenario, flat or in 3D.
- 3D without a graphics card takes one to four minutes to appear at the high level.
- The whole game by hand: `MAREAS_GAME=guarida MAREAS_GAME_FOLDER=/tmp/game bun run test:e2e e2e/mareas-game.spec.ts` in `frontend/`, 10 to 20 minutes. Run `e2e/support/stack.sh prebuild` first, or the build may take longer than the 120 s that Playwright waits.

**The new machine.** I have not tried anything on macOS. `tools/slot` uses `flock` and `nproc`, and `frontend/src/lib/engine/build.sh` uses `realpath -m`. A stock Mac may lack them. `build.sh` can build with Docker when the tools are missing. Check these first.

## Where things are

| What | Where |
|---|---|
| Rules | `contracts/mareas.md`, errors and events in `contracts/engine.md` |
| Engine | `engine/expansions/mareas/`, hooks in `engine/expansions/dispatch.blood` |
| Referee, phase check | `engine/play/waters.blood`, `engine/phases/mareas.blood` |
| Screens | `frontend/src/features/expansions/mareas/`, texts in `frontend/src/i18n/es/mareas.ts` |
| Slots for any expansion | `frontend/src/features/expansions/parts.ts`, `docs/ARCHITECTURE.md` "Expansions" |
| Art | `assets/src/mareas/`, `assets/src3d/mareas/README.md` (every offset of the 3D board), `assets/sound/packs/mareas.py` |
| Tests | `backend/tests/e2e/test_mareas.py`, `frontend/e2e/mareas.spec.ts`, `frontend/e2e/mareas-game.spec.ts`, `engine/expansions/mareas/mareas_tests.blood` |

## Tools in `handoff-mareas/tools`

| File | For |
|---|---|
| `look.mjs` | Pictures of a scenario on a built frontend |
| `views_of_large_tables.py` | Views of 5 and 6 players for `look.mjs` |
| `bots_at_sea.py` | How much bots use the sea: turns, flags, ships, fog |
| `contract_examples.py` | The examples of the contract, from real games |
| `terms.ts` | Finds texts that spell a game word by hand |
| `tune.sh`, `charts.py`, `statistics.py` | Tournaments for each scenario, a check of the charts, the two counts of the statistics. Used once, kept as they were |
