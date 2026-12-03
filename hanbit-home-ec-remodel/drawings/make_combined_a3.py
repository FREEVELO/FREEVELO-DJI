"""통합 도면집(A3 가로): 2D 도면을 2/3로 축소(1/50→1/75, 1/20→1/30)하고 글씨는 키워 3D와 함께 배치.
사용: python make_combined_a3.py → combined_a3.html
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import make_drawings as md
import make_3d_sheets as m3

PW, PH = 420, 297
FONT = md.FONT
_notes = {}
def _cap(no, title, scale, notes):
    _notes[no] = (title, scale, notes); return []
md.frame = _cap
_ot = md.Sheet.text
md.Sheet.text = lambda self, x, y, t, size=2.6, **kw: _ot(self, x, y, t, size * 1.4, **kw)
SH = {"A-01": md.sheet_plan(), "A-02": md.sheet_floor(), "A-03": md.sheet_ceiling(), "A-04": md.sheet_island(), "A-05": md.sheet_elev()}

LIST = [("C-00", "표지 · 개요 · 도면 목록", "-"),
        ("C-01", "평면도 (가구·기기 배치) + 3D 전체", "2D 1/75"),
        ("C-02", "바닥 설비 평면도 (급배수·전원) + 3D", "2D 1/75"),
        ("C-03", "천장 평면도 (환기팬·조명·공조) + 3D", "2D 1/75"),
        ("C-04", "학생 조리 아일랜드 상세 + 3D", "2D 1/30"),
        ("C-05", "벽 A·B 전개도 (제빵 오븐 카운터) + 3D", "2D 1/75"),
        ("C-06", "투시도 — 전경 (실사 렌더링)", "-"),
        ("C-07", "투시도 — 아일랜드 · 칠판 방향 · 오븐 카운터", "-"),
        ("C-08", "조감도 — 남서쪽 · 북동쪽 (천장 제거)", "-")]

def frame(no, title, scale):
    o = [f'<rect x="10" y="10" width="{PW-20}" height="{PH-20}" fill="none" stroke="#000" stroke-width="0.8"/>',
         f'<text x="16" y="19.5" font-size="4.6" font-weight="700">{no}  {title}</text>',
         f'<line x1="16" y1="22.5" x2="{PW-16}" y2="22.5" stroke="#000" stroke-width="0.3"/>']
    tx, ty, tw_, th = PW - 120, PH - 48, 110, 38
    o.append(f'<rect x="{tx}" y="{ty}" width="{tw_}" height="{th}" fill="#fff" stroke="#000" stroke-width="0.5"/>')
    rows = [("공사명", "한빛중학교 가정실습실 리모델링 (개념설계)"), ("도면명", title.split(" + ")[0]), ("도면번호", no),
            ("축척", f"{scale} (A3) · 3D는 축척 없음"), ("일자", "2026-12-02"), ("비고", "사진 기반 추정 치수 — 실측 후 수정, 시공도 아님")]
    for i, (k, v) in enumerate(rows):
        y = ty + 6.0 + i * 6.3
        if i < 5: o.append(f'<line x1="{tx}" y1="{ty+(i+1)*6.3:.1f}" x2="{tx+tw_}" y2="{ty+(i+1)*6.3:.1f}" stroke="#000" stroke-width="0.15"/>')
        o.append(f'<text x="{tx+2}" y="{y-1:.1f}" font-size="2.3" fill="#555">{k}</text><text x="{tx+19}" y="{y-1:.1f}" font-size="{2.9 if k=="도면명" else 2.3}" font-weight="{700 if k in ("도면명","도면번호") else 400}">{v}</text>')
    o.append(f'<line x1="{tx+17}" y1="{ty}" x2="{tx+17}" y2="{ty+th}" stroke="#000" stroke-width="0.15"/>')
    return o

def panel(x, y, w, h, cap):
    return [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#999" stroke-width="0.25"/>',
            f'<rect x="{x}" y="{y}" width="{w}" height="5" fill="#2f4f4f"/><text x="{x+2}" y="{y+3.6}" font-size="2.6" fill="#fff" font-weight="700">{cap}</text>']

def notes_svg(x, y, no):
    t, sc, ns = _notes[no]
    o = [f'<text x="{x}" y="{y}" font-size="2.8" font-weight="700">주기</text>']
    for i, n in enumerate(ns): o.append(f'<text x="{x}" y="{y + 4.2 + i * 3.7:.1f}" font-size="2.3">{i+1}. {n}</text>')
    return o

def two_d(no, dx=6, dy=20):
    body = "".join(x for x in SH[no].o if x).replace("1/20", "1/30").replace("1/50", "1/75")
    return [f'<g transform="translate({dx},{dy}) scale(0.6667)">{body}</g>']

pages = []
def page(o):
    pages.append(f'<section class="pg"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PW} {PH}" width="{PW}mm" height="{PH}mm" font-family="{FONT}"><rect width="{PW}" height="{PH}" fill="#fff"/>{"".join(o)}</svg></section>')

RX, RW = 258, 146    # 오른쪽 3D 열
# ---- C-00 표지
o = frame("C-00", "표지 · 개요 · 도면 목록", "-")
o += panel(16, 27, 236, 205, "3D 전체 (남서쪽, 천장·벽 A·칠판벽 절단)")
o += m3.iso_svg("iso_room_sw", 17, 33, 234, 198, fs=2.0)
o += panel(RX - 2, 27, RW + 2, 86, "개요")
rows = [("실 규모", "약 15.0 × 9.0 m (약 135 ㎡, 사진 추정)"), ("조리 아일랜드", "STS 작업대형 8조 · 1,200 × 1,800 × 870"),
        ("", "조마다 싱크 1 · 2구 인덕션 1 (후드 없음)"), ("교사 시연대", "STS 1 · 900 × 2,600 (인덕션만, 싱크 없음)"),
        ("벽 카운터", "STS 오픈 작업대 6 m × 2 · 제빵 오븐 4대"), ("재사용", "기존 수납장·냉장고·소독고·스툴·TV"),
        ("바닥 · 벽", "기존 테라조 연마·코팅 + 코브 · 항균 도장"), ("설비", "천장 환기팬 4 · 기존 트렌치에 배관"),
        ("", "전용 회로 13 (인덕션 9 + 오븐 4)"), ("개산 공사비", "약 1.09억 원 (부가세 포함, 0.87~1.30억)")]
for i, (k, v) in enumerate(rows):
    y = 37 + i * 7.6
    o.append(f'<text x="{RX}" y="{y}" font-size="2.3" fill="#555">{k}</text><text x="{RX+22}" y="{y}" font-size="2.35">{v}</text>')
    o.append(f'<line x1="{RX}" y1="{y+2.6}" x2="{RX+RW-2}" y2="{y+2.6}" stroke="#ddd" stroke-width="0.2"/>')
o += panel(RX - 2, 117, RW + 2, 66, "도면 목록")
for i, (no, t, sc) in enumerate(LIST):
    y = 125.5 + i * 6.3
    o.append(f'<text x="{RX}" y="{y}" font-size="2.5" font-weight="700">{no}</text><text x="{RX+12}" y="{y}" font-size="2.3">{t}</text><text x="{RX+RW-2}" y="{y}" font-size="2.1" text-anchor="end" fill="#555">{sc}</text>')
o += panel(RX - 2, 186, RW + 2, 46, "약점 · 확인 필요")
for i, t in enumerate(["치수는 사진 추정 — 실측 후 전 도면 수정", "후드 없음: 기름 연기 포집 약함 — 튀김 실습 제한",
                       "기존 트렌치로 배수 기울기 확보 가능한지 확인", "인덕션 9 + 오븐 4: 수전 용량 검토 (공사비 미포함)",
                       "기존 수납장 재사용: 하부 틈 밀봉 품질이 관건", "해충 유입 경로는 방제업체 진단 선행", "단가 대부분 가정값 — 업체 견적으로 확정"]):
    o.append(f'<text x="{RX}" y="{195 + i * 5.4:.1f}" font-size="2.1">· {t}</text>')
o += m3.legend_svg(16, 240, cols=3, colw=93, fs=2.25)
page(o)

# ---- C-01 ~ C-05
def std(no, cno, title, scale, prim, sec=None, prim_cap="", sec_cap=""):
    o = frame(cno, title, scale)
    o += two_d(no)
    o += notes_svg(16, 213, no)
    if sec:
        o += panel(RX, 27, RW, 101, prim_cap); o += m3.iso_svg(prim, RX + 1, 33, RW - 2, 94, fs=1.75)
        o += panel(RX, 131, RW, 101, sec_cap); o += m3.iso_svg(sec, RX + 1, 137, RW - 2, 94, fs=1.75)
    else:
        o += panel(RX, 27, RW, 205, prim_cap); o += m3.iso_svg(prim, RX + 1, 33, RW - 2, 198, fs=1.9)
    o += m3.legend_svg(16, 240, cols=3, colw=93, fs=2.25)
    page(o)

std("A-01", "C-01", LIST[1][1], "2D 1/75", "iso_room_sw", "iso_room_ne", "3D 남서쪽에서", "3D 북동쪽에서")
std("A-02", "C-02", LIST[2][1], "2D 1/75", "iso_island", "iso_room_ne", "3D 아일랜드 (싱크·인덕션 위치)", "3D 북동쪽에서")
std("A-03", "C-03", LIST[3][1], "2D 1/75", "iso_room_sw", "iso_island", "3D 전체 (환기팬은 천장 — 2D 참조)", "3D 아일랜드")
std("A-04", "C-04", LIST[4][1], "2D 1/30", "iso_island", None, "3D 조리 아일랜드")
std("A-05", "C-05", LIST[5][1], "2D 1/75", "iso_oven", None, "3D 벽 B 오븐 카운터")

# ---- C-06, C-07 실사 렌더링
import base64 as _b64
IMG = os.path.join(HERE, "..", "img")
def photo(fn, x, y, w, h, cap):
    d = _b64.b64encode(open(os.path.join(IMG, fn), "rb").read()).decode()
    return [f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" href="data:image/jpeg;base64,{d}"/>',
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#333" stroke-width="0.3"/>',
            f'<text x="{x}" y="{y + h + 5:.1f}" font-size="2.6">{cap}</text>']
RN = "실사 렌더링(Blender Cycles + 사진 텍스처, 후보정)은 설계 의도를 보여 주는 개념 이미지입니다. 자재 색·질감은 예시이며 실제 제품과 다를 수 있습니다."
o = frame("C-06", "투시도 — 전경 (실사 렌더링)", "-")
o += photo("overview.jpg", 16, 27, 388, 214, "전경 — 칠판 쪽 모서리에서, 눈높이 1.6 m. STS 조리 아일랜드 8조, 양쪽 벽 STS 작업대·제빵 오븐, 뒤쪽 기존 수납장")
o.append(f'<text x="16" y="254" font-size="2.3" fill="#555">{RN}</text>')
page(o)
o = frame("C-07", "투시도 — 아일랜드 · 칠판 방향 · 오븐 카운터", "-")
o += photo("station.jpg", 16, 27, 190, 112, "조리 아일랜드 근접 — STS 일체 싱크, 구즈넥 수전, 2구 인덕션, 오픈 선반")
o += photo("back.jpg", 214, 27, 190, 112, "뒤쪽에서 칠판 방향 — 아일랜드 8조와 교사 시연대, 천장 환기팬 4대")
o += photo("wide.jpg", 16, 148, 190, 98, "대각선 — 벽 STS 작업대(제빵 오븐 2대씩)와 아일랜드, 기존 테라조 바닥")
o += m3.legend_svg(214, 152, cols=2, colw=95, fs=2.25)
o.append('<text x="214" y="208" font-size="2.3" fill="#555">렌더링은 실사 재질 기준이라 마감 범례 색과</text>')
o.append('<text x="214" y="212.5" font-size="2.3" fill="#555">조금 다를 수 있습니다.</text>')
o.append(f'<text x="214" y="222" font-size="2.1" fill="#555">{RN[:46]}</text>')
o.append(f'<text x="214" y="226" font-size="2.1" fill="#555">{RN[46:]}</text>')
page(o)

o = frame("C-08", "조감도 — 남서쪽 · 북동쪽 (천장 제거)", "-")
o += photo("aerial_sw.jpg", 16, 27, 190, 118.75, "조감도 남서쪽 — 천장·벽 A·칠판벽을 걷어내고 내려다본 모습")
o += photo("aerial_ne.jpg", 214, 27, 190, 118.75, "조감도 북동쪽 — 천장·벽 B·수납벽을 걷어내고 내려다본 모습")
o += m3.legend_svg(16, 160, cols=3, colw=93, fs=2.25)
o.append('<text x="16" y="200" font-size="2.4">· STS 조리 아일랜드 8조(싱크·2구 인덕션), 교사 시연대(인덕션), 양쪽 벽 STS 작업대 + 제빵 오븐 2대씩</text>')
o.append('<text x="16" y="206" font-size="2.4">· 기존 테라조 바닥 재생, 가운데 기존 트렌치에 배관 후 STS 밀폐 커버, 기존 수납장·냉장고·소독고 재사용</text>')
o.append('<text x="16" y="212" font-size="2.4">· 천장(환기팬 4대·에어컨·조명)은 조감도에서 숨김 — 배치는 C-03 천장 평면도 참조</text>')
o.append(f'<text x="16" y="254" font-size="2.3" fill="#555">{RN}</text>')
page(o)

html = ('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>한빛중 가정실습실 통합 도면집 A3</title>'
        '<style>@page{size:A3 landscape;margin:0}body{margin:0}.pg{width:420mm;height:297mm;page-break-after:always;overflow:hidden}</style></head><body>'
        + "".join(pages) + '</body></html>')
open(os.path.join(HERE, "combined_a3.html"), "w", encoding="utf-8").write(html)
print("ok", len(pages))
