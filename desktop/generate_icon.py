"""Generate the multi-resolution Windows .ico brand icon for YTDown."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw


def _lerp(a: int, b: int, t: float) -> int:
    return int(round(a + (b - a) * t))


def create_ytdown_icon(output_path: Path) -> None:
    size = 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    # Build smooth diagonal gradient (#f43f5e -> #ec4899 -> #7c3aed)
    grad = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    pixels = grad.load()
    c0 = (244, 63, 94)    # rose-500
    c1 = (236, 72, 153)   # pink-500
    c2 = (124, 58, 237)   # violet-600

    for y in range(size):
        for x in range(size):
            t = (x + y) / (2.0 * (size - 1))
            if t < 0.5:
                u = t * 2.0
                r, g, b = _lerp(c0[0], c1[0], u), _lerp(c0[1], c1[1], u), _lerp(c0[2], c1[2], u)
            else:
                u = (t - 0.5) * 2.0
                r, g, b = _lerp(c1[0], c2[0], u), _lerp(c1[1], c2[1], u), _lerp(c1[2], c2[2], u)
            pixels[x, y] = (r, g, b, 255)

    # Rounded square mask with subtle inset margin
    margin = 24
    radius = 120
    mask = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=radius,
        fill=255,
    )
    img.paste(grad, (0, 0), mask)

    # Subtle glossy glass sheen on top edge + crisp inner border
    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle(
        [margin + 6, margin + 6, size - margin - 6, size // 2 + 12],
        radius=radius - 8,
        fill=(255, 255, 255, 30),
    )
    od.rounded_rectangle(
        [margin + 4, margin + 4, size - margin - 4, size - margin - 4],
        radius=radius - 2,
        outline=(255, 255, 255, 95),
        width=8,
    )
    img = Image.alpha_composite(img, overlay)

    # Crisp white minimalist download arrow + tray bar
    draw = ImageDraw.Draw(img)
    stroke = 34
    cx = size // 2

    # Vertical shaft
    draw.line([(cx, 132), (cx, 312)], fill=(255, 255, 255, 255), width=stroke)
    # Rounded cap at shaft top
    r_cap = stroke // 2
    draw.ellipse([cx - r_cap, 132 - r_cap, cx + r_cap, 132 + r_cap], fill=(255, 255, 255, 255))

    # Chevron head
    left_pt = (cx - 82, 238)
    tip_pt = (cx, 320)
    right_pt = (cx + 82, 238)
    draw.line([left_pt, tip_pt, right_pt], fill=(255, 255, 255, 255), width=stroke, joint="curve")
    for px, py in (left_pt, tip_pt, right_pt):
        draw.ellipse([px - r_cap, py - r_cap, px + r_cap, py + r_cap], fill=(255, 255, 255, 255))

    # Bottom tray bar
    bar_y = 376
    bar_left = 148
    bar_right = size - 148
    draw.line([(bar_left, bar_y), (bar_right, bar_y)], fill=(255, 255, 255, 255), width=stroke)
    for px in (bar_left, bar_right):
        draw.ellipse([px - r_cap, bar_y - r_cap, px + r_cap, bar_y + r_cap], fill=(255, 255, 255, 255))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(
        output_path,
        format="ICO",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
    )


if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "assets" / "ytdown.ico"
    create_ytdown_icon(target)
    print(f"Generated icon at {target}")

