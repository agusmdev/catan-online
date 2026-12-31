# Engine behaviour

What `engine.schema.json` cannot say. It is as binding as the schema. Rules are in `rules.md`.

## Errors

The first row that applies, from the top, gives `code` and `rule`. The codes are in the order of O-MOVE-1, so all rows of a code come before the next code. "Shape" means the JSON type, the range and the keys. An unknown `type` skips the rows of phase and seat. So does a move of an expansion that this game does not use, or one with a wrong shape (O-EXP-3). The rows for the moves of an expansion are in the tables after it.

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
| `malformed_move` | `trade_supply` with a rate other than 4, 3 or 2, or one kind of card on both sides | R-TRADE-8 |
| | Unknown `type`, or any other wrong shape | O-MOVE-1 |
| | A corner, edge or hex that the board of this game does not have, or more cards of a kind than the game has. The last case of this code | O-MOVE-1 |
| | `discard` with no cards | R-SEVEN-1 |
| | `offer_trade` with both sides empty | O-TRADE-9 |
| | Another player trade move with an empty side | R-TRADE-2 |
| | One kind of card on both sides of a player trade | R-TRADE-5 |
| | A good in a move of the base game, in a game that has no goods. The last case of this code but for the places and numbers above | O-EXP-3 |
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
The moves of Murallas go through the same codes in the same order. "Its own" means of the seat that moves. The rows of one code are checked from the top.

| Code | Case | Rule |
|---|---|---|
| `wrong_phase` | `yield_city` outside `sack`, `retreat` outside `retreat` | O-MOVE-1 |
| | Any other move in `roll`, `discard`, `move_robber`, `steal`, `sack` or `retreat` | R-TURN-3 |
| | Any other move in `first_player` or the setup | O-MOVE-1 |
| `seat_may_not_act` | `yield_city`: the seat owes no choice | R-RAID-8 |
| | `retreat`: the displaced banner is of another seat | R-BAN-7 |
| | Any other move: an opponent | R-TURN-6 |
| `malformed_move` | A corner, edge or hex that the board of this game does not have, `site` included. `town_feast` with its two goods not in the order of `Good`. `forced_barter` with one kind for both. That one is a wrong shape of the schema, so in JSON it comes before the rows of phase and seat | O-MOVE-1 |
| `nothing_left` | `improve`: the branch is at level 4 | R-BRANCH-1 |
| | `recruit`, and `levy` on a corner without an own banner: all 4 banners are on the board | R-MUR-4 |
| `card_not_playable` | `play_action`, `sell_action`: the seat has no such action card | O-MOVE-1 |
| | `play_action`: it already played 2 this turn | R-DECK-3 |
| `illegal_target` | `improve`: no standing city | R-BRANCH-2 |
| | `improve`: the level takes the landmark, and every standing city of the player has another landmark | R-MARK-4 |
| | `improve`: `site` is null although the level takes the landmark, or is given although it does not | O-MMOVE-2 |
| | `improve`: `site` is not a standing city of its own without another landmark | R-MARK-3 |
| | `build_wall`: not a standing city of its own, or it has a wall | R-WALL-1 |
| | `repair`: not a ruin of its own | R-RUIN-3 |
| | `recruit`: a building or a banner on the corner, or no own road touches it | R-BAN-1 |
| | `promote`: no own banner there, or it has rank 3 | R-BAN-2 |
| | `rally`: no own banner there, or it is ready | R-BAN-3 |
| | `march`, `chase_robber`: no own banner on `origin` or `corner` that is ready and `idle` | R-BAN-4 |
| | `march`: `to` is `origin`, has a building, or cannot be reached | R-BAN-5 |
| | `march`: `to` has a banner that is own or not of a lower rank | R-BAN-6 |
| | `chase_robber`: the corner is not one of the robber's hex | R-BAN-8 |
| | `yield_city`: not a standing city of its own | R-RAID-8 |
| | `retreat`: a corner with a building or a banner, or one that the banner cannot reach from `origin` | R-BAN-7 |
| | `play_action`: see the next table | |
| `not_enough_cards` | `improve` | R-BRANCH-2 |
| | `build_wall`, `repair` | R-WALL-1, R-RUIN-3 |
| | `recruit`, `promote`, `rally` | R-BAN-1, R-BAN-2, R-BAN-3 |
| | `forced_barter`: fewer than 2 cards of `give` | R-CARD-8 |
| `supply_empty` | `sell_action`: the supply has no good of the branch | R-DECK-5 |

