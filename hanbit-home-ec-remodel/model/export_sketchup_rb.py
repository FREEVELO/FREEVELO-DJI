"""blender_scene.py 모델을 SketchUp 2017 Make Ruby 콘솔에서 실행하는 스크립트(.rb)로 변환합니다.

사용: python export_sketchup_rb.py OUT.rb
SketchUp: 창(Window) > Ruby 콘솔 > load "C:/temp/hanbit_home_ec_lab.rb"
  → 레이어(태그)·재질·컴포넌트·장면(페이지)이 들어간 모델이 생성됩니다. 이후 .skp로 저장하십시오.
"""
import sys, os, math
RB_OUT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = ["blender_scene.py", "/tmp", "draft", "none"]
exec(open(os.path.join(HERE, "blender_scene.py"), encoding="utf-8").read())

IN = 39.37007874  # m → inch (SketchUp 내부 단위)
SKIP = ("외부_참고", "소품_화분")
FALLBACK = {"beech": (0.80, 0.62, 0.42), "beech_tex": (0.78, 0.60, 0.42), "cutting_board": (0.84, 0.68, 0.48),
            "board_tex": (0.70, 0.52, 0.36), "ceiling_tile": (0.93, 0.93, 0.92), "window_glass": (0.80, 0.90, 0.92),
            "roller_blind": (0.90, 0.88, 0.83), "apron_r": (0.75, 0.25, 0.25), "apron_n": (0.2, 0.3, 0.5),
            "plaster_tex": (0.92, 0.90, 0.86), "sage_tex": (0.62, 0.74, 0.67), "epoxy_floor_tex": (0.64, 0.66, 0.65),
            "towel_check": (0.90, 0.80, 0.80), "brushed_steel_v2": (0.80, 0.81, 0.82), "led_panel": (1.0, 1.0, 0.96)}
LAYER_KO = {"건축_바닥벽천장": "A_건축(바닥·벽)", "창호_기둥": "A_창호·기둥", "벽카운터": "F_벽카운터", "벽카운터_소품": "S_소품",
            "수납장_냉장고": "F_수납장·냉장고", "칠판_TV_시연대": "F_칠판·TV·시연대", "천장설비": "M_천장설비(후드 제외)",
            "소품_게시물": "S_소품", "기타": "S_소품"}
def layer_of(tag, ob):
    if tag.startswith("조리아일랜드"): return "F_조리아일랜드"
    if tag.startswith("제빵오븐"): return "E_제빵오븐"
    if tag == "건축_바닥벽천장" and ob.matrix_world.translation.z > 2.6: return "A_천장"
    return LAYER_KO.get(tag, "S_소품")

def srgb(c): return (c * 12.92) if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
def mat_color(m):
    if m.name in FALLBACK: return FALLBACK[m.name], (0.35 if "glass" in m.name else 1.0)
    try:
        b = m.node_tree.nodes["Principled BSDF"]; c = b.inputs["Base Color"].default_value
        return tuple(min(1, srgb(x)) for x in c[:3]), 1.0
    except Exception: return (0.8, 0.8, 0.8), 1.0

for ob in bpy.data.objects:
    for md in ob.modifiers:
        if md.type == "BEVEL": md.show_viewport = False; md.show_render = False
dg = bpy.context.evaluated_depsgraph_get()

geoms, mats, groups = {}, {}, {}
def geom(ob):
    key = ob.data.name if not ob.modifiers else ob.name
    if key in geoms: return geoms[key][0]
    ev = ob.evaluated_get(dg); me = ev.to_mesh()
    vs = [(v.co.x * IN, v.co.y * IN, v.co.z * IN) for v in me.vertices]
    polys = {}
    for p in me.polygons:
        if p.area < 1e-9: continue
        mn = me.materials[p.material_index].name if me.materials else "default"
        polys.setdefault(mn, []).append([i + 1 for i in p.vertices])
    for mn in polys:
        if mn not in mats: mats[mn] = mat_color(bpy.data.materials[mn]) if mn in bpy.data.materials else ((0.8, 0.8, 0.8), 1.0)
    gid = f"G{len(geoms):04d}"
    geoms[key] = (gid, vs, polys); ev.to_mesh_clear(); return gid

for ob in bpy.data.objects:
    if ob.type != "MESH" or ob.hide_render: continue
    tag = ob.get("tag", "기타")
    if tag.startswith(SKIP): continue
    g = geom(ob); m = ob.matrix_world
    arr = [m[r][c] * (IN if (c == 3 and r < 3) else 1) for c in range(4) for r in range(4)]
    groups.setdefault(tag, []).append((g, arr, layer_of(tag, ob)))

