"""한빛중 가정실습실 리모델링 — 2D 도면 세트(A3) 생성: drawings.html → PDF/PNG.

치수는 3D 모델(model/blender_scene.py)과 같은 값입니다. 사진 기반 추정 치수이므로 실측 후 수정하십시오.
좌표: X = 길이(0 칠판벽 → 15 수납벽), Y = 폭(0 중정쪽 창 → 9 옹벽쪽 창), 단위 m.
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
L, W, H = 15.0, 9.0, 2.8
TOP, CB, CF = 0.87, 0.30, 0.95
WINS = [(2.0, 5.6), (6.4, 10.0), (10.8, 12.6)]
SILL, HEAD = 1.12, 2.40
PIERS = [1.5, 6.0, 10.4, 12.9]
CX0, CX1 = 4.6, 10.6            # 벽 STS 오픈 작업대 (예산안: 벽당 6 m)
SW = (CX1 - CX0) / 2
OVENS = [CX0 + (i + 0.5) * SW for i in range(2)]
EFAN = [(6.0, 3.0), (6.0, 6.0), (10.8, 3.0), (10.8, 6.0)]   # 덕트형 천장 환기팬
ISL = [(x, y, inw) for x in (4.2, 6.6, 9.0, 11.4) for (y, inw) in ((3.0, 1), (6.0, -1))]
AC = [(5.4, 1.8), (10.2, 1.8), (5.4, 7.2), (10.2, 7.2)]
LEDS = [(x, y) for y in (1.6, 3.5, 5.5, 7.4) for x in (1.8, 4.2, 6.6, 9.0, 11.4, 13.6)]
ERV = [(3.0, 5.2), (7.5, 5.2), (12.0, 5.2)]
DEMO = (2.0, 4.5)

PW, PH = 420, 297
FONT = "'Noto Sans CJK KR','Noto Sans KR','Malgun Gothic',sans-serif"

class Sheet:
    def __init__(self, scale, ox, oy):
        self.k = 1000 / scale; self.ox, self.oy = ox, oy; self.o = []
    # model → paper (plan: y up)
    def X(self, x): return self.ox + x * self.k
    def Y(self, y): return self.oy - y * self.k
    def add(self, s): self.o.append(s)
    def rect(self, x0, y0, x1, y1, sw=0.25, fill="none", dash=None, stroke="#000"):
        a, b = sorted((self.X(x0), self.X(x1))); c, d = sorted((self.Y(y0), self.Y(y1)))
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{a:.2f}" y="{c:.2f}" width="{b-a:.2f}" height="{d-c:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{da}/>')
    def line(self, x0, y0, x1, y1, sw=0.25, dash=None, stroke="#000"):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{self.X(x0):.2f}" y1="{self.Y(y0):.2f}" x2="{self.X(x1):.2f}" y2="{self.Y(y1):.2f}" stroke="{stroke}" stroke-width="{sw}"{da}/>')
    def circle(self, x, y, r, sw=0.25, fill="none", stroke="#000"):
        self.add(f'<circle cx="{self.X(x):.2f}" cy="{self.Y(y):.2f}" r="{r*self.k:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    def text(self, x, y, s, size=2.6, anchor="middle", rot=0, fill="#000", weight=400):
        px, py = self.X(x), self.Y(y)
        tr = f' transform="rotate({rot} {px:.2f} {py:.2f})"' if rot else ""
        self.add(f'<text x="{px:.2f}" y="{py:.2f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}" dominant-baseline="middle"{tr}>{s}</text>')
    def dimx(self, xs, y, off_text=1.6, size=2.2):
        """chain dimension along x at model y (paper offset handled by caller)"""
        for a, b in zip(xs, xs[1:]):
            self.line(a, y, b, y, 0.18)
            self.text((a + b) / 2, y + off_text / self.k, f"{round((b - a) * 1000):,}", size)
        for x in xs:
            px, py = self.X(x), self.Y(y)
            self.add(f'<line x1="{px-0.9:.2f}" y1="{py+0.9:.2f}" x2="{px+0.9:.2f}" y2="{py-0.9:.2f}" stroke="#000" stroke-width="0.35"/>')
            self.add(f'<line x1="{px:.2f}" y1="{py-1.6:.2f}" x2="{px:.2f}" y2="{py+1.6:.2f}" stroke="#000" stroke-width="0.15"/>')
    def dimy(self, ys, x, off_text=1.8, size=2.2):
        for a, b in zip(ys, ys[1:]):
            self.line(x, a, x, b, 0.18)
            self.text(x - off_text / self.k, (a + b) / 2, f"{round((b - a) * 1000):,}", size, rot=-90)
        for y in ys:
            px, py = self.X(x), self.Y(y)
            self.add(f'<line x1="{px-0.9:.2f}" y1="{py+0.9:.2f}" x2="{px+0.9:.2f}" y2="{py-0.9:.2f}" stroke="#000" stroke-width="0.35"/>')
            self.add(f'<line x1="{px-1.6:.2f}" y1="{py:.2f}" x2="{px+1.6:.2f}" y2="{py:.2f}" stroke="#000" stroke-width="0.15"/>')

def frame(no, title, scale, notes):
    o = [f'<rect x="10" y="10" width="{PW-20}" height="{PH-20}" fill="none" stroke="#000" stroke-width="0.7"/>']
    tx, ty = PW - 120, PH - 48
    o.append(f'<rect x="{tx}" y="{ty}" width="110" height="38" fill="#fff" stroke="#000" stroke-width="0.5"/>')
    rows = [("공사명", "한빛중학교 가정실습실 리모델링 (개념설계)"), ("도면명", title), ("도면번호", no),
            ("축척", f"{scale} (A3)"), ("일자", "2026-12-02"), ("비고", "사진 기반 추정 치수 — 실측 후 수정, 시공도 아님")]
    for i, (k, v) in enumerate(rows):
        y = ty + 6 + i * 6
        o.append(f'<line x1="{tx}" y1="{ty + (i+1)*6.3:.1f}" x2="{tx+110}" y2="{ty + (i+1)*6.3:.1f}" stroke="#000" stroke-width="0.15"/>' if i < 5 else "")
        o.append(f'<text x="{tx+2}" y="{y-0.6:.1f}" font-size="2.4" fill="#555">{k}</text><text x="{tx+20}" y="{y-0.6:.1f}" font-size="{3.2 if k=="도면명" else 2.5}" font-weight="{700 if k in ("도면명","도면번호") else 400}">{v}</text>')
    o.append(f'<line x1="{tx+18}" y1="{ty}" x2="{tx+18}" y2="{ty+38}" stroke="#000" stroke-width="0.15"/>')
    if notes:
        o.append(f'<text x="18" y="{PH-40}" font-size="2.6" font-weight="700">주기</text>')
        for i, n in enumerate(notes):
            o.append(f'<text x="18" y="{PH-35 + i*4.2:.1f}" font-size="2.4">{i+1}. {n}</text>')
    return o

def room_shell(s, show_win=True):
    t = 0.25
    s.rect(-t, -t, L + t, W + t, 0.1, fill="none")
    # walls (poché)
    for (x0, y0, x1, y1) in [(-t, -t, 0, W + t), (L, -t, L + t, W + t)]:
        s.rect(x0, y0, x1, y1, 0.35, fill="#bbb")
    for side in (0, 1):
        ya, yb = ((-t, 0) if side == 0 else (W, W + t))
        edges = [-t] + [v for w in WINS for v in w] + [L + t]
        for i in range(0, len(edges), 2):
            s.rect(edges[i], ya, edges[i + 1], yb, 0.35, fill="#bbb")
        if show_win:
            for a, b in WINS:
                s.rect(a, ya, b, yb, 0.25, fill="#fff")
                ym = (ya + yb) / 2
                s.line(a, ym - 0.03, b, ym - 0.03, 0.18); s.line(a, ym + 0.03, b, ym + 0.03, 0.18)
        for px in PIERS:
            y0, y1 = ((0, CB) if side == 0 else (W - CB, W))
            s.rect(px - 0.3, y0, px + 0.3, y1, 0.3, fill="#ccc")

# ------------------------------------------------------------------ A-01 평면도
def sheet_plan():
    s = Sheet(50, 55, 228)
    s.o += frame("A-01", "평면도 (가구·기기 배치)", "1/50", [
        "학생 조리 아일랜드 8조 (STS 작업대형): 각 싱크 1 + 2구 인덕션 1. 후드 없음 — 천장 환기팬 4대 (A-03).",
        "벽 카운터: STS 오픈 작업대 6 m씩, 제빵 컨벡션 오븐 벽당 2대 (A-05). 나머지 벽면은 비워 청소 동선 확보.",
        "바닥: 기존 테라조 연마·발수 코팅 + 우레탄 코브 H100. 기존 트렌치는 배관 후 STS 밀폐 커버 (점선).",
        "기존 수납장·냉장고·스툴·TV 재사용 (수납장 하부 밀봉 보수). 출입문 위치는 실측 시 확인.",
    ])
    room_shell(s)
    # counters + ovens
    for side in (0, 1):
        y0, y1 = ((CB, CF) if side == 0 else (W - CF, W - CB))
        s.rect(CX0, y0, CX1, y1, 0.35, fill="#f3f3f3")
        for i, ox in enumerate(OVENS):
            oy0, oy1 = ((CB + 0.01, CB + 0.63) if side == 0 else (W - CB - 0.63, W - CB - 0.01))
            s.rect(ox - 0.375, oy0, ox + 0.375, oy1, 0.3, fill="#ddd")
            s.line(ox - 0.375, oy0, ox + 0.375, oy1, 0.12); s.line(ox - 0.375, oy1, ox + 0.375, oy0, 0.12)
            s.text(ox, (y0 + y1) / 2 + (0.45 if side == 0 else -0.45) * -1 * 0 + (0.0), f"OV-{'A' if side == 0 else 'B'}{i+1}", 2.0)
        s.text((CX0 + CX1) / 2, (y1 + 0.25) if side == 0 else (y0 - 0.25), ("벽 A (중정 쪽) " if side == 0 else "벽 B (옹벽 쪽) ") + "작업대 — STS 오픈 6,000 × 650, H870, 제빵 오븐 2대", 2.4)
        for j in range(2):
            s.circle(CX1 + 0.35 + j * 0.42, (0.45 if side == 0 else W - 0.45), 0.17, 0.25)
    # islands
    for n, (x, y, inw) in enumerate(ISL):
        s.rect(x - 0.6, y - 0.9, x + 0.6, y + 0.9, 0.45, fill="#fff")
        sy, hy = y + inw * 0.5, y - inw * 0.5
        s.rect(x - 0.24, sy - 0.2, x + 0.24, sy + 0.2, 0.3, fill="#e8eef0")
        s.circle(x, sy, 0.035, 0.2)
        s.rect(x - 0.29, hy - 0.25, x + 0.29, hy + 0.25, 0.3, fill="#555")
        for dx in (-0.14, 0.14): s.circle(x + dx, hy, 0.09, 0.2, stroke="#fff")
        s.rect(x - 0.55, sy - 0.31, x + 0.55, sy + 0.31, 0.2, dash="1.2 0.8")
        s.text(x, y, f"I-{n+1}", 2.8, weight=700)
        for a in (-1, 1):
            for b in (-0.4, 0.4): s.circle(x + a * 0.85, y + b, 0.17, 0.2)
    # demo
    dx, dy = DEMO
    s.rect(dx - 0.44, dy - 1.3, dx + 0.44, dy + 1.3, 0.45, fill="#e3ece7")
    s.rect(dx - 0.26, dy - 0.9, dx + 0.26, dy - 0.3, 0.3, fill="#555")
    s.rect(dx - 0.21, dy + 0.45, dx + 0.21, dy + 0.95, 0.3, fill="#e8eef0")
    s.text(dx, dy + 0.08, "교사 시연대", 2.0, rot=-90)
    # front wall: board + TVs
    s.rect(0.0, W / 2 - 2.15, 0.08, W / 2 + 2.15, 0.3, fill="#fff"); s.text(0.35, W / 2, "화이트보드 W4300", 2.2, rot=-90)
    for ty in (1.45, W - 1.45): s.rect(0.0, ty - 0.73, 0.1, ty + 0.73, 0.3, fill="#333"); s.text(0.35, ty, "TV", 2.2, rot=-90)
    # back storage
    s.rect(L - 0.6, 1.0, L, W - 1.0, 0.35, fill="#f3f3f3")
    cw = (W - 2.0) / 12
    for i in range(1, 12): s.line(L - 0.6, 1.0 + i * cw, L, 1.0 + i * cw, 0.15)
    s.text(L - 0.3, W / 2, "기존 수납장 재사용 (하부 밀봉 보수)", 2.2, rot=-90)
    s.rect(0.02, 8.19, 0.74, 8.91, 0.35, fill="#eee"); s.text(0.38, 8.6, "냉장고", 1.9); s.text(0.38, 8.4, "(기존)", 1.6)
    s.rect(2.6, 4.35, 13.6, 4.65, 0.2, dash="2 1", stroke="#777"); s.rect(13.45, 0.3, 13.75, 4.35, 0.2, dash="2 1", stroke="#777")
    s.rect(L - 0.6, 0.175, L, 0.925, 0.35, fill="#ddd"); s.text(L - 0.3, 0.55, "소독고", 2.0, rot=-90)
    # dimensions
    s.dimx([0, 3.6, 4.8, 6.0, 7.2, 8.4, 9.6, 10.8, 12.0, 14.4, 15.0], W + 0.9)
    s.dimx([0, L], W + 1.6)
    s.dimx([0, CX0, CX1, L], -0.9)
    s.dimy([0, CF, 2.1, 3.9, 5.1, 6.9, W - CF, W], -0.9)
    s.dimy([0, W], -1.6)
    # legend
    lx, ly = 200, 256
    s.add(f'<text x="{lx}" y="{ly}" font-size="2.8" font-weight="700">범례</text>')
    leg = [("#e8eef0", "싱크 480×400 (STS 일체)"), ("#555", "2구 인덕션 580×500"), ("none", "싱크 하부장·기존 트렌치 (점선)"), ("#ddd", "제빵 컨벡션 오븐 750×620")]
    for i, (c, t) in enumerate(leg):
        y = ly + 4.5 + i * 4.2
        s.add(f'<rect x="{lx}" y="{y-2}" width="6" height="3.5" fill="{c}" stroke="#000" stroke-width="0.25"{" stroke-dasharray=\"1.2 0.8\"" if c=="none" else ""}/><text x="{lx+9}" y="{y}" font-size="2.4" dominant-baseline="middle">{t}</text>')
    s.add(f'<text x="{lx}" y="{ly+22}" font-size="2.4">○ 스툴 Ø340 (아일랜드당 4)</text>')
    s.add(f'<text x="{lx}" y="{ly+26.5}" font-size="2.4">실 면적 약 135 ㎡ (15.0 × 9.0 m 추정)</text>')
    return s

# ------------------------------------------------------------------ A-02 바닥 설비도
def sheet_floor():
    s = Sheet(50, 55, 228)
    s.o += frame("A-02", "바닥 설비 평면도 (급배수·전원)", "1/50", [
        "싱크를 가운데 통로 쪽에 모아 기존 바닥 트렌치 안에 배수·급수·급탕 배관(D·W)을 깔고 STS 밀폐 커버로 덮음. 신규 슬래브 커팅 없음.",
        "배수 기울기 1/50 이상을 트렌치 깊이로 확보할 수 있는지, 기존 배수 입상관 접속 위치는 확인 필요.",
        "트랩은 봉수 보충형. 트렌치 커버 이음매·관통부는 전부 실런트 밀봉 (해충 유입 차단).",
        "전원: 전용 회로 13 (인덕션 9 + 오븐 4). 아일랜드 전원은 트렌치 별도 칸(E). 수전 용량 검토 선행.",
    ])
    room_shell(s, show_win=True)
    for side in (0, 1):
        y0, y1 = ((CB, CF) if side == 0 else (W - CF, W - CB))
        s.rect(CX0, y0, CX1, y1, 0.2, fill="#f6f6f6", stroke="#999")
        for ox in OVENS:
            s.add(f'<text x="{s.X(ox):.2f}" y="{s.Y((y0+y1)/2):.2f}" font-size="2.4" text-anchor="middle" dominant-baseline="middle" fill="#c00">E◆</text>')
    for n, (x, y, inw) in enumerate(ISL):
        s.rect(x - 0.6, y - 0.9, x + 0.6, y + 0.9, 0.2, fill="#fff", stroke="#999")
        sy, hy = y + inw * 0.5, y - inw * 0.5
        s.circle(x, sy, 0.09, 0.35, stroke="#06c"); s.text(x + 0.32, sy, "D·W", 2.0, fill="#06c")
        s.line(x, sy, x, 4.5, 0.5, dash="2 1", stroke="#06c")
        s.add(f'<text x="{s.X(x-0.3):.2f}" y="{s.Y(hy):.2f}" font-size="2.4" text-anchor="middle" dominant-baseline="middle" fill="#c00">E◆</text>')
        s.add(f'<text x="{s.X(x):.2f}" y="{s.Y(y):.2f}" font-size="2.2" text-anchor="middle" dominant-baseline="middle" fill="#c00">P□</text>')
        s.line(x - 0.3, hy, x - 0.3, 4.5 + (0.25 if inw < 0 else -0.25), 0.3, dash="0.8 0.8", stroke="#c00")
    dx, dy = DEMO
    s.rect(dx - 0.44, dy - 1.3, dx + 0.44, dy + 1.3, 0.2, fill="#fff", stroke="#999")
    s.circle(dx, dy + 0.7, 0.09, 0.35, stroke="#06c"); s.line(dx, dy + 0.7, dx, 4.5, 0.5, dash="2 1", stroke="#06c")
    # mains
    s.line(dx, 4.5, 13.6, 4.5, 0.8, dash="2 1", stroke="#06c")
    s.line(13.6, 4.5, 13.6, 0.4, 0.8, dash="2 1", stroke="#06c")
    s.circle(13.6, 0.4, 0.14, 0.5, stroke="#06c"); s.text(13.6, -0.45, "기존 배수 입상관 접속 (위치 확인 필요)", 2.2, fill="#06c")
    s.line(dx, 4.75, 13.3, 4.75, 0.35, dash="0.8 0.8", stroke="#c00"); s.line(dx, 4.25, 13.3, 4.25, 0.35, dash="0.8 0.8", stroke="#c00")
    s.line(13.3, 4.25, 13.3, 0.9, 0.35, dash="0.8 0.8", stroke="#c00")
    s.rect(14.0, 0.95, 14.35, 1.6, 0.4, fill="#fde"); s.text(13.75, 1.3, "분전반", 2.2, fill="#c00", rot=-90)
    s.text(8.2, 4.5 + 0.28, "기존 바닥 트렌치 재활용 (D·W) — 배관 후 STS 밀폐 커버", 2.4, fill="#06c")
    s.text(8.2, 4.5 - 0.42, "전원 매립 전선관 (E) 2열", 2.2, fill="#c00")
    lx, ly = 200, 256
    s.add(f'<text x="{lx}" y="{ly}" font-size="2.8" font-weight="700">범례</text>')
    for i, (c, t) in enumerate([("#06c", "○ D·W  싱크 배수·냉온수 인출"), ("#06c", "- - -  배수 본관 / 분기"), ("#c00", "E◆  전용 회로 (인덕션 9, 오븐 4)"), ("#c00", "P□  바닥 팝업 콘센트 (아일랜드별 1)")]):
        s.add(f'<text x="{lx}" y="{ly+4.5+i*4.2}" font-size="2.4" fill="{c}">{t}</text>')
    return s

# ------------------------------------------------------------------ A-03 천장도
def sheet_ceiling():
    s = Sheet(50, 55, 228)
    s.o += frame("A-03", "천장 평면도 (환기팬·조명·공조)", "1/50", [
        "후드 없음 (예산안): 덕트형 천장 환기팬 4대(EF)가 아일랜드 열 위에서 배기 → 중정 쪽 외벽(벽 A) 그릴로 배출.",
        "인덕션이라 연소가스는 없으나 기름 연기·냄새 포집은 후드보다 약함 — 튀김 실습 제한 권장.",
        "급기는 창 개방·기존 환기 설비 활용. 후드 추가는 공사비 '선택항목' 시트 참조 (부가세 포함 약 3,200만 원).",
        "천장형 에어컨 4대·LED 등기구는 기존 재사용. 옹벽 쪽(벽 B)은 배기구 설치 불가로 판단 — 확인 필요.",
    ])
    room_shell(s, show_win=False)
    s.rect(0, 4.275, L, 4.725, 0.2, dash="3 1.5", stroke="#777"); s.text(1.0, 4.5, "보", 2.2, fill="#777")
    for x, y in LEDS: s.rect(x - 0.6, y - 0.1, x + 0.6, y + 0.1, 0.2, fill="#fffbe6")
    for x, y in AC:
        s.rect(x - 0.475, y - 0.475, x + 0.475, y + 0.475, 0.3, fill="#eef5fb"); s.text(x, y, "AC", 2.4)
    for x in (6.0, 10.8): s.line(x, 6.0, x, 3.0, 0.9, stroke="#7a7")
    s.line(6.0, 3.0, 12.9, 3.0, 0.9, stroke="#7a7"); s.line(12.9, 3.0, 12.9, -0.25, 0.9, stroke="#7a7")
    for x, y in EFAN:
        s.rect(x - 0.23, y - 0.23, x + 0.23, y + 0.23, 0.4, fill="#fff"); s.text(x, y, "EF", 2.2)
    s.text(12.9, -0.7, "외벽 배기 그릴 (방충망)", 2.2)
    s.text(8.4, 3.0 + 0.3, "배기 덕트 Ø150", 2.2, fill="#363")
    lx, ly = 200, 256
    s.add(f'<text x="{lx}" y="{ly}" font-size="2.8" font-weight="700">범례</text>')
    for i, t in enumerate(["EF  덕트형 천장 환기팬 450□ (4대)", "─  배기 덕트 Ø150 → 외벽 그릴", "AC  천장형 4-way 에어컨 (기존)", "□  LED 평판등 1200×200 (기존 재사용)"]):
        s.add(f'<text x="{lx}" y="{ly+4.5+i*4.2}" font-size="2.4">{t}</text>')
    return s

# ------------------------------------------------------------------ A-04 아일랜드 상세
def sheet_island():
    o = frame("A-04", "학생 조리 아일랜드 상세 (8조 동일, STS 작업대형)", "1/20", [
        "STS304 작업대형: 상판 STS 1.2t, 싱크 용접 일체 (이음매 없음). 다리 □40 조절발, 하부 오픈 선반 H220.",
        "싱크 STS 480×400×200, 거름망·봉수 보충형 트랩. 싱크 하부장(문짝 HPL 세이지)으로 배관 은폐.",
        "인덕션 2구 빌트인 — 출력은 수전 용량 검토 후 결정. 후드 없음 (천장 환기팬, A-03).",
        "하부가 오픈 선반이라 밀대로 바닥까지 청소 가능. 바닥 관통부는 트렌치 커버와 함께 밀봉.",
    ])
    p = Sheet(20, 40, 150); p.o = o
    p.rect(0, 0, 1.2, 1.8, 0.5, fill="#fff")
    p.rect(0.36, 1.2, 0.84, 1.6, 0.35, fill="#e8eef0"); p.circle(0.6, 1.4, 0.035, 0.25)
    p.rect(0.31, 0.15, 0.89, 0.65, 0.35, fill="#555")
    for dx in (-0.14, 0.14): p.circle(0.6 + dx, 0.4, 0.09, 0.25, stroke="#fff")
    p.rect(0.05, 1.09, 1.15, 1.71, 0.25, dash="1.5 1")
    p.circle(0.6, 1.69, 0.025, 0.3)
    p.text(0.6, 1.4, "싱크", 2.4); p.text(0.6, 0.4, "인덕션", 2.4, fill="#fff"); p.text(0.6, 0.93, "작업대", 2.4, fill="#777")
    p.text(0.6, 1.14, "싱크 하부장 (점선)", 1.9, fill="#777")
    p.dimx([0, 1.2], -0.12); p.dimx([0, 0.36, 0.84, 1.2], 1.92)
    p.dimy([0, 0.15, 0.65, 1.2, 1.6, 1.8], -0.12); p.dimy([0, 1.8], -0.32)
    p.text(0.6, -0.42, "평면 1/20", 3.0, weight=700)
    e = Sheet(20, 150, 175); e.o = o
    e.line(-0.2, 0, 2.0, 0, 0.6)
    for x in (0.0, 1.76): e.rect(x, 0, x + 0.04, 0.83, 0.35, fill="#ddd")
    e.rect(0.04, 0.22, 1.76, 0.24, 0.3, fill="#ccc")
    e.rect(0.0, 0.75, 1.8, 0.83, 0.3, fill="#e6e6e6")
    e.rect(1.09, 0.22, 1.71, 0.75, 0.35, fill="#cfe0d6"); e.rect(1.36, 0.68, 1.44, 0.695, 0.25, fill="#777")
    e.rect(-0.02, 0.83, 1.82, 0.87, 0.45, fill="#d5d9dc")
    e.rect(1.38, 0.87, 1.42, 1.17, 0.3, fill="#ccc"); e.rect(1.25, 1.15, 1.42, 1.17, 0.3, fill="#ccc")
    e.dimy([0, 0.22, 0.75, 0.87], -0.15)
    e.dimx([0, 1.09, 1.71, 1.8], -0.2)
    e.text(0.55, 0.45, "오픈 선반 (H220)", 2.3); e.text(1.4, 0.45, "싱크 하부장", 2.1)
    e.text(0.9, -0.55, "정면도 (긴 면) 1/20", 3.0, weight=700)
    d = Sheet(20, 290, 175); d.o = o
    d.line(-0.2, 0, 1.4, 0, 0.6)
    for x in (0.0, 1.16): d.rect(x, 0, x + 0.04, 0.83, 0.35, fill="#ddd")
    d.rect(0.04, 0.22, 1.16, 0.24, 0.3, fill="#ccc"); d.rect(0.0, 0.75, 1.2, 0.83, 0.3, fill="#e6e6e6")
    d.rect(-0.02, 0.83, 1.22, 0.87, 0.45, fill="#d5d9dc")
    d.rect(0.08, 0.44, 0.2, 0.56, 0.3, fill="#c33"); d.text(0.14, 0.38, "번호판", 1.9)
    d.dimx([0, 1.2], -0.2)
    d.dimy([0, 0.22, 0.87], 1.42, off_text=-1.8)
    d.text(0.6, -0.55, "측면도 (짧은 면) 1/20", 3.0, weight=700)
    return p

# ------------------------------------------------------------------ A-05 벽 전개도
def sheet_elev():
    o = frame("A-05", "벽 A · 벽 B 전개도 (제빵 오븐 카운터)", "1/50", [
        "벽 카운터: STS 오픈 작업대 6,000 × 650 (상판 H870, 하부 선반 H220), 각 벽 제빵 컨벡션 오븐 2대.",
        "STS 백스플래시 H100 위 벽면은 항균 도장. 백스플래시·벽 접합부 실런트 밀봉.",
        "오븐 증기: 창 앞이라 후드 설치가 어려움 — 콘덴싱(증기 응축) 기능 기종 우선 검토.",
        "작업대 밖 벽면(약 5 m씩)은 비워 청소 동선·분리수거 공간으로 사용. 창 전체 방충망.",
    ])
    out = []
    for k, (side, oy) in enumerate(((0, 120), (1, 215))):
        e = Sheet(50, 55, oy); e.o = o
        xs = (lambda x: x) if side == 0 else (lambda x: L - x)   # 벽 B는 실내에서 본 방향으로 좌우 반전
        def R(a, b, y0, y1, **kw):
            x0, x1 = sorted((xs(a), xs(b))); e.rect(x0, y0, x1, y1, **kw)
        e.line(-0.25, 0, L + 0.25, 0, 0.6); e.line(-0.25, H, L + 0.25, H, 0.4)
        e.rect(-0.25, 0, 0, H, 0.35, fill="#bbb"); e.rect(L, 0, L + 0.25, H, 0.35, fill="#bbb")
        for a, b in WINS:
            R(a, b, SILL, HEAD, sw=0.35, fill="#eef6f8")
            for i in range(1, 4): R(a + i * (b - a) / 4, a + i * (b - a) / 4 + 0.001, SILL, HEAD, sw=0.2)
            R(a, b, HEAD - 0.42, HEAD, sw=0.2, fill="#e9e5dc")
        for px in PIERS: R(px - 0.3, px + 0.3, 0, H, sw=0.3, fill="#cfe0d6")
        for kx in range(5):
            lx_ = CX0 + 0.02 + kx * (CX1 - CX0 - 0.08) / 4; R(lx_, lx_ + 0.04, 0, 0.83, sw=0.3, fill="#ddd")
        R(CX0, CX1, 0.22, 0.24, sw=0.3, fill="#ccc"); R(CX0, CX1, 0.75, 0.83, sw=0.3, fill="#e6e6e6")
        R(CX0, CX1, 0.83, 0.87, sw=0.4, fill="#d5d9dc"); R(CX0, CX1, 0.87, 0.97, sw=0.3, fill="#e1e4e6")
        for i, ox in enumerate(OVENS):
            R(ox - 0.375, ox + 0.375, 0.87, 0.91, sw=0.3, fill="#333")
            R(ox - 0.375, ox + 0.375, 0.91, 1.49, sw=0.4, fill="#e6e6e6")
            R(ox - 0.33, ox + 0.19, 0.97, 1.39, sw=0.3, fill="#555")
            R(ox + 0.22, ox + 0.36, 0.95, 1.43, sw=0.25, fill="#333")
            e.text(xs(ox) - 0.07, 1.18, f"OV-{'A' if side == 0 else 'B'}{i+1}", 2.0, fill="#fff")
        for j in range(2): R(CX1 + 0.18 + j * 0.42, CX1 + 0.52 + j * 0.42, 0.02, 0.6, sw=0.3, fill="#dde")
        e.dimy([0, 0.22, 0.87, SILL, 1.49, HEAD, H], -0.45)
        xd = sorted({round(xs(v), 4) for v in [0, CX0] + [o_ for ox in OVENS for o_ in (ox - 0.375, ox + 0.375)] + [CX1, L]})
        e.dimx(xd, -0.35, size=1.9)
        e.text(7.5, H + 0.35, f"벽 {'A (중정 쪽)' if side == 0 else 'B (옹벽 쪽)'} 전개도 1/50 — 실내에서 본 모습", 3.0, weight=700)
    return e

def build():
    sheets = [sheet_plan(), sheet_floor(), sheet_ceiling(), sheet_island(), sheet_elev()]
    pages = []
    for s in sheets:
        body = "\n".join(x for x in s.o if x)
        pages.append(f'<section class="pg"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PW} {PH}" width="{PW}mm" height="{PH}mm" font-family="{FONT}">'
                     f'<rect width="{PW}" height="{PH}" fill="#fff"/>{body}</svg></section>')
    html = ('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>한빛중 가정실습실 도면</title>'
            '<style>@page{size:A3 landscape;margin:0}body{margin:0}.pg{width:420mm;height:297mm;page-break-after:always;overflow:hidden}</style>'
            '</head><body>' + "".join(pages) + '</body></html>')
    open(os.path.join(HERE, "drawings.html"), "w", encoding="utf-8").write(html)
    for i, pg in enumerate(pages):
        svg = pg[len('<section class="pg">'):-len('</section>')]
        open(os.path.join(HERE, f"A-0{i+1}.svg"), "w", encoding="utf-8").write(svg)
    print("ok", len(pages))

if __name__ == "__main__":
    build()
