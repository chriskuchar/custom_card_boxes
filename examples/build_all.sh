#!/usr/bin/env bash
# Builds the eight example tiles for the hinged clip box, a ready-to-slice project 3MF for each, and previews.
#   PY=/path/to/python examples/build_all.sh        (default: python3)
#   VIDEO=0 examples/build_all.sh                   (skip the MP4s)
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-python3}
VIDEO=${VIDEO:-1}
OUT=examples/output
IMG=examples/images
CASE=cases/clip_box
CT="$PY -m cardtile"
EXAMPLES="action_figure basketball gsp_dog king_card controller blockquest dos hopscotch_bo"
mkdir -p "$OUT"

$PY examples/make_example_images.py

# 1. tiles for the box's 92 x 61 mm panel (described in $CASE/case.json)
# stencils: slot 1 = box colour, slot 2 = backing plate, slot 3 = raised art, slot 4 = accent
# (the art under the white parts of the *_accent.png mask).
# The art is portrait and the panel is landscape, so it is turned 90 degrees (head towards the hinge side).
$CT stencil $IMG/action_figure_stencil.jpg     -o $OUT/action_figure --name action_figure --panel $CASE/case.json \
    --rotate 90 --plate-colour "#263238" --art-colour "#ffd600" --thicken 0.1 \
    --accent $IMG/action_figure_accent.png --accent-colour "#e53935"
$CT stencil $IMG/basketball_player_stencil.jpg -o $OUT/basketball    --name basketball    --panel $CASE/case.json \
    --rotate 90 --plate-colour "#1a1a1a" --art-colour "#f5f5f5" --thicken 0.25 \
    --accent $IMG/basketball_player_accent.png --accent-colour "#ff8f00"
$CT stencil $IMG/gsp_dog_stencil.jpg           -o $OUT/gsp_dog       --name gsp_dog       --panel $CASE/case.json \
    --rotate 90 --plate-colour "#5d4037" --art-colour "#f5f5f5" --thicken 0.15 \
    --accent $IMG/gsp_dog_accent.png --accent-colour "#7cb342"
$CT stencil $IMG/king_card_stencil.jpg         -o $OUT/king_card     --name king_card     --panel $CASE/case.json \
    --rotate 90 --plate-colour "#b71c1c" --art-colour "#f5f5f5" --thicken 0.2 \
    --accent $IMG/king_card_accent.png --accent-colour "#ffc107"

# logos for two made-up card games, drawn at the panel's size, so no crop or rotation
$CT stencil $IMG/dos_stencil.png          -o $OUT/dos          --name dos          --panel $CASE/case.json \
    --no-crop --mode stretch --margin 0 --plate-colour "#0d47a1" --art-colour "#fafafa" \
    --accent $IMG/dos_accent.png --accent-colour "#ff6d00"
# the two "2" cards get different faces: back card yellow (the box colour), front card orange (the starburst)
$PY examples/color_dos_cards.py
$CT stencil $IMG/hopscotch_bo_stencil.png -o $OUT/hopscotch_bo --name hopscotch_bo --panel $CASE/case.json \
    --no-crop --mode stretch --margin 0 --plate-colour "#37474f" --art-colour "#fafafa" \
    --accent $IMG/hopscotch_bo_accent.png --accent-colour "#f06292"

# pixel art: background colour on slot 1 (the box prints in it too), "PLAY" lettering raised on top
$CT pixel $IMG/controller_16x11.png -o $OUT/controller --name controller --panel $CASE/case.json \
    --slot "#00897b=1" --slot "#37474f=2" --slot "#fafafa=3" --slot "#e53935=4" \
    --height "#37474f=2.0" --height "#fafafa=2.4" --height "#e53935=2.4" \
    --overlay $IMG/play_overlay.png --overlay-colour "#fafafa" --overlay-height 2.6

# block monster: red textured background, sunken black outline, raised eyes and fangs, black lettering on top.
# relief with no --colour is one red. The BLOCKQUEST box passes the tile's four colours, and each raised
# or sunken square is exactly one of them (the hinges and clips stay red).
$CT pixel $IMG/blockquest_16x11.png -o $OUT/blockquest --name blockquest --panel $CASE/case.json \
    --slot "#e53935=1" --slot "#1a1a1a=2" --slot "#ffca28=3" --slot "#fafafa=4" \
    --height "#1a1a1a=0.4" --height "#ffca28=2.0" --height "#fafafa=2.0" \
    --overlay $IMG/blockquest_overlay.png --overlay-colour "#1a1a1a" --overlay-height 2.6
