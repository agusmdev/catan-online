# Mareas

The rules of the expansion Mareas. Those of `rules.md` hold, section 18 included, except where this file changes them. IDs start with `R-MAR-` and are never reused.

Ships carry the players from the home islands to the far ones. This expansion is our own: its rules, names, boards and numbers follow no published game.

## Board

- **R-MAR-1** The host chooses a scenario. It gives the board, the points that win and any goal of its own:

| Scenario | Points to win | Goal of its own |
|---|---|---|
| `dos_orillas` | 13 | none |

- **R-MAR-2** With 3 or 4 players the frame has rows of 5, 6, 7, 8, 7, 6 and 5 hexes; with 5 or 6, rows of 7, 8, 9, 10, 9, 8 and 7. Numbers follow section 3.
- **R-MAR-3** The chart of the scenario fixes where there is sea, where the **home islands** are and where the **far islands** are. Everybody starts on the home islands.
- **R-MAR-4** The terrains of the home islands are shuffled among the home hexes, and those of the far islands among the far hexes. The same goes for the discs. The desert has no disc. The charts are in `engine/expansions/mareas/charts.blood`.
- **R-MAR-5** Two red numbers (6 and 8) do not touch: from the lowest hex up, a disc that breaks this changes places with that of the lowest hex of the same islands where neither breaks it. If there is none it stays.
- **R-MAR-6** There are as many ports of each kind as in section 3, or R-BIG-4 with 5 or 6 players. They lie on the coast of the home islands, spread evenly from a random start, and no two share a corner. Which kind lies where is random.
- **R-MAR-7** The robber starts on the desert with the lowest number.

## Ships

- **R-MAR-10** Each player has 15 ships. A ship costs 1 wood and 1 wool, and is built in the action phase of the own turn.
- **R-MAR-11** It goes on an empty edge with sea on at least one side. An edge holds one road or one ship, never both.
- **R-MAR-12** At least one end of the edge must be (a) a corner with the player's own building, or (b) a corner with no building of an opponent that touches another ship of the player. So ships and roads join only at a building.
- **R-MAR-13** A settlement may also go on a corner that touches one of the player's own ships, where R-BLD-5 asks for a road. The distance rule holds.

## Fairs

- **R-MAR-20** A **fair** is a hex with a disc. When its number is rolled it gives each player one card for each settlement on it and two for each city, and the player chooses which. The robber blocks it like any other hex.
- **R-MAR-21** The other hexes pay first. Then the phase `choose_good` waits for every player to whom a fair owes cards. They choose one card at a time, in any order among the players, and everybody sees what they take. The action phase starts after the last card.
- **R-MAR-22** A card must be in the supply. When the supply has no card left, what fairs still owe is lost.
- **R-MAR-23** The default move (O-TIME-2) takes the resource of which the player holds the fewest cards among those in the supply, ties in the order wood, brick, wool, wheat, ore.
