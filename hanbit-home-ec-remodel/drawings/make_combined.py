"""통합 도면집(A2 가로): 치수가 있는 2D 도면(1/50 유지) + 같은 부위 3D 도면을 한 장에 함께 배치.
사용: python make_combined.py  → combined.html (PDF·PNG는 Chromium으로 인쇄)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import make_drawings as md
import make_3d_sheets as m3

PW, PH = 594, 420
FONT = md.FONT
_notes = {}
def _cap(no, title, scale, notes):
    _notes[no] = (title, scale, notes); return []
md.frame = _cap
SH = {"A-01": md.sheet_plan(), "A-02": md.sheet_floor(), "A-03": md.sheet_ceiling(), "A-04": md.sheet_island(), "A-05": md.sheet_elev()}

LIST = [("C-00", "표지 · 개요 · 도면 목록", "-"),
        ("C-01", "평면도 (가구·기기 배치) + 3D 전체", "2D 1/50"),
        ("C-02", "바닥 설비 평면도 (급배수·전원) + 3D", "2D 1/50"),
        ("C-03", "천장 평면도 (환기팬·조명·공조) + 3D", "2D 1/50"),
        ("C-04", "학생 조리 아일랜드 상세 + 3D", "2D 1/20"),
        ("C-05", "벽 A·B 전개도 (제빵 오븐 카운터) + 3D", "2D 1/50")]

def frame(no, title, scale):
    o = [f'<rect x="10" y="10" width="{PW-20}" height="{PH-20}" fill="none" stroke="#000" stroke-width="0.8"/>',
         f'<text x="20" y="26" font-size="7" font-weight="700">{no}  {title}</text>',
         f'<line x1="20" y1="30" x2="{PW-20}" y2="30" stroke="#000" stroke-width="0.3"/>']
    tx, ty, tw_, th = PW - 130, PH - 50, 120, 40
    o.append(f'<rect x="{tx}" y="{ty}" width="{tw_}" height="{th}" fill="#fff" stroke="#000" stroke-width="0.5"/>')
    rows = [("공사명", "한빛중학교 가정실습실 리모델링 (개념설계)"), ("도면명", title.split(" + ")[0]), ("도면번호", no),
            ("축척", f"{scale} (A2) · 3D는 축척 없음"), ("일자", "2026-12-02"), ("비고", "사진 기반 추정 치수 — 실측 후 수정, 시공도 아님")]
    for i, (k, v) in enumerate(rows):
        y = ty + 6.3 + i * 6.6
        if i < 5: o.append(f'<line x1="{tx}" y1="{ty+(i+1)*6.6:.1f}" x2="{tx+tw_}" y2="{ty+(i+1)*6.6:.1f}" stroke="#000" stroke-width="0.15"/>')
        o.append(f'<text x="{tx+2}" y="{y-1:.1f}" font-size="2.5" fill="#555">{k}</text><text x="{tx+21}" y="{y-1:.1f}" font-size="{3.2 if k=="도면명" else 2.6}" font-weight="{700 if k in ("도면명","도면번호") else 400}">{v}</text>')
    o.append(f'<line x1="{tx+19}" y1="{ty}" x2="{tx+19}" y2="{ty+th}" stroke="#000" stroke-width="0.15"/>')
    return o

def panel(x, y, w, h, cap):
    return [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#999" stroke-width="0.25"/>',
            f'<rect x="{x}" y="{y}" width="{w}" height="6" fill="#2f4f4f"/><text x="{x+2.5}" y="{y+4.3}" font-size="3" fill="#fff" font-weight="700">{cap}</text>']

def notes_svg(x, y, no):
    t, sc, ns = _notes[no]
    o = [f'<text x="{x}" y="{y}" font-size="3.2" font-weight="700">주기</text>']
    for i, n in enumerate(ns): o.append(f'<text x="{x}" y="{y + 5 + i * 4.6:.1f}" font-size="2.7">{i+1}. {n}</text>')
    return o

def two_d(no, dx=10, dy=30):
    body = "".join(x for x in SH[no].o if x)
    return [f'<g transform="translate({dx},{dy})">{body}</g>']

pages = []
def page(o):
    pages.append(f'<section class="pg"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PW} {PH}" width="{PW}mm" height="{PH}mm" font-family="{FONT}"><rect width="{PW}" height="{PH}" fill="#fff"/>{"".join(o)}</svg></section>')

RX, RW = 392, 192    # 오른쪽 3D 열
# ---- C-00 표지
o = frame("C-00", "표지 · 개요 · 도면 목록", "-")
o += panel(20, 36, 360, 300, "3D 전체 (남서쪽, 천장·벽 A·칠판벽 절단)")
o += m3.iso_svg("iso_room_sw", 22, 44, 356, 290, fs=2.8)
o += panel(RX - 4, 36, RW + 4, 118, "개요")
rows = [("실 규모", "약 15.0 × 9.0 m (약 135 ㎡, 사진 추정)"), ("조리 아일랜드", "STS 작업대형 8조 · 1,200 × 1,800 × 870"),
        ("", "조마다 싱크 1 · 2구 인덕션 1 (후드 없음)"), ("교사 시연대", "STS 1 · 900 × 2,600 (싱크·인덕션)"),
        ("벽 카운터", "STS 오픈 작업대 6 m × 2 · 제빵 오븐 4대"), ("재사용", "기존 수납장·냉장고·스툴·TV · 소독고 신규 1"),
        ("바닥 · 벽", "기존 테라조 연마·코팅 + 코브 · 항균 도장"), ("설비", "천장 환기팬 4 · 기존 트렌치에 배관"),
        ("", "전용 회로 13 (인덕션 9 + 오븐 4)"), ("개산 공사비", "약 1.16억 원 (부가세 포함, ±20%)")]
for i, (k, v) in enumerate(rows):
    y = 49 + i * 10
    o.append(f'<text x="{RX}" y="{y}" font-size="3" fill="#555">{k}</text><text x="{RX+30}" y="{y}" font-size="3.1">{v}</text>')
    o.append(f'<line x1="{RX}" y1="{y+3.5}" x2="{RX+RW}" y2="{y+3.5}" stroke="#ddd" stroke-width="0.2"/>')
o += panel(RX - 4, 160, RW + 4, 72, "도면 목록")
for i, (no, t, sc) in enumerate(LIST):
    y = 173 + i * 9.5
    o.append(f'<text x="{RX}" y="{y}" font-size="3.2" font-weight="700">{no}</text><text x="{RX+16}" y="{y}" font-size="3">{t}</text><text x="{RX+RW}" y="{y}" font-size="2.6" text-anchor="end" fill="#555">{sc}</text>')
o += panel(RX - 4, 238, RW + 4, 98, "약점 · 확인 필요")
for i, t in enumerate(["치수는 사진 추정 — 실측 후 전 도면 수정", "후드 없음: 기름 연기 포집 약함 — 튀김 실습 제한",
                       "기존 트렌치로 배수 기울기 확보 가능한지 확인", "인덕션 9 + 오븐 4: 수전 용량 검토 (공사비 미포함)",
                       "기존 수납장 재사용: 하부 틈 밀봉 품질이 관건", "해충 유입 경로는 방제업체 진단 선행", "단가 대부분 가정값 — 업체 견적으로 확정"]):
    o.append(f'<text x="{RX}" y="{251 + i * 11:.1f}" font-size="3">· {t}</text>')
o += m3.legend_svg(22, 352, cols=3, colw=130, fs=2.9)
page(o)

# ---- C-01 ~ C-05
def std(no, cno, title, scale, prim, sec=None, prim_cap="", sec_cap=""):
    o = frame(cno, title, scale)
    o += two_d(no)
    o += notes_svg(22, 318, no)
    if sec:
        o += panel(RX, 36, RW, 150, prim_cap); o += m3.iso_svg(prim, RX + 1, 43, RW - 2, 142, fs=2.3)
        o += panel(RX, 192, RW, 150, sec_cap); o += m3.iso_svg(sec, RX + 1, 199, RW - 2, 142, fs=2.3)
    else:
        o += panel(RX, 36, RW, 306, prim_cap); o += m3.iso_svg(prim, RX + 1, 43, RW - 2, 298, fs=2.4)
    o += m3.legend_svg(22, 352, cols=3, colw=130, fs=2.9)
    page(o)

std("A-01", "C-01", LIST[1][1], "2D 1/50", "iso_room_sw", "iso_room_ne", "3D 남서쪽에서", "3D 북동쪽에서")
std("A-02", "C-02", LIST[2][1], "2D 1/50", "iso_island", "iso_room_ne", "3D 아일랜드 (싱크·인덕션 위치)", "3D 북동쪽에서")
std("A-03", "C-03", LIST[3][1], "2D 1/50", "iso_room_sw", "iso_island", "3D 전체 (환기팬은 천장 — 2D 참조)", "3D 아일랜드")
std("A-04", "C-04", LIST[4][1], "2D 1/20", "iso_island", None, "3D 조리 아일랜드")
std("A-05", "C-05", LIST[5][1], "2D 1/50", "iso_oven", None, "3D 벽 B 오븐 카운터")

html = ('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>한빛중 가정실습실 통합 도면집</title>'
        '<style>@page{size:594mm 420mm;margin:0}body{margin:0}.pg{width:594mm;height:420mm;page-break-after:always;overflow:hidden}</style></head><body>'
        + "".join(pages) + '</body></html>')
open(os.path.join(HERE, "combined.html"), "w", encoding="utf-8").write(html)
print("ok", len(pages))
