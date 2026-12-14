#!/usr/bin/env bash
# Builds the example case, the five example tiles, a ready-to-slice project 3MF for each, and previews.
#   PY=/path/to/python examples/build_all.sh        (default: python3)
#   VIDEO=0 examples/build_all.sh                   (skip the MP4s)
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-python3}
VIDEO=${VIDEO:-1}
OUT=examples/output
IMG=examples/images
CT="$PY -m cardtile"
EXAMPLES="action_figure basketball gsp_dog king_card controller"
mkdir -p "$OUT"

$PY examples/make_example_images.py

# 1. one poker-size case (63.5 x 88.9 mm cards, 20 mm stack) shared by every example
$CT case -o $OUT/case --cards poker --deck 20

# 2. tiles
# stencils: slot 1 = case colour, slot 2 = backing plate, slot 3 = raised art
# the action figure finds its panel from the lid STL itself, the way you would with any other case
$CT stencil $IMG/action_figure_stencil.jpg     -o $OUT/action_figure --name action_figure \
    --from-stl $OUT/case/lid.stl --face bottom --stl-margin 3 \
    --plate-colour "#263238" --art-colour "#ffd600" --thicken 0.1
$CT stencil $IMG/basketball_player_stencil.jpg -o $OUT/basketball    --name basketball \
    --panel $OUT/case/case.json --plate-colour "#1a1a1a" --art-colour "#ff8f00" --thicken 0.25
$CT stencil $IMG/gsp_dog_stencil.jpg           -o $OUT/gsp_dog       --name gsp_dog \
    --panel $OUT/case/case.json --plate-colour "#5d4037" --art-colour "#f5f5f5" --thicken 0.15
$CT stencil $IMG/king_card_stencil.jpg         -o $OUT/king_card     --name king_card \
    --panel $OUT/case/case.json --plate-colour "#b71c1c" --art-colour "#f5f5f5" --thicken 0.2

# pixel art: background colour on slot 1 (the case prints in it too), "PLAY" lettering raised on top
$CT pixel $IMG/controller_11x16.png -o $OUT/controller --name controller --panel $OUT/case/case.json \
    --slot "#00897b=1" --slot "#37474f=2" --slot "#fafafa=3" --slot "#e53935=4" \
    --height "#37474f=2.0" --height "#fafafa=2.4" --height "#e53935=2.4" \
    --overlay $IMG/play_overlay.png --overlay-colour "#fafafa" --overlay-height 2.6

# 3. one plate per design: case + lid tile + base tile, every part already on its AMS slot
for t in $EXAMPLES; do
  $CT project -o $OUT/${t}_case_project.3mf --case $OUT/case --case-slot 1 --lid-tile $OUT/$t --base-tile $OUT/$t
done

# 4. previews
declare -A CASE_COLOUR=([action_figure]="#90a4ae" [basketball]="#ff8f00" [gsp_dog]="#d7ccc8" \
                        [king_card]="#eeeeee" [controller]="#00897b")
for t in $EXAMPLES; do
  $CT render -o $OUT/previews/${t}_tile --tile $OUT/$t
  extra=""
  [ "$VIDEO" = 1 ] && extra="--video"
  $CT render -o $OUT/previews/${t}_case --case $OUT/case --lid-tile $OUT/$t --base-tile $OUT/$t \
      --case-colour "${CASE_COLOUR[$t]}" $extra
done

# 5. README gallery: contact sheets, and GIFs from the MP4s
$PY examples/make_gallery.py $EXAMPLES
echo "done: see $OUT/"
