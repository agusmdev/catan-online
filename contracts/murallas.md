# Rules contract: Murallas y Estandartes

An expansion about making a city grow and holding it when an army comes for it. Its code is `murallas`. Everything in `rules.md` holds here too, development cards and `largest_army` included, except what this document changes. The design, the names, the numbers and the texts are our own. Section 14 says what is ours and why.

- IDs work as in `rules.md`: stable, cited by tests, never reused. `R-` is a rule of the game, `O-` one for playing online. The IDs of the draft of before 31 December 2026, which was another game, are void.
- "Standing city" means a city that is not a ruin (R-RUIN-1). "Ground" means the hexes of land that touch a city: one, two or three. The desert is land too.
- "Card" alone means a resource or a good in hand.
- Numbers marked † were set by games between bots. Section 13 has the measurements.

**The game in five lines.** Cities have workshops, which make goods. Goods open quarters in a city, pay for landmarks and for edicts from a public board, which are cheaper with the right quarter. The most splendid city draws an army, which names it and comes for it at the end of a count that everybody sees. Its wall and the banners on its ground hold it, also the banners of others: who saves a city that would have fallen takes the laurel. After the ninth campaign whoever leads wins.

## 1. Terms

| Code | Meaning | Spanish for players |
|---|---|---|
| `good` | second tier of cards | manufactura |
| `tile`, `ale`, `steel` | the three goods | azulejos, cerveza, acero |
| `workshop` | what makes goods in a city | taller |
| `quarter` | what a city opens | barrio |
| `works`, `fair`, `watch` | the three quarters | Obra, Feria, Guardia |
| `thriving` | city with all three quarters open | ciudad próspera |
| `landmark` of `works`, `fair`, `watch` | unique building in a city | Torre del Reloj, Lonja Mayor, Ciudadela |
| `edict` | card of the public board | edicto |
| `board of edicts` | the three edicts that lie open | tablón |
| `banner` | company of soldiers on a hex | estandarte |
| `rank` 1, 2, 3 | strength of a banner | patrulla, compañía, hueste |
| `wall` | | muralla |
| `ruin` | sacked city | ciudad en ruinas |
| `raid` | the army | la Mesnada del Cuervo |
| `campaign` | one march of the raid, from 1 to 9 | campaña |
| `day` | step of a campaign | jornada |
| `target` | the city that the raid has named | ciudad señalada |
| `splendour` | what the raid looks for | esplendor |
| `laurel` | point for holding a city | laurel |

## 2. Game and components

- **R-MUR-1** 3 to 6 people play. 3 or 4 use the small board and 5 or 6 the large one with paired turns (`rules.md` section 17). Only `variable` is played.
- **R-MUR-2** Setup, turns, production, trade, robber, development cards and awards are those of the base game.
- **R-MUR-3** There are 14 cards of each good, or 20 with 5 or 6 players. Nobody starts with one.
- **R-MUR-4** Besides the pieces of R-COMP-7, each player has 3 banners. There is one landmark of each kind. Walls, quarters and laurels do not run out.
- **R-MUR-5** There are 12 edicts, 4 for each kind of quarter (section 8), and 3 copies of each.
- **R-MUR-6** With 5 or 6 players each part of a paired turn (R-BIG-8) is a turn for everything here that happens once in a turn or lasts for one. All moves of this expansion are possible in the second part.

## 3. Workshops and goods

- **R-SHOP-1** Every standing city is a workshop. In the action phase its owner may put it to work once in each turn: they pay 1 wood and 1 card of a terrain that the city touches, and take 1 good. Hills and brick give `tile`, fields and wheat `ale`, mountains and ore `steel`.
- **R-SHOP-2** A workshop needs only the terrain. The number, the robber and the roll do not matter. It cannot work if the supply has none of that good.
- **R-SHOP-3** Goods are cards in hand. They are hidden like resources (R-INFO-1), count for the limit of a 7, and can be discarded and stolen. The number of cards a player holds is public as one total.
- **R-SHOP-4** Goods can be on either side of a trade with the supply and of a trade between players, with the rules for resources. A 3:1 port serves goods too. A 2:1 port serves only its resource. `year_of_plenty` and `monopoly` name resources only, and R-DEV-11 counts only those. One that names a good is malformed after the checks of phase and seat, as in O-EXP-3.

## 4. Quarters

