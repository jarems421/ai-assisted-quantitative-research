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

def draw_icon():
    """Pixel grid with an ivory face, blue steel shadows and a hot strike."""
    image = Image.new("RGBA", (32, 32))
    d = ImageDraw.Draw(image)
    # Hammer angled toward the workpiece.
    d.line((11, 10, 29, 3), fill="#8e441e", width=4)
    d.line((11, 9, 29, 2), fill="#ffb747", width=2)
    d.polygon([(6, 5), (14, 2), (19, 13), (11, 16)], fill="#7687b4")
    d.polygon([(6, 5), (14, 2), (15, 5), (7, 8)], fill="#fff4d7")
    d.polygon([(10, 13), (18, 10), (19, 13), (11, 16)], fill="#ffa22e")
    d.line((3, 10, 6, 13), fill="#ffb13d", width=2)
    d.line((22, 13, 25, 10), fill="#ffcb58", width=2)
    # Anvil horn, waist and flared feet.
    d.polygon([(0, 17), (30, 17), (30, 21), (23, 22), (21, 25),
               (27, 28), (27, 30), (7, 30), (7, 28), (13, 25),
               (11, 22), (5, 21)], fill="#58689a")
    d.polygon([(0, 17), (30, 17), (29, 20), (4, 20)], fill="#b2c6eb")
    d.rectangle((0, 17, 30, 18), fill="#fff4d7")
    d.rectangle((8, 17, 21, 18), fill="#ffb83c")
    d.rectangle((7, 28, 27, 29), fill="#bbcff0")
    return image.resize((SIZE, SIZE), Image.Resampling.NEAREST)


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
