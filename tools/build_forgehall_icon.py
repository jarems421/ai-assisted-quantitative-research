"""Draw the Forgehall anvil-and-hammer icon.

Run from the repository root:

    python tools/build_forgehall_icon.py

The source is a 64x64 pixel drawing. The script writes the Windows shortcut
icon and the two PNG icons used by the app manifest. Pillow is needed only to
regenerate the assets; the workstation itself does not import it.
"""
from __future__ import annotations

import hashlib
import io
import struct
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "src" / "research" / "workstation" / "web"
SIZE = 64

BG = (21, 16, 12, 255)
BORDER = (148, 98, 54, 255)
INNER = (49, 34, 21, 255)
FLOOR = (36, 23, 14, 255)
OUTLINE = (12, 10, 9, 255)
STEEL_D = (78, 89, 86, 255)
STEEL = (134, 148, 143, 255)
LIGHT = (200, 211, 204, 255)
LEATHER = (112, 69, 38, 255)
LEATHER_L = (159, 102, 56, 255)
EMBER = (235, 126, 40, 255)
SPARK = (255, 209, 122, 255)


def draw_icon():
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)

    # Forged tile: keeps the mark readable on light and dark wallpaper.
    d.rounded_rectangle((1, 1, 62, 62), radius=10, fill=BG, outline=BORDER, width=2)
    d.rounded_rectangle((4, 4, 59, 59), radius=8, outline=INNER, width=1)
    d.rectangle((9, 52, 54, 58), fill=FLOOR)

    # Hammer handle, behind the anvil face.
    d.line((46, 19, 31, 33), fill=OUTLINE, width=7)
    d.line((45, 19, 31, 32), fill=LEATHER, width=4)
    d.line((43, 20, 36, 26), fill=LEATHER_L, width=1)

    # Hammer head and its lighter striking face.
    d.rectangle((31, 8, 54, 19), fill=OUTLINE)
    d.rectangle((32, 9, 53, 17), fill=STEEL_D)
    d.rectangle((32, 9, 53, 13), fill=STEEL)
    d.rectangle((33, 9, 52, 10), fill=LIGHT)
    d.rectangle((50, 9, 53, 17), fill=LIGHT)
    d.rectangle((50, 10, 52, 16), fill=STEEL)
    d.polygon([(31, 11), (25, 9), (25, 16), (31, 15)], fill=OUTLINE)
    d.polygon([(31, 12), (26, 10), (26, 15), (31, 14)], fill=STEEL)

    # Anvil silhouette: face, horn, waist, base and foot.
    d.rectangle((8, 27, 46, 38), fill=OUTLINE)
    d.polygon([(45, 28), (57, 32), (57, 38), (45, 38)], fill=OUTLINE)
    d.rectangle((22, 36, 37, 48), fill=OUTLINE)
    d.rectangle((16, 46, 46, 55), fill=OUTLINE)
    d.rectangle((12, 54, 48, 59), fill=OUTLINE)

    d.rectangle((9, 28, 45, 36), fill=STEEL_D)
    d.rectangle((9, 28, 45, 31), fill=STEEL)
    d.rectangle((10, 28, 44, 29), fill=LIGHT)
    d.polygon([(46, 29), (56, 32), (56, 37), (46, 37)], fill=STEEL_D)
    d.polygon([(46, 30), (55, 32), (55, 34), (46, 34)], fill=STEEL)
    d.rectangle((23, 36, 36, 47), fill=STEEL_D)
    d.rectangle((23, 36, 24, 47), fill=STEEL)
    d.rectangle((17, 47, 45, 54), fill=STEEL_D)
    d.rectangle((17, 47, 45, 49), fill=STEEL)
    d.rectangle((13, 55, 47, 58), fill=STEEL_D)
    d.rectangle((13, 55, 47, 56), fill=STEEL)
    d.rectangle((12, 58, 48, 58), fill=OUTLINE)

    # Sparks at the strike.
    d.rectangle((24, 25, 25, 26), fill=EMBER)
    d.rectangle((27, 23, 28, 24), fill=SPARK)
    d.rectangle((36, 24, 37, 25), fill=EMBER)
    d.rectangle((40, 21, 41, 22), fill=SPARK)
    d.rectangle((33, 26, 34, 27), fill=SPARK)
    return image


def png_bytes(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def resize(image, size):
    return image.resize((size, size), Image.Resampling.NEAREST)


def write_ico(image, path, sizes):
    """Write a PNG-compressed ICO so every size stays crisp."""
    blobs = [(size, png_bytes(resize(image, size))) for size in sizes]
    offset = 6 + 16 * len(blobs)
    directory = bytearray()
    payload = bytearray()
    for size, blob in blobs:
        directory.extend(struct.pack(
            "<BBBBHHII", 0 if size == 256 else size, 0 if size == 256 else size,
            0, 0, 1, 32, len(blob), offset,
        ))
        payload.extend(blob)
        offset += len(blob)
    header = struct.pack("<HHH", 0, 1, len(blobs))
    path.write_bytes(header + directory + payload)


def contact_sheet(image):
    sizes = (16, 24, 32, 48, 64, 128)
    sheet = Image.new("RGB", (1000, 430), (26, 24, 22))
    d = ImageDraw.Draw(sheet)
    for left, colour, label_colour in (
            (10, (22, 20, 18), (230, 222, 205)),
            (500, (198, 195, 188), (28, 24, 20))):
        panel = Image.new("RGB", (480, 190), colour)
        pd = ImageDraw.Draw(panel)
        x = 14
        for size in sizes:
            icon = resize(image, size)
            panel.paste(icon, (x, 16 + (128 - size) // 2), icon)
            pd.text((x, 146), f"{size}px", fill=label_colour)
            x += size + 14
        sheet.paste(panel, (left, 10))
    big = resize(image, 128)
    sheet.paste(big, (20, 230), big)
    sheet.paste(big, (170, 230), big)
    d.text((20, 370), "128px on dark", fill=(230, 222, 205))
    d.text((170, 370), "128px on light", fill=(230, 222, 205))
    small = resize(image, 32)
    sheet.paste(small, (330, 280), small)
    d.text((330, 370), "32px actual", fill=(230, 222, 205))
    d.text((500, 230), "FORGEHALL icon source: 64x64 pixel art", fill=(255, 209, 122))
    d.text((500, 252), "anvil + hammer + sparks", fill=(200, 211, 204))
    d.text((500, 286), "Desktop shortcut and app window use this mark.", fill=(180, 180, 170))
    return sheet


def main():
    WEB.mkdir(parents=True, exist_ok=True)
    image = draw_icon()
    ico = WEB / "forgehall.ico"
    write_ico(image, ico, (16, 20, 24, 32, 40, 48, 64, 96, 128, 256))
    resize(image, 192).save(WEB / "icon-192.png", format="PNG", optimize=True)
    resize(image, 512).save(WEB / "icon-512.png", format="PNG", optimize=True)
    sheet = contact_sheet(image)
    preview = ROOT / ".research" / "icon-preview.png"
    preview.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(preview, format="PNG")
    for path in (ico, WEB / "icon-192.png", WEB / "icon-512.png", preview):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size} bytes  {digest[:16]}")


if __name__ == "__main__":
    main()
