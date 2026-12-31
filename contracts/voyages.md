# Voyages: the rules

`voyages` is an expansion about exploring by ship. Players see it as **Aguas sin nombre**. The rules, scenarios, maps, peoples, names and numbers are our own. No text, map or story of a published game was used, and section 14 says what must stay different from one.

- `rules.md` applies except where this file changes it. IDs start with `R-VOY-`, or `O-VOY-` for what only an online game needs. An ID is never reused: those below 100 belong to a design that no player ever saw.
- Sections 3, 8 and 9 are data. `contracts/voyages.py` reads them, checks them and writes the tables of the engine and the browser. A number that is written here is written nowhere else.

## 1. The idea

Everybody lives on the same home land. The sea around it is known, and what lies beyond is not. Ships carry people and goods, and every hold that is full makes a ship slower. What they find out there is of use at home: flowers against a fever, peoples who owe a favour, and coasts that somebody else holds. The first player with the points of the scenario on their own turn wins.

## 2. Words

| Code | Meaning | Players see |
|---|---|---|
| `wharf` | A settlement on the coast that keeps a ship and improves trade | embarcadero |
| `ship` | A piece on a sea hex that carries cargo | navío |
| `settlers` | Cargo that founds a settlement | pobladores |
| `crew` | Cargo that takes a den, guards it or drives off a raider | tripulación |
| `crate` | Cargo: two cards of one resource, packed | fardo |
| `bloom` | Cargo: a moonbloom, which cures a hex | flor de luna |
| `raider` | A hostile ship that belongs to nobody, with a hoard | corsario, botín |
| `den` | A site that somebody holds with a garrison | escondite |
| `village` | A site where one of the four island peoples lives | aldea |
| `favour` | What a people owes a player, to be used once | favor |
| `grove` | A site where moonblooms grow | jardín de luna |
| `fever` | It lies on a land hex, which then produces nothing | fiebre |
| `uncharted` | A hex nobody has seen yet | sin explorar |
| `mission` | A way to points that a scenario has | misión |

A **land hex** has a terrain and a disc. A **site** is a den, a village or a grove. A site is not a land hex, and nobody builds on its account. A **charted** hex is one that is not uncharted.

## 3. Pieces, costs and numbers

- **R-VOY-101** There are no development cards, no largest army, no cities, no ports and no robber. The longest road counts as in `rules.md`.
- **R-VOY-102** Costs. The supply takes the cards.

| Item | Cost |
|---|---|
| road | 1 wood, 1 brick |
| settlement | 1 wood, 1 brick, 1 wool, 1 wheat |
| wharf | 1 brick, 1 ore |
| ship | 2 wood, 1 wool |
| settlers | 1 brick, 1 wool, 2 wheat |
| crew | 1 wheat, 1 ore |

- **R-VOY-103** Numbers.

| Constant | Value |
|---|---|
| Roads, settlements, wharves, ships per player | 15, 5, 4, 4 |
| Holds of a ship | 3 |
| Holds that settlers, crew, a crate and a bloom take | 2, 1, 1, 1 |
| Cards in a crate | 2 |
| Range of an empty ship | 6 |
| Range that charting a hex takes | 4 |
| Rate of the supply with one wharf, and the best rate | 4, 2 |
| Most crews in a den | 2 |
| Cards for the favour of the Veluma | 2 |
| Blooms in a grove when it is charted, and at most | 2, 3 |
| Fevers at the start with 3 or 4 players, and with 5 or 6 | 3, 5 |
| Most fevers with 3 or 4 players, and with 5 or 6 | 4, 6 |
| Raiders with 3 or 4 players, and with 5 or 6 | 1, 2 |
| Cards that are too many for a hoard | 8 |

- **R-VOY-104** The supply has 19 cards of each resource, or 24 with 5 or 6 players.

## 4. Setup

