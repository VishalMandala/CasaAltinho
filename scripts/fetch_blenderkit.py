"""Fetch free, commercially-cleared furniture from BlenderKit into _vendor/blenderkit/.

  python3 scripts/fetch_blenderkit.py            # fetch the standard set
  python3 scripts/fetch_blenderkit.py --dry-run  # search and report, download nothing

WHY THIS SOURCE. Poly Haven's CC0 catalogue is exhausted for contemporary interiors —
what remains is gothic, vintage and institutional (GothicBed_01, BarberShopChair_01,
SchoolDesk_01). BlenderKit carries ~10,000 free models and states plainly that
everything downloaded is cleared for commercial use.

LICENCE, AND WHY IT CONSTRAINS US. BlenderKit's two licences are CC0 and "royalty
free". Royalty free permits commercial use with no attribution but does NOT permit
re-selling the asset as a 3D model. Publishing a .glb in a PUBLIC git repo makes it
downloadable as a 3D model, which is closer to redistribution than to use. So anything
fetched here is written to _vendor/ (gitignored) and its packed runtime derivative is
kept out of the repo too, until the repo is private or the assets are hosted separately.
The licence of every asset is recorded in CREDITS.json beside the download.

DOWNLOAD MECHANICS, verified against the live API:
  /api/v1/search/?query=...            -> records with files[] and isFree/license
  /api/v1/downloads/<id>/?scene_uuid=X -> {"filePath": "https://assets..."} (needs the
                                          scene_uuid param or it 403s)
  GET filePath                         -> the actual .glb
"""
import argparse, json, os, re, sys, time, urllib.request, urllib.parse, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VEND = os.path.join(ROOT, "_vendor", "blenderkit")
API = "https://www.blenderkit.com/api/v1"
UA = {"User-Agent": "casa-altinho-assets/1.0"}

# Palette from the client's approved 2022 renders: cream, oatmeal, taupe, dark walnut,
# rust leather, brass. Explicitly NOT black leather and NOT teal — the current
# mid_century_lounge_chair ships dark leather and fights the whole scheme.
WANTED = [
    # (slug,                 search query,                              category, max long-axis m)
    ("sofa_cream",           "cream fabric sofa modern",                "sofa",        3.2),
    ("armchair_cream",       "beige fabric armchair modern",            "armchair",    1.2),
    ("armchair_boucle",      "lounge armchair fabric upholstered",      "armchair",    1.2),
    ("coffee_table_wood",    "round wooden coffee table modern",        "coffeetable", 1.4),
    ("side_table_wood",      "wooden side table minimal",               "nightstand",  0.8),
    ("dining_table_wood",    "dining table modern interior",            "table",       2.8),
    ("dining_chair_leather", "leather dining chair modern",             "chair",       0.7),
    ("bed_double_uph",       "double bed frame headboard",              "bed",         2.4),
    ("nightstand_wood",      "wooden nightstand bedside modern",        "nightstand",  0.8),
    ("wardrobe_wood",        "wardrobe closet modern wood",             "wardrobe",    3.0),
    ("tv_console_wood",      "tv console sideboard wood modern",        "cabinet",     3.0),
    ("floor_lamp",           "floor lamp modern minimal",               "lamp",        2.0),
    ("pendant_lamp",         "pendant ceiling lamp modern",             "lamp",        1.2),
    ("plant_large",          "large indoor plant pot",                  "plant",       2.6),
    ("rug_neutral",          "rug carpet neutral beige",                "rug",         4.0),
    # --- second pass: variety, so repeated villas do not look identical ---
    ("sofa_linen",           "linen sofa three seater",                 "sofa",        3.2),
    ("sofa_sectional",       "sectional sofa fabric living",            "sofa",        3.4),
    ("armchair_wood",        "wooden frame armchair fabric",            "armchair",    1.2),
    ("armchair_swivel",      "swivel armchair upholstered",             "armchair",    1.2),
    ("coffee_table_marble",  "marble coffee table",                     "coffeetable", 1.4),
    ("coffee_table_oval",    "oval coffee table wood",                  "coffeetable", 1.5),
    ("dining_table_oval",    "oval dining table",                       "table",       2.8),
    ("dining_chair_fabric",  "upholstered dining chair",                "chair",       0.7),
    ("bar_stool",            "bar stool counter wood",                  "chair",       0.6),
    ("bed_king",             "king size bed frame",                     "bed",         2.4),
    ("bench_bedroom",        "bedroom bench upholstered",               "chair",       1.6),
    ("dresser_wood",         "dresser chest of drawers wood",           "cabinet",     2.0),
    ("bookshelf_wood",       "bookshelf shelving unit wood",            "cabinet",     2.4),
    ("desk_wood",            "writing desk wood modern",                "table",       1.8),
    ("mirror_wall",          "wall mirror round frame",                 "decor",       1.2),
    ("plant_small",          "small potted plant indoor",               "plant",       0.9),
    ("plant_palm",           "indoor palm plant pot",                   "plant",       2.2),
    ("rug_runner",           "runner rug woven",                        "rug",         3.0),
    ("table_lamp",           "table lamp ceramic shade",                "lamp",        0.7),
    ("artwork_canvas",       "framed wall art canvas",                  "decor",       1.4),
    ("towel_stack",          "folded towels bathroom",                  "decor",       0.5),
    ("shower_screen",        "shower glass screen bathroom",            "sanitary",    1.4),
]

BAD = re.compile(r"gothic|vintage|antique|medieval|rusty|broken|horror|cartoon|"
                 r"lowpoly|low poly|toy|sci-?fi|steampunk|picnic|outdoor|garden|"
                 r"camping|bunk|kids?|child", re.I)

