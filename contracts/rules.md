# Rules contract

This is the single source for the rules engine, the server, the browser, the tests and the rule audit. The game is the official CATAN base game for 3 or 4 players, 2025 edition, with nothing added to or removed from its rules. Section 17 extends it to 5 and 6 players. The wording here is our own.

- Every behaviour has a stable ID, such as `R-PROD-3`. Tests cite IDs. An ID is never reused.
- `R-` rules are the official game. `O-` rules (section 13) are additions needed to play online; none of them changes an `R-` rule. Where playing online allows less than a table does, the appendix says so (A-23, A-26, A-27, A-29).
- Text in square brackets is the source. `A-n` points to the appendix: the sources are silent, unclear or in conflict there, and the rule states the reading we chose.
- "Silent" means that no source listed below answers the question.

## 1. Sources

All were downloaded on 2026-12-27. They are not in this repository.

| Code | Document | URL | SHA-256 |
|---|---|---|---|
| EN25 | *CATAN – The Game* rulebook, 6th edition, © 2025, 12 pages. The current rules | https://www.catan.com/sites/default/files/2025-03/CN3081%20CATAN%E2%80%93The%20Game%20Rulebook%20secure%20%281%29.pdf | `0d81a40c1d4eb5eb438a62f80d71cdaab5f00404722c3cfa0b106d79b635ebc6` |
| FAQ | Official base game FAQ. Numbers are those printed beside each question on that date | https://www.catan.com/faq/basegame (redirects to `/faq/catan`) | `3e9af6397978dd6d9fa58bc42357ec058311f3bd125d4d05e2b68e1338a172b6` (HTML as received) |
| EN20 | *Game Rules & Almanac*, 5th edition, © 2020, 16 pages. The last official almanac | https://www.catan.com/sites/default/files/2021-06/catan_base_rules_2020_200707.pdf | `3fed941bf202314ed462d4d0cdfb0384c97fe04166b48a7186833b3f6f4ac024` |
| ES15M | Devir, Spanish manual, January 2015, 20 pages. Linked from the current product page, https://devir.es/catan-el-juego | https://devirinvestments.s3.eu-west-1.amazonaws.com/media/8436017220100-Rules-ES-1.pdf | `b7182739e6d7f61d438834aa4f9e2ce665fea8c2f3e3bd990ce40609dfc7d5d7` |
| ES15R | Devir, Spanish rules, January 2015, 4 pages. Same product page | https://devirinvestments.s3.eu-west-1.amazonaws.com/media/8436017220100-Rules-ES-2.pdf | `32e165e25f8f4c05a9850f25b8250d42183e11db1455acc197842f1bd9c408b0` |
| ES21 | Devir, Spanish rules of the 3D edition, © 2021, 6 PDF pages | https://devirinvestments.s3.eu-west-1.amazonaws.com/media/8436589623866-Rules-ES-1.pdf | `af9bddfe096701ea8ae7429a69ea7f6a0bbeeab4184dd2d6e8486fa5ce357961` |
| EN25X | 5-6 player extension rulebook, © 2025, 4 pages. Used for section 17 only | https://www.catan.com/sites/default/files/2025-03/CN3082%20CATAN%20%E2%80%93%205-6%20Rulebook%202025%20reduced.pdf | `7b7285e178689585ca39c2c72f78ce20a78c02608c40dd3be2cd9f97c8d95ea1` |

**Precedence.** EN25 decides. Where EN25 says nothing, the FAQ decides, then EN20. Spanish documents decide only the words shown to players (A-1). Page numbers are the printed ones; for ES21 they are PDF pages.

## 2. Terms

| Code | EN25 name | Spanish for players | Spanish source |
|---|---|---|---|
| `resource` | resource | materia prima, plural materias primas | ES15M p13 |
| `wood` | wood | madera | ES15M p13 |
| `brick` | brick | arcilla | ES15M p13 |
| `wool` | wool | lana | ES15M p13 |
| `wheat` | wheat | cereales | ES15R p3 |
| `ore` | ore | mineral, plural minerales | ES15M p13, ES15R p4 |
| `forest` | forest | bosque | ES15M p13 |
| `hills` | hills | cerro | ES15M p13 |
| `pasture` | pasture | pasto | ES15M p13 |
| `fields` | fields | sembrado | ES15M p13 |
| `mountains` | mountains | montaña | ES15M p13 |
| `desert` | desert | desierto | ES15M p13 |
| `road` | road | carretera | ES15M p15 |
| `settlement` | settlement | poblado | ES15M p19 |
| `city` | city | ciudad | ES15M p15 |
| `robber` | robber | ladrón | ES15M p19 |
| `development` | development card | carta de desarrollo | ES15M p15 |
| `knight` | Knight | Caballero | ES15M p13 |
| `road_building` | Road Building | Carreteras | ES15M p13 |
| `year_of_plenty` | Invention | Invento | ES15M p13 |
| `monopoly` | Monopoly | Monopolio | ES15M p13 |
| `victory_point` | Victory Point | Punto de victoria | ES15M p13, ES21 PDF p6 |
| `longest_road` | Longest Route | Mayor ruta comercial | ES15M p13, ES21 PDF p3 |
| `largest_army` | Largest Army | Mayor ejército | ES15M p13, ES21 PDF p3 |
| `port` | port | puerto | ES15M p20 |
| `supply` | supply | reserva (also "banco") | ES15M p16, ES15R p2 |
| `disc` | number disc | ficha numerada | ES15M p13 |
| `hex` | hex | hexágono de terreno | ES15M p13 |
| `corner` | intersection | encrucijada | ES15M p18 |
| `edge` | edge | camino | ES15M p14 |
| distance rule | Distance Rule | regla de la distancia | ES15R p3 |
| player trade | trade with other players | comercio interior | ES15M p16 |
| supply trade | port or general trade with the supply | comercio marítimo | ES15M p16 |
| setup | rounds 1 and 2 | fase de fundación | ES15M p18 |

Resource codes are the EN25 names. EN20 used "lumber" and "grain". `year_of_plenty` and `longest_road` keep the EN20 names in code; they are the cards EN25 calls Invention and Longest Route (A-2). The **active player** is the player whose turn it is. An **opponent** is any other player. A **building** is a settlement or a city.

## 3. Components and board geometry

- **R-COMP-1** A game has 3 or 4 players. [EN25 p3 (pieces in four colours) and p5 (3-player game)]
- **R-COMP-2** There are 19 hexes: 4 forest, 4 pasture, 4 fields, 3 hills, 3 mountains and 1 desert. [EN25 p3; A-3]
- **R-COMP-3** Forest produces wood, hills brick, pasture wool, fields wheat and mountains ore. The desert produces nothing. [EN25 p6]
- **R-COMP-4** There are 18 discs: one each of 2 and 12, two each of 3, 4, 5, 6, 8, 9, 10 and 11. There is no 7. [EN25 p3, EN20 p10]
- **R-COMP-5** The supply starts with 19 cards of each resource. [EN25 p3; A-28]
- **R-COMP-6** The development deck has 25 cards: 14 `knight`, 5 `victory_point`, 2 `road_building`, 2 `year_of_plenty` and 2 `monopoly`. [EN25 p3]
- **R-COMP-7** Each player has 15 roads, 5 settlements and 4 cities. [EN25 p3]
- **R-COMP-8** There are 9 ports: four 3:1 ports and one 2:1 port for each resource. [EN25 pp3-5, illustrations]
- **R-COMP-9** Every hex corner is a valid building site and every hex edge a valid road site, including those on the coast. [EN20 pp6, 8, 10; FAQ 49]

**Numbering.** The IDs below are ours; the positions are those in the EN25 illustrations. Hexes stand on a point, in rows of 3, 4, 5, 4 and 3. Hexes are numbered 0 to 18 by row from the top, left to right. The 54 corners are numbered 0 to 53 by height from the top, then left to right. An edge is a pair of corners `a-b` with `a < b`; the 72 edges are numbered 0 to 71 in ascending order of `(a, b)`.

