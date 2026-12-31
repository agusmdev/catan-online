# Handoff: Murallas y Estandartes

State of 2026-12-31, when the work moved to another machine. You have the original brief, this branch (`handoff/murallas`) and the repository. This branch is only for reading: never merge it.

**In one line:** the rules, the engine with a simple bot, the contract, the sounds, the flat art and the 3D models are on `main`; the screens, the server tests, better bots, the referee and the painted cards are unfinished branches; the 3D scene and the last steps are not begun. Nobody can choose the expansion in a room yet.

## Orders of the user that changed the brief

These reached this thread through the coordinating thread.

1. **Nothing of the expansion merges to `main` until it is complete.** The integration branch is `expansion/murallas` on origin. At this moment it is equal to `main` (3295a48). Merge the branches below into it, keep it close to `main`, and open one pull request to `main` at the end.
2. The work goes on on another machine, in a new thread.
3. One message to the coordinating thread, only when the expansion is complete by the "Done means" list or when you are blocked. It gives: merged PRs, what was proved and how, what is not finished, and a last check of originality (name, rule wording, card names, texts and effects, buildings, art and sounds are our own and copy no published product).
4. Report to the user in Spanish.

## On main already

| PR | What |
|---|---|
| #1 | `contracts/murallas.md`, the rules |
| #2 | `murallas.mp3`, 19 sounds, and sounds in packs |
| #7 | flat art: cards, icons, board sprites; `expansionPreload('murallas', density)` |
| #27 | contract, goods as cards of a hand (`CardKind`), hooks in the base rules |
| #32 | 3D models, painted icons (`paintedIcon('murallas/<name>')`), awards |
| #35 | all rules in the engine, the phases explored, a simple bot |

From others and in use here: #6 (shared seam), #21 (`pieces` and `Layer3D` in `features/expansions/parts.ts`), #29 (the code of an expansion loads on demand). Read `docs/ARCHITECTURE.md`, "Expansions" and "Pieces on the board", first.

## Branches with unfinished work

| Branch on origin | SHA | Stands on | State | Notes |
|---|---|---|---|---|
| `wip/murallas-referee` | 3615cb5 | 1b44e9a | nearly done, agrees with the engine | `handoff/notes/5-referee.md` |
| `wip/murallas-server` | a3ca802 | 1b44e9a | one fix and many tests, most never ran | `handoff/notes/4-server.md` |
| `wip/murallas-balance` | ea79f4c | 1b44e9a | a new rule and new bots, only type-checked | `handoff/notes/3-balance.md` |
| `wip/murallas-screens` | 9cfccbd | 91e989d | flat board and panels, nothing checked since the rebase | `handoff/notes/1-screens.md` |
| `wip/murallas-screens-history` | e88393f | older | the same work in fine commits, for reference | |
| `wip/murallas-painted-cards` | 85f9ce9 | 10895d0 | 18 of 21 cards, the three backs are missing | `handoff/notes/2-painted-cards.md` |

1b44e9a is the first version of PR 35, before its squash. Move those three with `git rebase --onto origin/expansion/murallas 1b44e9a <branch>`. The other branches on origin with `murallas` in their names (`feat/...`) are merged and finished.

## What is left, in this order

1. **Referee** onto the integration branch. Run the 240 games and `engine/verify.sh`. It guards everything after it.
2. **Server.** Run what never ran, fix, then the suites that share the helpers.
3. **Bots and numbers.** Build, test and measure. Decide on R-MWIN-3 (each attack after the 8th lowers the points to win by 1): it is the answer to the stall below, not yet measured. When a rule or a number changes, change contract, engine, tests, referee and screens together. Then fill in section 16 of the contract.
4. **Screens, first part.** Checks, then real games with bots. Put `points_to_win` of the view in.
5. **Painted cards.** The three backs first, then the weak ones, then the proof sheets. Then use them in the hand of the 3D table.
6. **3D scene**, not begun: `Layer3D` with banners, walls, ruins, landmarks, the raid on its track, the event die, movement of the pieces, the ghost while placing. Places and the turns of the die: `assets/src3d/murallas/README.md`.
7. **Whole games in real browsers**: `tools/whole-game` or a spec, at least one full game, with screenshots that you look at; 3 to 6 players, phone and desktop, day and night, a spectator, the replay.
8. **Docs**: README (a line in the intro), AGENTS, `engine/README.md`, `tools/select-tests`, `assets/LICENSES.md`.
9. **Offer it**, last: `'murallas'` in `OFFERED` of `features/expansions/registry.ts`, in `COMPLETE` of `backend/app/modules/rooms/expansions.py`, and a higher `ProtocolVersion` (WS-VER-3).
10. `make check` and `make test`, one PR to `main`, green CI, merge, final report.

