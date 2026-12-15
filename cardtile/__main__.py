"""cardtile: decorative tiles for card cases.

  python -m cardtile stencil  art.png  --panel cases/clip_box/case.json --rotate 90 -o out/art_tile \
                              --accent art_accent.png --accent-colour "#ffc107"
  python -m cardtile pixel    pixels.png --panel cases/clip_box/case.json -o out/pixel_tile
  python -m cardtile project  --case cases/clip_box --lid-tile out/art_tile --base-tile out/art_tile -o art_box.3mf
  python -m cardtile render   --case cases/clip_box --lid-tile out/art_tile -o out/art_preview --video
  python -m cardtile case     -o out/case --cards tarot --deck 25      (simple case for other card sizes)

Panel size for stencil/pixel: --panel case.json | --size 92x61 --radius 3 | --from-stl lid.stl --face bottom
"""
import argparse
import json
import os
import sys

from . import builtin as builtin_mod
from . import case as case_mod
from . import pixel as pixel_mod
from . import project as project_mod
from . import render as render_mod
from . import stencil as stencil_mod
from .geometry import panel_from_stl, rounded_rect
from .tile import normalise_hex, parse_slot_overrides, write_tile


def add_panel_args(p):
    g = p.add_argument_group("panel (pick one)")
    g.add_argument("--panel", help="case.json written by the 'case' command")
    g.add_argument("--size", help="panel size in mm, e.g. 92x61")
    g.add_argument("--radius", type=float, default=1.0, help="corner radius for --size (mm)")
    g.add_argument("--from-stl", help="find the largest flat face of this STL (any case lid or base)")
    g.add_argument("--face", choices=["bottom", "top"], default="bottom",
                   help="which side of --from-stl is decorated (bottom = the face on the build plate)")
    g.add_argument("--stl-margin", type=float, default=2.0, help="shrink the face found in --from-stl by this (mm)")
    g.add_argument("--rotate-panel", action="store_true", help="swap panel width and height (portrait <-> landscape)")


def add_art_args(p):
    g = p.add_argument_group("which pieces get art")
    g.add_argument("--art", help="tile folder to put on the box")
    g.add_argument("--on", choices=["top", "both"], default="top",
                   help="with --art: the lid only (default), or the lid and under the base")
    g.add_argument("--lid-tile", help="tile for the lid (instead of --art)")
    g.add_argument("--base-tile", help="tile for under the base; can differ from the lid's")


def get_panel(a):
    if a.panel:
        with open(a.panel) as f:
            info = json.load(f)["panel"]
        w, h, r = info["width"], info["height"], info["radius"]
    elif a.size:
        w, h = (float(v) for v in a.size.lower().split("x"))
        r = a.radius
    elif a.from_stl:
        panel = panel_from_stl(a.from_stl, a.face, a.stl_margin)
        if a.rotate_panel:
            from shapely import affinity
            panel = affinity.rotate(panel, 90, origin=(0, 0))
            minx, miny, _, _ = panel.bounds
            panel = affinity.translate(panel, -minx, -miny)
        return panel
    else:
        sys.exit("give the tile size with --panel, --size or --from-stl")
    if a.rotate_panel:
        w, h = h, w
    return rounded_rect(w, h, r)


def cmd_case(a):
    w, l = case_mod.CARD_SIZES[a.cards] if a.cards else (a.card_w, a.card_l)
    p = case_mod.CaseParams(card_w=w, card_l=l, deck_t=a.deck, clearance=a.clearance, fit=a.fit,
                            wall=a.wall, lid_h=a.lid_h, lip_h=a.lip_h, radius=a.corner)
    case_mod.write(p, a.out)


def cmd_stencil(a):
    panel = get_panel(a)
    plate, raised, accent, _ = stencil_mod.build(
        a.image, panel, plate_t=a.plate_t, art_h=a.art_h, accent=a.accent, accent_h=a.accent_h, margin=a.margin,
        mode=a.mode, threshold=a.threshold, invert=a.invert, rotate=a.rotate, thicken=a.thicken, crop=not a.no_crop)
    parts = [(a.plate_slot, normalise_hex(a.plate_colour), plate), (a.art_slot, normalise_hex(a.art_colour), raised)]
    extra = {"kind": "stencil", "source": os.path.basename(a.image)}
    if accent is not None:
        parts.append((a.accent_slot, normalise_hex(a.accent_colour), accent))
        extra["accent"] = os.path.basename(a.accent)
    write_tile(a.out, a.name, parts, panel, extra)