- **R-VOY-110** The host chooses the scenario. The number of players chooses its small map (3 or 4) or its large map (5 or 6).
- **R-VOY-111** Home hexes get terrains and discs at random. Every uncharted hex gets its content at random from the pool of its region. Nothing is swapped afterwards.
- **R-VOY-112** The first player is chosen by R-FIRST-1.
- **R-VOY-113** Round 1, clockwise: each player places a wharf on an empty coast corner of the home land that obeys the distance rule, and then a road on an edge that touches it.
- **R-VOY-114** Round 2, in reverse order: each player places a settlement on any empty corner of the home land that obeys the distance rule, and takes one card for each land hex around both of their buildings. Their first ship is already out at sea: they place it on any charted sea hex.
- **R-VOY-115** With the mission `cures`, the fevers of the start lie on coasts of the home land that are chosen at random. The first one drawn counts as the oldest. Raiders start off the map, in hiding, with nothing.

## 5. Turn

- **R-VOY-120** A turn has a roll and then one action phase. In it the active player builds, trades, loads and sails in any order and as often as they can. There is no separate part for ships: one can come home, load and sail again in the same turn.
- **R-VOY-121** With 5 or 6 players the second part of a paired turn (R-BIG-8) is an action phase too, with everything that belongs to it here.
- **R-VOY-122** What each ship has sailed is counted from the start of each part of a turn.

### Production

- **R-VOY-123** A settlement and a wharf produce one card each for every land hex they touch, by R-PROD-2 to R-PROD-7. A den produces one card of its terrain for its holder when its disc is rolled. A hex with a fever produces nothing. The supply is short for buildings and dens together (R-PROD-6).

### Seven

- **R-VOY-124** On a 7 players discard by R-SEVEN-1 to R-SEVEN-4. Then one more bloom opens in every charted grove that has room for it.
- **R-VOY-125** After that the active player brings trouble, of one kind: they move a raider if the scenario has raiders, **or** bring a fever if it has the mission `cures`. With both they choose. Nobody can bring it to their own ships: not onto a hex with one of them, and not next to one. If the scenario has no trouble, or there is no place for any, the turn goes on.
- **R-VOY-126** The raider goes to a charted sea hex other than its own, but not to one with another raider. A raider in hiding comes out this way, and takes its hoard along.
- **R-VOY-127** The raider then takes one card at random from one opponent of the active player who has a ship on that hex or a building on a corner of it, and a card in hand. With several such opponents the active player chooses. The card goes to the hoard of that raider, where all can see it. The active player gets nothing. A raider whose hoard comes to too many cards (R-VOY-103) sails off to bury them: they all go back to the supply, and it goes into hiding. So no raider can empty the supply for good.
- **R-VOY-128** A fever goes on a land hex without one that touches charted sea. If there are more than the most of R-VOY-103 afterwards, the oldest one ends.

## 6. Building and loading

- **R-VOY-130** Roads follow R-BLD-2 to R-BLD-4, on edges that touch a land hex.
- **R-VOY-131** A settlement follows R-BLD-2, R-BLD-5 and R-BLD-6, on a corner that touches a land hex.
- **R-VOY-132** A wharf replaces one of the player's own settlements on a corner that touches a charted sea hex. The settlement piece returns to the player. A wharf is worth no more points than the settlement was.
- **R-VOY-133** A player has at most as many ships as wharves. A new ship goes on a charted sea hex that touches one of their wharves, without a raider.
- **R-VOY-134** A sea hex holds one ship of each player at most. Ships of different players share a hex freely.
- **R-VOY-135** Loading: the player pays for settlers, crew or a crate, and it goes into one of their ships that has room and touches any of their own buildings. A ship on a hex with a raider cannot load. There are crews only in a scenario with dens or raiders, and crates only in one with the mission `trust`.
- **R-VOY-136** A player can throw away cargo of their own ships. The cost is not returned.
- **R-VOY-137** Trade with the supply: a player gives equal cards for one. How many is the first rate of R-VOY-103 with one wharf, and also before that, and 1 less for each other wharf of theirs, down to the best rate. No other rate is taken, not even a worse one (R-TRADE-10). Trade between players follows section 10 of `rules.md`. Cargo and favours are never traded.

## 7. Sailing

