# Engine behaviour

What `engine.schema.json` cannot say. It is as binding as the schema. Rules are in `rules.md`.

## Errors

The first row that applies, from the top, gives `code` and `rule`. The codes are in the order of O-MOVE-1, so all rows of a code come before the next code. "Shape" means the JSON type, the range and the keys. An unknown `type` skips the rows of phase and seat. So does a move of an expansion that this game does not use, or one with a wrong shape (O-EXP-3). The rows for the moves of an expansion are in the last table.

| Code | Case | Rule |
|---|---|---|
| `unsupported_rules_version` | `rules_version` is a number other than this engine's. Checked before anything else in the state or view | null |
| `invalid_input` | Wrong shape anywhere outside `move`, or an impossible state of the first list below. `entropy` of the wrong length does not count here | null |
| `not_enough_entropy` | Fewer bytes than the call needs, used or not | O-RAND-6 |
| `game_finished` | Any move, even a malformed one | O-MOVE-1 |
| `wrong_phase` | A move that builds, buys or trades, in `roll`, `discard`, `move_robber` or `steal` | R-TURN-3 |
| | Any other known move outside its phase | O-MOVE-1 |
| `seat_may_not_act` | `first_player`: the seat already rolled in this round | R-FIRST-1 |
| | Setup: it is another seat's turn to place | R-SET-1 |
| | `discard`: the seat owes no discard | R-SEVEN-1 |
| | The active player sends `accept_trade` or `decline_trade` | O-TRADE-2 |
| | The active player sends `propose_trade` or `withdraw_proposal` | O-TRADE-3 |
| | A move of a trade between players, from anybody, in the second part of a paired turn. It comes before the other rows of `main` | R-BIG-10 |
| | An opponent sends a move of the active player | R-TURN-6 |
| `malformed_move` | `trade_supply` with a rate other than 4, 3 or 2, or one resource on both sides | R-TRADE-8 |
| | Unknown `type`, or any other wrong shape | O-MOVE-1 |
| | A corner, edge or hex that the board of this game does not have, or more cards of a resource than the game has. The last case of this code | O-MOVE-1 |
| | `discard` with no cards | R-SEVEN-1 |
| | `offer_trade` with both sides empty | O-TRADE-9 |
| | Another player trade move with an empty side | R-TRADE-2 |
| | One resource on both sides of a player trade | R-TRADE-5 |
| `nothing_left` | No road, settlement or city left | R-BLD-2 |
| | Empty deck | R-DEV-1 |
| `card_not_playable` | The seat has no such card | O-MOVE-1 |
| | It only has copies bought this turn | R-DEV-4 |
| | It already played a card this turn | R-DEV-3 |
| `illegal_target` | `place_settlement`: the corner is taken | R-SET-3 |
| | `build_settlement`: the corner is taken, or touches no own road | R-BLD-5 |
| | Either settlement: too close to a building | R-BLD-6 |
| | `place_road` in setup: the edge is taken, or does not touch the new settlement | R-SET-4 |
| | Any other road: the edge is taken | R-BLD-3 |
| | Any other road: not connected | R-BLD-4 |
| | `build_city`: no own settlement there | R-BLD-7 |
| | `move_robber`: the hex it is on | R-ROB-2 |
| | `steal`: any seat that is not a target, the own one and those not in the game included | R-ROB-4 |
| | `discard`: the wrong number of cards | R-SEVEN-1 |
| | `play_year_of_plenty`: the wrong number of cards | R-DEV-10 |
| | `trade_supply`: no right to rate 3 | R-TRADE-9 |
| | `trade_supply`: no right to rate 2 | R-TRADE-10 |
| | `accept_trade`, `decline_trade`: an open request is open | O-TRADE-9 |
| | The same: other turn, no open offer, or other terms | O-TRADE-2 |
| | The same: repeating the answer already open | O-MOVE-1 |
| | `propose_trade`: other turn. `cancel_offer`, `withdraw_proposal`: nothing open | O-TRADE-3 |
| | `confirm_trade`: not the open terms of that seat, the own seat and those not in the game included | O-TRADE-5 |
| `not_enough_cards` | Building or buying | R-BLD-1 |
| | `discard` | R-SEVEN-1 |
| | `trade_supply` | R-TRADE-8 |
| | `accept_trade`, `propose_trade` | O-TRADE-4 |
| | `confirm_trade` | O-TRADE-6 |
| `supply_empty` | `trade_supply` | R-TRADE-12 |
| | `play_year_of_plenty` | R-DEV-11 |

The moves of Mareas go through the same codes in the same order:

| Code | Case | Rule |
|---|---|---|
| `wrong_phase` | `build_ship`, `move_ship` or `strike` in `roll`, `discard`, `move_robber`, `steal` or a phase of the expansion | R-TURN-3 |
| | Any other move outside its phase | O-MOVE-1 |
| `seat_may_not_act` | `choose_good`: no fair owes this seat a card | R-MAR-21 |
| | `place_ship` in setup: it is another seat's turn | R-SET-1 |
| | Any other: an opponent of the active player | R-TURN-6 |
| `malformed_move` | An edge or hex that the board of this game does not have | O-MOVE-1 |
| `nothing_left` | `build_ship`, `place_ship`: no ship left | R-MAR-10 |
| | `place_road` from `road_building`: no road left, which only a game with ships can meet | R-BLD-2 |
| | `strike`: this game has no lair, or it has fallen | R-MAR-74 |
| `illegal_target` | A ship: the edge is taken or has no sea | R-MAR-11 |
| | `place_ship` in setup: the edge does not touch the new settlement | R-MAR-14 |
| | A ship: the corsair is there | R-MAR-42 |
| | A ship: not connected | R-MAR-12 |
| | `move_ship`: the seat has no open ship there, or already moved one this turn | R-MAR-15 |
| | `move_ship`: the ship was built this turn | R-MAR-16 |
| | `move_corsair`: no sea, the hex it is on, or no corsair is left | R-MAR-41 |
| | `steal_at_sea`: not a target | R-MAR-43 |
| | `strike`: no ship there, or a strike this turn already | R-MAR-74 |
| `not_enough_cards` | `build_ship` | R-MAR-10 |
| | `strike` | R-MAR-74 |
| `supply_empty` | `choose_good` | R-MAR-22 |

