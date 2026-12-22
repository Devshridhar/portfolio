# Two-tone brocade for the East Vest panel, from the scanned jacquard: brass thread on deep green. Usage: uv run --with pillow --with numpy --with scipy python brocade.py
import os, shutil, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex", "pbr", "")
a = np.asarray(Image.open(d + "floral_jacquard_diff.jpg").convert("L")).astype("f4"); s = G(a, 1.6, mode="wrap"); lo, hi = np.percentile(s, (4, 96))
k = np.clip((s - lo) / (hi - lo), 0, 1); k = np.clip((k - .42) / .22, 0, 1)[..., None]; weave = (a / G(a, 6, mode="wrap")).clip(.7, 1.3)[..., None]
im = (np.array([30, 52, 46]) * (1 - k) + np.array([158, 124, 66]) * k) * weave
Image.fromarray(im.clip(0, 255).astype("u1")).rotate(90, expand=True).save(d + "brocade_diff.jpg", quality=95)
for t in ("rough", "nor"): Image.open(d + f"floral_jacquard_{t}.jpg").rotate(90, expand=True).save(d + f"brocade_{t}.jpg", quality=95)
