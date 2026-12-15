"""Give the two DOS cards different faces, traced from the same drawing as the outlines.

Back card (left) is the box colour, front card (right) is the starburst colour, so the
print stays at 4 filaments. The white outline and the "2" are taller, so they stay on top.
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cardtile.geometry import extrude, rounded_rect, union
from cardtile.stencil import art_geometry
from cardtile.tile import write_tile
from examples.make_example_images import LOGO_PX, _canvas

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMG = os.path.join(HERE, "images")
TILE = os.path.join(HERE, "output", "dos")

# Same centres, angles and size as _card() in make_example_images.dos_logo.
CARDS = [
    (1, "#ffd600", (13.5, 31.0), 14),   # back card, same yellow as the box
    (4, "#ff6d00", (22.5, 30.0), -8),   # front card, same orange as the starburst
]


def face_mask(centre, angle):
    """The card's filled face, pasted exactly where _card() punches it out of the logo."""
    w, h = 14 * LOGO_PX, 21 * LOGO_PX
    face = Image.new("L", (w + 40, h + 40), 0)
    ImageDraw.Draw(face).rounded_rectangle([20, 20, 20 + w, 20 + h], radius=2.2 * LOGO_PX, fill=255)
    face = face.rotate(angle, resample=Image.BICUBIC, expand=True).point(lambda v: 255 if v > 128 else 0)
    canvas = _canvas()
    pos = (int(centre[0] * LOGO_PX - face.width / 2), int(centre[1] * LOGO_PX - face.height / 2))
    canvas.paste(255, pos, face)
    return canvas


def main():
    from cardtile.stencil import build
    panel = rounded_rect(92, 61, 3)
    plate, raised, accent, _ = build(
        os.path.join(IMG, "dos_stencil.png"), panel, plate_t=1.0, art_h=0.8,
        accent=os.path.join(IMG, "dos_accent.png"), margin=0, mode="stretch", crop=False)
    parts = {2: ("#0d47a1", plate), 3: ("#fafafa", raised), 4: ("#ff6d00", accent)}
    for slot, colour, centre, angle in CARDS:
        mask = os.path.join(IMG, f"dos_card_slot{slot}.png")
        face_mask(centre, angle).save(mask)
        geom = art_geometry(mask, panel, margin=0, mode="stretch", crop=False)
        solid = union(extrude(geom, 1.0, 1.45))
        if slot in parts:
            parts[slot] = (parts[slot][0], union([parts[slot][1], solid]))
        else:
            parts[slot] = (colour, solid)
    write_tile(TILE, "dos", [(s, c, m) for s, (c, m) in sorted(parts.items())], panel,
               {"kind": "stencil", "source": "dos_stencil.png", "accent": "dos_accent.png",
                "cards": "back yellow, front orange"})


if __name__ == "__main__":
    main()
