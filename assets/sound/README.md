# The sounds of the table

Every sound is arithmetic: the program here makes them from noise and fading tones. Nothing is recorded or downloaded, so no licence is needed. They are wood, stone, paper, cloth and metal in a hall of stone: soft, short, and nothing like a computer.

| Command | Result |
|---|---|
| `assets/packsound` | Makes all of them (some seconds of one core), measures the finished files and prints a table. Needs the Blender of `tools/setup-machine`, for its numpy and its MP3 encoder |
| `assets/packsound murallas` | Makes only the packs that are named |
| `assets/packsound --check` | Proves the limits of every pack without Blender. CI and `tools/land` run it |

| File | What is in it |
|---|---|
| `packs/<name>.py` | A recipe for each sound of a pack. `base.py` also has the bed of the hall |
| `packs/<name>.toml` | What is allowed to that pack: its weight, the loudness of each sound, and its exceptions |
| `synth.py` | The materials: `wood`, `stone`, `paper`, `slap`, `cloth`, `coin`, `steel`, `bell`, `string`, `drum`, and the hall around them |
| `build.py` | Makes the files of each pack and their report |
| `measure.py` | Loudness (ITU-R BS.1770), peak, spectrum, and what is left on the speaker of a phone |
| `check.py` | The limits that hold for every pack, and the proof |

## Packs

A pack is what is downloaded together. The base game is one, and each expansion has its own, so that nobody downloads the sounds of a game they do not play. All results are in `frontend/src/features/game/sound/files/`:

| Pack | Files | At most |
|---|---|---|
| `base` | `effects.mp3` with all the effects one after the other, `hall.mp3`, `sounds.json` | 400,000 bytes |
| `murallas` | `murallas.mp3`, `murallas.json` | 200,000 bytes |
| `caravanas` | `caravanas.mp3`, `caravanas.json` | 150,000 bytes |
| `voyages` | `voyages.mp3`, `voyages.json` | 150,000 bytes |
| `mareas` | `mareas.mp3`, `mareas.json` | 120,000 bytes |

The JSON says where each sound begins and what was measured in the files as a browser decodes them. Commit the program and its files together. A pack knows when its own recipes or the shared program changed, so a change to one pack leaves the others as they are. After a change to `build.py`, `check.py`, `measure.py` or `synth.py`, make them all.

Those of the expansions are fetched only in their games: `sound` in `frontend/src/features/expansions/parts.ts`. Their texts are in `sound.dev.caravanas` and `sound.dev.mareas`, apart from `sound.dev.names`, because `/dev/sonidos` shows only the base game and its test presses every name of that list.

### Murallas

| Sound | When |
|---|---|
| `raid-day` | `raid_moved`, but not on the day of the attack |
| `raid-attack`, `defence-holds` | `raid_attacked`, by whether the city held |
| `sack` | `city_ruined` |
| `laurel` | `laurel_won` |
| `muster` | `campaign_started` with a city that is named |
| `wall`, `repair` | `wall_built`, `city_repaired` |
| `quarter`, `landmark` | `quarter_opened`, `landmark_built` |
| `recruit`, `march`, `rise`, `home` | `banner_recruited`, `banner_marched`, `banner_rose`, `banner_lost` |
| `edict` | `edict_proclaimed` |

### Mareas

| Sound | When |
|---|---|
| `ship-build` | `ship_built`, also for a ship that is placed |
| `ship-move` | `ship_moved` |
| `corsair` | `corsair_moved` |
| `ship-captured` | `ship_captured`: the corsair takes an open ship |
| `flag` | `flag_won` |
| `fog-lifts` | `fog_lifted`. Once for a move that lifts several |
| `lighthouse` | `light_lit` |
| `lair-strike` | `crag_rammed` |
| `lair-falls` | `crag_fallen`, in place of `lair-strike` |
| `prize` | `prize_won`: the goal of a scenario |

### Aguas sin nombre

| Sound | When |
|---|---|
| `ship-launched` | A ship is built, or placed in the setup |
| `wharf-raised` | A settlement becomes a wharf |
| `cargo-loaded` | Settlers, crew or a crate go on board, or cargo overboard |
| `ship-sails` | A ship sails |
| `hex-charted` | A ship charts a hex, and it is turned over |
| `coast-founded` | Settlers found a settlement |
| `den-stormed` | A den is taken |
| `crew-landed` | One more crew goes ashore at a den |
| `crate-given` | A village gets its crate, and owes a favour |
| `favour-used` | A favour is used, also that of the Oskani, whose crate comes on board |
| `bloom-picked` | A bloom comes on board |
| `blooms-open` | New blooms open in the groves after a 7. Once for all of them |
| `fever-cured` | A fever ends by a bloom |
| `raider-moves` | A raider is moved, or comes out of hiding |
| `hoard-grows` | A raider takes a card, or buries a full hoard |
| `raider-chased` | A crew drives a raider off, and the hoard goes to the player |
| `fever-comes` | A fever comes to a land |

## Limits

They hold for every pack.

- The MP3 files of a pack stay under its weight.
- Loudness of the loudest 0.4 s: within 1.5 dB of the list of the pack, from -28 to -23 LUFS. The bed is at -36 LUFS.
- The peak stays under -3 dB, and the first and last thousandth of a second under -50 dB, so nothing breaks and nothing clicks.
- At most 10% of the energy is over 6 kHz, and at most a third of it in one tone, except for what the pack lets sing. More would be a beep.
- The speaker of a phone, which has no bass, takes away 5 dB at most.
- An effect lasts under 0.8 s. Only an award, the call to a turn and the victory have more, up to what the pack says.
- A name belongs to one pack, because a game with an expansion plays from two.

These numbers say that a sound is clean and fits the others. **Whether it is beautiful, only a person can say:** open `/dev/sonidos` and listen, with headphones and on a phone. For a pack that the game does not play yet, open its MP3 file.

## A new sound

Add a recipe to `RECIPES` of its pack and its loudness to the `.toml` beside it, run `assets/packsound`, give it a name and a "when" in `frontend/src/i18n/es/sound.ts`, and say in `frontend/src/features/game/sound/cues.ts` when it plays.

## A new pack

Write two files in `packs/`, and `assets/packsound` and its check find them by themselves:

1. `<name>.toml`: `most_bytes`, and `[lufs]` with the loudness of each sound. When needed, `[longest]` with the seconds of an award, and `sings` with the names that may have up to 60% in one tone.
2. `<name>.py`: `RECIPES`, from the same names to functions that return samples, in the order of the file.

They become `<name>.mp3` and `<name>.json`.