Corners of each hex, clockwise from its top corner:

| Hex | Corners | Hex | Corners |
|---|---|---|---|
| 0 | 0 4 8 12 7 3 | 10 | 19 25 31 36 30 24 |
| 1 | 1 5 9 13 8 4 | 11 | 20 26 32 37 31 25 |
| 2 | 2 6 10 14 9 5 | 12 | 28 34 39 43 38 33 |
| 3 | 7 12 17 22 16 11 | 13 | 29 35 40 44 39 34 |
| 4 | 8 13 18 23 17 12 | 14 | 30 36 41 45 40 35 |
| 5 | 9 14 19 24 18 13 | 15 | 31 37 42 46 41 36 |
| 6 | 10 15 20 25 19 14 | 16 | 39 44 48 51 47 43 |
| 7 | 16 22 28 33 27 21 | 17 | 40 45 49 52 48 44 |
| 8 | 17 23 29 34 28 22 | 18 | 41 46 50 53 49 45 |
| 9 | 18 24 30 35 29 23 | | |

The coast, clockwise, starting where two frame pieces meet: `3 0 4 1 5 2 6 10 15 20 26 32 37 42 46 50 53 49 52 48 51 47 43 38 33 27 21 16 11 7`, then back to 3. Call these positions 0 to 29.

## 4. Fixed setup

- **R-FIX-1** The rules config chooses `fixed` or `variable`. The official advice is `fixed` for a first game. [EN25 pp4, 11]
- **R-FIX-2** Hexes and discs are exactly these. [EN25 pp4-5, illustration; A-4]

| Hexes | Terrain and disc, left to right |
|---|---|
| 0 to 2 | desert; fields 8; pasture 11 |
| 3 to 6 | hills 6; pasture 3; forest 4; mountains 9 |
| 7 to 11 | forest 10; fields 5; hills 12; forest 11; pasture 5 |
| 12 to 15 | fields 2; hills 9; mountains 4; forest 8 |
| 16 to 18 | mountains 6; fields 3; pasture 10 |

- **R-FIX-3** The ports are on these edges: 3:1 on `0-3`, `10-15`, `26-32` and `47-51`; wool on `1-5`; brick on `42-46`; wood on `49-52`; wheat on `33-38`; ore on `11-16`. [EN25 pp4-5, illustration]
- **R-FIX-4** The robber starts on the desert, hex 0. [EN25 p5]
- **R-FIX-5** Each colour starts with these pieces already on the board. The "second settlement" is the one EN25 outlines in black. [EN25 pp4-5, illustration]

| Colour | First settlement, road | Second settlement, road | Starting resources |
|---|---|---|---|
| blue | 31, `31-36` | 40, `40-44` | brick, ore, wheat |
| red | 39, `39-43` | 9, `9-13` | wheat, wool, wood |
| orange | 19, `14-19` | 17, `17-22` | brick, wool, wheat |
| white | 41, `41-45` | 29, `29-34` | wheat, brick, brick |

- **R-FIX-6** With 3 players white is not used, and its pieces are not placed. [EN25 p5; A-5]
- **R-FIX-7** Each player takes from the supply one card for each hex that touches their second settlement, as listed in R-FIX-5. [EN25 p5]
- **R-FIX-8** The first player is then chosen by R-FIRST-1 and takes the first turn. There are no placement rounds. [EN25 pp5-6]

## 5. Variable setup

- **R-VAR-1** The six frame pieces are shuffled and joined in that order around the board. All 720 orders are equally likely. [EN25 p11; A-6]
- **R-VAR-2** The coast has six slots. Slot `s` (0 to 5) is the five coast edges from position `5s` to position `5s + 5`, taken modulo 30. Each frame piece fills one slot. Its ports lie at a fixed offset, where offset 0 is the slot's first edge going clockwise: [EN25 p3 (pieces) and pp4-5 (assembled)]

| Piece | Joint numbers printed on it | Ports |
|---|---|---|
| F0 | 6 and 1 | offset 0: 3:1; offset 3: wool |
| F1 | 1 and 2 | offset 2: 3:1 |
| F2 | 2 and 3 | offset 0: 3:1; offset 3: brick |
| F3 | 3 and 4 | offset 2: wood |
| F4 | 4 and 5 | offset 0: 3:1; offset 3: wheat |
| F5 | 5 and 6 | offset 2: ore |

  Piece `Fs` in slot `s` for all six gives the ports of R-FIX-3.
- **R-VAR-3** The 19 hexes are placed at random. Every arrangement is equally likely and none is rejected. [EN25 p11]
- **R-VAR-4** Discs are laid in letter order. The number on the back of each letter is: [EN25 p11, illustrations; EN20 p13, Illustration Q]

| A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 2 | 6 | 3 | 8 | 10 | 9 | 12 | 11 | 4 | 8 | 10 | 9 | 4 | 5 | 6 | 3 | 11 |

- **R-VAR-5** Laying starts on any one of the six corner hexes, goes counterclockwise around the outer ring, continues counterclockwise around the inner ring, and ends on the centre. The hex order for each start is: [EN25 p11; A-7]

| Start | Hex order |
|---|---|
| 2 | 2 1 0 3 7 12 16 17 18 15 11 6, 5 4 8 13 14 10, 9 |
| 0 | 0 3 7 12 16 17 18 15 11 6 2 1, 4 8 13 14 10 5, 9 |
| 7 | 7 12 16 17 18 15 11 6 2 1 0 3, 8 13 14 10 5 4, 9 |
| 16 | 16 17 18 15 11 6 2 1 0 3 7 12, 13 14 10 5 4 8, 9 |
| 18 | 18 15 11 6 2 1 0 3 7 12 16 17, 14 10 5 4 8 13, 9 |
| 11 | 11 6 2 1 0 3 7 12 16 17 18 15, 10 5 4 8 13 14, 9 |

- **R-VAR-6** The desert gets no disc and uses up no letter: the next letter goes on the next hex in the order. [EN25 p11]
- **R-VAR-7** The numbers that result are final. Nothing is swapped, even if two red numbers (6 and 8) touch. [EN25 p11; A-8]
- **R-VAR-8** The robber starts on the desert. [EN25 p11]
- **R-VAR-9** The first player is chosen by R-FIRST-1. The first settlements are then placed by section 6. [EN25 p12]

## 6. First player and placement rounds

- **R-FIRST-1** Each player rolls two dice. The highest total is the first player. [EN25 pp5, 12]
- **R-FIRST-2** If the highest total is shared, only the players who share it roll again, and this repeats until one is highest. [Silent; A-9]
- **R-FIRST-3** Play passes clockwise, to the player on the left. [EN25 p6]
- **R-SET-1** Round 1: starting with the first player and going clockwise, each player places one settlement and then one road. [EN25 p12]
- **R-SET-2** Round 2: starting with the last player of round 1 and going in reverse order, each player places one settlement and then one road. The last player of round 1 therefore places twice in a row, and the first player places last. [EN25 p12]
- **R-SET-3** Each of these settlements goes on any empty corner that obeys the distance rule (R-BLD-6). It needs no road, and may be on the coast or at a port. The second need not be near the first. [EN25 p12, EN20 p12, FAQ 47]
- **R-SET-4** Each road goes on an empty edge that touches the settlement just placed, not the player's other one. [EN25 p12, EN20 p12]
- **R-SET-5** These pieces cost nothing and come from the player's own 15 roads and 5 settlements. [EN25 p12, EN20 p12]
- **R-SET-6** On placing the second settlement, the player takes from the supply one card for each hex that touches it. The desert gives none. The first settlement gives nothing. [EN25 p12, EN20 p12; A-10]
- **R-SET-7** After round 2 the first player takes the first turn. [EN20 p12, EN25 p6]

## 7. Turn

