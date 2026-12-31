# Rules contract: Murallas y Estandartes

An original expansion about developing cities and defending them. Its code is `murallas`. Everything in `rules.md` holds here too, except what this document changes. The design, the names, the numbers and the texts are our own, and no published rulebook or card list was used as a source.

- IDs work as in `rules.md`: stable, cited by tests, never reused. `R-` is a rule of the game, `O-` one for playing online.
- "Standing city" means a city that is not a ruin (R-RUIN-1).
- "Card" alone means a resource or a good in hand. An action card is always called that.
- Numbers marked † were set by games between bots. Section 16 has the measurements.

## 1. Terms

| Code | Meaning | Spanish for players |
|---|---|---|
| `good` | second tier of cards | manufactura |
| `tile` | good from hills | azulejos |
| `ale` | good from fields | cerveza |
| `steel` | good from mountains | acero |
| `branch` | line of city improvement | gremio |
| `works` | branch paid with `tile` | Obra |
| `fair` | branch paid with `ale` | Feria |
| `watch` | branch paid with `steel` | Guardia |
| `level` | how far a branch has come | nivel |
| `landmark` | special building of a branch | hito |
| landmark of `works`, `fair`, `watch` | | Torre del Reloj, Lonja Mayor, Ciudadela |
| ability of `works`, `fair`, `watch` | | Andamios, Regateo, Toque de alba |
| `action card` | card of the three decks | edicto |
| `banner` | company of soldiers on a corner | estandarte |
| `rank` 1, 2, 3 | strength of a banner | patrulla, compañía, hueste |
| `ready`, `resting` | | en guardia, en reposo |
| `wall` | | muralla |
| `ruin` | sacked city | ciudad en ruinas |
| `raid` | the army that approaches | la Mesnada del Cuervo |
| `day` | step of the raid | jornada |
| `laurel` | point for the best defender | laurel |
| `event die` | | dado de sucesos |

## 2. Game and components

- **R-MUR-1** 3 to 6 people play. 3 or 4 use the small board and 5 or 6 the large one with paired turns (`rules.md` section 17). Only `variable` is played.
- **R-MUR-2** There are no development cards and no `largest_army`. `longest_road` stays.
- **R-MUR-3** There are 14 cards of each good, or 20 with 5 or 6 players.
- **R-MUR-4** Besides the pieces of R-COMP-7, each player has 4 banners. There is one landmark for each branch. Walls and laurels do not run out.
- **R-MUR-5** Each branch has a deck of 16 action cards (section 9).
- **R-MUR-6** In round 1 of the setup each player places a city, not a settlement. It is one of their 4 cities. Round 2 places a settlement and gives its resources (R-SET-6). Nobody starts with goods.

## 3. Goods

- **R-GOOD-1** On hills, fields and mountains a standing city yields 1 resource and 1 good: `tile` on hills, `ale` on fields, `steel` on mountains. On forest and pasture it yields 2 resources, as in R-PROD-3. A settlement yields 1 resource.
- **R-GOOD-2** A shortage of a good is settled like one of a resource: R-PROD-4 to R-PROD-7.
- **R-GOOD-3** Goods are cards in hand. They are hidden like resources (R-INFO-1), count for the limit of a 7 (R-WALL-3), and can be discarded and stolen. The number of cards a player holds is public as one total.
- **R-GOOD-4** Goods can be on either side of a trade with the supply and of a trade between players, with the rules for resources. A 3:1 port serves goods too. A 2:1 port serves only its resource.

## 4. Branches

- **R-BRANCH-1** Each player has a level from 0 to 5 in each branch, all 0 at the start. Levels are public and never go down.
- **R-BRANCH-2** In the action phase a player with a standing city may raise a branch by one level. Levels 1 to 5 cost 1, 2, 2, 3 and 4 goods of that branch.† There is no limit for each turn.
- **R-BRANCH-3** From level 2 a branch gives its ability for the rest of the game:
  - `works`, **Andamios**: a city, a wall and a repair cost 1 ore less.
  - `fair`, **Regateo**: the rate of a trade with the supply is 1 card lower, but never under 2. So everything trades at 3, and at 2 with a 3:1 port.
  - `watch`, **Toque de alba**: the first banner rallied each turn costs nothing.
- **R-BRANCH-4** With the ability of `fair` a player may still choose any higher rate they are entitled to.

