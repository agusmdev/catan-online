# Screens, first part (flat board and panels)

Branch `wip/murallas-screens`, SHA 9cfccbd8eb0b4a62b8a361e7dc5632cf3d46606a, one `wip:` commit on main 91e989d (PR 35). Finer history from before the rebase: `wip/murallas-screens-history`. The author's own notes and the screenshot script are in that branch in `docs/wip-murallas-screens/` (delete that folder before the work is finished).

**Nothing was checked since the rebase onto the real engine**: no type check, lint, build or spec.

- Against a real engine, before the rebase and on the engine without the moves of Murallas: two specs passed (a city in the first round, a player trade with goods). No move of Murallas was ever driven against the real engine.
- Only over the examples of the contract (`/dev/murallas`), looked at in pictures of 360, 740, 768 and 1440 px: goods in the panels, banners, walls, ruins, landmarks, event die, recruit, march in two steps, sack, retreat, the city for a landmark, the tab of the branches, action cards with their dialogs, the strip and the sheet of the raid.
- Last run of specs, before the rebase: 34 passed, 13 failed. Nine were answered with changes that never ran. Four are open: three in `expansions.spec.ts`, and the layout test of Murallas at 768 and 1440 px.
- `e2e/murallas.spec.ts` was rewritten after that run: its part with real games and the test that compares numbers with the engine never ran.
- Conflicts were resolved in 15 shared files: read `Table.tsx`, `hand-state.ts`, `Place.tsx` and `PlayerPlate.tsx` first.

Left: rebase; type check, lint, the specs `murallas expansions i18n guards` and those of the shared panels, `make check`; real games with bots (`UNFINISHED_EXPANSIONS=true`), also with 5 and 6 players, large text and replay; `paintedIcon('murallas/<name>')` in place of the plain icons; prove in the build that a base game loads no code of Murallas; `/dev/sonidos?pack=murallas` (its picture was blank); split the commit.

Weakest: long names of action cards are cut in the hand on a desktop, and the third branch is partly below the fold at 1440 x 900.

Traps: files in `src/i18n/es/*` may not contain a word of the game, not even `murallas`. Numbers of the rules live only in `murallas/rules.ts`. A prepared discard needs `pending`, not `owed`, or the engine answers `invalid_input`. On a loaded machine run `bash e2e/support/stack.sh prebuild` before the specs. Pictures in `handoff/proof/screens/`: `360-dia-sala` is blank, `1440-dia-cambio` was still loading.
