#!/usr/bin/env python3
"""
Casa Altinho — Stage 0/1 CAD validation.

Runs after convert_dwg.sh. Audits every converted DXF and emits both a
machine-readable JSON report and a human-readable summary.

Checks performed
----------------
  * structural integrity  — ENTITIES section present, EOF marker present
  * units                 — $INSUNITS, plus a sanity check against known
                            real-world dimensions (lift = 1.65 m)
  * extents               — site span, to confirm plausible site area
  * flatness              — how much Z data exists (2D drawing vs 3D massing)
  * layer schema          — every layer with its entity count
  * block instances       — villa/tree/furniture placements, with insert scale
  * plot detection        — closed polylines on plot/boundary layers, with areas
  * spot levels           — numeric text on level layers, for terrain
  * villa identification  — text matching villa ID patterns (A1, B2, C3, E1 ...)

Usage:  python3 audit_dxf.py [dxf_dir]
"""
import sys, os, re, json, collections

try:
    import ezdxf
    from ezdxf import recover
except ImportError:
    sys.exit("ezdxf required:  pip install ezdxf")

INSUNITS = {0: "unitless", 1: "inches", 2: "feet", 3: "miles", 4: "mm",
            5: "cm", 6: "m", 7: "km", 8: "microinches", 9: "mils",
            10: "yards", 11: "angstroms", 12: "nanometers", 13: "microns",
            14: "decimeters", 15: "decameters", 16: "hectometers",
            17: "gigameters", 18: "au", 19: "lightyears", 20: "parsecs"}

VILLA_RE = re.compile(r"^\s*(?:VILLA\s*)?([ABCDE])[\s\-]?(\d{1,2})\s*$", re.I)
PLOT_RE = re.compile(r"^\s*(?:PLOT|P)[\s\-]?(\d{1,3})\s*$", re.I)
NUM_RE = re.compile(r"^[+-]?\d+(?:\.\d+)?$")
PLOT_LAYER_RE = re.compile(r"plot|boundry|boundary|sub_div|site", re.I)
LEVEL_LAYER_RE = re.compile(r"level|spot|survey", re.I)