## "Done means", item by item

| Demand of the brief | State |
|---|---|
| A host can choose it, 3 to 6 people and bots play from start to win | no: hidden, and no person has played it |
| Second tier of goods, three branches, landmarks, decks, event die, banners, raid, walls | in the engine; the screens for them are unfinished |
| Hidden cards never leave through `engine_view` | proved in the engine and by the referee; the audit over the real socket is written and never ran |
| Bots that use everything with sense | the one on main is simple: `hard` is no better than `medium`, and it hardly marches |
| Many full games by bots in the engine | yes: 1,160 games, all with a winner, no illegal move. Repeat after any change of the numbers |
| Clocks for every new decision, history, replay, spectators, statistics | the seam carries them; tests partly ran |
| 2D board and panels | written, unchecked |
| 3D board | models only |
| Sounds | made. **Nobody has listened to them**: `displace` is the most doubtful. Not played in a game on main |
| Help, screen reader, keyboard | written in the branch of the screens, unchecked |
| A full game in real browsers with screenshots looked at | no |
| `make check` and `make test` pass on the whole | no |
| All PRs merged | six merged, the rest as above |

## Open findings

- **Stall.** With every branch, banner and wall at the maximum no landmark can move, and a tie of the best defenders gives no laurel. An early bot got stuck in about 1 of 200 games of 6. It must be impossible by the rules, not only avoided by our bots.
- **Numbers.** The defence holds 30 to 44% of the attacks, the aim is about half. 76 to 96% of the winners have a landmark and 70 to 80% the longest road. With 3 players the first one wins 39% ± 7.8.
- **Contract.** Three places to write down: see `5-referee.md`. The example `State/murallas_retreat.json` is a position that never happens.
- **3D budget.** An estimate for a full table of 4: 248,500 of 250,000 triangles, and at the low level 57 of 60 draw calls. 6 players: not worked out. Measure first.
- **On a phone with 6 players** a button covers day 3 of the raid track: the day must also be there in words.
- **Flat art**: the grey of the citadel is close to that of a wall, and the inner lines of the brown ruin barely show.
- **Originality.** A reviewer (gpt-6.2-sol) said of the first draft that the whole came too close to *Cities & Knights*. Since then: 4 levels with other costs, landmarks that can be sacked, walls that count for the defence and take a sack, an event die with six different faces, a day track of 6, laurels with a limit, ruins, our own 15 cards. The brief itself asks for the general scheme. Look at it once more at the end, and do not tune numbers towards those of a published game.
- **Privacy.** `assets/src3d/cards/fetch.py` on main sends the project's codename in its User-Agent to Poly Haven. Make it neutral, as `devcards` is in the branch of the painted cards.

## Traps

- `contracts/*.schema.json` changes go through `tools/contracts` and `engine/generate`. Never edit generated files, and after a conflict make them again. Files in `frontend/src/i18n/es/` may not contain words of the game: they come from `terms`.
- The browser module has limits: 150,000 bytes with brotli (`frontend/e2e/engine.spec.ts`) and 180 KB with gzip (`assets/pack --check`). It had 110,744 with brotli. Never raise them.
- `assets/pack --check` also weighs a local `frontend/.output`: an old build there makes it fail.
- Every folder in which Blood builds leaves about 100 MB in `~/.cache/blood/v1/ws`, and `blood cache prune` does not see it. Build in one worktree, not in copies in `/tmp`.
- CI: a selected test run is not the whole suite. `caravanas.spec.ts`, "a tap that comes just after a sale…", failed once by its timing in PR 35. It belongs to the thread of Caravanas.
- The notes `handoff/notes/murallas.todo.md` are the diary of this run: some lines are out of date. This file wins.
- The tools of this repository were used on Linux. On a Mac nothing was tried: look at `tools/setup-machine`, `tools/slot` (`flock`, `nproc`, `realpath`) and `engine/toolchain` first.

## What is in this branch

| Path | What |
|---|---|
| `handoff/notes/` | one file for each unfinished branch, the design of the contract, the first draft of the Spanish texts, the diary |
| `handoff/proof/` | pictures: `screens/` (over examples, before the last rebase), `3d/`, and the flat art |
| `handoff/painted-cards-work/` | helper scripts and logs of the renders |
| `handoff/scripts/` | screenshot script, a runner for the server tests |

Left on the old machine and not needed: raw renders in `~/.cache/comarca-art3d/murallas/final/` (480 MB; `back-frame.npz` there saves the most time for the backs).
