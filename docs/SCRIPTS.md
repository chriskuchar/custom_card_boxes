# `cardtile` command reference and how it works

```bash
pip install -r requirements.txt
python -m cardtile <command> --help
```

Eight commands: **case**, **stencil**, **pixel**, **inlay**, **texture**, **relief**, **project** and **render**. Every command writes plain STL files
plus JSON describing what it made, so the commands chain together, and you can still use any one of them on its
own.

---

## The clip box (`cases/clip_box`)

There's nothing to generate;
pass the folder wherever a case goes:

```bash
python -m cardtile stencil art.png -o out/t --panel cases/clip_box/case.json --rotate 90
python -m cardtile project -o box.3mf --case cases/clip_box --case-slot 1 --art out/t
python -m cardtile render  -o out/box --case cases/clip_box --art out/t --video
```

`case.json` holds the panel (92 x 61 mm, 3 mm corners), where it sits on the face-down lid (`lid_panel_min`), and
the list of parts. `project` puts every part listed (lid, base, `latch_1`, `latch_2`, `card_insert`) on
`--case-slot`. `render` closes the box by turning the lid over about X onto the base, puts the lid tile on the
lid's panel and centres the base tile (if any) under the base.

Which pieces get art, for both `project` and `render`:

| Option | Result |
|---|---|
| `--art out/t` (same as `--on top`) | tile on the lid only (default) |
| `--art out/t --on both` | the same tile on the lid and under the base |
| `--lid-tile out/a --base-tile out/b` | different art on each | The clips and insert aren't drawn in the previews.

To add another ready-made box, make a folder with its STLs and a `case.json` with `"kind": "clip_box"`, `parts`,
`panel` and `lid_panel_min` (the panel's corner in the lid STL's coordinates, measured face down).

---

## `case`: a simple two-piece case for other card sizes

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

## `stencil`: any black/white picture → raised tile, with an optional accent colour

```bash
python -m cardtile stencil art.png -o out/art_tile --panel cases/clip_box/case.json --rotate 90
python -m cardtile stencil art.png -o out/art_tile --panel cases/clip_box/case.json --rotate 90 \
    --accent art_accent.png --accent-colour "#ffc107"                                 # 3 colours on the tile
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
| `--no-crop` | off | keep the whole canvas instead of cropping to the art (draw it at panel proportions, with `--mode stretch --margin 0`) |
| `--threshold` | 128 | grey level splitting light from dark |
| `--accent` | – | mask image of the same picture: white = that part of the art takes the accent colour |
| `--accent-colour`, `--accent-slot` | `#ffc107`, 4 | accent preview colour and AMS slot |
| `--accent-h` | same as `--art-h` | accent height above the plate (raise it to make the accent stand proud) |

How it works:
1. The image is converted to grey (transparent counts as dark), thresholded, and cleared of specks of 20 px or
   less. It's cropped to its content, then rotated if asked.
2. `skimage.measure.find_contours` traces every boundary. The contours are combined with an even-odd rule (each
   one is XORed in), so outlines inside outlines become holes: eyes, letters, the inside of a frame.
3. The shapes are scaled into the panel, thickened if asked, simplified to 0.04 mm, clipped just inside the panel,
   and pieces under 0.25 mm² are dropped as too small to print.
4. With `--accent`, the mask is resized to the art image if needed, then cropped and rotated with exactly the same
   box and angle as the art, traced and scaled the same way. The art inside the mask becomes the accent part and
   the rest stays the main art, so the two meet edge to edge. The mask only needs to be roughly painted: it only
   decides colour, never shape, so painting over black areas does nothing.
5. The plate is extruded from 0 to `plate-t`, and the art (and accent) from `plate-t` up. Each part is joined
   into one watertight solid with `manifold3d`.

---

## `pixel`: pixel art → multi-height block tile (up to 4 colours)

```bash
python -m cardtile pixel sprite_16x11.png -o out/sprite --panel cases/clip_box/case.json \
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
python -m cardtile project -o my_box.3mf --case cases/clip_box --case-slot 1 --art out/t
```

