"""Turn the rendered PNGs into the page's WebP assets: frames, intro, posters and community stills."""
import os, sys
from PIL import Image
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # the source/ folder
def save(src, dst, q, size=None):
    im = Image.open(src).convert('RGB')
    if size: im = im.resize(size, Image.LANCZOS)
    os.makedirs(os.path.dirname(dst), exist_ok=True); im.save(dst, 'WEBP', quality=q, method=6)
def frames(set_, src):
    n = 0
    for f in sorted(os.listdir(src)):
        if f.endswith('.png'):
            save(os.path.join(src, f), f'{SITE}/dist/assets/{set_}/{f[:-4]}.webp', 72 if set_ == 'd' else 70); n += 1
    print(set_, n, 'frames')
if __name__ == '__main__':
    what = sys.argv[1]
    if what in ('d', 'p'): frames(what, f'/tmp/render/{what}')
    if what in ('pstrip', 'dstrip'):
        # index 0-318 is the rally at half steps (k, then the in-between hk), 319-398 the tour (k 160-239);
        # two frames per file, stacked, so the page loads 200 files instead of 399
        set_ = what[0]; src = f'/tmp/render/{set_}'
        seq = []
        for k in range(159): seq += [f'{k:03d}.png', f'h{k:03d}.png']
        seq += [f'{k:03d}.png' for k in range(159, 240)]
        assert len(seq) == 399, len(seq)
        out = f'{SITE}/dist/assets/{set_}'; os.makedirs(out, exist_ok=True)
        for j in range(0, 399, 2):
            ims = [Image.open(os.path.join(src, f)).convert('RGB') for f in seq[j:j + 2]]
            w, h = ims[0].size
            strip = Image.new('RGB', (w, h * 2))   # the last file holds one frame and a blank half
            for i, im in enumerate(ims): strip.paste(im, (0, i * h))
            strip.save(f'{out}/s{j // 2:03d}.webp', 'WEBP', quality=72 if set_ == 'd' else 70, method=6)
        print(what, len(range(0, 399, 2)), 'files')
    if what == 'posters':
        for i, k in enumerate([0, 30, 56, 80, 106, 140, 205]):
            save(f'/tmp/render/d/{k:03d}.png', f'{SITE}/dist/assets/stills/poster-{i}.webp', 78)
    if what == 'stills':
        for n in ['lounge', 'bench', 'kitchen', 'board']:
            p = f'/tmp/render/stills/{n}.png'
            if os.path.exists(p): save(p, f'{SITE}/dist/assets/stills/{n}.webp', 80)
            else: print('missing still', n)
