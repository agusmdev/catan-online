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

## Expansions

A game uses the base rules, or those and **one** expansion (O-EXP-1). The choice is one tagged value, `ExpansionChoice`: `{"type": "mareas", "scenario": ...}`. Each expansion is a closed object with options of its own, so two at once, or an option of another one, cannot be written down. No key at all is the base game.

The choice goes from the room (`RoomSettings.expansion`) to `games.expansion` and `engine_new`. From then on the part of the state that belongs to the expansion names it.

| Where | The base game sees | The expansion's part |
|---|---|---|
| Contract | `NewInput`, `State` and `PublicView` have the optional key `expansion`; `Phase`, `ViewPhase`, `Move` and `PublicEvent` have one member of type `expansion` | `ExpansionChoice`, `ExpansionState`, `ExpansionView`, `ExpansionPhase`, `ExpansionViewPhase`, `ExpansionMove`, `ExpansionEvent`: unions with one member for each expansion |
| Engine | Calls `engine/expansions/dispatch.blood`, and nothing else of an expansion | `engine/expansions/<name>/`. Names start with that of the expansion |
| Server | `app/modules/rooms/expansions.py` says which ones a room may choose. Who must act, the default move and the move of a bot come from the engine. A phase has the short clock unless `_LONG_PHASES` in `play/clocks.py` names it, and a bot takes its short pause there | One case in `app/modules/history/statistics.py` |
| Browser | Calls `partsOf(..)` of `frontend/src/features/expansions/registry.ts` | `frontend/src/features/expansions/<name>/`, which fills in `Expansion` of `parts.ts`; its texts are in `i18n/es/<name>.ts` |

**The base game does not change.** The optional keys are missing in it, so its states, views and recorded games are the same bytes as before, and `contracts/games` proves it. An optional key is allowed for expansions only: `tools/contracts` and `engine/generate` read it from `required`.

**The board.** A board has a frame: the hexes in each of its rows (`FRAMES` in `contracts/board.py`). All corners, edges and neighbours follow from it, in the engine as generated tables and in the browser through `features/board/frames.ts`. `expansion_frame` chooses the frame from the choice, its options and the number of players. The number of hexes, corners or edges tells the frame apart, so no two frames may share one; `tools/contracts` checks that. Numbers are bytes: a frame has at most 254 corners and 254 edges, which is some 72 hexes. A frame may have sea hexes, and the base rules know them (O-EXP-6).

**Hidden things.** What nobody may see is only in `ExpansionState`, which is marked `server`. No expansion has secrets of one seat beside the hand and the development cards of the base game: one that needs some adds a type of audience `seat` to `OwnCards`, and one to `SecretEvent` for the events that name them.

**Cards.** `expansion_cards` says which kinds of cards a game has, and how many. `CardKind` has the five resources and the goods of Murallas. Discards, thefts and trades work with every kind that the game has, and a move that names another one is malformed (O-EXP-3).

**The screen.** The game screen knows no expansion. It asks `Expansion` of `parts.ts` for what is missing, and every part but the names is optional:

| Slot | Where it shows |
|---|---|
| `Status` | How the scenario stands. A sheet at the left edge of a wide table; on a small screen one strip under the turn (`brief`), which opens the rest with `Guide` |
| `Guide`, `RoomGuide` | The rules that the expansion changes, in the game at any time, also for a spectator, and in the room |
| `Buttons`, `Task` | What a phase asks for: buttons near the thumb (`hasButtons` says in which phases), or a panel that opens by itself as a discard does |
| `MainButtons`, `Shop` | In the action phase: beside the end of the turn, and under the panel for building. A button of `MainButtons` can ask for a place of one of the `pieces` with `onPlace`, as "Navegar" of Voyages does |
| `panels` | Panels of its own, open to everybody, one at a time: where the costs open on a wide table, and in a sheet on a small screen. `button` puts one beside "Construir", and `Sign` is a small picture of it that everybody always sees |
| `SeatNote` | What belongs to a player, on their plate and in its details |
| `cards` | Kinds of card beyond the resources, and what changes about cards: the price of a road, what a building gives, rates with the supply. The hand, the bank, the trades, the discard and the log show every kind that `kindsOf` names |
| `Layer`, `flat` | The flat board: what lies on the tiles and on the roads, what stands among the buildings or over them (`Above`), and other pictures for a road or a building. `flat.art` names its sheet in `assets/pack` |
| `describe`, `placeOf`, `cardsOf`, `drawnOf`, `isMinor`, `sound` | The board in words, the ring of the replay, cards that fly, a card in place of the dice, news that can wait, and its sounds |
| `newsOf` | What one move meant for the reader, in one text made from all its events: the line over the hand says it for some seconds. That line is about the robber after a 7, so what must not be missed also stands in `Status` for a while, as the last attack of Murallas does |
| `resultOf` | What a player had at the end beside their points, in the results. The page of a finished game has only the statistics of the server and loads no expansion: `features/game/end/` |

What a board needs to know is plain data in one place (`thingsOf` in `caravanas/things.ts`), so that the flat board, the 3D board and the words cannot disagree. An expansion with `flat` and no 3D board is always played flat. What takes the place of a tile, a road or a building of the base game is `flat.road` and `flat.building` on the flat board, and `land`, `road` and `building` of `Scene3D` on the table.

**Pieces on the board.** An expansion with pieces of its own (a ship, a bridge, a rider) fills in `pieces` of `parts.ts`, and placing does the rest as for a road: pale pieces and gold marks, the trial, `PlacingBar`, Escape and Enter, arrows, focus, names of places, touch, the piece on its way, refusals and lost turns, on both boards.