This lays every case part (for the clip box: lid, base, 2 clips, insert) and the tiles out on a 256 mm plate (`--bed 180` for an A1 mini; if it doesn't fit, press
Arrange in the slicer). It writes a 3MF where every part carries its filament slot in
`Metadata/model_settings.config`. This was checked by loading and re-exporting the files with Bambu Studio 2.9
(`bambu-studio --export-3mf`): all slots were kept.
Each tile folder also has its own `<name>.3mf` with the slots set.

---

## `inlay`: the design built into the lid, no tile

```bash
python -m cardtile inlay -o out/my_box --case cases/clip_box --case-colour "#212121" --art out/t            # lid
python -m cardtile inlay -o out/my_box --case cases/clip_box --case-colour "#212121" --art out/t --on both  # + base
python -m cardtile project -o my_box.3mf --case out/my_box
```

| Option | Default | Meaning |
|---|---|---|
| `--art`, `--on`, `--lid-tile`, `--base-tile` | – | which tile goes on which face (as for `project`) |
| `--depth` | 0.6 | how deep the design goes into the face (3 layers at 0.2 mm) |
| `--case-slot`, `--case-colour` | 1, `#9e9e9e` | slot and preview colour of the box itself |

How it works: the lid and base print face down, so their outside face is the first layers on the build plate.
1. **What the tile looks like from above.** Every upward-facing triangle of every tile part is grouped by height,
   and the groups are stacked from the top down, so each spot takes the colour of the highest part there. The
   lowest colour (the plate) gets exactly what's left, so the colours cover the panel with no gaps or overlaps.
2. **Onto the face.** Those regions are mirrored (you look at a face-down face from below) and moved to
   `lid_panel_min` (or the centre of the base).
3. **Cut and fill.** The panel outline, `--depth` deep, is cut out of the part, and each colour region is extruded
   into the gap. A colour on the same slot as the box joins the box.

The result is a new case folder: `case.json` lists the lid as one STL per colour, each with its slot.
Relief heights don't survive (the face is flat), but the colours do, and there's nothing to glue. Colour changes
happen only in the first `--depth` of the lid.

---

## `texture`: the whole box in coloured cubes

```bash
python -m cardtile texture -o out/blocky --case out/my_box --cell 4 \
    --colour "#4caf50=1:4" --colour "#8bc34a=3:3" --colour "#2e7d32=4:3"
```

| Option | Default | Meaning |
|---|---|---|
| `--colour "#hex=SLOT[:WEIGHT]"` | – | one per colour (up to 4); weight sets how common it is |
| `--cell` | 4 | cube size in mm |
| `--seed` | 3 | change it for a different pattern |
| `--parts` | all | comma list, e.g. `lid,base` to leave the clips and insert plain |
| `--case-slot` | 1 | the plain body that gets textured; pieces on other slots (an inlay) are kept |

How it works: space is divided into `--cell` mm cubes, and each cube gets a random colour by weight. Each part's
body is cut into one solid per colour with `manifold3d` (the cubes of a colour are joined with a tiny overlap,
slightly different per colour, so corner-touching cubes give a valid solid). Every face of every part shows the
pattern, including the hinge, clips and the lid's top around an inlay.

**Cost:** every layer uses several colours. With every part on one plate the printer changes filament about
(number of colours − 1) times per layer. The command prints an estimate: about 440 for the clip box in three
colours at 0.2 mm layers. Each change takes very roughly 30-90 seconds plus a purge, depending on the printer and
flush settings, so expect several extra hours and 100 g or more of purged filament. The slicer's estimate after
slicing is the real number. To cut it down, use 2 colours, set *Flush into objects' infill* in the slicer, or print the parts as
separate plates.

---

## `relief`: raised block texture, one colour or one colour per square