def cmd_pixel(a):
    panel = get_panel(a)
    heights = {normalise_hex(k): float(v) for k, v in (h.split("=") for h in (a.height or []))}
    parts, info = pixel_mod.build(
        a.image, panel, plate_t=a.plate_t, slot_overrides=parse_slot_overrides(a.slot), heights=heights,
        default_height=a.default_height, texture_levels=tuple(float(v) for v in a.texture_levels.split(",")),
        texture=not a.no_texture, seed=a.seed, max_colours=a.max_colours, overlay=a.overlay,
        overlay_colour=normalise_hex(a.overlay_colour), overlay_height=a.overlay_height)
    write_tile(a.out, a.name, parts, panel, {"kind": "pixel", "source": os.path.basename(a.image), **info})


def resolve_art(a):
    """--art TILE --on top|both is shorthand for --lid-tile TILE (and --base-tile TILE)."""
    if a.art:
        a.lid_tile = a.lid_tile or a.art
        if a.on == "both":
            a.base_tile = a.base_tile or a.art


def cmd_project(a):
    import trimesh
    resolve_art(a)
    objects = []
    if a.case:
        for part, pieces in builtin_mod.case_parts(a.case, a.case_slot).items():
            objects.append((part, [(part if len(pieces) == 1 else f"{part}_slot{slot}", mesh, slot)
                                   for mesh, slot, _ in pieces]))
    for label, tile_dir in (("lid_tile", a.lid_tile), ("base_tile", a.base_tile)):
        if tile_dir:
            objects.append(project_mod.tile_parts(tile_dir, label))
    for i, tile_dir in enumerate(a.tile or []):
        objects.append(project_mod.tile_parts(tile_dir, f"tile_{i + 1}"))
    project_mod.build(a.out, objects, bed=a.bed)


def cmd_inlay(a):
    resolve_art(a)
    if not (a.lid_tile or a.base_tile):
        sys.exit("give --art (with --on top|both), or --lid-tile / --base-tile")
    listing = builtin_mod.inlay(a.case, a.out, a.lid_tile, a.base_tile, depth=a.depth, case_slot=a.case_slot,
                                case_colour=normalise_hex(a.case_colour))
    for name, entries in listing.items():
        print(f"{name}: " + ", ".join(f"slot {e['slot']} {e['colour']}" for e in entries) +
              ("" if all(e["watertight"] for e in entries) else "  (WARNING: a part is not watertight)"))
    print("wrote", os.path.join(a.out, "case.json"))


def cmd_texture(a):
    palette = []
    for item in a.colour:
        colour, rest = item.split("=")
        slot, _, weight = rest.partition(":")
        palette.append((normalise_hex(colour), int(slot), float(weight or 1)))
    only = a.parts.split(",") if a.parts else None
    listing, swaps = builtin_mod.texture(a.case, a.out, palette, cell=a.cell, seed=a.seed, only=only,
                                         case_slot=a.case_slot)
    for name, entries in listing.items():
        print(f"{name}: {len(entries)} colours" +
              ("" if all(e["watertight"] for e in entries) else "  (WARNING: a part is not watertight)"))
    print(f"about {swaps} filament changes with every part on one plate at 0.2 mm layers "
          "(each layer changes colour once per colour it uses)")
    print("wrote", os.path.join(a.out, "case.json"))


def cmd_relief(a):
    levels = tuple(float(v) for v in a.levels.split(","))
    palette = []
    for item in a.colour or []:
        colour, rest = item.split("=")
        slot, _, weight = rest.partition(":")
        palette.append((normalise_hex(colour), int(slot), float(weight or 1)))
    listing, blocks = builtin_mod.relief(a.case, a.out, only=a.parts.split(","), cell=a.cell, levels=levels,
                                         weights=(1,) * len(levels), margin=a.margin, rim=a.rim, seed=a.seed,
                                         case_slot=a.case_slot, case_colour=normalise_hex(a.case_colour),
                                         underside=[p for p in a.underside.split(",") if p],
                                         palette=palette or None)
    for name, entries in listing.items():
        note = f", {blocks[name]} raised blocks" if name in blocks else ""
        print(f"{name}: {len(entries)} colour(s){note}" +
              ("" if all(e["watertight"] for e in entries) else "  (WARNING: a part is not watertight)"))
    print("wrote", os.path.join(a.out, "case.json"))


