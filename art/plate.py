# Turns skyline.py's renders into web plates: haze by distance, glow, tone, alpha. Usage: uv run --with OpenEXR --with numpy --with pillow --with scipy python plate.py <dir>
import sys, os, numpy as np, OpenEXR
from PIL import Image
from scipy.ndimage import gaussian_filter as G
d = sys.argv[1]
HAZE = np.array([0.0135, 0.0190, 0.0235])  # the sky just above the horizon, same as skyAt() in shaders.ts
for n, dens in (("far", 0.0042), ("mid", 0.0026)):
    p = os.path.join(d, n + ".exr")
    if not os.path.exists(p): continue
    ch = {k: v.pixels for q in OpenEXR.File(p).parts for k, v in q.channels.items()}
    rgba, z = ch["ViewLayer.Combined"], ch["ViewLayer.Depth.Z"]
    rgb, a = np.nan_to_num(rgba[..., :3].astype("f4")), np.clip(rgba[..., 3].astype("f4"), 0, 1); h, w = a.shape
    k = 1 - np.exp(-(np.clip(z, 0, 1200) - 70).clip(0) * dens); v = np.linspace(0.56, -0.30, h)[:, None]
    k = np.clip(k * np.clip(1.25 - v * 1.1, 0.25, 1.25), 0, 0.96)[..., None] * a[..., None]  # thicker near the ground
    haze = HAZE * (1 + 1.5 * np.exp(-np.clip(v, -.1, 1) * 9))[..., None]
    c = rgb * (1 - k) + haze * k
    s = w / 4096; glow = sum(G(np.minimum(rgb, 6), (r * s, r * s, 0)) * q for r, q in ((4, .10), (16, .06), (60, .045)))
    c = c + glow; a2 = np.clip(a + glow.max(-1) * 6, 0, 1)
    edge = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / (0.06 * w), 0, 1); a2 *= edge[None]
    st = np.where(c / np.maximum(a2, 1e-3)[..., None] > 0, c / np.maximum(a2, 1e-3)[..., None], 0)
    st = np.clip(st * 3.2 / 3.0, 0, 1); st = np.where(st <= .0031308, st * 12.92, 1.055 * st ** (1 / 2.4) - .055)  # shader multiplies by 3
    im = Image.fromarray((np.dstack([st, a2]) * 255 + 0.5).astype("u1"), "RGBA"); im.save(os.path.join(d, "sky_" + n + ".png")); print(n, im.size, "mean", c.mean())
    ims = globals().setdefault("ims", {}); ims[n] = im
if len(globals().get("ims", {})) == 2:  # both together over a plain sky, to look at
    b = Image.new("RGBA", ims["far"].size, (13, 17, 21, 255)); b.alpha_composite(ims["far"]); b.alpha_composite(ims["mid"]); b.convert("RGB").save(os.path.join(d, "both.png"))