For `move_ship` the rows of the ship that moves come before those of the edge it goes to.

The moves of Caravanas do too: [caravanas.md](caravanas.md), section 16.
The moves of Voyages do too: [voyages.md](voyages.md), section 12.

## Events

Each accepted move gives these events, in this order. "?" means only if it happened. After any of them, `game_finished` comes last if R-WIN-2 holds. No event tells that offers closed by O-TRADE-7: the view shows it.

| Move | Events |
|---|---|
| `roll_first` | `first_player_rolled`. If the round is complete: `first_player_tied`, or `first_player_chosen` and, in `fixed`, one `starting_resources` for each seat in ascending order, then `turn_started` |
| `place_settlement` | `settlement_built`. In round 2, `starting_resources`, also with no cards |
| `place_road` | `road_built`, `award_changed`?. After the last one of setup, `turn_started` |
| `roll_dice` | `dice_rolled`. Unless it is a 7, `resources_produced`, also with no gains |
| `play_knight` | `development_played`, `award_changed`? |
| `play_road_building` | `development_played` |
| `play_year_of_plenty` | `development_played`, `year_of_plenty_taken`, also with no cards |
| `play_monopoly` | `development_played`, `monopoly_taken` |
| `discard` | `cards_discarded` |
| `move_robber` | `robber_moved`. With one opponent there, the theft, as for `steal` |
| `steal` | `theft_empty`, or `theft_seen` for thief and victim and `theft_hidden` for the rest |
| `build_road` | `road_built`, `award_changed`? |
| `build_settlement` | `settlement_built`, `award_changed`? |
| `build_city` | `city_built` |
| `buy_development` | `development_bought_seen` for the buyer, `development_bought_hidden` for the rest |
| `trade_supply` | `supply_traded` |
| `offer_trade`, `cancel_offer`, `confirm_trade` | `offer_made`, `offer_cancelled`, `trade_completed` |
| `accept_trade`, `decline_trade` | `offer_accepted`, `offer_declined` |
| `propose_trade`, `withdraw_proposal` | `proposal_made`, `proposal_withdrawn` |
| `end_turn` | `turn_started` with the new number, also for the second part of a paired turn (R-BIG-8); `game_finished` follows it when R-WIN-5 applies |

Mareas, all of the type `expansion`:

| Move | Events |
|---|---|
| `build_ship`, `place_ship` | `ship_built`, then what it reaches |
| `move_ship` | `ship_moved`, then what it reaches |
| `move_corsair` | `corsair_moved`. With one opponent there, the theft of the base game |
| `steal_at_sea` | The theft of the base game |
| `choose_good` | `good_chosen` |
| `strike` | `lair_struck`, `lair_fallen`? |
| `build_settlement` | After `settlement_built`: `flag_won`?, then what it reaches |

What a piece reaches, roads and settlements included: a `fog_lifted` for each hex in ascending order, then a `light_lit` for each lighthouse, then `prize_won`. `award_changed` comes after them. After `resources_produced` no event tells that a fair owes cards: the phase in the view shows it.

Caravanas: [caravanas.md](caravanas.md), section 17.
Voyages: [voyages.md](voyages.md), section 13.

## Impossible states

The schema allows these, but the engine never writes them.

**Checked: `invalid_input`.** Anything that could make the engine read outside a list or calculate past the end of a number:

- `players` and `config.colours` of different lengths, or a board, `buildings` or `roads` of another size than that many players use (R-BIG-1, or the expansion).
- A robber or a `settlement` of `setup_road` off the board.
- In the second part of a paired turn, `roll`, `discard` or an open trade.
- A seat that is not in the game, anywhere outside `move`: `ApplyInput.seat`, the viewer, the seat of a view, owners of pieces, awards, and every seat inside `phase`.
- The same seat twice in `round`, `pending`, `answers` or `proposals`.
- With an expansion: a setup or number of players that it does not take, a board that is not one of its own, or a part of it with a list of the wrong length or a seat that is not in the game. Without one: a phase, sea or fair of an expansion.
- A view with more than 17 `public_points`, or more than 22 `points` of its own (an expansion may raise both): no pieces, awards and cards give more, and a bot calculates with them.

**Trusted: no check, and any result.** Only the engine writes `State`, and the server stores it unchanged:

- Cards or pieces that break INV-1, INV-2 or INV-8, or buildings and roads that break INV-3.
- Awards that break INV-9, or points that break INV-10.
- Terrains, discs or ports in other numbers than the rules give, or two ports on one edge.
- `discard` or its dice without a 7, or a seat in `pending` that owes nothing.
- `steal` with fewer than two targets, or `settlement` in `setup_road` without a building of the active player.
- The active player in `answers` or `proposals`, or a seat with both an acceptance and a proposal.
- `cause` that does not fit `resume` or the dice.

A trusted fault may still trap. The server then keeps the old state (PLAN section 1).
