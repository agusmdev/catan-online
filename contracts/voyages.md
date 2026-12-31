# Voyages: the rules

`voyages` is an expansion about exploring by ship. Players see it as **Aguas sin nombre**. The rules, scenarios, maps, peoples, names and numbers are our own. No text, map or story of a published game was used.

- `rules.md` applies except where this file changes it. IDs start with `R-VOY-`, or `O-VOY-` for what only an online game needs. An ID is never reused.
- Sections 3, 8 and 9 are data. `contracts/voyages.py` reads them, checks them and writes the tables of the engine and the browser. A number that is written here is written nowhere else.

## 1. The idea

Everybody starts on the same home land: one island, or two close to each other. The sea around it is known, and what lies beyond is not. Ships carry people and goods, find out what is there, found settlements on new coasts and take part in missions. The first player with the points of the scenario on their own turn wins.

## 2. Words

| Code | Meaning | Players see |
|---|---|---|
| `wharf` | A settlement on the coast that builds and loads ships | embarcadero |
| `ship` | A piece on a sea hex that carries cargo | navío |
| `settlers` | Cargo that founds a settlement | pobladores |
| `crew` | Cargo that helps at a den or drives off a raider | tripulación |
| `crate` | Cargo: two cards of one resource, packed | fardo |
| `bloom` | Cargo: a moonbloom, the rare good | flor de luna |
| `silver` | The currency | plata |
| `raider` | A hostile ship that belongs to nobody | corsario |
| `den` | A site where raiders live | escondite |
| `village` | A site where one of the four island peoples lives | aldea |
| `grove` | A site where moonblooms grow | jardín de luna |
| `infirmary` | The site that heals with moonblooms | Casa de Sanación |
| `uncharted` | A hex nobody has seen yet | sin explorar |
| `mission`, `step`, `banner` | A common task, progress in it, and the point for who leads the way | misión, paso, estandarte |
| `voyage` | The phase of a turn in which ships move | travesía |

A **land hex** has a terrain and a disc. A **site** is a den, a village, a grove or the infirmary. A site is not a land hex and produces nothing. A **charted** hex is one that is not uncharted.

## 3. Pieces, costs and numbers

- **R-VOY-1** There are no development cards, awards, cities, ports or robber. Everything of `rules.md` that is about them does not apply.
- **R-VOY-2** Costs. The supply takes the cards.

| Item | Cost |
|---|---|
| road | 1 wood, 1 brick |
| settlement | 1 wood, 1 brick, 1 wool, 1 wheat |
| wharf | 1 brick, 2 ore |
| ship | 1 wood, 1 wool |
| settlers | 1 wood, 1 brick, 1 wool, 1 wheat |
| crew | 1 wheat, 1 ore |

- **R-VOY-3** Numbers.

| Constant | Value |
|---|---|
| Roads, settlements, wharves, ships per player | 15, 5, 4, 3 |
| Holds of a ship | 2 |
| Holds that settlers, crew, a crate and a bloom take | 2, 1, 1, 1 |
| Cards in a crate | 2 |
| Movement of a ship in a voyage | 4 |
| Movement from a fair wind, and its price in silver | 2, 1 |
| Silver at the start | 2 |
| Silver for a roll that gives nothing | 1 |
| Most silver a player can hold | 50 |
| Price of a card in silver, and most cards bought in a turn | 2, 2 |
| Toll in silver | 1 |
| Rate of the supply | 3 |
| Total that drives off a raider, and its reward in silver | 5, 2 |
| Silver for each land hex charted | 1 |
| Silver for each bloom delivered | 1 |
| Crates that one player can give to one village | 2 |
| Raiders with 3 or 4 players, and with 5 or 6 | 1, 2 |

- **R-VOY-4** The supply has 19 cards of each resource, or 24 with 5 or 6 players. Silver has no limit in the supply. What a player would get above the most they can hold is lost.

## 4. Setup