What makes the target of an action card illegal. The last column is the whole meaning of "it would do nothing" in R-DECK-4: no other case is refused for that.

| Card | Not a target | It would do nothing: R-DECK-4 |
|---|---|---|
| `road_crew` | | It already holds in this turn, or the player has no road left |
| `masons` | R-CARD-2: neither a ruin of its own nor a standing city of its own without a wall | |
| `good_seam` | R-CARD-3: no number, no own building, or the robber is there | The supply shows `none` for everything the buildings would yield |
| `new_route` | R-CARD-4: `origin` is not an own road with a loose end, or `to` is `origin`. Then, with `origin` gone, R-BLD-3 and R-BLD-4 for `to` | |
| `full_kilns` | | The supply shows `none` for `tile` |
| `market_day` | | It already holds, and no trade has used it (R-CARD-6) |
| `toll` | | No opponent has more cards in hand, or only such as are under `safe_conduct` |
| `forced_barter` | R-CARD-8: the own seat, one that is not in the game, or an opponent without cards. Then R-CARD-15: an opponent under `safe_conduct` | |
| `town_feast` | | The supply shows `none` for both goods |
| `caravan` | | The supply shows `none` for every resource it would give, or no standing city touches a terrain |
| `alarm_bell` | | The player has no banner that is resting or `rallied` and has not `acted` |
| `levy` | With an own banner on the corner R-BAN-2, else R-BAN-1 | |
| `ambush` | R-CARD-13: no banner of an opponent there | It rests and has rank 1 |
| `scouts` | | The raid is on day 0 and goes back, or on day 5 and goes forward |
| `safe_conduct` | | The player is under it already |

The base game keeps its rows in Murallas, with these readings:

- A corner with a banner is taken: `build_settlement` gives R-BLD-5 (R-BAN-10). A road that would only join past a banner of an opponent is not connected: R-BLD-4 (R-BAN-9).
- `steal`: who is under `safe_conduct` is not a target, R-ROB-4 (R-CARD-16). `discard`: the number of R-WALL-3, with the rule R-SEVEN-1.
- `buy_development` has an empty deck, R-DEV-1, and nobody holds a card to play, O-MOVE-1 (R-MUR-2).
- `trade_supply`: a lower rate by the ability of `fair` is a right like that of a port (R-BRANCH-3).

`engine_legal` lists every move of Murallas, in the order of `MurallasMove` and `MurallasAction`: none has a limit in place of the list. For `improve` it lists one move for each possible `site`, and for `town_feast` each pair that gives something.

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

Murallas adds these. All are of the type `expansion`, but `action_drawn` and `action_sold`, which are of the type `expansion_secret` for one seat, while the others get `action_drawn_hidden` and `action_sold_hidden` in their place. "Clockwise" starts with the active player.