- **R-VOY-140** The range of a ship in a turn is that of an empty ship, less 1 for each hold in use now. What it has sailed in this turn counts against it, so that cargo taken on board on the way slows it down and cargo that leaves it makes it faster. It can sail in several moves, and other things can happen in between.
- **R-VOY-141** A ship sails from sea hex to neighbouring sea hex, and each step takes 1. It takes a shortest way. The way passes only over charted sea hexes. A raider lets nobody in: no way passes over its hex or ends there. A ship that is there already can leave.
- **R-VOY-142** A ship does not end a move on a hex with another ship of the same player. It may pass over it.
- **R-VOY-143** **Charting.** A ship can turn over one uncharted hex next to it, which the player chooses. That takes the range of R-VOY-103, and a ship with less left cannot do it: a laden ship is a poor scout. A raider on the hex of the ship does not keep it from looking. The player gets one step in the mission `charts`.
- **R-VOY-144** **Founding.** Settlers on a ship found a settlement on a corner of the ship's hex, if the player has a piece left, the corner obeys the distance rule and it touches a land hex. No road is needed.
- **R-VOY-145** **Chase.** A ship on the hex of a raider or next to it can put one of its crews on that raider. The crew is spent, the raider goes into hiding, and the player takes its whole hoard. Nothing is left to luck.
- **R-VOY-146** What else a ship does at a coast or a site takes no range, and can be done with none left.

## 8. Missions

- **R-VOY-150** A scenario has some of the four missions. Each one gives its points in its own way:

| Mission | Points |
|---|---|
| `charts` | 1 each at 2, 4 and 7 steps |
| `trust` | 1 for each different people that the player has brought a crate |
| `dens` | 1 for each den that the player holds now |
| `cures` | 1 each at 2, 4, 6 and 9 steps |

Steps and crates are counted up to 99, and more of them change nothing.

### Charts: the great map

- **R-VOY-151** Every hex that a player charts is one step.

### Dens: held coasts

- **R-VOY-152** A den has a terrain, a disc and a garrison. At first the garrison is of nobody. Later it is of the player who holds the den.
- **R-VOY-153** **Storm.** A player storms a den that is not theirs with all their ships next to it at once. Together they need more crews on board than the garrison has. The attack uses up as many crews as the garrison had, and the garrison is gone. The other crews go ashore as the new garrison, up to the most of R-VOY-103, and only what is above that stays on board: an attacker cannot hold crews back. Crews leave the ships in the order of their numbers.
- **R-VOY-154** The holder can land more crews from a ship next to the den, one at a time, up to the most of R-VOY-103.
- **R-VOY-155** A den stays a site for the whole game. It changes hands as often as somebody storms it: one ship full of crews is always enough for that, because a den may have a single way in. Crews of several players never add up.

### Trust: favours

- **R-VOY-156** Four peoples live beyond the known sea: the Nerevi, the Oskani, the Veluma and the Tirrun. They are invented. Each has one village, where they have always lived. Nobody builds in it, takes it or moves them.
- **R-VOY-157** Every village wishes for crates of one resource. It shows which once it is charted. After each crate that it gets from anybody, it wishes for the next one of wood, brick, wool, wheat and ore, and then wood again.
- **R-VOY-158** A ship next to a village can give it a crate of the resource it wishes for. The people then owes the player a favour. Who still has a favour of that people cannot give them another crate.
- **R-VOY-159** A favour is used once, in the action phase of its player, and is gone. It cannot be used in the part of a turn in which it was earned: word has to reach the people first, and no two peoples can pay for each other without end.

| People | Favour |
|---|---|
| Nerevi | They read the currents: one ship of the player counts as if it had not sailed in this turn |
| Oskani | They trade on every coast: a crate of a resource that the player chooses comes on board a ship of theirs with room, wherever it is |
| Veluma | They share their harvest: the cards of R-VOY-103, of one resource that the player chooses, as far as the supply has them |
| Tirrun | They see far from their towers: the player charts one uncharted hex of their choice, wherever it is |

### Cures: moonblooms against the fever

