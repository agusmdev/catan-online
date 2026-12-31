# Handoff, 2026-12-31: work stopped to move to another machine

Delete this file and `wip/` when the 21 cards are done. Base: `10895d0`. Branch: `feat/murallas-painted-cards`, pushed as `wip/murallas-painted-cards`.
"Rerun" means: the scene in Git is newer than the picture in Git, and nobody has seen its result.

| Card | Picture in Git | What is left |
|---|---|---|
| `steel` | Final | Nothing |
| `masons`, `market-day`, `new-route`, `town-feast`, `alarm-bell`, `levy` | Final | Nothing needed. The bell is cut a little at the left |
| `toll` | Final, good | Made before the hair was fixed (`CLOTH_VERSION` 10). No fault seen. Rerun if there is time |
| `ale`, `tile` | Final size, good | Rerun: a white patch on the wall of `ale`, ribbed bricks on the kiln of `tile` |
| `forced-barter` | Final size, good | Rerun: the rim of the hood at the right looks like a porthole |
| `road-crew` | Final size | Rerun: the log ends on the other's elbow, the feet hover |
| `caravan` | Final size | Rerun: the wool floats, the ore is missing, the sky is empty |
| `good-seam` | Final size, weak | Rerun: the vein looks like poured honey, the rim of the hood is loose |
| `full-kilns` | Final size, weak | Rerun: grey plaster, the tile on the peel is burnt out by the light |
| `ambush` | Final size, weak | Rerun: the raiders look like chess pawns. They are people now, never rendered |
| `safe-conduct` | Final size, weak | Rerun: loose toes on the ground, pale sky, halberds cut at the top |
| `scouts` | Final size, the weakest | Rerun: a mountain like an arch, slits in the cape, banners too near, empty sky |
| `back-works`, `back-fair`, `back-watch` | **Missing** | Only drafts were made, and they are gone. Seen as drafts they were good. Changed since and never rendered: larger tools (works), green stones (fair), no split down the middle and a lighter blue (watch) |

## Go on

    eval "$(tools/setup-machine --env)"
    for c in back-works back-fair back-watch scouts safe-conduct ambush good-seam full-kilns caravan road-crew forced-barter tile ale toll; do
      uv run --script assets/src3d/murallas_cards/build.py --only $c || echo "$c FAILED"
    done
    uv run --script assets/src3d/murallas_cards/proof.py      # sheets, also beside today's cards, at 56 px and without colour vision
    assets/pack3d --check

Then: look at every picture and at `hand-360.png`, and delete this file and `wip/`.
The sheets with today's cards and the look at 56 px in a fan were **never made** with the final pictures.

## Traps

- `build.py` stops at the first card that fails, so call it once for each card. The first run downloads about 135 MB.
- A card took 5 to 20 minutes on the busy machine. Dressing people is 1 to 2 minutes each, once.
- Clothes are kept by the wishes of a person and `CLOTH_VERSION`, not by the code of `props.py`. After a change there raise the number. The hood was changed without raising it, so clothes copied from the old machine are only good if made after 2026-12-31 07:12.
- `dress()` of `../devcards/people.py` loses the chest when both arms go over the head. Hands stay in front of the shoulder.
- `region()` counts on a whole body: call `hide_skin()` last.
- Mist drowns a background that looks fine in the render. `wip/raw.py` shows the render, `wip/retone.py` tries other settings without a new one.
- The User-Agent of `../devcards/fetch.py` is neutral on purpose. `../cards/fetch.py` still sends the name of the project.
