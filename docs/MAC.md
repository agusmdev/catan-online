# Work on a Mac

For a Mac with Apple silicon. The tools and tests of this repo are made for Linux, so on a Mac they run in a small Linux machine of their own (Ubuntu 24.04 on ARM64, made with [Lima](https://lima-vm.io)). Edit and use git on the Mac; run every check through `tools/mac`. Linux and CI do not use any of this.

## Start

```bash
tools/mac setup      # once for the whole Mac, about 80 s, more with a slow line. Safe to repeat, and needed after a Playwright upgrade
tools/mac COMMAND    # runs it in the folder where you are, inside the machine
```

`setup` needs no sudo. Everything is in `~/.local/share/comarca-mac`, the pinned tools inside the machine, and the download of Ubuntu in `~/Library/Caches/lima`. Docker Desktop is not used: the machine has a Docker of its own.

The machine sees two folders of the Mac, at the same paths: the main checkout and `~/.t3/worktrees/<name of the main checkout>`. A worktree somewhere else is not there. Set `COMARCA_WORKTREES` before the first `setup` for another folder.

In a new worktree run this first:

```bash
tools/mac bash -c 'cd frontend && bun install --frozen-lockfile; cd ../backend && uv sync --locked'
```

**Never run `bun install`, `uv sync` or `uv run` on the Mac itself in these folders.** `node_modules` and `.venv` hold programs for Linux, and one of the Mac would replace them. If it happened, delete both and run the line above again.

## The checks

Always through `tools/slot`: see the next section. Times are of a MacBook with an M2 Pro (12 cores, 32 GB), 2026-12-31.

| What | Command | Alone |
|---|---|---|
| Engine | `tools/mac tools/slot engine/verify.sh` | 54 s |
| Static checks | `tools/mac tools/slot make check` | 35 s |
| Backend suite | `tools/mac tools/slot make test-backend` | about 9 min, from its parts |
| One file of it | `tools/mac tools/slot bash -c 'cd backend && uv run pytest tests/e2e/test_mareas.py'` | |
| One of its four parts | `tools/mac tools/slot bash -c 'cd backend && uv run pytest --shard=1/4'` | 2 to 2.5 min |
| Browser suite | `tools/mac tools/slot make test-e2e` | about 20 min, from its parts |
| Some specs | `tools/mac tools/slot bash -c 'cd frontend && bun run test:e2e mareas'` | |
| One of its eight parts | `tools/mac tools/slot bash -c 'cd frontend && bun run test:e2e:part 1/8 --output=test-results/part-1'` | 2 to 3 min |
| Backup and restore | `tools/mac tools/check-restore` | 130 s |
| One whole game by people in browsers | `tools/mac env WHOLE_GAME_FOLDER=$PWD/frontend/test-results/game tools/whole-game --players 3`. Without the folder its pictures stay in the machine. It takes its own turns: no `tools/slot` | 5 to 15 min |
| Contracts | `tools/mac tools/contracts --check` | 6 s |
| Art and sounds | `tools/mac assets/pack --check`, `assets/pack3d --check`, `assets/packsound --check` | 1 to 4 s each |
| Which tests a change needs | `tools/mac tools/select-tests` | 1 s |

**The whole suites are fastest in parts**, started at the same time: the slots let through as many as fit. Both suites together take 9 minutes that way, with `engine/verify.sh` and `make check` beside them. Two rules for parts:

- Before parts of the browser suite, make the build once: `tools/mac bash -c 'cd frontend && e2e/support/stack.sh prebuild'`. Give each part its own `--output`, or one deletes the pictures of the other's failures.
- After all parts of the backend suite, check the coverage of the routes: `tools/mac bash -c 'cd backend && uv run python -m tests.e2e.guards'`.

A variable of the Mac does not go along. Write it into the command: `tools/mac env SHOW=1 python3 engine/play/voyages.py 1 5`.

## Take turns

`tools/slot` works as on Linux, for all worktrees together, because all of them run in the one machine. With its 10 processors it gives 4 slots, and 3 lanes for `--light`. `tools/room` waits for memory **of the machine**. A command without `tools/slot` slows the tests of the others until they fail.

A command ends in the machine too when you stop it on the Mac, also with `kill -9`, and gives its slot back.

## Look after the machine

| | |
|---|---|
| `tools/mac status` | Is it on, its free memory and disk, the size of Blood's builds |
| `tools/mac stop` | Turns it off and gives its memory back to the Mac. The next command starts it again (some 10 s). Look first that nobody has tests running |
| `tools/mac clean` | Deletes what Blood keeps of folders that are gone |

**Blood's builds.** Blood keeps 70 to 210 MB in `~/.cache/blood/v1/ws` for every folder and `--slot` in which it built, and `blood cache prune` does not see them. A worktree that ran every check has 15 of them, 1.6 GB. Each new build of the server's library leaves 123 MB more, because it builds in a folder that is then deleted. `tools/mac` deletes those of folders that are gone, once an hour and with `clean`. So:

- Remove a worktree when you are done with it (`git worktree remove`): its 1.6 GB go within the hour.
- Do not copy the engine to other folders to build it there.
- To delete all of them, while nobody builds: `tools/mac bash -c 'rm -rf ~/.cache/blood/v1/ws'`. The next check then builds everything again.

**Memory.** The machine has half of the Mac's memory and all processors but two. It takes memory when it needs it and does not give it back until `tools/mac stop`. With 4 slots full, at most 9 of its 16 GB were in use. For other numbers, delete the machine and make it again with `COMARCA_MAC_GB=20 COMARCA_MAC_CPUS=10 tools/mac setup`:

```bash
LIMA_HOME=~/.local/share/comarca-mac/home ~/.local/share/comarca-mac/lima-*/bin/limactl delete -f comarca
```

That deletes only the tools and caches in it. The worktrees are on the Mac.

## Art

Blender has no build for Linux on ARM64. The machine runs the pinned x86-64 build with Rosetta, so the Mac needs Rosetta (`softwareupdate --install-rosetta`).

| What | Here |
|---|---|
| Sprites, `assets/src/shared/render.sh FILE` | Works. The robber came out equal to the committed files, byte for byte, in 12 s |
| Sounds, `assets/packsound` | Works. All files equal, 20 s |
| 3D models, `assets/pack3d FAMILY` | Works: `dice` in 18 s, `pieces` in 84 s. Each run gives the same file again, but not the committed one: of `dice` the shapes are equal and the painted pictures differ by 3 of 255 on average. Nobody has built it again on Linux to see whether that comes from the processor. So commit only the families that you changed |
| Pictures, `assets/pack3d --look FAMILY` | Works, 20 s, drawn without a graphics card |
| `assets/pack` | Works, and `--check` too. All files equal, 6 s |
| `fetch.py` of the cards | Not tried |

## Known limits

- **Names that differ only in case.** The disk of a Mac takes `Table.tsx` and `table.ts` for one name when somebody imports `./Table`. The build then fails with `"Table" is not exported by …/Table.ts`. Give files names that differ in more than that.
- **Another processor than CI.** The server's library, Postgres and Chromium are ARM64 builds here, and x86-64 builds in CI and on the server. The versions are the same. CI has the last word.
- **Ports.** Servers in the machine cannot be opened in a browser of the Mac. To look at the game run `docker compose up -d --build` on the Mac, with Docker Desktop.
- **`tools/land`** is for Linux. From a Mac push a branch.
- **`assets/pack --check` after `make check`** also weighs the JavaScript of the build, and that is over its limit on `main` (830 KB of 700). CI has no build at that point, so it does not see it. It has nothing to do with the Mac.
- **`tools/check-images`** builds the images and starts them, and then fails with `one engine file expected in the image`. The tutorial brought a second one, and the check does not know it. The cause is in the repo, so expect the same on Linux.
- **`engine/verify.sh` on the Mac itself**, without `tools/mac`, uses Docker and fails: the image of `engine/toolchain` has no git, which `phases/run` needs. The cause is in the repo here too.
- **The clock.** Lima corrects the clock of its machines every 10 s, against Ubuntu's own service. It jumped by 0.15 s each time, and tests of the game's clocks failed. `tools/setup/mac-vm.yaml` takes that right away from Lima, and each `tools/mac` sets the clock if it is more than 5 s off, as after a sleep of the Mac. Let no tests run while the Mac sleeps.
- No x86-64 `libLLVM` may be installed in the machine (`/usr/lib/x86_64-linux-gnu`): Blood loads it before its own and refuses every test. Blender's libraries are therefore in a folder of their own.

## Why a machine and not macOS itself

Measured on 2026-12-31, on the same Mac:

| Way | Result |
|---|---|
| macOS itself | Blood has a build for it, and the tests of the engine pass. But Apple's clang cannot make the browser's module, `tools/slot` and `tools/room` need `flock`, `nproc` and `/proc`, and a backend test that reads `/proc` fails. Each needs a change to the repo that Linux does not need |
| Docker Desktop | It has 8 GB for all projects together, and a run of a suite starts only with 2.5 GB free. The suites also start containers themselves and talk to them on `127.0.0.1` |
| A machine of its own | Everything runs as in CI, on Linux, and the changes to the repo are few: this folder of tools, the downloads for ARM64 in `tools/setup-machine`, one file name, and two waits in specs |
