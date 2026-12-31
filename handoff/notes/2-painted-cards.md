# Painted cards for the 3D table

Branch `wip/murallas-painted-cards`, SHA 85f9ce96cda275dc7b2d2a203d77475584805064, from the old main 10895d0: it needs a rebase, and `assets/src3d/common`, `devcards` and `contract.json` changed a lot since. The same notes are in the branch, in `assets/src3d/murallas_cards/HANDOFF.md`.

18 of 21 cards have a picture of the final size in `frontend/public/assets3d/art/cards/murallas/`. "Rerun": the fix is in the scene and was never rendered.

| Card | State | Weakest point |
|---|---|---|
| steel, masons, market-day, new-route, town-feast, levy | final | |
| alarm-bell | final | the bell is cut a little at the left |
| toll | final | made before the fix of the hair; rerun is optional |
| ale, tile | good, rerun | a white patch on the wall; ribbed bricks on the kiln |
| forced-barter | good, rerun | the rim of the hood looks like a porthole |
| road-crew | rerun | the log ends on an elbow, the feet hover |
| caravan | rerun | the wool floats, no ore, empty sky |
| good-seam, full-kilns | weak, rerun | the vein looks like honey; grey plaster, burnt tile |
| ambush, safe-conduct | weak, rerun | raiders like chess pawns; loose toes, pale sky |
| scouts | weakest, rerun | a mountain like an arch, slits in the cape |
| **back-works, back-fair, back-watch** | **missing** | good as drafts, the drafts were deleted, the scenes changed since |

Go on: `eval "$(tools/setup-machine --env)"`, then `uv run --script assets/src3d/murallas_cards/build.py --only back-works` (one card for each call: it stops at the first that fails), `proof.py` in the same folder, `assets/pack3d --check`. Order: the three backs, scouts, safe-conduct, ambush, good-seam, full-kilns, the rest.

Checks: `assets/pack3d --check` passed. The proof sheets (beside today's cards, the fan at 56 px, colour vision) were never made. `make check` never ran.

Not in Git, only on the old machine, all of it can be made again: `~/.cache/comarca-art3d/murallas/final/` (480 MB of raw renders, `back-frame.npz` with 26 MB is the most useful), `devcards/cloth/` (65 MB), `ph/` and `human/` (178 MB, CC0 sources).

Traps: after a change of the clothes in `props.py` raise `CLOTH_VERSION`. With both arms over the head the clothes lose the chest. Too much mist hides a good background: `wip/raw.py` shows the render before the painter.

Privacy: `assets/src3d/cards/fetch.py` on main sends the codename of the project in its User-Agent to Poly Haven. The author made the one of `devcards` neutral in this branch, but an early download had already sent that name to Poly Haven and to Blender's server. Make `cards/fetch.py` neutral too.
