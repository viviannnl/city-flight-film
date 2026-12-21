#!/usr/bin/env python3
"""Frame-by-frame flash test for a rendered film.

  python3 flash_check.py <framesDir> [<framesDir2> ...] [--area=60] [--jump=3]

Reads every fNNNNN.png in the folders (in the order given, as one film) and looks for single frames where a
large part of the picture jumps in brightness and comes straight back. That is what a bad pixel spread by the
bloom looks like, and no still or contact sheet can show it: the frame on its own looks plausible.

A frame fails when at least --area blocks (40 px squares; 60 of them is about 5 % of a 1080p frame) are each
brighter or darker than all four neighbouring frames (two before, two after) by more than --jump grey levels and
by more than 1.5 times the spread among those neighbours. Ordinary motion changes few blocks that way, and never
a large area at once, so fast sections do not trip it.

Prints each failing frame with its time and where the strongest block is.

A second test looks for colour patches that pop in for a few frames and vanish: slower than a flash, and not
frame-wide (--pop grey levels, default 25; a second of film fails with --pops or more such block-frames, default 12).
That is what a reflection lookup running off the edge of its mirror image looks like. It is judged only in calm
parts of the film (slow moves, holds); the output says how many frames that covered, so fast sections are not vouched for.

Exits 1 if either test finds anything.
"""
import glob, os, sys
import numpy as np
from PIL import Image

args = [a for a in sys.argv[1:] if not a.startswith("--")]
opt = {a[2:].split("=")[0]: float(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--")}
AREA, JUMP, FPS, B = int(opt.get("area", 60)), opt.get("jump", 3.0), opt.get("fps", 60), 40
files = [f for d in args for f in sorted(glob.glob(os.path.join(d, "f*.png")))]
if len(files) < 5: sys.exit("need at least 5 frames")

def blocks(f):
    a = np.asarray(Image.open(f).convert("L"), dtype=np.float32)
    h, w = a.shape[0] // B * B, a.shape[1] // B * B
    return a[:h, :w].reshape(h // B, B, w // B, B).mean((1, 3))

M = np.stack([blocks(f) for f in files])
bad_frames = []
for i in range(2, len(M) - 2):
    nb = np.stack([M[i - 2], M[i - 1], M[i + 1], M[i + 2]]); lo, hi = nb.min(0), nb.max(0)
    dev = np.maximum(M[i] - hi, lo - M[i]); bad = dev > np.maximum(JUMP, 1.5 * (hi - lo))
    if bad.sum() >= AREA:
        ys, xs = np.where(bad); k = dev[bad].argmax()
        bad_frames.append(i)
        print(f"FLASH frame {i:5d}  t={i / FPS:6.2f}s  {int(bad.sum()):4d} blocks  jump {dev[bad].max():5.1f}  strongest at x={xs[k] * B} y={ys[k] * B}  ({files[i]})")
print(f"{len(files)} frames checked, {len(bad_frames)} with a one-frame flash")

# Second test: colour patches that pop in for a few frames and vanish (slower than a flash, smaller than the frame).
# A block counts when its colour leaves the median of the surrounding +-8 frames by more than --pop grey levels AND
# by more than 6 times that neighbourhood's own typical wobble, and the block looks the same a few frames before and
# after (a bright edge sliding through a block changes it for good and is not a pop). Judged only where the whole
# picture is calm (--calm).
POP, POPS = opt.get("pop", 25.0), int(opt.get("pops", 12))
def colour(f):
    a = np.asarray(Image.open(f).convert("RGB"), dtype=np.float32)
    h, w = a.shape[0] // B * B, a.shape[1] // B * B
    return a[:h, :w].reshape(h // B, B, w // B, B, 3).mean((1, 3))
C = np.stack([colour(f) for f in files]); events = {}
# only where the picture is calm: in fast camera motion every block changes every frame and a pop cannot be told from the shot
step = np.concatenate([[0.], np.median(np.abs(C[1:] - C[:-1]).max(3), axis=(1, 2))]); CALM = opt.get("calm", 2.0 * 60 / FPS)   # the same motion changes twice as much per frame at 30 fps
calm = np.array([step[max(0, i - 8): i + 9].max() < CALM for i in range(len(C))])
print(f"pop test covers the calm parts only: {int(calm.sum())} of {len(C)} frames" + (f", t={np.where(calm)[0][0] / FPS:.1f}s to {np.where(calm)[0][-1] / FPS:.1f}s overall" if calm.any() else ""))
for i in range(len(C)):
    if not calm[i]: continue
    nb = C[max(0, i - 8): i + 9]; med = np.median(nb, 0); mad = np.median(np.abs(nb - med), 0)
    if i < 6 or i > len(C) - 7: continue                                   # needs a before and an after to compare
    before, after = np.median(C[max(0, i - 8): i - 2], 0), np.median(C[i + 3: i + 9], 0)
    back = np.abs(before - after) < POP / 2                                  # a pop comes back to where it was; an edge moving through a block does not
    hit = ((np.abs(C[i] - med) > POP) & (np.abs(C[i] - med) > 6 * (mad + .5)) & back).any(2)
    if hit.any(): events[i] = hit
total = sum(int(h.sum()) for h in events.values()); secs = {}
for i, h in events.items(): secs[int(i / FPS)] = secs.get(int(i / FPS), 0) + int(h.sum())
for sec in sorted(secs):
    if secs[sec] >= POPS:
        i = max((k for k in events if int(k / FPS) == sec), key=lambda k: events[k].sum()); ys, xs = np.where(events[i])
        print(f"POPS second {sec:3d}: {secs[sec]:4d} block-frames; most in frame {i} (t={i / FPS:.2f}s) around x={int(np.median(xs)) * B} y={int(np.median(ys)) * B}")
bad_secs = [sec for sec in secs if secs[sec] >= POPS]
print(f"{total} popping block-frames in all, {len(bad_secs)} seconds over the limit of {POPS}")
sys.exit(1 if bad_frames or bad_secs else 0)
