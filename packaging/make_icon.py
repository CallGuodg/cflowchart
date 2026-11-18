"""Draw the application icon (a three-step flowchart) and write a multi-size .ico.

Run once; the .ico is committed so a release build does not need Pillow.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
SIZE = 1024


def draw(size: int = SIZE) -> Image.Image:
    s = size / 1024.0
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)

    # Rounded slate tile, same family as the web UI's dark palette.
    d.rounded_rectangle((40 * s, 40 * s, 984 * s, 984 * s), radius=int(210 * s),
                        fill=(23, 30, 46, 255))
    d.rounded_rectangle((40 * s, 40 * s, 984 * s, 984 * s), radius=int(210 * s),
                        outline=(56, 76, 112, 255), width=max(1, int(8 * s)))

    def box(cx: float, cy: float, w: float, h: float, fill, radius=26.0):
        d.rounded_rectangle(
            ((cx - w / 2) * s, (cy - h / 2) * s, (cx + w / 2) * s, (cy + h / 2) * s),
            radius=int(radius * s), fill=fill,
        )
        return (cx, cy, w, h)

    def down(x: float, y0: float, y1: float, colour=(148, 163, 184, 255)):
        d.line((x * s, y0 * s, x * s, y1 * s), fill=colour, width=max(1, int(14 * s)))
        d.polygon([((x - 20) * s, (y1 - 26) * s), ((x + 20) * s, (y1 - 26) * s),
                   (x * s, y1 * s)], fill=colour)

    start = box(512, 188, 300, 116, (96, 165, 250, 255), radius=58)   # terminal: blue
    process = box(512, 462, 470, 150, (226, 232, 240, 255))           # process: light
    # A diamond, so the icon reads as terminate -> process -> decide rather
    # than three anonymous rectangles.
    d.polygon(
        ((512 - 210) * s, 742 * s, 512 * s, (742 - 150) * s,
         (512 + 210) * s, 742 * s, 512 * s, (742 + 150) * s),
        fill=(134, 239, 172, 255),
    )
    decision = (512, 742, 420, 300)

    down(512, start[1] + start[3] / 2, process[1] - process[3] / 2)
    down(512, process[1] + process[3] / 2, decision[1] - decision[3] / 2)

    # Three bars standing in for statements, so the tile reads as a diagram
    # even at 16 px where the shapes themselves become specks.
    for offset in (-58, 0, 58):
        d.rounded_rectangle(
            ((512 - 150) * s, (462 + offset - 11) * s,
             (512 + 150) * s, (462 + offset + 11) * s),
            radius=int(11 * s), fill=(71, 85, 105, 255),
        )
    return image


def main() -> None:
    image = draw()
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    target = HERE / "icon.ico"
    image.save(target, format="ICO", sizes=sizes)
    print(f"wrote {target} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
