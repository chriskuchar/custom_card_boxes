"""README gallery: contact sheets of the tiles and cases, and looping GIFs from the turntable MP4s."""
import os
import sys

from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
PREVIEWS = os.path.join(OUT, "previews")


def sheets(names):
    tiles = [Image.open(os.path.join(PREVIEWS, f"{n}_tile_topdown.png")).crop((200, 40, 600, 560)) for n in names]
    w, h = tiles[0].size
    sheet = Image.new("RGB", (w * len(tiles), h), "white")
    for i, im in enumerate(tiles):
        sheet.paste(im, (i * w, 0))
    sheet.save(os.path.join(OUT, "tiles_sheet.png"))

    cases = [Image.open(os.path.join(PREVIEWS, f"{n}_case_top.png")).crop((100, 60, 700, 520)) for n in names]
    w, h = cases[0].size
    cols = 3
    sheet = Image.new("RGB", (w * cols, h * ((len(cases) + cols - 1) // cols)), "white")
    for i, im in enumerate(cases):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(os.path.join(OUT, "cases_sheet.png"))


def gifs(names, every=4, size=(300, 270)):
    import imageio.v2 as imageio
    for n in names:
        mp4 = os.path.join(PREVIEWS, f"{n}_case.mp4")
        if not os.path.exists(mp4):
            continue
        frames = [Image.fromarray(f).crop((100, 30, 700, 570)).resize(size, Image.LANCZOS)
                  for i, f in enumerate(imageio.get_reader(mp4)) if i % every == 0]
        frames = [f.convert("P", palette=Image.Palette.ADAPTIVE, colors=96) for f in frames]
        frames[0].save(os.path.join(PREVIEWS, f"{n}_case.gif"), save_all=True, append_images=frames[1:],
                       duration=133, loop=0, optimize=True, disposal=2)


if __name__ == "__main__":
    names = sys.argv[1:]
    sheets(names)
    gifs(names)
    print("gallery updated")
