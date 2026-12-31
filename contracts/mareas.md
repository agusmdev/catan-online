# Mareas

The rules of the expansion Mareas. Those of `rules.md` hold, section 18 included, except where this file changes them. IDs start with `R-MAR-` and are never reused.

Ships carry the players from the home islands to the far ones. This expansion is our own: its rules, names, boards and numbers follow no published game.

## Board

- **R-MAR-1** The host chooses a scenario. It gives the board, the points that win and a goal of its own:

| Scenario | Points to win | Goal of its own |
|---|---|---|
| `dos_orillas` | 12 | R-MAR-70 |
| `collar` | 11 | R-MAR-71 |
| `bruma` | 13 | R-MAR-72 |
| `faros` | 14 | R-MAR-73 |
| `guarida` | 14 | R-MAR-74 |
| `ferias` | 14 | R-MAR-75 |
| `archipielago` | 11 | none: the board is new every time |

- **R-MAR-2** With 3 or 4 players the frame has rows of 5, 6, 7, 8, 7, 6 and 5 hexes; with 5 or 6, rows of 7, 8, 9, 10, 9, 8 and 7. Numbers follow section 3 of `rules.md`.
- **R-MAR-3** The chart of the scenario fixes where there is sea, where the **home islands** are and where the **far islands** are. In the placement rounds everybody settles on the home islands. The charts are in `engine/expansions/mareas/charts.blood`.
- **R-MAR-4** The terrains of the home islands are shuffled among the home hexes, and those of the far islands among the far hexes. The same goes for the discs. The desert has no disc.
- **R-MAR-5** Two red numbers (6 and 8) do not touch: from the lowest hex up, a disc that breaks this changes places with that of the lowest hex of the same islands where neither breaks it. If there is none it stays.
- **R-MAR-6** There are as many ports of each kind as in section 3, or R-BIG-4 with 5 or 6 players. They lie on the coast of the home islands, spread evenly from a random start, and no two share a corner. Which kind lies where is random.
- **R-MAR-7** The robber starts on the desert with the lowest number.
- **R-MAR-8** In `archipielago` chance also draws the islands. It takes a random order of all hexes. Along it, the first hexes that are at least three steps from each other become the seeds of the islands: 5, or 7 with 5 or 6 players, or fewer when no more fit. Then it goes along the order again and again and adds each hex that touches exactly one island of fewer than 7 hexes, until there are 23 hexes of land, or 33, or no hex fits. So islands never touch. All of them are home islands.
- **R-MAR-9** An **island** is a group of land hexes that touch each other. Fog is not land until it lifts.

## Ships

- **R-MAR-10** Each player has 15 ships. A ship costs 1 wood and 1 wool, and is built in the action phase of the own turn.
- **R-MAR-11** It goes on an empty edge with sea on at least one side. An edge holds one road or one ship, never both.
- **R-MAR-12** At least one end of the edge must be (a) a corner with the player's own building, or (b) a corner with no building of an opponent that touches another ship of the player. So ships and roads join only at a building.
- **R-MAR-13** A settlement may also go on a corner that touches one of the player's own ships, where R-BLD-5 asks for a road. The distance rule holds.
- **R-MAR-14** In the placement rounds a player may place a ship instead of the road (R-SET-4), at the settlement just placed. The two free roads of `road_building` may be roads or ships, in any mix; R-DEV-9 counts both.
- **R-MAR-15** Once in each of their turns, in the action phase, a player may move one of their **open** ships. A ship is open when at one of its ends there is neither a building of its owner nor another ship of theirs. It goes to another edge where the player could build a ship if it were not there (R-MAR-11, R-MAR-12, R-MAR-42).
- **R-MAR-16** A ship built this turn does not move.
- **R-MAR-17** Ships count for `longest_road` like roads (R-LONG). A line goes from a road to a ship, or back, only at a corner with the player's own building.
- **R-MAR-18** With 5 and 6 players each part of a paired turn is a turn for R-MAR-15 and R-MAR-16.

## Fairs

