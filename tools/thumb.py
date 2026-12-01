from PIL import Image
for src, dst in [(r'E:\snowychunk\shot_base.png', r'E:\snowychunk\thumb_base.png'),
                 (r'E:\snowychunk\shot_opt.png', r'E:\snowychunk\thumb_opt.png')]:
    im = Image.open(src).convert('RGB')
    im.thumbnail((1100, 1100))
    im.save(dst, 'PNG', optimize=True)
    print(dst, im.size)
