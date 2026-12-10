#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "pillow>=10",
#     "numpy>=1.26",
#     "scipy>=1.11",
#     # <5: OpenCV 5 dropped the bundled Haar cascades (its YuNet detector needs a downloaded model)
#     "opencv-python-headless>=4.8,<5",
# ]
# ///
"""Make a People-page profile photo: square, face centred, framed like the others.

usage: uv run tools/profile_photo.py IN OUT [--cx X] [--side S] [--head-top Y]

Framing target, measured on images/Abel_Sagodi_sq.jpg: face centred horizontally,
face width 32.5% of the side, top of the head at 16.5% of the side. The face comes
from OpenCV's frontal-face detector, the top of the head from the first non-background
pixels above it. When the photo has less room above the head than the target, the
plain studio background is extended upward, continuing the value, vertical gradient
and grain of the top rows, so there is no visible seam. A background that is not
plain is never extended. When the face is too large to fit the target, the side
shrinks to what the photo allows.
Output: at most 1000x1000 JPEG, quality 95, 4:4:4, sRGB profile kept, every other
piece of metadata (EXIF, GPS) dropped. Prints what it measured; always look at the
result. Rules and review procedure: AGENTS.md, "Profile photos on the People page".
"""
import argparse
import sys

import cv2
import numpy as np
from PIL import Image, ImageOps
from scipy.ndimage import gaussian_filter1d

HEAD_TOP = 0.165   # fraction of the side above the head       } measured on
FACE_W = 0.325     # face width (detector box) / side           } images/Abel_Sagodi_sq.jpg
R, TAU = 24, 40.0  # background rows sampled; decay length (rows) of the extended gradient
MAX_SIDE = 1000
SEED = 20261210    # grain noise; fixed so a rerun gives the same file

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("src")
ap.add_argument("dst")
ap.add_argument("--cx", type=int, help="face centre x in the source (default: detected)")
ap.add_argument("--side", type=int, help="crop side in source pixels (default: from face width); larger zooms out")
ap.add_argument("--head-top", type=int, help="first source row of hair (default: detected)")
args = ap.parse_args()

im = ImageOps.exif_transpose(Image.open(args.src))
icc = im.info.get("icc_profile")
a = np.asarray(im.convert("RGB"), dtype=float)
H, W, _ = a.shape

# detection runs on a copy reduced to ~400-800 px, which averages away sensor noise
f = max(1, max(W, H) // 400)
s = np.asarray(im.convert("RGB").reduce(f))
casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
faces = casc.detectMultiScale(cv2.cvtColor(s, cv2.COLOR_RGB2GRAY), scaleFactor=1.05,
                              minNeighbors=5, minSize=(min(s.shape[:2]) // 8,) * 2)
if len(faces) == 0 and None in (args.cx, args.side, args.head_top):
    sys.exit("no face found; pass --cx, --side and --head-top")
fx, fy, fw, fh = max(faces, key=lambda b: b[2]) if len(faces) else (0, 0, 0, 0)

# top of the head: first row with pixels far (RGB distance) from the background above the face
s = s.astype(float)
bg = np.median(s[:3, fx: fx + fw], axis=0)
rows = np.where((np.linalg.norm(s[:fy, fx: fx + fw] - bg, axis=2) > 30).sum(axis=1) > 2)[0]
if args.head_top is None and rows.size == 0:
    sys.exit("top of the head not found above the face; pass --head-top")
head_top = args.head_top if args.head_top is not None else int(rows[0]) * f
cx = args.cx if args.cx is not None else (fx + fw // 2) * f

S = min(args.side or round(fw * f / FACE_W), W)
while S - max(0, round(HEAD_TOP * S) - head_top) > H:  # shrink until the bottom fits
    S -= 1
P = max(0, round(HEAD_TOP * S) - head_top)              # rows of background to add above
y0 = 0 if P else min(head_top - round(HEAD_TOP * S), H - S)
x0 = min(max(0, cx - S // 2), W - S)
crop = a[y0: y0 + S - P, x0: x0 + S]

if P:
    if head_top < R:
        sys.exit(f"hair starts at row {head_top}, within {R} rows of the top: no background to extend")
    # plain = little texture across the top rows of the reduced copy (sensor noise averaged out)
    top_s = s[: max(2, R // f), x0 // f: (x0 + S) // f]
    texture = (top_s - gaussian_filter1d(top_s, 3, axis=1)).std()
    if texture > 3:
        sys.exit(f"top rows are not a plain background (texture {texture:.1f} > 3): "
                 "ask for a photo with more room above the head")
    # per column, fit value + vertical slope on the top R rows, smooth across columns to
    # drop the grain, then extend upward with the slope decaying over TAU rows, so the
    # added band meets the photo with matching value AND gradient
    top, y = crop[:R], np.arange(R, dtype=float)
    g, v0 = np.polyfit(y, top.reshape(R, -1), 1)
    g, v0 = (gaussian_filter1d(c.reshape(S, 3), sigma=12, axis=0, mode="nearest") for c in (g, v0))
    resid = top - (v0[None] + g[None] * y[:, None, None])
    resid -= gaussian_filter1d(gaussian_filter1d(resid, 2, axis=1), 2, axis=0)
    k = np.arange(P, 0, -1, dtype=float)[:, None, None]      # rows above row 0, top first
    noise = np.random.default_rng(SEED).normal(0, resid.std(axis=(0, 1)), (P, S, 3))
    crop = np.concatenate([v0[None] - g[None] * TAU * (1 - np.exp(-k / TAU)) + noise, crop])

N = min(S, MAX_SIDE)
out = Image.fromarray(np.clip(crop.round(), 0, 255).astype(np.uint8)).resize((N, N), Image.LANCZOS)
out.save(args.dst, quality=95, subsampling=0, icc_profile=icc)
print(f"source {W}x{H}; face box x={fx * f} y={fy * f} w={fw * f}; "
      f"head top row {head_top}; centre x {cx}; crop side {S} at x {x0}, y {y0}; "
      f"background added above: {P} rows -> {args.dst} {N}x{N}")
