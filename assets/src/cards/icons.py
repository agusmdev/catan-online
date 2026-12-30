"""Interface icons on a 24 grid. They take the colour of the text around them.

The line is the quill of the pictures: 2 units wide, sharp corners, round ends, and one solid shape where the
eye should land. At 20 px a line is 1.7 px. S marks the solid shapes."""
import math
import re

S = 'fill="currentColor" stroke="none"'


def dots(*xy, r=1.6):
    return f"<path {S} d=\"{''.join(f'M{x - r:g} {y:g}a{r} {r} 0 1 0 {2 * r:g} 0a{r} {r} 0 1 0 {-2 * r:g} 0z' for x, y in xy)}\"/>"


def gear(n=8, r=7.0, tip=10.2):
    pts = []
    for i in range(n):
        for da, k in ((-0.27, r), (-0.17, tip), (0.17, tip), (0.27, r)):
            a = 2 * math.pi * i / n + da
            pts.append(f"{12 + k * math.sin(a):.1f} {12 - k * math.cos(a):.1f}")
    return f'<path d="M{"L".join(pts)}z"/>' + dots((12, 12), r=2.8)


def face(rest):
    return '<circle cx="12" cy="12" r="9.5"/>' + rest


EYES = dots((8.6, 9.8), (15.4, 9.8), r=1.5)
SPEAKER = '<path fill="currentColor" d="M3 9h4l5-4.5v15L7 15H3z"/>'
GLASS = '<circle cx="10" cy="10" r="7"/><path stroke-width="3" d="M15.5 15.5 21 21"/>'
CROWN = "M3.5 18 2.5 7l5.5 4.5L12 4l4 7.500 5.500-4.500-1 11z"

