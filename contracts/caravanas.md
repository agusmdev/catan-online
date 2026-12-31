# Rules of "Caravanas y Fronteras"

An expansion of our own about trade, transport and the border. Nothing here comes from a printed game: scenarios, goals, layouts, numbers, names and wording are ours. `contracts/rules.md` holds the base rules, and everything there still applies unless a rule here changes it.

- IDs start with `CF-`. An ID is never reused. Tests cite IDs.
- The code of the expansion is `caravanas`. It is not combined with another expansion.
- A **round** starts with each first part of a turn that belongs to the first player. Round 1 starts with turn 1.

## 1. The choice

- **CF-CFG-1** A game chooses one scenario and any of three variants: `{scenario, variants: {chronicles, gentle_robber, harbour_guild}}`.

| Scenario | Spanish for players | Players | Points to win | In one line |
|---|---|---|---|---|
| `open_road` | Camino abierto | 3 to 6 | 10 | The base game with one or more variants |
| `duel` | Duelo de sendas | 2 | 10 | Two players, and free settlers that grow between them |
| `fair` | La feria errante | 3 to 6 | 12 | Coins, prices that move, and charters |
| `river_mills` | Molinos del río | 3 to 6 | 11 | A river to bridge, mills, and a lake that gives |
| `lanterns` | La caravana de los faroles | 3 to 6 | 12 | Sealed bids for the way of one caravan |
| `coast_fires` | Fuegos en la costa | 3 to 6 | 12 | Riders drive raiders off the coast |
| `workshops` | La ronda de los talleres | 3 to 6 | 15 | Wagons carry orders between workshops |

- **CF-CFG-2** `open_road` needs at least one variant. The others take any number, none included.
- **CF-CFG-3** With `harbour_guild` a game needs one point more to win.
- **CF-CFG-4** The board is always `variable`: R-VAR for 2 to 4 players, R-BIG for 5 and 6. Paired turns (R-BIG-8) apply with 5 and 6. The second part of a turn may use everything that this document allows in the action phase.
- **CF-CFG-5** Ranked games never use the expansion.

## 2. Coins

- **CF-COIN-1** In `fair` and `workshops` each player has coins. They are public, come from an endless chest, are not resource cards, and do not count for a 7. They cannot be stolen or traded between players.

## 3. Variants

### Chronicles: a deck in place of the dice

- **CF-CHR-1** The deck has 36 cards, one for each result of two dice. A roll of the dice in `roll` takes the top card, and its two dice count as rolled. The rolls for first player stay dice.
- **CF-CHR-2** The last 6 cards of a shuffled deck are never drawn. When 30 have been drawn, all 36 are shuffled again before the next draw. How many are left to draw is public, their order is not.
- **CF-CHR-3** 18 cards have an event. It happens after the card is shown and before production. The dice of each event are:

| Event | Spanish | Dice | What happens |
|---|---|---|---|
| `fair_wind` | Viento a favor | 1-2, 3-5, 6-3 | In this part of the turn the active player trades any resource with the supply at 3:1 |
| `soft_rain` | Lluvia mansa | 2-3, 5-4, 4-1 | Fields and pastures that produce now give one more card for each building |
| `deep_vein` | Veta honda | 3-2, 4-5, 2-6 | The same for hills and mountains |
| `road_crew` | Cuadrilla real | 1-4, 6-4 | The active player takes 1 wood and 1 brick from the supply, as far as it has them |
| `merchantmen` | Barcos mercantes | 2-4, 5-3, 4-6 | Each player with a building on a 2:1 port takes 1 card of its resource. Seats go clockwise from the active player, while the supply lasts |
| `amnesty` | Amnistía | 3-6, 5-1 | The robber goes to the desert, the one with the lowest number. In `river_mills` that is a lake |
| `open_hand` | Mano tendida | 4-2, 6-2 | Each player who trails (CF-GEN-1) takes 1 gift (CF-GIFT-1) |

