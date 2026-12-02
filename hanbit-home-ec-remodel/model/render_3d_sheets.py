"""3D 도면(아이소메트릭) 이미지 + 라벨 좌표 생성. SketchUp 화면 같은 색면+외곽선 스타일(Workbench).
사용: python render_3d_sheets.py OUT_DIR
출력: OUT_DIR/iso_*.png, OUT_DIR/labels.json
"""
import sys, os, math, json
OUT3D = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = ["blender_scene.py", "/tmp", "draft", "none"]
exec(open(os.path.join(HERE, "blender_scene.py"), encoding="utf-8").read())
from bpy_extras.object_utils import world_to_camera_view
os.makedirs(OUT3D, exist_ok=True)

def srgb(c): return (c * 12.92) if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
FALL = {"beech_tex": (0.78, 0.60, 0.42), "board_tex": (0.70, 0.52, 0.36), "plaster_tex": (0.93, 0.91, 0.87),
        "sage_tex": (0.60, 0.73, 0.66), "epoxy_floor_tex": (0.74, 0.76, 0.75), "ceiling_tile": (0.93, 0.93, 0.92),
        "window_glass": (0.75, 0.86, 0.90), "towel_check": (0.88, 0.78, 0.78), "led_panel": (1, 1, 0.95),
        "beech": (0.78, 0.60, 0.42), "cutting_board": (0.80, 0.64, 0.44), "roller_blind": (0.90, 0.88, 0.83)}
for m in bpy.data.materials:
    if m.name in FALL: c = FALL[m.name]
    else:
        try: c = tuple(min(1, srgb(x)) for x in m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3])
        except Exception: c = (0.8, 0.8, 0.8)
    m.diffuse_color = (*c, 0.35 if "glass" in m.name else 1.0)

for ob in bpy.data.objects:
    for md in ob.modifiers:
        if md.type == "BEVEL": md.show_viewport = False; md.show_render = False
scn.render.engine = "BLENDER_WORKBENCH"
sh = scn.display.shading
sh.light = "FLAT"; sh.color_type = "MATERIAL"
sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0
sh.show_object_outline = True; sh.object_outline_color = (0.12, 0.12, 0.12)
sh.show_shadows = True; sh.shadow_intensity = 0.28
scn.display.light_direction = (0.45, -0.35, 0.82)
sh.show_specular_highlight = False
try: sh.background_type = "VIEWPORT"; sh.background_color = (1, 1, 1)
except Exception: pass
scn.render.film_transparent = False
scn.view_settings.view_transform = "Standard"; scn.view_settings.look = "None"; scn.view_settings.exposure = 0
scn.display.render_aa = "16"
scn.render.image_settings.file_format = "PNG"

def bbox(ob):
    from mathutils import Vector as V
    pts = [ob.matrix_world @ V(c) for c in ob.bound_box]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
BB = {o.name: bbox(o) for o in meshes}
def show(pred):
    for o in meshes:
        o.hide_render = not pred(o, o.get("tag", ""), *BB[o.name])

def room_cut(o, tag, mn, mx):
    if tag.startswith(("외부", "소품_화분")): return False
    if mn[2] > 2.55 and not tag.startswith("조리아일랜드") and tag != "칠판_TV_시연대": return False   # 천장·천장설비
    if tag.startswith("조리아일랜드") or tag == "칠판_TV_시연대":
        if mn[2] > 2.75: return False
    if mx[1] <= 0.31: return False            # 벽 A(중정 쪽) 절단
    if mx[0] <= 0.12: return False            # 앞벽(칠판벽) 절단
    return True

cam_d = bpy.data.cameras.new("iso"); cam = bpy.data.objects.new("iso", cam_d); col.objects.link(cam); scn.camera = cam
cam_d.type = "ORTHO"
def set_cam(az_deg, el_deg, target, ortho, dist=40):
    az, el = math.radians(az_deg), math.radians(el_deg)
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam_d.ortho_scale = ortho; cam_d.clip_end = 200

labels = {}
def shoot(name, w, h, lab):
    scn.render.resolution_x, scn.render.resolution_y = w, h
    scn.render.filepath = os.path.join(OUT3D, f"{name}.png")
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    out = []
    for text, p in lab:
        v = world_to_camera_view(scn, cam, Vector(p))
        out.append({"t": text, "x": round(v.x * w, 1), "y": round((1 - v.y) * h, 1)})
    labels[name] = {"w": w, "h": h, "labels": out}
    print("shot", name, flush=True)

