# Rules of "Caravanas y Fronteras"

An expansion of our own about trade, transport and the border. Nothing here comes from a printed game: scenarios, goals, layouts, numbers, names and wording are ours. `contracts/rules.md` holds the base rules, and everything there still applies unless a rule here changes it.

- IDs start with `CF-`. An ID is never reused. Tests cite IDs.
- The code of the expansion is `caravanas`. It is not combined with another expansion.
- A **round** starts with each first part of a turn that belongs to the first player. Round 1 starts with turn 1.

## 1. The choice

- **CF-CFG-1** A game chooses one scenario and any of three variants: `{scenario, variants: {chronicles, truce, harbour_guild}}`.

| Scenario | Spanish for players | Players | Points to win | In one line |
|---|---|---|---|---|
| `open_road` | Rumbo abierto | 3 to 6 | 10 | The base game with one or more variants |
| `duel` | Duelo de sendas | 2 | 10 | Two players, and free settlers that grow between them |
| `fair` | La feria errante | 3 to 6 | 12 | Coins, prices that move, and charters |
| `river_mills` | Molinos del río | 3 to 6 | 11 | A river to bridge, and mills that high water drives |
| `lanterns` | Vendedores de faroles | 3 to 6 | 12 | Sealed bids for leading one caravan through the villages of the others |
| `coast_fires` | Fuegos en la costa | 3 to 6 | 12 | Merchant ships look for a light: beacons bring them in, and riders race for the cargo of those that run aground |
| `workshops` | La ronda de los talleres | 3 to 6 | 14 | Wagons carry orders, and pave a way of one's own to every workshop with what they earn |

- **CF-CFG-2** `open_road` needs at least one variant. The others take any number, none included.
- **CF-CFG-3** With `harbour_guild` a game needs one point more to win.
- **CF-CFG-4** The board is always `variable`: R-VAR for 2 to 4 players, R-BIG for 5 and 6. Paired turns (R-BIG-8) apply with 5 and 6. The second part of a turn may use everything that this document allows in the action phase.
- **CF-CFG-5** Ranked games never use the expansion.

## 2. Coins

- **CF-COIN-1** In `fair` and `workshops` each player has coins. They are public, come from an endless chest, are not resource cards, and do not count for a 7. They cannot be stolen or traded between players. Nobody holds more than 500: what goes beyond is lost, and events tell only what was received.

## 3. Variants

### Chronicles: a deck in place of the dice

- **CF-CHR-1** The deck has 36 cards, one for each result of two dice. A roll of the dice in `roll` takes the top card, and its two dice count as rolled. The rolls for first player stay dice.
- **CF-CHR-2** A 7 closes a chapter: before the next draw all 36 cards are shuffled again. So a chapter has at most 31 cards. The cards drawn in this chapter are public, the order of the rest is not.
- **CF-CHR-3** Seven events stand on a wheel, in the order of the table, and everybody sees which one is next. The game starts at one of them at random. When a card shows a total other than 7 that already came in this chapter, the next event happens, after the card is shown and before production, and the wheel goes on by one.

| Event | Spanish | What happens |
|---|---|---|
| `fair_wind` | Viento a favor | In this part of the turn the active player trades any resource with the supply at 3:1 |
| `soft_rain` | Lluvia mansa | Fields and pastures that produce now give one more card for each building |
| `road_crew` | Cuadrilla real | The active player takes 1 wood and 1 brick from the supply, as far as it has them |
| `pilgrims` | Peregrinos | Once the roll has produced, each player with a building at the hex of the robber takes 1 gift (CF-GIFT-1) |
| `deep_vein` | Veta honda | Hills and mountains that produce now give one more card for each building |
| `merchantmen` | Barcos mercantes | Each 2:1 port pays 1 card of its resource to every player with a building on it, one for each such port. Seats go clockwise from the active player, while the supply lasts |
| `open_hand` | Mano tendida | Once the roll has produced, each player who then trails (CF-GEN-1) takes 1 gift (CF-GIFT-1) |

- **CF-GIFT-1** A **gift** is a card of the player's choice from the supply. Gifts are taken after production, one card a move, in any order of seats. If the supply is empty, the gifts that are left are lost.

### The truce