- **R-VOY-160** A ship next to a grove can pick blooms while it has room and the grove has any. A 7 opens new ones (R-VOY-124).
- **R-VOY-161** A ship next to a hex with a fever can cure it with one bloom. The fever ends there. The player gets one step for each player who has a building on a corner of that hex, themselves too, and one step if nobody has.

### Victory

- **R-VOY-162** Points: settlement 1, wharf 1, longest road 2, and the missions. All of them are public. Points for dens are lost with the den.
- **R-VOY-163** R-WIN-2 to R-WIN-5 apply, with the points of the scenario in place of 10.

## 9. Scenarios

A map has the rows of `board.py`: hexes stand on a point, and neighbouring rows differ by one hex. The small map has rows of 6, 7, 8, 9, 8, 7 and 6 (51 hexes), and the large one of 8, 9, 10, 11, 10, 9 and 8 (65 hexes).

| Sign | Hex |
|---|---|
| `h` | home land |
| `.` | charted sea |
| `n` | uncharted, near region |
| `f` | uncharted, far region |

The scenarios are not steps of a course. Each joins two or three missions, no two join the same ones, and none has all four.

- **R-VOY-170** The pool of a region says how many hexes of each kind it has. Terrains of `n` land hexes and dens together are the first `n` of `mountains, forest, pasture, hills, fields`, repeated. Discs on uncharted hexes are the first `n` of `8 5 10 3 9 6 4 11 2 12`, repeated. Discs of the home land are the first `n` of `6 8 5 9 4 10 3 11 6 8 5 9 4 10 3 11 2 12 5 9 4 10 6 8`. Garrisons of nobody are the first `n` of `1 2`, repeated. Each list is shuffled on its own.
- **R-VOY-171** Every uncharted hex touches a charted sea hex that can be reached from the home land, so no content can leave a site out of reach.

### `first_light`: Primera luz

Nobody has ever rowed around the island. On the first clear morning there is smoke on every side.

Missions: charts, trust. Raiders: no. Points to win: 11.

```small
n n n n n n
n . . . . . n
n . h h h h . n
n . h h h h h . n
n . h h h h . n
n . . . . . n
n n n n n n
```

```large
n n n n n n n n
n . . . . . . . n
n . h h h h h h . n
n . h h h h h h h . n
n . h h h h h h . n
n . . . . . . . n
n n n n n n n n
```

| Map | Region | sea | land | den | village | grove |
|---|---|---|---|---|---|---|
| small | near | 5 | 13 | 0 | 4 | 0 |
| large | near | 7 | 15 | 0 | 4 | 0 |

### `moon_gardens`: Jardines de luna

A fever goes around the two home islands. An old healer remembers a white flower that opens only at night.

Missions: cures, charts. Raiders: no. Points to win: 11.

```small
. h h h h .
n . h h h . n
n . f . . f . n
f . . . . . . . f
n . f . . f . n
n . h h h . n
. h h h h .
```

```large
n . h h h h . n
n . h h h h h . n
n . f . f f . f . n
n . . . . . . . . . n
n . f . . . . f . n
n . h h h h h . n
n . h h h h . n
```

| Map | Region | sea | land | den | village | grove |
|---|---|---|---|---|---|---|
| small | near | 1 | 6 | 0 | 0 | 1 |
| small | far | 0 | 3 | 0 | 0 | 3 |
| large | near | 2 | 11 | 0 | 0 | 1 |
| large | far | 0 | 2 | 0 | 0 | 4 |

### `four_hearths`: Cuatro hogares

Four peoples have lived at the corners of the sea since long before anybody here learned to sail. Between them lie coasts that change hands every summer.

Missions: trust, dens. Raiders: yes. Points to win: 11.

```small
f f . . f f
f . . h . . f
n . h h h h . n
n . h h h h h . n
n . h h h h . n
f . . h . . f
f f . . f f
```

```large
f f . . . . f f
f . . h h h . . f
n n . h h h h . n n
n . . h h h h h . . n
n n . h h h h . n n
f . . h h h . . f
f f . . . . f f
```

