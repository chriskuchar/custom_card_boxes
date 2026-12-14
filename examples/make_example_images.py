"""Draws the original pixel-art example images (released CC0, like everything in examples/images).

  controller_11x16.png   11 x 16 pixel game controller (generic, no brand), 4 colours, one pixel per block
  play_overlay.png       full-panel lettering overlay: white = raised, black = nothing
"""
import os

from PIL import Image

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")

CONTROLLER_PALETTE = {
    ".": (0, 137, 123),     # teal background (textured)
    "G": (55, 71, 79),      # controller body charcoal
    "W": (250, 250, 250),   # d-pad white
    "R": (229, 57, 53),     # buttons red
}

CONTROLLER = [
    "...........",
    "...........",
    "...........",
    ".GGG...GGG.",
    "GGGGGGGGGGG",
    "GGWGGGGGRGG",
    "GWWWGGGRGRG",
    "GGWGGGGGRGG",
    "GGGGGGGGGGG",
    "GGG.....GGG",
    "GG.......GG",
    "...........",
    "...........",
    "...........",
    "...........",
    "...........",
]

FONT = {
    "P": ["XXXX.", "X...X", "X...X", "XXXX.", "X....", "X....", "X...."],
    "L": ["X....", "X....", "X....", "X....", "X....", "X....", "XXXXX"],
    "A": [".XXX.", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
    "Y": ["X...X", "X...X", ".X.X.", "..X..", "..X..", "..X..", "..X.."],
}


def pixel_image(rows, palette, name):
    img = Image.new("RGB", (len(rows[0]), len(rows)))
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            img.putpixel((c, r), palette[ch])
    img.save(os.path.join(HERE, f"{name}.png"))
    img.resize((img.width * 32, img.height * 32), Image.NEAREST).save(os.path.join(HERE, f"{name}_preview.png"))


def overlay(text, name, panel_mm=(65.5, 90.9), px_per_mm=10, letter_px_mm=2.4, centre_mm=(32.75, 17.0)):
    """Lettering laid out at real size on a canvas the same shape as the tile panel."""
    w, h = int(panel_mm[0] * px_per_mm), int(panel_mm[1] * px_per_mm)
    img = Image.new("L", (w, h), 0)
    step = letter_px_mm * px_per_mm
    grow = 1.0                       # squares overlap slightly so diagonal pixels join
    width = (len(text) * 6 - 1) * step
    x0 = centre_mm[0] * px_per_mm - width / 2
    y0 = h - centre_mm[1] * px_per_mm - 3.5 * step
    for i, ch in enumerate(text):
        for r, row in enumerate(FONT[ch]):
            for c, v in enumerate(row):
                if v == "X":
                    x = x0 + (i * 6 + c) * step
                    y = y0 + r * step
                    for yy in range(int(y - grow), int(y + step + grow)):
                        for xx in range(int(x - grow), int(x + step + grow)):
                            if 0 <= xx < w and 0 <= yy < h:
                                img.putpixel((xx, yy), 255)
    img.save(os.path.join(HERE, f"{name}.png"))


if __name__ == "__main__":
    os.makedirs(HERE, exist_ok=True)
    pixel_image(CONTROLLER, CONTROLLER_PALETTE, "controller_11x16")
    overlay("PLAY", "play_overlay")
    print("wrote", sorted(os.listdir(HERE)))