- **CF-GEN-1** A player **trails** when nobody has fewer public points and somebody has more.
- **CF-GEN-2** With `truce`, nobody steals from a player who trails. They are not a target in R-ROB-3 and R-ROB-4, and a 7 never makes them discard.
- **CF-GEN-3** The hex of the robber still gives a player who trails exactly 1 card for each building, also for a city whatever else would give more (CF-CHR-3, CF-LAN-7).
- Who trails is asked at the moment of the theft, of the discard and of the production. A ship comes before the production, so a beacon that it burns down counts no more.

### The harbour guild

- **CF-GUILD-1** With `harbour_guild`, a player with buildings on 2:1 ports of two different resources has 1 more point, and of four or more, 2 more. Ports at 3:1 count for nothing. The points are public.

## 4. Duel (`duel`)

- **CF-DUEL-1** Exactly two players, on the small board. The free settlers are a third colour that nobody plays. In views and states their pieces carry the seat number 2, which is no seat of the game: they never act, receive cards, get robbed, hold an award or win. They have the pieces of R-COMP-7, without cities.
- **CF-DUEL-2** Before the first roll two settlements of the settlers are placed at random on corners with three hexes that obey the distance rule. Their pieces count for every rule about places: distance, taken edges, and routes that cannot pass.
- **CF-DUEL-3** When the dice of a turn show doubles, the active player makes the settlers grow after production: one road next to a road or building of theirs, by the rule of R-BLD-4, or one settlement on a road of theirs, by R-BLD-5 and R-BLD-6. If neither is possible, nothing happens.
- **CF-DUEL-4** A player whose public points are fewer than the rival's when their turn starts receives 1 favour, or 2 when they are 3 or more behind. Nobody holds more than 5. Favours are public. Nobody receives any in turns 1 and 2.
- **CF-DUEL-5** In the action phase the active player may spend 1 favour to make the settlers grow at once, as in CF-DUEL-3 and if they can, or 2 favours to take 1 card of their choice from the supply.
- **CF-DUEL-6** The settlers barter: a player with a road that touches one of their settlements trades any resource with the supply at 3:1.

## 5. The wandering fair (`fair`)

- **CF-FAIR-1** Everybody starts with 3 coins. Each resource has a price from 1 to 5, and all start at 3.
- **CF-FAIR-2** In the action phase the active player may sell a card: they receive its price, and then the price falls by 1, to no less than 1. They may buy a card that the supply has: they pay its price plus 1, and then the price rises by 1, to no more than 5.
- **CF-FAIR-3** A player makes at most 3 deals (sales and purchases) in each part of a turn, or 5 while they have a building at the fair.
- **CF-FAIR-4** The fair stands on a hex and walks a fixed ring: hexes `5 4 8 13 14 10` on the small board and `4 5 10 16 21 25 24 19 13 8` on the large one. It starts on one of them at random.
- **CF-FAIR-5** When a round after the first starts, each price moves 1 towards 3, the fair goes to the next hex of the ring, and each building there earns its owner coins: 2 a settlement, 4 a city.
- **CF-FAIR-6** In the action phase the active player may buy a charter, worth 1 point. The first costs a player 14 coins, the second 18, the third 22. Nobody has more than three.

## 6. Mills of the river (`river_mills`)

- **CF-MILL-1** The river runs along edges. On the small board it has two arms, through corners `13 18 24 30 36 41 45 49` and `33 28 34 29 23`. On the large one three: `30 36 43 50 56 62 67 71 75`, `42 35 28 34 27` and `44 37 31 38 32`.
- **CF-MILL-2** No road goes on a river edge, also not in setup or by a card. A **bridge** does: it costs 1 wood, 1 brick and 1 ore, and is built by the rules of a road. It is one of the player's 15 roads and counts as a road in everything else.
- **CF-MILL-3** A **mill** goes on a corner of the river with an own building and no mill. It costs 2 wood, 1 wheat and 1 ore, is worth 1 point, and gives its owner the rate 3:1. Each player has 2.
- **CF-MILL-4** `bridge_keeper` (Guardián de los puentes) is worth 2 points. The first player with 2 bridges takes it, and then whoever has strictly more bridges than its holder.
- **CF-MILL-5** When the dice show doubles the water is high, and each mill gives its owner 1 gift (CF-GIFT-1). The desert is drawn as the lake where the river begins. It gives nothing.

