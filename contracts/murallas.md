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
| `share` | what a player adds to the defence | aporte |
| `muster` | face of the event die | alarde |
| `laurel` | point for the best defender | laurel |
| `event die` | | dado de sucesos |

## 2. Game and components

- **R-MUR-1** 3 to 6 people play. 3 or 4 use the small board and 5 or 6 the large one with paired turns (`rules.md` section 17). Only `variable` is played.
- **R-MUR-2** There are no development cards and no `largest_army`. `longest_road` stays.
- **R-MUR-3** There are 14 cards of each good, or 20 with 5 or 6 players.
- **R-MUR-4** Besides the pieces of R-COMP-7, each player has 4 banners. There is one landmark for each branch. Walls do not run out.
- **R-MUR-5** Each branch has a deck of 16 action cards (section 9).
- **R-MUR-6** In round 1 of the setup each player places a city, not a settlement. It is one of their 4 cities. Round 2 places a settlement and gives its resources (R-SET-6). Nobody starts with goods.
- **R-MUR-7** With 5 or 6 players each part of a paired turn (R-BIG-8) is a turn for everything here that lasts for a turn or happens once in it. The second part has no roll and no event die. All moves of the action phase are possible in it, `forced_barter` included, but no trade between players (R-BIG-10).

## 3. Goods

- **R-GOOD-1** On hills, fields and mountains a standing city yields 1 resource and 1 good: `tile` on hills, `ale` on fields, `steel` on mountains. On forest and pasture it yields 2 resources, as in R-PROD-3. A settlement yields 1 resource.
- **R-GOOD-2** A shortage of a good is settled like one of a resource: R-PROD-4 to R-PROD-7.
- **R-GOOD-3** Goods are cards in hand. They are hidden like resources (R-INFO-1), count for the limit of a 7 (R-WALL-3), and can be discarded and stolen. The number of cards a player holds is public as one total.
- **R-GOOD-4** Goods can be on either side of a trade with the supply and of a trade between players, with the rules for resources. A 3:1 port serves goods too. A 2:1 port serves only its resource.

## 4. Branches

- **R-BRANCH-1** Each player has a level from 0 to 4 in each branch, all 0 at the start. Levels are public and never go down.
- **R-BRANCH-2** In the action phase a player with a standing city may raise a branch by one level. Levels 1 to 4 cost 1, 2, 3 and 5 goods of that branch.† There is no limit for each turn.
- **R-BRANCH-3** From level 2 a branch gives its ability for the rest of the game:
  - `works`, **Andamios**: a city, a wall and a repair cost 1 ore less.
  - `fair`, **Regateo**: the rate of a trade with the supply is 1 card lower, but never under 2. So everything trades at 3, and at 2 with a 3:1 port.
  - `watch`, **Toque de alba**: the first banner rallied each turn costs nothing. A rally paid for earlier in the turn, before the level was reached, does not use this up.
- **R-BRANCH-4** With the ability of `fair` a player may still choose any higher rate they are entitled to.

## 5. Landmarks

- **R-MARK-1** The first player to reach level 3 in a branch takes its landmark. It is worth 2 points while its city stands, and nothing while that city is a ruin.
- **R-MARK-2** A player whose level becomes strictly higher than the holder's takes the landmark at once. An equal level leaves it where it is.
- **R-MARK-3** Who takes a landmark names, in the same move, a standing city of theirs without another landmark, and the landmark goes there. It stays until somebody else takes it. All of it happens at once: the goods are paid, the level rises, the landmark leaves the old city and stands in the new one. Then victory is checked.
- **R-MARK-4** A player with no city for the landmark cannot buy a level that would give it to them.
- **R-MARK-5** A landmark does not protect its city from a sack. It stays in the ruin, and counts again after the repair.

## 6. Walls

- **R-WALL-1** A wall costs 1 wood, 1 brick and 1 ore. It goes around a standing city of the player that has none. It stays when a landmark comes or goes.
- **R-WALL-2** A wall gives no points. It adds 1 to the share of its owner in the defence (R-RAID-3) and takes one sack in place of its city (R-RAID-8).
- **R-WALL-3** On a 7 a player discards if they hold more than 7 cards plus 2 for each of their walls. They discard half of all their cards, rounded down.

## 7. Ruins

- **R-RUIN-1** A sacked city becomes a ruin. It is worth 1 point and yields like a settlement. It is still a city piece: its corner is taken, and roads and ports work.
- **R-RUIN-2** A ruin has no wall and is not a standing city. It may hold a landmark, which gives no points there.
- **R-RUIN-3** The repair of a ruin costs 1 brick, 1 wheat and 1 ore and makes it a standing city again.

## 8. Banners

