"""한빛중 가정실습실 리모델링 — Blender Cycles 실사 렌더 스크립트.

사용:  python blender_scene.py OUT_DIR [quality] [view ...]
  quality: draft | final   (기본 final)
  view: overview back station wide   (기본 전부)
좌표: X = 길이(0 칠판벽 → 15 수납벽), Y = 폭(0 중정쪽 창 → 9 옹벽쪽 창), Z = 높이 (m)
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
Q = sys.argv[2] if len(sys.argv) > 2 else "final"
VIEWS = sys.argv[3:] or ["overview", "back", "station", "wide"]
if VIEWS == ["none"]: VIEWS = []
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
L, W, H = 15.0, 9.0, 2.8
TOP = 0.87          # 상판 높이
CB, CF = 0.30, 0.95  # 조리대 뒤/앞 (벽에서의 거리)

# ---------------------------------------------------------------- materials
def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    return m, nt, b

def mat(name, color, rough=0.5, metal=0.0, aniso=0.0, coat=0.0, noise=0.0, bump=0.0, scale=30.0):
    m, nt, b = node_mat(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if aniso: b.inputs["Anisotropic"].default_value = aniso
    if coat: b.inputs["Coat Weight"].default_value = coat
    if noise or bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = 8
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        if noise:
            mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
            mix.inputs["Factor"].default_value = noise
            mix.inputs[6].default_value = (*color, 1)
            mix.inputs[7].default_value = (*[c * 0.86 for c in color], 1)
            nt.links.new(nz.outputs["Fac"], mix.inputs["Factor"]) if noise >= 1 else None
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.65
            mr.inputs["To Max"].default_value = noise
            nt.links.new(nz.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], mix.inputs["Factor"])
            nt.links.new(mix.outputs[2], b.inputs["Base Color"])
            # roughness variation
            rr = nt.nodes.new("ShaderNodeMapRange")
            rr.inputs["To Min"].default_value = rough * 0.8; rr.inputs["To Max"].default_value = min(1, rough * 1.25)
            nt.links.new(nz.outputs["Fac"], rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
            bp.inputs["Distance"].default_value = 0.002
            nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def brick_mat(name, c1, c2, mortar, w, h, rough=0.85, mort=0.01, bump=0.3, noise_scale=6):
    m, nt, b = node_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    br.inputs["Scale"].default_value = 1.0; br.inputs["Mortar Size"].default_value = mort
    br.inputs["Brick Width"].default_value = w; br.inputs["Row Height"].default_value = h
    br.offset = 0.5
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (math.pi / 2, 0, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = noise_scale
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.35
    nt.links.new(br.outputs["Color"], mix.inputs[6]); nt.links.new(nz.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.01
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1
    nt.links.new(br.outputs["Fac"], inv.inputs[1]); nt.links.new(inv.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def ceiling_mat():
    m, nt, b = node_mat("ceiling_tile")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0
    for k, v in {"Scale": 1.0, "Mortar Size": 0.006, "Brick Width": 0.6, "Row Height": 0.6}.items(): br.inputs[k].default_value = v
    br.inputs["Color1"].default_value = (0.86, 0.86, 0.84, 1); br.inputs["Color2"].default_value = (0.86, 0.86, 0.84, 1)
    br.inputs["Mortar"].default_value = (0.62, 0.63, 0.63, 1)
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    # fissured acoustic speckle
    vz = nt.nodes.new("ShaderNodeTexNoise"); vz.inputs["Scale"].default_value = 180; vz.inputs["Detail"].default_value = 2
    nt.links.new(tc.outputs["Object"], vz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.62
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1); ramp.color_ramp.elements[1].position = 0.66
    ramp.color_ramp.elements[1].color = (0.55, 0.55, 0.55, 1)
    nt.links.new(vz.outputs["Fac"], ramp.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1
    nt.links.new(br.outputs["Color"], mix.inputs[6]); nt.links.new(ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.95
    return m

def wood_mat(name, c1, c2):
    m, nt, b = node_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"
    wv.inputs["Scale"].default_value = 6; wv.inputs["Distortion"].default_value = 6; wv.inputs["Detail"].default_value = 3
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c1, 1); ramp.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.45; b.inputs["Coat Weight"].default_value = 0.3
    return m

def emissive(name, color, strength):
    m, nt, b = node_mat(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = strength
    return m

def glass_mat():
    m = bpy.data.materials.new("window_glass"); m.use_nodes = True; nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    g = nt.nodes.new("ShaderNodeBsdfGlass"); g.inputs["Roughness"].default_value = 0.0; g.inputs["IOR"].default_value = 1.45
    g.inputs["Color"].default_value = (0.92, 0.97, 0.96, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.9, 0.95, 0.94, 1)
    lp = nt.nodes.new("ShaderNodeLightPath"); mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(g.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m

def fabric_mat(name, color):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Subsurface Weight"].default_value = 0.0
    out = nt.nodes["Material Output"]
    tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); tl.inputs["Color"].default_value = (*color, 1)
    mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs["Fac"].default_value = 0.35
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m

TEXDIR = os.environ.get("TEX", "")
import numpy as _np
def _avg_lum(img):
    px = _np.empty(len(img.pixels), dtype=_np.float32); img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)[::97]
    return float((0.2126 * px[:, 0] + 0.7152 * px[:, 1] + 0.0722 * px[:, 2]).mean()) or 0.5
def tex_mat(name, tex, size, tint=None, var=(0.86, 1.08), rough=(0.3, 0.6), nor=0.5, metal=0.0, coat=0.0):
    """Poly Haven 2k 텍스처(상자 투영). size = 텍스처 한 장이 덮는 실제 길이(m). tint 지정 시 명암 변화만 쓰고 색은 tint."""
    dp = os.path.join(TEXDIR, f"{tex}_diff.jpg")
    if not (TEXDIR and os.path.exists(dp)): return None
    m, nt, b = node_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / size,) * 3
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    def img(path, nc):
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(path, check_existing=True)
        if nc: n.image.colorspace_settings.name = "Non-Color"
        n.projection = "BOX"; n.projection_blend = 0.3
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"]); return n
    d = img(dp, False)
    if tint is None:
        nt.links.new(d.outputs["Color"], b.inputs["Base Color"])
    else:
        avg = _avg_lum(d.image)
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(d.outputs["Color"], bw.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = avg * 0.6; mr.inputs["From Max"].default_value = avg * 1.4
        mr.inputs["To Min"].default_value = var[0]; mr.inputs["To Max"].default_value = var[1]
        nt.links.new(bw.outputs[0], mr.inputs["Value"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
        mx.inputs[6].default_value = (*tint, 1)
        cv = nt.nodes.new("ShaderNodeCombineColor")
        for i in range(3): nt.links.new(mr.outputs["Result"], cv.inputs[i])
        nt.links.new(cv.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    rp = os.path.join(TEXDIR, f"{tex}_rough.jpg")
    if os.path.exists(rp):
        r = img(rp, True); rr = nt.nodes.new("ShaderNodeMapRange")
        rr.inputs["To Min"].default_value = rough[0]; rr.inputs["To Max"].default_value = rough[1]
        nt.links.new(r.outputs["Color"], rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    else: b.inputs["Roughness"].default_value = sum(rough) / 2
    np_ = os.path.join(TEXDIR, f"{tex}_nor.jpg")
    if os.path.exists(np_) and nor:
        n = img(np_, True); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nor
        nt.links.new(n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Metallic"].default_value = metal
    if coat: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.08
    return m

M = {
    "floor": mat("epoxy_floor", (0.42, 0.44, 0.43), rough=0.22, coat=0.4, noise=0.25, scale=3),
    "cove": mat("cove", (0.34, 0.39, 0.38), rough=0.3),
    "wall": mat("plaster", (0.80, 0.78, 0.73), rough=0.9, bump=0.08, scale=60),
    "accent": mat("sage_paint", (0.36, 0.50, 0.42), rough=0.85, bump=0.06, scale=60),
    "ceil": ceiling_mat(),
    "sts": mat("brushed_steel", (0.78, 0.79, 0.80), rough=0.28, metal=1.0, aniso=0.6),
    "stsdark": mat("dark_steel", (0.45, 0.47, 0.49), rough=0.35, metal=1.0),
    "top": mat("quartz", (0.86, 0.86, 0.84), rough=0.12, noise=0.35, scale=90),
    "door": mat("hpl_white", (0.84, 0.84, 0.82), rough=0.32),
    "doorAcc": mat("hpl_sage", (0.30, 0.44, 0.37), rough=0.35),
    "black": mat("ceramic_glass", (0.01, 0.01, 0.012), rough=0.04, coat=1.0),
    "sink": mat("sink_steel", (0.72, 0.73, 0.74), rough=0.22, metal=1.0),
    "glass": glass_mat(),
    "frame": mat("alu_frame", (0.55, 0.57, 0.58), rough=0.4, metal=0.8),
    "blind": fabric_mat("roller_blind", (0.78, 0.76, 0.70)),
    "board": mat("whiteboard", (0.9, 0.9, 0.9), rough=0.08, coat=0.6),
    "screen": mat("tv_screen", (0.005, 0.006, 0.008), rough=0.05, coat=1.0),
    "led": emissive("led_panel", (1.0, 0.97, 0.92), 9.0),
    "ac": mat("ac_white", (0.82, 0.82, 0.8), rough=0.45),
    "grille": mat("grille", (0.6, 0.62, 0.62), rough=0.6),
    "plastic_g": mat("bin_green", (0.20, 0.36, 0.30), rough=0.4),
    "wood": wood_mat("beech", (0.55, 0.36, 0.18), (0.40, 0.24, 0.11)),
    "board_w": wood_mat("cutting_board", (0.62, 0.44, 0.24), (0.52, 0.35, 0.18)),
    "stone": brick_mat("retaining_stone", (0.24, 0.24, 0.23), (0.33, 0.32, 0.30), (0.12, 0.12, 0.12), 0.7, 0.35, mort=0.02, bump=0.6, noise_scale=3),
    "brick": brick_mat("brick", (0.32, 0.12, 0.07), (0.25, 0.10, 0.06), (0.55, 0.53, 0.5), 0.22, 0.075, mort=0.008),
    "ground": mat("ground", (0.25, 0.25, 0.24), rough=0.9, noise=0.3, scale=2),
    "red": mat("red", (0.55, 0.06, 0.05), rough=0.3), "yellow": mat("yellow", (0.75, 0.52, 0.08), rough=0.35),
    "blue": mat("blue", (0.08, 0.22, 0.48), rough=0.35), "green": mat("green", (0.14, 0.40, 0.18), rough=0.35),
    "leaf": mat("leaf", (0.07, 0.22, 0.05), rough=0.5, bump=0.4, scale=40),
    "terracotta": mat("terracotta", (0.45, 0.20, 0.10), rough=0.8),
    "soap": mat("soap", (0.35, 0.6, 0.15), rough=0.1), "paper": mat("paper", (0.9, 0.9, 0.88), rough=0.9),
    "rubber": mat("rubber", (0.04, 0.04, 0.04), rough=0.7),
    "apron_r": fabric_mat("apron_r", (0.55, 0.12, 0.12)), "apron_n": fabric_mat("apron_n", (0.08, 0.15, 0.3)),
}

for _k, _args in {
    "wall": ("plaster_tex", "painted_plaster_wall", 2.0, dict(tint=(0.80, 0.78, 0.73), var=(0.9, 1.05), rough=(0.75, 0.95), nor=0.35)),
    "accent": ("sage_tex", "painted_plaster_wall", 2.0, dict(tint=(0.36, 0.50, 0.42), var=(0.9, 1.05), rough=(0.75, 0.95), nor=0.35)),
    "wood": ("beech_tex", "kitchen_wood", 0.8, dict(rough=(0.35, 0.6), nor=0.3, coat=0.25)),
    "board_w": ("board_tex", "wood_table_001", 0.9, dict(rough=(0.45, 0.75), nor=0.4)),
    "stone": ("stone_tex", "stone_wall", 3.0, dict(rough=(0.7, 0.95), nor=1.0)),
    "brick": ("brick_tex", "large_red_bricks", 2.0, dict(rough=(0.7, 0.95), nor=0.8)),
}.items():
    _m = tex_mat(_args[0], _args[1], _args[2], **_args[3])
    if _m: M[_k] = _m
# stainless: smudges + anisotropic brushing
M["sts"] = mat("brushed_steel_v2", (0.80, 0.81, 0.82), rough=0.26, metal=1.0, aniso=0.7, noise=0.06, scale=3)
M["tomato"] = mat("tomato", (0.55, 0.04, 0.02), rough=0.25, coat=0.6)
M["carrot"] = mat("carrot", (0.75, 0.25, 0.02), rough=0.55, bump=0.3, scale=80)
M["egg"] = mat("egg", (0.85, 0.74, 0.60), rough=0.55, noise=0.3, scale=50)
M["bread"] = mat("bread", (0.48, 0.24, 0.07), rough=0.75, noise=0.9, bump=0.6, scale=25)
M["flour"] = mat("flour", (0.92, 0.91, 0.88), rough=0.95, bump=0.2, scale=60)
M["tray"] = mat("baking_tray", (0.12, 0.12, 0.12), rough=0.45, metal=0.6)
M["poster_r"] = mat("poster_red", (0.60, 0.10, 0.08), rough=0.6); M["poster_b"] = mat("poster_blue", (0.08, 0.22, 0.45), rough=0.6)
M["ink"] = mat("ink", (0.25, 0.25, 0.25), rough=0.7)
M["towel"] = brick_mat("towel_check", (0.82, 0.82, 0.80), (0.80, 0.80, 0.78), (0.50, 0.12, 0.12), 0.025, 0.025, rough=0.95, mort=0.004, bump=0.05)
M["cork"] = mat("cork", (0.48, 0.33, 0.18), rough=0.9, noise=0.6, bump=0.5, scale=150)

def terrazzo_mat():
    m, nt, b = node_mat("terrazzo")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 140; vo.inputs["Randomness"].default_value = 1.0
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(vo.outputs["Color"], bw.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB"); cr = rp.color_ramp; cr.interpolation = "CONSTANT"
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.10, 0.10, 0.10, 1)
    cr.elements[1].position = 0.88; cr.elements[1].color = (0.78, 0.78, 0.76, 1)
    e = cr.elements.new(0.10); e.color = (0.42, 0.42, 0.40, 1)
    nt.links.new(bw.outputs[0], rp.inputs["Fac"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.15
    nt.links.new(rp.outputs["Color"], mx.inputs[6]); nt.links.new(nz.outputs["Color"], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.28; b.inputs["Coat Weight"].default_value = 0.35; b.inputs["Coat Roughness"].default_value = 0.12
    return m
M["floor"] = terrazzo_mat()
M["oak"] = wood_mat("oak_existing", (0.70, 0.52, 0.32), (0.62, 0.45, 0.27))
M["stop"] = mat("sts_top", (0.74, 0.75, 0.76), rough=0.24, metal=1.0, aniso=0.5, noise=0.05, scale=3)

col = bpy.data.collections.new("room"); scn.collection.children.link(col)

TAG = "기타"
def add_obj(name, me, mt, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(f"{TAG}|{name}", me); ob.location = loc; ob["tag"] = TAG
    if mt: me.materials.append(mt) if not me.materials else None
    col.objects.link(ob); return ob

def bevel(ob, w=0.004, seg=2):
    md = ob.modifiers.new("bv", "BEVEL"); md.width = w; md.segments = seg
    md.limit_method = "ANGLE"; md.harden_normals = True
    for p in ob.data.polygons: p.use_smooth = True

_n = [0]
def box(sx, sy, sz, mt, cx, cy, z0, bv=0.004):
    """axis-aligned box: size (sx,sy,sz), centre cx,cy, bottom z0"""
    _n[0] += 1
    me = bpy.data.meshes.new(f"b{_n[0]}"); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bm.to_mesh(me); bm.free()
    me.materials.append(mt)
    ob = add_obj(f"b{_n[0]}", me, None, (cx, cy, z0 + sz / 2))
    if bv and min(sx, sy, sz) > bv * 2.5: bevel(ob, bv)
    return ob

_cyl_cache = {}
def cyl(r, h, mt, x, y, z0, seg=32, r2=None, bv=0.0):
    key = (r, h, mt.name, seg, r2)
    if key not in _cyl_cache:
        me = bpy.data.meshes.new("c"); bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r2 if r2 is not None else r, depth=h)
        for f in bm.faces: f.smooth = len(f.verts) == 4
        bm.to_mesh(me); bm.free(); me.materials.append(mt)
        _cyl_cache[key] = me
    ob = add_obj("cyl", _cyl_cache[key], None, (x, y, z0 + h / 2))
    return ob

def bowl(r, h, mt, x, y, z0):
    me = bpy.data.meshes.new("bowl"); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=r * 0.55, radius2=r, depth=h)
    bottom = [v for v in bm.verts if v.co.z < 0]
    bmesh.ops.contextual_create(bm, geom=bottom)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); me.materials.append(mt)
    ob = add_obj("bowl", me, None, (x, y, z0 + h / 2))
    sd = ob.modifiers.new("s", "SOLIDIFY"); sd.thickness = 0.003
    return ob

def plane(sx, sy, mt, x, y, z, rot=(0, 0, 0)):
    me = bpy.data.meshes.new("p"); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(sx, sy, 1), verts=bm.verts); bm.to_mesh(me); bm.free()
    me.materials.append(mt); ob = add_obj("p", me, None, (x, y, z)); ob.rotation_euler = rot
    return ob


def sink_cut(top, x, y, w, d, depth=0.2):
    c = box(w, d, 0.2, M["sts"], x, y, TOP - 0.1, bv=0); c.hide_render = True; c.hide_viewport = True
    md = top.modifiers.new("cut", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = c; md.solver = "EXACT"
    me = bpy.data.meshes.new("basin"); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(w - 0.004, d - 0.004, depth), verts=bm.verts)
    top_f = [f for f in bm.faces if f.normal.z > 0.9]; bmesh.ops.delete(bm, geom=top_f, context="FACES")
    bm.to_mesh(me); bm.free(); me.materials.append(M["sink"])
    ob = add_obj("basin", me, None, (x, y, TOP - depth / 2 - 0.002))
    sd = ob.modifiers.new("s", "SOLIDIFY"); sd.thickness = 0.002
    bv = ob.modifiers.new("bv", "BEVEL"); bv.width = 0.02; bv.segments = 4; bv.limit_method = "ANGLE"
    cyl(0.035, 0.004, M["stsdark"], x, y, TOP - depth - 0.001, seg=32)

import random
random.seed(7)
_leaf = None
def plant(px, py, z):
    global _leaf
    if _leaf is None:
        _leaf = bpy.data.meshes.new("leaf"); bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.022)
        bmesh.ops.scale(bm, vec=(1.0, 0.55, 0.18), verts=bm.verts)
        for f in bm.faces: f.smooth = True
        bm.to_mesh(_leaf); bm.free(); _leaf.materials.append(M["leaf"])
    for q in range(34):
        r = 0.06 * random.random() ** 0.5; a = random.random() * 6.283
        hz = 0.04 + 0.12 * random.random()
        ob = add_obj("leaf", _leaf, None, (px + r * math.cos(a), py + r * math.sin(a), z + hz))
        ob.rotation_euler = (random.uniform(-0.8, 0.8), random.uniform(-0.8, 0.8), random.uniform(0, 6.28))
        sc = 0.7 + 0.6 * random.random(); ob.scale = (sc, sc, sc)
    for q in range(5):
        a = q * 1.25
        st = cyl(0.003, 0.14, M["leaf"], px + 0.015 * math.cos(a), py + 0.015 * math.sin(a), z, seg=6)

# ---------------------------------------------------------------- shell
TAG = "건축_바닥벽천장"
box(L, W, 0.05, M["floor"], L / 2, W / 2, -0.05, bv=0)
box(L, W, 0.05, M["ceil"], L / 2, W / 2, H, bv=0)
box(L, 0.45, 0.24, M["ceil"], L / 2, W / 2, H - 0.24, bv=0.01)  # beam bulkhead
box(0.25, W + 0.5, H + 0.05, M["wall"], -0.125, W / 2, 0, bv=0)
box(0.25, W + 0.5, H + 0.05, M["wall"], L + 0.125, W / 2, 0, bv=0)
for x0, x1 in [(0, L)]:
    for (cx, cy, sx, sy) in [(L / 2, W / 2, L, W)]: pass
# coved base
box(L, 0.04, 0.1, M["cove"], L / 2, 0.02, 0, bv=0.01); box(L, 0.04, 0.1, M["cove"], L / 2, W - 0.02, 0, bv=0.01)
box(0.04, W, 0.1, M["cove"], 0.02, W / 2, 0, bv=0.01); box(0.04, W, 0.1, M["cove"], L - 0.02, W / 2, 0, bv=0.01)
# floor zone lines (inlaid)
box(11.0, 0.30, 0.003, M["sts"], 8.1, W / 2, 0, bv=0)          # 기존 바닥 트렌치 → 배관 후 STS 밀폐 커버
box(0.30, 4.2, 0.003, M["sts"], 13.6, 2.4, 0, bv=0)

WINS = [(2.0, 5.6), (6.4, 10.0), (10.8, 12.6)]
SILL, HEAD = 1.12, 2.40
PIERS = [1.5, 6.0, 10.4, 12.9]

def long_wall(side):
    global TAG; TAG = "창호_기둥"
    y_in = W if side else 0.0; s = -1 if side else 1     # s: direction into room
    t = 0.25
    yc = y_in - s * t / 2
    # wall pieces around openings
    box(L, t, SILL, M["wall"], L / 2, yc, 0, bv=0)
    box(L, t, H - HEAD + 0.05, M["wall"], L / 2, yc, HEAD, bv=0)
    edges = [0] + [v for w in WINS for v in w] + [L]
    for i in range(0, len(edges), 2):
        a, b = edges[i], edges[i + 1]
        if b > a: box(b - a, t, HEAD - SILL, M["wall"], (a + b) / 2, yc, SILL, bv=0)
    for a, b in WINS:
        w = b - a; cx = (a + b) / 2
        # frames, glass, mullions (sliding windows)
        box(w, 0.07, 0.05, M["frame"], cx, y_in - s * 0.06, SILL, bv=0.003)
        box(w, 0.07, 0.05, M["frame"], cx, y_in - s * 0.06, HEAD - 0.05, bv=0.003)
        n = 4
        for i in range(n + 1):
            box(0.05, 0.08, HEAD - SILL, M["frame"], a + i * w / n, y_in - s * 0.06, SILL, bv=0.003)
        for i in range(n):
            box(w / n - 0.05, 0.008, HEAD - SILL - 0.1, M["glass"], a + (i + 0.5) * w / n, y_in - s * (0.04 if i % 2 else 0.08), SILL + 0.05, bv=0)
        # roller blind, rolled ~35% down
        box(w + 0.08, 0.1, 0.1, M["frame"], cx, y_in + s * 0.08, HEAD + 0.02, bv=0.01)
        box(w, 0.004, 0.42, M["blind"], cx, y_in + s * 0.06, HEAD - 0.40, bv=0)
        box(w, 0.02, 0.02, M["frame"], cx, y_in + s * 0.06, HEAD - 0.42, bv=0)
    # accent piers
    for px in PIERS:
        box(0.6, CB, H, M["accent"], px, y_in + s * CB / 2, 0, bv=0.008)
    # deep sill (solid surface) between piers, flush with countertop back
    for a, b in WINS:
        box(b - a, CB + 0.02, 0.025, M["top"], (a + b) / 2, y_in + s * CB / 2, SILL - 0.025, bv=0.003)

OVENS_X = []
def counters(side):
    global TAG; TAG = "벽카운터"
    y_in = W if side else 0.0; s = -1 if side else 1
    x0, x1 = 4.6, 10.6
    ln = x1 - x0; cx = (x0 + x1) / 2
    yb, yf = y_in + s * CB, y_in + s * CF
    ym = (yb + yf) / 2; d = CF - CB
    # legs
    for kx in range(5):   # STS 오픈 작업대 다리 (전체 높이)
        x = x0 + 0.04 + kx * (ln - 0.08) / 4
        for dy in (0.04, d - 0.04): box(0.04, 0.04, TOP - 0.04, M["sts"], x, yb + s * dy, 0, bv=0.003)
    box(ln - 0.04, d - 0.06, 0.02, M["sts"], cx, ym, 0.22, bv=0.002)                       # 하부 선반
    box(ln, 0.03, 0.08, M["sts"], cx, yf - s * 0.015, TOP - 0.12, bv=0.003)                # 앞 레일
    ctop = box(ln + 0.02, d + 0.03, 0.04, M["stop"], cx, ym + s * 0.015, TOP - 0.04, bv=0.004)
    box(ln, 0.015, 0.10, M["stop"], cx, yb + s * 0.008, TOP, bv=0.002)                    # STS 백스플래시 H100
    colors = [M["red"], M["yellow"], M["blue"], M["green"]]
    sw = ln / 2
    for i in range(2):        # 벽 카운터: 제빵 오븐 2대 (컨벡션, 4단 트레이)
        TAG = f"제빵오븐_{'B' if side else 'A'}{i + 1}"
        ox = x0 + (i + 0.5) * sw; OVENS_X.append(ox) if side == 0 else None
        ow, od, oh = 0.75, 0.62, 0.58
        box(ow, od, 0.04, M["rubber"], ox, ym, TOP, bv=0.004)                     # feet plinth
        box(ow, od, oh, M["sts"], ox, ym, TOP + 0.04, bv=0.008)
        fy = ym + s * od / 2
        box(0.52, 0.012, 0.42, M["black"], ox - 0.07, fy + s * 0.004, TOP + 0.10, bv=0.004)   # glass door
        box(0.03, 0.03, 0.34, M["stsdark"], ox + 0.17, fy + s * 0.025, TOP + 0.14, bv=0.01)     # handle
        box(0.14, 0.012, 0.48, M["rubber"], ox + 0.29, fy + s * 0.004, TOP + 0.08, bv=0.003)    # control panel
        for k2 in range(3): cyl(0.018, 0.012, M["sts"], 0, 0, 0, seg=24).location = (ox + 0.29, fy + s * 0.012, TOP + 0.45 - k2 * 0.12)
        for o in list(col.objects)[-3:]: o.rotation_euler = (math.pi / 2, 0, 0)
        # 냉각 랙 + 반죽 볼 (작업 공간)
        TAG = "벽카운터_소품"
        rx = ox + 0.95 if i == 0 else ox - 0.95
        box(0.45, 0.33, 0.02, M["stsdark"], rx, ym, TOP, bv=0.003)
        for gx in range(5): box(0.004, 0.31, 0.012, M["sts"], rx - 0.2 + gx * 0.1, ym, TOP + 0.02, bv=0)
        box(0.42, 0.3, 0.012, M["tray"], rx, ym, TOP + 0.032, bv=0.003)
        random.seed(i * 7 + side)
        if (i + side) % 2 == 0:
            for bxi in range(3):
                for byi in range(2): ellip(0.045, 0.045, 0.028, M["bread"], rx - 0.13 + bxi * 0.13, ym - 0.07 + byi * 0.14, TOP + 0.044)
        else:
            for byi in range(2): ellip(0.15, 0.055, 0.05, M["bread"], rx, ym - 0.07 + byi * 0.14, TOP + 0.044, rot=random.uniform(-0.1, 0.1))
        if i % 2 == 0:
            bowl(0.16, 0.09, M["sts"], ox - 0.85, ym, TOP); cyl(0.13, 0.005, M["flour"], ox - 0.85, ym, TOP + 0.06, seg=40)
            rp = cyl(0.025, 0.42, M["wood"], 0, 0, 0, seg=24); rp.location = (ox - 0.85, ym + 0.12 * (-1 if side else 1) * -1, TOP + 0.025); rp.rotation_euler = (0, math.pi / 2, 0.2)
        # tea towel on oven handle
        tw = box(0.14, 0.008, 0.3, M["towel"], ox + 0.17, ym + s * (od / 2 + 0.05), TOP + 0.16, bv=0)
    TAG = "벽카운터"
    # pedal bins
    for j in range(2):
        bx = x1 + 0.35 + j * 0.42; by = y_in + s * 0.45
        cyl(0.17, 0.55, M["stsdark"] if j else M["plastic_g"], bx, by, 0.02, seg=48)
        cyl(0.175, 0.03, M["sts"], bx, by, 0.57, seg=48)
        box(0.12, 0.06, 0.02, M["rubber"], bx, by + s * 0.18, 0.0, bv=0.004)
    # herbs on sill
    TAG = "소품_화분"
    for a, b in WINS[:2]:
        for k in range(3):
            px = a + 0.6 + k * 0.35; py = y_in + s * 0.14
            cyl(0.06, 0.1, M["terracotta"], px, py, SILL, seg=24, r2=0.07)
            plant(px, py, SILL + 0.1)


# ---------------------------------------------------------------- back wall storage (x = L)
TAG = "수납장_냉장고"
d = 0.6; xs = L - d / 2; y0, y1 = 1.0, W - 1.0; n = 12; cw = (y1 - y0) / n
box(d, y1 - y0, 0.1, M["cove"], xs, (y0 + y1) / 2, 0, bv=0)
for i in range(n):
    yc = y0 + (i + 0.5) * cw
    box(d, cw - 0.006, 1.15, M["oak"], xs, yc, 0.1, bv=0.003)
    box(d, cw - 0.006, 1.2, M["door"], xs, yc, 1.27, bv=0.003)            # carcass upper
    box(0.01, cw - 0.12, 1.06, M["glass"], L - d - 0.006, yc, 1.34, bv=0)
    box(0.016, cw - 0.04, 0.06, M["frame"], L - d - 0.006, yc, 1.29, bv=0.002)
    box(0.016, cw - 0.04, 0.06, M["frame"], L - d - 0.006, yc, 2.40, bv=0.002)
    hy = yc + (cw / 2 - 0.06) * (1 if i % 2 else -1)
    box(0.025, 0.02, 0.22, M["stsdark"], L - d - 0.02, hy, 0.95, bv=0.004)
    for sz in (1.72, 2.06):
        box(0.5, cw - 0.06, 0.012, M["top"], xs, yc, sz, bv=0)
        for k in range(3):
            box(0.22, 0.14, 0.16 + 0.03 * (k % 2), M["ac"], xs + 0.05, yc - 0.17 + k * 0.17, sz + 0.012, bv=0.01)
# existing refrigerator (reused) at front corner
box(0.70, 0.72, 1.80, M["ac"], 0.38, 8.55, 0.02, bv=0.012)
box(0.012, 0.70, 0.004, M["grille"], 0.735, 8.55, 1.22, bv=0)
box(0.02, 0.03, 0.5, M["stsdark"], 0.75, 8.25, 1.3, bv=0.006); box(0.02, 0.03, 0.4, M["stsdark"], 0.75, 8.25, 0.7, bv=0.006)
# UV dish sterilizer cabinet in corner
M["green_cab"] = mat("existing_green_cabinet", (0.20, 0.55, 0.22), rough=0.4)
box(0.6, 0.75, 1.8, M["green_cab"], L - 0.3, 0.55, 0.1, bv=0.006)
box(0.01, 0.6, 0.9, M["glass"], L - 0.605, 0.55, 0.95, bv=0)
# aprons on hooks at end panel
for k, m in enumerate([M["apron_r"], M["apron_n"], M["apron_r"]]):
    box(0.015, 0.28, 0.6, m, L - d - 0.02, W - 1.2 - k * 0.32, 1.05, bv=0)

def hood(x, y, w=0.9, d=0.68):
    box(w, d, 0.05, M["sts"], x, y, 1.68, bv=0.003)
    me = bpy.data.meshes.new("canopy"); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.7071, radius2=0.2475, depth=0.2)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(math.pi / 4, 3, "Z"))
    bmesh.ops.scale(bm, vec=(w, d, 1), verts=bm.verts); bm.to_mesh(me); bm.free(); me.materials.append(M["sts"])
    ob = add_obj("canopy", me, None, (x, y, 1.73 + 0.1)); bevel(ob, 0.003, 2)
    box(w * 0.35, d * 0.36, H - 1.93, M["sts"], x, y, 1.93, bv=0.003)
    box(w - 0.06, d - 0.06, 0.002, M["grille"], x, y, 1.679, bv=0)
    for dy_ in (-0.2, 0.2): box(0.05, 0.05, 0.004, M["led"], x + 0.25, y + dy_, 1.677, bv=0)

def faucet(x, y, dirn):
    """gooseneck: base at (x,y), spout arcs toward +dirn*y"""
    cyl(0.026, 0.04, M["sts"], x, y, TOP, seg=32)
    cyl(0.014, 0.26, M["sts"], x, y, TOP + 0.04, seg=24)
    R0, zc, n = 0.085, TOP + 0.30, 10
    pts = [(x, y + dirn * (R0 - R0 * math.cos(t)), zc + R0 * math.sin(t)) for t in [i * math.pi / n for i in range(n + 1)]]
    for a, b in zip(pts, pts[1:]): rod(a, b, 0.013, M["sts"], seg=20)
    rod(pts[-1], (pts[-1][0], pts[-1][1], pts[-1][2] - 0.06), 0.013, M["sts"], seg=20)
    rod((x + 0.02, y, TOP + 0.2), (x + 0.09, y, TOP + 0.23), 0.006, M["sts"], seg=10)
def tomato(x, y, z, r=0.034):
    me = bpy.data.meshes.new("tom"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    bmesh.ops.scale(bm, vec=(1, 1, 0.82), verts=bm.verts)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); me.materials.append(M["tomato"]); add_obj("tomato", me, None, (x, y, z + r * 0.82))
    cyl(0.004, 0.01, M["leaf"], x, y, z + r * 1.62, seg=6)
def ellip(sx, sy, sz, mt, x, y, z, rot=0.0, sub=3):
    me = bpy.data.meshes.new("el"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); me.materials.append(mt); ob = add_obj("el", me, None, (x, y, z + sz)); ob.rotation_euler = (0, 0, rot); return ob
def carrot(x, y, z, rot):
    ob = cyl(0.018, 0.17, M["carrot"], 0, 0, 0, seg=16, r2=0.004); ob.location = (x, y, z + 0.018); ob.rotation_euler = (math.pi / 2, 0, rot)
def knife(x, y, z, rot):
    for (l, w_, h_, mt, off) in ((0.17, 0.026, 0.0025, M["sts"], 0.0), (0.11, 0.022, 0.016, M["rubber"], -0.14)):
        ob = box(l, w_, h_, mt, 0, 0, 0, bv=0.001 if h_ > 0.01 else 0)
        ob.location = (x + off * math.cos(rot), y + off * math.sin(rot), z + h_ / 2); ob.rotation_euler = (0, 0, rot)
def paper(x, y, z, rot, w=0.21, h=0.297):
    ob = box(w, h, 0.0008, M["paper"], 0, 0, 0, bv=0); ob.location = (x, y, z + 0.0004); ob.rotation_euler = (0, 0, rot)
    for i in range(6):
        ln = box(w * (0.75 if i % 3 else 0.5), 0.006, 0.0002, M["ink"], 0, 0, 0, bv=0)
        ox, oy = -0.01, h / 2 - 0.04 - i * 0.03
        ln.location = (x + ox * math.cos(rot) - oy * math.sin(rot), y + ox * math.sin(rot) + oy * math.cos(rot), z + 0.0009); ln.rotation_euler = (0, 0, rot)
def props_island(x, y, hy, sy, inw, idx):
    random.seed(100 + idx)
    bx, by = x - 0.15, y
    for k3 in range(3): tomato(bx - 0.1 + k3 * 0.07 + random.uniform(-0.01, 0.01), by + 0.06 + random.uniform(-0.02, 0.02), TOP + 0.018)
    knife(bx + 0.02, by - 0.06, TOP + 0.018, random.uniform(-0.3, 0.3))
    if idx % 2: carrot(x + 0.33, y - 0.2 * inw, TOP, random.uniform(0, 3)); carrot(x + 0.36, y - 0.15 * inw, TOP, random.uniform(0, 3))
    else:
        for k3 in range(4): ellip(0.022, 0.022, 0.028, M["egg"], x + 0.25 + (k3 % 2) * 0.05, y + 0.02 + (k3 // 2) * 0.05, TOP + 0.02, sub=2)
    paper(x - 0.42, y + 0.15 * inw, TOP, random.uniform(-0.25, 0.25))
    if idx % 3 == 0:
        bowl(0.11, 0.06, M["sts"], x - 0.35, y - 0.25 * inw, TOP); cyl(0.085, 0.005, M["flour"], x - 0.35, y - 0.25 * inw, TOP + 0.04, seg=32)
    # towel hanging over island end
    tw = box(0.012, 0.26, 0.34, M["towel"], x + 0.612, y + random.uniform(-0.3, 0.3), TOP - 0.3, bv=0)

def wall_props():
    global TAG; TAG = "소품_게시물"
    # cork notice board + posters on front accent wall (x=0)
    for (yc, wdt) in ((0.9, 0.9), (W - 0.9, 0.9)):
        pass
    box(0.02, 1.2, 0.8, M["cork"], 0.04, 6.95 + 0.0, 1.3, bv=0.004)
    box(0.024, 1.24, 0.84, M["frame"], 0.035, 6.95, 1.28, bv=0.004)
    for i, (py, pz, c) in enumerate(((6.62, 1.62, M["poster_r"]), (6.98, 1.58, M["poster_b"]), (7.3, 1.64, M["poster_r"]), (6.75, 1.38, M["poster_b"]), (7.15, 1.36, M["poster_r"]))):
        box(0.003, 0.21, 0.297, M["paper"], 0.052, py, pz - 0.15, bv=0)
        box(0.003, 0.19, 0.04, c, 0.054, py, pz + 0.09, bv=0)
        for j in range(5): box(0.002, 0.16 if j % 2 else 0.12, 0.007, M["ink"], 0.055, py, pz + 0.04 - j * 0.035, bv=0)
    # safety poster board (framed) near storage on back wall end panel
    for k3, yy in enumerate((0.95 + 0.0,)):
        pass
    # sockets on oven backsplash
    for side in (0, 1):
        yb = (CB + 0.012) if side == 0 else (W - CB - 0.012)
        for ox in OVENS_X:
            for dxs in (-0.55, 0.55):
                box(0.085, 0.012, 0.085, M["door"], ox + dxs, yb, TOP + 0.08, bv=0.003)
                box(0.03, 0.004, 0.03, M["grille"], ox + dxs, yb + (0.007 if side == 0 else -0.007), TOP + 0.108, bv=0)
    TAG = "기타"

long_wall(0); long_wall(1); counters(0); counters(1); wall_props()

# ---------------------------------------------------------------- front wall (x = 0)
TAG = "칠판_TV_시연대"
box(0.03, 6.2, H, M["accent"], 0.015, W / 2, 0, bv=0)
box(0.04, 4.3, 1.25, M["frame"], 0.04, W / 2, 0.85, bv=0.006)
box(0.03, 4.2, 1.17, M["board"], 0.065, W / 2, 0.89, bv=0.002)
box(0.06, 4.3, 0.04, M["frame"], 0.07, W / 2, 0.84, bv=0.004)   # marker tray
for y in (1.45, W - 1.45):
    box(0.06, 1.46, 0.84, M["rubber"], 0.06, y, 1.32, bv=0.006)
    box(0.004, 1.40, 0.78, M["screen"], 0.092, y, 1.35, bv=0)
# wall clock
clk = cyl(0.16, 0.04, M["rubber"], 0.0, 0.0, 0, seg=48); clk.rotation_euler = (0, math.pi / 2, 0)
clk.location = (0.035, W / 2, 2.40)
c2 = cyl(0.145, 0.042, M["paper"], 0.0, 0.0, 0, seg=48); c2.rotation_euler = (0, math.pi / 2, 0); c2.location = (0.055, W / 2, 2.40)
# fire extinguisher
cyl(0.075, 0.5, M["red"], 0.18, 7.95, 0.02, seg=32); cyl(0.03, 0.08, M["rubber"], 0.18, 7.95, 0.52, seg=16)
# teacher demo island
dx, dy = 2.0, W / 2
for a in (-0.42, 0.42):
    for b in (-1.27, 1.27): box(0.04, 0.04, TOP - 0.04, M["sts"], dx + a, dy + b, 0, bv=0.003)
box(0.86, 2.56, 0.02, M["sts"], dx, dy, 0.22, bv=0.002)
itop = box(0.94, 2.64, 0.04, M["stop"], dx, dy, TOP - 0.04, bv=0.004)
box(0.52, 0.6, 0.008, M["black"], dx, dy - 0.6, TOP, bv=0.002)
box(0.35, 0.25, 0.02, M["board_w"], dx + 0.05, dy + 0.1, TOP, bv=0.004)
bowl(0.14, 0.08, M["sts"], dx - 0.1, dy - 0.15, TOP)

# ---------------------------------------------------------------- student tables
def rod(p0, p1, r, mt, seg=12):
    p0, p1 = Vector(p0), Vector(p1); v = p1 - p0
    ob = cyl(r, round(v.length, 4), mt, 0, 0, 0, seg=seg)
    ob.location = (p0 + p1) / 2; ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = v.to_track_quat("Z", "Y")
    return ob
def stool(x, y):
    x += random.uniform(-0.04, 0.04); y += random.uniform(-0.04, 0.04); a0 = random.uniform(0, 1.57)
    seat = cyl(0.175, 0.03, M["wood"], x, y, 0.615, seg=48); seat.rotation_euler = (0, 0, a0)
    if not seat.modifiers: bevel(seat, 0.008, 3)
    cyl(0.14, 0.02, M["sts"], x, y, 0.595, seg=40)
    for k2 in range(4):
        a = a0 + math.pi / 4 + k2 * math.pi / 2
        rod((x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), 0.6), (x + 0.19 * math.cos(a), y + 0.19 * math.sin(a), 0.012), 0.011, M["sts"])
        cyl(0.014, 0.012, M["rubber"], x + 0.19 * math.cos(a), y + 0.19 * math.sin(a), 0, seg=12)
    rr = 0.19 - 0.07 * 0.26 / 0.6; n = 16
    for k2 in range(n):
        a, b2 = a0 + k2 * 2 * math.pi / n, a0 + (k2 + 1) * 2 * math.pi / n
        rod((x + rr * math.cos(a), y + rr * math.sin(a), 0.26), (x + rr * math.cos(b2), y + rr * math.sin(b2), 0.26), 0.008, M["sts"], seg=8)
COLS = [M["red"], M["yellow"], M["blue"], M["green"]]
def island(x, y, idx, inward):
    """학생 조리 아일랜드 1.2(x) × 1.8(y): 싱크 + 2구 인덕션 + 후드. inward=+1이면 싱크가 +y쪽"""
    global TAG; TAG = f"조리아일랜드_{idx + 1}"
    ix, iy = 1.2, 1.8
    sy, hy = y + inward * 0.5, y - inward * 0.5
    for a in (-1, 1):
        for b in (-1, 1):
            box(0.04, 0.04, TOP - 0.04, M["sts"], x + a * (ix / 2 - 0.04), y + b * (iy / 2 - 0.04), 0, bv=0.003)
            cyl(0.024, 0.012, M["rubber"], x + a * (ix / 2 - 0.04), y + b * (iy / 2 - 0.04), 0, seg=12)
    box(ix - 0.08, iy - 0.08, 0.02, M["sts"], x, y, 0.22, bv=0.002)                          # 하부 선반 (오픈)
    for b in (-1, 1): box(ix, 0.03, 0.08, M["sts"], x, y + b * (iy / 2 - 0.015), TOP - 0.12, bv=0.003)
    for a in (-1, 1): box(0.03, iy, 0.08, M["sts"], x + a * (ix / 2 - 0.015), y, TOP - 0.12, bv=0.003)
    box(ix - 0.1, 0.62, TOP - 0.26, M["sts"], x, sy, 0.22, bv=0.003)                         # 싱크 하부장 (배관 은폐)
    for a in (-1, 1):
        box(0.018, 0.6, 0.56, M["doorAcc"], x + a * (ix / 2 - 0.05), sy, 0.24, bv=0.002)
        box(0.022, 0.14, 0.014, M["stsdark"], x + a * (ix / 2 - 0.035), sy, 0.72, bv=0.003)
    top = box(ix + 0.04, iy + 0.04, 0.04, M["stop"], x, y, TOP - 0.04, bv=0.005)
    sink_cut(top, x, sy, 0.48, 0.4)
    faucet(x, sy + inward * 0.29, -inward)
    cyl(0.032, 0.17, M["soap"], x + 0.45, sy + inward * 0.22, TOP, seg=24)
    # induction
    box(0.58, 0.5, 0.008, M["black"], x, hy, TOP, bv=0.002)
    for dx in (-0.14, 0.14):
        cyl(0.095, 0.0012, M["grille"], x + dx, hy, TOP + 0.008, seg=48)
        cyl(0.088, 0.0016, M["black"], x + dx, hy, TOP + 0.008, seg=48)
    if idx % 2 == 0:
        cyl(0.12, 0.12, M["sts"], x - 0.14, hy, TOP + 0.009, seg=48)
        cyl(0.125, 0.008, M["sts"], x - 0.14, hy, TOP + 0.129, seg=48)
        cyl(0.015, 0.03, M["rubber"], x - 0.14, hy, TOP + 0.137, seg=12)
    else:
        cyl(0.13, 0.05, M["black"], x + 0.14, hy, TOP + 0.009, seg=48)
        box(0.03, 0.25, 0.02, M["rubber"], x + 0.14, hy + inward * 0.25, TOP + 0.045, bv=0.006)
    # prep
    box(0.4, 0.28, 0.018, M["board_w"], x - 0.15, y, TOP, bv=0.004)
    bowl(0.13, 0.07, M["sts"], x + 0.3, y + 0.05, TOP)
    # island number plate
    box(0.012, 0.12, 0.12, COLS[idx % 4], x - ix / 2 + 0.035, sy + 0.2, 0.5, bv=0.002)
    props_island(x, y, hy, sy, inward, idx)
    # stools along long sides
    for a in (-1, 1):
        for b in (-0.4, 0.4): stool(x + a * 0.85, y + b)
k = 0
for tx in (4.2, 6.6, 9.0, 11.4):
    for ty, inward in ((3.0, 1), (6.0, -1)): island(tx, ty, k, inward); k += 1

# ---------------------------------------------------------------- ceiling services
TAG = "천장설비"
LEDS = [(x, y) for y in (1.6, 3.5, 5.5, 7.4) for x in (1.8, 4.2, 6.6, 9.0, 11.4, 13.6)]
for x, y in LEDS:
    box(1.2, 0.2, 0.03, M["frame"], x, y, H - 0.03, bv=0.003)
    box(1.17, 0.17, 0.002, M["led"], x, y, H - 0.032, bv=0)
for x, y in ((5.4, 1.8), (10.2, 1.8), (5.4, 7.2), (10.2, 7.2)):
    box(0.95, 0.95, 0.05, M["ac"], x, y, H - 0.05, bv=0.01)
    box(0.42, 0.42, 0.004, M["grille"], x, y, H - 0.054, bv=0)
    for a in (-1, 1):
        box(0.7, 0.08, 0.004, M["rubber"], x, y + a * 0.36, H - 0.053, bv=0)
        box(0.08, 0.7, 0.004, M["rubber"], x + a * 0.36, y, H - 0.053, bv=0)
for x, y in ((6.0, 3.0), (6.0, 6.0), (10.8, 3.0), (10.8, 6.0)):   # 덕트형 천장 환기팬
    box(0.46, 0.46, 0.03, M["ac"], x, y, H - 0.03, bv=0.004); box(0.36, 0.36, 0.004, M["grille"], x, y, H - 0.034, bv=0)
for x, y in ((2.5, 4.5), (7.0, 1.6), (7.0, 7.4), (11.5, 4.5)): cyl(0.06, 0.04, M["ac"], x, y, H - 0.04, seg=32)

# ---------------------------------------------------------------- exterior
TAG = "외부_참고"
plane(80, 80, M["ground"], L / 2, W / 2, -0.06)
box(L + 10, 0.6, 4.5, M["stone"], L / 2, W + 1.6, -0.1, bv=0)                # retaining wall (옹벽쪽)
box(L + 12, 1.0, 9.0, M["brick"], L / 2, -9.0, -0.1, bv=0)                   # facing school building
for i in range(8):
    wx = -2 + i * 2.6
    box(1.6, 0.05, 1.3, M["glass"], wx, -8.47, 1.2, bv=0); box(1.6, 0.05, 1.3, M["glass"], wx, -8.47, 4.6, bv=0)

# ---------------------------------------------------------------- lighting
world = bpy.data.worlds.new("w"); scn.world = world; world.use_nodes = True
wn = world.node_tree; bg = wn.nodes["Background"]
_hdr = os.path.join(TEXDIR, "urban_courtyard_02.hdr") if TEXDIR else ""
if _hdr and os.path.exists(_hdr):
    env = wn.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(_hdr)
    wtc = wn.nodes.new("ShaderNodeTexCoord"); wmp = wn.nodes.new("ShaderNodeMapping"); wmp.inputs["Rotation"].default_value = (0, 0, math.radians(110))
    wn.links.new(wtc.outputs["Generated"], wmp.inputs["Vector"]); wn.links.new(wmp.outputs["Vector"], env.inputs["Vector"])
    wn.links.new(env.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.9
else:
    sky = wn.nodes.new("ShaderNodeTexSky")
    wn.links.new(sky.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.35

sun_d = bpy.data.lights.new("sun", "SUN"); sun_d.energy = 3.2; sun_d.angle = math.radians(1.0)
sun_d.color = (1.0, 0.93, 0.84)
sun = bpy.data.objects.new("sun", sun_d); col.objects.link(sun)
sun.rotation_euler = (math.radians(55), 0, math.radians(200))   # light enters through y=0 windows

for x, y in LEDS:
    ld = bpy.data.lights.new("panel", "AREA"); ld.shape = "RECTANGLE"; ld.size = 1.15; ld.size_y = 0.16
    ld.energy = 30; ld.color = (1.0, 0.96, 0.9)
    lo = bpy.data.objects.new("panel", ld); lo.location = (x, y, H - 0.04); col.objects.link(lo)
for side in (0, 1):
    y = 0.0 if side == 0 else W
    for a, b in WINS:
        ld = bpy.data.lights.new("portal", "AREA"); ld.shape = "RECTANGLE"; ld.size = b - a; ld.size_y = HEAD - SILL
        try: ld.cycles.is_portal = True
        except Exception: pass
        lo = bpy.data.objects.new("portal", ld); col.objects.link(lo)
        lo.location = ((a + b) / 2, y + (0.12 if side == 0 else -0.12), (SILL + HEAD) / 2)
        lo.rotation_euler = (math.radians(90) * (1 if side == 0 else -1), 0, 0)
        lo.rotation_euler = (math.radians(-90), 0, 0) if side == 0 else (math.radians(90), 0, 0)

# ---------------------------------------------------------------- render settings
scn.render.engine = "CYCLES"
cy = scn.cycles
cy.device = "CPU"
cy.samples = 40 if Q == "draft" else 200
cy.adaptive_threshold = 0.03 if Q == "draft" else 0.012
cy.use_denoising = True
try: cy.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
cy.max_bounces = 10; cy.diffuse_bounces = 6; cy.glossy_bounces = 4; cy.transmission_bounces = 8
cy.caustics_reflective = False; cy.caustics_refractive = False
cy.blur_glossy = 1.0
scn.render.resolution_x = 960 if Q == "draft" else 1600
scn.render.resolution_y = 600 if Q == "draft" else 1000
scn.render.image_settings.file_format = "JPEG"; scn.render.image_settings.quality = 92
try:
    scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
scn.view_settings.exposure = -0.95
scn.render.threads_mode = "AUTO"

cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d); col.objects.link(cam)
scn.camera = cam
VIEWDEF = {   # pos, look-at, focal mm, shift_y, two-point (vertical lines straight)
    "overview": ((0.6, 7.55, 1.58), (12.5, 2.6, 1.2), 22, -0.07, True),
    "back":     ((14.25, 4.5, 1.58), (0.0, 4.5, 1.2), 22, -0.06, True),
    "station":  ((7.75, 4.45, 1.5), (9.0, 6.0, 0.92), 30, 0.0, False),
    "wide":     ((13.95, 7.7, 1.62), (2.0, 1.6, 1.1), 22, -0.07, True),
    "aerial_sw": ((-3.2, -5.4, 11.0), (7.4, 4.4, 0.4), 37, 0.0, False),
    "aerial_ne": ((18.6, 14.6, 11.0), (7.4, 4.6, 0.4), 37, 0.0, False),
}
bpy.context.view_layer.update()
_ORIG = {o.name: o.hide_render for o in bpy.data.objects}
def _bb(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
_BB = {o.name: _bb(o) for o in bpy.data.objects if o.type == "MESH"}
def _cut(v):
    """조감도: 천장·천장설비·외부 건물과 카메라 쪽 벽을 걷어냄"""
    for o in bpy.data.objects:
        o.hide_render = _ORIG.get(o.name, False)
        if not v.startswith("aerial") or o.type != "MESH" or o.hide_render: continue
        tag = o.get("tag", ""); mn, mx = _BB[o.name]
        if o.name.endswith("|p") and tag.startswith("외부"): continue          # ground plane stays
        if tag.startswith("외부"): o.hide_render = True; continue
        if mn[2] > 2.5 and not tag.startswith("조리아일랜드"): o.hide_render = True; continue
        if v == "aerial_sw" and (mx[1] <= 0.31 or mx[0] <= 0.12): o.hide_render = True
        if v == "aerial_ne" and (mn[1] >= W - 0.31 or mn[0] >= L - 0.62): o.hide_render = True
for v in VIEWS:
    _cut(v)
    scn.view_settings.exposure = -1.6 if v.startswith("aerial") else -0.95
    pos, look, f, shy, two = VIEWDEF[v]
    cam.location = pos; cam_d.lens = f; cam_d.sensor_width = 36; cam_d.shift_y = shy
    dvec = Vector(look) - Vector(pos)
    yaw = math.atan2(dvec.y, dvec.x) - math.pi / 2
    if two:
        cam.rotation_euler = (math.pi / 2, 0, yaw)
    else:
        pitch = math.atan2(dvec.z, math.hypot(dvec.x, dvec.y))
        cam.rotation_euler = (math.pi / 2 + pitch, 0, yaw)
    cam_d.dof.use_dof = (v == "station")
    if v == "station": cam_d.dof.focus_distance = (Vector((9.0, 6.0, 0.9)) - Vector(pos)).length * 0.9; cam_d.dof.aperture_fstop = 4.0
    scn.render.filepath = os.path.join(OUT, f"{v}.jpg")
    bpy.ops.render.render(write_still=True)
    print("rendered", v, flush=True)