- **R-TURN-1** A turn is the production phase and then the action phase. [EN25 p6]
- **R-TURN-2** In the production phase the active player may first play one development card, and then must roll both dice. [EN25 p6, EN20 pp4, 10]
- **R-TURN-3** Nobody trades or builds before the roll and its results are complete. [EN25 pp6-7, EN20 pp7, 14; FAQ 54]
- **R-TURN-4** In the action phase the active player may trade, build, buy development cards and play a development card (if they have not yet played one this turn), in any order and as often as they can pay. They may build and then trade, and trade again after that. [EN25 pp3, 7; A-11]
- **R-TURN-5** The active player may do none of these. The turn ends when they say so, and only in the action phase. [EN25 p6]
- **R-TURN-6** Only the active player builds, buys, plays development cards or trades with the supply. [EN25 p7, EN20 p14, FAQ 13]

## 8. Production

- **R-PROD-1** The total of the two dice is the number for this turn. If it is 7, section 9 applies and nothing is produced. [EN25 p6]
- **R-PROD-2** Otherwise every hex whose disc shows the total produces, except the hex with the robber. [EN25 p6]
- **R-PROD-3** For each producing hex, each player receives one card of its resource for each of their settlements on it and two for each of their cities on it. This applies to all players, not only the active one. [EN25 p6, EN20 p5]
- **R-PROD-4** For each resource, add up what all players are due this roll, across every producing hex. If the supply has enough, everyone is paid in full. [EN25 p6, EN20 p10]
- **R-PROD-5** If the supply does not have enough of a resource and two or more players are due it, nobody receives any of that resource this roll. [EN25 p6, FAQ 34]
- **R-PROD-6** If the supply does not have enough and exactly one player is due it, that player takes all that is left. The rest is lost and is not owed later. [EN25 p6, EN20 p10, FAQ 33]
- **R-PROD-7** Each resource is settled on its own. A shortage of one does not affect the others. [EN20 p10]
- **R-PROD-8** A player cannot refuse production. [FAQ 30]

## 9. Seven and the robber

- **R-SEVEN-1** On a 7, first every player with more than 7 resource cards, the active player included, discards half of them, rounded down, choosing which. A player with 7 or fewer discards nothing. [EN25 p6]
- **R-SEVEN-2** Development cards do not count towards the 7. [EN25 p9]
- **R-SEVEN-3** Discards go back to the supply. Each player discards once, even if they still hold more than 7. [EN25 p6, FAQ 56]
- **R-SEVEN-4** All discards are complete before the robber moves. Players may discard in any order; the result is the same. [EN25 p6; A-12]
- **R-SEVEN-5** After the robber is resolved, the active player continues with the action phase. [FAQ 58, EN20 p11]
- **R-ROB-1** The robber moves only on a 7 or when a Knight is played. The active player moves it. [EN20 p11, EN25 pp6, 9]
- **R-ROB-2** It must move to a different hex. Any of the other 18 is allowed, the desert included. [EN25 p6; FAQ 55, 59]
- **R-ROB-3** The active player then steals one resource card from one opponent who has a building on the new hex. [EN25 p6]
- **R-ROB-4** If two or more opponents have a building there, the active player chooses one of them. Opponents with no cards can be chosen. [EN25 p6; FAQ 63; A-13]
- **R-ROB-5** If the chosen or only opponent has no resource cards, nothing is stolen and play continues. [EN20 p8, FAQ 63]
- **R-ROB-6** If no opponent has a building there, there is no theft. The active player never steals from themselves. [EN20 pp5, 11]
- **R-ROB-7** Theft is mandatory. The card is drawn at random, each card in the victim's hand being equally likely. The victim does not choose it. Development cards cannot be stolen. [EN25 pp6, 9; FAQ 62; A-13]
- **R-ROB-8** Stealing also applies when the robber moves to the desert. [FAQ 57]
- **R-ROB-9** The robber blocks only the production of its hex. It does not block building, ports or trade. [FAQ 41, 42, 66]
- **R-ROB-10** A Knight does not make anybody discard. [FAQ 2]

## 10. Trade

- **R-TRADE-1** Every trade involves the active player, in the action phase of their turn. Opponents never trade with each other or with the supply. [EN25 p7, EN20 p14]
- **R-TRADE-2** In a player trade, the active player and one opponent exchange resource cards on terms both accept. Each side gives at least one card, of one or more resources, in any quantity they hold. [EN25 p7, EN20 p7]
- **R-TRADE-3** Either side may propose. Opponents may answer with a counteroffer or make a proposal of their own. The active player may also ask for a resource, or offer one, and leave the other side open. What players announce need not be true: they may offer cards they do not have. Only the exchange itself needs the cards. [EN25 p7, FAQ 11; A-26]
- **R-TRADE-4** Gifts are not allowed, and neither are services, promises or credit. [EN25 p7; FAQ 68, 72]
- **R-TRADE-5** The same resource cannot be on both sides of a trade. [EN25 p7, EN20 p14; A-14]
- **R-TRADE-6** Development cards are never traded or given. [EN25 p9]
- **R-TRADE-7** The terms of a trade are open to all players. [FAQ 69]
- **R-TRADE-8** Supply trade: the active player returns 4 cards of one resource and takes 1 card of a different one. This is always available, also to a player with a port: the rates of R-TRADE-9 and R-TRADE-10 are options, and the player chooses among those they have. [EN25 p7, EN20 p4]
- **R-TRADE-9** With a building on a 3:1 port, the player may trade 3 cards of any one resource for 1 of a different one. [EN25 p7]
- **R-TRADE-10** With a building on a 2:1 port, the player may trade 2 cards of the resource shown on it for 1 of a different one. That port gives no better rate for other resources. [EN25 p7, EN20 p9]
- **R-TRADE-11** A port belongs to the two corners of its edge. A building of the player on either gives its rate from the moment it is built, in the same turn too. An opponent's port gives nothing. [EN25 p7; EN20 pp6, 8; FAQ 70, 71; A-11]
- **R-TRADE-12** The supply must hold the card taken. If it has none of that resource, the trade cannot be made. [EN25 p7: the card comes from the supply; A-15]
- **R-TRADE-13** There is no limit on the number of trades in a turn. [EN25 p7, EN20 p7]

## 11. Building

- **R-BLD-1** Costs, paid from the hand to the supply: [EN25 pp3, 8-9, illustrations; EN20 pp4-5]

| Item | Cost |
|---|---|
| road | 1 wood, 1 brick |
| settlement | 1 wood, 1 brick, 1 wool, 1 wheat |
| city | 2 wheat, 3 ore |
| development card | 1 wool, 1 wheat, 1 ore |

- **R-BLD-2** A player builds only with pieces they have left. With none left of a kind, that item cannot be built. [EN25 pp8-9, EN20 p4]
- **R-BLD-3** A road goes on an empty edge. Each edge holds one road. [EN25 p8, EN20 p10]
- **R-BLD-4** At least one end of the new road's edge must be (a) a corner with the player's own building, or (b) a corner with no opponent's building that touches another of the player's roads. A player therefore cannot build on past an opponent's building. [EN25 p8; ES15R p3; FAQ 40]
- **R-BLD-5** A settlement goes on an empty corner that touches at least one of the player's own roads. Outside setup there is no exception. [EN25 p8, FAQ 51]
- **R-BLD-6** Distance rule: none of the corners one edge away from a new settlement may have a building, whoever owns it. [EN25 p8, EN20 p7]
- **R-BLD-7** A city replaces one of the player's own settlements on the board. It cannot be built on an empty corner. The settlement piece returns to the player and can be built again. [EN25 p9; FAQ 45, 53]
- **R-BLD-8** A settlement built this turn can become a city in the same turn if both costs are paid. [EN25 p7: any order and as often as paid for]
- **R-BLD-9** Pieces on the board are never moved or removed, except a settlement that becomes a city. [EN20 p6, FAQ 50]
- **R-BLD-10** There is no limit on what is built in a turn apart from cost, pieces and place. [EN25 p7, FAQ 37]

## 12. Development cards, awards and victory

### Development cards

