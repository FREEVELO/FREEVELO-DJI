"""blender_scene.py 모델을 SketchUp 2017 Make에서 불러올 수 있는 COLLADA(.dae)로 내보냅니다.

사용: python export_sketchup_dae.py OUT.dae
SketchUp: 파일 > 가져오기 > COLLADA(*.dae). 단위 m, Z-up. 태그(그룹)별로 묶여 들어옵니다.
베벨(모서리 둥글림)은 꺼서 면 수를 줄이고, 외부 배경·화분 잎·조명은 빼고 내보냅니다.
"""
import sys, os, math
from xml.sax.saxutils import escape
DAE_OUT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = ["blender_scene.py", "/tmp", "draft", "none"]
exec(open(os.path.join(HERE, "blender_scene.py"), encoding="utf-8").read())

SKIP = ("외부_참고", "소품_화분")
FALLBACK = {"beech": (0.80, 0.62, 0.42), "cutting_board": (0.84, 0.68, 0.48), "ceiling_tile": (0.93, 0.93, 0.92),
            "window_glass": (0.80, 0.90, 0.92), "roller_blind": (0.90, 0.88, 0.83), "apron_r": (0.75, 0.25, 0.25),
            "apron_n": (0.2, 0.3, 0.5)}
def srgb(c): return (c * 12.92) if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
def mat_color(m):
    if m.name in FALLBACK: return FALLBACK[m.name], (0.45 if "glass" in m.name else 1.0)
    try:
        b = m.node_tree.nodes["Principled BSDF"]; c = b.inputs["Base Color"].default_value
        return tuple(srgb(x) for x in c[:3]), 1.0
    except Exception: return (0.8, 0.8, 0.8), 1.0

for ob in bpy.data.objects:
    for md in ob.modifiers:
        if md.type == "BEVEL": md.show_viewport = False; md.show_render = False
dg = bpy.context.evaluated_depsgraph_get()

mats = {}; geoms = {}; nodes = {}
def gid(ob):
    key = ob.data.name if not ob.modifiers else ob.name
    if key in geoms: return geoms[key][0]
    ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    vs = [f"{v.co.x:.5f} {v.co.y:.5f} {v.co.z:.5f}" for v in me.vertices]
    groups = {}
    for t in me.loop_triangles:
        mi = me.materials[t.material_index].name if me.materials else "default"
        groups.setdefault(mi, []).extend(t.vertices)
    for mn in groups:
        if mn not in mats: mats[mn] = mat_color(bpy.data.materials[mn]) if mn in bpy.data.materials else ((0.8, 0.8, 0.8), 1.0)
    i = f"g{len(geoms)}"
    geoms[key] = (i, vs, groups); ev.to_mesh_clear()
    return i

for ob in bpy.data.objects:
    if ob.type != "MESH" or ob.hide_render: continue
    tag = ob.get("tag", "기타")
    if tag.startswith(SKIP): continue
    g = gid(ob)
    m = ob.matrix_world
    mtx = " ".join(f"{m[r][c]:.6f}" for r in range(4) for c in range(4))
    nodes.setdefault(tag, []).append((g, mtx))

def mid(n): return "m_" + "".join(ch if ch.isalnum() else "_" for ch in n)
o = ['<?xml version="1.0" encoding="utf-8"?>',
     '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">',
     '<asset><contributor><authoring_tool>hanbit-home-ec-remodel export</authoring_tool></contributor>'
     '<unit name="meter" meter="1"/><up_axis>Z_UP</up_axis></asset>', '<library_effects>']
for n, (c, a) in mats.items():
    o.append(f'<effect id="{mid(n)}-fx"><profile_COMMON><technique sid="c"><lambert><diffuse><color>{c[0]:.4f} {c[1]:.4f} {c[2]:.4f} 1</color></diffuse>'
             + (f'<transparency><float>{a}</float></transparency>' if a < 1 else '') + '</lambert></technique></profile_COMMON></effect>')
o.append('</library_effects><library_materials>')
for n in mats: o.append(f'<material id="{mid(n)}" name="{escape(n)}"><instance_effect url="#{mid(n)}-fx"/></material>')
o.append('</library_materials><library_geometries>')
for key, (i, vs, groups) in geoms.items():
    o.append(f'<geometry id="{i}"><mesh><source id="{i}-p"><float_array id="{i}-pa" count="{len(vs)*3}">{" ".join(vs)}</float_array>'
             f'<technique_common><accessor source="#{i}-pa" count="{len(vs)}" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>'
             f'<vertices id="{i}-v"><input semantic="POSITION" source="#{i}-p"/></vertices>')
    for mn, idx in groups.items():
        o.append(f'<triangles material="{mid(mn)}" count="{len(idx)//3}"><input semantic="VERTEX" source="#{i}-v" offset="0"/><p>{" ".join(map(str, idx))}</p></triangles>')
    o.append('</mesh></geometry>')
o.append('</library_geometries><library_visual_scenes><visual_scene id="scene" name="한빛중_가정실습실">')
for tag, lst in sorted(nodes.items()):
    o.append(f'<node id="{mid(tag)}" name="{escape(tag)}">')
    for k, (g, mtx) in enumerate(lst):
        mlist = next(v[2] for v in geoms.values() if v[0] == g)
        binds = "".join(f'<instance_material symbol="{mid(mn)}" target="#{mid(mn)}"/>' for mn in mlist)
        o.append(f'<node name="{escape(tag)}_{k+1}"><matrix>{mtx}</matrix><instance_geometry url="#{g}"><bind_material><technique_common>{binds}</technique_common></bind_material></instance_geometry></node>')
    o.append('</node>')
o.append('</visual_scene></library_visual_scenes><scene><instance_visual_scene url="#scene"/></scene></COLLADA>')
open(DAE_OUT, "w", encoding="utf-8").write("\n".join(o))
ntri = sum(len(i)//3 for v in geoms.values() for i in v[2].values())
print("written", DAE_OUT, "groups", len(nodes), "objects", sum(map(len, nodes.values())), "unique geometries", len(geoms), "triangles", ntri)
