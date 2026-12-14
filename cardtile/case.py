"""Parametric two-piece card case: a base tray with a step-down lip and a lid that slides over the lip.

Both parts print open side up with no supports. The lid's top and the base's bottom are flat panels for a tile.

             lid (printed upside down, top face on the plate)
   ┌──────────────────────┐  <- top (decorated panel)
   │  ┌────────────────┐  │
   │  │   ┌────────┐   │  │  <- lip of the base slides inside the lid
   └──┤   │  cards │   ├──┘  <- lid rim rests on the step
      │   │        │   │
      └───┴────────┴───┘     <- base floor (decorated panel underneath)
"""
import json
import os
from dataclasses import asdict, dataclass

from shapely import affinity

from .geometry import difference, extrude, rounded_rect, union

CARD_SIZES = {
    "poker": (63.5, 88.9),     # most playing cards and many game cards
    "bridge": (57.2, 88.9),
    "tarot": (70.0, 120.0),
    "mini": (44.0, 63.5),
}


@dataclass
class CaseParams:
    card_w: float = 63.5
    card_l: float = 88.9
    deck_t: float = 20.0       # height of the card stack
    clearance: float = 0.8     # gap around the cards on each side
    wall: float = 3.2          # outer wall; the lip and lid wall are each about half of it
    floor: float = 2.0
    top: float = 2.0
    lid_h: float = 14.0
    lip_h: float = 10.0
    fit: float = 0.2           # gap between lip and lid (raise if the lid is too tight)
    radius: float = 4.0
    panel_margin: float = 3.0  # tile is this much smaller than the case on each side

    @property
    def outer(self):
        return self.card_w + 2 * (self.clearance + self.wall), self.card_l + 2 * (self.clearance + self.wall)

    @property
    def base_h(self):
        h = self.floor + self.deck_t + 0.6 + self.lip_h - (self.lid_h - self.top)
        return max(h, self.floor + self.lip_h + 2.0)

    @property
    def panel(self):
        W, L = self.outer
        m = self.panel_margin
        return W - 2 * m, L - 2 * m, max(self.radius - m, 1.0)


def build(p: CaseParams):
    if p.lip_h > p.lid_h - p.top - 0.5:
        raise SystemExit("lip_h must be at least 0.5 mm less than the lid's inside depth (lid_h - top)")
    W, L = p.outer
    step = p.wall / 2
    outer = rounded_rect(W, L, p.radius)
    lip = affinity.translate(rounded_rect(W - 2 * step, L - 2 * step, max(p.radius - step, 0.5)), step, step)
    cavity = affinity.translate(
        rounded_rect(W - 2 * p.wall, L - 2 * p.wall, max(p.radius - p.wall, 0.5)), p.wall, p.wall)

    shoulder = p.base_h - p.lip_h
    base = union(extrude(outer, 0, shoulder) + extrude(lip, shoulder - 0.01, p.base_h))
    base = difference(base, extrude(cavity, p.floor, p.base_h + 1))

    lid = union(extrude(outer, 0, p.lid_h))
    lid = difference(lid, extrude(lip.buffer(p.fit, join_style=1), p.top, p.lid_h + 1))
    return base, lid


def write(p: CaseParams, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    base, lid = build(p)
    base.export(os.path.join(out_dir, "base.stl"))
    lid.export(os.path.join(out_dir, "lid.stl"))
    W, L = p.outer
    pw, pl, pr = p.panel
    info = {"params": asdict(p), "outer": [W, L], "base_h": p.base_h,
            "panel": {"width": pw, "height": pl, "radius": pr},
            "inside_height": p.base_h - p.lip_h + p.lid_h - p.top - p.floor}
    with open(os.path.join(out_dir, "case.json"), "w") as f:
        json.dump(info, f, indent=2)
    print(f"case outer {W:.1f} x {L:.1f} mm, base {p.base_h:.1f} mm + lid {p.lid_h:.1f} mm, "
          f"room for a {info['inside_height']:.1f} mm stack; tile panel {pw:.1f} x {pl:.1f} mm")
    return info
