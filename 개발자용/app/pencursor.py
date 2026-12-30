"""펜 마우스 커서 (.cur) 만들기 — [v3.0.9] 외부 패키지 없음.

Tk 기본 'pencil' 커서는 끝이 아래쪽에 있어 어디를 칠하는지 헷갈렸다 (사용자 실측).
펜촉이 왼쪽 위 끝(= 마우스가 가리키는 점)에 오고, 몸통이 오른쪽 아래로 뻗은
32×32 커서를 지금 펜 색으로 그려 .cur 파일로 저장한다. Windows 의 Tk 는
cursor="@경로.cur" 로 이 파일을 쓸 수 있다.
"""
import math
import os
import struct

SIZE = 32
HOT = (1, 1)          # 펜촉 끝 = 가리키는 점 (글색 펜)
HOT_HL = (2, 3)       # 형광펜: 비스듬한 펜촉 끝의 맨 앞 모서리


def _rgb(hexcol):
    h = hexcol.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _dark(rgb, f=0.6):
    return tuple(int(c * f) for c in rgb)


def _mix(rgb, other, f):
    return tuple(int(a + (b - a) * f) for a, b in zip(rgb, other))


def _inside(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xc = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xc:
                inside = not inside
    return inside


def _render(parts, hot, details=(), seams=True):
    """parts: [(색, 다각형)] — 다각형은 '펜 좌표'(x = 펜촉에서 꼭지 쪽 거리, y = 옆).
    펜이 왼쪽 위(펜촉) → 오른쪽 아래로 45° 놓이게 돌려 32×32 로 칠하고 바깥 테두리를 그린다.
    뒤에 오는 부분이 앞의 것을 덮는다. details: [(색, (x, y))] 펜 좌표의 점."""
    s = 1 / math.sqrt(2)
    ink = (40, 40, 52)
    grid = [[None] * SIZE for _ in range(SIZE)]
    for yy in range(SIZE):
        for xx in range(SIZE):
            votes = {}
            for oy in (0.2, 0.5, 0.8):
                for ox in (0.2, 0.5, 0.8):
                    dx, dy = xx + ox - hot[0], yy + oy - hot[1]
                    pt = ((dx + dy) * s, (dx - dy) * s)     # 화면 → 펜 좌표
                    hit = None
                    for col, poly in parts:
                        if _inside(pt, poly):
                            hit = col
                    if hit is not None:
                        votes[hit] = votes.get(hit, 0) + 1
            if votes and sum(votes.values()) >= 4:
                grid[yy][xx] = max(votes, key=votes.get)
    out = [[None] * SIZE for _ in range(SIZE)]
    for yy in range(SIZE):
        for xx in range(SIZE):
            c = grid[yy][xx]
            if c is None:
                continue
            edge = any(not (0 <= yy + a < SIZE and 0 <= xx + b < SIZE) or grid[yy + a][xx + b] is None
                       for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)))
            # 부분과 부분 사이(펜촉|목|몸통|뚜껑)에도 가는 선 — 오른쪽 아래 이웃만 봐서 한 줄로
            if not edge and seams:
                for a, b in ((0, 1), (1, 0)):
                    n = grid[yy + a][xx + b] if (yy + a < SIZE and xx + b < SIZE) else None
                    if n is not None and n != c:
                        edge = True
            out[yy][xx] = ink if edge else c
    for col, (px, py) in details:
        xx = int(round(hot[0] + (px + py) * s - 0.5))
        yy = int(round(hot[1] + (px - py) * s - 0.5))
        if 0 <= xx < SIZE and 0 <= yy < SIZE and out[yy][xx] is not None:
            out[yy][xx] = col
    # 가리키는 점은 꼭 칠해진 픽셀로 (펜 끝이 테두리 색)
    if out[hot[1]][hot[0]] is None:
        out[hot[1]][hot[0]] = ink
    return [[(c + (255,)) if c else (0, 0, 0, 0) for c in row] for row in out]


def _hl_pixels(col):
    """[v3.0.11] 형광펜 (사용자가 보여준 사진처럼): 넓적한 몸통 → 어깨가 좁아지는 사다리꼴 목 →
    좁은 펜촉, 끝은 비스듬히 잘린 납작한 면. 펜촉이 '위'를 향하고 맨 앞 모서리가 가리키는 점."""
    return _render(hl_parts(col), HOT_HL)