## 5. Landmarks

- **R-MARK-1** The first player to reach level 3 in a branch takes its landmark, worth 2 points.
- **R-MARK-2** A player whose level becomes strictly higher than the holder's takes the landmark at once. An equal level leaves it where it is.
- **R-MARK-3** A landmark stands on a standing city of its holder that has no other landmark. The holder chooses the city when they take it. It stays there until somebody else takes it.
- **R-MARK-4** A player with no city for the landmark cannot buy a level that would give it to them.
- **R-MARK-5** A city with a landmark cannot be sacked.

## 6. Walls

- **R-WALL-1** A wall costs 1 wood, 1 brick and 1 ore. It goes around a standing city of the player that has none.
- **R-WALL-2** A wall gives no points. It takes one sack in place of its city (R-RAID-8).
- **R-WALL-3** On a 7 a player discards if they hold more than 7 cards plus 2 for each of their walls. They discard half of all their cards, rounded down.

## 7. Ruins

- **R-RUIN-1** A sacked city becomes a ruin. It is worth 1 point and yields like a settlement. It is still a city piece: its corner is taken, and roads and ports work.
- **R-RUIN-2** A ruin has no wall and no landmark, and is not a standing city.
- **R-RUIN-3** The repair of a ruin costs 1 brick, 1 wheat and 1 ore and makes it a standing city again.

## 8. Banners

- **R-BAN-1** Recruiting costs 1 wood and 1 wool. The banner starts with rank 1, resting, on a corner without a building or a banner that touches a road of the player. The distance rule does not apply.
- **R-BAN-2** Promoting costs 1 wool and 1 ore and raises a banner of the player by one rank, up to 3. It stays ready or resting as it was.
- **R-BAN-3** Rallying costs 1 wheat and makes a resting banner ready. A banner rallied in a turn counts for the defence at once, but cannot act in that turn.
- **R-BAN-4** A ready banner that was not rallied this turn may act once, in the action phase of its owner. It then rests. The actions are the march and the chase.
- **R-BAN-5** March: the banner goes along roads of its owner to another corner without a building. It may pass corners with buildings and banners of its owner, but none with those of an opponent.
- **R-BAN-6** The march may end on a corner with an opponent's banner of a lower rank, and displaces it. It may not end on any other banner.
- **R-BAN-7** The owner of a displaced banner chooses where it withdraws: a corner without a building or a banner that it can reach from there along its own roads by R-BAN-5. It keeps its rank and rests. If there is none, the banner goes back to its owner, who can recruit it again. With only one such corner it goes there without asking.
- **R-BAN-8** Chase: a banner on a corner of the robber's hex drives him away. The active player moves the robber and steals (R-ROB-2 to R-ROB-8).
- **R-BAN-9** For everybody else a banner blocks its corner as a building does: no road goes on past it (R-BLD-4) and no route passes through it (R-LONG-3).
- **R-BAN-10** Nobody builds a settlement on a corner with a banner, its owner included.
- **R-BAN-11** The holder of `longest_road` is worked out again by R-LONG-5 after every change of a banner or a road.

## 9. Action cards

- **R-DECK-1** Each deck is drawn from at random: every card left in it is equally likely. When a deck is empty, the action cards of its branch that were played or sold form it again. If there are none, nobody draws.
- **R-DECK-2** A player holds 4 action cards at most, and with 4 they draw none. Action cards are not cards in hand for a 7, a theft or a trade.
- **R-DECK-3** In the action phase the active player may play up to 2 action cards in a turn, also those drawn in that turn.
- **R-DECK-4** An action card that everybody can see would do nothing cannot be played.
- **R-DECK-5** In the action phase a player may sell an action card: it is put with the played ones, and they take 1 good of its branch if the supply has it. A sale does not count for R-DECK-3.
- **R-DECK-6** Where an action card takes more from the supply than there is, the player takes what there is.

**Obra**

| ID | Code | Spanish | Count | Effect |
|---|---|---|---|---|
| **R-CARD-1** | `road_crew` | Cuadrilla de caminos | 4 | For the rest of the turn each of your roads costs 1 wood and no brick |
| **R-CARD-2** | `masons` | Maestros canteros | 4 | Repair one of your ruins, or put a wall around one of your standing cities that has none, at no cost |
| **R-CARD-3** | `good_seam` | Buena veta | 3 | Choose a hex with a building of yours, but not the robber's. Take what your buildings there yield |
| **R-CARD-4** | `new_route` | Nuevo trazado | 2 | Take back one of your roads with a loose end and build a road at no cost. An end is loose when its corner has no other road, building or banner of yours |
| **R-CARD-5** | `full_kilns` | Hornos llenos | 3 | Take 1 `tile`, and 1 more for each of your walls |