- **R-MAR-20** A **fair** is a hex with a disc. When its number is rolled it gives each player one card for each settlement on it and two for each city, and the player chooses which. The robber blocks it like any other hex.
- **R-MAR-21** The other hexes pay first. Then the phase `choose_good` waits for every player to whom a fair owes cards. They choose one card at a time, in any order among the players, and everybody sees what they take. The action phase starts after the last card.
- **R-MAR-22** A card must be in the supply. When the supply has no card left, what fairs still owe is lost.
- **R-MAR-23** The default move (O-TIME-2) takes the resource of which the player holds the fewest cards among those in the supply, ties in the order wood, brick, wool, wheat, ore.

## New islands

- **R-MAR-30** After the placement rounds, a settlement on an island where its owner has no other building gives them a **flag**. It is worth 2 points, or 1 in `collar` and `archipielago`, where islands lie close together. The flag stays for ever.

## The corsair

- **R-MAR-40** The **corsair** starts on the sea hex that the chart marks. In `archipielago` that is the sea hex with the most sea around it, the lowest number on a tie.
- **R-MAR-41** Whoever moves the robber may move the corsair instead, to any other sea hex. The robber then stays where it is.
- **R-MAR-42** Nobody builds, places or moves a ship to an edge of the corsair's hex. Ships that are there stay and may leave.
- **R-MAR-43** The active player then steals a card from an opponent with a ship on an edge of that hex, by R-ROB-3 to R-ROB-7. With two or more, the phase `steal_at_sea` asks for one.
- **R-MAR-44** In `steal_at_sea` the default is the opponent with the most cards; on a tie, the next one clockwise. The default of `move_robber` never moves the corsair.

## Fog

- **R-MAR-50** A hex under **fog** shows nothing: no terrain, no disc, not even whether it is sea. What it hides is drawn when the game starts and never leaves the server before it lifts.
- **R-MAR-51** Fog lifts at once when a road, ship or building of a player comes to one of its corners. If there are several, the lowest number goes first.
- **R-MAR-52** If the hex produces a resource, the player who lifted it takes one card of it, if the supply has one. A fair, a desert or the sea gives nothing, and neither does any hex in the placement rounds.
- **R-MAR-53** While it lies there, fog counts as neither land nor sea: nobody builds on an edge or corner that has only fog and sea around it, except a ship on an edge with sea on one side. The robber and the corsair do not go there.

## Goals of the scenarios

- **R-MAR-70** `dos_orillas`, *the colony*: the first player with 3 buildings on the far islands gets 2 points.
- **R-MAR-71** `collar`, *the necklace*: the first player with buildings on 4 different islands gets 2 points.
- **R-MAR-72** `bruma`, *the map*: every third fog hex that a player lifts gives them 1 point.
- **R-MAR-73** `faros`, *the lights*: some sea hexes have a lighthouse. The first player with a ship on an edge of its hex lights it, and gets 1 point for good.
- **R-MAR-74** `guarida`, *the lair*: the corsair starts at a lair in the middle of the sea, which has a strength of 6, or 9 with 5 or 6 players. Once in each of their turns, in the action phase, a player with a ship on an edge of the lair's hex may strike it (`strike`) for 1 wood and 1 ore. Each strike takes 1 from the strength and gives 1 point. When nothing is left, the corsair leaves the game, and the player with more strikes than anybody else gets 2 more points. Here R-MAR-42 does not hold for the lair's own hex.
- **R-MAR-75** `ferias`, *the seals*: each fair where a player has a building gives them 1 more point.
- **R-MAR-76** Points of flags and goals are public and count for R-WIN-2 at once.

## Chance

- **R-MAR-80** `engine_new` receives 1,024 bytes. It uses them in this order: in `archipielago`, the order of the hexes (R-MAR-8); then the terrains and the discs of the home islands; those of the far islands; those under the fog; the kinds of the ports, and where they start; the deck.

## Phases and moves

These join the table of section 14 of `rules.md`:

| Phase | Who may act | Moves of Mareas | Next phase |
|---|---|---|---|
| `Setup`, road | the same seat | `place_ship` | as after `place_road` |
| `MoveRobber` | active player | `move_corsair(hex)` | `steal_at_sea` with two or more opponents there; otherwise the return phase |
| `steal_at_sea` | active player | `steal_at_sea(seat)` | the return phase |
| `choose_good` | every seat that a fair owes | `choose_good(resource)` | same, until none is owed; then `Main` |
| `Main` | active player | `build_ship(edge)`, `move_ship(origin, edge)`, `strike` | `Main` |
| `RoadBuilding` | active player | `place_ship(edge)` | as after `place_road` |