- **CF-GIFT-1** A **gift** is a card of the player's choice from the supply. Gifts are taken after production, one card a move, in any order of seats. If the supply is empty, the gifts that are left are lost.

### The gentle robber

- **CF-GEN-1** A player **trails** when nobody has fewer public points and somebody has more.
- **CF-GEN-2** With `gentle_robber`, nobody steals from a player who trails. They are not a target in R-ROB-3 and R-ROB-4.
- **CF-GEN-3** The hex of the robber still gives 1 card for each building, also for a city, of a player who trails.
- Who trails is asked at the moment of the theft and of the roll.

### The harbour guild

- **CF-GUILD-1** With `harbour_guild`, a player with buildings on two different ports has 1 more point, and with three or more, 2 more. Several buildings on one port count once. The points are public.

## 4. Duel (`duel`)

- **CF-DUEL-1** Exactly two players, on the small board. The free settlers are a third colour that nobody plays. In views and states their pieces carry the seat number 2, which is no seat of the game: they never act, receive cards, get robbed, hold an award or win. They have the pieces of R-COMP-7, without cities.
- **CF-DUEL-2** Before the first roll two settlements of the settlers are placed at random on corners with three hexes that obey the distance rule. Their pieces count for every rule about places: distance, taken edges, and routes that cannot pass.
- **CF-DUEL-3** When the dice of a turn show doubles, the active player makes the settlers grow after production: one road next to a road or building of theirs, by the rule of R-BLD-4, or one settlement on a road of theirs, by R-BLD-5 and R-BLD-6. If neither is possible, nothing happens.
- **CF-DUEL-4** A player whose public points are fewer than the rival's when their turn starts receives 1 favour, or 2 when they are 3 or more behind. Nobody holds more than 5. Favours are public. Nobody receives any in turns 1 and 2.
- **CF-DUEL-5** In the action phase the active player may spend 1 favour to send the robber to the desert, if it is elsewhere, or 2 favours to take 1 card of their choice from the supply.

## 5. The wandering fair (`fair`)

- **CF-FAIR-1** Everybody starts with 3 coins. Each resource has a price from 1 to 5, and all start at 3.
- **CF-FAIR-2** In the action phase the active player may sell a card: they receive its price, and then the price falls by 1, to no less than 1. They may buy a card that the supply has: they pay its price plus 1, and then the price rises by 1, to no more than 5.
- **CF-FAIR-3** A player makes at most 3 deals (sales and purchases) in each part of a turn, or 5 while they have a building at the fair.
- **CF-FAIR-4** The fair stands on a hex and walks a fixed ring: hexes `5 4 8 13 14 10` on the small board and `4 5 10 16 21 25 24 19 13 8` on the large one. It starts on one of them at random.
- **CF-FAIR-5** When a round after the first starts, each price moves 1 towards 3, the fair goes to the next hex of the ring, and each building there earns its owner coins: 2 a settlement, 4 a city.
- **CF-FAIR-6** In the action phase the active player may buy a charter, worth 1 point. The first costs a player 14 coins, the second 18, the third 22. Nobody has more than three.

## 6. Mills of the river (`river_mills`)

- **CF-MILL-1** The river runs along edges. On the small board it has two arms, through corners `13 18 24 30 36 41 45 49` and `33 28 34 29 23`. On the large one three: `30 36 43 50 56 62 67 71 75`, `42 35 28 34 27` and `44 37 31 38 32`.
- **CF-MILL-2** No road goes on a river edge, also not in setup or by a card. A **bridge** does: it costs 2 wood and 1 brick, and is built by the rules of a road. It is one of the player's 15 roads and counts as a road in everything else.
- **CF-MILL-3** A **mill** goes on a corner of the river with an own building and no mill. It costs 2 wood, 1 wheat and 1 ore, is worth 1 point, and gives its owner the rate 3:1. Each player has 2.
- **CF-MILL-4** `bridge_keeper` (Guardián de los puentes) is worth 2 points. The first player with 2 bridges takes it, and then whoever has strictly more bridges than its holder.
- **CF-MILL-5** The desert is a **lake**. When the dice show doubles, each building on a lake without the robber gives its owner gifts (CF-GIFT-1): 1 a settlement, 2 a city.