**Feria**

| ID | Code | Spanish | Count | Effect |
|---|---|---|---|---|
| **R-CARD-6** | `market_day` | Día de mercado | 4 | Your next trade with the supply in this turn gives you 2 cards in place of 1 |
| **R-CARD-7** | `toll` | Portazgo | 3 | Each opponent with more cards in hand than you gives you one at random. Hands are compared before the first card moves |
| **R-CARD-8** | `forced_barter` | Trueque forzoso | 3 | Choose an opponent with cards, a kind of card you want and another of which you hold at least 2. They give you up to 2 of the first, and you give them as many of the second |
| **R-CARD-9** | `town_feast` | Fiesta mayor | 3 | Take 2 goods of your choice |
| **R-CARD-10** | `caravan` | Caravana | 3 | Take 1 resource of each kind of terrain that your standing cities touch |

**Guardia**

| ID | Code | Spanish | Count | Effect |
|---|---|---|---|---|
| **R-CARD-11** | `alarm_bell` | Toque de rebato | 4 | All your banners become ready and can act in this turn |
| **R-CARD-12** | `levy` | Leva | 4 | Recruit a banner, or promote one of yours by one rank, at no cost |
| **R-CARD-13** | `ambush` | Emboscada | 3 | Choose an opponent's banner. It rests and loses one rank, but never goes under rank 1 |
| **R-CARD-14** | `scouts` | Exploradores | 3 | Move the raid 2 days back or 2 days forward, never under 0 or over 7 |
| **R-CARD-15** | `safe_conduct` | Salvoconducto | 2 | Until your next turn starts you discard nothing on a 7, and no robber, Portazgo or Trueque forzoso takes cards from you |

- **R-CARD-16** A player under `safe_conduct` cannot be chosen for a theft. If nobody else can be, there is none.

## 10. Roll and event die

- **R-EVENT-1** The event die is rolled together with the two dice. Of its six faces, two are `march`, one is `forced_march`, and there is one for each branch.
- **R-EVENT-2** It is resolved completely before the result of the two dice, a 7 included.
- **R-EVENT-3** `march` moves the raid 1 day and `forced_march` 2 days.
- **R-EVENT-4** On the face of a branch every player draws one action card of that branch if their level in it is at least the lower of the two dice. They draw clockwise, starting with the active player.

## 11. The raid

- **R-RAID-1** The raid starts at day 0. On day 8 it attacks at once and days left over are lost.†
- **R-RAID-2** Its strength is the number of standing cities of all players, plus 1 for each earlier attack, up to 3.†
- **R-RAID-3** The defence is the sum of the ranks of all ready banners. What each player adds to it is their share.
- **R-RAID-4** The defence holds if it is at least the strength.
- **R-RAID-5** If it holds, the player with the largest share takes a laurel, worth 1 point.
- **R-RAID-6** If it holds and two or more players share the largest share, none takes a laurel. Each of them takes 1 card of each good, clockwise from the active player, as far as the supply goes. With a largest share of 0 nobody takes anything.
- **R-RAID-7** If it does not hold, the raid sacks. Only players with a standing city without a landmark can be sacked. Of those, each player with the smallest share is sacked once.
- **R-RAID-8** Who is sacked chooses one of those cities. If it has a wall, the wall is lost and the city stands. If not, the city becomes a ruin. With only one such city there is nothing to choose.
- **R-RAID-9** After an attack all banners rest, and the raid goes back to day 0. Then the two dice are resolved.

## 12. Victory

- **R-MWIN-1** Points: settlement 1, standing city 2, ruin 1, landmark 2, laurel 1, `longest_road` 2. All of them are public.
- **R-MWIN-2** 14 points win.† R-WIN-2 to R-WIN-5 hold with that number.

## 13. Online additions

### Chance

