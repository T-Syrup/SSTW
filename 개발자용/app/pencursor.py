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
HOT_HL = (3, 3)       # 형광펜: 납작한 펜촉 끝면의 가운데 (끝면이 잘리지 않게 조금 안쪽)


def _rgb(hexcol):
    h = hexcol.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _dark(rgb, f=0.6):
    return tuple(int(c * f) for c in rgb)


def pixels(kind, hexcol):
    """32×32 RGBA (위→아래 줄 순서). kind: 'hl' 형광펜 / 'text' 글색 펜."""
    col = _rgb(hexcol)
    ink = (60, 60, 60)
    if kind == "hl":
        # 굵은 형광펜, 몸통이 지금 색 / [v3.0.10] 펜촉은 사다리꼴 (끝이 납작 — 사용자 요청)
        body, tip, half, w0, hot = col, _dark(col, 0.78), 4.6, 1.5, HOT_HL
    else:
        body, tip, half, w0, hot = (90, 90, 90), col, 2.6, 0.6, HOT   # 가는 펜, 뾰족한 펜촉
    s = 1 / math.sqrt(2)
    out = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            px, py = x + 0.5 - hot[0], y + 0.5 - hot[1]
            t = (px + py) * s            # 펜 축 방향 거리 (펜촉에서부터)
            u = abs(px - py) * s         # 축에서 떨어진 거리
            c = None
            tl = 8 if kind == "hl" else 6    # 펜촉 길이
            if -0.5 <= t < tl:           # 펜촉: 끝면 폭 w0 → 몸통 폭으로 넓어짐
                w = w0 + (half - w0) * max(0.0, t) / tl
                if u <= w:
                    if kind == "hl":     # 사다리꼴 테두리 (끝면 포함)
                        c = ink if (w - u < 0.9 or t < 0.5) else tip
                    else:
                        c = ink if (w - u < 0.9 and t > 1.2) else tip
            elif tl <= t < 22:           # 몸통
                if u <= half:
                    c = ink if half - u < 1.0 else body
            elif 22 <= t < 26:           # 꼭지
                if u <= half - 0.5:
                    c = ink
            row.append((c + (255,)) if c else (0, 0, 0, 0))
        out.append(row)
    return out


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
        path = os.path.join(d, f"pen2_{kind}_{hexcol.lstrip('#').lower()}.cur")
        if not os.path.exists(path):
            tmp = path + ".tmp"
            with open(tmp, "wb") as f:
                f.write(cur_bytes(kind, hexcol))
            os.replace(tmp, path)
        return path
    except Exception:
        return None
