# Cards of Murallas y Estandartes

Three goods, fifteen action cards and three backs, for the 3D table. The rules they show are in [`contracts/murallas.md`](../../../contracts/murallas.md) (sections 3 and 9). Same hand as the development cards: people, materials and light come from `../devcards`, painter and frame from `../cards`. Only the scenes are new.

```bash
eval "$(tools/setup-machine --env)"
uv run --script assets/src3d/murallas_cards/build.py                      # everything, final. Takes its own turns of tools/slot
uv run --script assets/src3d/murallas_cards/build.py --draft --only toll   # a quick look, into /tmp/art3d/murallas/draft
uv run --script assets/src3d/murallas_cards/build.py --paint               # paint again, without Blender
uv run --script assets/src3d/murallas_cards/proof.py                       # sheets to look at, in /tmp/murallas-proof/cards
```

All files are in `frontend/public/assets3d/art/cards/murallas/`, as `<name>@2x.webp` (420 x 630, at most 60 KB) and `<name>@1x.webp` (210 x 315, at most 22 KB). The name is the code of the contract with hyphens.

| Group | Names | Frame | Scenes |
|---|---|---|---|
| Goods | `tile`, `ale`, `steel` | Green, like the resources: they are cards in the same hand and share `back-resource`. A stone of their own | `scenes/goods.py` |
| Obra | `road-crew`, `masons`, `good-seam`, `new-route`, `full-kilns`, `back-works` | Turquoise | `scenes/works.py` |
| Feria | `market-day`, `toll`, `forced-barter`, `town-feast`, `caravan`, `back-fair` | Crimson | `scenes/fair.py` |
| Guardia | `alarm-bell`, `levy`, `ambush`, `scouts`, `safe-conduct`, `back-watch` | Iron blue | `scenes/watch.py` |

- **The branch without the colour.** The enamels differ in lightness, also from the plum of the development cards. Each back has its own outline: tools in a square on its point, a balance in a ring of coins, a bell on a shield. `colour-vision.png` of `proof.py` shows them as people see them who do not tell colours apart.
- **No words in a picture**, the letter of `safe-conduct` included. The lower fifth is quiet, for a name or a count.
- **The hero stands in the left two thirds** and is known at 56 px. In a fan the left third is enough. Look at `hand-360.png` before you land.

## Files

| File | What it does |
|---|---|
| `sources.json` | The CC0 raw material, by address and checksum, fetched by `../devcards/fetch.py --sources`. Not in Git |
| `props.py` | What several scenes share: `folk()` dresses a person from a table of wishes, hats and hoods, flags, spears, fire, lamps, trees, houses, food |
| `scenes/` | One function for each card. It returns the settings of the painter, and `brush`: how much of the brush shows on each `pass_index` |
| `card.py`, `build.py`, `proof.py` | Paint and pack, all of it, look at it |

## What helps

- A person takes half a minute to dress and is kept in `~/.cache/comarca-art3d/devcards/cloth`. After a change of the clothes in `props.py` raise `CLOTH_VERSION`.
- `turn=0` faces the camera and `turn=90` the right side of the card. In `reach` the first point is the wrist and the second is where the elbow looks to, both for a person at the origin with turn 0: +X is their left, -Y is before them.
- `folk()` gives back where the hands are (`grip.R` is the middle of the fist). Hang tools there, never on a number.
- Faces are not our strength: a brim, a hood or a beard keeps them in shade, and the hands tell the story.
