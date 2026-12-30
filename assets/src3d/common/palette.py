"""Colours of the painted world. Plain Python. They start from assets/src/shared/spec.py: deeper, as paint on wood is."""

COLOURS = {
    # wood and plants
    "oak": "#80583a", "oak_dark": "#472d1c", "pine": "#b8905f", "bark": "#5b3f2a",
    "leaf": "#3f7a43", "leaf_dark": "#24522f", "leaf_light": "#86a94a", "grass": "#8fae4e", "grass_dark": "#5f8438",
    "wheat": "#e2b04a", "straw": "#c9a35a",
    # earth and stone
    "soil": "#7a4e30", "clay": "#c4643c", "clay_dark": "#8f3f26", "sand": "#e3c38a",
    "stone": "#8f929c", "stone_dark": "#5d6170", "slate": "#4c5a70", "snow": "#eef2f5",
    # made by people
    "plaster": "#efe0bd", "bone": "#eee0bf", "wool": "#f1e8d6", "vermilion": "#c23a22", "ink": "#1d1420",
    # metal and water
    "iron": "#54555c", "gold": "#f4bb5e", "gold_dark": "#a8701c", "sea": "#1f4a73", "sea_light": "#57a3a8",
}
# Colours of the players, for previews only: a file holds the part white, and the code paints it.
PLAYERS = {"blue": "#1450e0", "orange": "#ff8f00", "red": "#c60b26", "white": "#ffffff"}


def linear(colour):
    """'#rrggbb' or a name of COLOURS to linear (r, g, b)."""
    text = COLOURS.get(colour, colour).lstrip("#")
    srgb = [int(text[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in srgb)
