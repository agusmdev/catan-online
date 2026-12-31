"""The four players as a shield and as a small round seal: colour plus the mark their roofs and roads carry."""

from kit import GOLD, INK, VELLUM, art, both, circle, curve, offset, scallop
from shared.motifs import crest
from shared.spec import PLAYERS


def heater(w, top, bottom):
    """The shape of the number shields on the board, a little longer."""
    side = [(w, top)] + curve([(w, top - 0.36), (w * 0.95, bottom + 0.38), (w * 0.62, bottom + 0.14), (0, bottom)], 8, closed=False)
    return both(side)


def field(p, shape, who):
    """Lit left half and shaded right half, as on a roof."""
    _, lit, shade, _ = PLAYERS[who]
    p.clip(shape)
    p.fill(shape, lit, 0)
    p.fill([(0, -0.6), (0.6, -0.6), (0.6, 0.6), (0, 0.6)], shade, 0)
    p.end()


def shield(p, who):
    s = heater(0.415, 0.450, -0.460)
    p.fill(offset(s, 0.045), VELLUM, 0)
    p.fill(offset(s, 0.020), INK, 0)
    p.raised(offset(s, -0.014), 0.022, GOLD, 0.026)
    inner = offset(s, -0.080)
    field(p, inner, who)
    p.line(inner, 0.030, closed=True)
    crest(p, who, 0, 0.055, 0.42)


def seal(p, who):
    p.fill(scallop(0, 0, 0.482, 18, 0.018), VELLUM, 0)
    p.fill(scallop(0, 0, 0.452, 18, 0.020), INK, 0)
    p.fill(scallop(0, 0, 0.418, 18, 0.020), GOLD, 0)
    field(p, circle(0, 0, 0.345, 64), who)
    p.disc(0, 0, 0.345, None, 0.034)
    crest(p, who, 0, 0, 0.40)


for who in ("blue", "orange", "red", "white"):  # nothing shows a flat crest of green or brown, and every game would load it
    art(f"crests/shield-{who}", (-0.5, -0.525, 0.5, 0.525), "icon")(lambda p, who=who: shield(p, who))
    art(f"crests/seal-{who}", (-0.5, -0.5, 0.5, 0.5), "icon")(lambda p, who=who: seal(p, who))