- **R-BAN-1** Recruiting costs 1 wood and 1 wool. The banner starts with rank 1, resting, on a corner without a building or a banner that touches a road of the player. The distance rule does not apply.
- **R-BAN-2** Promoting costs 1 wool and 1 ore and raises a banner of the player by one rank, up to 3. It stays ready or resting as it was.
- **R-BAN-3** Rallying costs 1 wheat and makes a resting banner ready. A banner rallied in a turn counts for the defence at once, but cannot act in that turn. One that has already acted can be rallied too, and does not act again.
- **R-BAN-4** A ready banner that was not rallied this turn may act in the action phase of its owner, once in a turn. It then rests. The actions are the march and the chase.
- **R-BAN-5** March: the banner goes along roads of its owner to another corner without a building. It may pass corners with buildings and banners of its owner, but none with those of an opponent.
- **R-BAN-6** The march may end on a corner with an opponent's banner of a lower rank, and displaces it. It may not end on any other banner.
- **R-BAN-7** The owner of a displaced banner chooses where it withdraws: a corner without a building or a banner that it can reach from there along its own roads by R-BAN-5. It keeps its rank and rests. If there is none, the banner goes back to its owner, who can recruit it again. With only one such corner it goes there without asking.
- **R-BAN-8** Chase: a banner on a corner of the robber's hex drives him away. The active player moves the robber and steals (R-ROB-2 to R-ROB-8).
- **R-BAN-9** For everybody else a banner blocks its corner as a building does: no road goes on past it (R-BLD-4) and no route passes through it (R-LONG-3).
- **R-BAN-10** Nobody builds a settlement on a corner with a banner, its owner included.
- **R-BAN-11** `longest_road` is worked out again by R-LONG-5 after every change of a banner or a road. A march that displaces a banner is one change, which ends when that banner has withdrawn: until then the award stays where it is, and victory is not checked.

## 9. Action cards

- **R-DECK-1** Each deck is drawn from at random: every action card left in it is equally likely. When a deck is empty, the action cards of its branch that were played form it again. That happens at the moment when a player with fewer than 4 action cards is to draw from it, not before. If there are none, nobody draws.
- **R-DECK-2** A player holds 4 action cards at most, and with 4 they draw none. Action cards are not cards in hand for a 7, a theft or a trade.
- **R-DECK-3** In the action phase the active player may play up to 2 action cards in a turn, also those drawn in that turn. The move names the card and everything it needs: place, hex, player, kinds of cards. It is carried out completely before the next move.
- **R-DECK-4** An action card cannot be played without a legal target, nor when what everybody can see shows that it would do nothing.
- **R-DECK-5** In the action phase a player may sell an action card if the supply has a good of its branch: they take 1 of them, and the card goes back into its deck. Everybody learns the branch, not the card. A sale does not count for R-DECK-3.
- **R-DECK-6** Where an action card takes more from the supply than there is, the player takes what there is.

**Obra**

| ID | Code | Spanish | Count | Effect |
|---|---|---|---|---|
| **R-CARD-1** | `road_crew` | Cuadrilla de caminos | 4 | For the rest of the turn each of your roads costs 1 wood and no brick |
| **R-CARD-2** | `masons` | Maestros canteros | 4 | Repair one of your ruins, or put a wall around one of your standing cities that has none, at no cost |
| **R-CARD-3** | `good_seam` | Buena veta | 3 | Choose a hex with a number and a building of yours, but not the robber's. Take what your buildings there yield |
| **R-CARD-4** | `new_route` | Nuevo trazado | 2 | Move one of your roads with a loose end to another edge where you may build a road once the first one is gone. An end is loose when its corner has no other road, building or banner of yours |
| **R-CARD-5** | `full_kilns` | Hornos llenos | 3 | Take 1 `tile`, and 1 more for each of your walls |

**Feria**

| ID | Code | Spanish | Count | Effect |
|---|---|---|---|---|
| **R-CARD-6** | `market_day` | Día de mercado | 4 | Your next trade with the supply in this turn gives you 2 cards in place of 1, or 1 if the supply has no more. It cannot be played again before that trade |
| **R-CARD-7** | `toll` | Portazgo | 3 | Each opponent with more cards in hand than you gives you one at random. Hands are compared before the first card moves |
| **R-CARD-8** | `forced_barter` | Trueque forzoso | 3 | Choose an opponent with cards, a kind of card you want and another of which you hold at least 2. They give you up to 2 of the first, and you give them as many of the second. If they have none, nothing moves and the action card is spent |
| **R-CARD-9** | `town_feast` | Fiesta mayor | 3 | Take 2 goods of your choice, the same or different |
| **R-CARD-10** | `caravan` | Caravana | 3 | Take 1 resource of each kind of terrain that your standing cities touch. The robber does not matter |

**Guardia**

