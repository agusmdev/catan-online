# Interface art

Cards, awards, crests, avatars, icons and the app emblem: everything around the board. All of it is SVG, drawn by the scripts in this folder.

```bash
uv run --script assets/src/cards/build.py     # assets/sprites/<group>/<name>.svg and interface.json
uv run --script assets/src/cards/proof.py     # sheets to look at, in assets/src/cards/proof/
```

**Why SVG.** The board needs Blender for its relief, grain and shadows. These pictures are flat pigment and pen lines, and players see each one at many sizes, from a 20 px seal to a 200 px card. One SVG is sharp at all of them and weighs less than one WebP size. `svgpen.py` takes the same calls as the shared pen, so the resource signs and the player marks come from the same code as on the board. Only the app icons and the picture for shared links are PNG, because phones and chat apps ask for it.

| Group | Names | Shape |
|---|---|---|
| `cards/` | the five resource codes; `knight`, `road-building`, `year-of-plenty`, `monopoly`; `victory-point-<fountain, belfry, bridge, inn, dovecote>`; `back-resource`, `back-development`; `chronicle-<fair-wind, soft-rain, deep-vein, road-crew, merchantmen, pilgrims, open-hand, quiet>` and `back-chronicle` | 2:3 |
| `awards/` | `longest-road`, `largest-army`, `bridge-keeper` | 1:1 |
| `scenarios/` | The scenarios of Caravanas y Fronteras: `open-road`, `duel`, `fair`, `river-mills`, `lanterns`, `coast-fires`, `workshops`. For 48 px and more | 1:1 |
| `crests/` | `shield-<colour>`, `seal-<colour>`. Use the seal below 32 px | 1:1.05 and 1:1 |
| `avatars/` | the keys of `backend/app/user/profile.py`. Full square, safe to crop to a circle | 1:1 |
| `icons/` | see `icons.py` and `caravanas_icons.py`. `host` is the crown | 24 grid |
| `emblem/` | `emblem` in the app, `app-icon` for phones | 1:1 |
| `resources/` | the five resource codes, and the goods `tile`, `ale`, `steel` | 1:1 |
| `murallas/` | the expansion, see below | 2:3 and 1:1 |
| `voyages/` | the expansion, see below | 1:1 |

**Icons follow the text colour**, so put them inline or use the sheet: `<svg><use href="…/icons/sheet.svg#dice"/></svg>`. An `<img>` shows them in black. The sheet and the single files hold the same icons: load one or the other.

**In a hand,** show at least the left third or the top third of a card. The sign lives there: a square one for resources, a round one for development cards.

## Murallas y Estandartes

The cards are in `murallas.py`, the pictures of the action cards in `murallas_actions.py`, the icons in `murallas_icons.py`. The signs that the board uses too are in `../shared/murallas.py`. Look at them with `uv run --script assets/src/murallas/proof_cards.py --out DIR`.

| Names | What |
|---|---|
| `murallas/good-<tile, ale, steel>` | Goods. A square initial as on a resource, and a border of gold |
| `murallas/action-<code>` | The 15 action cards. The code is that of section 9 of `contracts/murallas.md`, with hyphens: `murallas/action-road-crew` |
| `murallas/back-<works, fair, watch>` | The backs of the three decks |
| `murallas/award-<works, fair, watch, laurel>` | The three landmarks and the laurel, 1:1 |
| `icons/murallas/<name>` | `works fair watch banner wall ruin repair raid laurel action-card march rally promote improve event-die`. They have a sheet of their own, `icons/murallas.svg`; in the app `iconUrl('murallas/banner')` |

**A branch has three signs,** and all of them are in the left third of its cards: the colour of the border (teal, amber, navy: middle, light and dark, so they hold without colour), the round initial of the card, and a tab with the dividers, the scales or the helmet.

## Aguas sin nombre

The crests are in `voyages.py`, the icons in `voyages_icons.py`. Look at the icons with `uv run --script assets/src/voyages/proof_icons.py`.

| Names | What |
|---|---|
| `voyages/people-<nerevi, oskani, veluma, tirrun>` | The crests of the four peoples, all invented, from 32 px up. Below that, use the icon of the same name |
| `icons/voyages/<name>` | `ship wharf settlers crew crate bloom raider den village grove uncharted fever hoard sail range storm cure favour mission-charts mission-dens mission-cures mission-trust nerevi oskani veluma tirrun`. They have a sheet of their own, `icons/voyages.svg`; in the app `iconUrl('voyages/ship')`. `range` is a pair of dividers on a chart, and `favour` a token broken in two: the people keep the other half |

## Caravanas y Fronteras

The chronicles are in `caravanas_cards.py`, the award and the emblems in `caravanas_emblems.py`, and the icons, in the common sheet, in `caravanas_icons.py`.

**A chronicle** has a band of plain vellum below its picture, for the two dice of the card: from 76% to 96% of the height of the card, with its middle at 86%. The middle 60% of its width is empty.

An emblem of `scenarios/` is for the choice of a game, before it begins, so no game loads them all: they come when a page shows them.

## Mareas

`icons/mareas/<name>`: `ship corsair fair fog lighthouse lair flag island`, drawn in `mareas_icons.py`. They have a sheet of their own, `icons/mareas.svg`; in the app `iconUrl('mareas/ship')`.

`assets/sprites/interface.json` lists every file with its layer, its box in the form of the board sprites, and its weight in KB, as a file and compressed. The box is in units of the picture's own width, not in tiles.

No picture holds words, so the interface must name each one in its text or `alt`.