- **R-QUART-1** In the action phase a player may open a quarter in a standing city of theirs. A city has room for one `works`, one `fair` and one `watch`, in any order.
- **R-QUART-2** The first and the second quarter of a city cost 1 good of their kind each, the third 2.† `works` is paid with `tile`, `fair` with `ale`, `watch` with `steel`.
- **R-QUART-3** A quarter serves only its own city, and only while that city stands:
  - `works`, **Obra**: its workshop needs no wood.
  - `fair`, **Feria**: as long as the player has one, they trade any card with the supply at 3:1 and goods at 2:1.
  - `watch`, **Guardia**: it adds 1 to the defence of the city, and a banner recruited on its ground starts with rank 2.
- **R-QUART-4** A city with all three quarters is thriving. It is worth 1 point more while it stands.
- **R-QUART-5** The splendour of a city is its number of quarters, plus 2 if it has a landmark.

## 5. Landmarks

- **R-MARK-1** A player may build the landmark of a kind in a standing city of theirs that has the quarter of that kind and no landmark, if nobody has built it yet. It costs 1 `tile`, 1 `ale` and 1 `steel`, whatever its kind.†
- **R-MARK-2** It is worth 2 points while its city stands. It stays there for the rest of the game: nobody can take it, also when the city is a ruin.

## 6. Walls and ruins

- **R-WALL-1** A wall costs 1 wood, 1 brick and 1 ore. It goes around a standing city of the player that has none, and adds 3 to the defence of that city.†
- **R-RUIN-1** A sacked city becomes a ruin and loses its wall. A ruin is worth 1 point and yields like a settlement. It is still a city piece: its corner is taken, and roads and ports work.
- **R-RUIN-2** The quarters and the landmark of a ruin stay in it, closed: they give nothing, neither ability nor points nor splendour. A ruin has no workshop and takes no wall.
- **R-RUIN-3** The repair of a ruin costs 1 brick, 1 wheat and 1 ore. It is a standing city again, with its quarters open.

## 7. Banners

- **R-BAN-1** A banner stands on a hex, not on a corner. A hex has room for one banner of each player, and none stands on the hex of the robber. A free hex for a player is one of land without the robber and without a banner of theirs.
- **R-BAN-2** Recruiting costs 1 wool and 1 wheat. The banner starts on a free hex with any building of the player, a settlement or a ruin too. It has rank 1, or 2 if the hex is of the ground of a standing city of theirs with a `watch` (R-QUART-3).
- **R-BAN-3** March: for 1 wheat a banner of the player goes to a free hex that is 1 or 2 steps away over land. What stands on the hex between does not matter. Roads do not matter. A banner may march again for another wheat.
- **R-BAN-4** The robber cannot be moved to a hex with a banner, whoever owns it. The hex goes on producing for everybody, and nothing else on it changes.
- **R-BAN-5** Banners do not fight each other, and nobody can drive one of somebody else away or keep it out.
- **R-BAN-6** A banner rises by one rank, up to 3, each time it stands on the ground of a city that holds against the raid. If the city falls, every banner on its ground goes back to its owner, who can recruit it again. There is no other way to rise.

## 8. The board of edicts

- **R-EDICT-1** Three edicts lie open for everybody, one of each kind. Nobody ever holds one in hand.
- **R-EDICT-2** Once in each turn, in the action phase, the active player may proclaim one of the three, whatever they have built. It costs 1 good of its kind, and `full_kilns` and `alarm_bell` nothing. Without a standing city with the quarter of its kind it costs 1 good of that kind more.† The move names everything the edict needs. It is carried out completely before the next move.
- **R-EDICT-3** Then another edict of that kind takes its place, drawn at random from the copies that are neither open nor proclaimed since the last shuffle. When none is left, all proclaimed ones of that kind go back first. So the same edict may lie open again.
- **R-EDICT-4** After each campaign the three open edicts are put away as if they had been proclaimed, and three new ones are drawn.
- **R-EDICT-5** An edict cannot be proclaimed without a legal target, nor when what everybody can see shows that it would do nothing.
- **R-EDICT-6** Where an edict takes more from the supply than there is, the player takes what there is.

The move carries what the edict needs: the hex for `good_seam` and `levy`, the two goods for `town_feast`, and the way and the number of days for `scouts`.