| Map | Region | sea | land | den | village | grove |
|---|---|---|---|---|---|---|
| small | near | 1 | 4 | 1 | 0 | 0 |
| small | far | 0 | 5 | 3 | 4 | 0 |
| large | near | 2 | 6 | 2 | 0 | 0 |
| large | far | 0 | 5 | 3 | 4 | 0 |

### `watchfires`: Costas en vela

A narrow channel cuts the old land in two. On both sides fires burn all night: some against the fever, and some to say that this coast is taken.

Missions: dens, cures. Raiders: yes. Points to win: 8.

```small
f . . f h h
. f . h h h .
f . . . h h . f
f . n . . . n . f
f . h h . . . f
. h h h . f .
h h f . . f
```

```large
f . f f . h h .
. f . . . h h h .
f . . n . h h h . f
f . f . h . h . f . f
f . h h h . n . . f
. h h h . . . f .
. h h . f f . f
```

| Map | Region | sea | land | den | village | grove |
|---|---|---|---|---|---|---|
| small | near | 0 | 1 | 0 | 0 | 1 |
| small | far | 2 | 4 | 4 | 0 | 2 |
| large | near | 0 | 1 | 0 | 0 | 1 |
| large | far | 2 | 6 | 6 | 0 | 2 |

### `whole_horizon`: Todo el horizonte

The home land lies at the southern edge of the map, and everything else is north of it. Whoever goes far has a long way back with the flowers.

Missions: charts, trust, cures. Raiders: yes. Points to win: 12.

```small
f . f f . f
f . f . f . f
n . f . . f . n
n . . . . . . . n
. h h h h h h .
. h h h h h .
n h h h h n
```

```large
f f f f f f f f
f . . . . . . . f
n . f . . . . f . n
n . . h h h h h . . n
n . h h h h h h . n
n . h h h h h . n
n . . . . . . n
```

| Map | Region | sea | land | den | village | grove |
|---|---|---|---|---|---|---|
| small | near | 0 | 4 | 0 | 1 | 1 |
| small | far | 1 | 4 | 0 | 3 | 2 |
| large | near | 1 | 7 | 0 | 1 | 1 |
| large | far | 0 | 7 | 0 | 3 | 2 |

## 10. Online

- **O-VOY-101** What lies on an uncharted hex is known to the server alone. A view shows the hex as `uncharted` and nothing else, in every phase, also when the game is over. The pools of R-VOY-170 are public.
- **O-VOY-102** Cargo, garrisons, hoards, fevers, steps and favours are public. Hands are hidden as in R-INFO-1. A card that a raider takes is told to everybody, because it lies in his hoard from then on.
- **O-VOY-103** `engine_new` receives 700 bytes and uses them in this order: shuffle the home terrains; shuffle the home discs; for the near region and then the far one, shuffle the contents (listed as sea, land, den, village, grove), the terrains, the discs and the garrisons; shuffle the peoples `[nerevi, oskani, veluma, tirrun]`; shuffle the resources, of which the villages wish for the first ones; and with the mission `cures`, shuffle the home hexes at the sea in ascending order, of which the first ones have a fever. Hexes are filled in ascending order, near before far.
- **O-VOY-104** A theft of a raider uses one draw as in O-RAND-5. Contents are drawn only once, in `engine_new`, so charting uses no draw.
- **O-VOY-105** Each move of a ship names its last hex, and the engine finds the length of the way. A move that would only fail for lack of range is refused with `illegal_target`.
- **O-VOY-106** Ranked games have no expansion (O-EXP-7).
- **O-VOY-107** The state and the views have a `robber` in every game. Here he stands on the first charted sea hex and does nothing, and no screen shows him.

### Phases