- **R-DEV-1** Buying takes the top card of the deck. With an empty deck, buying is not possible. Any number can be bought in a turn. [EN25 p9, FAQ 3]
- **R-DEV-2** Cards stay hidden until played. Played cards never return to the deck. Knights stay face up in front of their owner; `road_building`, `year_of_plenty` and `monopoly` leave the game. [EN25 p9, FAQ 6]
- **R-DEV-3** The active player may play at most one development card per turn, before the roll or at any time in the action phase. The limit covers the whole turn. [EN25 p9, FAQ 5]
- **R-DEV-4** A card cannot be played on the turn it was bought. An older card of the same kind can. [EN25 p9]
- **R-DEV-5** A card is not played between a 7 and the end of the robber's move, or in the middle of another card. [EN25 pp6, 9; A-16]
- **R-DEV-6** `victory_point` cards are exempt from R-DEV-3 and R-DEV-4. They are worth 1 point each from the moment they are bought. They stay hidden until they give their owner the win or the game ends with another winner (R-WIN-6). [EN25 p9, EN20 p14, FAQ 14]
- **R-DEV-7** `knight`: the player moves the robber and steals, as in R-ROB-2 to R-ROB-8. [EN25 p9]
- **R-DEV-8** `road_building`: the player builds 2 roads at no cost, one after the other, following R-BLD-2 to R-BLD-4. The second may extend the first. [EN25 p9, EN20 p10]
- **R-DEV-9** If only one road can be built, for lack of pieces or of legal edges, the player builds one. If none can be built, the card has no effect. A road that can be built must be built. The card is spent in every case. [Silent on short cases; A-17]
- **R-DEV-10** `year_of_plenty`: the player takes any 2 resource cards from the supply, the same or different, and can use them this turn. [EN25 p9, EN20 p10]
- **R-DEV-11** The cards must be in the supply. If it holds one card in total, the player takes that one. If it holds none, the card has no effect and is spent. [Silent; A-17]
- **R-DEV-12** `monopoly`: the player names one resource, and every opponent gives them all their cards of it. If nobody has any, the card is still spent. [EN25 p9, EN20 p10]

### Longest road

- **R-LONG-1** A player's route length is the largest number of their roads in one continuous line that uses no road twice. Branches do not add up. [EN25 p8, EN20 p9, FAQ 29]
- **R-LONG-2** The line may close a loop, and may pass again through a corner it has already touched. Six roads around one hex count as 6, and a tail that leaves that ring adds its own roads. [EN25 p10, example; FAQ 22; A-18]
- **R-LONG-3** The line cannot pass through a corner with an opponent's building. It may start or end there. The player's own buildings do not interrupt it. [EN25 p8; FAQ 23, 29]
- **R-LONG-4** The first player with a route of 5 or more takes `longest_road`, worth 2 points. A player whose route becomes strictly longer than the holder's takes it at once. Equal length does not take it. [EN25 p8, FAQ 27]
- **R-LONG-5** After every road and every settlement, let `L` be the greatest route length of any player and apply the first line that fits: [EN25 p8, EN20 p9, FAQ 28; A-19]
  1. `L` is less than 5: nobody holds it.
  2. The holder's length is `L`: the holder keeps it, even in a tie.
  3. Exactly one player has `L`: that player takes it.
  4. Two or more players have `L`, and the holder is not one of them: nobody holds it.
- **R-LONG-6** While nobody holds it, it waits until a single player has the longest route of at least 5. Line 3 above then gives it to them. [EN25 p8]

### Largest army

- **R-ARMY-1** The first player with 3 played Knights takes `largest_army`, worth 2 points. Unplayed Knights do not count. [EN25 p9, FAQ 21]
- **R-ARMY-2** A player with strictly more played Knights than the holder takes it at once. Equal numbers leave it with the holder. [EN25 p9]
- **R-ARMY-3** A Knight counts, and the award changes hands, as soon as the card is played, before the robber moves. [EN25 p9: the count is of cards in play, and the change is immediate; A-20]

### Victory

- **R-WIN-1** Points: settlement 1, city 2, `longest_road` 2, `largest_army` 2, each `victory_point` card 1. Roads give none. [EN25 pp2, 8-9]
- **R-WIN-2** The game ends at once when the active player has 10 or more points, hidden `victory_point` cards included. That player wins. [EN25 pp2, 10; A-25]
- **R-WIN-3** This holds at any moment of the turn: before the roll, in the middle of a card's effect, or on buying a `victory_point` card. Anything still to be resolved is dropped. [EN25 p10, FAQ 75; A-20]
- **R-WIN-4** The player does not need to notice or announce it. [FAQ 77; A-21]
- **R-WIN-5** A player who reaches 10 points in another player's turn has not won. If they still have 10 when their own turn starts, they win then, without rolling. If the active player reaches 10 first, the active player wins. [EN20 pp5, 7; FAQ 75]
- **R-WIN-6** At the end, all players show their `victory_point` cards. [EN20 pp5, 7, 14; A-30]

### What players may know

- **R-INFO-1** Resource cards in hand are hidden, and a player may not show them. Their number is public. [EN25 p5; EN20 p8; FAQ 31, 32, 61]
- **R-INFO-2** Unplayed development cards are hidden, and so is the order of the deck. How many cards each player holds, and how many are left in the deck, are visible. [EN25 p9; silent on the numbers; A-22]
- **R-INFO-3** The board, pieces, dice, played cards, awards and completed trades are public. [EN25 pp6-9, FAQ 69]
- **R-INFO-4** The size of a supply stack is not announced during play. It may be counted right after a production roll if it is in doubt. Online the server settles that doubt itself: everybody always sees whether a stack has none, one, or two or more cards, and a larger number is told only when the supply really falls short (O-VIEW-3). This is an online limit, listed in A-23. [FAQ 36; A-23]
- **R-INFO-5** A stolen card is known only to the thief and the victim. That a theft happened, and between whom, is public. [EN25 p6; EN20 p5; A-24]

## 13. Online additions

These rules make the game playable on a server. None changes an `R-` rule. The limits they put on what a table allows are in A-23, A-26, A-27 and A-29.

### Seats and randomness

- **O-SEAT-1** (Colours with 5 and 6 players: R-BIG-7.) Seats are numbered from 0. Clockwise means the next higher seat, then back to 0. The server decides who sits where. Each player chooses their colour in the room, among those no other player has; white cannot be chosen for a `fixed` game with 3 players (R-FIX-6). If the game becomes a `fixed` game with 3 players after someone chose white, that choice is cleared and they may choose again. When the game starts, the server gives a free colour only to those who have none (A-5).
- **O-RAND-1** `entropy` is a string of secret random bytes from the server. `draw(n)` takes its next 4 unused bytes as a big-endian unsigned integer and returns the remainder modulo `n`. This differs from an even chance by less than 1 in 100 million.
- **O-RAND-2** `shuffle(list)` is: for `i` from the last index down to 1, let `j = draw(i + 1)`, then swap items `i` and `j`.
- **O-RAND-3** `engine_new` receives 192 bytes. In `variable` it uses them in this order: shuffle `[F0..F5]` (item `s` goes in slot `s`); shuffle `[forest ×4, hills ×3, pasture ×4, fields ×4, mountains ×3, desert]` (item `h` goes on hex `h`); pick the start as item `draw(6)` of `[2, 0, 7, 16, 18, 11]`; shuffle the deck. In `fixed` it only shuffles the deck.
- **O-RAND-4** The deck before shuffling is `[knight ×14, victory_point ×5, road_building ×2, year_of_plenty ×2, monopoly ×2]`. After it, item 0 is the top card.
- **O-RAND-5** Every `engine_apply` receives 8 new bytes. A roll of two dice is `draw(6) + 1` for each. A theft lists the victim's cards in the order wood, brick, wool, wheat, ore and takes item `draw(hand size)`; an empty hand uses no draw. Other moves ignore the bytes.
- **O-RAND-6** Too few bytes is an error, and the state does not change. Extra bytes are ignored. State, views and events never contain entropy.

### Moves