- **R-VOY-10** The host chooses the scenario. The number of players chooses its small map (3 or 4) or its large map (5 or 6).
- **R-VOY-11** Home hexes get terrains and discs at random. Every uncharted hex gets its content at random from the pool of its region. Nothing is swapped afterwards.
- **R-VOY-12** The first player is chosen by R-FIRST-1.
- **R-VOY-13** Round 1, clockwise: each player places a wharf on an empty coast corner of the home land that obeys the distance rule, and then a ship on a sea hex that touches it.
- **R-VOY-14** Round 2, in reverse order: each player places a settlement on any empty corner of the home land that obeys the distance rule, and then a road on an edge that touches it. They take one card for each land hex around that settlement.
- **R-VOY-15** Each player starts with the silver of R-VOY-3. Raiders start off the map, in hiding.

## 5. Turn

- **R-VOY-20** A turn has a roll, then building, then a voyage. The voyage is optional: a player can end the turn while building.
- **R-VOY-21** In the building part the active player builds, loads ships, buys cards with silver and trades, in any order. Once the voyage starts none of this is possible until the next turn, except throwing cargo away.
- **R-VOY-22** With 5 or 6 players the second part of a paired turn (R-BIG-8) has a building part and a voyage too, without a roll.

### Production

- **R-VOY-23** A settlement and a wharf produce one card each for every land hex they touch, by R-PROD-2 to R-PROD-7. Sites and uncharted hexes produce nothing.
- **R-VOY-24** After a roll that is not 7, each player who got no card takes the silver of R-VOY-3. A shortage in the supply counts as no card.

### Seven

- **R-VOY-25** On a 7 players discard by R-SEVEN-1 to R-SEVEN-4. Nobody gets silver. If the scenario has raiders, the active player then moves one.
- **R-VOY-26** The raider goes to any charted sea hex other than its own, but not to one with another raider. A raider in hiding comes out this way.
- **R-VOY-27** The active player then takes one card at random from one opponent who has a ship on that hex or a building on a corner of it. With several such opponents the active player chooses. With none, or with an opponent without cards, nothing is taken. The Tirrun protect their friends (R-VOY-65): those cannot be chosen.

## 6. Building part

- **R-VOY-30** Roads follow R-BLD-2 to R-BLD-4, on edges that touch a land hex.
- **R-VOY-31** A settlement follows R-BLD-2, R-BLD-5 and R-BLD-6, on a corner that touches a land hex.
- **R-VOY-32** A wharf replaces one of the player's own settlements on a corner that touches a charted sea hex. The settlement piece returns to the player.
- **R-VOY-33** A new ship goes on a charted sea hex that touches one of the player's own wharves. There may be no raider and no other ship of that player there. It can sail in the same turn.
- **R-VOY-34** A sea hex holds one ship of each player at most. Ships of different players share a hex freely.
- **R-VOY-35** Loading: the player pays for settlers, crew or a crate, and it goes into one of their ships that has room and touches one of their own wharves. A ship on a hex with a raider cannot load.
- **R-VOY-36** A player can throw away cargo of their own ships, in the building part and in the voyage. The cost is not returned.
- **R-VOY-37** With silver the player buys cards of their choice from the supply, at the price and up to the number of R-VOY-3. The supply must have the card.
- **R-VOY-38** Trade with the supply is always 3 equal cards for 1. Trade between players follows section 10 of `rules.md`. Silver and cargo are never traded between players.

## 7. Voyage