| ID | Code | Spanish | Count | Effect |
|---|---|---|---|---|
| **R-CARD-11** | `alarm_bell` | Toque de rebato | 4 | All your banners that have not acted in this turn become ready and can act in it, also those rallied in it |
| **R-CARD-12** | `levy` | Leva | 4 | Recruit a banner (R-BAN-1), or promote one of yours by one rank, at no cost |
| **R-CARD-13** | `ambush` | Emboscada | 3 | Choose an opponent's banner. It rests and loses one rank, but never goes under rank 1 |
| **R-CARD-14** | `scouts` | Exploradores | 3 | Move the raid 2 days back or 2 days forward, never under day 0 or over day 5 |
| **R-CARD-15** | `safe_conduct` | Salvoconducto | 2 | Until your next turn starts you discard nothing on a 7, and no robber, Portazgo or Trueque forzoso takes cards from you. It does not help against a sack or a march |

- **R-CARD-16** A player under `safe_conduct` cannot be chosen for a theft. If nobody else can be, there is none. With one player left it happens without asking (O-MOVE-4). With 5 or 6 players the protection ends when either part of a turn makes its holder the active player.

## 10. Roll and event die

- **R-EVENT-1** The event die is rolled together with the two dice. Its six faces are `march`, `forced_march`, `muster`, `works`, `fair` and `watch`.
- **R-EVENT-2** It is resolved completely before the result of the two dice, a 7 included.
- **R-EVENT-3** `march` moves the raid 1 day and `forced_march` 2 days. With `muster` each player who has a resting banner gets one of them ready at no cost: that of the highest rank, and among equals the one on the lowest corner. It can act in the same turn.
- **R-EVENT-4** On the face of a branch every player draws one action card of that branch if their level in it is at least the lower of the two dice. They draw clockwise, starting with the active player.

## 11. The raid

- **R-RAID-1** The raid starts at day 0. On day 6 it attacks at once, and days left over are lost.†
- **R-RAID-2** Its strength is the number of standing cities of all players, plus 1 for each earlier attack, but at most 3 for all of them.†
- **R-RAID-3** The share of a player is the sum of the ranks of their ready banners, plus 1 for each of their walls. The defence is the sum of all shares.
- **R-RAID-4** The defence holds if it is at least the strength.
- **R-RAID-5** If it holds, the player with the largest share takes a laurel, worth 1 point, whether they have a standing city or not. Nobody holds more than 3 laurels.
- **R-RAID-6** If it holds and two or more players have the largest share, or the one who has it already holds 3 laurels, there is no laurel. Each of them takes 1 card of each good, clockwise from the active player, as far as the supply goes. With a largest share of 0 nobody takes anything.
- **R-RAID-7** If it does not hold, the raid sacks. Only players with a standing city can be sacked. Of those, each player with the smallest share is sacked once. Strength, shares and who is sacked are settled before the first sack.
- **R-RAID-8** Who is sacked chooses one of their standing cities. If it has a wall, the wall is lost and the city stands. If not, the city becomes a ruin. With only one standing city there is nothing to choose. The choices do not depend on each other, and each takes effect at once.
- **R-RAID-9** An attack ends with all banners at rest, the raid at day 0 and the count of attacks one higher, also if nobody was sacked. If the active player now has enough points, the game ends. If not, the two dice are resolved with the cities and walls as they are now.

## 12. Victory

- **R-MWIN-1** Points: settlement 1, standing city 2, ruin 1, landmark in a standing city 2, laurel 1, `longest_road` 2. All of them are public.
- **R-MWIN-2** 14 points win.† R-WIN-2 to R-WIN-5 hold with that number.
- **R-MWIN-3** After 8 attacks the war wears everybody out: each further attack lowers the points that win by 1.† It counts at once, for the active player in the same move and for the others when their turn starts (R-WIN-5). Nobody has fewer than 2 points, so the raid ends every game.

## 13. Online additions

### Chance

- **O-MRAND-1** `engine_new` uses its bytes as the base game does, without the shuffle of the deck.
- **O-MRAND-2** Every `engine_apply` receives 40 new bytes. A roll uses `draw(6) + 1` for each of the two dice, then `draw(6)` for the event die, which gives the faces in the order of R-EVENT-1.
- **O-MRAND-3** To draw an action card, list what is left in the deck in the order of section 9 and take item `draw(size)`. Each player who draws takes the next bytes, and who draws nothing uses none. A deck is stored as counts, so it has no order that could leak.
- **O-MRAND-4** A theft lists the cards in the order wood, brick, wool, wheat, ore, tile, ale, steel and takes item `draw(hand size)`. `toll` does this for each opponent it takes a card from, clockwise from the active player.

### Moves