- **O-MRAND-1** `engine_new` uses its bytes as the base game does, without the shuffle of the deck.
- **O-MRAND-2** Every `engine_apply` receives 40 new bytes. A roll uses `draw(6) + 1` for each of the two dice, then `draw(6)` for the event die: 0 and 1 are `march`, 2 is `forced_march`, 3 is `works`, 4 is `fair` and 5 is `watch`.
- **O-MRAND-3** To draw an action card, list what is left in the deck in the order of section 9 and take item `draw(size)`. A deck is stored as counts, so it has no order that could leak.
- **O-MRAND-4** A theft lists the cards in the order wood, brick, wool, wheat, ore, tile, ale, steel and takes item `draw(hand size)`. `toll` does this for each opponent, clockwise from the active player.

### Moves

- **O-MMOVE-1** The checks of O-MOVE-1 and their order hold for the moves of this expansion. "Nothing left" is a banner not in reserve (R-MUR-4) or a branch at level 5. "Card not playable" is an action card the player does not hold, a third one in a turn, or one that R-DECK-4 rules out.
- **O-MMOVE-2** `new_route` takes the road away and goes to `RoadBuilding` with one road. The place it came from is always possible.
- **O-MMOVE-3** Choices with a single answer are made by the engine in R-MARK-3, R-BAN-7 and R-RAID-8.

### Views

- **O-MVIEW-1** Everybody sees levels, landmarks, walls, ruins, banners with rank and state, the day and the number of attacks, laurels, the action cards played and sold, how many are left in each deck, how many of each branch each player holds, who is under `safe_conduct`, and what holds for the rest of the turn.
- **O-MVIEW-2** Only its owner sees which action cards and which goods a hand holds. Nobody sees what is left in a deck.
- **O-MVIEW-3** For each good everybody sees `none`, `one` or `two_or_more` of the supply (O-VIEW-3).
- **O-MVIEW-4** When somebody draws an action card, everybody learns who and of which branch. Only that player sees which one. A theft by `toll` follows O-VIEW-5.
- **O-MVIEW-5** `forced_barter` is public: who, what was asked for, what was given and how many.

### Default moves

- **O-MTIME-1** As in O-TIME-2, and:

| Phase | Default |
|---|---|
| `RaiseLandmark` | the city whose hexes have the most pips; on a tie, the lowest corner |
| `Sack` | a city with a wall if there is one; among several, the fewest pips, then the lowest corner |
| `Retreat` | the lowest corner |
| `Discard` | as in O-TIME-2, with the goods after ore in the order tile, ale, steel |

## 14. Phases

| Phase | Who may act | Legal moves | Next phase |
|---|---|---|---|
| `Roll` | active player | `roll_dice` | `Sack` if the raid sacks and somebody has a choice; otherwise what the two dice give |
| `Sack` | every seat that owes a choice, in any order | `yield_city(corner)` | same, until none is owed; then what the two dice give |
| `Main` | active player | those of the base game without development cards, and `improve(branch)`, `build_wall(corner)`, `repair(corner)`, `recruit(corner)`, `promote(corner)`, `rally(corner)`, `march(from, to)`, `chase_robber(corner)`, `play_action(card)`, `sell_action(card)` | `Main`, or one of the phases below |
| `RaiseLandmark` | active player | `raise_landmark(corner)` | `Main` |
| `Retreat` | owner of the displaced banner | `retreat(corner)` | `Main` |
| `MoveRobber`, `Steal` | active player | as in the base game | after a chase: `Main` |
| `RoadBuilding` | active player | as in the base game | after `new_route`: `Main` |

All moves of the active player in `Main` close open offers, as O-TRADE-7 says.

## 15. Invariants

Checked after every move of every random game, with those of `rules.md` that still apply.

- **INV-M1** For each good, all hands plus the supply equal R-MUR-3.
- **INV-M2** For each deck, the cards in it, in hands and played or sold are those of section 9. Nobody holds more than 4.
- **INV-M3** Nobody has more than 4 banners. No corner has two banners, or a banner and a building.
- **INV-M4** Walls and landmarks stand on standing cities. No city has two landmarks.
- **INV-M5** A landmark has a holder exactly if somebody has level 3 or more in its branch. Nobody has a higher level than its holder.
- **INV-M6** Between moves the raid is on a day from 0 to 7, except in `Sack`, where it is already back at 0.
- **INV-M7** Two states that differ only in the action cards of others, in the goods of others or in the contents of the decks give equal views (INV-5).

## 16. Measurements

Filled in from games between bots when the engine plays this expansion.
