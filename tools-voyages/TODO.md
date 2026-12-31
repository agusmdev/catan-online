# Aguas sin nombre (code `voyages`): state of the work

Exit condition: rooms offer the expansion (`isComplete`, `COMPLETE`, ProtocolVersion), every scenario played by bots in
the engine, one full game in real browsers with screenshots looked at, `make check` and `make test` pass, all PRs merged.

## Merged
#4 rules, #5 flat art + icons + sounds. Siblings: #6 seam, #8 Caravanas engine, #9 points of an expansion.

## Open
- #13 slots: MERGED.
- Engine: PR #15 MERGED 2026-12-31. Tools: `stage.sh PART..` runs engine/verify.sh in parts; `strict.py SEED I..` plays games
  through the server's strict checks (ENGINE_LIBRARY_DIR=/tmp/voy-eng with 1/libengine.so and its .sha256).
  For every PR: merge only when all of CI is green. `checks` and `e2e` are not required checks, and both found real mistakes.
- Server #17 and 3D models #18: MERGED 2026-12-31.
  For the 3D wiring: own water file for 51/65 hexes (about 1 MB left), outlines.json, lights at night, cargo shown in the fleet panel.
- Told the thread of Mareas (27566e5d) about #15, the clock of `steal_at_sea` and the count of pack3d. It says when sea and Guide land.
- Panels: PR #20 (branch feat/voyages-panels), watched. DO NOT MERGE before a full review by GPT Sol: round 1 stopped half way, its quota
- Pieces: draft PR #24, watched, branch feat/voyages-pieces (3decf46, on top of #20, main checkout). tsc passes. Looked at: voyage, setup, raider, panel for building.
  Sailing sends the right move. #14 is in main; #29 too: #20 = 25b66b5 (one commit), #24 on top of it (worktree ~/.cache/voyages-work/pieces). After #20: rebase --onto origin/main 25b66b5, out of draft, Sol, CI.
  Known gaps: every sea hex is called "mar" for a screen reader; the page under the board is the island of the base game until the sea is in
  and #23 gives `flat.page` and `flat.Shore`; the action bar is empty while a raider is moved.
- 3D board: child "Aguas sin nombre: tablero 3D" (task voyages-scene3d-1, own worktree, started from 01627a4). Its last step waits for #23.
  To look at the flat screen: views for the acting seat are made by engine_view into /tmp/voyages-look/views (see voy-look.mjs).
- Sea: PR #26 (58f040c), watched, worktree ~/.cache/voyages-work/sea. Looked at. Waits for CI and Sol. After #23: `flat.page` and `flat.Shore` in
  voyages/index.tsx (shallows for every charted hex that is not sea, then shore, both under the tiles).
- #15, #17, #18, #20, #24, #26, #28 MERGED: engine, server, art, the whole flat screen. #23 (Mareas) too.
- 3D board: child done, looked at. Branch feat/voyages-3d-board in worktree t3-40afbeef-393bb15b7146e3c6, two commits on a303b49 (= main 3295a48):
  the board and the sea. Node of the shore renamed to shore_voyages (names are unique over all families): rebuild running. Then pack3d --check, tsc,
  rebase --onto origin/main a303b49, Sol, PR. The child says: specs loading3d, opening, six-players, expansion-pieces not run.
- Whole game: branch feat/voyages-game on main (main checkout): `game.sh short|SCENARIO FOLDER`. Short one running (/tmp/voyages-look/game-short), then
  `game.sh whole_horizon /tmp/voyages-look/game-whole`, look at the pictures, PR of the spec (by-hand.ts; adviser.py is also in #25).
- Then: release PR like #25 of Mareas (OFFERED, COMPLETE, ProtocolVersion, README, tests that name the offered ones).
- Mareas says: #23 (waits for #14 and #21) adds `flat.page(board)`, `flat.Shore`, `Scene3D.stage(board)`, `pieces.instead`; `Guide` comes with #14.
- Whole flat screen: draft PR #28 (CI only, watched; on cf11a3f all green but one locator of my spec, fixed), branch feat/voyages-fleet (main checkout) = pieces + merge of origin/feat/mareas-screens (#23, holds #14) + sea + my commit
  "WIP voyages: page, fleet, missions, help, sounds" and later ones. tsc passes, looked at (r-*.png in /tmp/voyages-look/panels): sea, shores, Status,
  Guide, RoomGuide, describe, sounds, Overboard. When #14 and #23 are in main: new branch from main after #20/#24/#26, cherry-pick only MY commits
  after the merge (resolve2.py has the resolutions of the shared files), PR, Sol.
- #29 (main): code of an expansion loads on demand. `isComplete` is gone: 'voyages' goes into OFFERED of registry.ts. `partsOf` needs `<WithExpansion>`.
  A .glb is ours if it is called `voyages` or `voyages_...`. Outside our folder only names.ts imports hex-name.
- Then: Scene3D of the child, one whole game in browsers (tools/whole-game), names in i18n/es/sound.ts, README/AGENTS/docs, flip isComplete +
  COMPLETE + ProtocolVersion (see how #25 of Mareas does it).
- Board: `feat/voyages-board` (commits 1a38c77, a69f989 on top of old server commit a83de57) -> cherry-pick on new main.
  Waits for `pieces` PR of Caravanas (branch feat/expansion-pieces) and Mareas's art (page with sea, shallows, shore) and `Guide`.

## Next, in order
1. Screens: pieces (wharf, ship, load, sail in two steps, found, raider, first ship in setup_road), fleet panel, silver
   shop, guide, keyboard, aloud, hide development/longest road/army/city, pages for frames of 51 and 65 hexes.
2. 3D: child "modelos 3D" (branch feat/voyages-3d-models) -> own PR, then Layer3D.
3. Sounds: load pack `voyages`, cues, texts in i18n/es/sound.ts.
4. Tutorial or help; e2e spec voyages.spec.ts; select-tests; README, AGENTS, docs.
5. Whole game in browsers with screenshots; flip isComplete.

Caravanas may add one more slot: a panel for the state of the table that belongs to nobody.
Tools: schema.py, harvest.py (examples), arena.sh (balance), verify-local.sh, all in ~/.cache/voyages-work.
Delete at the end: branches voyages-*-before, voyages-backup, worktree slots, the scheduled task.

## Final report (asked by the coordinating thread, 2026-12-31 07:30)
One message with t3_thread_send to 9193008f-073f-49f2-8254-718956e36784, only when complete by "Done means" or when blocked and I cannot go on alone.
No progress messages. Contents: merged PRs; what I proved and how; what is not finished; a last check of originality (name, rule wording,
scenario names, premises, maps, peoples, missions, art, sounds: our own, no copy of a published product).
Main is red since #29 because of a test in caravanas.spec.ts: Caravanas fixes it, not I. A red caravanas.spec.ts in my CI is that one: look, do not fix.