# 3D-01: 전체 (남서쪽 위에서, 벽 A·앞벽 절단)
show(room_cut)
set_cam(-130, 32, (7.6, 4.6, 0.6), 17.5)
shoot("iso_room_sw", 2400, 1500, [
    ("조리 아일랜드 I-1~I-8 (싱크·인덕션·후드)", (6.6, 3.0, 1.95)), ("교사 시연대", (2.0, 4.5, 0.9)),
    ("벽 B 오븐 카운터 (제빵 오븐 4대)", (7.5, 8.4, 1.5)), ("밀폐 수납장·냉장고", (14.7, 3.0, 2.4)),
    ("벽 A 오븐 카운터 (제빵 오븐 4대)", (5.0, 0.62, 1.5)), ("식기소독보관고", (14.7, 0.55, 1.9)),
    ("에폭시 바닥 + 코브 걸레받이", (9.8, 1.7, 0.0)), ("후드 배기 덕트 → 천장 속", (11.4, 6.5, 2.6))])
# 3D-02: 반대 방향 (북동쪽 위에서, 벽 B·수납벽 절단)
def room_cut2(o, tag, mn, mx):
    if tag.startswith(("외부", "소품_화분")): return False
    if mn[2] > 2.55 and not tag.startswith("조리아일랜드"): return False
    if tag.startswith("조리아일랜드") and mn[2] > 2.75: return False
    if mn[1] >= W - 0.31: return False
    if mn[0] >= L - 0.62: return False
    return True
show(room_cut2)
set_cam(50, 32, (7.4, 4.4, 0.6), 17.5)
shoot("iso_room_ne", 2400, 1500, [
    ("칠판 · TV 2대", (0.05, 4.5, 1.6)), ("교사 시연대 (오버헤드 카메라)", (2.0, 4.5, 1.0)),
    ("조리 아일랜드 (8조)", (9.0, 6.0, 1.0)), ("벽 A 오븐 카운터", (8.0, 0.62, 1.5)), ("방충망 설치 창호", (4.0, 0.0, 2.0))])
# 3D-03: 조리 아일랜드 단독 상세
show(lambda o, tag, mn, mx: tag == "조리아일랜드_2")
set_cam(-140, 28, (4.2, 6.0, 1.2), 3.6)
x, y = 4.2, 6.0
shoot("iso_island", 2000, 1500, [
    ("싱크 480×400 (언더마운트, 봉수 보충형 트랩)", (x, y - 0.5, 0.88)), ("구즈넥 수전", (x, y - 0.79, 1.25)),
    ("2구 인덕션 580×500", (x, y + 0.5, 0.88)), ("아일랜드형 후드 900×680, 하단 H1680", (x + 0.45, y + 0.5, 1.75)),
    ("배기 덕트 → 천장", (x, y + 0.5, 2.5)), ("쿼츠 상판 T40, H870", (x - 0.6, y, 0.87)),
    ("STS 하부장 · HPL 문짝", (x - 0.6, y - 0.3, 0.5)), ("STS 다리 H150 (하부 청소)", (x - 0.53, y - 0.83, 0.07)),
    ("4다리 스툴 Ø350", (x - 0.85, y - 0.4, 0.62)), ("아일랜드 크기 1,200 × 1,800", (x + 0.6, y - 0.9, 0.87))])
# 3D-04: 벽 B 오븐 카운터 상세
show(lambda o, tag, mn, mx: (tag.startswith("제빵오븐_B") or tag in ("벽카운터", "벽카운터_소품", "창호_기둥", "소품_게시물")) and mn[1] > W - 1.2 and mx[0] > 1.5 and mn[0] < 8.5)
set_cam(-70, 22, (4.9, 8.3, 1.2), 6.2)
shoot("iso_oven", 2400, 1400, [
    ("제빵 컨벡션 오븐 750×620×580", (OVENS_X[0], W - 0.62, 1.5)), ("냉각 랙 + 베이킹 트레이", (OVENS_X[0] + 0.9, W - 0.62, 0.92)),
    ("STS 하부장 (다리 H150)", (3.0, W - 0.95, 0.5)), ("일체형 상판·백스플래시 (창대 H1120까지)", (4.6, W - 0.31, 1.05)),
    ("방충망 창 + 롤스크린", (4.0, W, 2.0)), ("전용 콘센트", (OVENS_X[1] - 0.55, W - 0.31, 0.97))])
json.dump(labels, open(os.path.join(OUT3D, "labels.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("done")