- **O-MOVE-1** A move is accepted only if it is legal for that seat in the current phase. A rejected move changes nothing, produces no event and returns a typed error to its sender alone. The first failed check gives the error, in this order:
  1. The game is finished.
  2. Wrong phase. A move whose type does not exist counts as malformed (check 4) in every phase.
  3. The seat may not act.
  4. Malformed move. This includes a supply trade with a rate other than 4, 3 or 2 or with the same resource on both sides, and player trade terms that break O-TRADE-4. Only `offer_trade` may leave one side empty (O-TRADE-9); in `accept_trade`, `decline_trade`, `propose_trade` and `confirm_trade` an empty side is malformed.
  5. Nothing left to build or buy: no piece of that kind (R-BLD-2), or an empty deck (R-DEV-1). This check applies only to `build_road`, `build_settlement`, `build_city` and `buy_development`.
  6. Card not playable now: the seat does not hold that development card, holds only copies bought this turn (R-DEV-4), or has already played one this turn (R-DEV-3). `play_road_building` needs no piece or legal edge (R-DEV-9).
  7. Illegal place or target. This includes a supply rate the player is not entitled to, an answer or proposal for a turn that is not the current one, an answer when no offer is open, when an open request is open or when the terms differ from the open offer, withdrawing what is not open, repeating the answer the seat already has open, and a confirmation that does not match open terms (O-TRADE-5).
  8. Not enough cards in the sender's hand. This check does not apply to `offer_trade` (O-TRADE-4).
  9. Not enough cards in the supply.
- **O-MOVE-2** Whether a move is legal, and which error it gives, depends only on what that seat can see.
- **O-MOVE-3** `engine_legal` lists every legal move, except those whose number would be too large. For these it returns the limits instead:
  - `discard`: the exact size of the discard and the cards the seat holds.
  - `offer_trade`: 0 to 19 cards of each resource on each side, whatever the seat holds, with terms that obey O-TRADE-4 and O-TRADE-9.
  - `propose_trade`: on the giving side, the cards the seat holds; on the other, 0 to 19 of each resource; with terms that obey O-TRADE-4.
- **O-MOVE-4** The engine makes one choice for the player: with one opponent on the robber's new hex, `move_robber` also performs the theft. With two or more, the phase `Steal` asks. Every other choice is sent as a move even when only one is possible, such as the only legal edge in `RoadBuilding` or a discard of a single resource.
- **O-MOVE-5** Each player who owes a discard sends it once, in any order. It takes effect at once and cannot be changed.
- **O-MOVE-6** `trade_supply(give, rate, get)` returns `rate` cards of the resource `give` and takes one card of `get`. The rate may be any the player is entitled to for `give`: always 4, also 3 by R-TRADE-9 and 2 by R-TRADE-10. The engine never changes it. The screen may preselect the best. Trading more is several moves.

### Player trades

- **O-TRADE-1** In `Main` the active player can have one open offer, `offer_trade(give, get)`, addressed to all opponents. A new one replaces it. Replacing or cancelling it clears the acceptances and declines it had; open proposals stay.
- **O-TRADE-2** Each opponent can accept or decline the open offer, and change their answer while it is open. `accept_trade(turn, give, get)` and `decline_trade(turn, give, get)` carry the number of the turn they were sent for and repeat the offer's terms exactly as the active player wrote them. They are rejected if the turn is not the current one or the terms differ from the open offer. A late answer therefore never counts for other terms or for another player's turn. If the active player opens the same terms again in the same turn, a late answer counts, because the opponent agreed to exactly that trade. An open request (O-TRADE-9) takes neither answer.
- **O-TRADE-3** Each opponent can also have one open proposal, `propose_trade(turn, give, get)`, whether or not the active player has made an offer. It is rejected if `turn` is not the current turn, so a late proposal never reaches another active player. It serves as counteroffer or as own proposal. A new one replaces it. Making one withdraws that opponent's acceptance; accepting the offer withdraws their proposal. Opponents may withdraw their proposal, and the active player their offer, at any time.
- **O-TRADE-4** The terms of an offer or proposal have 0 to 19 cards of each resource on each side and obey R-TRADE-2, R-TRADE-4 and R-TRADE-5, except as O-TRADE-9 allows. A proposal or acceptance is legal only if its author holds the cards they would give, because the active player's confirmation executes it with no further word from them. An offer is legal whatever the active player holds: they may bluff (R-TRADE-3), and nothing happens without their own confirmation.
- **O-TRADE-5** Nothing is exchanged until the active player sends `confirm_trade(seat, give, get)`. It must repeat exactly the terms that opponent has open: the offer they accepted, or their proposal seen from the active player's side. These terms always have cards on both sides, so every completed trade obeys R-TRADE-2. Both exchanges then happen as one.
- **O-TRADE-6** `confirm_trade` is rejected if the active player cannot pay, whether the terms come from their own offer or from a proposal. Nothing changes, everything open stays open, and only the active player sees the error. The opponent can always pay: they held the cards when they accepted or proposed, and O-TRADE-7 closes everything before their hand can change.
- **O-TRADE-7** All offers, answers and proposals close when a trade is confirmed, when any other move of the active player except `offer_trade` and `cancel_offer` is accepted, when the turn ends and when the game ends. They can be made again.
- **O-TRADE-8** The active player never has to wait for answers.
- **O-TRADE-9** `offer_trade` may leave exactly one side empty, to ask for cards or offer them without naming a price. This is an **open request**. It cannot be accepted or declined, only answered with `propose_trade`, whose terms need both sides. It is replaced, cancelled and closed like any other offer.
- **O-TRADE-10** No view or event says whether an open offer can be paid. The active player knows it from their own hand and from the confirmations that `engine_legal` lists for them, and that list is never sent to another seat. The others get no sign of it beyond what public information, such as hand sizes, already lets them work out.

### Talk

- **O-TALK-1** At a table players may talk, bargain and make alliances at any time (FAQ 19, 54). Online players have preset phrases and emotes, a chat of short texts and the trade moves above, with no voice (A-27). Phrases, emotes and the chat are not moves: they change nothing in the game and bind nobody.

### Views

- **O-VIEW-1** Each seat sees its own resource cards, its own development cards with those bought this turn marked, its own total points, and everything public.
- **O-VIEW-2** Everyone, spectators included, sees: R-INFO-3; the number of resource cards and of unplayed development cards of each player; the number of cards left in the deck; played Knights; route lengths; points without hidden cards; phase, turn, first player and who must act; open offers, answers and proposals, as sent (O-TRADE-10).
- **O-VIEW-3** For each supply stack everyone sees `none`, `one` or `two_or_more`, which is all that the legality of any move needs. When R-PROD-5 or R-PROD-6 applies, the production event also gives the exact number of cards the supply had (R-INFO-4).
- **O-VIEW-4** Public events say who received which cards from production, setup, supply trades, player trades, `year_of_plenty` and `monopoly`, and which cards each player discarded (A-12). In `fixed`, the starting cards (R-FIX-7) are told once the first player is known, one event for each seat in ascending order, before the first turn starts.
- **O-VIEW-5** A theft event names thief and victim for everyone and says whether a card was taken. Only those two see which card.
- **O-VIEW-6** A purchase event names the buyer for everyone. Only the buyer sees the card.
- **O-VIEW-7** In `Finished` every view also shows each player's `victory_point` cards and final total. Other hidden cards and the deck stay hidden.

### Timers, bots and absent players

- **O-TIME-1** The engine has no clock. When a player's time runs out, the server sends the default move for that seat through `engine_apply`, like any other move. `engine_legal` marks the default. It uses only what that seat can see.
- **O-TIME-2** Default moves:

