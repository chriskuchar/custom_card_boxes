# custom_card_boxes

**Put any graphic on any 3D-printed card case.** Turn a picture or pixel art into a thin multi-colour tile that
prints flat with no supports and glues onto the lid and base. The case is never modified, so the cards still fit
and the hinges and latches still work.

<p align="center">
  <img src="examples/output/previews/action_figure_case.gif" width="19%" alt="action figure case">
  <img src="examples/output/previews/basketball_case.gif" width="19%" alt="basketball case">
  <img src="examples/output/previews/gsp_dog_case.gif" width="19%" alt="German Shorthaired Pointer case">
  <img src="examples/output/previews/king_card_case.gif" width="19%" alt="king card case">
  <img src="examples/output/previews/controller_case.gif" width="19%" alt="game controller case">
</p>

<p align="center"><img src="examples/output/tiles_sheet.png" alt="the five example tiles"></p>

- **Any graphic:** black/white art becomes raised two-colour *stencil* tiles. Pixel art becomes *block* tiles with
  up to 4 colours, random block heights and raised lettering.
- **Any card case:** use the included parametric case (poker, bridge, tarot, mini or a custom size), type in your
  case's panel size, or point it at your case's STL and it finds the flat face for you.
- **Colours already mapped:** the 3MF files load in Bambu Studio and OrcaSlicer with every part already on its
  AMS slot.
- **By hand or automated:** [docs/BY_HAND.md](docs/BY_HAND.md) walks through the whole process with free tools
  (Inkscape, a slicer, Tinkercad). [docs/SCRIPTS.md](docs/SCRIPTS.md) does each step in one command.

---

## The examples

All five use the same poker-size case from this repo (71.5 x 96.9 mm, room for a 20 mm stack of cards), and
all the artwork is original and **public domain (CC0)**. Each has a ready-to-print project: case, lid tile and
base tile on one plate, colours assigned.

| | Example | Style | AMS slots | Print it |
|---|---|---|---|---|
| <img src="examples/output/previews/action_figure_case_top.png" width="220"> | **Action figure**: an original jointed toy hero on a display stand | stencil, panel found from the lid STL | 1 case · 2 slate plate · 3 yellow art | [`action_figure_case_project.3mf`](examples/output/action_figure_case_project.3mf) |
| <img src="examples/output/previews/basketball_case_top.png" width="220"> | **Basketball player**: mid-dunk with motion lines and a netted hoop | stencil, `--thicken 0.25` for the net | 1 case · 2 black plate · 3 orange art | [`basketball_case_project.3mf`](examples/output/basketball_case_project.3mf) |
| <img src="examples/output/previews/gsp_dog_case_top.png" width="220"> | **German Shorthaired Pointer**: on point in tall grass, birds taking off | stencil | 1 case · 2 liver-brown plate · 3 white art | [`gsp_dog_case_project.3mf`](examples/output/gsp_dog_case_project.3mf) |
| <img src="examples/output/previews/king_card_case_top.png" width="220"> | **King face card**: a double-ended court card with corner indices | stencil, `--thicken 0.2` for the robe pattern | 1 case · 2 red plate · 3 white art | [`king_card_case_project.3mf`](examples/output/king_card_case_project.3mf) |
| <img src="examples/output/previews/controller_case_top.png" width="220"> | **Game controller**: 11 x 16 pixel art with raised "PLAY" | pixel blocks + lettering overlay | 1 teal · 2 charcoal · 3 white · 4 red | [`controller_case_project.3mf`](examples/output/controller_case_project.3mf) |

Each example also has its tile on its own (`examples/output/<name>/<name>.3mf` plus one STL per colour), top,
bottom and top-down previews, and an 8-second turntable video in `examples/output/previews/`.

<details>
<summary>The source images (examples/images)</summary>

