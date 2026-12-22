# Downloads the scanned materials the models use: Poly Haven and ambientCG, both CC0. Usage: python3 art/fetch_textures.py
import io, json, os, urllib.request as U, zipfile
from concurrent.futures import ThreadPoolExecutor
SETS = ["american_walnut_veneer", "black_walnut_veneer_01", "ash_veneer", "cotton_jersey", "crepe_satin", "denim_fabric", "brown_leather", "leather_red_02", "leather_white",
        "brushed_concrete_03", "concrete_wall_007", "clay_plaster", "metal_plate_02", "blue_metal_plate", "marble_01", "asphalt_02", "terrazzo_tiles", "exterior_wall_cladding", "rectangular_facade_tiles", "floral_jacquard"]
ACG = ["Metal009", "Metal032", "Plastic010", "Plastic013A", "Rubber004", "Paper001", "Marble012", "PaintedMetal002", "Scratches003", "Fingerprints006"]
HDRI = ["rooftop_night", "shanghai_bund"]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex", "pbr")
def get(url):
    return U.urlopen(U.Request(url, headers={"User-Agent": "asset-fetch"}), timeout=60).read()
def save(url, name):
    p = os.path.join(OUT, name)
    if not os.path.exists(p): open(p, "wb").write(get(url))
def one(n):
    try:
        f = json.loads(get(f"https://api.polyhaven.com/files/{n}"))
        if n in HDRI: save(f["hdri"]["2k"]["hdr"]["url"], n + ".hdr"); return n, "ok"
        for tag, keys in (("diff", ("Diffuse", "diffuse", "Color")), ("nor", ("nor_gl",)), ("rough", ("Rough", "rough"))):
            k = next(k for k in keys if k in f); save(f[k]["1k"]["jpg"]["url"], f"{n}_{tag}.jpg")
        return n, "ok"
    except Exception as e: return n, repr(e)
def acg(n):
    try:
        z = zipfile.ZipFile(io.BytesIO(get(f"https://ambientcg.com/get?file={n}_1K-JPG.zip")))
        for tag, key in (("diff", "Color"), ("rough", "Roughness"), ("disp", "Displacement"), ("mask", "Opacity")):
            f = f"{n}_1K-JPG_{key}.jpg"
            if f in z.namelist(): open(os.path.join(OUT, f"{n}_{tag}.jpg"), "wb").write(z.read(f))
        return n, "ok"
    except Exception as e: return n, repr(e)
os.makedirs(OUT, exist_ok=True)
with ThreadPoolExecutor(6) as ex:
    for r in ex.map(one, SETS + HDRI): print(*r)
    for r in ex.map(acg, ACG): print(*r)