ICONS = {
    "dice": f'<path d="M4 4h16v16H4z"/>{dots((8.3, 8.3), (15.7, 8.3), (12, 12), (8.3, 15.7), (15.7, 15.7), r=1.7)}',
    "end-turn": '<path d="M3 12h12.500M9.500 5.500 16 12l-6.500 6.500M20.500 4v16"/>',
    "trade": '<path d="M3 8h17M15.500 3.500 20 8l-4.500 4.500M21 16H4M8.500 11.500 4 16l4.500 4.500"/>',
    "build": f'<path d="M4 20.500 13 11.500" stroke-width="3"/><path {S} d="M8.500 6.500 13 2l4 1.500 5.500 5.500-3.500 3.500-2-1-2.500 2.500z"/>',
    "buy": f'<path d="M10.500 21.500H4v-19h12v8.500"/><path {S} d="M10 5.500 13 9.500 10 13.500 7 9.500z"/><path d="M17.500 14v8M13.500 18h8"/>',
    "robber": f'<path {S} fill-rule="evenodd" d="M12 1.500C8 3.500 5.800 7 6.500 11L3.500 22.500h17L17.500 11C18.200 7 16 3.500 12 1.500zM12 7c2 0 3.200 1.500 3.200 3.300S13.800 14 12 14s-3.200-1.900-3.200-3.700S10 7 12 7z"/>',
    "knight": f'<path {S} d="M22 2 21 7.500 10.500 17 7 13.500 16.500 3z"/><path d="M4.500 11.500l8 8M7.500 16.500 3.500 20.500" stroke-width="2.600"/>',
    "discard": '<path d="M7.500 11.500H5v-9h14v9h-2.500"/><path d="M12 8v13M7 16.500l5 5 5-5"/>',
    "hand": f'<path {S} d="M8.500 5h7v15h-7z"/><path d="M6 6.500 2.500 7.500l3 11.500M18 6.500l3.500 1-3 11.500"/>',
    "bank": f'<path d="M3 11h18v9.500H3zM3 11c0-4.500 1.500-7 4-7h10c2.500 0 4 2.500 4 7"/><path {S} d="M9.500 10h5v4L12 16.500 9.500 14z"/>',
    "timer": f'<path d="M4.500 2.500h15M4.500 21.500h15M6.500 3c0 5.500 4 6 4 9s-4 3.500-4 9M17.500 3c0 5.500-4 6-4 9s4 3.500 4 9"/><path {S} d="M8.500 20.500c.5-2.500 2-4 3.500-4.500 1.500.5 3 2 3.500 4.500zM9 7h6l-3 3.500z"/>',
    "chat": '<path d="M3 3.500h18v13h-9L7 21.500v-5H3z"/><path d="M7.500 8h9M7.500 12h6"/>',
    "happy": face(EYES + '<path d="M7 14c1.500 3.500 8.500 3.500 10 0"/>'),
    "sad": face(EYES + '<path d="M7.500 17c1.500-3 7.500-3 9 0"/>'),
    "angry": face('<path d="M6.500 7.500l4 2.500M17.500 7.500l-4 2.500M8 16.500h8"/>' + dots((9, 11.5), (15, 11.5), r=1.3)),
    "surprised": face(EYES + f'<ellipse {S} cx="12" cy="16" rx="2.300" ry="2.900"/>'),
    "laughing": face(f'<path d="M6.500 10.500 8.700 8l2.200 2.500M13.100 10.500 15.300 8l2.200 2.500"/><path {S} d="M6.500 13h11c-.3 3.500-2.500 5.500-5.500 5.500S6.800 16.500 6.500 13z"/>'),
    "applause": f'<path {S} d="M5 16 11 9c1.200-1.300 2.800.1 1.900 1.500l3.400-3.500c1.300-1.200 2.900.4 1.800 1.800l1-.9c1.300-1 2.700.5 1.700 1.800l.8-.5c1.300-.6 2.200.9 1.300 2L15 20c-2.500 3-6 3.500-8.500 1.500S3.500 18 5 16z"/><path d="M1.800 15.500c0-1.500.5-2.500 1.400-3.500l5-6c1-1.100 2.300-.7 2.700.4M14 4.500l.5-2.500M18 5l1.500-2M5.500 4.500 4.500 2"/>',
    "settings": gear(),
    "sound-on": SPEAKER + '<path d="M15.500 8.500c2 2 2 5 0 7M18.500 5.500c3.700 3.700 3.700 9.300 0 13"/>',
    "sound-off": SPEAKER + '<path d="M15.500 9l6 6M21.500 9l-6 6"/>',
    "zoom-in": GLASS + '<path d="M10 7v6M7 10h6"/>',
    "zoom-out": GLASS + '<path d="M7 10h6"/>',
    "zoom-fit": f'<path d="M3 8V3h5M16 3h5v5M21 16v5h-5M8 21H3v-5"/><path {S} d="M12 7l4.300 2.500v5L12 17l-4.300-2.500v-5z"/>',
    "copy": '<path d="M8.500 8.500H21V21H8.500z"/><path d="M5 15.500H3V3h12.500v2"/>',
    "invite": '<path d="M12.500 19H2.500V5h19v7"/><path d="M3 5.500l9 7 9-7"/><path d="M18 14.500v8M14 18.500h8"/>',
    "friend": f'<circle {S} cx="9" cy="8" r="4.500"/><path {S} d="M1.500 21c0-4.500 3-7 7.500-7s7.500 2.500 7.500 7z"/><path d="M15.500 3.800a4.300 4.300 0 0 1 0 8.400M18.500 14.500c2.500 1 4 3.300 4 6.500"/>',
    "bot": f'<path d="M4 9h16v11.500H4zM12 9V4M1.500 13v4M22.500 13v4"/>{dots((12, 3.5), (8.7, 13.5), (15.3, 13.5), r=1.7)}<path d="M9 17.300h6"/>',
    "spectator": f'<path d="M1.500 12C6 4.500 18 4.500 22.500 12 18 19.500 6 19.500 1.500 12z"/>{dots((12, 12), r=3.4)}',
    "ranking": f'<path {S} d="M9 3h6v18H9z"/><path d="M8.500 10H3v10.500h18V13.500h-5.500"/>',
    "trophy": f'<path {S} d="M6.500 2.500h11V8c0 4-2 6.500-5.500 6.500S6.500 12 6.500 8z"/><path d="M6.500 4.500H3C3 8.500 4.500 10.500 7.500 10.500M17.500 4.500H21c0 4-1.500 6-4.500 6M12 14v5M7 20.500h10"/>',
    "host": f'<path {S} d="{CROWN}"/><path d="M4 21.500h16"/>',
    "ready": '<path stroke-width="3" d="M3.500 12.500 9.500 18.500 20.500 5.500"/>',
    "warning": f'<path d="M12 3 22 20.500H2z"/><path d="M12 9.500v5"/>{dots((12, 17.6), r=1.25)}',
    "connection-lost": f'<path d="M2 9.500C4.800 6.800 8.200 5.500 12 5.500c.8 0 1.600.1 2.300.2M18.500 7.200c1.300.6 2.400 1.400 3.500 2.300M5.800 13.500c1.200-1.100 2.600-1.900 4.200-2.200M16 12c.8.4 1.500.9 2.200 1.500"/>{dots((12, 18), r=2.2)}<path d="M20 2.500 5 21.500"/>',
}
REACTIONS = ("happy", "sad", "angry", "surprised", "laughing", "applause")
LOOK = 'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-miterlimit="4"'


def trim(body):
    return re.sub(r"(\.\d*?)0+(?=\D)", lambda m: m[1] if m[1] != "." else "", body)


def icon(name):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" {LOOK}>{trim(ICONS[name])}</svg>\n'


def sheet():
    """All icons in one file: <svg><use href="sheet.svg#dice"/></svg> keeps the text colour."""
    return '<svg xmlns="http://www.w3.org/2000/svg">' + "".join(f'<symbol id="{n}" viewBox="0 0 24 24" {LOOK}>{trim(b)}</symbol>' for n, b in ICONS.items()) + "</svg>\n"
