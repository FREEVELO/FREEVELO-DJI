"""3D 도면(아이소메트릭) A3 시트 생성: 3d/iso_*.png + 3d/labels.json → drawings_3d.html (PDF는 Chromium으로 인쇄)."""
import json, os, base64, math
HERE = os.path.dirname(os.path.abspath(__file__))
LAB = json.load(open(os.path.join(HERE, "3d", "labels.json"), encoding="utf-8"))
PW, PH = 420, 297
FONT = "'Noto Sans CJK KR','Noto Sans KR','Malgun Gothic',sans-serif"
SHEETS = [("3D-01", "전체 3D 투시도 — 남서쪽에서 (천장·벽 A·칠판벽 절단)", "iso_room_sw"),
          ("3D-02", "전체 3D 투시도 — 북동쪽에서 (천장·벽 B·수납벽 절단)", "iso_room_ne"),
          ("3D-03", "조리 아일랜드 3D 상세 (8조 동일)", "iso_island"),
          ("3D-04", "벽 오븐 카운터 3D 상세 (벽 B)", "iso_oven")]
def frame(no, title):
    o = [f'<rect x="10" y="10" width="{PW-20}" height="{PH-20}" fill="none" stroke="#000" stroke-width="0.7"/>']
    tx, ty = PW - 120, PH - 48
    o.append(f'<rect x="{tx}" y="{ty}" width="110" height="38" fill="#fff" stroke="#000" stroke-width="0.5"/>')
    rows = [("공사명", "한빛중학교 가정실습실 리모델링 (개념설계)"), ("도면명", title.split(" — ")[0] if len(title) > 30 else title), ("도면번호", no),
            ("축척", "N.S (3D 축척 없음)"), ("일자", "2026-12-02"), ("비고", "사진 기반 추정 치수 — 실측 후 수정, 시공도 아님")]
    for i, (k, v) in enumerate(rows):
        y = ty + 6 + i * 6
        if i < 5: o.append(f'<line x1="{tx}" y1="{ty+(i+1)*6.3:.1f}" x2="{tx+110}" y2="{ty+(i+1)*6.3:.1f}" stroke="#000" stroke-width="0.15"/>')
        o.append(f'<text x="{tx+2}" y="{y-0.6:.1f}" font-size="2.4" fill="#555">{k}</text><text x="{tx+20}" y="{y-0.6:.1f}" font-size="{3.0 if k=="도면명" else 2.5}" font-weight="{700 if k in ("도면명","도면번호") else 400}">{v}</text>')
    o.append(f'<line x1="{tx+18}" y1="{ty}" x2="{tx+18}" y2="{ty+38}" stroke="#000" stroke-width="0.15"/>')
    o.append(f'<text x="18" y="22" font-size="5" font-weight="700">{title}</text>')
    return o
def iso_svg(key, bx, by, bw, bh, fs=3.0):
    L = LAB[key]; w, h = L["w"], L["h"]
    s = min(bw / w, bh / h); iw, ih = w * s, h * s; ix, iy = bx + (bw - iw) / 2, by + (bh - ih) / 2
    img = base64.b64encode(open(os.path.join(HERE, "3d", key + ".png"), "rb").read()).decode()
    o = [f'<image x="{ix:.1f}" y="{iy:.1f}" width="{iw:.1f}" height="{ih:.1f}" href="data:image/png;base64,{img}"/>']
    cx, cy = ix + iw / 2, iy + ih / 2
    placed = []
    def tw(t): return sum(fs if ord(c) > 0x2000 else fs * 0.58 for c in t)
    for lb in L["labels"]:
        px, py = ix + lb["x"] * s, iy + lb["y"] * s
        dx, dy = px - cx, py - cy; n = math.hypot(dx, dy) or 1
        side = 1 if dx >= 0 else -1
        lx = px + dx / n * 10 * fs + side * 2 * fs; ly = py + dy / n * 6 * fs - 1.3 * fs
        w_ = tw(lb["t"]) + 5.3 * fs
        if side > 0 and lx + w_ > bx + bw: side = -1; lx = px - abs(dx / n * 10 * fs) - 2 * fs
        if side < 0 and lx - w_ < bx: side = 1; lx = px + abs(dx / n * 10 * fs) + 2 * fs
        ly = min(max(ly, by + fs), by + bh - fs)
        for _ in range(40):
            x0, x1 = (lx, lx + w_) if side > 0 else (lx - w_, lx)
            if all(x1 < a0 or x0 > a1 or ly + 0.85 * fs < b0 or ly - 1.2 * fs > b1 for a0, a1, b0, b1 in placed): break
            ly += 1.85 * fs if py < cy + 40 else -1.85 * fs
        placed.append((x0 - 1, x1 + 1, ly - 1.2 * fs, ly + 0.85 * fs))
        anc = "start" if side > 0 else "end"
        o.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{0.3 * fs:.2f}" fill="#c0392b"/>')
        o.append(f'<polyline points="{px:.1f},{py:.1f} {lx:.1f},{ly:.1f} {lx + side * 4.7 * fs:.1f},{ly:.1f}" fill="none" stroke="#c0392b" stroke-width="{0.1 * fs:.2f}"/>')
        o.append(f'<text x="{lx + side * 5 * fs:.1f}" y="{ly + 0.33 * fs:.1f}" font-size="{fs}" text-anchor="{anc}" stroke="#fff" stroke-width="{0.47 * fs:.2f}" paint-order="stroke" font-weight="600">{lb["t"]}</text>')
    return o

def legend_svg(x, y, cols=3, colw=92, fs=2.7, title=True):
    o = [f'<text x="{x}" y="{y}" font-size="{fs * 1.2:.1f}" font-weight="700">마감 범례</text>'] if title else []
    leg = LAB.get("_legend", []); rows = math.ceil(len(leg) / cols)
    for k, e in enumerate(leg):
        c_, r_ = k // rows, k % rows
        x0, y0 = x + c_ * colw, y + 4 + r_ * fs * 2.2
        r, g, b_ = (int(v * 255) for v in e["c"])
        o.append(f'<rect x="{x0}" y="{y0:.1f}" width="{fs * 2.6:.1f}" height="{fs * 1.55:.1f}" fill="rgb({r},{g},{b_})" stroke="#333" stroke-width="0.25"/>')
        o.append(f'<text x="{x0 + fs * 3.5:.1f}" y="{y0 + fs * 1.22:.1f}" font-size="{fs}">{e["t"]}</text>')
    return o

pages = []
for no, title, key in SHEETS:
    o = frame(no, title)
    o += iso_svg(key, 18, 28, PW - 36, PH - 28 - 54)
    o += legend_svg(18, 252, cols=3, colw=92)
    pages.append(f'<section class="pg"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PW} {PH}" width="{PW}mm" height="{PH}mm" font-family="{FONT}"><rect width="{PW}" height="{PH}" fill="#fff"/>{"".join(o)}</svg></section>')
if __name__ == "__main__":
  html = ('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>한빛중 가정실습실 3D 도면</title>'
        '<style>@page{size:A3 landscape;margin:0}body{margin:0}.pg{width:420mm;height:297mm;page-break-after:always;overflow:hidden}</style></head><body>' + "".join(pages) + '</body></html>')
  open(os.path.join(HERE, "drawings_3d.html"), "w", encoding="utf-8").write(html)
  print("ok", len(pages))