| Action figure | Basketball | GSP | King | Controller |
|---|---|---|---|---|
| <img src="examples/images/action_figure_stencil.jpg" width="150"> | <img src="examples/images/basketball_player_stencil.jpg" width="150"> | <img src="examples/images/gsp_dog_stencil.jpg" width="150"> | <img src="examples/images/king_card_stencil.jpg" width="150"> | <img src="examples/images/controller_11x16_preview.png" width="150"> |

</details>

---

## Quick start

```bash
git clone https://github.com/chriskuchar/custom_card_boxes.git
cd custom_card_boxes
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

# a case for poker-size cards, then your art on it
python -m cardtile case    -o out/case --cards poker --deck 20
python -m cardtile stencil my_art.png -o out/my_tile --panel out/case/case.json --thicken 0.2
python -m cardtile project -o my_case.3mf --case out/case --case-slot 1 --lid-tile out/my_tile --base-tile out/my_tile
python -m cardtile render  -o out/my_preview --case out/case --lid-tile out/my_tile --video
```

Open `my_case.3mf` in Bambu Studio or OrcaSlicer, check the filaments in the left panel match your AMS, and
slice. Print the tiles flat side down with no supports, then glue them on (gel CA or epoxy).

**Already have a case?** Skip `case` and give the tile size directly:

```bash
python -m cardtile stencil my_art.png -o out/my_tile --size 92x61 --radius 1.5        # measured panel
python -m cardtile stencil my_art.png -o out/my_tile --from-stl lid.stl --face bottom  # read from the STL
```

**Pixel art?** Draw it at about 6 mm per pixel for your panel (11 x 16 for poker cards), with at most 4 colours:

```bash
python -m cardtile pixel sprite.png -o out/sprite --panel out/case/case.json --overlay lettering.png
```

Rebuild every example (about 2 minutes on 20 cores): `PY=.venv/bin/python examples/build_all.sh`

---

## How it works

<p align="center"><img src="examples/output/cases_sheet.png" width="80%" alt="all five cases"></p>

```
   raised art / blocks      ▄▄ ▄▄▄   ▄ ▄▄     <- up to 3.4 mm, prints straight up, no supports
   backing plate            ██████████████     <- 0.8-1.0 mm
   ───────────── glue ───────────────────
   case lid (never changed) ████████████████
```

1. **Panel.** Find the flat area on the lid and base: from `case.json`, a typed size, or the largest flat face of
   the STL, shrunk 2-3 mm.
2. **Graphic → shapes.** Threshold and trace the outlines (stencil), or turn each pixel into a block (pixel art).
3. **Shapes → solids.** Extrude the plate and the raised parts, joined per colour into watertight meshes with
   `manifold3d`.
4. **Slots.** Each colour is a separate part tagged with its AMS slot in the 3MF.

Full details: [docs/SCRIPTS.md](docs/SCRIPTS.md). Doing it by hand: [docs/BY_HAND.md](docs/BY_HAND.md).

## Repo layout

```
cardtile/            the Python package (python -m cardtile ...)
  case.py              parametric two-piece card case
  stencil.py           B/W image -> traced, raised two-colour tile
  pixel.py             pixel art -> multi-height block tile + lettering overlay
  geometry.py          extrusion, manifold booleans, find-the-flat-face-of-any-STL
  bambu_3mf.py         3MF writer with per-part AMS slots
  project.py, render.py  plate layout; software renderer for stills + turntables
docs/BY_HAND.md      step-by-step by hand: measuring, Inkscape, slicer, printing, gluing
docs/SCRIPTS.md      every command and option, and how each step works
examples/            images (CC0), build_all.sh, and output/ with every generated file
```

## Licence and artwork

Code: [MIT](LICENSE). Example images and generated models: [CC0](examples/images/README.md).

Only put artwork on your tiles that you have the rights to use: your own art, public domain, or properly licensed.
Characters, team logos and brand marks belong to their owners. If you decorate a case designed by someone else,
check that case's licence before sharing the result.
