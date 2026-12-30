# Three directions for the Catan board

**Chosen: Beato**, on 2026-12-27. The shared kit in [`assets/`](../README.md) carries it forward and corrects its weak points. Retablo and Loza stop here.

**These six images are drafts:** 55% of the final size and 10 samples. They stay as the record of the choice.

All six images show the same legal position, from the same orthographic camera, tilted 32° from straight down. Only material, light, palette and drawing style change.

| | Retablo | Beato | Loza |
|---|---|---|---|
| Idea | Carved, painted wood by candlelight | Illuminated page, ink and gold | Glazed ceramic in morning sun |
| Board outline | Hexagon | Rectangle | Circle |
| Mood | Warm, dark, intimate | Graphic, bookish, playful | Bright, clean, tactile |
| Desktop | [image](retablo/desktop.webp) | [image](beato/desktop.webp) | [image](loza/desktop.webp) |
| Phone | [image](retablo/phone.webp) | [image](beato/phone.webp) | [image](loza/phone.webp) |

Rebuild everything with one command: `assets/src/directions/build.sh`. For one direction, add its name. For a rough preview, add `--fast --out /tmp/preview.png` after the name.

## Shared by all three

- **Player colours:** red, blue, ivory and gold. With simulated protanopia, deuteranopia and tritanopia, the base palette's closest pair stays 41 units apart (CIE76 distance; about 2 is just visible). The final hex values vary a little per direction.
- **Colour is not the only signal.** Roads carry a mark: red a line, blue bars, ivory dots, gold chevrons. Settlements and cities do not have a mark yet. The shared kit adds a crest to both.
- **6 and 8** differ from the other numbers by ground colour and size, and in Beato and Loza also by their gold edge, so they do not depend on seeing red.
- **Phone:** the island fills the width, and the outer sea and frame run off the sides. All nine ports stay visible. The lower third is free for the hand. One hexagon is about 71 px wide, so zoom is still needed for comfortable 44 px corner targets.

## 1. Retablo

**Intent.** A carved and painted altarpiece that became a board, lit by candles on a dark oak table.

**Palette.** Forest `#2a5a33`, pasture `#93b84c`, fields `#e8b53a`, hills `#a8502a`, mountains `#8d95a1`, desert `#ecd09a`, sea `#1d7185`, walnut `#4a2a14`, gilding `#e7b23c`, wax `#a51518`, bone `#fff3d6`. Players `#b81d22`, `#1c4fa8`, `#f3ead2`, `#f0ab1c`.

**Typefaces.** Texturina for titles and numbers, Alegreya Sans for the interface. Both OFL, both with Spanish accents.

**Strengths.** Closest to the theme in the plan. Strong mood. Dark table lets light panels and cards stand out. Wax seals make 6 and 8 obvious.

**Weaknesses.** Darkest of the three, so forests and the robber lose detail on a dim phone. Warm light pulls fields, hills and the gold player closer together. Baked candlelight has a direction, so single sprites need a neutral light plus a separate glow layer.

## 2. Beato

**Intent.** A page from a Mozarabic manuscript, where the map is drawn in pigment, quill lines and gold, and the pieces stand up from it.

**Palette.** Forest `#2c5f45`, pasture `#c6d078`, fields `#e2a23a`, hills `#d67a45`, mountains `#a4aecb`, desert `#f4e2b4`, sea `#1d3f8f`, vellum `#f1e1b9`, ink `#1d1420`, gold leaf `#e0a63a`, vermilion `#c8261a`. Players `#cf2a1e`, `#2152b4`, `#fdf8ea`, `#f6b91f`.

**Typefaces.** Grenze Gotisch for titles and numbers, Alegreya for reading text. Both OFL, both with Spanish accents.

**Strengths.** The most distinctive, and the least like other online board games. Best number contrast. Flat tiles hide nothing and leave corners clear. The style extends easily to cards, icons and panels. Cheapest to render.

**Weaknesses.** Least physical, so the board feels less like an object. Fine lines blur on small screens. Buildings are the weakest part: their outlines get heavy at phone size. Blue pieces on the coast sit against a blue sea.

## 3. Loza

**Intent.** Glazed earthenware with gold lustre, served on one great dish in the morning sun.

**Palette.** Forest `#1f7a5c`, pasture `#c2e09a`, fields `#f0ad2c`, hills `#d0744a`, mountains `#48629a`, desert `#f7e4bd`, shallow sea `#58bcc6`, deep sea `#142f7a`, tin white `#f8f4e9`, cobalt `#17357e`, lustre `#e8b23a`, limestone `#e6dccb`. Players `#c4212b`, `#1f55b8`, `#fbf7ec`, `#f5b21a`.

**Typefaces.** Caudex for titles and numbers, Nunito Sans for the interface. Both OFL, both with Spanish accents.

**Strengths.** Terrain reads fastest, because the light is clear and each glaze has its own hue. Pieces have the most volume. Bright table suits daytime phone use. The painted shoreline shows the coast and ports clearly.

**Weaknesses.** Furthest from the carved-table, parchment theme, so panels would need their own answer. Glossy highlights are baked in and can look repeated across sprites. Blue mountains, blue sea and the blue player share a hue. Light background gives white panels less contrast.

## Render cost

Draft timings only, on 2 threads of a busy machine: a rough 0.4 megapixel preview took about 25 s for Retablo, 14 s for Beato and 20 s for Loza. 
