# `cardtile` command reference and how it works

```bash
pip install -r requirements.txt
python -m cardtile <command> --help
```

Five commands: **case**, **stencil**, **pixel**, **project** and **render**. Every command writes plain STL files
plus JSON describing what it made, so the commands chain together, and you can still use any one of them on its
own.

---

## `case`: a two-piece card case

```bash
python -m cardtile case -o out/case --cards poker --deck 20
python -m cardtile case -o out/tarot --card-w 70 --card-l 120 --deck 35 --fit 0.25
```

| Option | Default | Meaning |
|---|---|---|
| `--cards` | – | preset: `poker` 63.5x88.9, `bridge` 57.2x88.9, `tarot` 70x120, `mini` 44x63.5 |
| `--card-w`, `--card-l` | 63.5, 88.9 | card size if there's no preset (mm) |
| `--deck` | 20 | height of the card stack (about 0.3 mm per card) |
| `--clearance` | 0.8 | gap around the cards on each side |
| `--fit` | 0.2 | gap between the base's lip and the lid; 0.3 is looser |
| `--wall` | 3.2 | outer wall; the lip and lid walls are each about half |
| `--lid-h`, `--lip-h` | 14, 10 | lid height, and how far the lip slides into it |
| `--corner` | 4 | outer corner radius |

How it works: the base is a tray whose top 10 mm steps in by half the wall thickness (the lip). The lid is a
tray the same outer size whose cavity is the lip plus `--fit`, so it slides over the lip and rests on the step.
Heights are worked out so the closed case holds `--deck` + 0.6 mm of cards. Both parts print **open side up,
with no supports**. The lid's top and the base's bottom sit on the build plate and are perfectly flat panels.
Outputs: `base.stl`, `lid.stl`, and `case.json`, which includes `panel` (the tile size: outer size minus 3 mm on
each side).

---

## `stencil`: any black/white picture → raised two-colour tile

```bash
python -m cardtile stencil art.png -o out/art_tile --panel out/case/case.json
python -m cardtile stencil art.png -o out/art_tile --size 92x61 --radius 1.5          # any case: type the panel size
python -m cardtile stencil art.png -o out/art_tile --from-stl someones_lid.stl --face bottom --stl-margin 2
```

| Option | Default | Meaning |
|---|---|---|
| `--panel` / `--size WxH --radius R` / `--from-stl` | – | tile outline (see *Any case* below) |
| `--plate-colour`, `--art-colour` | `#1a1a1a`, `#f5f5f5` | preview colours (and the colour names in the file names) |
| `--plate-slot`, `--art-slot` | 2, 3 | AMS slot for each part |
| `--plate-t`, `--art-h` | 1.0, 0.8 | plate thickness; how far the art stands above it |
| `--thicken` | 0 | widen every white line (mm); 0.1-0.3 rescues hairlines |
| `--margin` | 0.6 | art-to-edge margin |
| `--mode` | contain | `contain` keeps proportions; `stretch` fills the panel |
| `--rotate` | 0 | rotate the art 90/180/270 (e.g. portrait art on a landscape lid) |
| `--invert` | off | raise the dark parts instead of the light parts |
| `--threshold` | 128 | grey level splitting light from dark |

How it works:
1. The image is converted to grey (transparent counts as dark), thresholded, and cleared of specks of 20 px or
   less. It's cropped to its content, then rotated if asked.
2. `skimage.measure.find_contours` traces every boundary. The contours are combined with an even-odd rule (each
   one is XORed in), so outlines inside outlines become holes: eyes, letters, the inside of a frame.
3. The shapes are scaled into the panel, thickened if asked, simplified to 0.04 mm, clipped just inside the panel,
   and pieces under 0.25 mm² are dropped as too small to print.
4. The plate is extruded from 0 to `plate-t`, and the art from `plate-t` to `plate-t + art-h`. Each part is joined
   into one watertight solid with `manifold3d`.

---

## `pixel`: pixel art → multi-height block tile (up to 4 colours)

```bash
python -m cardtile pixel sprite_11x16.png -o out/sprite --panel out/case/case.json \
    --slot "#00897b=1" --height "#37474f=2.0" --overlay lettering.png --overlay-colour "#fafafa"
```

| Option | Default | Meaning |
|---|---|---|
| `--slot "#hex=N"` | by frequency | pin a colour to an AMS slot (repeat it) |
| `--height "#hex=H"` | – | block height above the plate for a colour (repeat it) |
| `--default-height` | 1.4 | height of colours without `--height` (other than the background) |
| `--texture-levels` | 0.6,1.2,1.8 | random heights for the background colour |
| `--no-texture` | off | flat background |
| `--seed` | 7 | change it for a different random pattern |
| `--plate-t` | 0.8 | backing plate thickness (in the background colour) |
| `--max-colours` | – | reduce a photo or detailed image to N colours first |
| `--overlay`, `--overlay-colour`, `--overlay-height` | –, `#ffffff`, 2.6 | finer raised layer (lettering) |

How it works: each image pixel becomes a cell (panel width / columns by panel height / rows). The most common
colour is the background: it forms the plate, and each of its cells gets a random height from `--texture-levels`.
The four corner cells always get the tallest level, so the case sits level on a base tile. Cells are grouped by
colour and height, grown 0.02 mm so blocks touching only at a corner overlap (otherwise the mesh has
non-manifold edges), extruded, and joined per colour. The overlay image covers the **whole panel** (draw it at
panel proportions). Its white areas are cut out of the blocks and extruded up to `--overlay-height` in the
overlay colour. More than four distinct colours stops with an error, because a 4-slot AMS holds 4.

---

## `project`: one plate, every part already on its AMS slot

```bash
python -m cardtile project -o my_case.3mf --case out/case --case-slot 1 --lid-tile out/t --base-tile out/t
```

This lays the lid, base and tiles out on a 256 mm plate (`--bed 180` for an A1 mini; if it doesn't fit, press
Arrange in the slicer). It writes a 3MF where every part carries its filament slot in
`Metadata/model_settings.config`. This was checked by loading and re-exporting the files with Bambu Studio 2.9
(`bambu-studio --export-3mf`): all slots were kept.
Each tile folder also has its own `<name>.3mf` with the slots set.

---

## `render`: previews without a GPU

```bash
python -m cardtile render -o out/preview --case out/case --lid-tile out/t --base-tile out/t --case-colour "#90a4ae" --video
python -m cardtile render -o out/tile_preview --tile out/t
```

This writes `_top.png`, `_bottom.png` and `_topdown.png`, plus an 8-second turntable MP4 with `--video`. The
renderer is a small numpy depth-buffer renderer (back faces skipped, two lights plus a camera light, rendered at
2x and scaled down) that runs on every CPU core and encodes with `imageio-ffmpeg`. Case assembly only works for
cases made by `cardtile case`. For other cases, render the tile on its own.

---

## Any case: three ways to give the tile's size

| You have | Use |
|---|---|
| a case from `cardtile case` | `--panel out/case/case.json` |
| calipers, or a size from a listing | `--size 92x61 --radius 1.5` (`--rotate-panel` swaps it to portrait) |
| the case's STL | `--from-stl lid.stl --face bottom --stl-margin 2` |

`--from-stl` finds the **largest flat face** on the bottom (or `--face top`) of the STL, removes any holes in it,
and shrinks it by the margin. *Bottom* is the face lying on the build plate, which is usually the decorated face of
a lid that prints face-down. The example action-figure tile is built this way from the repo case's `lid.stl`,
and it comes out identical to the `case.json` panel.
