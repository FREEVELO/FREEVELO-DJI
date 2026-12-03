"""마감재 색상표 — 3D 도면(Workbench), SketchUp(.rb), COLLADA(.dae)에 공통으로 씁니다.
값은 화면 표시용 sRGB(0~1). 키 = blender_scene.py 재질 이름.
"""
# (한글 이름, sRGB, 불투명도, 범례 표시 여부)
PAL = {
    # 건축
    "terrazzo":         ("바닥 · 기존 테라조 연마+발수 코팅", (0.66, 0.66, 0.63), 1.0, True),
    "epoxy_floor":      ("바닥 · 에폭시(그레이)", (0.58, 0.62, 0.64), 1.0, False),
    "epoxy_floor_tex":  ("바닥 · 에폭시(그레이)", (0.58, 0.62, 0.64), 1.0, False),
    "cove":             ("걸레받이 · 우레탄 코브 H100", (0.30, 0.37, 0.35), 1.0, True),
    "plaster":          ("벽 · 항균 도장(아이보리)", (0.95, 0.92, 0.85), 1.0, True),
    "plaster_tex":      ("벽 · 항균 도장(아이보리)", (0.95, 0.92, 0.85), 1.0, False),
    "sage_paint":       ("포인트 벽·기둥 · 세이지 도장", (0.55, 0.70, 0.61), 1.0, True),
    "sage_tex":         ("포인트 벽·기둥 · 세이지 도장", (0.55, 0.70, 0.61), 1.0, False),
    "ceiling_tile":     ("천장 · 흡음 텍스", (0.97, 0.97, 0.96), 1.0, False),
    # 가구
    "sts_top":          ("조리대·작업대 상판 · STS 일체형", (0.76, 0.79, 0.82), 1.0, True),
    "quartz":           ("창대 · 인조대리석 (기존 유지)", (0.86, 0.84, 0.80), 1.0, False),
    "hpl_white":        ("기존 수납장 상부 · 백색 (재사용)", (0.98, 0.98, 0.97), 1.0, True),
    "oak_existing":     ("기존 수납장 하부 · 오크 (재사용)", (0.74, 0.57, 0.38), 1.0, True),
    "existing_green_cabinet": ("식기소독보관고 · 기존 녹색 (재사용)", (0.25, 0.58, 0.28), 1.0, False),
    "hpl_sage":         ("싱크 하부장 문짝 · HPL 세이지", (0.40, 0.58, 0.49), 1.0, True),
    "brushed_steel":    ("STS304 (다리·선반·하부장·오븐)", (0.66, 0.70, 0.74), 1.0, True),
    "brushed_steel_v2": ("STS304 (다리·선반·하부장·오븐)", (0.66, 0.70, 0.74), 1.0, False),
    "dark_steel":       ("STS 손잡이·배수구", (0.42, 0.45, 0.48), 1.0, False),
    "sink_steel":       ("싱크 볼 · STS", (0.82, 0.85, 0.88), 1.0, False),
    "ceramic_glass":    ("인덕션 · 세라믹 글라스(블랙)", (0.10, 0.10, 0.11), 1.0, True),
    "beech":            ("스툴 좌판·도마 · 원목", (0.78, 0.57, 0.34), 1.0, True),
    "beech_tex":        ("스툴 좌판·도마 · 원목", (0.78, 0.57, 0.34), 1.0, False),
    "cutting_board":    ("도마 · 원목", (0.72, 0.50, 0.30), 1.0, False),
    "board_tex":        ("도마 · 원목", (0.72, 0.50, 0.30), 1.0, False),
    # 창호·설비
    "alu_frame":        ("창틀·프레임 · 알루미늄", (0.52, 0.55, 0.58), 1.0, True),
    "window_glass":     ("유리", (0.70, 0.84, 0.90), 0.35, True),
    "roller_blind":     ("롤스크린 · 패브릭(베이지)", (0.86, 0.81, 0.70), 1.0, True),
    "whiteboard":       ("화이트보드", (1.0, 1.0, 1.0), 1.0, False),
    "tv_screen":        ("TV 화면", (0.06, 0.07, 0.09), 1.0, False),
    "ac_white":         ("에어컨·수납용기 · 백색 ABS", (0.93, 0.93, 0.92), 1.0, False),
    "grille":           ("그릴·디퓨저", (0.62, 0.64, 0.66), 1.0, False),
    "led_panel":        ("LED 조명", (1.0, 0.99, 0.94), 1.0, False),
    "rubber":           ("고무·블랙 부품", (0.12, 0.12, 0.12), 1.0, False),
    "bin_green":        ("분리수거함", (0.24, 0.45, 0.38), 1.0, False),
    "baking_tray":      ("베이킹 트레이", (0.20, 0.20, 0.21), 1.0, False),
}
def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def srgb(c): return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
def color_of(m):
    """재질 → (sRGB, alpha, 한글이름 또는 None)"""
    if m.name in PAL:
        ko, c, a, _ = PAL[m.name]; return c, a, ko
    try:
        c = m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
        return tuple(min(1.0, srgb(x)) for x in c[:3]), 1.0, None
    except Exception:
        return (0.8, 0.8, 0.8), 1.0, None
def legend():
    seen, out = set(), []
    for k, (ko, c, a, show) in PAL.items():
        if show and ko not in seen: seen.add(ko); out.append((ko, c))
    return out
