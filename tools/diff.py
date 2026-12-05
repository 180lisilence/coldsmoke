import sys
from pathlib import Path
from PIL import Image, ImageChops

base = Path(sys.argv[1] if len(sys.argv) > 1 else r"E:\snowychunk\shot_base.png")
opt = Path(sys.argv[2] if len(sys.argv) > 2 else r"E:\snowychunk\shot_opt.png")

a = Image.open(base).convert("RGB")
b = Image.open(opt).convert("RGB")
print("sizes", a.size, b.size)
d = ImageChops.difference(a, b)
px = list(d.getdata())
n = len(px)
mean = sum(sum(p) for p in px) / (n * 3)
big = sum(1 for p in px if max(p) > 8) / n
print("mean_abs_diff=%.3f  pixels>8: %.2f%%" % (mean, big * 100))
print("bbox", d.getbbox())