# the four-colour box glues this on the lid, so the top squares are coloured too, not a solid red field
$CT pixel $IMG/blockquest_16x11_colours.png -o $OUT/blockquest_colours --name blockquest_colours \
    --panel $CASE/case.json \
    --slot "#e53935=1" --slot "#1a1a1a=2" --slot "#ffca28=3" --slot "#fafafa=4" \
    --height "#1a1a1a=0.4" --height "#ffca28=2.0" --height "#fafafa=2.0" \
    --overlay $IMG/blockquest_overlay.png --overlay-colour "#1a1a1a" --overlay-height 2.6
$CT relief -o $OUT/relief --case $CASE --case-slot 1 --case-colour "#e53935"
$CT relief -o $OUT/blockquest_box --case $CASE --case-slot 1 --case-colour "#e53935" \
    --colour "#e53935=1:5" --colour "#1a1a1a=2:2" --colour "#ffca28=3:2" --colour "#fafafa=4:1"

# 2. one plate per design: lid, base, 2 clips, card insert and the tile, every part on its AMS slot.
#    <name>_box_project.3mf has the art on the lid only; <name>_box_both_project.3mf adds a second tile under the base.
#    <name>_box_builtin_project.3mf has no tile: the design is the first 0.6 mm of the face-down lid, flush and
#    printed in one piece (the raised relief becomes flat).
declare -A CASE_COLOUR=([action_figure]="#90a4ae" [basketball]="#1565c0" [gsp_dog]="#d7ccc8" \
                        [king_card]="#212121" [controller]="#00897b" [blockquest]="#e53935" \
                        [dos]="#ffd600" [hopscotch_bo]="#26a69a")
box() { [ "$1" = blockquest ] && echo $OUT/blockquest_box || echo $CASE; }
art() { [ "$1" = blockquest ] && echo $OUT/blockquest_colours || echo $OUT/$1; }
for t in $EXAMPLES; do
  $CT project -o $OUT/${t}_box_project.3mf      --case $(box $t) --case-slot 1 --art $(art $t) --on top
  $CT project -o $OUT/${t}_box_both_project.3mf --case $(box $t) --case-slot 1 --art $(art $t) --on both
  if [ "$t" = blockquest ]; then
    # built in: the design stays flush, and each sunken background square takes one of the tile's colours
    $CT inlay  -o $OUT/builtin/${t}_flat --case $CASE --case-slot 1 --case-colour "${CASE_COLOUR[$t]}" --art $OUT/$t
    $CT relief -o $OUT/builtin/$t --case $OUT/builtin/${t}_flat --case-slot 1 --case-colour "${CASE_COLOUR[$t]}" \
        --underside lid,base \
        --colour "#e53935=1:5" --colour "#1a1a1a=2:2" --colour "#ffca28=3:2" --colour "#fafafa=4:1"
  else
    $CT inlay -o $OUT/builtin/$t --case $CASE --case-slot 1 --case-colour "${CASE_COLOUR[$t]}" --art $OUT/$t
  fi
  $CT project -o $OUT/${t}_box_builtin_project.3mf --case $OUT/builtin/$t
done

# 3. previews
for t in $EXAMPLES; do
  $CT render -o $OUT/previews/${t}_builtin --case $OUT/builtin/$t
  $CT render -o $OUT/previews/${t}_tile --tile $OUT/$t
  extra=""
  [ "$VIDEO" = 1 ] && extra="--video"
  $CT render -o $OUT/previews/${t}_case --case $(box $t) --art $(art $t) --on top \
      --case-colour "${CASE_COLOUR[$t]}" $extra
done

# BLOCKQUEST once more in a single colour, so the gallery has both
$CT project -o $OUT/blockquest_single_box_project.3mf --case $OUT/relief --case-slot 1 --art $OUT/blockquest --on top
$CT project -o $OUT/blockquest_single_box_both_project.3mf --case $OUT/relief --case-slot 1 --art $OUT/blockquest --on both
$CT relief -o $OUT/builtin/blockquest_single --case $OUT/builtin/blockquest_flat --case-slot 1 \
    --case-colour "#e53935" --underside lid,base
$CT project -o $OUT/blockquest_single_box_builtin_project.3mf --case $OUT/builtin/blockquest_single
extra=""
[ "$VIDEO" = 1 ] && extra="--video"
$CT render -o $OUT/previews/blockquest_single_builtin --case $OUT/builtin/blockquest_single
$CT render -o $OUT/previews/blockquest_single_case --case $OUT/relief --art $OUT/blockquest --on top \
    --case-colour "#e53935" $extra

# 4. README gallery: contact sheets, and GIFs from the MP4s
$PY examples/make_gallery.py $EXAMPLES
echo "done: see $OUT/"