## 7. The caravan of lanterns (`lanterns`)

- **CF-LAN-1** One caravan stands on a corner. It starts on the lowest-numbered corner with three hexes that touches the first desert, or on the desert's lowest corner if it has none.
- **CF-LAN-2** When a round after the first starts, before the roll, every player bids at once: 0 to 5 cards of their hand. A bid is sealed: until all have bid, the others only know that it was made. It cannot be changed.
- **CF-LAN-3** The most cards win. On a tie wins, among those tied, who has the fewest public points, and then who comes first clockwise after the last guide (at the beginning, from the first player on). The winner is the **guide** and pays the bid to the supply. The others keep their cards. How many cards each one bid is told to all, and which cards only for the winner. If nobody bid a card, there is no guide and the caravan stays.
- **CF-LAN-4** The guide leads the caravan along edges, at least 1 and at most as many as cards were bid. It never uses an edge twice in one march. It may stop after the first step, and stops when it has no edge left.
- **CF-LAN-5** A step along a road gives the owner of the road 1 lantern, whoever leads.
- **CF-LAN-6** Where the march ends the caravan camps. A building on that corner earns its owner lanterns: 2 a settlement, 3 a city. A building on a corner one edge away earns 1.
- **CF-LAN-7** While the caravan camps, the hexes that touch its corner give one more card for each building when they produce.
- **CF-LAN-8** Every 6 lanterns are worth 1 point, or every 3 with 5 or 6 players, who have fewer rounds. Lanterns are public and are never lost.

## 8. Fires on the coast (`coast_fires`)

- **CF-FIRE-1** After a roll of 4 or less, or of 10 or more, one raider lands before production, on a hex of the coast that is not a desert and has fewer than 3 raiders, each equally likely. If there is no such hex, nobody lands.
- **CF-FIRE-2** A hex with 2 or more raiders produces nothing.
- **CF-FIRE-3** When the third raider lands on a hex, each player with a building there loses 1 card: of the resource they hold most of, on a tie the first in the order wood, brick, wool, wheat, ore. It goes to the supply.
- **CF-FIRE-4** A **rider** costs 1 wool and 1 ore and is placed on an edge without a rider that touches a building of the player. Each player has 4. Edges hold one rider, beside any road.
- **CF-FIRE-5** In the action phase each rider of the active player may ride once in a part of a turn: up to 3 edges, from one to another that shares a corner with it, over any edges, and ending on one without a rider. One recruited in this part does not ride.
- **CF-FIRE-6** After a rider is placed or rides, and after a raider lands, each hex with more riders on its six edges, of all players together, than raiders is freed: its raiders go.
- **CF-FIRE-7** Each raider that goes leaves a standard. They are dealt one by one to the players with riders on that hex: first who has most of them there, on a tie who comes first clockwise from the active player, and round again if any are left. Every 2 standards are worth 1 point.

## 9. The round of the workshops (`workshops`)

- **CF-SHOP-1** Workshops stand on corners: `13 17 19 34 36` on the small board and `12 14 34 38 60 62` on the large one. Nobody builds a settlement there. Roads pass.
- **CF-SHOP-2** There is an order for each pair of different workshops in each direction. It pays as many coins as there are edges between them on the shortest way. The orders are shuffled. Three are open, four with 5 or 6 players. The number of closed ones is public, their order is not. When none is closed, the delivered ones are shuffled.
- **CF-SHOP-3** Everybody starts with 2 coins and one wagon, which stands on their second settlement.
- **CF-SHOP-4** In each part of their own a player's wagon has strength for the road: 6 at level 1, 8 at level 2, 10 at level 3. A step along an edge costs 3 without a road, 2 with a road of anybody and 1 with a paved one. What is left is lost at the end of the part.
- **CF-SHOP-5** A step along the road of an opponent gives its owner 1 coin from the chest.
- **CF-SHOP-6** On the workshop where an open order starts, the player may load it. It is then theirs, and the next closed one opens. A wagon carries 1 order, 2 at level 3.
- **CF-SHOP-7** A wagon that arrives where an order it carries ends delivers it at once: the player receives its coins and 1 point.
- **CF-SHOP-8** Raising the wagon one level costs 1 wood, 1 wool and 1 ore. Paving an own road costs 1 brick. 4 coins buy 1 card of the player's choice from the supply.