| Phase | Default |
|---|---|
| `FirstPlayer` | `roll_first` |
| `Setup`, settlement | the legal corner whose hexes have the most pips in total; on a tie, the lowest corner. Pips are `6 - abs(7 - number)`; the desert has 0 |
| `Setup`, road | the legal edge with the lowest number |
| `Roll` | `roll_dice` |
| `Discard` | one card at a time from the resource the player then holds most of, ties in the order wood, brick, wool, wheat, ore |
| `MoveRobber` | the desert, if the robber is not there; otherwise the lowest hex, other than the current one, without a building of the player; if there is none, the lowest other hex |
| `Steal` | the eligible opponent with the most cards; on a tie, the next one clockwise |
| `Main` | `end_turn` |
| `RoadBuilding` | the legal edge with the lowest number |

- **O-TIME-3** In `Discard` every player who still owes a discard has a default. In `Main` only the active player has one; an opponent who does not answer an offer blocks nothing.
- **O-TIME-4** Every phase except `Finished` always has a legal default, so the server can always continue.
- **O-BOT-1** A player who leaves changes nothing in the rules. The seat keeps its cards, pieces, awards and place in the order, and a bot plays for it. The seat can still win.
- **O-BOT-2** A bot sends ordinary moves and uses only its seat's view. When a player may come back, and how leaving counts in a ranking, are server matters.
- **O-BOT-3** The rules have no draw and no turn limit. A game that the server stops has no winner.

## 14. Phases

The phases are those of PLAN section 1 plus `FirstPlayer`. That one is needed because the official game rolls for the first player and repeats ties (R-FIRST-2), so the number of rolls is not known when `engine_new` runs. After every accepted move the engine applies R-WIN-2; if it holds, the next phase is `Finished`.

| Phase | Who may act | Legal moves | Next phase |
|---|---|---|---|
| `FirstPlayer` | each seat that has not rolled in this round of rolls, in any order | `roll_first` | same, until one seat is highest; then `Setup` (`variable`) or `Roll` (`fixed`) |
| `Setup`, settlement | the seat given by R-SET-1 and R-SET-2 | `place_settlement` | `Setup`, road |
| `Setup`, road | the same seat | `place_road` | `Setup`, settlement of the next seat; after the last, `Roll` of the first player |
| `Roll` | active player | `roll_dice`; `play_knight`, `play_road_building`, `play_year_of_plenty`, `play_monopoly` (R-DEV-3, R-DEV-4) | on 7: `Discard` if anyone owes one, else `MoveRobber`; other totals: `Main`; after a card: see below |
| `Discard` | every seat that owes a discard | `discard` | same, until none is owed; then `MoveRobber` |
| `MoveRobber` | active player | `move_robber(hex)` | `Steal` with two or more opponents there; otherwise the return phase |
| `Steal` | active player | `steal(seat)` | the return phase |
| `Main` | active player | `build_road`, `build_settlement`, `build_city`, `buy_development`, `trade_supply`, the four `play_` moves, `offer_trade`, `cancel_offer`, `confirm_trade`, `end_turn` | `Main`; after a card: see below; after `end_turn`: `Roll` of the next seat, or `Finished` by R-WIN-5 |
| `Main` | each opponent | `accept_trade` and `decline_trade` (not for an open request, O-TRADE-9), `propose_trade`, `withdraw_proposal` | `Main` |
| `RoadBuilding` | active player | `place_road` | same, if a second road is due and possible; otherwise the return phase |
| `Finished` | nobody | none | none |

After a card: `play_knight` goes to `MoveRobber`; `play_road_building` goes to `RoadBuilding`, or stays if no road can be built; `play_year_of_plenty(cards)` and `play_monopoly(resource)` are complete in one move and stay in the same phase. `cards` has 2 cards, or as many as the supply holds in total if that is fewer (R-DEV-11).

**Return phase.** `MoveRobber`, `Steal` and `RoadBuilding` carry the phase to return to. It is `Main` after a 7. After a card it is the phase the card was played in: `Roll` or `Main`.

## 15. Constants

| Constant | Value | Rule |
|---|---|---|
| Players | 3 or 4; 5 or 6 on the large board | R-COMP-1, R-BIG-1 |
| Hexes, corners, edges, coast edges | 19, 54, 72, 30 | section 3 |
| Forest, pasture, fields, hills, mountains, desert | 4, 4, 4, 3, 3, 1 | R-COMP-2 |
| Discs | 18 | R-COMP-4 |
| Ports: 3:1, 2:1 | 4, 5 | R-COMP-8 |
| Frame pieces | 6 | R-VAR-2 |
| Cards of each resource; total | 19; 95 | R-COMP-5 |
| Development cards: knight, victory_point, road_building, year_of_plenty, monopoly | 14, 5, 2, 2, 2 (25) | R-COMP-6 |
| Roads, settlements, cities per player | 15, 5, 4 | R-COMP-7 |
| Dice | 2, with 6 sides | R-FIRST-1 |
| Cards per settlement, per city | 1, 2 | R-PROD-3 |
| Largest hand with no discard | 7 | R-SEVEN-1 |
| Discard | half, rounded down | R-SEVEN-1 |
| Supply trade rates | 4, 3, 2 | R-TRADE-8 to R-TRADE-10 |
| Cards of each resource on one side of an offer or proposal | 0 to 19 | O-TRADE-4 |
| Development cards played per turn | 1 | R-DEV-3 |
| Roads from `road_building`; cards from `year_of_plenty` | 2; 2 | R-DEV-8, R-DEV-10 |
| Smallest `longest_road`; smallest `largest_army` | 5; 3 | R-LONG-4, R-ARMY-1 |
| Points: settlement, city, each award, `victory_point` | 1, 2, 2, 1 | R-WIN-1 |
| Points to win | 10 | R-WIN-2 |
| Entropy bytes: `engine_new`, `engine_apply` | 192, 8 | O-RAND-3, O-RAND-5 |

## 16. Invariants

For 5 and 6 players, read 24 for 19 in INV-1 and 34 for 25 in INV-8, with the counts of R-BIG-3.

Checked after every move of every random game.

- **INV-1** For each resource, all hands plus the supply equal 19. (R-COMP-5, R-PROD, R-SEVEN-3, R-BLD-1)
- **INV-2** For each player and kind of piece, pieces on the board plus pieces left equal R-COMP-7. (R-BLD-2, R-BLD-7)
- **INV-3** No two buildings are one edge apart (R-BLD-6). In each connected group of a player's roads, joined where they share a corner, at least one road touches a building of that player. (R-SET-4, R-BLD-4)
- **INV-4** `engine_apply` accepts every move from `engine_legal`, and every move inside the limits it returns. It rejects any other move and changes nothing. Inside the limits are offers the active player cannot pay and open requests; a confirmation they cannot pay is not in the list and is rejected. (O-MOVE-1, O-MOVE-3, O-TRADE-4, O-TRADE-6, O-TRADE-9)
- **INV-5** Two states that differ only in what a viewer may not see give that viewer views equal byte for byte. For an opponent or a spectator, that includes whether an open offer can be paid. (R-INFO, O-VIEW, O-TRADE-10)
- **INV-6** The native and WebAssembly builds return equal bytes. (O-RAND)
- **INV-7** Replaying the recorded moves and entropy gives the same final state. (O-RAND)
- **INV-8** Cards in the deck, unplayed and played add up to 25, with the counts of R-COMP-6. (R-DEV-2)
- **INV-9** Each award has at most one holder. The `longest_road` holder has a route of at least 5 and nobody has a longer one. The `largest_army` holder has at least 3 played Knights and nobody has more. (R-LONG-5, R-ARMY)
- **INV-10** Outside `Finished` the active player has fewer than 10 points. In `Finished` the winner is the active player and has at least 10. (R-WIN-2)
- **INV-11** Every phase except `Finished` has a legal default move for each seat that must act. (O-TIME-4)

## 17. Five and six players

Everything above holds for 5 and 6 players too, except what this section changes. A game of 3 or 4 never uses it.

### Board and components

