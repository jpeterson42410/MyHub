#!/usr/bin/env python3
"""Generate macOS .iconset PNGs for MyHub.app (converted to .icns via iconutil on macOS)."""

from pathlib import Path
from PIL import Image, ImageDraw

OUT_ICONSET = Path(__file__).resolve().parent / "MyHub.iconset"
OUT_ICONSET.mkdir(parents=True, exist_ok=True)


def render_icon(size: int) -> Image.Image:
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = int(s * 0.08)
    rad = int(s * 0.22)
    sw = max(2, int(s * 0.045))

    draw.rounded_rectangle(
        (pad, pad, s - pad, s - pad),
        radius=rad,
        fill=(17, 20, 32, 255),
        outline=(0, 212, 255, 255),
        width=sw,
    )
    cx, cy = s / 2.0, s / 2.0
    r = s * 0.26
    ri = s * 0.08
    star = [
        (cx, cy - r), (cx + ri, cy - ri),
        (cx + r, cy), (cx + ri, cy + ri),
        (cx, cy + r), (cx - ri, cy + ri),
        (cx - r, cy), (cx - ri, cy - ri),
    ]
    draw.polygon(star, fill=(0, 245, 160, 255))
    return img


def main() -> None:
    master = render_icon(1024)
    specs = [
        ("icon_16x16.png", 16),
        ("icon_16x16@2x.png", 32),
        ("icon_32x32.png", 32),
        ("icon_32x32@2x.png", 64),
        ("icon_128x128.png", 128),
        ("icon_128x128@2x.png", 256),
        ("icon_256x256.png", 256),
        ("icon_256x256@2x.png", 512),
        ("icon_512x512.png", 512),
        ("icon_512x512@2x.png", 1024),
    ]
    for name, px in specs:
        master.resize((px, px), Image.Resampling.LANCZOS).save(OUT_ICONSET / name, "PNG")
    print(f"Generated iconset at {OUT_ICONSET}")


if __name__ == "__main__":
    main()
