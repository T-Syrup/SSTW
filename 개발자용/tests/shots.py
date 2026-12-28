# 실제 Windows 화면 캡처 (자동 빌드 점검용, 앱에는 들어가지 않음) — 예시 자료로 화면을 띄워 PNG 로 남긴다.
# 실행: python 개발자용\tests\shots.py <저장 폴더>     (pip install pillow 필요)
import os
import sys
import tempfile
import tkinter as tk
from datetime import datetime

out = os.path.abspath(sys.argv[1])
os.makedirs(out, exist_ok=True)
os.environ["APPDATA"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
from PIL import ImageGrab
import ime_fix
import panels
import schedule_timer as st
import ui


class Clock(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 9, 11, 12, 30)


st.datetime = panels.datetime = Clock
ui.dpi_aware()
root = tk.Tk()
if os.environ.get("SSTW_SCALE"):                    # 고배율 흉내
    k = float(os.environ["SSTW_SCALE"])
    root.tk.call("tk", "scaling", 96 * k / 72)
    ui.init(root)
    ui.S = k
    __import__("collapse").set_scale(k)
    ui.init = lambda r: None
cfg = st.default_config()
cfg.update(first_run=False, pos=[30, 30], board={"open": True, "tab": "tt"},
           neis={"org": "B10", "code": "1", "teacher": "예시", "grade": "1", "cls": "3"})
w = st.Widget(root, cfg)
ime_fix.install_all(root)
w._neis_refresh = lambda force=False: None
w._neis_day = "20261209"
days = st.neis._week_range("20261209")
L = ((1, 2, 4, 6), (1, 3, 5, 7), (2, 3, 5, 6), (2, 4, 7), (1, 3, 4, 6))
w._teacher_week = {d: [(p, "수학", f"1-{(p + i) % 5 + 1}") for p in ps] for i, (d, ps) in enumerate(zip(days, L))}
w._tt_changed = {(days[3], 4), (days[3], 5)}
w._meal_data = [("중식", "혼합잡곡밥\n소고기미역국\n돈육김치볶음\n계란말이\n배추김치\n감귤")]
for t, d in (("기말고사 성적 마감", "2026-12-11"), ("겨울방학식", "2026-12-31"), ("개학", "2027-02-02")):
    w.dday_store.add(t, d)
for t in ("가정통신문 회신 걷기", "수행평가 점수 나이스에 입력하기", "학부모 상담 전화"):
    w.todos.add(t)
w.todos.toggle(w.todos.items[2]["id"])
w.notes.add_text("협의회 안건\n수행평가 비율 조정, 보충 계획")
w.notes.add_text("교무실 프린터 토너 신청")
w._refresh_page("tt")
fonts = [ui.measure(c * 4, ui.font(60, True, ui.NUM)) for c in "0123456789"]
assert len(set(fonts)) == 1, "숫자 폭이 제각각이면 초가 바뀔 때 흔들린다"


def check_icons():
    """아이콘 글꼴에 우리가 쓰는 글자가 정말 있는지 (없으면 빈 네모로 보인다)."""
    import ctypes
    from ctypes import wintypes
    g, u = ctypes.windll.gdi32, ctypes.windll.user32
    u.GetDC.restype = g.CreateFontW.restype = ctypes.c_void_p
    dc = ctypes.c_void_p(u.GetDC(None))
    g.SelectObject(dc, ctypes.c_void_p(g.CreateFontW(-20, 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 0, 0, "Segoe MDL2 Assets")))
    face = ctypes.create_unicode_buffer(64)
    g.GetTextFaceW(dc, 64, face)
    text = "".join(ui._WIN.values())
    idx = (wintypes.WORD * len(text))()
    g.GetGlyphIndicesW(dc, ctypes.c_wchar_p(text), len(text), idx, 1)
    miss = [n for n, i in zip(ui._WIN, idx) if i == 0xFFFF]
    print("icon font", face.value, "missing", miss)
    assert face.value == "Segoe MDL2 Assets" and not miss, miss


check_icons()
print("scale", ui.S, "num", ui.NUM, "digit widths", fonts)


def shot(name, win):
    win.lift()
    root.update()
    over = []
    # 글자가 칸 밖으로 잘리는 라벨 찾기 (Windows 글꼴 폭 기준)

    def walk(c):
        for ch in c.winfo_children():
            if isinstance(ch, tk.Toplevel):
                continue
            if isinstance(ch, (tk.Label, tk.Button)) and ch.winfo_ismapped() and \
                    ch.winfo_width() + 1 < ch.winfo_reqwidth():
                over.append((ch.cget("text")[:30], ch.winfo_width(), ch.winfo_reqwidth()))
            walk(ch)
    walk(win)
    print("shot", name, win.winfo_width(), win.winfo_height(), "잘림:", over)
    root.after(400, root.quit)
    root.mainloop()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    ImageGrab.grab((x - 12, y - 12, x + win.winfo_width() + 12, y + win.winfo_height() + 12),
                   all_screens=True).save(os.path.join(out, name + ".png"))


w.tick()
cv = w.canvas
cv.update()
items = {cv.itemcget(i, "text"): cv.bbox(i) for i in cv.find_all() if cv.type(i) == "text"}
print("band", w.root.winfo_width(), items)
print("tabs", [(w.tabs.itemcget(i, "text"), w.tabs.bbox(i)) for i in w.tabs.find_all() if w.tabs.type(i) == "text"])
for key, _l, _c in panels.PAGES:
    w.show_tab(key)
    shot(key, root)
n = w.notes.show(w.notes.store.notes[0]["id"], near=root)
shot("sticky", n)
w.open_settings("school")
shot("settings", w.settings)
w.settings.destroy()
n.close()
w.open_fullscreen()
shot("full", w.fullscreen)
w.fullscreen.destroy()
w.collapse()
shot("circle", w._circle)
os._exit(0)
