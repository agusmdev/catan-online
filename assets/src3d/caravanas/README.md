# Caravanas y Fronteras: the pieces of the expansion

`assets/pack3d caravanas` builds them, each also as `_low`. They are a file of their own, so that only a game of the expansion loads them. What each piece is: [contracts/caravanas.md](../../../contracts/caravanas.md). Measures, origins and places: [docs/ART3D.md](../../../docs/ART3D.md#the-pieces-of-caravanas-y-fronteras).

| File | What it is |
|---|---|
| `water.py` | The river, its corners and its mouth, and the lake |
| `roads.py` | The bridge, the paving, the road of the free settlers |
| `houses.py` | The six workshops, the mill, the house of the free settlers |
| `folk.py` | Caravan, wagon and load, rider, cargo of a wreck, fair |
| `shapes.py` | What they share: walls, roofs, wheels, tents, lanterns, barrels, crates, sacks |
| `paints.py` | Which paint each colour is, and what burns by night |
| `build.py` | Puts it together. `--only NAME,...` builds some of them, always as a draft |
| `proof.ts` | `tools/slot bun assets/src3d/caravanas/proof.ts [--draft] [--low] [--only SCENE,...]`: each scenario on a board, with the pieces of the base game, by day and by night |

The shapes (`kit.py`) and the way from the carved original to the game mesh (`carve.py`) are those of [`../pieces`](../pieces/README.md). What it says about levels, reach and the marks of a player holds here too.

## The outlines of a second family

`assets/src3d/pieces` writes `frontend/src/features/board3d/outlines.json`. This family never touches that file. It writes `outlines.caravanas.json` next to it, in the same form, from the same `m.solid(...)`. So each file has one writer, and a build of one family cannot undo the other. The game puts them together in `outline.ts`: the scene of the expansion (`features/expansions/caravanas/Scene3D.tsx`) brings this file and gives it to `addOutlines`, so no other game downloads it.

Each new name needs its bit there: `bridge` and `settler_road` that of `road`, `settler_settlement` that of `settlement`, and `rider`, `wagon` and `beacon` one of their own, 4, so that their line shows on the road and the house beside them. `proof.page.js` draws them that way.

## The river

Around a corner of the board each edge owns 120 degrees. The two ends of `river` fill the share of their own edge, `river_joint` fills the share of an edge without river, and `river_mouth` the two shares that look to the sea. All meet in the corner itself, and near it the paint is the same everywhere: `stream()` and `bank()` take how much the water runs, and at a corner nothing runs. So no piece lies over another and no seam shows.
