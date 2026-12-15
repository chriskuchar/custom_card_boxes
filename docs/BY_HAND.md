# Making a decorated card case by hand, for any graphic and any case

This guide does by hand, with free tools, everything the `cardtile` scripts automate. It works for
**any picture** and **any card case**: one you designed, one you downloaded, or the case in this repo.

**The idea in one sentence:** don't change the case. Print the artwork as a separate thin **tile**
(a flat plate with the design raised on top, in 2 to 4 colours) and glue it onto a flat face of the case.

```
   raised art (colour B)   ▄▄ ▄▄▄   ▄ ▄▄
   backing plate (colour A) ██████████████   <- prints flat on the build plate, no supports
   ─────────────────────── glue ──────────
   case lid (unchanged)    ████████████████
```

Why a separate tile?

- **The case stays exactly as designed.** Card fit, hinges, latches and the lid's fit are untouched.
- **No supports.** Most lids print face-down. Raised art on the face-down side would start in mid-air. A tile
  prints flat with every feature growing straight up.
- **Colour changes on only a few layers.** The tile is under 4 mm tall, so an AMS or MMU swaps colours only for
  those layers, not for the whole case.

Tools (all free): a slicer ([Bambu Studio](https://bambulab.com/en/download/studio) or
[OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer)), [Inkscape](https://inkscape.org) for vector art,
optionally [Tinkercad](https://www.tinkercad.com) for simple 3D, and a pixel editor such as
[Piskel](https://www.piskelapp.com) or [LibreSprite](https://libresprite.github.io) for pixel art.
Calipers help but aren't required.

---

## Step 1: Pick the case and measure its panel

You need a **flat area** on the case (the "panel") to put the tile on. Usually that's the top of the lid and
the bottom of the base.

1. **Find the flat face.** Avoid hinges, latches, snap tabs, rims and finger notches. The tile must not cover
   anything that moves or that the other half of the case touches.
2. **Measure it.**
   - *Printed case:* measure the flat area with calipers.
   - *STL only:* open it in the slicer and use the **Measure** tool, or read the object size in the Object list
     and subtract the rim.
   - *The clip box in this repo:* `cases/clip_box/case.json` has the exact panel: **92 x 61 mm, 3 mm corner
     radius**, the same on the lid and under the base. Print all five box parts in `cases/clip_box` (lid, base,
     2 clips, card insert) as they are.
3. **Shrink by a margin.** Make the tile 2-3 mm smaller than the flat area on each side, so it doesn't overhang
   rounded edges or chamfers.
4. **Write down:** panel width x height, corner radius, and whether the case prints that face down.
5. **Top only, or both?** One tile on the lid is the simplest. A second tile under the base is optional. The tile
   adds 2-4 mm. On the lid that's only cosmetic. Under the base it's what the box stands on, so keep the base
   tile's top fairly even (see step 4).

> Example: the clip box's lid is about 98 x 67 mm on its flat face, with rounded edges and a raised rim. A 92 x 61 mm
> panel with **3 mm** corners stays clear of both. The panel is landscape, so portrait art is turned 90°.

---

## Step 2: Prepare the graphic

Pick **one** of the two styles.

### Style A: stencil (any picture, two or three colours)
The light parts of the picture are raised in one colour on a plate of another colour, and an optional **accent**
gives part of the raised art a third colour (the box is the 4th). Examples: the action figure (red cape), the
basketball player (orange ball and hoop), the dog (green grass) and the king card (gold crowns).

1. **Start from art you're allowed to use:** your own drawing, a photo you took, public-domain art (CC0), or AI
   art you generated. Don't use logos or characters you don't own.
2. **Make it pure black and white** (GIMP, Photopea or Krita):
   - **Image → Mode → Greyscale**, then **Colours → Threshold** (about 50%) so there's no grey left.
   - Paint out specks, and paint the thin lines thicker.
   - Size check: a white line must end up at least **0.8 mm wide at tile size** (two lines of a 0.4 mm nozzle).
     If the panel is 61 mm across the art and the image is 1000 px wide, 1 px = 0.061 mm, so lines need to be
     about 13 px or more.
   - A thin frame around the edge (like the examples) looks good and hides small alignment errors.
3. **Turn it into a vector in Inkscape:**
   1. **File → Import** the PNG/JPG.
   2. **Path → Trace Bitmap**, mode *Brightness cutoff*, threshold 0.5, then **Apply**. Delete the original
      bitmap.
   3. If it traced the *black* parts, use **Path → Difference** with a rectangle, or redo the trace with
      *Invert image* ticked.
   4. **Path → Union** to make the trace one shape.
   5. Too-thin lines? **Path → Outset** (set the step in Preferences → Behaviour → Steps, e.g. 0.1 mm).
   6. **Document Properties:** set units to mm and the page to your **panel size**. Scale the art to fit, leaving
      about 0.6 mm of margin.
   7. **File → Save As → Plain SVG**, e.g. `art.svg`.
4. **Draw the plate:** in Inkscape, draw a rectangle exactly the panel size (set W/H in the toolbar, and the corner
   radius rx/ry). Save it as a second SVG, `plate.svg`.
5. **Accent colour (optional):** in Inkscape, draw a shape roughly over the part that should change colour (the
   crown, say). Select it and the art, **Edit → Duplicate**, then **Path → Intersection**: that's the accent. Select
   the art and the shape again and use **Path → Difference** for the rest of the art. Save the two as `accent.svg`
   and `art.svg`. The shape only needs to be rough, because it's cut against the art.
   (The script version takes a painted mask image instead: a copy of the picture's canvas, black everywhere
   except white over the accent. See `examples/images/*_accent.png`.)

### Style B: pixel blocks (pixel art, up to four colours, different heights)
Every pixel becomes a block. The background colour gets random heights so the surface looks like it's built from
blocks. Example: the game controller.

1. **Pick a grid that matches your panel's proportions.** Panel 92 x 61 mm → **16 x 11** pixels
   (each block about 5.75 x 5.5 mm). Blocks of 4-7 mm look and print best.
2. **Draw it** in Piskel, LibreSprite or GIMP (pencil tool, 1 px), using **at most 4 colours**, one per AMS slot.
   The most common colour is the background.
3. **Lettering** (optional): blocks are too coarse for letters, so lettering goes on a separate, finer
   **overlay**. Draw it white on black at the panel's proportions (e.g. 920 x 610 px = 0.1 mm per pixel) with
   chunky letters at least 2 mm thick.
4. **Turn it into shapes per colour, and per height for the background:**
   - Inkscape: **Path → Trace Bitmap → Multiple scans → Colours**, scans = number of colours, *Smooth* off,
     *Stack* off. Each colour becomes its own path. Save each as its own SVG.
   - For the random background heights: duplicate the background path 3 times. In each copy keep a different
     random third of the background blocks (use **Path → Break Apart**, then delete), giving `bg_low.svg`,
     `bg_mid.svg` and `bg_high.svg`. Keep the four **corner** blocks in `bg_high` so the base sits flat.

---

## Step 3: Build the tile in the slicer (Bambu Studio / OrcaSlicer)

Recent Bambu Studio and OrcaSlicer versions can extrude SVGs directly, so you don't need a CAD program.
Menu names vary slightly between versions.

1. **The plate:** drag `plate.svg` onto the build plate, or right-click the plate → **Add Primitive → Cube** and
   scale it (unlock uniform scale) to *panel width x panel height x 1.0 mm*. That 1.0 mm is the plate thickness.
2. **The raised art:** right-click the plate object → **Add part → SVG** and pick `art.svg`.
   - In the SVG panel, set the **width** to the panel width minus the margin, and the **depth** (emboss height)
     to **0.8 mm**.
   - Move the part so it sits **on top of** the plate: Z from 1.0 to 1.8 mm. It must not sink into the plate.
     A tiny overlap is fine.
   - Centre it on the plate (X and Y the same as the plate).
   - With an accent, add `accent.svg` the same way, at the same width, depth and position, so it fills the gaps
     in `art.svg` exactly.
3. **Pixel-block tiles:** add each colour SVG as its own part, with its own depth, all starting at the plate's
   top (z = 0.8 mm):
   | Part | Suggested depth above the plate |
   |---|---|
   | `bg_low` / `bg_mid` / `bg_high` | 0.6 / 1.2 / 1.8 mm |
   | main subject colour | 2.0 mm (stands above the background) |
   | small details | 2.4 mm |
   | lettering overlay | 2.6 mm, and **cut the blocks under the letters** (or just let the letters stand taller) |
4. **Assign colours:** in the **Objects** list, click the filament number next to each part and choose its
   AMS slot. The examples use slot 1 for the box, 2 for the plate, 3 for the art and 4 for the accent.
5. **Check:** **Slice** and drag the layer slider. The first layers should be the plate colour only, with the art
   colour starting at the plate's top.

### Option: built into the lid, no tile and no glue
The lid prints face down, so its top is the first layers on the build plate. Colour those layers with the design:
1. Load the lid STL. Right-click it → **Add modifier → SVG** (or **Add modifier → Load...** with an STL of the
   design), and pick `art.svg`.
2. Set its depth to **0.6 mm** and place it at **Z 0 to 0.6** inside the lid's panel. Mirror it in Y first
   (**Mirror** button): you're looking at the face from below, so unmirrored text reads backwards.
3. Select the modifier, and in its settings set **Filament** to the art's slot. That volume of the lid now prints in
   that colour.
4. Repeat for each colour (the accent too). The plate colour can simply be the lid's own colour.

It's flat (no raised relief) but perfectly flush, and the colour changes only happen in the first 3 layers. The
`cardtile inlay` command does the same thing and writes one STL per colour instead of modifiers.

### Alternative: Tinkercad
1. **Import** `art.svg`: Tinkercad extrudes it. Set its height to 0.8 mm and its width to the panel width minus
   the margin.
2. Add a **Box** the panel size and 1.0 mm tall, and round its corners with the *Radius* setting.
3. Raise the art by 1.0 mm (Z) and align it to the centre of the box.
4. Export **each colour separately** (select one colour's shapes → **Export → STL**, "selected shapes").
5. In the slicer, import the STLs **together**, and answer **Yes** to *"load as a single object with multiple
   parts?"*. Then assign each part a filament.

---

## Step 4: Print settings

- **Tile:** flat side down, **no supports**, 0.12-0.16 mm layers for fine stencil art (0.2 mm is fine for pixel
  blocks), 3 walls, 100% top surface. A smooth or textured PEI plate gives a nice finish on the back. For a
  sharper top, use *ironing* on the top surfaces.
- **Prime tower** on (the slicer adds it automatically for multi-colour) to keep colours clean.
- **Base tile:** keep its highest features level (the corner blocks at full height, lettering no taller than the
  tallest blocks) so the case sits flat on its base. For the lid tile, lettering can stand taller.
- **Case:** print it exactly as its designer intended. You haven't changed it.

---

## Step 5: Glue it on

1. Lightly sand the case panel and the back of the tile (220-400 grit), then wipe with isopropyl alcohol.
2. Glue: **gel CA (superglue)** for PLA/PETG, a thin layer of **5-minute epoxy** for the strongest bond, or
   **VHB double-sided tape** if you might swap tiles later.
3. Centre the tile. A trick: print a thin frame that fits around the case edge with a tile-shaped hole, and use it
   as a jig.
4. Press it under a heavy book for 10 minutes (CA) or an hour (epoxy).

---

## Step 6: Fit check before you glue

- Close the case. The lid tile mustn't stop a hinge from opening (a lid that swings past 180° can hit the base).
- The latches and clips must still reach. The tile must stay inside the flat panel.
- The cards still fit, because nothing inside changed.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Fine lines missing in the slice | make them thicker (step 2: Outset 0.1-0.2 mm, or `--thicken 0.2` in the script); use 0.12 mm layers |
| Colours bleed into each other | bigger prime tower / flush volumes; raise the art 0.8 mm or more so the colour change is a clean layer |
| Art "floats" in the slice preview | its part starts above the plate top; set its Z to exactly the plate thickness |
| Case rocks on the base tile | make the corners and the tallest features level; avoid tall lettering on the base tile |
| Tile too big for the panel | re-measure the flat area (not the outer size) and leave a 2-3 mm margin |
| Lid too tight or loose (the simple `cardtile case`) | regenerate the case with `--fit 0.3` (looser) or `--fit 0.15` (tighter) |

---

## The same thing, automated

Everything above is one command each with the scripts in this repo. See [SCRIPTS.md](SCRIPTS.md):

```bash
python -m cardtile stencil my_art.png --panel cases/clip_box/case.json --rotate 90 -o out/my_tile --thicken 0.2 \
    --accent my_accent.png --accent-colour "#ffc107"
python -m cardtile project -o my_box.3mf --case cases/clip_box --case-slot 1 --art out/my_tile
```