## 7. Lanterns on the road (`lanterns`)

- **CF-LAN-1** One caravan of lantern sellers stands on a corner. It comes by sea: it starts camped on the lower-numbered corner of the first port (R-VAR, R-BIG).
- **CF-LAN-2** When a round after the first starts, before the roll, every player bids at once: 0 to 5 cards of their hand. A bid is sealed: until all have bid, the others only know that it was made. It cannot be changed. Who has no cards bids none, and everybody can tell.
- **CF-LAN-3** The most cards win. On a tie wins, among those tied, who has the fewest public points, and then who comes first clockwise after the last guide (at the beginning, from the first player on). The winner is the **guide** and pays the bid to the supply. The others keep their cards. Then everybody learns how many cards each one bid, and which cards the winner paid. If nobody bid a card, there is no guide and the caravan stays camped where it is.
- **CF-LAN-4** The guide leads the caravan along edges, at least 1 and at most as many as cards were bid. It never uses an edge twice in one march. It may stop after the first step, and stops when it has no edge left.
- **CF-LAN-5** The guide sells lanterns in the villages of the others. A step that ends at a building of another player gives the guide lanterns: 1 a settlement, 2 a city. Own buildings buy nothing, and roads do not matter.
- **CF-LAN-6** Where the march ends the caravan camps. A camp gives no lanterns.
- **CF-LAN-7** While the caravan camps, the hexes that touch its corner give one more card for each building when they produce.
- **CF-LAN-8** Every 3 lanterns are worth 1 point, or every 2 with 5 or 6 players, who have fewer rounds. Lanterns are public and are never lost.

## 8. Fires on the coast (`coast_fires`)

- **CF-FIRE-1** After a roll of 4 or less, or of 10 or more, a merchant ship looks for the shore before production, at a hex of the coast that is not a desert, each equally likely.
- **CF-FIRE-2** What it finds there decides. By the light of a beacon it comes in: the player who lit it takes 2 cards of what that hex produces, as far as the supply has them, and the fire has burnt down. In the dark it runs aground and leaves 1 **bundle** of cargo on the beach. A hex holds 2 bundles: what more comes is lost at sea.
- **CF-FIRE-3** Retired: nothing on the coast stops a hex from producing.
- **CF-FIRE-4** A **rider** costs 1 wool and 1 wheat and is placed on an edge without a rider that touches a building of the player. Each player has 3. Edges hold one rider, beside any road.
- **CF-FIRE-5** In the action phase each rider of the active player may ride once in a part of a turn, to another edge without a rider: up to 2 edges across country, or up to 4 if there is a road, of anybody, on each edge it goes along, the last included. Other riders are not in the way. One recruited in this part does not ride.
- **CF-FIRE-6** A rider who arrives, by riding or when recruited, picks up one bundle on each hex beside its edge, the lower-numbered hex first, and its owner takes 1 card of what that hex produces, if the supply has it. A rider who only stands there picks up nothing.
- **CF-FIRE-7** Who picks up the last bundle of a hex lights a **beacon** there with the wood of the wreck. It is worth 1 point while it burns.

## 9. The round of the workshops (`workshops`)

- **CF-SHOP-1** Workshops stand on corners: `13 17 19 34 36` on the small board and `12 14 34 38 60 62` on the large one. Nobody builds a settlement there. Roads pass.
- **CF-SHOP-2** There is an order for each pair of different workshops in each direction. It pays as many coins as there are edges between them on the shortest way. The orders are shuffled. Three are open, four with 5 or 6 players. The number of closed ones is public, their order is not. When fewer than 3 are left closed after one opens, all orders that are neither open nor on a wagon are shuffled together.
- **CF-SHOP-3** Everybody starts with 2 coins and one wagon. All wagons start together, on the first workshop of CF-SHOP-1.
- **CF-SHOP-4** In each part of their own a player's wagon has strength 8 for the road. A step along an edge costs 3 without a road, 2 with a road of anybody and 1 with a paved one. What is left is lost at the end of the part.
- **CF-SHOP-5** When a wagon delivers, each opponent whose roads it used since its player's last delivery, or since the start, receives 1 coin from the chest, however many roads those were.
- **CF-SHOP-6** On the workshop where an open order starts, the player may load it. It is then theirs, and the next closed one opens. A wagon carries 2 orders.
- **CF-SHOP-7** A wagon that arrives where an order it carries ends delivers it at once, for its coins and nothing else.
- **CF-SHOP-8** The wagon paves: in the action phase its player may pay 4 coins to pave an own road that touches the corner where their wagon stands. 6 coins buy 1 card of the player's choice from the supply.
- **CF-SHOP-9** A workshop is **joined** to a player when a paved road of theirs touches its corner. Each is worth 1 point. A player joined to all of them has closed the round: worth 2 points more. Several players may join the same one.

