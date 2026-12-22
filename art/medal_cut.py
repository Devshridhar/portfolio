# Cuts the school medal out of its photo: medal.webp (for the billboard) and art/tex/medal_face.png (for Blender).
# Usage: uv run --with opencv-python-headless --with numpy --with pillow python art/medal_cut.py
import cv2, numpy as np
from PIL import Image
K = 4  # work at 4x so the edge is smooth
im = cv2.cvtColor(np.array(Image.open("public/exhibits/tug-of-war-medal.webp").convert("RGB")), cv2.COLOR_RGB2BGR)
h, w = im.shape[:2]
C, R = (326.8, 424.3), (284.2, 275.6)
big = cv2.resize(im, (w * K, h * K), interpolation=cv2.INTER_LANCZOS4)
p = lambda x, y: (round(x * K), round(y * K))
m = np.zeros((h * K, w * K), np.uint8)
cv2.ellipse(m, p(*C), p(*R), 0, 0, 360, 255, -1)
cv2.circle(m, p(337, 100), 29 * K, 255, -1)
cv2.fillPoly(m, [np.array([p(308, 100), p(306, 128), p(299, 152), p(376, 152), p(368, 130), p(366, 100)])], 255)
cv2.circle(m, p(336, 107), 13 * K, 0, -1)
m = cv2.GaussianBlur(m, (0, 0), K * 0.7)
# Even out the dim indoor light; the engraving itself is untouched.
lab = cv2.cvtColor(big, cv2.COLOR_BGR2LAB).astype(np.float32)
L = lab[..., 0]; L = np.clip((L - 14) * 1.42, 0, 255); lab[..., 0] = L + 0.55 * (L - cv2.GaussianBlur(L, (0, 0), K * 1.6))
lit = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
x0, x1, y0, y1 = [round(v * K) for v in (C[0] - R[0] - 4, C[0] + R[0] + 4, 66, C[1] + R[1] + 4)]
cut = np.dstack([cv2.cvtColor(lit, cv2.COLOR_BGR2RGB), m])[y0:y1, x0:x1]
Image.fromarray(cut).resize((760, round(760 * cut.shape[0] / cut.shape[1])), Image.LANCZOS).save("public/exhibits/medal-cut.webp", quality=90)
# Straighten the face to a circle
N = 1024
A = np.float32([[R[0] * K / (N / 2), 0, (C[0] - R[0]) * K], [0, R[1] * K / (N / 2), (C[1] - R[1]) * K]])
face = cv2.warpAffine(lit, A, (N, N), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)
cv2.imwrite("art/tex/medal_face.png", face)
Image.fromarray(cv2.cvtColor(face, cv2.COLOR_BGR2RGB)).resize((512, 512), Image.LANCZOS).save("public/exhibits/medal-face.webp", quality=86)  # the same face on the 3D medal
