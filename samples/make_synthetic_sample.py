# Synthetic fingerprint-like image (no real biometric data): iterative oriented Gabor filtering of noise.
import sys, numpy as np, cv2 as cv
rng = np.random.default_rng(7)
H, W = 480, 400
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
cy, cx = 260, 200
# loop-like orientation: blend of concentric field around a core and horizontal flow at the bottom
ang = np.arctan2(y - cy, x - cx) + np.pi / 2
w = np.clip((y - cy) / 120, 0, 1)
ori = np.arctan2((1 - w) * np.sin(2 * ang), (1 - w) * np.cos(2 * ang) + w * 1.0) / 2
period = 9.0
bank = []
for k in range(16):
    th = k * np.pi / 16
    g = cv.getGaborKernel((25, 25), 4.0, np.pi / 2 - th, period, 1.0, 0, ktype=cv.CV_32F)
    bank.append(g - g.mean())
idx = np.round((ori % np.pi) / np.pi * 16).astype(int) % 16
img = rng.standard_normal((H, W)).astype(np.float32)
for _ in range(12):
    r = np.stack([cv.filter2D(img, -1, g) for g in bank])
    img = np.take_along_axis(r, idx[None], 0)[0]
    img = np.clip(img / (np.abs(img).std() + 1e-6), -1.5, 1.5)
ell = ((x - cx) / 170) ** 2 + ((y - 240) / 220) ** 2
mask = (ell < 1).astype(np.float32)
mask = cv.GaussianBlur(mask, (31, 31), 10)
out = 200 - 70 * (img / 1.5 + 1) * mask      # dark ridges on light background
out += rng.normal(0, 12, out.shape)          # sensor noise
cv.imwrite(sys.argv[1], np.clip(out, 0, 255).astype(np.uint8))