| Phase | Who may act | Legal moves | Next phase |
|---|---|---|---|
| `Setup`, settlement | as in `rules.md` | `place_settlement`, which puts a wharf in round 1 and a settlement in round 2 | `Setup`, road |
| `Setup`, road | the same seat | in round 1 `place_road`, in round 2 `place_ship(hex)` | as in `rules.md` |
| `Roll`, `Discard` | as in `rules.md` | as in `rules.md`, without cards | as in `rules.md`; on a 7 with raiders or fevers and a place for them `trouble` in place of `MoveRobber`, and else `Main` |
| `trouble` | active player | `move_raider(raider, hex)`, `bring_fever(hex)` | `raid` with two or more opponents to choose from, else `Main` |
| `raid` | active player | `raid(seat)` | `Main` |
| `Main` | active player | `build_road`, `build_settlement`, `build_wharf(corner)`, `build_ship(hex)`, `load(ship, cargo)`, `throw_away(ship, cargo)`, `sail(ship, hex)`, `chart(ship, hex)`, `found(ship, corner)`, `storm(hex)`, `land_crew(ship, hex)`, `give_crate(ship, hex)`, `pick_bloom(ship, hex)`, `cure(ship, hex)`, `chase(ship, raider)`, `ask_nerevi(ship)`, `ask_oskani(ship, resource)`, `ask_veluma(resource)`, `ask_tirrun(hex)`, `trade_supply`, `offer_trade`, `cancel_offer`, `confirm_trade`, `end_turn` | `Main`; after `end_turn` the next turn |
| `Main` | each opponent | the answers of `rules.md` | `Main` |

A ship is named by its number, 0 to 3, among those of its owner. A ship keeps its number, and ships never leave the map.

### Default moves

O-TIME-2 applies, with these additions. Every one of them is always legal.

| Phase | Default |
|---|---|
| `Setup`, road, in round 2 | `place_ship` on the lowest legal hex |
| `trouble` | the lowest raider, to the lowest legal hex without a building of the player around it. Without raiders a fever, on the lowest legal hex without a building of the player. If there is no such hex, the lowest legal one |
| `raid` | as `Steal` |

## 11. Invariants

INV-1, INV-3 to INV-7 and INV-10 hold, with the points of the scenario. INV-1 counts the hoards of raiders and the crates on board as cards that left the hands: a crate went to the supply when it was packed, and a hoard is no part of the supply. A settlement that a ship founded counts as a building for INV-3. These are added:

- **INV-VOY-101** For each player, pieces on the map plus pieces left equal R-VOY-103, and there are never more ships than wharves.
- **INV-VOY-102** No ship carries more than its holds, and two ships of a player are never on the same hex.
- **INV-VOY-103** Ships and raiders are on charted sea hexes. Buildings touch a land hex, and wharves touch a charted sea hex.
- **INV-VOY-104** Every den has a garrison of 1 crew up to the most.
- **INV-VOY-105** Fevers lie on different land hexes, and there are no more than the most.
- **INV-VOY-106** No grove has more blooms than the most.
- **INV-VOY-108** No hoard has as many cards as are too many for it.
- **INV-VOY-107** The hexes of the view are those of the state, except that each uncharted one says only that.

## 12. Errors

The moves of Voyages go through the same codes in the same order. A base move that Voyages does not have or does in another way is in the table too:

| Code | Case | Rule |
|---|---|---|
| `wrong_phase` | A move of `main` in `roll`, `discard` or a phase of the expansion | R-TURN-3 |
| | Any other move outside its phase | O-MOVE-1 |
| `seat_may_not_act` | `place_ship`: another seat places | R-SET-1 |
| | Any other move, by an opponent | R-TURN-6 |
| `malformed_move` | A hex or a corner that this map does not have, or a raider that no game has. One that only this scenario does not have is no target. A number that no board or game can have is a wrong shape of the schema, and comes before the rows of phase and seat | O-MOVE-1 |
| `nothing_left` | `build_city` | R-VOY-101 |
| | `build_wharf`, `build_ship`, `found`: no piece left | R-BLD-2 |
| `illegal_target` | `place_settlement` in round 1: no charted sea there | R-VOY-113 |
| | `place_road` in round 2. `place_ship`: not a charted sea hex | R-VOY-114 |
| | `build_wharf`: no own settlement at charted sea | R-VOY-132 |
| | `build_ship`: as many ships as wharves, no charted sea hex at an own wharf, or a raider is there | R-VOY-133 |
| | `build_ship`: an own ship is there | R-VOY-134 |
| | `load`: no such ship, no own building there, no room, a raider is there, or a crew or a crate in a scenario that has no use for it | R-VOY-135 |
| | `throw_away`: no such ship or cargo | R-VOY-136 |
| | `sail`: no such ship | R-VOY-140 |
| | `sail`: not charted sea, the hex it is on, a raider is there, or too far | R-VOY-141 |
| | `sail`: an own ship is there | R-VOY-142 |
| | `chart`: no such ship, no uncharted hex beside it, or not enough range left | R-VOY-143 |
| | `found`: no settlers or no such ship, or no free corner on land beside it | R-VOY-144 |
| | `found`: too close to a building | R-BLD-6 |
| | `chase`: no crew, or no raider beside the ship | R-VOY-145 |
| | `storm`: no den that is somebody else's, or not enough crews beside it | R-VOY-153 |
| | `land_crew`: no own den beside the ship, it is full, or no crew on board | R-VOY-154 |
| | `give_crate`: no village beside the ship, not the crate it wishes for, or its favour is not used yet | R-VOY-158 |
| | `ask_...`: no favour of that people, or one earned in this part of the turn. `ask_nerevi`: no such ship that has sailed. `ask_oskani`: no such ship with room. `ask_tirrun`: the hex is charted | R-VOY-159 |
| | `pick_bloom`: no grove with blooms beside the ship, or no room | R-VOY-160 |
| | `cure`: no bloom, or no fever beside the ship | R-VOY-161 |
| | `move_raider`: no such raider in this scenario, not charted sea, or a raider is there | R-VOY-126 |
| | `move_raider`, `bring_fever`: on or next to an own ship | R-VOY-125 |
| | `raid`: a seat that is not a target | R-VOY-127 |
| | `bring_fever`: a scenario without fever, no land at charted sea, or it has one | R-VOY-128 |
| `not_enough_cards` | `build_wharf`, `build_ship`, `load` | R-VOY-102 |
| `supply_empty` | `ask_veluma`: the supply has none of them | R-VOY-159 |

## 13. Events

Voyages, all of the type `expansion` unless they are events of the base game:

| Move | Events |
|---|---|
| `place_settlement` in round 1, `build_wharf` | `wharf_built` |
| `place_ship`, `build_ship` | `ship_built` |
| `roll_dice`, `discard` | As in the base game, and with the last one of a 7 `blooms_opened`? |
| `move_raider` | `raider_moved`, and with one opponent to rob `raider_robbed`, `hoard_buried`? |
| `raid` | `raider_robbed`, `hoard_buried`? |
| `bring_fever` | `fever_came` |
| `load`, `throw_away`, `found` | `loaded`, `thrown_away`, `founded` |
| `sail`, `chart` | `sailed`, `hex_charted` |
| `chase` | `raider_chased` |
| `storm`, `land_crew` | `den_stormed`, `crew_landed` |
| `give_crate` | `crate_given` |
| `ask_nerevi`, `ask_oskani`, `ask_veluma`, `ask_tirrun` | `favour_used`, and for the Tirrun `hex_charted` |
| `pick_bloom`, `cure` | `bloom_picked`, `cured` |

## 14. What keeps it our own

The genre has ships that carry cargo, hidden hexes and hostile ships, and so has this game. What follows is ours, and a change must not trade it for what a published game of the genre does:

- There is no currency. Trade gets better with wharves.
- A ship has one number, its range, and its cargo pays for it. No card and no coin buys movement; only a favour, once, gives a ship its range again.
- The first ship starts out at sea, wherever its player wants it, and not in a harbour.
- Ships sail in the action phase, between building and trading. There is no part of a turn for them.
- A wharf gives a ship and a better rate, and no point.
- A den is held by one player and can be lost. Crews of several players never add up, and nobody gets a share.
- Peoples give favours that are used up. No people gives a lasting advantage.
- What a ship brings home goes to wherever the fever is, and is worth what it does for others.
- Raiders belong to nobody and keep what they take, for whoever drives them off. No toll and no die.
- Two missions count steps and two count what a player has. None has a prize for being ahead.
- No scenario is the course, and none is "everything".
