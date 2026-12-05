import sys
from pathlib import Path
from PIL import Image

pairs = []
if len(sys.argv) >= 3:
    pairs = [(Path(sys.argv[1]), Path(sys.argv[2]))]
else:
    pairs = [
        (Path(r"E:\snowychunk\shot_base.png"), Path(r"E:\snowychunk\thumb_base.png")),
        (Path(r"E:\snowychunk\shot_opt.png"), Path(r"E:\snowychunk\thumb_opt.png")),
    ]

for src, dst in pairs:
    im = Image.open(src).convert("RGB")
    im.thumbnail((1100, 1100))
    im.save(dst, "PNG", optimize=True)
    print(dst, im.size)