| ID | Code | Kind | Spanish | Effect |
|---|---|---|---|---|
| **R-CARD-1** | `road_crew` | `works` | Cuadrilla de caminos | For the rest of the turn each of your roads costs 1 wood and no brick |
| **R-CARD-2** | `masons` | `works` | Maestros canteros | The next quarter that you open in this turn costs nothing |
| **R-CARD-3** | `good_seam` | `works` | Buena veta | Choose a hex with a number and a building of yours, but not the robber's. Take what your buildings there yield |
| **R-CARD-4** | `full_kilns` | `works` | Hornos llenos | All your workshops that have worked in this turn can work once more |
| **R-CARD-5** | `market_day` | `fair` | Día de mercado | Your next trade with the supply in this turn gives you 2 cards in place of 1, or 1 if the supply has no more |
| **R-CARD-6** | `toll` | `fair` | Portazgo | Each opponent with a building on a hex with a banner of yours gives you one card at random |
| **R-CARD-7** | `town_feast` | `fair` | Fiesta mayor | Take 2 goods of your choice. Then each opponent with a standing city takes 1 `ale`, clockwise from you |
| **R-CARD-8** | `caravan` | `fair` | Caravana | Take 1 resource of each kind of terrain that your standing cities touch. The robber does not matter |
| **R-CARD-9** | `alarm_bell` | `watch` | Toque de rebato | Your next 3 marches in this turn cost nothing |
| **R-CARD-10** | `levy` | `watch` | Leva | Recruit a banner at no cost |
| **R-CARD-11** | `ambush` | `watch` | Emboscada | The attack of this campaign has 2 less strength. It cannot be proclaimed again in this campaign |
| **R-CARD-12** | `scouts` | `watch` | Exploradores | Move the raid 1 or 2 days back, or 1 or 2 days forward, never under day 0 or over day 5: 2 days with only 1 left move it 1. It cannot be proclaimed again in this campaign |

- **R-CARD-13** A banner of `levy` starts with rank 1, or with 2 where R-BAN-2 gives it.

## 9. The raid

- **R-RAID-1** The raid marches in campaigns, numbered from 1. Each has days 0 to 6. It starts the game on day 0 of campaign 1, without a target.
- **R-RAID-2** The raid moves 1 day, or 2 with 5 or 6 players, at the start of every round but the first, which is when the first player starts a turn, before the check of R-WIN-5 and the roll. It also moves 1 day on every 7, before the discards and the robber. Nothing else moves it but `scouts`.† Two days are two steps, one after the other: if the first one ends a campaign, the second is day 1 of the next. Both happen before anybody wins. The second part of a paired turn starts no round.
- **R-RAID-3** On day 6 it attacks its target at once. Without a target it passes by and does nothing.
- **R-RAID-4** The strength of an attack is 6, plus 2 for each earlier attack, but at most 9.† After an `ambush` it is 2 less. A campaign without a target is no attack.
- **R-RAID-5** The defence is that of the target alone: 3 for its wall, 1 for its `watch`, and the ranks of all banners on its ground, whoever owns them. The city holds if its defence is at least the strength.
- **R-RAID-6** If the city holds, one player takes a laurel, worth 3 points.† If the wall, the `watch` and the banners of the owner would have been enough, it is the owner. If not, others saved the city, and it is the opponent with the highest sum of ranks on its ground, and among equals the first clockwise from the owner. Then all banners on its ground rise (R-BAN-6).
- **R-RAID-7** If the city does not hold, it is sacked (R-RUIN-1), its banners go home (R-BAN-6), and there is no laurel.
- **R-RAID-8** Then the campaign is over, also without a target, and the edicts change (R-EDICT-4). After campaign 9 the raid goes home for good, and R-MWIN-3 holds. Otherwise the next campaign starts on day 0. The raid names its target at that moment: the standing city with the most splendour. Among equals it is that of the player with the most public points, and then the one on the lowest corner. It never names the city it has just attacked, unless no other city stands. If no city stands, the campaign has no target.
- **R-RAID-9** The target does not change during a campaign, whatever is built.

## 10. Victory

- **R-MWIN-1** Points: those of R-WIN-1, with a ruin at 1 in place of 2, and a thriving city 1 more, a landmark in a standing city 2, a laurel 3.
- **R-MWIN-2** 13 points win.† R-WIN-2 to R-WIN-6 hold with that number.
- **R-MWIN-3** Once the raid has gone home, the points that win are 13 or the most public points that anybody has, whichever is less.† So the active player wins at once if nobody has more public points, and otherwise whoever leads wins when their turn starts (R-WIN-5).
- **R-MWIN-4** So no game lasts for ever. Every round moves the raid at least 1 day, and `scouts` take back at most 2 in a campaign: a campaign has 8 rounds at most, and all nine have 72. With 5 or 6 players it is half of that. After that, one player leads and wins on their next turn, unless somebody overtakes them, who then wins at once.