## 10. Phases

These come beside the phases of section 14 of the base rules. Each carries the turn.

| Phase | When | Who may act | Legal moves | Next phase |
|---|---|---|---|---|
| `bid` | A round after the first starts, in `lanterns` | each seat that has not bid | `place_bid` | same, until all have; then `march`, or `roll` without a guide |
| `march` | After `bid` | the guide, who may not be the active player | `lead_caravan`, and after the first step `camp` | same; at the end `roll` |
| `gift` | After production with gifts due | each seat with a gift due | `take_gift` | same, until none is due or the supply is empty; then `settlers` after doubles in `duel`, if they can grow, or `main` |
| `settlers` | After production with doubles, or after `call_settlers`, in `duel` | active player | `grow_road`, `grow_settlement` | `main` |

In `main` the active player may also: `ask_favour` (duel); `sell`, `buy`, `buy_charter` (fair); `build_bridge`, `build_mill` (river_mills); `recruit`, `ride` (coast_fires); `load_order`, `drive`, `pave`, `buy_with_coins` (workshops). `call_settlers` (duel) goes to `settlers` and back. These close open offers like any other move (O-TRADE-7).

The order after a roll is: card or dice, event, ship, production, gifts, settlers, action phase. A 7 has no ship, gifts or settlers.

## 11. Default moves (O-TIME-2)

| Phase | Default |
|---|---|
| `bid` | no cards |
| `march` | `camp` if it is allowed, else the legal edge with the lowest number |
| `gift` | the resource the player holds least of that the supply has, ties in the order wood, brick, wool, wheat, ore |
| `settlers` | the legal road with the lowest number; without one, the legal settlement with the lowest number |

## 12. Points

- **CF-WIN-1** The points of a player are those of R-WIN-1, plus: the harbour guild, charters, mills, `bridge_keeper`, the points of lanterns (CF-LAN-8), beacons (CF-FIRE-7), and joined workshops with the round (CF-SHOP-9). All of these are public.
- **CF-WIN-2** R-WIN-2 to R-WIN-6 hold with the points to win of CF-CFG-1 and CF-CFG-3. What a move still had to do is dropped when the active player has won (R-WIN-3): the camp after a lantern on the way, the second hex of a rider.

## 13. Chance

- **CF-RAND-1** `engine_new` receives 704 bytes. It uses, in this order and only if the game has them: the board, as in O-RAND-3 or O-BIG-3; the shuffle of the chronicles, listed by first die and then second, and the first event, `draw(7)`; the hex of the fair, `draw(ring)`; the settlers' two corners, each `draw(n)` among the legal ones in ascending order; the shuffle of the orders, listed by origin and then destination; and the shuffle of the development deck.
- **CF-RAND-2** `engine_apply` receives 160 bytes. A roll uses, in this order: the shuffle of the chronicles if it is due, or the two dice; the ship, `draw(n)` among the possible hexes in ascending order. A shuffle of the orders uses its own when one is loaded.

## 14. What players may know

- **CF-INFO-1** Hidden from everybody: the order of the chronicles and of the closed orders. Hidden from the others until all have bid: whether a bid has cards, and which. The view does not repeat a player's own bid either.
- **CF-INFO-2** Everything else of the expansion is public.

## 15. Invariants

