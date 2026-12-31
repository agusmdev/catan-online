# Mareas

The rules of the expansion Mareas. Those of `rules.md` hold, section 18 included, except where this file changes them. IDs start with `R-MAR-` and are never reused: a missing number was a rule that is gone.

Ships carry the players from the home islands to the far ones. This expansion is our own: its rules, names, boards and numbers follow no published game.

## Board

- **R-MAR-1** The host chooses a scenario. It gives the board, the points that win and a goal of its own:

| Scenario | Points to win | Goal of its own |
|---|---|---|
| `dos_orillas` | 12 | R-MAR-70 |
| `collar` | 11 | R-MAR-71 |
| `bruma` | 13 | R-MAR-72 |
| `faros` | 14 | R-MAR-73 |
| `penon` | 13 | R-MAR-77 |
| `ferias` | 14 | R-MAR-75 |
| `archipielago` | 12 | none: the board is new every time |

- **R-MAR-2** With 3 or 4 players the frame has rows of 5, 6, 7, 8, 7, 6 and 5 hexes; with 5 or 6, rows of 7, 8, 9, 10, 9, 8 and 7. Numbers follow section 3 of `rules.md`.
- **R-MAR-3** The chart of the scenario fixes where there is sea, where the **home islands** are and where the **far islands** are. In the placement rounds everybody settles on the home islands. The charts are in `engine/expansions/mareas/charts.blood`.
- **R-MAR-4** The terrains of the home islands are shuffled among the home hexes, and those of the far islands among the far hexes. The same goes for the discs. The desert and the fairs have no disc.
- **R-MAR-5** Two red numbers (6 and 8) do not touch: from the lowest hex up, a disc that breaks this changes places with that of the lowest hex of the same islands where neither breaks it. If there is none it stays.
- **R-MAR-6** There are as many ports of each kind as in section 3, or R-BIG-4 with 5 or 6 players. They lie on the coast of the home islands, spread evenly from a random start, and no two share a corner or look at the same hex of the sea. Which kind lies where is random.
- **R-MAR-7** The robber starts on the desert with the lowest number.
- **R-MAR-8** In `archipielago` chance also draws the islands. It takes a random order of all hexes. Along it, the first hexes that are at least three steps from each other become the seeds of the islands: 5, or 7 with 5 or 6 players, or fewer when no more fit. Then it goes along the order again and again and adds each hex that touches exactly one island of fewer than 7 hexes, until there are 23 hexes of land, or 33, or no hex fits. So islands never touch. All of them are home islands.
- **R-MAR-9** An **island** is a group of land hexes that touch each other. Fog is not land until it lifts.

## Ships

- **R-MAR-10** Each player has 12 ships. A ship costs 2 wood, and is built in the action phase of the own turn.
- **R-MAR-11** It goes on an empty edge with sea on at least one side. An edge holds one road or one ship, never both.
- **R-MAR-12** At least one end of the edge must be (a) a corner with the player's own building, or (b) a corner with no building of an opponent that touches another ship of the player. So ships and roads join only at a building.
- **R-MAR-13** A settlement may also go on a corner that touches one of the player's own ships, where R-BLD-5 asks for a road. The distance rule holds.
- **R-MAR-14** In the placement rounds a player may place a ship instead of the road (R-SET-4), at the settlement just placed. The two free roads of `road_building` may be roads or ships, in any mix; R-DEV-9 counts both.
- **R-MAR-15** Twice in each of their turns, in the action phase, a player may move one of their **open** ships, or the same one twice. A ship is open when at one of its ends there is neither a building of its owner nor another ship of theirs. It goes to another edge where the player could build a ship if it were not there (R-MAR-11, R-MAR-12, R-MAR-42).
- **R-MAR-17** Ships count for `longest_road` like roads (R-LONG). A line goes from a road to a ship, or back, only at a corner with the player's own building.
- **R-MAR-18** With 5 and 6 players each part of a paired turn is a turn for R-MAR-15 and R-MAR-77.

## Fairs

- **R-MAR-24** A **fair** is a hex of land with no disc. It gives nothing when the dice are rolled, nor in the placement rounds.
- **R-MAR-25** A player with a building on a fair trades with the supply at 2:1 for every resource: 2 equal cards for 1 of any kind, as with a port of that resource. A fair with the robber on it is closed: it gives nobody this rate.

