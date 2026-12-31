"""Icons of Murallas y Estandartes, on the 24 grid of icons.py. They have a sheet of their own, icons/murallas."""
import math

from icons import S, dots

BANNER = f'<path d="M5 2v20"/><path {S} d="M5 3h15l-4 4.500 4 4.500H5z"/>'
RAVEN = "M2 22C2 11 5 3 12 3c3.500 0 5.500 1.500 6.500 3.800L23.500 11l-7.500 1.300c-1.500 3-.8 5.500 1.500 9.700zM13.300 6.500a1.500 1.500 0 1 0 .01 0z"  # its head, so that it is a raven in pale ink too


def wreath():
    """Two branches with four leaves each."""
    out = ""
    for s in (-1, 1):
        for a in (28, 64, 100, 136):
            t = math.radians(a)
            x, y = 12 + s * 8.2 * math.sin(t), 12.5 + 8.2 * math.cos(t)
            dx, dy = (s * math.cos(t) * 0.8 + s * math.sin(t) * 0.55, -math.sin(t) * 0.8 + math.cos(t) * 0.55)  # up and out
            p = [(x - 3.9 * dx, y - 3.9 * dy), (x - 3.4 * dy, y + 3.4 * dx), (x + 4.0 * dx, y + 4.0 * dy), (x + 3.4 * dy, y - 3.4 * dx)]
            out += f"M{p[0][0]:.1f} {p[0][1]:.1f}Q{p[1][0]:.1f} {p[1][1]:.1f} {p[2][0]:.1f} {p[2][1]:.1f} {p[3][0]:.1f} {p[3][1]:.1f} {p[0][0]:.1f} {p[0][1]:.1f}z"
    return f'<path {S} d="{out}"/><path d="M9 22l3-1.500 3 1.500"/>'


ICONS = {
    "works": f'<path d="M11 7.500 5.500 21M13 7.500 18.500 21" stroke-width="2.600"/><path d="M6.500 15.500c3.500 2 7.500 2 11 0"/>{dots((12, 4.8), r=3)}',
    "fair": f'<path d="M12 3v17M4 6.500h16M7.500 21h9"/><path {S} d="M.5 13.500h7a3.500 4 0 0 1-7 0zM16.500 13.500h7a3.500 4 0 0 1-7 0z"/><path d="M4 6.500 1.500 13M4 6.500 6.500 13M20 6.500 17.500 13M20 6.500 22.500 13" stroke-width="1.300"/>',
    "watch": f'<path {S} d="M12 1C7 4.500 3.500 8 3 12.500V17l2.500 4L10 23l-.7-3.800-2.800-2.700v-2.300h3.800v5h3.400v-5h3.800v2.300l-2.800 2.700L14 23l4.500-2 2.500-4v-4.500C20.500 8 17 4.500 12 1z"/>',
    "banner": BANNER,
    "wall": f'<path {S} d="M2 21.500V6h4v2.500h2.700V6h2v2.500h2.600V6h2v2.500H18V6h4v15.500h-7V17a3 3 0 0 0-6 0v4.500z"/>',
    "ruin": f'<path {S} d="M2.500 21.500V3H6v2.500h2.500V3h2l2 4.500-1.800 2.500 3.800 2-.5 3.500 3 1 1.500 5zM19.300 18l2.700 1.300v2.200h-3z"/>',
    "repair": f'<path d="M2.500 15.500h19V22h-19zM9 15.500V22M15.500 15.500V22"/><path {S} d="M3 12.500 6.500 2.500l6.500 6.500z"/><path d="M10 6l3-3" stroke-width="2.500"/><path d="M14 4l6 0" stroke-width="3.600"/>',
    "raid": f'<path {S} fill-rule="evenodd" d="{RAVEN}"/>',
    "laurel": wreath(),
    "action-card": f'<path d="M5 2.500h14v13M5 2.500v19h6.500M8.500 7h7M8.500 11h4"/><circle {S} cx="16.500" cy="16" r="3.800"/><path {S} d="M13.500 18.500h6V24l-3-1.700-3 1.700z"/>',
    "march": f'<path d="M3.500 2v20"/><path {S} d="M3.500 3h10l-2.700 3.200 2.700 3.300h-10z"/><path d="M8 16.500h12.500M16 11.500l5 5-5 5"/>',
    "rally": f'<path d="M5 9.500V22"/><path {S} d="M5 10.500h14l-3.500 3.700L19 18H5z"/><path d="M7 5.500l5-4 5 4"/>',
    "promote": f'<path d="M4 2v20"/><path {S} d="M4 3h8l-2.300 3L12 9H4z"/><path d="M12 15l4.500-4.500L21 15M12 21.500l4.500-4.500 4.500 4.500" stroke-width="2.600"/>',
    "improve": f'<path {S} d="M2 17h5v4.500H2zM9.500 11.500h5v10h-5zM17 13h5v8.500h-5z"/><path d="M15.500 7l4-4.500 4 4.500M19.500 3v7"/>',
    "event-die": f'<path d="M3 3h18v18H3z"/><path {S} d="M12 5l1.900 5.100L19 12l-5.100 1.900L12 19l-1.900-5.100L5 12l5.100-1.900z"/>',
}
