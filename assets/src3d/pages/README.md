# The places of the pages

Every page outside the game stands somewhere in the same hall. The hall is one Blender scene, path-traced, with a camera for each place, by day and by night.

| Picture | Where | Page |
|---|---|---|
| `table-wide`, `table-tall` | The table and the island | Landing |
| `close-roll`, `close-trade`, `close-build` | The same table from close by | Landing, "Así va un turno" |
| `door` | In the open door | Home |
| `wall`, `chair-*` | The back wall; the chairs that stand before it | Room |
| `hearth` | By the fire | Ranked queue |
| `ledger` | The book of the house | Ranking |
| `shields` | Shields on the wall | Profile, a player's games |
| `board` | The notice board | Friends |
| `gate` | Before the closed door | Sign in, invitations, errors |

```bash
assets/src3d/pages/make.sh                        # everything
assets/src3d/pages/make.sh table-wide door:night  # some pictures, or one light
WIDTH=400 SAMPLES=6 OUT=/tmp/look assets/src3d/pages/make.sh door   # a quick look: only the PNG
```

- `set.py` is the hall, `island.py` the board, `build.py` the cameras, `pack.py` the WebP files and `frontend/src/lib/scenes.json`, `public.py` the app icons and the picture for shared links.
- **The table, the island, its pieces, the sea and the dice are the models of the game**, from `frontend/public/assets3d/` (`unpack.ts` makes them readable for Blender). When models change, render `table-wide`, `table-tall`, `close-*` and `door` again.
- `island.json` is the position on the table, written by `layout.ts` from the game's own code (`features/home/landing-view.ts`), and the camera is `features/home/hero-camera.json`.
- The left side of the wide pictures stays calm and dark: titles stand there. A picture for a phone weighs at most 90 KB, for a desk 230 KB.
- The brightness of day and night is `LIFT` in `pack.py`, so it needs no new render.
