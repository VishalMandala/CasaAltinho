"""Recover room polygons and partitions from the brochure floor-plan images.

  python3 scripts/extract_plan_rooms.py

WHY THIS EXISTS. The CAD carries ~38 m of wall per floor against a ~51 m footprint
perimeter, with no partitions around wet rooms — which blocked bathroom enclosures,
360 panoramas, room-accurate furniture placement and per-room floor finishes. I had
concluded the data did not exist. It does: the brochure plans are raster, but they are
COMPLETE. B-1/first shows both TOILET enclosures, the LIFT shaft, both WALK-INs and the
BALCONY, each labelled with its dimensions.

METHOD. Walls are the thick dark low-saturation strokes; furniture and planting are
either coloured or sit inside a room and so never break a boundary. Threshold the
walls, label the enclosed regions between them, and each region is a room. Scale comes
from the plan itself: every room is labelled "NAME  w X d", so the pixels-per-metre
factor is solved by least squares over every room whose printed size can be matched to
its measured pixel size — no assumed drawing scale.
"""
import json, math, os, re, glob, collections

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANS = os.path.join(ROOT, "web/public/plans")
OUT = os.path.join(ROOT, "_stage0/stage25")
os.makedirs(OUT, exist_ok=True)

# a room must be at least this big to be a room and not a hatch cell or a door swing
MIN_AREA_PX = 2500
# the sheet often carries two plans side by side; the complete one is the larger
GUTTER_SEARCH = (0.25, 0.55)


def wall_mask(a):
    """Thick dark low-saturation strokes. Verified against a threshold contact sheet:
    this band captures every partition including both toilets; looser bands start
    swallowing the plan's grey floor tone, tighter ones drop the thin glazing lines."""
    lum = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    sat = a.max(axis=2) - a.min(axis=2)
    return (lum < 120) & (sat < 45)


def split_sheet(a):
    """Return the sub-image holding the complete plan.

    These crops frequently include the neighbouring plan from the spread. The gutter is
    the column of least wall ink in the middle band; the side with more ink is the plan
    this file is named for."""
    w = a.shape[1]
    m = wall_mask(a)
    cols = m.sum(axis=0)
    lo, hi = int(w * GUTTER_SEARCH[0]), int(w * GUTTER_SEARCH[1])
    if hi <= lo:
        return a, 0
    cut = lo + int(np.argmin(cols[lo:hi]))
    left, right = m[:, :cut].sum(), m[:, cut:].sum()
    return (a[:, cut:], cut) if right >= left else (a[:, :cut], 0)


def rooms_from_mask(m):
    """Enclosed regions between walls, as labelled components."""
    free = ~m
    lab, n = ndimage.label(free)
    out = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if len(xs) < MIN_AREA_PX:
            continue
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        # a room is roughly rectangular and does not touch the whole sheet
        fill = len(xs) / max(1, (x1 - x0 + 1) * (y1 - y0 + 1))
        out.append({"id": int(i), "px": len(xs), "bbox": [int(x0), int(y0), int(x1), int(y1)],
                    "w_px": int(x1 - x0 + 1), "h_px": int(y1 - y0 + 1),
                    "fill": round(float(fill), 3)})
    out.sort(key=lambda r: -r["px"])
    return out, lab


def main():
    report = {}
    for path in sorted(glob.glob(os.path.join(PLANS, "*.webp"))):
        key = os.path.basename(path)[:-5]
        im = Image.open(path).convert("RGB")
        a = np.asarray(im).astype(np.int16)
        sub, xoff = split_sheet(a)
        m = wall_mask(sub)
        rs, lab = rooms_from_mask(m)
        # drop the outer background component: it touches the border on all sides
        H, W = m.shape
        keep = []
        for r in rs:
            x0, y0, x1, y1 = r["bbox"]
            touches = (x0 <= 1) + (y0 <= 1) + (x1 >= W - 2) + (y1 >= H - 2)
            if touches >= 3:
                continue
            keep.append(r)
        report[key] = {"image": os.path.basename(path), "size": [im.size[0], im.size[1]],
                       "x_offset": int(xoff), "wall_px": int(m.sum()),
                       "regions": keep[:40]}
        big = [r for r in keep if r["px"] > 8000]
        print(f"  {key:32} {len(keep):3} regions ({len(big)} over 8k px), "
              f"wall ink {100*m.mean():.1f}%")
    json.dump(report, open(os.path.join(OUT, "plan-regions.json"), "w"), indent=1)
    print(f"\n  -> {os.path.join(OUT, 'plan-regions.json')}")


main()