- `offers` are its rows in the panel for building, also those that cannot be paid now. `asked` is what a phase of the expansion asks for at once, as the robber. It asks every seat in `must_act`, also while another player has the turn.
- `places` turns the legal moves into places: `{ at, id, move }`. A move in two steps gives `{ at, id, next }` first: that choice needs no confirmation and asks for the piece `next`. Escape goes back one step. Put what the second step must know in its name: `ship-move`, then `ship-from:12`.
- `onPlace` of a panel begins to choose a place for any piece that `places` knows, also one that is not in `offers`: the target of an edict.
- A place need not be empty: a wall goes on an own city. What stands there stays in view, the gold mark is wider and a tap on the building counts. Draw the `Ghost` beside or around it.
- Every move about a piece must change the `ExpansionView`: that is how the page knows that it is done.
- `Ghost` and `Layer` draw the flat board. `Layer3D` names the files of `public/assets3d` that the expansion needs and loads one module with a `Layer` and a `Ghost` for the scene. No other game downloads either. They come with the island: if one fails, the flat board stays.
- A piece that stands on a land needs room: `clearings` and `cleared` of `Scene3D` say which places are taken, and trees, rocks and animals there make way. `murallas/places3d.ts` is the example.
- `placing` tells both layers which piece is being placed, so that what leaves its place can turn pale.
- A piece that goes in place of a settlement, such as a wharf, says so with `replaces` of its `Scene3D`: the settlement is then not drawn under it.
- With `hasBaseExtras: false` no board shows the robber, and no page the cards and awards. `hasLongestRoad` brings that one award back. `isDim` of `Scene3D` puts a land in the shade that produces nothing.
- `instead` names the piece that may go in place of what a phase of the base game asks for, such as a ship for a free road. The bar then has a button to change between the two.

**A board of its own size.** An expansion with a frame of its own gives `flat.page` (the page under the flat board), `flat.Shore` (painted on it, under the land) and `Scene3D.stage` (sea and rim of the 3D table, how far the lamps go away and how far each thing on the table steps aside).

`features/expansions/mareas/` is the example, and `e2e/expansion-pieces.spec.ts` its proof.

### Add an expansion

1. Rules: a file of its own, `contracts/<name>.md`, with new IDs. Section 18 of `rules.md` holds for all of them.
2. Contract: one member in each union of the table, a frame if it needs one, examples, and the errors in `contracts/engine.md`. Then `tools/contracts` and `engine/generate`.
3. Engine: the compiler names every function of `dispatch.blood` that needs an arm. The functions are setup (`expansion_setup`), checks and moves (`expansion_check`, `expansion_apply`), legal moves and defaults (`expansion_candidates`, `expansion_worth`), views, points (`expansion_points`, `expansion_points_to_win`), bots (`expansion_bot`), entropy and soundness. Where a base rule must ask something new, add a hook there: a function that answers for the base game what the base game does. There are hooks for the cards and pieces of the game, what is drawn after the deck (`expansion_dealt`), the cost of a road, what a building is due from a hex, the step between the roll and what the dice give (`expansion_before_production`), whom the robber spares and which hexes repel him (`repels_robber`), corners and edges that are taken, rates and trades with the supply, the start of a part of a turn, and the points that win now (`points_to_win`).
4. Browser: a folder and an entry in the registry, which loads it only for its games and rooms. What another file imports of the folder goes to every page. Put a `WithExpansion` around a new page that shows a game, a replay or a room. TypeScript names what is missing. The optional parts of `parts.ts` are places on the screen: layers of the board, buttons (`Buttons`, `MainButtons`), what is bought without a place on the board (`Shop`) and the numbers of a player (`SeatNote`).
5. Tests: `backend/tests/e2e/test_<name>.py`, `frontend/e2e/<name>.spec.ts` and an entry in `tools/select-tests`.
6. While it is not complete, it is not in `OFFERED` of the registry and rooms do not offer it. The test suites and a server with `UNFINISHED_EXPANSIONS=true` accept it. The change that completes it adds it to `OFFERED` and to `COMPLETE` in `rooms/expansions.py` and raises `ProtocolVersion` (WS-VER-3), because an open page of before cannot draw it.

**Conflicts** come up only in lists with one line for each expansion. Generated files are never merged by hand: take either side and generate them again.

**`rules_version`** stays the same when an expansion is added, because no stored game reads differently. Raise it only when a state, a move or a recorded game that players could already have would be read or judged differently: a changed rule or shape of the base game, or of an expansion that is complete. Whoever makes that change raises it, in the same pull request, in `RulesVersion` of the contract, and keeps the old library beside the new one: running games stay on it (`ENGINE_LIBRARY_DIR` in `backend/AGENTS.md`). An expansion that is not complete may change freely: nobody has a game with it.

## Move flow

1. The browser sends `{game_id, expected_seq, client_move_id, move}` over a WebSocket.
2. The server applies it and inserts it into `game_moves`. `UNIQUE (game_id, seq)` decides races. `UNIQUE (game_id, client_move_id)` makes retries safe.
3. Each seat receives its own redacted view and events.
4. A browser that sees a gap in `seq` asks for a fresh view. Reconnection uses the same path.

The move log stores entropy, so any game can be replayed exactly. Entropy is never sent to a client, even after the game.

More: the rules in [contracts/rules.md](../contracts/rules.md), the engine in [contracts/engine.md](../contracts/engine.md) and [engine/README.md](../engine/README.md), the socket in [contracts/socket.md](../contracts/socket.md), the 3D table in [ART3D.md](ART3D.md).
