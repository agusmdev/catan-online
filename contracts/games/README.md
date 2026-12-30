# Recorded games

Ten whole games, played by the simulator of `engine/play` from fixed seeds with the real engine. Never edit them. The tests of the engine (`engine/verify.sh`), of the server (`backend/tests/e2e/test_replay.py`) and of the board (`frontend/e2e/recorded-games.spec.ts`) replay all ten.

| Key | What it is |
|---|---|
| `seed` | The seed of `play trace` |
| `covers` | What the game shows, found in its events |
| `new` | The input of `engine_new` |
| `moves` | Each is seat, entropy, move, and the first 12 digits of the SHA-256 of the state after it, as the engine writes it |
| `end` | The last state |

A replay that differs is a finding: the test names the game and the move. Record again only after a change of the rules or the shapes that is meant, from `engine/`:

```bash
blood build engine --release --emit cdylib -o dist/libengine.so && python3 play/play.py build
python3 play/samples.py record   # also writes the table below
```

After such a change a seed gives another game. If the ten no longer show everything, `verify.sh` names what is missing: change `SEEDS` in `play/samples.py`.

| File | Moves | Winner | What it shows |
|---|---|---|---|
| `01.json` | 308 | seat 0 | 3 players, variable board, knight, year of plenty, victory point in the win, port 3:1, port 2:1 wool, port 2:1 wheat, seven with discards, player trade |
| `02.json` | 306 | seat 0 | 3 players, variable board, knight, road building, year of plenty, longest road changes hands, port 3:1, port 2:1 wheat, seven with discards, player trade |
| `03.json` | 247 | seat 2 | 3 players, fixed board, knight, year of plenty, monopoly, victory point in the win, port 3:1, seven with discards, player trade |
| `04.json` | 358 | seat 2 | 4 players, variable board, knight, road building, year of plenty, victory point in the win, port 2:1 wool, seven with discards, player trade |
| `05.json` | 433 | seat 2 | 3 players, fixed board, knight, road building, year of plenty, monopoly, largest army changes hands, port 3:1, port 2:1 brick, seven with discards, player trade |
| `06.json` | 314 | seat 0 | 3 players, variable board, knight, year of plenty, monopoly, victory point in the win, port 3:1, port 2:1 ore, seven with discards, player trade |
| `07.json` | 280 | seat 2 | 4 players, fixed board, knight, road building, monopoly, victory point in the win, port 2:1 wood, seven with discards, player trade |
| `08.json` | 358 | seat 2 | 4 players, fixed board, knight, road building, year of plenty, monopoly, victory point in the win, largest army changes hands, port 2:1 wood, seven with discards, player trade |
| `09.json` | 477 | seat 2 | 4 players, variable board, knight, road building, year of plenty, victory point in the win, longest road changes hands, port 3:1, port 2:1 brick, port 2:1 ore, seven with discards, player trade |
| `10.json` | 247 | seat 1 | 3 players, variable board, knight, monopoly, victory point in the win, seven with discards, player trade |