- **R-BIG-1** A game of 5 or 6 uses the large board: 30 hexes in rows of 3, 4, 5, 6, 5, 4 and 3. It is numbered like the small one (section 3): 80 corners, 109 edges, and a coast of 38 edges that starts at corner 3. [EN25X]
- **R-BIG-2** The terrains are 6 forest, 6 pasture, 6 fields, 5 hills, 5 mountains and 2 deserts. There are 28 discs: two each of 2 and 12, three each of 3, 4, 5, 6, 8, 9, 10 and 11. [EN25X]
- **R-BIG-3** The supply starts with 24 cards of each resource. The development deck has 34 cards: 20 `knight`, 5 `victory_point`, 3 `road_building`, 3 `year_of_plenty` and 3 `monopoly`. Each player has the pieces of R-COMP-7. [EN25X]
- **R-BIG-4** There are 11 ports: five 3:1 ports, one 2:1 port for each resource and a second one for wool. They lie on the coast positions 0, 3, 7, 10, 14, 17, 21, 24, 28, 31 and 35, and which port lies on which is random. [Counts: EN25X. The positions are ours; B-1]
- **R-BIG-5** Only `variable` is played. Terrains are placed at random, and so are the discs, one on each hex that is not a desert. Nothing is swapped. [Ours; B-1, B-2]
- **R-BIG-6** The robber starts on the desert with the lowest number. [Ours; B-3]
- **R-BIG-7** The two more colours are green and brown. With 5 or 6 players anybody may choose any of the six. A game of 3 or 4 has only the first four. [EN25X; the limit is ours, because the fixed board has no place for the others]

### Paired turns

- **R-BIG-8** Each turn has two parts. The first belongs to the player whose turn it is and is a whole turn of section 7. The second belongs to their partner, the third player clockwise from them. Then the turn passes clockwise by one seat. [EN25X]
- **R-BIG-9** In the second part the partner is the active player and has an action phase only. They do not roll. They may build, buy, play a development card and trade with the supply. [EN25X]
- **R-BIG-10** In the second part nobody trades with another player, and nobody makes or answers offers. [EN25X]
- **R-BIG-11** Each part counts as a turn for R-DEV-3 and R-DEV-4. A card bought in one part can be played in the player's next part, of either kind. [EN25X; B-4]
- **R-BIG-12** Each part has its own victory check (R-WIN-2, R-WIN-5). If the first player wins, the second part is not played. [EN25X]

### Online

- **O-BIG-1** Each part has its own turn number. The first part of a turn is odd and the second is even, so the number alone tells which it is. With `k = (number - 1) / 2` rounded down, the first part belongs to seat `first + k` and the second to seat `first + k + 3`, modulo the number of players.
- **O-BIG-2** The second part starts in `Main` and shows the dice of the first.
- **O-BIG-3** `engine_new` uses its bytes in this order: shuffle the terrains in the order of R-BIG-2; shuffle the discs, listed in ascending order; shuffle the ports `[3:1 ×5, wood, brick, wool, wool, wheat, ore]`; shuffle the deck, listed in the order of R-BIG-3. That takes 396 bytes, so a game of 5 or 6 receives 416. Discs go on the hexes that are not desert, in ascending order.
- **O-BIG-4** Where a limit above says 19 cards of a resource, it is 24.

| # | Question | Reading, and why |
|---|---|---|
| B-1 | Where ports and numbers go | The printed game has its own frame and lettered discs. We use our own arrangement: ports spread evenly, and discs shuffled. The counts are the official ones, so the odds of the dice and the ports are the same |
| B-2 | A beginner board | Not offered with 5 or 6 players |
| B-3 | Which desert has the robber | Either would do. The lowest number needs no choice from anybody |
| B-4 | One development card per turn, or per part | Each part is a turn of its own for the player who has it, and nobody has both parts of one turn |

## 18. Expansions

A game may use one expansion. It adds pieces, phases and moves of its own and may change rules above, and its own section says where. Without one, nothing in this section or the next ones applies. How the parts fit into the code: `docs/ARCHITECTURE.md`.

- **O-EXP-1** A game has one expansion or none. Two are never combined. The choice names the expansion and carries its options, and it is fixed when the game starts.
- **O-EXP-2** A state, a view and the input of `engine_new` have the key `expansion` only in a game that uses one. So every state, view and recorded game of the base game stays byte for byte what it was before there were expansions.
- **O-EXP-3** Phases, moves and events of an expansion have the type `expansion`, and inside it the name of the expansion. In a game without that expansion such a move is malformed (check 4 of O-MOVE-1) in every phase, except that a finished game says so first.
- **O-EXP-4** Each expansion says which board setups and how many players it takes, how many points win, and what `engine_new` and `engine_apply` need in entropy. Unless its section says otherwise: `variable`, 3 to 6 players with the seats, colours, pieces, supply, deck and paired turns of sections 3 and 17, and 8 bytes for a move.
- **O-EXP-5** With an expansion, `engine_new` uses its bytes first for what the expansion lays out, in the order its section gives, and then shuffles the deck. Too few bytes is the error of O-RAND-6.
- **O-EXP-6** A board of an expansion may have sea hexes. The sea goes on around the frame. A corner or an edge with sea on every side takes no settlement and no road, the robber does not go to sea, and a port lies where land meets the sea.
- **O-EXP-7** Ranked games use no expansion.

## 19. Mareas

Ships carry the players from the home islands to the far ones. This expansion is our own: its rules, names, boards and numbers follow no published game.

### Board

- **R-MAR-1** The host chooses a scenario. It gives the board, the points that win and any goal of its own:

| Scenario | Points to win | Goal of its own |
|---|---|---|
| `dos_orillas` | 13 | none |

- **R-MAR-2** With 3 or 4 players the frame has rows of 5, 6, 7, 8, 7, 6 and 5 hexes; with 5 or 6, rows of 7, 8, 9, 10, 9, 8 and 7. Numbers follow section 3.
- **R-MAR-3** The chart of the scenario fixes where there is sea, where the **home islands** are and where the **far islands** are. Everybody starts on the home islands.
- **R-MAR-4** The terrains of the home islands are shuffled among the home hexes, and those of the far islands among the far hexes. The same goes for the discs. The desert has no disc. The charts are in `engine/expansions/mareas/charts.blood`.
- **R-MAR-5** Two red numbers (6 and 8) do not touch: from the lowest hex up, a disc that breaks this changes places with that of the lowest hex of the same islands where neither breaks it. If there is none it stays.
- **R-MAR-6** There are as many ports of each kind as in section 3, or R-BIG-4 with 5 or 6 players. They lie on the coast of the home islands, spread evenly from a random start, and no two share a corner. Which kind lies where is random.
- **R-MAR-7** The robber starts on the desert with the lowest number.

### Ships

- **R-MAR-10** Each player has 15 ships. A ship costs 1 wood and 1 wool, and is built in the action phase of the own turn.
- **R-MAR-11** It goes on an empty edge with sea on at least one side. An edge holds one road or one ship, never both.
- **R-MAR-12** At least one end of the edge must be (a) a corner with the player's own building, or (b) a corner with no building of an opponent that touches another ship of the player. So ships and roads join only at a building.
- **R-MAR-13** A settlement may also go on a corner that touches one of the player's own ships, where R-BLD-5 asks for a road. The distance rule holds.

### Fairs

- **R-MAR-20** A **fair** is a hex with a disc. When its number is rolled it gives each player one card for each settlement on it and two for each city, and the player chooses which. The robber blocks it like any other hex.
- **R-MAR-21** The other hexes pay first. Then the phase `choose_good` waits for every player to whom a fair owes cards. They choose one card at a time, in any order among the players, and everybody sees what they take. The action phase starts after the last card.
- **R-MAR-22** A card must be in the supply. When the supply has no card left, what fairs still owe is lost.
- **R-MAR-23** The default move (O-TIME-2) takes the resource of which the player holds the fewest cards among those in the supply, ties in the order wood, brick, wool, wheat, ore.

## Appendix: unclear or conflicting sources, and online limits

