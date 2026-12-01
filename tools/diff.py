from PIL import Image, ImageChops

a = Image.open(r'E:\snowychunk\shot_base.png').convert('RGB')
b = Image.open(r'E:\snowychunk\shot_opt.png').convert('RGB')
print('sizes', a.size, b.size)
d = ImageChops.difference(a, b)
px = list(d.getdata())
n = len(px)
mean = sum(sum(p) for p in px) / (n * 3)
big = sum(1 for p in px if max(p) > 8) / n
print('mean_abs_diff=%.3f  pixels>8: %.2f%%' % (mean, big * 100))
print('bbox', d.getbbox())