## 11. Online additions

- **O-MRAND-1** `engine_new` uses its bytes as the base game does, and then `draw` once for each open edict, in the order `works`, `fair`, `watch`. With 3 or 4 players it needs 204 bytes for that; the 416 of 5 or 6 are enough.
- **O-MRAND-2** Every `engine_apply` receives 40 new bytes. What a move draws comes in the order in which it happens.
- **O-MRAND-3** To draw an edict, list what can be drawn in the order of section 8, each as often as there are copies, and take item `draw(size)`. After an attack the order of the kinds is `works`, `fair`, `watch`.
- **O-MRAND-4** A theft lists the cards in the order wood, brick, wool, wheat, ore, tile, ale, steel and takes item `draw(hand size)`. `toll` does this for each opponent that it reaches and who has a card, clockwise from the active player.
- **O-MMOVE-1** The checks of O-MOVE-1 and their order hold for the moves of this expansion. "Nothing left" is a banner not in reserve, or a landmark that stands already. "Card not playable" is an edict that is not open, or a second one in a turn. R-EDICT-5 gives an illegal target.
- **O-MMOVE-2** Who takes a laurel, and which city is named, is never a choice: the engine works it out.
- **O-MVIEW-1** Everything of this expansion is public but the goods in a hand: quarters, landmarks, walls, ruins, banners, the raid with its campaign, day, target, strength and defence, laurels, the points that win now, the open edicts and those already proclaimed, and what holds for the rest of the turn. For each good everybody sees `none`, `one` or `two_or_more` of the supply (O-VIEW-3).
- **O-MVIEW-2** A theft by `toll` follows O-VIEW-5.
- **O-MTIME-1** There is no phase of its own, so the defaults are those of O-TIME-2, with two readings. In a discard the goods come after ore, in the order tile, ale, steel. For `move_robber` only hexes to which he can go count (R-BAN-4): the lowest desert, else the lowest hex without a building of the player, else the lowest hex.

| Phase | New moves |
|---|---|
| `Main` | `make(corner, good)`, `open_quarter(corner, quarter)`, `build_landmark(corner, quarter)`, `build_wall(corner)`, `repair(corner)`, `recruit(hex)`, `march(from, to)`, `proclaim(edict)` |

All of them close open offers, as O-TRADE-7 says.

## 12. Invariants

Checked after every move of every random game, with those of `rules.md`.

- **INV-M1** For each good, all hands plus the supply equal R-MUR-3.
- **INV-M2** Of each edict there are 3 copies: open, proclaimed or still to be drawn. One of each kind is open.
- **INV-M3** Nobody has more than 3 banners, or two on one hex. None stands with the robber.
- **INV-M4** Walls stand on standing cities, quarters and landmarks on cities or ruins. A landmark is in a city with its quarter, and no city has two.
- **INV-M5** Between moves the raid is on a day from 0 to 5 and in a campaign from 1 to 9, or it has gone home. Its target is a standing city.
- **INV-M6** Two states that differ only in the goods of others, with equal numbers of cards, give equal views (INV-5).

## 13. Measurements

Bots against bots, on 31 December 2026, with `engine/bots/arena.blood`. The table is `dist/arena LEVELS GAMES 100001 murallas`, with 400 games for 3 and 4 players and 200 for 5 and 6, all seats of one level.

| Medium bots, hard ones after the bar | 3 players | 4 | 5 | 6 |
|---|---|---|---|---|
| Turns of a game | 80 \| 77 | 87 \| 85 | 141 \| 136 | 150 \| 142 |
| The same against the base game with medium bots | 1.13 | 1.13 | 1.13 | 1.08 |
| Attacks in a game | 4.2 \| 3.7 | 4.0 \| 3.5 | 4.7 \| 4.2 | 4.4 \| 3.9 |
| Attacks that the city held | 43% \| 56% | 52% \| 64% | 41% \| 56% | 48% \| 65% |
| Attacks that somebody else decided, and took the laurel | 10% \| 14% | 14% \| 15% | 14% \| 19% | 17% \| 23% |
| Days on which nothing defends the named city | 29% \| 13% | 19% \| 8% | 25% \| 11% | 18% \| 7% |
| Walls built in a game | 1.0 \| 1.2 | 1.2 \| 1.3 | 1.1 \| 1.2 | 1.2 \| 1.4 |
| Games that only R-MWIN-3 ended | 12% \| 8% | 6% \| 2% | 10% \| 5% | 3% \| 1% |

