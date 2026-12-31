# Murallas y Estandartes: run
Exit: host can pick it, 3-6 people and bots play start to win; make check + make test pass; many bot games in engine; one full game in real browsers with screenshots looked at; all PRs merged. Report in Spanish.

## Decisions
- Name kept: a web search found no published board game with it (2026-12-31).
- Rules in contracts/murallas.md (code `murallas`). Sibling (seam) told of my needs once: do not repeat.
- Seam sibling thread: mcp:launch:27566e5d7358d08a0ee0ed7dadb86f83617135b1f86a22271076a5988a458a6d
- Wake: scheduled task murallas-seam-wake-1, every 45 min. Delete when the seam PR is watched.

## Running (delegates, wake me when done)
- [x] rules review (codex sol): 10 findings, resolved in the rules
- [x] flat art: PR 7 MERGED. Paint order: landmark, city or ruin, wall. Load with expansionPreload
- [ ] 3D models + painted icons (worktree)
- [ ] painted cards (worktree)
- [x] sounds: PR 2 MERGED. Nobody has listened to it yet (say so in the report)

## Next, unblocked after the rules review
- [~] Spanish texts: draft in .audit/murallas-texts.draft.ts, moves into i18n with the frontend PR
- [ ] art PR(s), sounds PR, rules PR: can land before the seam

## Waits for the seam PR
- [ ] schema + engine: rules, legal, views, soundness, tests; phases/; play/ referee; parity
- [ ] bots + balance (numbers marked † and section 16)
- [ ] server: rooms, clocks, history, replay, spectators, stats, migration
- [ ] frontend: room option (hidden), 2D, 3D, hand, panels, track, die, keyboard, aloud, sounds, help
- [ ] e2e, tools/select-tests, README/AGENTS/docs
- [ ] show the option; full game in browsers with screenshots; make check, make test
- PR 1 (rules): MERGED (squash). Branch feat/expansion-murallas reset on origin/main.
- The PR watch also wakes when ALL checks passed (seen on PR 2): wait for that one before merging.
- Run independent slow checks in parallel in one tool call; scripts of mine finish in about a minute.

