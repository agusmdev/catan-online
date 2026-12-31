# Handoff: the flat screens of Murallas y Estandartes

Work in progress. Delete this folder before the pull request.

- Base: `91e989d` (main with PR 35, the engine of Murallas).
- The last whole run of the specs was BEFORE the rebase, without the engine's rules: 34 passed, 13 failed. After the
  rebase nothing has run: no spec, no build. Type check and lint were queued and stopped: run them first.
- `e2e/murallas.spec.ts` was rewritten after that run. Its part "real games" has never run.

## Look at the screens

`cd frontend && bun run dev`, then `/dev/murallas`. Pictures: `mkdir -p /tmp/murallas-shots && ../tools/slot node
../docs/wip-murallas-screens/shoot.mjs ../docs/wip-murallas-screens/shots.json` from `frontend/`, with the dev server
on port 3977 (`bunx vite dev --port 3977`). Do not edit files while it shoots: a reload breaks the page.

## Traps

- `src/i18n/es/*` may not contain a word of `terms.ts` in code, `murallas` included, also as a key or an import. So the
  texts of the game are `wallsGame` in `murallas-game.ts`, out of `t`; specs get them with `later.murallas()`.
- Specs may import only `src/i18n/es` and a few others: lint says so. `.route` is a forbidden property name.
- Numbers of the rules: only in `features/expansions/murallas/rules.ts`. A spec compares them with the `.blood` files.
- In a prepared STATE the phase `discard` has `pending: [seat]`; `owed` is of the VIEW. The wrong one gives `invalid_input`.
- On a loaded machine run `bash e2e/support/stack.sh prebuild` before `bun run test:e2e`, or the build passes its limit.
- `/dev/murallas` answers no move, so a place is asked for again after it was sent: `leave()` in the spec.