```bash
# one colour: the blocks are shape only, no extra filament
python -m cardtile relief -o out/blocky_relief --case cases/clip_box --case-colour "#e53935"

# several colours: each raised or sunken square is exactly one of them
python -m cardtile relief -o out/blocky_colours --case cases/clip_box --case-colour "#e53935" \
    --colour "#e53935=1:5" --colour "#1a1a1a=2:2" --colour "#ffca28=3:2" --colour "#fafafa=4:1"
```

| Option | Default | Meaning |
|---|---|---|
| `--parts` | lid,base | which parts get blocks on their side walls |
| `--cell` | 5 | block size in mm (narrow strips get half-size blocks) |
| `--levels` | 0.4,0.8,1.2 | how far each block stands out from the wall (random per block) |
| `--margin` | 2 | keep this far from the hinge knuckles, clip catches and tabs |
| `--rim` | 1.5 | keep this far from each wall's top and bottom edge |
| `--underside` | base | parts that also get blocks sunk 0, 0.4 or 0.8 mm into the face on the build plate (`""` for none) |
| `--colour "#hex=SLOT[:WEIGHT]"` | none | one per colour (up to 4). Each square picks one by weight. Omit for a single-colour box |
| `--seed` | 7 | change it for a different pattern of heights and colours |
| `--case-slot`, `--case-colour` | 1, grey | the box's filament. Squares that pick this slot, and everything that is not a square, stay this colour |

Without `--colour` there are no extra filament changes: the texture is shape only. With `--colour`, the colour
boundary is the edge of the square. A 4 mm cube grid (`texture`) cuts through these blocks; this does not.
Include the box colour in `--colour` when some squares should stay that colour. Hinges, clips and the rim are
not squares, so they stay the box colour.

The walls print standing up, so each block's underside is bevelled at 45° and needs no support; the face on the
build plate has to stay flat, so its blocks are sunk in instead of raised. The result is a normal case folder:
use it with `project`, `render` and `inlay`. Glue a pixel tile on the lid (the `blockquest` example) for the
full look. Give `relief` the same colours as that tile and the wall squares use the same filaments.

**Textured and built in, no glue:** `inlay` first, then `relief` on that folder with `--underside lid,base`. The lid
face prints on the plate, so its blocks are sunk 0, 0.5 or 1.0 mm on the panel's 16 x 11 grid (the pixel tile's
blocks). Only the box colour is cut, so the design stays flush and the background sinks around it. Add the same
`--colour` list and each of those background squares is one of the tile's colours:

```bash
python -m cardtile inlay  -o out/flat --case cases/clip_box --case-colour "#e53935" --art out/my_pixel_tile
python -m cardtile relief -o out/textured --case out/flat --case-colour "#e53935" --underside lid,base
```

---

## `render`: previews without a GPU

```bash
python -m cardtile render -o out/preview --case out/case --art out/t --case-colour "#90a4ae" --video
python -m cardtile render -o out/tile_preview --tile out/t
```

This writes `_top.png`, `_bottom.png` and `_topdown.png`, plus an 8-second turntable MP4 with `--video`. The
renderer is a small numpy depth-buffer renderer (back faces skipped, two lights plus a camera light, rendered at
2x and scaled down) that runs on every CPU core and encodes with `imageio-ffmpeg`. Case assembly works for the clip
box and for cases made by `cardtile case`. For other cases, render the tile on its own.

---

## Any case: three ways to give the tile's size

| You have | Use |
|---|---|
| the clip box | `--panel cases/clip_box/case.json` |
| a case from `cardtile case` | `--panel out/case/case.json` |
| calipers, or a size from a listing | `--size 92x61 --radius 1.5` (`--rotate-panel` swaps it to portrait) |
| the case's STL | `--from-stl lid.stl --face bottom --stl-margin 2` |

`--from-stl` finds the **largest flat face** on the bottom (or `--face top`) of the STL, removes any holes in it,
and shrinks it by the margin. *Bottom* is the face lying on the build plate, which is usually the decorated face of
a lid that prints face-down. It finds the whole flat face, so on a lid with a raised rim or a recessed logo area
(like the clip box) measure the panel instead.
