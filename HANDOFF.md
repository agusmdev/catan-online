# Handoff: Caravanas y Fronteras

Written on 2026-12-31, when all work moved to another machine. This branch (`handoff/caravanas`) is only for reading: do not merge it. The product branch is `expansion/caravanas`.

**In one line:** the expansion can be played in every scenario on the flat board and on the 3D board, and it is hidden from players. What is missing is one fix, whole games by people in browsers, and the change that offers it.

## The order that holds now

Nothing of an expansion goes to `main` until that expansion is complete. Everything goes to `expansion/caravanas`. Never force-push it. This replaces the older rule "merge each PR to main when its gate passes".

## Branches

| Branch | SHA | What it is |
|---|---|---|
| `expansion/caravanas` | `0061317` | Same as `main` at that moment: all merged work, with the 3D board (#33) |
| `fix/sheet-of-the-bar` | `737b18c` | PR #37, base `expansion/caravanas`: a press in a sheet gets lost. **Not merged** |
| `probe/lost-sale` | `7621f37` | PR #36, a draft with base `main`: the test of #37 six times **without** the fix. Never merge it. Close it when #37 is merged |
| `test/whole-game-caravanas` | `e586b38` | Work in progress on `b8bea56`, 8 commits behind `main`: people play whole games. No PR yet |
| `handoff/caravanas` | this one | This file, scripts, pictures, the log of the first duel |

Old branches of merged PRs are on origin too. `feat/caravanas-engine` and `feat/expansion-caravanas` have only history from before the squash merges.

## What is done and on `main`

| PR | What |
|---|---|
| #3 | Rules: `contracts/caravanas.md`, IDs `CF-*` |
| #8, #12 | Engine and bots; the file for the browser has only the legal moves |
| #9 | Server: rooms for two, points of an expansion in the statistics |
| #16, #19 | Flat art, icons, cards and sounds; 3D models |
| #14, #21, #30 | The screen on the flat board, pieces on a place of the board, and the corrections of an independent review |
| #29 | The code of an expansion loads only in its games and rooms |
| #31, #34 | The first press after a game opens is not lost any more, and the tests press once |
| #33 | The 3D board |

Shared parts came from siblings: #6 (seam), #13 (slots), #20, #23.

### Proved

- **Engine:** bots played every scenario and variant to the end with no illegal move (280 games, then 240 after a redesign, on this machine). `engine/verify.sh` runs a checker of whole games. Native and browser engine agree.
- **Screen:** `frontend/e2e/caravanas.spec.ts` makes each kind of move once, as a person against bots on the real server, and more for refusals, a lost line, the clock in a bid, 5 and 6 seats. `caravanas3d.spec.ts` looks at each piece in 3D. Both were green in CI on the merged heads.
- **`main`:** the whole suite passed by hand on `ad2e98b` (run 52953022924). It has not run as a whole since.
- **Looked at by a person's eye (mine):** flat board at 390, 844 and 1440 px, by day and by night, with 6 players; 3D for coast, workshops, mills with 6 at night, duel and fair. Some are in `handoff/pictures/`.

## What is left, by "Done means" of the brief

1. **Merge #37** into `expansion/caravanas`, after its proof (below). Then close #36.
2. **Whole games by people in real browsers**, with pictures that somebody looks at. This is the largest gap: nobody has played a scenario to its win yet. See below.
3. **Offer it.** The model is Mareas' #25 (`feat/mareas-release`). Change: `COMPLETE` in `backend/app/modules/rooms/expansions.py`; `OFFERED` in `frontend/src/features/expansions/registry.ts`; `ProtocolVersion` in `contracts/socket.schema.json`, then `tools/contracts`, `protocol=` in `play/service.py` and `PROTOCOL` in `lib/socket/machine.ts`; the sentence of WS-VER-3 in `contracts/socket.md`; `test_expansions.py` and `expansions.spec.ts`, which say what is offered; the README. The version is 2 on `main`. Mareas raises it to 3, so whoever lands second takes the next number.
4. **Tutorial and help.** The help exists in the game, in the room and in the replay (`Guide`, `RoomGuide`). The tutorial at `/aprender` teaches only the base game. Decide whether that is enough: the brief says "tutorial/help".
5. **`make check` and `make test` as a whole.** Neither ran as one command. CI ran their parts.
6. **A last check of originality** (name, wording of rules, scenario names, premises, maps, cards, art, sounds). `contracts/caravanas.md` was written for it, but nobody did a final pass.
7. **Final message** to the coordinating thread: merged PRs, what was proved and how, what is not finished, and the originality check.

## The lost press (#37)

**Seen:** `caravanas.spec.ts` "a tap that comes just after a sale sells nothing at the new price" failed now and then, in CI runs 52957539029, 52958078627 (on `main`) and 52959635776. "Vender" had no `aria-disabled`, it was pressed, and nothing was sent.

**Cause:** the sheet of the fair is opened by a button inside `ActionBar`. On the page it is a portal, but React sends its events through the bar. The guard of the bar against double taps (`usePressGuard` in `frontend/src/features/game/settle.ts`) therefore judged presses in the sheet. After a sale the legal moves change, the name of the set of buttons (`shows`) changes with them, and the bar begins its half second one frame after the button in the sheet. In that frame the button says yes and the bar throws the press away. In all three traces the press came 520 to 530 ms after the new price.

**Ruled out by measuring:** that `send` in `Table.tsx` drops it while the engine works (the engine takes 1 ms, 17 at most, 72 samples), and that `setTimeout` fires early (never, 40 samples).

**Fix:** the guard ignores events whose target is not inside its own box.

**How to prove it:** the test now presses at the moment when `aria-disabled` goes away. Without the fix (#36, run 52961773105) all six rounds should fail; with it (#37, run 52961780757) it should pass. **Both runs were still going when this was written, so the fix is not proved yet:** read them first. Run `trade-robber.spec.ts` too: it has the double taps that the guard is for.

## Whole games (`test/whole-game-caravanas`)

`tools/whole-game --expansion caravanas:lanterns:chronicles,harbour_guild --screens phone,desktop --players 4`. Each game also has a referee (`expansions/caravanas-rules.ts`) that works out the rules again from their document, and a watcher that compares what each screen says with the view.

- **Referee:** no complaint about 17 games of engine bots, over all seven scenarios. With one number changed in an event it noticed in nearly every case.
- **The API gives the expansion to the room**, because the page does not offer it yet. The host then picks the scenario, variants and players by hand.
- **First duel** (chronicles, a desktop and a phone): 44 moves by two people with no refused move, then it was stopped for the handoff (`handoff/duel1.log`). The first try failed at the door: the socket did not connect within 10 s at load 35.
- **18 false alarms at move 0**, all of one kind: before anything is built, the reader of the screen took the wrong list. The correction in `screen.ts` (lists by their heading) was written in the last minute. It was **not type-checked and not run**.
- **To do:** put the branch on `expansion/caravanas` with #37 in it; type-check; play all seven scenarios to the win on phone, tablet and desktop, with the variants spread over them, one with 5 or 6 seats, one on the 3D board, one with `--trouble lines`; correct what they find, each with a test; open the PR with base `expansion/caravanas`.

## Open points of reviews

- The independent review of #14 had 12 findings. All are corrected (#30, and #29 for the download). Nobody reviewed #30 and #33 but me.
- The code of the merged screen was reviewed by Opus. Two tries with codex/gpt-6.2-sol hung in "starting" for an hour, so no second model has seen it.
- #33: the pale fair by night at the high level was never looked at. The leak test timed out once here at 90 s on the crowded machine, and passed in CI in 10.8 s.
- Six wagons on one corner in 3D: high land can hide a part of the fifth and sixth.
- Sounds were measured and never heard by anybody. Most in doubt: `raiders`, `beacon`, `mill`. Listen at `/dev/sonidos`.
- `keyboard.spec.ts` still has a helper that presses until it works, on purpose: it presses controls that change their meaning.

## Known, and not of this expansion

- **Scripts and styles weigh 799 KB, and the limit in `assets/pack --check` is 700.** It was 751 KB before any expansion. CI does not see it, because that job has no build. The limit was not raised. A person has to decide: make the game lighter, or change what is measured.
- The high level of the 3D table has a limit of its own for Caravanas (6,400 KB, and 7,100 for 5 and 6), because the table of 5 and 6 leaves only 90 KB of its 6,000. The low level keeps the common limit.
- `test_whole_games.py`, fixture `short_game`: it can end before a refused bluff. A flake from before.

## Traps

- **Only `build` and `lint` are required checks.** Wait for all of them: twice today the browser specs were red with the required ones green.
- **Put the branch on its base before a merge, and let CI run again.** Git once joined two branches without a conflict and left an import twice.
- **A press that gets lost is not a flake until proved.** Two of today's "races in the test" were bugs of the page. Do not add a press that repeats.
- `partsOf` works only under `<WithExpansion>`. A new page that shows a game, a replay or a room needs one.
- What a file outside `features/expansions/caravanas/` imports of that folder goes to every page.
- Every move about a piece must change the `ExpansionView`, or the page does not know that it is done.
- Generated files come from `engine/generate` and `tools/contracts`. On a conflict take either side and generate again.
- Our 3D raider is `coast_raider`: Voyages has a ship called `raider`.
- Rebuilding `caravanas.glb` in Blender takes about 11 minutes. The rename to `coast_raider` was made in the scripts and in the baked file, without a new bake.
- `playwright test` waits 120 s for its server. On a slow machine run `e2e/support/stack.sh prebuild` first.
- Never `git stash` here, never `tools/land`, never touch production.

## In `handoff/`

- `scripts/`: how the pictures were taken (`look.ts` flat, `pictures.mjs` and `shoot3d.mjs` in 3D, `six.py` for 6 players), one spec or one whole game (`session.sh`, `play.sh`), bots against bots (`arena.sh`), and the referee on games of bots (`tryref.ts`, `selfplay.py`). They have paths of the old machine at the top: change those.
- `duel1.log`, `pictures/`, and `todo-of-the-old-thread.md`, the running notes.

Not saved, because CI or a script makes them again: the other pictures (about 190 MB in `/tmp/cv` of the old machine, which is memory and goes with a restart), traces and builds.