## 10. Phases

These come beside the phases of section 14 of the base rules. Each carries the turn.

| Phase | When | Who may act | Legal moves | Next phase |
|---|---|---|---|---|
| `bid` | A round after the first starts, in `lanterns` | each seat that has not bid | `place_bid` | same, until all have; then `march`, or `roll` without a guide |
| `march` | After `bid` | the guide, who may not be the active player | `lead_caravan`, and after the first step `camp` | same; at the end `roll` |
| `gift` | After production with gifts due | each seat with a gift due | `take_gift` | same, until none is due or the supply is empty; then `main` |
| `settlers` | After production with doubles, in `duel` | active player | `grow_road`, `grow_settlement` | `main` |

In `main` the active player may also: `spend_favour` (duel); `sell`, `buy`, `buy_charter` (fair); `build_bridge`, `build_mill` (river_mills); `recruit`, `ride` (coast_fires); `load_order`, `drive`, `raise_wagon`, `pave`, `buy_with_coins` (workshops). These close open offers like any other move (O-TRADE-7).

The order after a roll is: card or dice, event, landing, production, gifts, settlers, action phase. A 7 has no landing, gifts or settlers.

## 11. Default moves (O-TIME-2)

| Phase | Default |
|---|---|
| `bid` | no cards |
| `march` | `camp` if it is allowed, else the legal edge with the lowest number |
| `gift` | the resource the player holds least of that the supply has, ties in the order wood, brick, wool, wheat, ore |
| `settlers` | the legal road with the lowest number; without one, the legal settlement with the lowest number |

## 12. Points

- **CF-WIN-1** The points of a player are those of R-WIN-1, plus: the harbour guild, charters, mills, `bridge_keeper`, the points of lanterns (CF-LAN-8) and standards (CF-FIRE-7), and deliveries. All of these are public.
- **CF-WIN-2** R-WIN-2 to R-WIN-6 hold with the points to win of CF-CFG-1 and CF-CFG-3.

## 13. Chance

- **CF-RAND-1** `engine_new` receives 704 bytes. It uses, in this order and only if the game has them: the board, as in O-RAND-3 or O-BIG-3; the shuffle of the chronicles, listed by first die and then second; the hex of the fair, `draw(ring)`; the settlers' two corners, each `draw(n)` among the legal ones in ascending order; the shuffle of the orders, listed by origin and then destination; and the shuffle of the development deck.
- **CF-RAND-2** `engine_apply` receives 160 bytes. A roll uses, in this order: the shuffle of the chronicles if it is due, or the two dice; the landing, `draw(n)` among the possible hexes in ascending order. A shuffle of the orders uses its own when one is loaded.

## 14. What players may know

- **CF-INFO-1** Hidden from everybody: the order of the chronicles and of the closed orders. Hidden from the others until all have bid: whether a bid has cards, and which. The view does not repeat a player's own bid either.
- **CF-INFO-2** Everything else of the expansion is public.

## 15. Invariants

- **CF-INV-1** The base invariants hold, with the points of CF-WIN-1. Cards of a bid that is not yet decided are still in the hand of who bid them.
- **CF-INV-2** Each order is in one place: closed, open, on a wagon or delivered.
- **CF-INV-3** Prices are 1 to 5, coins never negative, raiders 0 to 3 on a hex and only on the coast, riders at most 4 a player and one an edge.
- **CF-INV-4** A bridge, and nothing else, stands on a river edge.
- **CF-INV-5** No view tells an unfinished bid of another seat, nor the order of a deck. Two states that differ only in that give equal views.
