# SSTW v3.0.9 — 형광펜·글색 두 번 그으면 지우기 / 펜촉이 위쪽인 커서
# 실행: xvfb-run -a python3 개발자용/tests/test_v309.py
import os
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
import winstub  # noqa: F401
import tkinter as tk

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  → {detail!r}"))


sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
root = tk.Tk()
root.withdraw()
import memo
import pencursor

mgr = memo.NoteManager(root, os.path.join(tempfile.mkdtemp(), "notes.json"))
w = mgr.new_note()
w.geometry("380x300+0+0")
root.update()
t = w.text
t.insert("1.0", "목요일날 이세림T 에게 전달")
root.update()
Ev = lambda idx: type("E", (), {"x": t.bbox(idx)[0] + 1, "y": t.bbox(idx)[1] + 2})()
hl = mgr.store.pens["hl"]
tc = mgr.store.pens["text"]


def stroke(a, b):
    w._pen_press(Ev(a)); w._pen_motion(Ev(b)); w._pen_release(Ev(b))


w._pen_apply("hl")
stroke("1.0", "1.4")
check("한 번 그으면 칠함", f"h_{hl}" in t.tag_names("1.1"))
w._pen_press(Ev("1.0")); w._pen_motion(Ev("1.4"))
check("두 번째 그을 땐 지워질 모습 미리보기", t.tag_cget("pen_preview", "background") == w.bg)
w._pen_release(Ev("1.4"))
check("같은 곳 두 번 그으면 지워짐", not any(x.startswith("h_") for x in t.tag_names("1.1")),
      t.tag_names("1.1"))
stroke("1.0", "1.4")
stroke("1.2", "1.8")
check("일부만 칠해진 곳을 그으면 이어서 칠함", f"h_{hl}" in t.tag_names("1.6") and f"h_{hl}" in t.tag_names("1.1"))
stroke("1.2", "1.6")
check("칠한 곳 안쪽만 다시 그으면 그 부분만 지움",
      f"h_{hl}" in t.tag_names("1.1") and f"h_{hl}" not in t.tag_names("1.3")
      and f"h_{hl}" in t.tag_names("1.7"))
w._undo()
check("지우기도 되돌리기", f"h_{hl}" in t.tag_names("1.3"))
# 다른 색 위에 그으면 지우지 않고 새 색으로
t.tag_add("h_#90caf9", "1.10", "1.14")
stroke("1.10", "1.14")
check("다른 색 형광펜 위엔 지금 색으로 덮어 칠함", f"h_{hl}" in t.tag_names("1.11")
      and "h_#90caf9" not in t.tag_names("1.11"))
# 글색도
w._pen_apply("text")
stroke("1.0", "1.3")
check("글색 한 번 = 칠함", f"c_{tc}" in t.tag_names("1.1"))
stroke("1.0", "1.3")
check("글색 두 번 = 원래 글자색", not any(x.startswith("c_") for x in t.tag_names("1.1")))
w._pen_apply("text")

# 커서
px = pencursor.pixels("hl", "#ff80ab")
check("형광펜 커서: 가리키는 점(3,3)이 납작한 펜촉 끝면", px[3][3][3] == 255 and px[0][0][3] == 0
      and px[1][1][3] == 0)
check("형광펜 펜촉 = 사다리꼴 (끝면이 몸통보다 좁고 뾰족하지 않음)",
      sum(1 for x in range(32) for y in range(32) if px[y][x][3] and abs((x - 3) + (y - 3)) <= 1) >= 3)
tp = pencursor.pixels("text", "#e53935")
check("글색 커서: 뾰족한 펜촉 끝이 (1,1)", tp[1][1][3] == 255 and tp[0][0][3] == 0)
check("몸통은 오른쪽 아래로", px[15][15][3] == 255 and px[30][2][3] == 0 and px[2][30][3] == 0)
check("형광펜 커서 몸통 = 지금 색", px[12][12][:3] == (0xff, 0x80, 0xab), px[12][12])
check("글색 커서 펜촉 = 지금 색", pencursor.pixels("text", "#e53935")[3][3][:3] == (0xe5, 0x39, 0x35))
d = pencursor.cur_bytes("hl", "#fff176")
h = struct.unpack("<HHH", d[:6])
e = struct.unpack("<BBBBHHII", d[6:22])
check(".cur 머리글 (커서, 32×32, 형광펜 가리키는 점 3,3)", h == (0, 2, 1) and e[:2] == (32, 32) and e[4:6] == (3, 3)
      and e[7] == 22 and e[6] == len(d) - 22, (h, e))
fold = tempfile.mkdtemp()
p1 = pencursor.cursor_file(fold, "hl", "#FFF176")
check("커서 파일은 메모 저장 폴더 안에 (임시 폴더 아님)", p1 and p1.startswith(fold) and os.path.getsize(p1) == len(d))
check("같은 색은 다시 안 만듦", pencursor.cursor_file(fold, "hl", "#fff176") == p1)
w._pen_apply("hl")
check("Windows 가 아니면 십자 커서", str(t.cget("cursor")) == "crosshair")
w._pen_apply("hl")

ok = sum(RESULTS)
print(f"\n{ok}/{len(RESULTS)} 통과")
sys.exit(0 if ok == len(RESULTS) else 1)