- **O-MMOVE-1** The checks of O-MOVE-1 and their order hold for the moves of this expansion. "Nothing left" is a banner not in reserve (R-MUR-4) or a branch at level 4. "Card not playable" is an action card the player does not hold, or a third one in a turn. R-DECK-4 gives an illegal target.
- **O-MMOVE-2** `improve(branch, site)` has a `site` exactly when the level takes a landmark (R-MARK-3). `engine_legal` lists one move for each possible city.
- **O-MMOVE-3** The engine chooses alone where there is a single answer in R-BAN-7 and R-RAID-8.

### Views

- **O-MVIEW-1** Everybody sees levels, landmarks, walls, ruins, banners with rank and state, the day and the number of attacks, laurels, the action cards played, how many are left in each deck, how many of each branch each player holds, who is under `safe_conduct`, what holds for the rest of the turn, and the points that win now (R-MWIN-3).
- **O-MVIEW-2** Only its owner sees which action cards and which goods a hand holds. Nobody sees what is left in a deck.
- **O-MVIEW-3** For each good everybody sees `none`, `one` or `two_or_more` of the supply (O-VIEW-3).
- **O-MVIEW-4** When somebody draws or sells an action card, everybody learns who and of which branch. Only that player sees which one. A theft by `toll` follows O-VIEW-5.
- **O-MVIEW-5** `forced_barter` is public: who, what was asked for, what was given and how many. That it shows how many cards of one kind somebody held, if fewer than 2, is meant.
- **O-MVIEW-6** Who counts the action cards played can work out what is left. That is part of the game: a deck of which all others were seen has no secret.

### Default moves

- **O-MTIME-1** As in O-TIME-2, and:

| Phase | Default |
|---|---|
| `Sack` | a city with a wall if there is one; among several, the fewest pips, then the lowest corner |
| `Retreat` | the lowest corner |
| `Discard` | as in O-TIME-2, with the goods after ore in the order tile, ale, steel |

## 14. Phases

| Phase | Who may act | Legal moves | Next phase |
|---|---|---|---|
| `Roll` | active player | `roll_dice` | `Sack` if the raid sacks and somebody has a choice; otherwise what the two dice give |
| `Sack` | every seat that owes a choice, in any order | `yield_city(corner)` | same, until none is owed; then what the two dice give |
| `Main` | active player | those of the base game without development cards, and `improve(branch, site)`, `build_wall(corner)`, `repair(corner)`, `recruit(corner)`, `promote(corner)`, `rally(corner)`, `march(from, to)`, `chase_robber(corner)`, `play_action(card)`, `sell_action(card)` | `Main`, or one of the phases below |
| `Retreat` | owner of the displaced banner | `retreat(corner)` | `Main` |
| `MoveRobber`, `Steal` | active player | as in the base game | after a chase: `Main` |

All moves of the active player in `Main` close open offers, as O-TRADE-7 says.

## 15. Invariants

Checked after every move of every random game, with those of `rules.md` that still apply.

- **INV-M1** For each good, all hands plus the supply equal R-MUR-3.
- **INV-M2** For each deck, the cards in it, in hands and played are those of section 9. Nobody holds more than 4.
- **INV-M3** Nobody has more than 4 banners. No corner has two banners, or a banner and a building.
- **INV-M4** Walls stand on standing cities, and landmarks on cities or ruins of their holder. No city has two landmarks.
- **INV-M5** A landmark has a holder exactly if somebody has level 3 or more in its branch. Nobody has a higher level than its holder.
- **INV-M6** Between moves the raid is on a day from 0 to 5.
- **INV-M7** Two states that differ only in the action cards of others, in the goods of others or in the contents of the decks, with equal numbers of them, give equal views (INV-5).
- **INV-M8** Nobody holds more than 3 laurels.

## 16. Measurements

200 games for each number of players between bots of the level `medium`, on random boards, with the numbers above (`dist/arena mmmm 200 22 murallas`, 2026-12-31). With 5 and 6 players each part of a paired turn counts as a turn. Every game ended with a winner.

| Players | 3 | 4 | 5 | 6 |
|---|---|---|---|---|
| Turns: average, 95% of the games, longest | 70, 93, 131 | 82, 122, 207 | 140, 189, 227 | 158, 218, 564 |
| Attacks in a game | 5.0 | 6.0 | 5.0 | 5.7 |
| Attacks that the defence held | 39% | 40% | 34% | 38% |
| Winners with points from settlements | 78% | 85% | 87% | 90% |
| from standing cities | 100% | 100% | 100% | 100% |
| from landmarks | 94% | 85% | 79% | 82% |
| from laurels | 34% | 40% | 30% | 25% |
| from `longest_road` | 77% | 76% | 73% | 69% |

A long game can fill up: every branch at level 4, 4 banners of rank 3 for each player, and walls everywhere. No landmark can change hands then, the raid has at most 27 against shares of 16 each, and ties give no laurel. Bots that all rally for the tie did not end such a game in 3,000 turns, about once in 200 games. They stop rallying for a tie that brings nothing. People may not.
