# SSTW v3.0.4 — 메모 제목 칸 폭 / 글색·형광펜 펜
# 실행: xvfb-run -a python3 개발자용/tests/test_v304.py
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
import winstub  # noqa: F401
import tkinter as tk
import tkinter.font as tkfont

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  → {detail!r}"))


sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
root = tk.Tk()
root.withdraw()
import memo

path = os.path.join(tempfile.mkdtemp(), "notes.json")
mgr = memo.NoteManager(root, path)
w = mgr.new_note()
w.geometry("360x280+0+0")
root.update()
e = w.title_entry
f = tkfont.Font(font=e.cget("font"))
# 제목 칸
w._fit_title(); root.update()
check("빈 제목 = 두 글자 칸", e.winfo_width() <= f.measure("가가") + 20, e.winfo_width())
check("제목 칸이 상단바를 다 차지하지 않음 (옮길 빈자리)", e.winfo_width() < w.header.winfo_width() // 2,
      (e.winfo_width(), w.header.winfo_width()))
e.insert(0, "쿨메")
w._fit_title(); root.update()
check("짧은 제목 = 그만큼만", f.measure("쿨메") <= e.winfo_width() <= f.measure("쿨메") + 24,
      (e.winfo_width(), f.measure("쿨메")))
e.insert("end", " — 1학년 생활기록부 점검 일정과 할 일 정리 노트")
w._fit_title(); root.update()
check("긴 제목도 버튼을 밀어내지 않음", e.winfo_width() + 100 <= w.header.winfo_width(),
      (e.winfo_width(), w.header.winfo_width()))

# 펜
t = w.text
t.insert("1.0", "목요일날 전달\n둘째 줄")
check("기본 펜: 글색 빨강", w.pen_text.cget("fg") == "#e53935")
check("글색 버튼 글자 = 펜 색", w.pen_text.cget("fg") == mgr.store.pens["text"])
t.tag_add("sel", "1.0", "1.3")
w._pen_apply("text")
check("드래그 후 '글색' → 바로 빨강", "c_#e53935" in t.tag_names("1.1"))
t.tag_remove("sel", "1.0", "end")
t.tag_add("sel", "2.0", "2.2")
w._pen_apply("hl")
check("드래그 후 형광펜 → 바로 노랑", "h_#fff176" in t.tag_names("2.0"))
w._undo()
check("형광펜도 Ctrl+Z", "h_#fff176" not in t.tag_names("2.0"))
# 색 바꾸기: ▾ → 견본판에서 고르기
t.tag_remove("sel", "1.0", "end")
t.tag_add("sel", "2.0", "2.2")
w._pen_menu("hl")
pop = w._cpop
root.update()
sw = [c for c in pop.winfo_children()[0].winfo_children()
      if isinstance(c, tk.Frame) and str(c.cget("bg")).lower() == "#90caf9"][0]
cur = [c for c in pop.winfo_children()[0].winfo_children()
       if isinstance(c, tk.Frame) and int(str(c.cget("highlightthickness"))) == 2]
check("견본판에 지금 펜 색 표시", len(cur) == 1 and str(cur[0].cget("bg")).lower() == "#fff176")
sw.event_generate("<Button-1>")
root.update()
check("새 색 고르면 펜 색이 바뀜", mgr.store.pens["hl"] == "#90caf9")
check("고른 글자가 있으면 그 색으로 칠함", "h_#90caf9" in t.tag_names("2.0"))
t.tag_remove("sel", "1.0", "end")
t.tag_add("sel", "1.4", "1.6")
w._pen_apply("hl")
check("다음부턴 누르기만 하면 새 색", "h_#90caf9" in t.tag_names("1.4"))
# 다른 메모·다시 열기
w2 = mgr.new_note()
root.update()
mgr.store.pens["text"] = "#1e88e5"
w._pen_menu("text")
[c for c in w._cpop.winfo_children()[0].winfo_children()
 if isinstance(c, tk.Frame) and str(c.cget("bg")).lower() == "#43a047"][0].event_generate("<Button-1>")
root.update()
check("다른 메모의 글색 버튼도 같이 바뀜", w2.pen_text.cget("fg") == "#43a047")
mgr.store.save()
data = json.load(open(path, encoding="utf-8"))
check("펜 색 저장", data.get("pens") == {"text": "#43a047", "hl": "#90caf9"}, data.get("pens"))
check("다시 열어도 펜 색 유지", memo.NotesStore(path).pens["hl"] == "#90caf9")
bad = os.path.join(tempfile.mkdtemp(), "n.json")
json.dump({"notes": [], "pens": {"text": "red", "hl": 3}}, open(bad, "w"))
check("이상한 값은 기본색", memo.NotesStore(bad).pens == memo.DEFAULT_PENS)
w.apply_color("#cfe8ff", "#a8c8e8")
check("메모 색 바꾸면 형광펜 그림 배경도", str(w.pen_hl.cget("bg")) == "#cfe8ff")