def cmd_render(a):
    resolve_art(a)
    if a.case:
        parts = render_mod.assemble_case(a.case, a.lid_tile, a.base_tile, normalise_hex(a.case_colour))
    elif a.tile:
        parts = render_mod.load_tile(a.tile)
    else:
        sys.exit("give --case (with optional --lid-tile/--base-tile) or --tile")
    for path in render_mod.stills(parts, a.out):
        print("wrote", path)
    if a.video:
        render_mod.turntable(parts, a.out + ".mp4", frames=a.frames)
        print("wrote", a.out + ".mp4")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cardtile", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("case", help="generate a two-piece card case (base + slide-on lid)")
    c.add_argument("-o", "--out", required=True)
    c.add_argument("--cards", choices=sorted(case_mod.CARD_SIZES), help="preset card size")
    c.add_argument("--card-w", type=float, default=63.5)
    c.add_argument("--card-l", type=float, default=88.9)
    c.add_argument("--deck", type=float, default=20.0, help="height of the card stack (mm)")
    c.add_argument("--clearance", type=float, default=0.8)
    c.add_argument("--fit", type=float, default=0.2, help="lid-to-lip gap; raise to 0.3 if the lid is too tight")
    c.add_argument("--wall", type=float, default=3.2)
    c.add_argument("--lid-h", type=float, default=14.0)
    c.add_argument("--lip-h", type=float, default=10.0)
    c.add_argument("--corner", type=float, default=4.0)
    c.set_defaults(fn=cmd_case)

    s = sub.add_parser("stencil", help="black/white graphic -> raised tile, optional accent colour")
    s.add_argument("image")
    s.add_argument("-o", "--out", required=True)
    s.add_argument("--name", default="tile")
    add_panel_args(s)
    s.add_argument("--plate-colour", default="#1a1a1a")
    s.add_argument("--art-colour", default="#f5f5f5")
    s.add_argument("--plate-slot", type=int, default=2)
    s.add_argument("--art-slot", type=int, default=3)
    s.add_argument("--plate-t", type=float, default=1.0)
    s.add_argument("--art-h", type=float, default=0.8, help="how far the art stands above the plate")
    s.add_argument("--margin", type=float, default=0.6, help="space between art and tile edge (mm)")
    s.add_argument("--mode", choices=["contain", "stretch"], default="contain")
    s.add_argument("--threshold", type=int, default=128)
    s.add_argument("--invert", action="store_true", help="raise the dark parts instead of the light parts")
    s.add_argument("--rotate", type=int, default=0, choices=[0, 90, 180, 270])
    s.add_argument("--no-crop", action="store_true",
                   help="keep the whole canvas (draw it at panel proportions; use with --mode stretch --margin 0)")
    s.add_argument("--thicken", type=float, default=0.0,
                   help="widen white lines by this many mm (0.2-0.3 helps thin details print)")
    s.add_argument("--accent", help="mask image, same picture size: art under its white areas gets the accent colour")
    s.add_argument("--accent-colour", default="#ffc107")
    s.add_argument("--accent-slot", type=int, default=4)
    s.add_argument("--accent-h", type=float, help="accent height above the plate (default: same as --art-h)")
    s.set_defaults(fn=cmd_stencil)

    x = sub.add_parser("pixel", help="pixel art -> multi-height block tile (up to 4 colours)")
    x.add_argument("image", help="small PNG, one pixel per block (e.g. 11 x 16)")
    x.add_argument("-o", "--out", required=True)
    x.add_argument("--name", default="tile")
    add_panel_args(x)
    x.add_argument("--slot", action="append", help='pin a colour to an AMS slot, e.g. --slot "#3fa34d=1"')
    x.add_argument("--height", action="append", help='block height for a colour, e.g. --height "#d32f2f=2.0"')
    x.add_argument("--default-height", type=float, default=1.4, help="height of non-background colours")
    x.add_argument("--texture-levels", default="0.6,1.2,1.8", help="random heights for the background colour")
    x.add_argument("--no-texture", action="store_true", help="flat background instead of random heights")
    x.add_argument("--seed", type=int, default=7)
    x.add_argument("--plate-t", type=float, default=0.8)
    x.add_argument("--max-colours", type=int, help="reduce the image to this many colours first")
    x.add_argument("--overlay", help="optional full-panel B/W image (white = raised), e.g. lettering")
    x.add_argument("--overlay-colour", default="#ffffff")
    x.add_argument("--overlay-height", type=float, default=2.6)
    x.set_defaults(fn=cmd_pixel)

    j = sub.add_parser("project", help="lay case + tiles out on one plate as a slot-mapped 3MF")
    j.add_argument("-o", "--out", required=True)
    j.add_argument("--case", help="case folder with a case.json: cases/clip_box, or one written by 'case'")
    j.add_argument("--case-slot", type=int, default=4)
    add_art_args(j)
    j.add_argument("--tile", action="append", help="extra tile folders")
    j.add_argument("--bed", type=float, default=256.0)
    j.set_defaults(fn=cmd_project)

    n = sub.add_parser("inlay", help="build a tile's design into the lid (and base) itself: flush, no glue")
    n.add_argument("-o", "--out", required=True, help="new case folder")
    n.add_argument("--case", required=True, help="case folder with lid_panel_min in its case.json (e.g. cases/clip_box)")
    n.add_argument("--case-slot", type=int, default=1)
    n.add_argument("--case-colour", default="#9e9e9e")
    n.add_argument("--depth", type=float, default=0.6, help="how deep the design goes into the face (mm)")
    add_art_args(n)
    n.set_defaults(fn=cmd_inlay)

    x = sub.add_parser("texture", help="split every box part into random coloured cubes (block look)")
    x.add_argument("-o", "--out", required=True, help="new case folder")
    x.add_argument("--case", required=True)
    x.add_argument("--colour", action="append", required=True,
                   help='"#hex=SLOT[:WEIGHT]", repeat for each colour, e.g. --colour "#4caf50=1:3"')
    x.add_argument("--cell", type=float, default=4.0, help="cube size (mm)")
    x.add_argument("--seed", type=int, default=3)
    x.add_argument("--parts", help="comma list of parts to texture (default: all)")
    x.add_argument("--case-slot", type=int, default=1, help="slot of the plain body that gets textured")
    x.set_defaults(fn=cmd_texture)

    e = sub.add_parser("relief", help="raise random-height blocks on the box's flat side walls")
    e.add_argument("-o", "--out", required=True, help="new case folder")
    e.add_argument("--case", required=True)
    e.add_argument("--parts", default="lid,base", help="comma list of parts (default: lid,base)")
    e.add_argument("--cell", type=float, default=5.0, help="block size (mm)")
    e.add_argument("--levels", default="0.4,0.8,1.2", help="block heights out from the wall (mm)")
    e.add_argument("--margin", type=float, default=2.0, help="keep this far from hinges, clips and tabs (mm)")
    e.add_argument("--underside", default="base",
                   help="parts that also get blocks sunk into the face on the build plate (\"\" for none)")
    e.add_argument("--rim", type=float, default=1.5, help="keep this far from the wall's edges (mm)")
    e.add_argument("--colour", action="append",
                   help='paint each square one colour, "#hex=SLOT[:WEIGHT]", repeat per colour. '
                        'Omit for a single-colour box (shape only, no extra filament)')
    e.add_argument("--seed", type=int, default=7)
    e.add_argument("--case-slot", type=int, default=1)
    e.add_argument("--case-colour", default="#9e9e9e")
    e.set_defaults(fn=cmd_relief)

    r = sub.add_parser("render", help="preview stills (and an MP4 with --video)")
    r.add_argument("-o", "--out", required=True, help="output prefix, e.g. out/preview")
    r.add_argument("--case")
    add_art_args(r)
    r.add_argument("--tile", help="render a tile on its own")
    r.add_argument("--case-colour", default="#9e9e9e")
    r.add_argument("--video", action="store_true")
    r.add_argument("--frames", type=int, default=240)
    r.set_defaults(fn=cmd_render)

    a = ap.parse_args(argv)
    if getattr(a, "out", None) and a.cmd in ("render",):
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    a.fn(a)


if __name__ == "__main__":
    main()
