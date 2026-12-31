# Icons, crests and avatars

Small things made by the same hands as the table: modelled and painted by script in Blender, then brought to their size by `pack.py`. No picture, texture or model from anybody else is used.

| Command | Result |
|---|---|
| `build.sh` | Renders everything, then writes the sheets in `frontend/public/assets3d/art/` and the names in `frontend/src/lib/art3d.ts` |
| `build.sh --only 'icons/dice,avatars/f*'` | Renders only what matches, then packs. The other raw renders come from `~/.cache/comarca-icons`, and a sheet with none there stays as it is |
| `build.sh --pack` | Only paints and packs |

`SAMPLES=8 SCALE=0.5` is a quick look. `PROOF=/tmp/p.html` also writes a page with everything at its real size, on vellum and oak, by day and by night, and a second page with all of it large. `RAW=folder` keeps the raw renders in another place.

| File | What it makes |
|---|---|
| `kit.py` | The bench: forms, paint, light, camera |
| `objects.py` | The icons |
| `mareas.py`, `murallas.py` | The icons of an expansion |
| `crests.py` | The shield and the seal of each player |
| `portraits.py` | The avatars. The ground behind each is in `pack.py` |
| `emblem.py` | The app icon and the loading picture |
| [`LOOK.md`](LOOK.md) | The materials, the light and the finish, for whoever draws the next thing |

## Which icons are painted

A thing of the game or a person is a painted object. A control, which people know from every other app, stays a plain sign in the colour of the text: it must have one flat shape, follow the state of its button and reach 3:1 on any ground.

**Painted** (`paintedIcon(name)`):

| Name | Object | Where it goes |
|---|---|---|
| `dice` | Two dice of bone and red | Roll the dice |
| `end-turn` | A hand bell | End the turn |
| `trade` | Scales, bricks for wood | Trade, offers |
| `build` | A hammer | Build |
| `buy` | A purse with coins | Buy a development card, costs |
| `robber` | A hood with two eyes | Robber, theft |
| `knight` | A helm with a plume | Knights played, the knight card |
| `army` | Crossed swords | Size of the army, largest army |
| `road-length` | A signpost | Length of the road, longest road |
| `points` | A gilded star | Victory points |
| `hand` | Three cards | Cards in hand |
| `development` | The back of a development card | Development cards in hand |
| `discard` | A card under a dagger | Discard on a seven |
| `bank` | An iron-bound chest | The bank |
| `harbour` | An anchor | Ports and their rates |
| `road`, `settlement`, `city` | A paved road, a house, a house with a tower | Building costs, pieces left, the log |
| `timer`, `paused` | An hourglass, standing and lying | The clock of the turn, and when it is stopped |
| `log` | An open scroll | The log of the game |
| `start` | A banner | The game begins |
| `chat` | A quill in its ink | Messages and reactions |
| `rules` | A book with clasps | Rules, help, tutorial |
| `invite` | A sealed letter | Invitations |
| `host` | A crown | Who opened the room |
| `guest` | A bundle on a stick | A player without an account |
| `bot` | A wooden automaton | A bot |
| `friend` | Two mugs | Friends |
| `spectator` | A painted eye | Somebody who only looks |
| `ranking`, `trophy` | A laurel wreath, a golden cup | Ranked play, victories |
| `connection`, `connection-lost` | A lantern, lit and fallen | The line to the server |
| `door-open`, `door-closed` | A door in an arch | Leave the room, a room that is closed |
| `happy`, `sad`, `angry`, `surprised`, `laughing`, `applause` | Carved masks, two gloves | Reactions |

**Painted, for Mareas only** (`paintedIcon('mareas/ship')`). They are in a sheet of their own, `icons-mareas`, which a base game does not load:

| Name | Object | Where it goes |
|---|---|---|
| `mareas/ship` | A trader with a sail in blue and cream | Build or move a ship, its cost, ships left |
| `mareas/corsair` | A black galley with red bands | Move the corsair, a ship that it captures |
| `mareas/fair` | A striped tent | Fairs, the goal of `ferias` |
| `mareas/fog` | A bank of cloud with a hill behind it | Fog, the goal of `bruma` |
| `mareas/lighthouse` | A tower with its light lit | The goal of `faros` |
| `mareas/lair` | A den in a rock with two eyes | Ram the crag of `penon`, its strength |
| `mareas/flag` | A pennant on a small shore | Flags, points of new islands |
| `mareas/island` | An island with two trees | Islands, the goals of `dos_orillas` and `collar` |

**Painted for Murallas y Estandartes** (`paintedIcon('murallas/banner')`), in the sheet `icons-murallas`:

| Name | Object | Where it goes |
|---|---|---|
| `murallas/tile`, `murallas/ale`, `murallas/steel` | Glazed tiles, a cask with a mug, three bars | The goods: hand, bank, costs, trades |
| `murallas/works`, `murallas/fair`, `murallas/watch` | A trowel, a stall, a horn | The branches, their levels, and their faces of the event die |
| `murallas/banner` | A plum cloth on a cross bar | Banners left, recruiting |
| `murallas/wall`, `murallas/ruin`, `murallas/repair` | A gate, a burning tower, the tower in its scaffold | Walls, sacked cities, the repair |
| `murallas/raid` | The black cloth of the raven | The raid, its day and its strength |
| `murallas/laurel` | A golden wreath around a shield | Laurels |
| `murallas/edict` | A proclamation with a seal | Action cards |
| `murallas/rally`, `murallas/promote`, `murallas/march` | A drum, two chevrons, a boot | What a banner can be told |
| `murallas/event-march`, `murallas/event-forced-march`, `murallas/event-muster` | The enamel of the event die: one raven, two, a banner | The faces of the event die that have no branch |
| `murallas/landmark-works`, `murallas/landmark-fair`, `murallas/landmark-watch` | The clock tower, the market hall, the citadel | Landmarks on plates and in the log. Larger ones are the awards of `../devcards` |

A new expansion adds a file like `mareas.py`, its folder in `build.py` and a sheet `icons-<name>` in `pack.py`. Its sheet has a limit of its own, `EXPANSION_LIMIT`.

**Plain signs**, as they are today (`Icon` or Lucide): close, back, arrows, chevrons, plus, minus, menu, more, check, ban, warning, settings, sound on and off, zoom, copy, share, sun, moon and system, spinner, info and error of the toasts.

## Sizes

| Sheet | Show it at | Notes |
|---|---|---|
| `icons`, `icons-mareas`, `icons-murallas` | 20 to 48 px | Below 20 px use a plain sign or a word |
| `shields`, `seals` | 24 to 96 px, 16 to 48 px | The seal has a larger mark |
| `avatars-small`, `avatars` | 24 to 48 px, 48 to 256 px | A table of six needs only the small sheet |
| `app-icon`, `loading` | 512 px | One file each |

The mark is always next to a word or has a label: the picture is decoration for a screen reader. At night give it the class `art`, as other painted art.

## The avatars that wait

`fox`, `owl`, `hare`, `cat`, `badger`, `frog`, `goose` and `ram` are painted, but the server does not know them. To offer them: add the keys to `Avatar` in `backend/app/user/profile.py`, a name for each in `frontend/src/i18n/es/account.ts`, and the keys to `AVATARS` in `frontend/src/types/user.ts`.