Margins at 95%: 2 turns for 3 and 4 players and 4 for 5 and 6; 3 points for what attacks came to; 3 points for R-MWIN-3.

- **Who leaves a part alone.** One hard bot of that style among three normal ones, 2,000 games, `dist/arena xhhh 2000 110001 murallas shun=PART`. Normal play wins 25.4% ± 1.9. Without walls and banners it is 19.8% ± 1.7, without quarters 16.7%, without edicts 20.6%, without landmarks 22.1%.
- **Why a laurel is worth 3 points.** With 1 point the player without walls and banners won as often as the others: 27.0% against 25.7% (1,000 games). With 2 points it was 23.6% against 25.1% (2,000 games from seed 41001), which chance can explain. A sack that destroys the quarters took about 2 points more from that player, and is one more rule.
- **Ways to win.** Winners have points from laurels in 75 to 89% of the games, from landmarks in 62 to 81%, from thriving cities in 48 to 80%, from settlements in 49 to 65%, from the longest road in 18 to 33%. Only cities are in nearly all.
- **Edicts.** With 4 medium players each is proclaimed 0.3 to 1.1 times in a game, all together 10 times.
- **Seats.** In 1,500 games of 3 (seed 180001) the first player won 36.6% ± 2.4 and the last 30.0% ± 2.3. In the base game the first wins 33.7%. With 4 players (1,000 games) and with 5 and 6 (400 each) no difference is larger than chance.
- **Levels.** One hard among three medium wins 32.6% ± 2.1 (2,000 games from seed 170001), one medium among three easy 47.8% ± 3.1 (1,000 games from seed 120001).
- **An end.** 540 games with players who only pass, play by chance, or only defend and hold the raid up, alone and among bots, took at most 44 rounds with 3 and 4 players and 23 with 5 and 6 (R-MWIN-4: 72 and 36).

## 14. What is ours, and why

The first draft of this expansion shared the skeleton of a published one: cities that yield a second kind of card by themselves, a ladder of improvements for each kind, hidden cards that a third die hands out, companies on corners that are activated, promoted and displaced, and an army that weighs all cities against all companies. An independent reviewer called it the same game with other names, and it was thrown away on 31 December 2026. Growing cities and defending them is a genre and belongs to nobody. What we do with it is this:

| Question | Our answer | What it makes players decide |
|---|---|---|
| Where do goods come from? | A city yields what it always did. Goods are made, one in each city and turn, from two cards | Spend wood on a road or in the workshop |
| What grows? | Each city by itself, three quarters in any order, the last one dearer. A quarter serves its own city | One splendid city or several plain ones |
| What are landmarks? | Buildings that need one good of each kind. Who builds one keeps it | Trade for the goods that the own land does not give |
| Where do special actions come from? | A public board of three edicts, paid for and used at once. No hidden cards, no hands | Take the edict now, or leave it to the next player |
| When does the army come? | Rounds and sevens count days that everybody sees. There is no third die | Prepare in time, or spend on something else |
| Whom does it attack? | One city, the most splendid, named a whole campaign before | How much to shine |
| Who defends? | The city itself: its wall, its quarter and the banners on its hexes, whoever sent them | Help a rival for the laurel, or let the city fall |
| What are banners? | Companies on hexes, which keep the robber out of them. They march over land and grow only by holding a city | Guard a field or run to the siege |
| What does a sack do? | A ruin that keeps its quarters and its landmark closed until it is repaired | Repair or build elsewhere |
| How does it end? | At 13 points, or with whoever leads after nine campaigns | |

The base game keeps its setup, its development cards and both awards. Workshops, quarters, sieges of a named city, the laurel of who saves it, and the board of edicts are the core, and none of them stands for a piece of another game. The names, the numbers, the texts, the pictures, the models and the sounds were made for this one.

The review compared it with the published games of the genre, and found single ideas in many of them, as in any game: units that defend a section, a shared display of cards, a track towards an attack. The verdict: original as a whole. It is repeated before the expansion is offered.