| # | Question | Where the sources stand | Reading, and why |
|---|---|---|---|
| A-1 | Which document wins | EN20 p14 puts the 5th edition above older ones. EN25 is newer and shorter, and says nothing about the FAQ or the almanac | EN25, then FAQ, then EN20. The newest text wins, and the older ones fill its gaps. We found no Spanish edition of the 2025 rules; Devir's current product page links the 2015 text |
| A-2 | Names | EN25 pp3, 8, 9: wood, wheat, Invention, Longest Route. EN20 pp2, 9, 10: lumber, grain, Year of Plenty, Longest Road. The FAQ mixes both | Code takes EN25 resource names, and keeps `year_of_plenty` and `longest_road` as the project asked. Players see the Devir names. Both Devir texts say "Mayor", not "Gran" |
| A-3 | Number of fields hexes | ES15M p13 lists 3, which makes 18 hexes. EN25 p3 and ES21 PDF p2 list 4 | 4. The total must be 19 |
| A-4 | Fixed board | EN25 pp4-5 and EN20 pp3, 13 show different boards | EN25, the current edition |
| A-5 | Colours | EN25 p5 leaves out white with 3 players; EN20 p3 leaves out red. EN25 p12 has colours chosen after the roll for first player | White is left out in `fixed`. In `variable` any three colours may be used, because EN25 p12 gives no limit. Each player chooses their colour in the room, before the roll, and the server assigns one only to those who did not choose (O-SEAT-1). In `fixed` that is also the order of EN25 p5; in `variable` a colour has no effect on play |
| A-6 | Port placement in the variable setup | EN25 p11 shuffles the frame pieces with their printed ports. EN20 pp12-13 shuffles separate port pieces, with frame shuffling as an option. ES21 PDF p4 alternates pieces with one and two ports | EN25. It has no separate port pieces and asks for no alternation |
| A-7 | Who picks the starting corner for the discs | EN25 p11 and EN20 p13 allow any corner and name nobody | Drawn at random, because nobody at an online table has a better claim |
| A-8 | Red numbers side by side | EN20 p13 forbids it only in its alternative of laying discs in random order. EN25 p11 has no such alternative and no such ban | No check and no swap |
| A-9 | First player | EN25 pp5, 12: highest roll. EN20 pp4, 13: the oldest player in the beginner setup. FAQ 18 calls age a suggestion. No source covers a tied roll | Highest roll in both setups. Tied players roll again, the only way to apply "highest" without a new criterion |
| A-10 | When starting resources arrive | EN20 p12: right after the second settlement. EN25 p12: a step after all pieces are placed | Right after the settlement. The result is the same, since nothing uses cards during setup |
| A-11 | Trade and build in any order, and ports on the turn they are built | EN25 p7: any order. EN20 pp4, 6 separates the phases for beginners and advises others to combine them. FAQ 70 depends on that choice. ES15M p20 delays the port, but p16 allows it with combined phases | Any order, and the port works at once. EN25 has a single action phase |
| A-12 | Order and openness of discards | EN25 p6 and EN20 p11 give no order and do not say whether the cards are shown | Any order. The cards are public, because they return to face-up stacks (EN25 p4) |
| A-13 | Opponents without cards, and whether theft is optional | EN25 p6 speaks of players with buildings, not with cards. EN20 p8 and FAQ 63: you get nothing. EN25 p6 orders the theft; ES15R p4 says the player "can" steal | An opponent with no cards can be chosen. Theft is mandatory, as in EN25 |
| A-14 | How far "matching resources" reaches | EN25 p7 and EN20 pp7, 14 give only examples with one resource on each side | No resource may be on both sides, even beside others. Otherwise a gift could be hidden inside a trade |
| A-15 | Trading for a resource the supply lacks | No source states it. EN25 p7 has the player take the card from the supply | Not possible |
| A-16 | When a development card can be played | EN20 pp5, 7 and FAQ 12: any time in the turn. EN25 p9: before the roll or in the action phase | EN25. FAQ 54 also has a 7 fully resolved before anything else |
| A-17 | A card that cannot do all it says | EN25 p9 and EN20 p10 assume there are pieces, places and cards. EN20 p10 says the player "may" place 2 roads; EN25 p9 says to build 2 | Do as much as possible. No source forbids playing a card with little or no effect, so it is allowed. Building is not optional, as in EN25 |
| A-18 | A route that meets itself | FAQ 22 accepts loops, and FAQ 29 speaks of a connection between two intersections. Neither mentions a corner used twice, but the winning example of EN25 p10 shows one. Blue has a closed ring of six roads and a tail of eight that leaves it from one corner, and is credited with 14. If corners could not repeat, the count would be 13 | Each road counts once, and corners may repeat, as in EN25 |
| A-19 | Tie after a route is broken | EN25 p8: the tile goes back if the holder no longer qualifies, and does not mention a tie that includes the holder. EN20 p9 and FAQ 28: such a holder keeps it | The holder keeps it in a tie |
| A-20 | Winning in the middle of an effect | EN25 p10 and EN20 p7: the game ends immediately. No source covers a third Knight whose robber has not moved | The Knight counts when played, so the game ends before the robber moves |
| A-21 | Must the winner announce it | EN25 p10 has the player turn over cards. EN20 p7 speaks of declaring victory. FAQ 77: they have won even if unaware | Automatic. The engine shows the cards |
| A-22 | Number of development cards in hand and in the deck | No source says whether it must be told. The cards lie in the player's area and in a stack in view (EN25 pp4, 9). EN20 p14 has unused cards face down in front of their owner, where the others notice them | Public. Every purchase and every play is seen by all |
| A-23 | Size of the supply stacks | FAQ 36 allows counting after a production roll whenever it is in doubt that the cards will be enough, even if they then are. EN25 p4 keeps the stacks face up | Online the server settles the doubt itself. The exact number is shown only when the roll does fall short; at other times only `none`, `one` or `two_or_more`, which anybody sees at a table. This is narrower than FAQ 36, but nothing is lost: every flow of cards to and from the supply is public, so a player can always work the number out |
| A-24 | Who sees the stolen card | EN25 p6 has the thief take it unseen, and EN20 p5 has the victim hold cards face down. No source says that others may see it | Only the thief and the victim know it, since hands are hidden (FAQ 32) |
| A-25 | Playing on until all have had equal turns | FAQ 15 describes a final round that a group may agree on | Not used. It is an optional agreement, and EN25 p10 ends the game at once |
| A-26 | Offering cards one does not have | EN25 p7 has players announce what they want and what they would give, with no duty to prove it. FAQ 11: nobody has to tell the truth about their resources | The active player may bluff in an offer (O-TRADE-4). Accepted online limit: an acceptance or a proposal proves that its author holds the cards, because the active player's confirmation executes it. At a table an opponent could bluff there too. An opponent also has to name both sides of a proposal, and at a table could ask without a price. Each player has one open offer or proposal at a time (O-TRADE-1, O-TRADE-3), and any other move of the active player closes them all (O-TRADE-7); at a table several could stand together. No exchange becomes impossible: everything can be offered again |
| A-27 | Free talk, alliances and bargaining | FAQ 19 does not forbid alliances. FAQ 54 lets players talk, bargain over future trades and threaten at any time | Accepted online limit: preset phrases, emotes, a chat and trade moves, and no voice (O-TALK-1). No rule of the game depends on free talk |
| A-28 | Extra resource cards | FAQ 35 allows adding the resource cards of the 5-6 player extension to the base game | Not used. It is optional, and those cards are not part of the base game. The supply has 19 of each resource, as in EN25 p3 |
| A-29 | Playing against a clock, and a player who is away | No source sets a time limit. EN25 leaves the end of the turn to the active player (R-TURN-5) | Accepted online limit, wanted by the owner: when the time runs out, or a bot holds the seat, the server plays for the player (O-TIME-1, O-BOT-1). It always makes a move that the player could have made, but at a table nobody could make them choose it. A private game can be played without a timer |
| A-30 | Showing victory point cards when somebody else wins | EN20 p5 says that the others can show them, p14 that they should. EN25 is silent | Automatic, for everybody. The game is over, so it changes no result |
