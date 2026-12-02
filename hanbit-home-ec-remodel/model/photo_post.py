"""렌더 이미지를 사진처럼 후보정: 블룸, 대비 곡선, 색 온도 분리, 색수차, 비네팅, 필름 그레인, 샤픈.
사용: python photo_post.py IN.jpg OUT.jpg"""
import sys
import numpy as np
from PIL import Image, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGB"); w, h = im.size
a = np.asarray(im).astype(np.float32) / 255.0
# 1) bloom from highlights
lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
hi = np.clip((lum - 0.78) / 0.22, 0, 1)[..., None] * a
hi_img = Image.fromarray((hi * 255).astype(np.uint8))
bl = np.asarray(hi_img.filter(ImageFilter.GaussianBlur(w * 0.012))).astype(np.float32) / 255
bl2 = np.asarray(hi_img.filter(ImageFilter.GaussianBlur(w * 0.04))).astype(np.float32) / 255
a = 1 - (1 - a) * (1 - 0.22 * bl) * (1 - 0.12 * bl2)
# 2) gentle S-curve contrast + slight black lift (photographic toe)
t = 0.22
a = a * (1 - t) + t * (a * a * (3 - 2 * a))
a = 0.012 + a * 0.985
# 3) split tone: cool shadows, warm highlights; mild saturation
lum = (a @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
a = a + (1 - lum) * np.array([-0.006, 0.0, 0.012]) + lum * np.array([0.014, 0.006, -0.012])
a = lum + (a - lum) * 1.08
# 4) chromatic aberration (radial)
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
cx, cy = w / 2, h / 2
def warp(ch, k):
    sx = (cx + (xx - cx) * k).clip(0, w - 1).astype(np.int32); sy = (cy + (yy - cy) * k).clip(0, h - 1).astype(np.int32)
    return ch[sy, sx]
a[..., 0] = warp(a[..., 0], 0.9994); a[..., 2] = warp(a[..., 2], 1.0006)
# 5) vignette
r = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2) / np.sqrt(2)
a *= (1 - 0.28 * r ** 2.4)[..., None]
# 6) grain (luminance-weighted)
rng = np.random.default_rng(3)
g = rng.normal(0, 1, (h, w)).astype(np.float32)
g = np.asarray(Image.fromarray(((g * 40 + 128).clip(0, 255)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32) / 40 - 3.2
a += (g * 0.010 * (0.4 + 0.6 * (1 - lum[..., 0])))[..., None]
out = Image.fromarray((a.clip(0, 1) * 255 + 0.5).astype(np.uint8))
# 7) unsharp mask
out = out.filter(ImageFilter.UnsharpMask(radius=1.4, percent=45, threshold=2))
out.save(dst, quality=93, subsampling=0)
print("saved", dst)
