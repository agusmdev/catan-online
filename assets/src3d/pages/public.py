# /// script
# dependencies = ["pillow==12.0.0"]
# ///
"""App icons, favicon and the picture for shared links, into frontend/public/: uv run --script public.py

They come from the painted app icon and from the hall of the landing page. PNG, because phones, tab
bars and chat apps do not all read WebP.
"""

from pathlib import Path

from PIL import Image, ImageEnhance

PUBLIC = Path(__file__).resolve().parents[3] / "frontend/public"
ART = PUBLIC / "assets3d/art"


def main():
    icon = Image.open(next(ART.glob("app-icon-*.webp"))).convert("RGB")
    for name, width in (("apple-touch-icon", 180), ("icon-192", 192), ("icon-512", 512)):
        picture = icon.resize((width, width), Image.LANCZOS)
        picture.quantize(200, dither=Image.Dither.FLOYDSTEINBERG).save(PUBLIC / f"{name}.png", optimize=True)
    # A tab shows 16 px: only the middle of the icon, with more contrast.
    edge = icon.width * 0.1
    close = icon.crop((edge, edge, icon.width - edge, icon.height - edge))
    sizes = [ImageEnhance.Sharpness(close.resize((w, w), Image.LANCZOS)).enhance(1.5) for w in (48, 32, 16)]
    sizes[0].save(PUBLIC / "favicon.ico", sizes=[s.size for s in sizes], append_images=sizes[1:])
    hall = Image.open(ART / "pages/table-wide-day-1600.webp").convert("RGB")
    height = round(hall.width * 630 / 1200)
    top = hall.height - height
    share = hall.crop((0, top, hall.width, hall.height)).resize((1200, 630), Image.LANCZOS)
    share.quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(PUBLIC / "share.png", optimize=True)
    for name in ("favicon.ico", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "share.png"):
        print(f"{name:22} {(PUBLIC / name).stat().st_size / 1024:6.1f} KB")


main()