def rs(s): return s.replace("\\", "\\\\").replace("'", "\\'")
def f(x): return f"{x:.4f}".rstrip("0").rstrip(".") if abs(x) > 1e-9 else "0"
o = ["# encoding: UTF-8",
     "# 한빛중학교 가정실습실 리모델링 (개념설계) — SketchUp 2017 Make용 모델 생성 스크립트",
     "# 사용법: 창 > Ruby 콘솔 에서  load 'C:/temp/hanbit_home_ec_lab.rb'  (경로에 한글이 없는 폴더 권장)",
     "# 생성 후 파일 > 다른 이름으로 저장 (.skp). 치수는 사진 기반 추정치 — 실측 후 수정.",
     "module HanbitHomeEcLab",
     "  M = Sketchup.active_model",
     "  MATS = {}",
     "  def self.mat(name, r, g, b, a)",
     "    m = M.materials[name] || M.materials.add(name)",
     "    m.color = Sketchup::Color.new((r * 255).round, (g * 255).round, (b * 255).round)",
     "    m.alpha = a if a < 1.0",
     "    MATS[name] = m",
     "  end",
     "  def self.defn(name, pts, polys)",
     "    d = M.definitions.add(name)",
     "    polys.each do |mname, list|",
     "      pm = Geom::PolygonMesh.new(pts.size, list.size)",
     "      pts.each { |p| pm.add_point(Geom::Point3d.new(p[0], p[1], p[2])) }",
     "      list.each { |ix| begin; pm.add_polygon(*ix); rescue; end }",
     "      begin",
     "        d.entities.fill_from_mesh(pm, true, 12, MATS[mname], MATS[mname])",
     "      rescue => e",
     "        puts \"mesh #{name}: #{e.message}\"",
     "      end",
     "    end",
     "    d",
     "  end",
     "  def self.build",
     "    M.start_operation('한빛중 가정실습실 모델 생성', true)",
     "    M.options['UnitsOptions']['LengthUnit'] = 2 rescue nil   # mm",
     "    M.options['UnitsOptions']['LengthFormat'] = 0 rescue nil",
     "    layers = {}",
     "    lay = lambda { |n| layers[n] ||= (M.layers[n] || M.layers.add(n)) }"]
for n, (c, a) in mats.items():
    o.append(f"    mat('{rs(n)}', {f(c[0])}, {f(c[1])}, {f(c[2])}, {f(a)})")
o.append("    D = {} unless defined?(D)")
o.append("    defs = {}")
for key, (gid, vs, polys) in geoms.items():
    pts = ",".join(f"[{f(x)},{f(y)},{f(z)}]" for x, y, z in vs)
    pl = ",".join(f"'{rs(mn)}'=>[" + ",".join("[" + ",".join(map(str, p)) + "]" for p in lst) + "]" for mn, lst in polys.items())
    o.append(f"    defs['{gid}'] = defn('{gid}', [{pts}], {{{pl}}})")
for tag, lst in sorted(groups.items()):
    o.append(f"    g = M.entities.add_group; g.name = '{rs(tag)}'; g.layer = lay.call('{rs(lst[0][2])}')")
    for gid, arr, lname in lst:
        o.append(f"    i = g.entities.add_instance(defs['{gid}'], Geom::Transformation.new([{','.join(f(v) for v in arr)}])); i.layer = lay.call('{rs(lname)}')")
# scenes (pages)
mm = lambda v: f"{v * IN:.2f}"
scenes = [("I01 전경(칠판 쪽)", (0.6, 7.55, 1.58), (12.5, 2.6, 1.58), 22, []),
          ("I02 조리 아일랜드", (7.75, 4.45, 1.5), (9.0, 6.0, 0.92), 30, []),
          ("I03 뒤쪽→칠판", (14.25, 4.5, 1.58), (0.0, 4.5, 1.58), 22, []),
          ("I04 대각선(오븐 카운터)", (13.95, 7.7, 1.62), (2.0, 1.6, 1.62), 22, []),
          ("I05 벽 오븐 카운터", (7.0, 3.2, 1.45), (5.2, 0.4, 1.1), 28, []),
          ("P01 평면(천장 숨김)", None, None, 0, ["A_천장", "M_천장설비(후드 제외)"]),
          ("P02 조감(천장 숨김)", (-4.0, -6.0, 10.0), (7.5, 4.5, 0.0), 24, ["A_천장", "M_천장설비(후드 제외)"])]
o.append("    pages = M.pages")
o.append("    si = M.shadow_info; si['DisplayShadows'] = true rescue nil")
for name, eye, tgt, fl, hide in scenes:
    o.append("    M.layers.each { |l| l.visible = true }")
    for h in hide: o.append(f"    lay.call('{rs(h)}').visible = false")
    if eye is None:
        o.append(f"    cam = Sketchup::Camera.new([{mm(7.5)},{mm(4.5)},{mm(30)}], [{mm(7.5)},{mm(4.5)},0], [0,1,0]); cam.perspective = false; cam.height = {mm(10.5)}")
    else:
        o.append(f"    cam = Sketchup::Camera.new([{mm(eye[0])},{mm(eye[1])},{mm(eye[2])}], [{mm(tgt[0])},{mm(tgt[1])},{mm(tgt[2])}], [0,0,1]); cam.perspective = true; cam.focal_length = {fl} rescue nil")
    o.append(f"    M.active_view.camera = cam; pg = pages.add('{rs(name)}'); pg.use_camera = true rescue nil")
o.append("    M.layers.each { |l| l.visible = true }")
o.append("    pages.selected_page = pages[0] rescue nil")
o.append("    M.commit_operation")
o.append("    puts '한빛중 가정실습실 모델 생성 완료: 레이어 ' + layers.size.to_s + '개, 장면 ' + pages.size.to_s + '개'")
o.append("  end")
o.append("end")
o.append("HanbitHomeEcLab.build")
src = "\n".join(o).replace("    D = {} unless defined?(D)\n", "")
open(RB_OUT, "w", encoding="utf-8").write(src)
npoly = sum(len(l) for v in geoms.values() for l in v[2].values())
print("written", RB_OUT, "groups", len(groups), "instances", sum(map(len, groups.values())), "defs", len(geoms), "polygons", npoly, "materials", len(mats), "bytes", len(src.encode()))
