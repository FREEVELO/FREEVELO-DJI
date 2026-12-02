"""Poly Haven(CC0) 실사 텍스처·HDRI 내려받기. 사용: python fetch_textures.py TEX_DIR"""
import json, os, sys, urllib.request
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
TEX = ["painted_concrete", "painted_concrete_02", "painted_plaster_wall", "ceiling_interior", "kitchen_wood",
       "wood_table_001", "metal_plate", "marble_01", "large_red_bricks", "stone_wall", "rough_linen", "terrazzo_tiles"]
MAPS = {"Diffuse": "diff", "Rough": "rough", "nor_gl": "nor"}
HDRI = "urban_courtyard_02"
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "texture-fetch"}), timeout=60).read()
for t in TEX:
    files = json.loads(get(f"https://api.polyhaven.com/files/{t}"))
    for k, short in MAPS.items():
        if k not in files: continue
        url = files[k]["2k"]["jpg"]["url"]; dst = os.path.join(OUT, f"{t}_{short}.jpg")
        if not os.path.exists(dst): open(dst, "wb").write(get(url))
    print("ok", t, flush=True)
files = json.loads(get(f"https://api.polyhaven.com/files/{HDRI}"))
dst = os.path.join(OUT, f"{HDRI}.hdr")
if not os.path.exists(dst): open(dst, "wb").write(get(files["hdri"]["2k"]["hdr"]["url"]))
print("ok hdri")