| Move | Events |
|---|---|
| `place_settlement` in round 1 | `city_built` in place of `settlement_built` (R-MUR-6) |
| `roll_dice` | `dice_rolled`, `event_rolled`, then those of the face, below. Then, unless somebody owes a choice or the active player has won, what the two dice give: `resources_produced`, or nothing for a 7 |
| face `march`, `forced_march` | `raid_moved`. On day 6 also `raid_attacked`, and then: with a laurel `laurel_won`; without one, but with a defence that held, one `cards_taken` for each of the best that gets something, clockwise; after a sack one `wall_lost` or `city_ruined` for each sacked player with a single standing city, clockwise |
| face `muster` | One `banner_mustered` for each player who has a resting banner, clockwise |
| face of a branch | One `action_drawn` for each player who draws, clockwise |
| `yield_city` | `wall_lost` or `city_ruined`. After the last one what the two dice give, as for `roll_dice` |
| `improve` | `branch_raised`, `landmark_taken`? |
| `build_wall`, `repair` | `wall_built`, `city_repaired` |
| `recruit` | `banner_recruited`, `award_changed`? |
| `promote`, `rally` | `banner_promoted`, `banner_rallied` |
| `march` | `banner_marched`. If it displaces a banner: `banner_displaced`, and `banner_dismissed` if that one has nowhere to go, or `banner_retreated` if it has one place. Then `award_changed`?, but not while the phase is `retreat` (R-BAN-11) |
| `retreat` | `banner_retreated`, `award_changed`? |
| `chase_robber` | `robber_chased`. The next move is `move_robber`, with the cause `chase` |
| `play_action` | `action_played`, then those of the card, below |
| `road_crew`, `market_day`, `alarm_bell`, `safe_conduct` | None: the view shows it |
| `masons` | `city_repaired` or `wall_built` |
| `good_seam`, `full_kilns`, `town_feast`, `caravan` | `cards_taken` |
| `new_route` | `road_moved`, `award_changed`? |
| `toll` | The theft for each opponent it takes a card from, clockwise, as for `steal` |
| `forced_barter` | `bartered`, also with `count` 0 |
| `levy` | `banner_promoted`, or `banner_recruited` and `award_changed`? |
| `ambush`, `scouts` | `banner_ambushed`, `raid_moved` |
| `sell_action` | `action_sold`, `cards_taken` |
| `trade_supply` | `supply_traded`, with `count` 2 if `market_day` gave 2 cards |

- `raid_attacked` has strength and shares of the moment of the attack. From that event on the raid is on day 0, the attack is counted and all banners rest, also while the phase `sack` still waits (R-RAID-9).
- `award_changed` is that of `longest_road`: nobody has `largest_army` (R-MUR-2).
- `today` of a banner: `march` and `chase_robber` make it `acted`. `rally` makes it `rallied`, but one that has `acted` stays so (R-BAN-4). `alarm_bell` makes it `idle`, except one that has `acted`. A banner that is recruited or withdraws is `idle`, and nothing else in a turn changes it.
- `free_rally_used` becomes true only with a rally that cost nothing (R-BRANCH-3).
- `played` loses the cards of a branch when its deck is formed again (R-DECK-1). No event tells it: the view shows it.
- A turn that starts has only `turn_started`. That `today` of the banners, `turn` and `safe` change with it follows from R-MUR-7 and R-CARD-15.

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

Murallas, checked too, in a state and in a view:

- `levels`, `laurels`, `hands` or `held`, or `shares`, with another length than the number of players. `safe` or `pending` not ascending.
- `walls`, `ruins` or `banners` not ascending, or off the board. A wall or a ruin without a city, or both on one corner. A landmark that is not on a city of its holder, or two on one corner (INV-M4).
- A banner on a building, of a seat that is not in the game, or a fifth one of a player (INV-M3).
- Action cards that do not add up to section 9 of `murallas.md`, more than 4 in a hand (INV-M2), or a development card.
- `sack` in the second part of a paired turn, or with a seat that has no standing city. `retreat` of the active player, of one who has 4 banners on the board, or with no banner of the active player on `origin`.
- An own part without `actions`, or with other numbers of each branch than `held` shows. In a game of another expansion or of none, any own part.

And trusted:

- Levels and landmarks that break INV-M5, a banner whose `ready` does not fit `today`, or a `turn` that nobody can have come to.
- `sack` with a seat that had a single standing city to give, or `retreat` with fewer than two places to go.
- In a view, `strength`, `shares`, `deck_left` and `played` that do not follow from the rest.

A trusted fault may still trap. The server then keeps the old state (PLAN section 1).