## New islands

- **R-MAR-31** An island where nobody built in the placement rounds has a **flag**. The first player who builds there raises it.
- **R-MAR-32** Each settlement on an island counts 1 there, and each city 2. When a player builds a settlement or a city on an island whose flag is another player's, and then counts more there than its holder, they take the flag. On a tie it stays.
- **R-MAR-33** A flag is worth 2 points to its holder. If fog lifts and joins two islands, both flags stay, and one building may take both.

## The corsair

- **R-MAR-40** The **corsair** starts on the sea hex that the chart marks. In `archipielago` that is the sea hex with the most sea around it, the lowest number on a tie.
- **R-MAR-41** Whoever moves the robber may move the corsair instead, to any other sea hex. The robber then stays where it is, and nobody loses a card.
- **R-MAR-42** Nobody builds, places or moves a ship to an edge of the corsair's hex. Ships that are there stay and may leave.
- **R-MAR-45** The corsair captures one open ship (R-MAR-15) of an opponent on an edge of its new hex: it goes back to its owner, who may build it again. A ship that is not open is safe. With two or more to choose from, the phase `capture_ship` asks the active player for one.
- **R-MAR-46** In `capture_ship` the default is a ship of the opponent with the most public points; on a tie, of the next one clockwise; then the one on the lowest edge. The default of `move_robber` never moves the corsair.
- **R-MAR-47** The corsair captures no ship on an edge of a hex with a lighthouse that somebody lit (R-MAR-73).

## Fog

- **R-MAR-50** A hex under **fog** shows nothing: no terrain, no disc, not even whether it is sea. What it hides is drawn when the game starts and never leaves the server before it lifts.
- **R-MAR-54** Fog lifts at once when a ship or a building of a player comes to one of its corners. A road lifts none. If there are several hexes, the lowest number goes first. Who lifts it gets no card.
- **R-MAR-53** While it lies there, fog counts as neither land nor sea: nobody builds on an edge or corner that has only fog and sea around it, except a ship on an edge with sea on one side. The robber and the corsair do not go there.

## Goals of the scenarios

- **R-MAR-70** `dos_orillas`, *the colony*: the first player who counts 3 on the far islands, where a settlement counts 1 and a city 2 (R-MAR-32), gets 2 points.
- **R-MAR-71** `collar`, *the necklace*: the first player with buildings on 4 different islands gets 2 points.
- **R-MAR-72** `bruma`, *the map*: every third fog hex that a player lifts gives them 1 point.
- **R-MAR-73** `faros`, *the lights*: some sea hexes have a lighthouse. The first player with a ship on an edge of its hex lights it, and gets 1 point for good.
- **R-MAR-77** `penon`, *the crag*: the corsair starts at a crag in the middle of the sea, which has a strength of 5, or 7 with 5 or 6 players. Once in each of their turns, in the action phase, a player with a ship on an edge of the hex of the crag may ram it (`ram`): that ship and 1 ore are spent, and the ship goes back to its owner. Each ram takes 1 from the strength and gives 1 point. When nothing is left, the player with more rams than anybody else gets 2 more points, and nobody rams it again. The corsair sails on. The corsair never closes the edges of the hex of the crag (R-MAR-42), wherever it is.
- **R-MAR-75** `ferias`, *the seals*: each fair where a player has a building gives them 1 more point.
- **R-MAR-76** Points of flags and goals are public and count for R-WIN-2 at once.

## Chance

- **R-MAR-80** `engine_new` receives 1,024 bytes. It uses them in this order: in `archipielago`, the order of the hexes (R-MAR-8); then the terrains and the discs of the home islands; those of the far islands; those under the fog; the kinds of the ports, and where they start; the deck.

## Phases and moves

These join the table of section 14 of `rules.md`:

| Phase | Who may act | Moves of Mareas | Next phase |
|---|---|---|---|
| `Setup`, road | the same seat | `place_ship` | as after `place_road` |
| `MoveRobber` | active player | `move_corsair(hex)` | `capture_ship` with two or more open ships of opponents there; otherwise the return phase |
| `capture_ship` | active player | `capture_ship(edge)` | the return phase |
| `Main` | active player | `build_ship(edge)`, `move_ship(origin, edge)`, `ram(edge)` | `Main` |
| `RoadBuilding` | active player | `place_ship(edge)` | as after `place_road` |