- **R-VOY-40** Each ship of the active player has the movement of R-VOY-3 for this voyage. It can be spent in several moves, and other ships can move in between.
- **R-VOY-41** A ship sails from sea hex to neighbouring sea hex, and each step takes 1 movement. It takes a shortest way. The way passes only over charted sea hexes that touch no uncharted hex and have no raider. The hex where it ends may be of either kind.
- **R-VOY-42** A ship does not end a move on a hex with another ship of the same player. It may pass over it.
- **R-VOY-43** **Charting.** When a ship arrives on a hex that touches uncharted hexes, all of them are turned over, and the ship has no movement left. The player gets the silver of R-VOY-3 for each land hex among them, and one step in the mission `charts` for each hex.
- **R-VOY-44** **Fair wind.** Once in a voyage each ship can get more movement for silver, by R-VOY-3. It cannot be bought for a ship that charted something or failed in a chase in this voyage.
- **R-VOY-45** **Toll.** Whoever sails onto the hex of a raider pays the toll. Without the silver the ship cannot go there.
- **R-VOY-46** **Founding.** Settlers on a ship found a settlement on a corner of the ship's hex, if the player has a piece left, the corner obeys the distance rule and it touches a land hex. No road is needed.
- **R-VOY-47** **Chase.** A ship with crew on the hex of a raider, or next to it, can chase it once in a voyage. The player rolls one die and adds 1 for each crew on that ship after the first. With the total of R-VOY-3 or more the raider goes into hiding, and the player gets the reward and one step in the mission `dens`, if the scenario has it. Otherwise the ship has no movement left. The crew stays on board.
- **R-VOY-48** What a ship does at a coast or a site takes no movement, and can be done with none left.

## 8. Missions

- **R-VOY-50** A scenario has some of the four missions. A player's steps in a mission only go up, and are counted up to 99. These steps give points, one each:

| Mission | First point | Second point | Third point |
|---|---|---|---|
| `charts` | 3 | 6 | 10 |
| `dens` | 1 | 3 | 5 |
| `blooms` | 1 | 3 | 5 |
| `trust` | 1 | 3 | 5 |

- **R-VOY-51** The first player to get the second point of a mission takes its banner, worth 1 point. It never changes hands. If a den brings several players there at once, it goes to the first of them clockwise, starting with the active player.

### Charts: the great map

- **R-VOY-52** Every hex that a player charts is one step (R-VOY-43).

### Dens: free coasts

- **R-VOY-55** Every den shows its strength, its terrain and its disc once it is charted.
- **R-VOY-56** A ship next to a den can land crew there, one at a time. The crew stays until the den falls.
- **R-VOY-57** When the crews of all players at a den add up to its strength, it falls at once. Those with the most crews there get 2 steps each, and everybody else with crew there gets 1. All crews leave the game.
- **R-VOY-58** A den that fell is a land hex with its terrain and its disc from then on.

### Trust: friendly hands

- **R-VOY-60** Four peoples live beyond the known sea: the Nerevi, the Oskani, the Veluma and the Tirrun. They are invented. Each has one village, where they have always lived. Nobody builds in it, takes it or moves them.
- **R-VOY-61** Every village asks for crates of one resource, different for each village. It shows which once it is charted.
- **R-VOY-62** A ship next to a village can give it a crate of that resource. That is one step. Each player can give each village as many crates as R-VOY-3 says.
- **R-VOY-63** With the first crate the player becomes a friend of that people. The people teaches them something, for the rest of the game. Any number of players can be friends of the same people.
- **R-VOY-64** The Nerevi read the currents: each ship of a friend has 1 movement more. The Oskani know how to stow: each ship of a friend has 1 hold more.
- **R-VOY-65** The Veluma share their harvest: a friend gets 1 silver more when a roll gives nothing. The Tirrun keep watch: a friend adds 1 to the die in a chase, pays no toll and cannot be chosen by R-VOY-27.
- **R-VOY-66** What is taught works at once. In the voyage in which it is learned, every ship of the player gets the movement of the Nerevi too, also one that has used up its own, but not one that charted something or failed in a chase.

### Blooms: moonblooms

- **R-VOY-70** A grove has as many blooms as there are players in the game. They do not grow back.
- **R-VOY-71** A ship next to a grove can pick blooms while it has room and the grove has any.
- **R-VOY-72** A ship next to the infirmary can deliver blooms. Each is one step and gives the silver of R-VOY-3.

### Victory

- **R-VOY-75** Points: settlement 1, wharf 2, mission points and banners. All of them are public.
- **R-VOY-76** R-WIN-2 to R-WIN-5 apply, with the points of the scenario in place of 10.

## 9. Scenarios

A map has the rows of `board.py`: hexes stand on a point, and neighbouring rows differ by one hex. The small map has rows of 6, 7, 8, 9, 8, 7 and 6 (51 hexes), and the large one of 8, 9, 10, 11, 10, 9 and 8 (65 hexes).

