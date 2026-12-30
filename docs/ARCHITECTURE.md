# Architecture

| Part | Technology | Owns |
|---|---|---|
| Rules engine | Blood, one source, two builds | Every rule, legal moves, scoring, what each player may see, bots |
| Server | FastAPI, loads `libengine.so` with `ctypes` | Accounts, rooms, dice and shuffles, official game state, ranking |
| Browser | React, loads `engine.wasm` | Board, input, animation, instant legal-move hints |
| Database | Postgres | Users, games, the move log, ratings |

The server holds the official game. A client-only game would let a player read hidden cards, choose dice or invent wins, and public ranking would mean nothing. The browser still runs the engine, so moves feel instant.

## Engine contract

Five exports. Each takes UTF-8 JSON bytes, fills the caller's buffer and returns the length it needed. If the buffer was too small, call again with a bigger one.

| Export | Input | Output |
|---|---|---|
| `engine_new` | rules config, seats, entropy | full state |
| `engine_apply` | full state, seat, move, entropy | new state and events, or a typed error |
| `engine_view` | full state, seat or spectator | redacted state |
| `engine_legal` | redacted state, seat | legal moves |
| `engine_bot` | redacted state, level, entropy | one legal move, or nothing to do |

- The engine is pure: no clock, network, files or random source. The server passes `entropy`, taken from the OS secure random source, for each die roll, shuffle and theft.
- State is a phase machine: `FirstPlayer`, `Setup`, `Roll`, `Discard`, `MoveRobber`, `Steal`, `Main`, `RoadBuilding`, `Finished`. Each phase carries only its own data.
- `engine_view` is the only way state leaves the server. It hides other hands, unplayed cards, deck order and entropy.
- After each native call the server checks `blood_last_trap_code()` on the same thread. A trap rejects the move, keeps the old state and raises an alert. Blood warns that a trap may leak memory; `app/engine/prove.py` measured none in 5,000 traps with version 0.0.23. In the browser a trap discards the WebAssembly instance and reloads the state.
- State carries `rules_version`. A running game finishes on the engine version it started with.

## Move flow

1. The browser sends `{game_id, expected_seq, client_move_id, move}` over a WebSocket.
2. The server applies it and inserts it into `game_moves`. `UNIQUE (game_id, seq)` decides races. `UNIQUE (game_id, client_move_id)` makes retries safe.
3. Each seat receives its own redacted view and events.
4. A browser that sees a gap in `seq` asks for a fresh view. Reconnection uses the same path.

The move log stores entropy, so any game can be replayed exactly. Entropy is never sent to a client, even after the game.

More: the rules in [contracts/rules.md](../contracts/rules.md), the engine in [contracts/engine.md](../contracts/engine.md) and [engine/README.md](../engine/README.md), the socket in [contracts/socket.md](../contracts/socket.md), the 3D table in [ART3D.md](ART3D.md).