- **CF-INV-1** The base invariants hold, with the points of CF-WIN-1. Cards of a bid that is not yet decided are still in the hand of who bid them.
- **CF-INV-2** Each order is in one place at most: closed, open or on a wagon.
- **CF-INV-3** Prices are 1 to 5, coins never negative, bundles 0 to 2 on a hex and only on the coast, never beside a beacon, riders at most 3 a player and one an edge, and only roads are paved.
- **CF-INV-4** A bridge, and nothing else, stands on a river edge.
- **CF-INV-5** No view tells an unfinished bid of another seat, nor the order of a deck. Two states that differ only in that give equal views.

## 16. Errors

The codes and their order are those of `engine.md`. A move of a scenario that this game does not play is `malformed_move` in every phase, like one of another expansion. `take_gift` belongs to all of them.

| Code | Case | Rule |
|---|---|---|
| `wrong_phase` | A move of the action phase in `roll`, `discard`, `move_robber`, `steal` or a phase of the expansion | R-TURN-3 |
| | A move of section 10 outside its phase | O-MOVE-1 |
| `seat_may_not_act` | A move of the action phase from an opponent | R-TURN-6 |
| | `place_bid`: the seat has bid | CF-LAN-2 |
| | `lead_caravan`, `camp`: not the guide | CF-LAN-3 |
| | `take_gift`: no gift due | CF-GIFT-1 |
| | `grow_road`, `grow_settlement`: not the active player | CF-DUEL-3 |
| `malformed_move` | An edge, corner or workshop that this board does not have, or an order from a workshop to itself | O-MOVE-1 |
| `nothing_left` | No road left for a bridge, or no piece of the settlers | R-BLD-2 |
| | No deal, charter, mill or rider left | CF-FAIR-3, CF-FAIR-6, CF-MILL-3, CF-FIRE-4 |
| | No strength for the step, no room on the wagon | CF-SHOP-4, CF-SHOP-6 |
| `illegal_target` | `place_bid`: more than 5 cards | CF-LAN-2 |
| | `lead_caravan`: not at the caravan, or used in this march. `camp`: before the first step | CF-LAN-4 |
| | `grow_road`, `grow_settlement`: no place for it | CF-DUEL-3 |
| | `call_settlers`: they have no place or piece to grow with | CF-DUEL-5 |
| | `build_bridge`: not a free river edge | CF-MILL-2 |
| | `build_bridge`: not connected | R-BLD-4 |
| | `build_mill`: no own building on the bank, or a mill there | CF-MILL-3 |
| | `recruit`: no own building at the edge, or a rider on it | CF-FIRE-4 |
| | `ride`: no own rider that can still ride, or a target that is taken or too far | CF-FIRE-5 |
| | `load_order`: not open, or the wagon is elsewhere | CF-SHOP-6 |
| | `drive`: not at the wagon | CF-SHOP-4 |
| | `pave`: no own road, paved, or away from the wagon | CF-SHOP-8 |
| `not_enough_cards` | Cards, coins or favours that the seat does not have | the rule with the price |
| `supply_empty` | A card that the supply does not have | the rule that gives it |

## 17. Events

All are of the type `expansion` and public. They come in the order of section 10.

| Move | Events |
|---|---|
| `roll_dice` | `chronicle_drawn`?, `dice_rolled`, then `cards_granted`? of the event, `ship_came`?, `resources_produced` |
| `end_turn` | `turn_started`, then `favours_gained`? or `fair_moved`? |
| `place_bid` | `bid_placed`. After the last one, `bids_opened` |
| `lead_caravan`, `camp` | `caravan_led` for a step. At the end of the march, `caravan_camped` |
| `take_gift`, `ask_favour`, `buy_with_coins` | `gift_taken`, which says what for |
| `call_settlers` | `settlers_called` |
| `grow_road`, `grow_settlement` | `settlers_road`, `settlers_settlement` |
| `sell`, `buy`, `buy_charter` | `card_sold`, `card_bought`, `charter_bought` |
| `build_bridge` | `bridge_built`, `keeper_changed`?, `award_changed`? |
| `build_mill` | `mill_built` |
| `recruit`, `ride` | `rider_recruited` or `rider_rode`, then `cargo_taken` for each hex beside the edge that had a bundle |
| `load_order` | `order_loaded` |
| `drive` | `wagon_drove`, `order_delivered` for each order that arrives |
| `pave` | `road_paved` |

No event tells that gifts are due or that the settlers grow: the phase in the view shows it.