| Sign | Hex |
|---|---|
| `h` | home land |
| `.` | charted sea |
| `S` | infirmary |
| `n` | uncharted, near region |
| `f` | uncharted, far region |

- **R-VOY-80** The pool of a region says how many hexes of each kind it has. Terrains of `n` land hexes and dens together are the first `n` of `mountains, forest, pasture, hills, fields`, repeated. Discs on uncharted hexes are the first `n` of `8 5 10 3 9 6 4 11 2 12`, repeated. Discs of the home land are the first `n` of `6 8 5 9 4 10 3 11 6 8 5 9 4 10 3 11 2 12 5 9 4 10 6 8`. Strengths of dens are the first `n` of `2 3`, repeated. Each list is shuffled on its own.
- **R-VOY-81** Every uncharted hex touches a charted sea hex that can be reached from the home land, so no content can leave a site out of reach.

### `first_light`: Primera luz

The short introduction. The island wakes up, and nobody has ever rowed around it.

Missions: charts. Raiders: no. Points to win: 11.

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
| small | near | 6 | 16 | 0 | 0 | 0 |
| large | near | 7 | 19 | 0 | 0 | 0 |

### `watchfires`: Costas en vela

Fires burn along the coast all night. Somebody on the far shore is watching them.

Missions: dens. Raiders: yes. Points to win: 12.

```small
h h . . . f
h h . n n . f
h h h . n . f f
h h h . n . . . f
h h h . n . f f
h h . n n . f
h h . . . f
```

```large
h . . . . . f f
h h h . n n . . f
h h h h . n . f f f
h h h h . n n . . . f
h h h h . n . f f f
h h h . n n . . f
h . . . . . f f
```

| Map | Region | sea | land | den | village | grove |
|---|---|---|---|---|---|---|
| small | near | 1 | 5 | 1 | 0 | 0 |
| small | far | 1 | 4 | 4 | 0 | 0 |
| large | near | 1 | 6 | 1 | 0 | 0 |
| large | far | 1 | 6 | 6 | 0 | 0 |

### `moon_gardens`: Jardines de luna

A fever goes around the two home islands. An old healer remembers a white flower that opens only at night.

Missions: blooms, charts. Raiders: yes. Points to win: 14.

```small
. h h h h .
n . h h h . n
n . f . . f . n
f . . . S . . . f
n . f . . f . n
n . h h h . n
. h h h h .
```