## Engine plan (2026-12-31)
- Seam = PR 6 MERGED as 1ef08da. Contract delegate told to rebase onto main. Design of my contract: .audit/contract-design.md
- [~] E1 contract + goods + hooks: DONE on feat/murallas-contract-hooks (1a95cf4, worktree t3-5fc92776-b1519701ebf48ed8), reviewed and accepted. The same delegate now rebases it on the new main (13 conflicts). When it reports: push, PR, merge fast, then start E2, E3, F1
- [ ] then in parallel: E2 engine rules, E3 referee in engine/play (from the contract only, must not read E2), F1 frontend
- [ ] then bots + balance, server/e2e, show the option
- PR 5 (voyages art) and my PR 7 touch the same generated art files: whoever lands second regenerates.
- Caravanas thread (mcp:launch:ded55ecc50ee037af7eb9c8445dbee2d726579b24f480abd3f28d7b86ed1dc7c) lands `feat(expansions): pieces of an expansion go on the board` (`pieces`, `Layer3D` in parts.ts): use it, never build a second one. F1 frontend: panels, texts, hand, layers first; placing after that PR.
- Its engine hooks are on feat/caravanas-engine; my contract delegate uses the same names. Told them about goods in ResourceCounts and CardKind.
- Browser engine size: frontend/e2e/engine.spec.ts allows 150,000 bytes compressed. NEVER raise it. Caravanas lands PR 8 (package engine/browser without bots) and then a module with engine_legal alone (74,727 bytes). Before my engine PR lands: rebase on those, measure, and say the size in the PR. Put this in the briefs of E2 and F1.
- Contract facts for E2/E3/F1: `from` is `origin` in march/new_route; raid_moved {origin, day}; errors, events and impossible states are in contracts/engine.md; functions left are listed in the delegate's reply (branches, city, banners, actions, raid, event_die, candidates, bot); remove murallas_roll_check when the event die exists; measure the size of engine_legal (64 KB) with forced_barter and new_route.
- 44 browser specs of E1 passed only with a 180 s limit on a loaded machine: CI must confirm.
- DISK: 9.9 GB free. ~/.cache/blood/v1/ws has 223 orphaned databases (24 GB) of others: thread 9193008f could NOT be told (it waits on a question to the user); asked the user in my reply of this turn. Mine: /tmp/mur-ws-clean.py deletes only /tmp/mur/ and /tmp/murallas-* ones. Tell delegates to build in ONE folder and not in /tmp snapshots.
- PR 21 (pieces on the board) open; PR 12 merged: the browser loads the legal moves alone.
- PR 21 MERGED (e2c4176): `pieces` and `Layer3D` in features/expansions/parts.ts, docs/ARCHITECTURE.md "Pieces on the board". For F1: keep a spec for corners with two steps (march), a piece on an own city (wall) and a seat without the turn (retreat, yield_city): nobody else has one. Every move about a piece must change the ExpansionView. 3D: list murallas.glb in `Layer3D.files`, add the family to `without` of the other tables in assets/src3d/common/contract.json (tell the 3D art branch when it is integrated).
- E1 = PR 27 MERGED. E2, E3, F1 told to `git rebase --onto origin/main 7fdac26`.
- Started 2026-12-31 ~08:00 from origin/feat/murallas-contract-hooks: murallas-engine-rules-1 (E2), murallas-referee-1 (E3, independent: never show it E2's code before it reports), murallas-screens-1 (F1, flat board and panels; 3D is part 2).
- When E2 reports: PR for it, then send E3 the branch to compare. Then a fresh agent for bots + balance († numbers, section 16). Then server/e2e, 3D screens, show the option.
- Browser module: the spec measures BROTLI under 150,000 (E1 said 141,782 with gzip).
- PR 27: checks failed because assets/pack weighed the whole engine.wasm (306 of 300 KB). Fixed in it: verify.sh builds dist/browser.wasm, pack weighs that, limit lowered to 180 KB gzip. E2/E3/F1 started one commit earlier (7fdac26): rebase --onto when integrating.
- PR 29 on main: expansions load on demand. `isComplete` is gone; the LAST PR adds 'murallas' to `OFFERED` in features/expansions/registry.ts, to COMPLETE in backend rooms/expansions.py, and raises ProtocolVersion (WS-VER-3). `partsOf` only under <WithExpansion>. Nothing outside expansions/murallas/ may import from it. .glb names: murallas or murallas_*. F1 told.
- 3D art = PR 32 MERGED.spec.ts may fail: main is red, theirs). Pictures looked at. Icons: `paintedIcon(.murallas/<name>.)`.
- For the 3D screens: places and die rotations in assets/src3d/murallas/README.md; budget nearly full (low 57 of 60 calls, high 248,500 of 250,000 triangles for 4 players; 6 players NOT measured); the raid's day must also be in words; frontend awards landmark-*/laurel in art/awards.
- 3D limits: murallas 5-6 players high 6450 KB (6416 used).
- FINAL REPORT: one t3_thread_send to 9193008f-073f-49f2-8254-718956e36784 only when complete by "Done means" or blocked: merged PRs, what was proved and how, what is not finished, and a last originality check (name, rule wording, card names/texts/effects, buildings, art, sounds). No progress messages to it.
- main is red since #29 through caravanas.spec.ts: Caravanas fixes it, not me. A failure of that spec in my PRs is theirs: check that it is the same test, wait for their fix and rebase before merging.
- E2 (engine rules) DONE and reviewed: local branch t3/592833d3 in worktree t3-592833d3-cbc2bc0338f0b253, pushed as feat/murallas-engine-rules, rebased on 3cd1c2d. verify.sh runs in the background (log /tmp/mur-verify.log); open the PR now, merge when CI green AND verify green.
- For the balance agent: (1) a full table can stall: cap of 3 in R-RAID-2 or ties in R-RAID-6 must change, prove with long games; (2) hard is not better than medium; (3) marches are rare; (4) landmarks 82-94% of winners, laurels 25-40%, road 69-77%; attacks held 34-40%: raise towards half; (5) 6 players: 158 turns average, 564 longest: shorten; (6) engine_legal up to 60,881 bytes in the richest hand: consider a limit for forced_barter.
- For the server agent: backend count_from_states does not know goods nor Murallas' moves.
- E2 = PR 35 MERGED. murallas-balance-1, murallas-server-1 and the referee started from 1b44e9a (branch feat/murallas-engine-rules before its rebase): `git rebase --onto origin/main 1b44e9a`. F1 from 7fdac26 or later main.
- Started from it: murallas-balance-1 (bots + numbers; may change rules: the referee must follow), murallas-server-1 (rooms, clocks, history, hidden information). Referee told to compare against origin/feat/murallas-engine-rules after committing its own reading.
- Still running: murallas-screens-1, murallas-art-cards-1. Then: 3D screens (fresh agent after F1), whole-game e2e, docs, OFFERED + COMPLETE + ProtocolVersion, full game in browsers, make check + make test, final report.
