# Murallas: design of the contract (decided; change it only where it cannot work, and say so)

Base: the shared seam (`origin/feat/expansion-mareas`, PR 6; or `origin/main` once it is merged). Rules: contracts/murallas.md.

## 1. Goods as cards

- `Resource` stays the five resources: terrains, 2:1 ports, `monopoly`, `year_of_plenty`.
- New enum `Good`: tile, ale, steel. New enum `CardKind`: wood, brick, wool, wheat, ore, tile, ale, steel (canonical order).
- `CardKind` replaces `Resource` where one card of a hand or of the supply is named: `trade_supply` (give, get), its event, `StolenCard`, `Shortage`.
- `ResourceCounts` gets three optional keys, tile, ale, steel, written ONLY when not 0. Reading: missing is 0, and an explicit 0 is refused, so that one value has one form. In Blood it stays one array, now of 8. The base game never has goods, so its bytes stay the same: contracts/games and the examples prove it.
- The same for supply levels (missing means `none`) and trade rates (missing means none).
- A game without this expansion refuses a move that names a good: malformed, O-EXP-3. One hook decides it: which kinds of cards this game has, and how many of each.
- Discard, theft, supply trade, player trade, hand size and INV-1 then work with goods without moves of their own.
- The optional-key rule of the generators ("a `$ref`, last, for expansions only") may need a small extension. Keep the subset strict.

## 2. The expansion's part

`MurallasChoice`: only the type. No options.

State (server): `levels` by seat {works, fair, watch}; `landmarks` {works, fair, watch}, each null or {seat, corner}; `walls` and `ruins`: corners, ascending; `banners`: {corner, seat, rank 1-3, ready, today: idle | rallied | acted}, ascending by corner; `raid` {day 0-5, attacks}; `laurels` by seat; `deck`, `played`: counts of the 15 action cards; `hands` by seat: the same counts; `safe`: seats under safe_conduct; `turn` {actions_played 0-2, free_rally_used, road_crew, market_day}.

View (everyone): the same without `deck` and `hands`; in their place `deck_left` and, by seat, `held`, each {works, fair, watch}. `raid` also has `strength` and `shares` by seat, so that no screen repeats the rules.
Own (seat): `actions`, the counts of the own action cards.

Buildings: a ruin and a walled city are `city` in the base `buildings`.

Phases: `sack` {dice, pending: seats}; `retreat` {dice, seat, rank, origin}. The banner that displaced it already stands on `origin`. After `sack` the two dice are resolved with `dice`.

Moves: improve{branch, site: corner | null}, build_wall{corner}, repair{corner}, recruit{corner}, promote{corner}, rally{corner}, march{from, to}, chase_robber{corner}, yield_city{corner}, retreat{corner}, play_action{action}, sell_action{card}. `action` is a union tagged with the code of the card, with its targets: masons{corner}, good_seam{hex}, new_route{from, to}, forced_barter{seat, get, give: CardKind}, town_feast{cards}, levy{corner}, ambush{corner}, scouts{direction: back | forward}, and no targets for road_crew, full_kilns, market_day, toll, caravan, alarm_bell, safe_conduct.

Events, everyone: event_rolled{seat, face}, raid_moved{by, day}, raid_attacked{strength, shares, held}, laurel_won{seat}, cards_taken{seat, cards} (defenders, good_seam, full_kilns, town_feast, caravan, sale), wall_lost{seat, corner}, city_ruined{seat, corner}, banner_mustered{seat, corner}, action_drawn_hidden{seat, branch}, action_sold_hidden{seat, branch}, action_played{seat, action}, branch_raised{seat, branch, level}, landmark_taken{seat, branch, corner, previous: seat | null}, wall_built{seat, corner}, city_repaired{seat, corner}, banner_recruited{seat, corner}, banner_promoted{seat, corner, rank}, banner_rallied{seat, corner}, banner_marched{seat, from, to}, banner_displaced{seat, corner}, banner_retreated{seat, from, to}, banner_dismissed{seat, corner}, robber_chased{seat, corner}, bartered{seat, victim, get, give, count}, banner_ambushed{seat, corner, rank}, road_moved{seat, from, to}.
Events, one seat: action_drawn{seat, card}, action_sold{seat, card}. `toll` uses the theft events of the base game.

Legal moves: list them all. Only if the answer for a real game passes 64 KB, give limits in place of the list for forced_barter and new_route.

## 3. Hooks in the base rules (each answers for the base game what the base game does)

piece of the first setup round | whether there are development cards and largest_army | cost of road, city | yield of a building on a hex (cards, goods too) | the roll: a step before the two dice are resolved that may stop in a phase, and the function that resolves the dice later | largest hand without a discard, and who is exempt | who can be robbed | which corners block a seat (roads, routes) and which take no settlement | rates of the supply, and how many cards a supply trade gives | start of a turn | points and points to win | entropy | sizes of the supply.