```large
n . h h h h . n
n . h h h h h . n
n . f . f f . f . n
n . . . . S . . . . n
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

Smoke rises at the four corners of the sea. Four peoples have lived there since long before anybody here learned to sail.

Missions: trust, dens. Raiders: yes. Points to win: 15.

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

### `whole_horizon`: Todo el horizonte

Everything at once: the map, the dens, the flowers and the four peoples. The complete game.

Missions: charts, dens, blooms, trust. Raiders: yes. Points to win: 17.

```small
f . f f . f
f . f . f . f
n . f . . f . n
n . . . S . . . n
. h h h h h h .
. h h h h h .
n h h h h n
```

```large
f f f f f f f f
f . . . . . . . f
n . f . S . . f . n
n . . h h h h h . . n
n . h h h h h h . n
n . h h h h h . n
n . . . . . . n
```

| Map | Region | sea | land | den | village | grove |
|---|---|---|---|---|---|---|
| small | near | 0 | 2 | 2 | 1 | 1 |
| small | far | 0 | 3 | 2 | 3 | 2 |
| large | near | 1 | 4 | 3 | 1 | 1 |
| large | far | 0 | 4 | 3 | 3 | 2 |

## 10. Online

- **O-VOY-1** What lies on an uncharted hex is known to the server alone. A view shows the hex as `uncharted` and nothing else, in every phase, also when the game is over. The pools of R-VOY-80 are public.
- **O-VOY-2** Silver, cargo, crews at dens, steps, banners and friendships are public. Everybody also hears which card somebody buys with silver, as in a trade with the supply (O-VIEW-4). Hands are hidden as in R-INFO-1.
- **O-VOY-3** `engine_new` receives 700 bytes and uses them in this order: shuffle the home terrains; shuffle the home discs; for the near region and then the far one, shuffle the contents (listed as sea, land, den, village, grove), the terrains, the discs and the strengths; shuffle the peoples `[nerevi, oskani, veluma, tirrun]`; shuffle the resources, of which the villages ask for the first ones. Hexes are filled in ascending order, near before far.
- **O-VOY-4** A theft uses one draw as in O-RAND-5, and a chase uses `draw(6) + 1`. Contents are drawn only once, in `engine_new`, so charting uses no draw.
- **O-VOY-5** Each move of a ship names its last hex, and the engine finds the length of the way. A move that would only fail for lack of movement is refused with `illegal_target`.
- **O-VOY-6** A mission step that a player gets in the turn of another can bring them to the points of the scenario. By R-WIN-5 they win at the start of their own next part.
- **O-VOY-7** Ranked games have no expansion (O-EXP-7).
- **O-VOY-8** The state and the views have a `robber` in every game. Here he stands on the first charted sea hex and does nothing, and no screen shows him.

### Phases

| Phase | Who may act | Legal moves | Next phase |
|---|---|---|---|
| `Setup`, settlement | as in `rules.md` | `place_settlement`, which puts a wharf in round 1 and a settlement in round 2 | `Setup`, road |
| `Setup`, road | the same seat | in round 1 `place_ship(hex)`, in round 2 `place_road` | as in `rules.md` |
| `Roll`, `Discard` | as in `rules.md` | as in `rules.md`, without cards | as in `rules.md`; on a 7 with raiders, `move_raider` in place of `MoveRobber`, and without them `Main` |
| `move_raider` | active player | `move_raider(raider, hex)` | `raid` with two or more opponents to choose from, else `Main` |
| `raid` | active player | `raid(seat)` | `Main` |
| `Main` | active player | `build_road`, `build_settlement`, `build_wharf(corner)`, `build_ship(hex)`, `load(ship, cargo)`, `throw_away(ship, cargo)`, `buy_card(resource)`, `trade_supply`, `offer_trade`, `cancel_offer`, `confirm_trade`, `set_sail`, `end_turn` | `Main`; after `set_sail`, `voyage`; after `end_turn` the next turn |
| `Main` | each opponent | the answers of `rules.md` | `Main` |
| `voyage` | active player | `sail(ship, hex)`, `fair_wind(ship)`, `found(ship, corner)`, `land_crew(ship, hex)`, `give_crate(ship, hex)`, `pick_bloom(ship, hex)`, `deliver_bloom(ship)`, `chase(ship, raider)`, `throw_away(ship, cargo)`, `end_turn` | `voyage`; after `end_turn` the next turn |

`set_sail` needs a ship. A ship is named by its number, 0 to 2, among those of its owner. A ship keeps its number, and ships never leave the map.

### Default moves

O-TIME-2 applies, with these additions. Every one of them is always legal.

| Phase | Default |
|---|---|
| `Setup`, road, in round 1 | `place_ship` on the lowest legal hex |
| `move_raider` | the lowest raider, to the lowest legal hex without a ship or a building of the player around it; if there is none, to the lowest legal hex |
| `raid` | as `Steal` |
| `voyage` | `end_turn` |

## 11. Invariants

INV-1, INV-3 to INV-7 and INV-10 hold, with the points of the scenario. A settlement that a ship founded counts as a building for INV-3. These are added:

- **INV-VOY-1** For each player, pieces on the map plus pieces left equal R-VOY-3.
- **INV-VOY-2** No ship carries more than its holds, and two ships of a player are never on the same hex.
- **INV-VOY-3** Ships and raiders are on charted sea hexes. Buildings touch a land hex, and wharves touch a charted sea hex.
- **INV-VOY-4** A den on the map has fewer crews than its strength.
- **INV-VOY-5** Blooms left in groves, on ships, delivered and thrown away add up to the groves times the players.
- **INV-VOY-6** Every banner is held by a player with the second point of its mission, or by nobody if nobody has it.
- **INV-VOY-7** The hexes of the view are those of the state, except that each uncharted one says only that.

## 12. Errors

The moves of Voyages go through the same codes in the same order. A base move that Voyages does not have or does in another way is in the table too:

| Code | Case | Rule |
|---|---|---|
| `wrong_phase` | A move of `main` other than `end_turn`, in `roll`, `discard` or a phase of the expansion | R-TURN-3 |
| | Any other move outside its phase | O-MOVE-1 |
| `seat_may_not_act` | `place_ship`: another seat places | R-SET-1 |
| | Any other move, by an opponent | R-TURN-6 |
| `malformed_move` | A hex, a corner or a raider that this game does not have | O-MOVE-1 |
| `nothing_left` | `build_city` | R-VOY-1 |
| | `build_wharf`, `build_ship`, `found`: no piece left | R-BLD-2 |
| `illegal_target` | `place_settlement` in round 1: no charted sea there. `place_road` in round 1. `place_ship`: not a sea hex at the new wharf | R-VOY-13 |
| | `build_wharf`: no own settlement at charted sea | R-VOY-32 |
| | `build_ship`: no charted sea hex at an own wharf, or a raider is there | R-VOY-33 |
| | `build_ship`: an own ship is there | R-VOY-34 |
| | `load`: no such ship, no wharf, no room, or a raider is there | R-VOY-35 |
| | `throw_away`: no such ship or cargo | R-VOY-36 |
| | `buy_card`: two were bought in this turn | R-VOY-37 |
| | `set_sail`: no ship | R-VOY-20 |
| | `sail`: no such ship | R-VOY-40 |
| | `sail`: not charted sea, the hex it is on, or too far | R-VOY-41 |
| | `sail`: an own ship is there | R-VOY-42 |
| | `fair_wind`: no such ship, it had one, or it may not sail on | R-VOY-44 |
| | `found`: no settlers or no such ship, or no free corner on land beside it | R-VOY-46 |
| | `found`: too close to a building | R-BLD-6 |
| | `chase`: no crew, no raider beside the ship, or it chased already | R-VOY-47 |
| | `land_crew`: no den beside the ship, or no crew on it | R-VOY-56 |
| | `give_crate`: no village beside the ship, not the crate it asks for, or it has two from this player | R-VOY-62 |
| | `pick_bloom`: no grove with blooms beside the ship, or no room | R-VOY-71 |
| | `deliver_bloom`: no bloom, or the infirmary is not beside the ship | R-VOY-72 |
| | `move_raider`: not charted sea, or a raider is there | R-VOY-26 |
| | `raid`: a seat that is not a target | R-VOY-27 |
| `not_enough_cards` | `build_wharf`, `build_ship`, `load` | R-VOY-2 |
| | `buy_card`: not enough silver | R-VOY-37 |
| | `sail`: no silver for the toll | R-VOY-45 |
| | `fair_wind`: no silver | R-VOY-44 |
| `supply_empty` | `buy_card` | R-VOY-37 |

## 13. Events

Voyages, all of the type `expansion` unless they are events of the base game. `banner_taken` follows a move that gives steps, if it happened:

| Move | Events |
|---|---|
| `place_settlement` in round 1, `build_wharf` | `wharf_built` |
| `place_ship`, `build_ship` | `ship_built`. After the first one nothing starts: the phase shows who places next |
| `roll_dice` | As in the base game, and after `resources_produced`, `silver_paid`? |
| `move_raider` | `raider_moved`. With one opponent to rob, the theft, as for `raid` |
| `raid` | `theft_empty`, or `theft_seen` and `theft_hidden` |
| `load`, `throw_away`, `buy_card`, `set_sail`, `fair_wind`, `found` | `loaded`, `thrown_away`, `card_bought`, `sail_set`, `wind_bought`, `founded` |
| `sail` | `sailed`, `hexes_charted`? |
| `chase` | `raider_chased` |
| `land_crew` | `crew_landed`, `den_fell`? |
| `give_crate`, `pick_bloom`, `deliver_bloom` | `crate_given`, `bloom_picked`, `bloom_delivered` |