# The approved palette is cream, oatmeal, taupe, dark walnut, rust/terracotta and
# brass. A search for "modern floor lamp" happily returns a GREEN one, and the first
# "round wooden coffee table" hit was a green sofa set — so colour words that clash
# are rejected outright rather than corrected later in Blender.
CLASH = re.compile(r"\bgreen\b|\bblue\b|\bred\b|\bpink\b|\bpurple\b|\byellow\b|"
                   r"\bturquoise\b|\bteal\b|\bneon\b|\bblack\b", re.I)

# Words that must not be mistaken for the thing asked for.
NOUNS = {
    "sofa": r"sofa|couch|settee|sectional", "armchair": r"chair|armchair|lounge",
    "chair": r"chair|stool", "coffeetable": r"coffee\s*table|centre\s*table",
    "table": r"table|desk", "nightstand": r"nightstand|bedside|side\s*table|console",
    "bed": r"\bbed\b", "wardrobe": r"wardrobe|closet|armoire",
    "cabinet": r"cabinet|console|sideboard|credenza|tv\s*unit",
    "lamp": r"lamp|light|pendant|chandelier|sconce",
    "plant": r"plant|tree|monstera|palm|ficus|pot",
    "rug": r"rug|carpet",
}

MAX_SOURCE_BYTES = 140_000_000   # ingest decimates anyway; huge files are scan dumps


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def search(query, limit=24):
    q = urllib.parse.quote(f"{query} asset_type:model")
    try:
        d = get_json(f"{API}/search/?query={q}&page_size={limit}")
    except Exception as e:
        print(f"    search failed: {str(e)[:70]}")
        return []
    return d.get("results") or []


def pick(results, cat):
    """Best free, commercially-clear, on-palette result that offers a glTF file.

    Ranked rather than first-match: relevance to the asked-for noun dominates, then
    smaller source files, because on this API the top hit is frequently a different
    object class entirely.
    """
    noun = re.compile(NOUNS.get(cat, r"."), re.I)
    scored = []
    for r in results:
        if not r.get("isFree"):
            continue
        if r.get("license") not in ("royalty_free", "cc_zero"):
            continue
        name = r.get("name") or ""
        if BAD.search(name) or CLASH.search(name):
            continue
        if not noun.search(name):
            continue                       # wrong object class
        size = r.get("filesSize") or 0
        if size > MAX_SOURCE_BYTES:
            continue
        gltf = next((f for f in (r.get("files") or []) if f.get("fileType") == "gltf"), None)
        if not gltf or not gltf.get("downloadUrl"):
            continue
        score = (0 if r.get("license") == "cc_zero" else 1, size)
        scored.append((score, r, gltf))
    if not scored:
        return None, None
    scored.sort(key=lambda t: t[0])
    return scored[0][1], scored[0][2]


def download(gltf, dest):
    scene = uuid.uuid4().hex                     # required, else the endpoint 403s
    meta = get_json(f"{gltf['downloadUrl']}?scene_uuid={scene}")
    url = meta.get("filePath")
    if not url:
        raise RuntimeError("no filePath in download response")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    return os.path.getsize(dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default="", help="comma-separated slugs")
    A = ap.parse_args()

    only = {s.strip() for s in A.only.split(",") if s.strip()}
    os.makedirs(VEND, exist_ok=True)
    credits, got, missed = {}, 0, []

    for slug, query, cat, max_axis in WANTED:
        if only and slug not in only:
            continue
        print(f"  {slug:22} <- \"{query}\"")
        res = search(query)
        rec, gltf = pick(res, cat)
        if not rec:
            print(f"    no free glTF result among {len(res)}")
            missed.append(slug)
            continue
        name = rec.get("name", "?")
        author = (rec.get("author") or {})
        who = f"{author.get('firstName','')} {author.get('lastName','')}".strip() or "unknown"
        size = rec.get("filesSize") or 0
        print(f"    -> \"{name[:44]}\" by {who}  [{rec.get('license')}]  ~{size/1e6:.1f} MB")
        credits[slug] = {"name": name, "author": who, "license": rec.get("license"),
                         "assetBaseId": rec.get("assetBaseId"), "category": cat,
                         "source": "BlenderKit", "query": query}
        if A.dry_run:
            got += 1
            continue
        d = os.path.join(VEND, slug)
        os.makedirs(d, exist_ok=True)
        # Hand the category to the ingest step explicitly. Inferring it from the folder
        # name is lossy: "side_table_wood" matches *table* and gets sized as a dining
        # table, which stretched a 0.34 m side table to 1.8 m wide and 4 m tall.
        with open(os.path.join(d, ".category"), "w") as cf:
            cf.write(cat)
        try:
            n = download(gltf, os.path.join(d, f"{slug}.glb"))
            print(f"       downloaded {n/1e6:.1f} MB")
            got += 1
        except Exception as e:
            print(f"       download failed: {str(e)[:70]}")
            missed.append(slug)
        time.sleep(1.0)                          # be polite to the API

    if credits:
        with open(os.path.join(VEND, "CREDITS.json"), "w") as f:
            json.dump({
                "source": "BlenderKit (blenderkit.com)",
                "licences_present": sorted({c["license"] for c in credits.values()}),
                "commercial_use": True,
                "redistribution_as_3d_model": False,
                "note": "Royalty-free permits commercial use without attribution but "
                        "forbids re-selling the asset as a 3D model. These files and "
                        "their packed derivatives are therefore kept OUT of the public "
                        "repo. Authors are credited voluntarily.",
                "assets": credits,
            }, f, indent=1)

    print(f"\n  {got} sourced, {len(missed)} missed" + (f": {', '.join(missed)}" if missed else ""))
    if not A.dry_run and got:
        print(f"  -> {VEND}")
        print("  next: ./scripts/ingest.sh")


main()
