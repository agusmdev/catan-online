"""The one interface between an asset file and the kit.

    @sprite("tiles/forest-a", layer="tile")
    def forest_a(pen):
        pen.fill(...)

The origin of the pen is the anchor of the sprite: the point the app puts on the board.
"""
from .spec import LAYERS

REGISTRY = {}


def sprite(name, layer, outline=False, shadow=False, clip=False, samples=32, quality=86, scale=1.0, halo=None):
    """outline: ink contour and vellum line; a number makes both that much wider. shadow: separate sprite "<name>-shadow". clip: cut to the hexagon.
    scale: below 1 for big soft pictures that need fewer pixels.
    halo: also write a sprite with this name, the glow of a selected piece of this shape."""
    assert layer in LAYERS, layer

    def register(draw):
        assert name not in REGISTRY, f"{name} is defined twice"
        REGISTRY[name] = dict(draw=draw, layer=layer, outline=outline, shadow=shadow, clip=clip, samples=samples, quality=quality, scale=scale, halo=halo)
        return draw

    return register
