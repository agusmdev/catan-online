# The sounds of the table

Every sound is arithmetic: `build.py` makes them from noise and fading tones. Nothing is recorded or downloaded, so no licence is needed. They are wood, stone, paper, cloth and metal in a hall of stone: soft, short, and nothing like a computer.

| Command | Result |
|---|---|
| `assets/packsound` | Makes all of them (4 s of one core), measures the finished files and prints a table. Needs the Blender of `tools/setup-machine`, for its numpy and its MP3 encoder |
| `assets/packsound --check` | Proves the limits without Blender. CI and `tools/land` run it |

| File | What is in it |
|---|---|
| `synth.py` | The materials: `wood`, `stone`, `paper`, `slap`, `cloth`, `coin`, `bell`, `string`, `drum`, and the hall around them |
| `build.py` | A recipe for each sound, and the bed of the hall |
| `measure.py` | Loudness (ITU-R BS.1770), peak, spectrum, and what is left on the speaker of a phone |
| `check.py` | The limits |

The result is in `frontend/src/features/game/sound/files/`: `effects.mp3` with all the effects one after the other, `hall.mp3`, and `sounds.json`, which says where each one begins and what was measured in the files as a browser decodes them. Commit the program and its files together.

## Limits

- Both files together: 400,000 bytes.
- Loudness of the loudest 0.4 s: within 1.5 dB of the list in `check.py`, from -28 to -23 LUFS. The bed is at -36 LUFS.
- The peak stays under -3 dB, and the first and last thousandth of a second under -50 dB, so nothing breaks and nothing clicks.
- At most 10% of the energy is over 6 kHz, and at most a third of it in one tone, except for what may sing. More would be a beep.
- The speaker of a phone, which has no bass, takes away 5 dB at most.
- An effect lasts under 0.8 s. Only an award, the call to a turn and the victory have more.

These numbers say that a sound is clean and fits the others. **Whether it is beautiful, only a person can say:** open `/dev/sonidos` and listen, with headphones and on a phone.

## A new sound

Add a recipe to `RECIPES` and its loudness to `check.py`, run `assets/packsound`, give it a name and a "when" in `frontend/src/i18n/es/sound.ts`, and say in `frontend/src/features/game/sound/cues.ts` when it plays.