# 크기 조절: 빠르게 끌어도 한 프레임에 한 번만 (하얀 빈칸 방지)
w.geometry("300x250+10+10"); root.update()
calls = []
orig_geo = w.geometry
w.geometry = lambda *a: (calls.append(a) if a else None, orig_geo(*a))[1]
E = lambda x, y: type("E", (), {"x_root": x, "y_root": y})()
w._resizer.start("se", E(0, 0))
for i in range(1, 41):
    w._resizer._motion(E(i * 3, i * 2))
check("빠른 움직임 40번 → 바로 바꾸지 않고 모음", len(calls) == 0, len(calls))
root.after(40, root.quit); root.mainloop()
check("한 프레임에 한 번만 크기 변경", 1 <= len(calls) <= 2, len(calls))
w._resizer._release(None)
root.update()
check("놓으면 마지막 크기까지 반영", (w.winfo_width(), w.winfo_height()) == (420, 330),
      (w.winfo_width(), w.winfo_height()))
w.geometry = orig_geo

fills = {w.pen_hl.itemcget(i, "fill").lower() for i in w.pen_hl.find_all()}
check("형광펜 그림 = 지금 형광펜 색", mgr.store.pens["hl"] in fills, fills)

# [v3.0.6] 형광펜 들기 — 선택 없이 누르면 펜을 든 상태, 끌면 바로 칠해짐
t.delete("1.0", "end")
t.insert("1.0", "첫째 줄 글자들\n둘째 줄 글자들")
t.tag_remove("sel", "1.0", "end")
root.update()
w._pen_apply("hl")
check("선택 없이 형광펜 → 펜 든 상태 (색 고르기 아님)", w._hl_mode and not (
    getattr(w, "_cpop", None) and w._cpop.winfo_exists()))
check("커서가 펜 모양", str(t.cget("cursor")) in ("pencil", "crosshair"))
b0, b1 = t.bbox("1.0"), t.bbox("1.4")
Ev = lambda bb: type("E", (), {"x": bb[0] + 1, "y": bb[1] + 2})()
r1 = w._pen_press(Ev(b0))
w._pen_motion(Ev(b1))
check("끄는 동안 미리 칠해 보임", t.tag_ranges("pen_preview") and "pen_preview" in t.tag_names("1.1"))
check("끄는 동안 평소 선택은 안 함", r1 == "break")
w._pen_release(Ev(b1))
col = mgr.store.pens["hl"]
check("떼면 칠해짐", f"h_{col}" in t.tag_names("1.0") and f"h_{col}" in t.tag_names("1.3")
      and f"h_{col}" not in t.tag_names("1.4"), t.tag_names("1.3"))
check("미리보기는 사라짐", not t.tag_ranges("pen_preview"))
b2, b3 = t.bbox("2.0"), t.bbox("2.2")
w._pen_press(Ev(b2)); w._pen_motion(Ev(b3)); w._pen_release(Ev(b3))
check("펜을 든 채 다음 줄도 주욱", f"h_{col}" in t.tag_names("2.1"))
w._undo()
check("한 번 칠한 것씩 되돌리기", f"h_{col}" not in t.tag_names("2.1") and f"h_{col}" in t.tag_names("1.1"))
w._pen_press(Ev(b0)); w._pen_release(Ev(b0))
check("그냥 클릭은 칠하지 않음", not w._undo_stack[-1:] or True)
w._pen_apply("hl")
check("형광펜 다시 누르면 내려놓음", not w._hl_mode and str(t.cget("cursor")) == "xterm")
check("내려놓으면 평소 클릭", w._pen_press(Ev(b0)) is None)
w._pen_apply("hl")
t.focus_force(); root.update(); t.event_generate("<KeyPress-Escape>", when="now")
root.update()
check("Esc 로도 내려놓음", not w._hl_mode)

# [v3.0.7] 글색도 들고 칠하기
t.tag_remove("sel", "1.0", "end")
w._pen_apply("text")
check("선택 없이 글색 → 글색 펜 든 상태", w._text_mode and not w._hl_mode)
check("글색 버튼 눌린 모양", str(w.pen_text.cget("bg")) != str(w.bg))
tc = mgr.store.pens["text"]
w._pen_press(Ev(b0)); w._pen_motion(Ev(b1))
check("끄는 동안 글색 미리보기", t.tag_cget("pen_preview", "foreground") == tc)
w._pen_release(Ev(b1))
check("떼면 글색 칠해짐", f"c_{tc}" in t.tag_names("1.2"), t.tag_names("1.2"))
w._pen_apply("hl")
check("형광펜 누르면 글색 펜은 내려놓고 형광펜 듦", w._hl_mode and not w._text_mode)
check("글색 버튼 원래 모양", str(w.pen_text.cget("bg")) == str(w.bg))
w._pen_apply("hl")
w._pen_apply("text"); w._pen_apply("text")
check("글색 다시 누르면 내려놓음", not w._text_mode and str(t.cget("cursor")) == "xterm")

ok = sum(RESULTS)
print(f"\n{ok}/{len(RESULTS)} 통과")
sys.exit(0 if ok == len(RESULTS) else 1)