def hl_parts(col):
    """형광펜 모양 (펜 좌표 다각형) — 커서와 메모의 형광펜 버튼 그림이 같이 쓴다."""
    if isinstance(col, str):
        col = _rgb(col)
    tipc = _dark(col, 0.92)
    neck = _dark(col, 0.8)
    cap = (46, 49, 112)                                   # 뚜껑 (짙은 남색)
    return [
        (tipc, [(0, 0), (6.0, 0), (6.0, 4.6), (2.6, 4.6)]),           # 비스듬한 납작 펜촉
        (neck, [(5.8, -0.4), (9.6, -2.8), (9.6, 7.4), (5.8, 5.0)]),   # 사다리꼴 목(어깨)
        (col, [(9.4, -2.8), (21.5, -2.8), (21.5, 7.4), (9.4, 7.4)]),  # 몸통 = 지금 색
        (cap, [(21.3, -3.4), (29.0, -3.4), (29.0, 8.0), (21.3, 8.0)]),  # 뚜껑
    ]


def _fountain_pixels(col):
    """[v3.0.11] 글색 = 만년필 (사용자가 보여준 사진처럼): 펜촉(지금 색) · 가운데 갈라진 선과
    숨구멍 · 검은 그립과 몸통 · 금테(지금 색). 뾰족한 펜촉 끝이 가리키는 점."""
    black = (28, 28, 34)
    grip = (55, 55, 62)
    nib = col
    parts = [
        (nib, [(0, 0), (3, -1.4), (7, -3.0), (10.4, -2.3), (10.4, 2.3), (7, 3.0), (3, 1.4)]),
        (grip, [(10, -2.6), (13, -3.1), (13, 3.1), (10, 2.6)]),
        (black, [(12.8, -3.5), (24, -3.5), (24, 3.5), (12.8, 3.5)]),
        (col, [(23.8, -3.6), (25.4, -3.6), (25.4, 3.6), (23.8, 3.6)]),   # 금테 = 지금 색
        (black, [(25.2, -3.7), (30, -3.7), (30, 3.7), (25.2, 3.7)]),
    ]
    dark = (30, 30, 30)
    details = [(dark, (x, 0)) for x in (2.2, 3.4, 4.6, 5.8)] + [(dark, (6.8, 0))]
    details += [((140, 140, 150), (x, -1.6)) for x in (15, 17, 19, 21)]  # 몸통 광택
    return _render(parts, HOT, details, seams=False)


def pixels(kind, hexcol):
    """32×32 RGBA (위→아래 줄 순서). kind: 'hl' 형광펜 / 'text' 글색(만년필)."""
    col = _rgb(hexcol)
    return _hl_pixels(col) if kind == "hl" else _fountain_pixels(col)


def cur_bytes(kind, hexcol):
    """.cur 파일 내용 (32bpp BGRA + AND 마스크)."""
    px = pixels(kind, hexcol)
    xor = bytearray()
    for row in reversed(px):                       # BMP 는 아래 줄부터
        for r, g, b, a in row:
            xor += bytes((b, g, r, a))
    andm = bytearray()
    for row in reversed(px):
        bits = 0
        for i, p in enumerate(row):
            if p[3] == 0:
                bits |= 1 << (31 - i)
        andm += struct.pack(">I", bits)
    bih = struct.pack("<IiiHHIIiiII", 40, SIZE, SIZE * 2, 1, 32, 0,
                      len(xor) + len(andm), 0, 0, 0, 0)
    img = bih + bytes(xor) + bytes(andm)
    head = struct.pack("<HHH", 0, 2, 1)
    hx, hy = HOT_HL if kind == "hl" else HOT
    entry = struct.pack("<BBBBHHII", SIZE, SIZE, 0, 0, hx, hy, len(img), 6 + 16)
    return head + entry + img


def cursor_file(folder, kind, hexcol):
    """folder 안에 펜 커서 파일을 (없으면) 만들고 경로를 돌려준다. 실패하면 None.
    색마다 파일 하나 — 몇 KB 라 쌓여도 작고, 같은 색은 다시 만들지 않는다."""
    try:
        d = os.path.join(folder, "cursors")
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, f"pen4_{kind}_{hexcol.lstrip('#').lower()}.cur")
        if not os.path.exists(path):
            tmp = path + ".tmp"
            with open(tmp, "wb") as f:
                f.write(cur_bytes(kind, hexcol))
            os.replace(tmp, path)
        return path
    except Exception:
        return None