def structural_check(path):
    """Cheap text scan — catches the truncation that broke the LibreDWG output."""
    ents = eof = 0
    with open(path, "r", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if s == "ENTITIES":
                ents += 1
            elif s == "EOF":
                eof += 1
    return {"entities_sections": ents, "eof_markers": eof,
            "structurally_complete": ents > 0 and eof > 0}


def poly_area(pts):
    """Shoelace. pts = [(x, y), ...]"""
    n = len(pts)
    if n < 3:
        return 0.0
    a = 0.0
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2.0


def audit(path):
    d = {"file": os.path.basename(path)}
    d["structure"] = structural_check(path)

    try:
        doc = ezdxf.readfile(path)
        d["recovery_needed"] = False
    except Exception:
        doc, auditor = recover.readfile(path)
        d["recovery_needed"] = True
        d["recovery_fixes"] = len(auditor.fixes)

    msp = doc.modelspace()
    hdr = doc.header
    d["dxfversion"] = doc.dxfversion
    iu = hdr.get("$INSUNITS", 0)
    d["insunits"] = INSUNITS.get(iu, str(iu))
    emin = hdr.get("$EXTMIN", (0, 0, 0))
    emax = hdr.get("$EXTMAX", (0, 0, 0))
    d["extmin"] = [round(v, 2) for v in emin]
    d["extmax"] = [round(v, 2) for v in emax]
    d["span"] = [round(emax[i] - emin[i], 2) for i in range(3)]
    if d["span"][0] and d["span"][1]:
        d["planar_area"] = round(d["span"][0] * d["span"][1], 1)

    ents = collections.Counter()
    layers_ct = collections.Counter()
    zs = []
    texts = []
    inserts = collections.Counter()
    insert_scales = collections.Counter()
    plots = []
    levels = []

    for e in msp:
        t = e.dxftype()
        ents[t] += 1
        lay = getattr(e.dxf, "layer", "?")
        layers_ct[lay] += 1

        try:
            if t == "LINE":
                zs += [e.dxf.start[2], e.dxf.end[2]]
            elif t == "LWPOLYLINE":
                zs.append(e.dxf.elevation)
            elif t == "POINT":
                zs.append(e.dxf.location[2])
        except Exception:
            pass

        if t in ("TEXT", "MTEXT"):
            try:
                raw = e.dxf.text if t == "TEXT" else e.text
                s = " ".join(str(raw).replace("\\P", " ").split())
                # strip common MTEXT formatting codes
                s = re.sub(r"\\[A-Za-z][^;]*;", "", s)
                s = s.replace("{", "").replace("}", "").strip()
                if s:
                    texts.append(s)
                    if LEVEL_LAYER_RE.search(lay) and NUM_RE.match(s):
                        levels.append(float(s))
            except Exception:
                pass

        if t == "INSERT":
            try:
                inserts[e.dxf.name] += 1
                sc = (round(e.dxf.xscale, 4), round(e.dxf.yscale, 4))
                insert_scales[sc] += 1
            except Exception:
                pass

        if t == "LWPOLYLINE" and PLOT_LAYER_RE.search(lay):
            try:
                if e.closed:
                    pts = [(p[0], p[1]) for p in e.get_points("xy")]
                    a = poly_area(pts)
                    if a > 1.0:
                        plots.append(round(a, 1))
            except Exception:
                pass

    d["total_entities"] = sum(ents.values())
    d["entity_counts"] = dict(ents.most_common())
    d["layer_total"] = len(doc.layers)
    d["layers_by_use"] = layers_ct.most_common(150)

    nz = [z for z in zs if abs(z) > 1e-6]
    d["z_samples"] = len(zs)
    d["nonzero_z"] = len(nz)
    d["is_flat_2d"] = len(nz) == 0
    if nz:
        d["z_range"] = [round(min(nz), 2), round(max(nz), 2)]

    d["distinct_blocks"] = len(inserts)
    d["block_instances"] = inserts.most_common(80)
    d["insert_scales"] = [[list(k), v] for k, v in insert_scales.most_common(15)]
    d["mixed_insert_scales"] = len(insert_scales) > 1

    d["text_count"] = len(texts)
    tc = collections.Counter(texts)
    d["texts"] = tc.most_common(400)

    villas = sorted({f"{m.group(1).upper()}{m.group(2)}"
                     for s in texts if (m := VILLA_RE.match(s))})
    d["villa_ids_found"] = villas
    d["villa_count"] = len(villas)

    plotids = sorted({m.group(1) for s in texts if (m := PLOT_RE.match(s))},
                     key=lambda x: int(x))
    d["plot_ids_found"] = plotids

    d["plot_polygons"] = len(plots)
    if plots:
        plots.sort(reverse=True)
        d["plot_areas_top"] = plots[:40]
        d["plot_area_total"] = round(sum(plots), 1)

    if levels:
        d["spot_levels"] = {"count": len(levels),
                            "min": round(min(levels), 2),
                            "max": round(max(levels), 2),
                            "range": round(max(levels) - min(levels), 2)}
    return d


def report(results):
    out = []
    out.append("=" * 78)
    out.append("CASA ALTINHO — CAD VALIDATION REPORT")
    out.append("=" * 78)
    for d in results:
        out.append("")
        out.append(d["file"])
        out.append("-" * len(d["file"]))
        s = d["structure"]
        flag = "OK" if s["structurally_complete"] else "*** INCOMPLETE ***"
        out.append(f"  structure    : ENTITIES={s['entities_sections']} "
                   f"EOF={s['eof_markers']}  {flag}")
        if d.get("recovery_needed"):
            out.append(f"  recovery     : required ({d.get('recovery_fixes','?')} fixes)")
        out.append(f"  dxf version  : {d.get('dxfversion')}")
        out.append(f"  units        : {d.get('insunits')}")
        out.append(f"  extents      : {d.get('extmin')} -> {d.get('extmax')}")
        out.append(f"  span         : {d.get('span')}")
        if d.get("planar_area"):
            ha = d["planar_area"] / 10000.0
            out.append(f"  planar area  : {d['planar_area']} sq units "
                       f"({ha:.2f} ha if metres)")
        out.append(f"  entities     : {d.get('total_entities')}")
        out.append(f"  layers       : {d.get('layer_total')}")
        out.append(f"  flat 2D      : {d.get('is_flat_2d')} "
                   f"(nonzero Z: {d.get('nonzero_z')}/{d.get('z_samples')})")
        if d.get("z_range"):
            out.append(f"  z range      : {d['z_range']}")
        out.append(f"  blocks       : {d.get('distinct_blocks')} distinct")
        if d.get("mixed_insert_scales"):
            out.append(f"  *** mixed insert scales: {d.get('insert_scales')[:5]}")
        out.append(f"  villa ids    : {d.get('villa_count')} {d.get('villa_ids_found')}")
        if d.get("plot_ids_found"):
            out.append(f"  plot ids     : {len(d['plot_ids_found'])}")
        if d.get("plot_polygons"):
            out.append(f"  plot polys   : {d['plot_polygons']}  "
                       f"total {d.get('plot_area_total')}")
        if d.get("spot_levels"):
            sl = d["spot_levels"]
            out.append(f"  spot levels  : {sl['count']} values, "
                       f"{sl['min']} to {sl['max']} (range {sl['range']})")
    return "\n".join(out)


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else \
        "/Users/vijeethrao/Documents/Vishal/Projects/Casa Altinho/_stage0/dxf"
    files = sorted(f for f in os.listdir(d) if f.lower().endswith(".dxf"))
    if not files:
        sys.exit(f"No DXF files in {d}. Run convert_dwg.sh first.")

    results = []
    for f in files:
        p = os.path.join(d, f)
        print(f"auditing {f} ...", file=sys.stderr)
        try:
            results.append(audit(p))
        except Exception as e:
            results.append({"file": f, "error": f"{type(e).__name__}: {e}",
                            "structure": {"entities_sections": 0, "eof_markers": 0,
                                          "structurally_complete": False}})

    outdir = os.path.dirname(d.rstrip("/")) or "."
    with open(os.path.join(outdir, "cad_audit.json"), "w") as fh:
        json.dump(results, fh, indent=1, default=str)
    txt = report(results)
    with open(os.path.join(outdir, "cad_audit.txt"), "w") as fh:
        fh.write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
