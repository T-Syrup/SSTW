# SSTW v3 회귀 테스트 — 한 창(칠판 + 다섯 탭). SSTW_SCALE=1.5 로도 돌려 배율을 확인한다.
# 실행: xvfb-run -a python3 개발자용/tests/test_v3.py
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import winstub  # noqa: F401
import tkinter as tk
from datetime import date, datetime, timedelta

SCALE = float(os.environ.get("SSTW_SCALE", "1"))
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  → {detail}"))


root = tk.Tk()
root.withdraw()
import dialogs
import panels
import schedule_timer as st
import ui

ui.S = SCALE
if SCALE != 1:
    root.tk.call("tk", "scaling", 96 * SCALE / 72)
ERR = []
tk.Tk.report_callback_exception = lambda self, et, ev, tb: ERR.append(st._fmt_exc(et, ev, tb))


class Clock(datetime):
    at = datetime(2026, 12, 9, 11, 12, 30)         # 수요일 3교시

    @classmethod
    def now(cls, tz=None):
        return cls.at


st.datetime = panels.datetime = Clock
dialogs.askyesno = lambda *a, **k: True

# -- 옛 설정 이어받기 ------------------------------------------------------
os.makedirs(st.CONFIG_DIR, exist_ok=True)
json.dump({"notes": [{"id": "a1", "title": "", "text": "옛 메모", "x": 100, "y": 90, "w": 320, "h": 280}]},
          open(os.path.join(st.CONFIG_DIR, "notes.json"), "w", encoding="utf-8"), ensure_ascii=False)
cfg = st.default_config()
cfg.update(first_run=False, scheme="dark_amber", pos=[100, 60], size=[336, 182], opacity=0.97)
st.rescale_saved(cfg)
moved = json.load(open(os.path.join(st.CONFIG_DIR, "notes.json"), encoding="utf-8"))["notes"][0]
check("화면 배율에 맞춰 옛 위치·메모 크기 변환", cfg["pos"] == [int(100 * SCALE), int(60 * SCALE)]
      and moved["w"] == int(320 * SCALE), (cfg["pos"], moved))
st.rescale_saved(cfg)
check("두 번 변환하지 않음", cfg["pos"][0] == int(100 * SCALE))
w = st.Widget(tk.Toplevel(root), cfg)
w._neis_refresh = lambda force=False: None
root.update()
check("옛 색 이름 → 칠판", w.th is ui.THEMES["board"])
check("옛 메모가 그대로 붙어 있음", len(w.notes.windows) == 1 and w.notes.windows[0].note["text"] == "옛 메모")

# -- 타이머 --------------------------------------------------------------
cfg["neis"] = {"org": "B10", "code": "1", "teacher": "선생", "grade": "1", "cls": "3"}
days = st.neis._week_range("20261209")
w._teacher_week = {d: [(3, "수학", "1-3"), (5, "수학", "1-4")] for d in days}
w._neis_day = "20261209"
v = w._view()
check("수업 중: 교시와 들어간 반", v["title"] == "3교시  1-3 수학" and v["big"] == "22:30", v)
check("다음은 공강, 그 뒤 수업까지", [t for t, _ in v["side"]] ==
      ["11:35에 끝나요", "다음 4교시 공강", "5교시 1-4 수학"], v["side"])
check("하루 막대: 들어가는 교시만", v["classes"] == {3: "1-3 수학", 5: "1-4 수학"}, v["classes"])
for hh, mm, ss, want in ((11, 32, 0, "warn"), (11, 34, 30, "urgent"), (11, 40, 0, "normal")):
    Clock.at = datetime(2026, 12, 9, hh, mm, ss)
    w._render()
    check(f"{hh}:{mm} 색 = {want}", w._mode == want and
          str(w.canvas.cget("bg")) == ui.band(w.th, want)["bg"], w._mode)
Clock.at = datetime(2026, 12, 12, 10, 0, 0)        # 토요일
check("쉬는 날 = 현재 시각", w._view()["big"] == "10:00", w._view()["big"])
Clock.at = datetime(2026, 12, 9, 11, 12, 30)
w._render()


# -- 탭: 누르면 열리고 한 번 더 누르면 접힘 --------------------------------
def tab(key):
    i = [k for k, _l, _c in panels.PAGES].index(key)
    x, y = int(ui.px(w.w) * (i + .5) / 5), ui.px(st.TAB_H) // 2
    w.tabs.event_generate("<Button-1>", x=x, y=y)
    w.tabs.event_generate("<ButtonRelease-1>", x=x, y=y)
    root.update()


for key, _l, cls in panels.PAGES:
    if not (w.open and w.tab == key):
        tab(key)
    check(f"탭 열기: {key}", isinstance(w.page, cls) and w.root.winfo_height() == w.size()[1],
          (w.tab, w.root.winfo_height(), w.size()))
tab("dday")
check("한 번 더 누르면 접힘", not w.open and w.page is None and
      w.root.winfo_height() == ui.px(w.bh) + ui.px(st.TAB_H), w.root.winfo_height())
root.after(900, root.quit)
root.mainloop()
check("접은 상태가 저장됨", json.load(open(st.CONFIG_PATH, encoding="utf-8"))["board"]["open"] is False)

# -- 휴일: 학사일정의 공휴일·휴업일만 ---------------------------------------
ne = panels.neis
rows = [{"AA_YMD": "20261207", "EVENT_NM": "개교기념일", "SBTR_DD_SC_NM": "휴업일"},
        {"AA_YMD": "20261208", "EVENT_NM": "기말고사", "SBTR_DD_SC_NM": "해당없음"}]
asked = []
paged = ne._get_paged
ne._get_paged = lambda path, q, key=None: (asked.append(q), rows)[1]
sch = {"org": "B10", "code": "1"}
check("휴업일만 휴일, 시험은 수업일", ne.week_holidays(sch, "20261209") == {"20261207": "개교기념일"})
ne.week_holidays(sch, "20261209")
check("한 주에 한 번만 조회", len(asked) == 1)


def fail(*a, **k):
    raise OSError


ne._get_paged = fail
check("인터넷이 안 돼도 신정은 휴일", ne.week_holidays(sch, "20261229") == {"20270101": "신정"})
ne._get_paged = paged
w.show_tab("tt")
w._holidays = {days[4]: "신정"}
w._tt_changed = {(days[4], 1), (days[4], 4), (days[1], 2)}
w.page.switch("mine")
root.update()
texts = [w.page.cv.itemcget(i, "text") for i in w.page.cv.find_all() if w.page.cv.type(i) == "text"]
check("휴일은 '빠짐'이 아니라 휴일, 바뀐 수업에서 제외", w.page.marks.get("off") == ["신정"] and
      texts.count("빠짐") == 1 and "이번 주 바뀐 수업 1칸" in texts, texts)
w._holidays, w._tt_changed = {}, set()

# -- 체크리스트 ----------------------------------------------------------
tab("todo")
p = w.page
p.field.set("  가정통신문   걷기 ")
p.add()
p.field.set("")
p.add()
check("할 일 추가 (빈 칸은 무시)", [i["text"] for i in w.todos.items] == ["가정통신문 걷기"], w.todos.items)
w.todos.add("상담 전화")
p.toggle(w.todos.items[0]["id"])
check("끝낸 일은 아래로", [i["text"] for i in w.todos.ordered()] == ["상담 전화", "가정통신문 걷기"])
again = st.TodoStore(w.todos.path)
check("껐다 켜도 그대로", again.items == w.todos.items)
w.todos.clear_done()
check("끝낸 일 지우기", [i["text"] for i in w.todos.items] == ["상담 전화"])
open(w.todos.path, "w").write("{깨짐")
check("깨진 파일은 백업으로 복구", [i["text"] for i in st.TodoStore(w.todos.path).items] == ["상담 전화"])

# -- 메모 --------------------------------------------------------------
tab("memo")
w.page.field.set("프린터 토너 신청")
w.page.add()
n = w.notes.store.notes[-1]
check("탭에서 적은 메모는 목록에만", n["text"] == "프린터 토너 신청" and len(w.notes.windows) == 1)
win = w.notes.show(n["id"], near=w.root)
root.update()
check("누르면 바탕화면에 붙음", win.winfo_viewable() and n["shown"] and len(w.notes.windows) == 2)
win.text.insert("end", "\n두 줄")
win.close()
check("✕ = 떼기만, 내용은 남음", w.notes.store.get(n["id"])["text"] == "프린터 토너 신청\n두 줄"
      and not w.notes.store.get(n["id"])["shown"], n)
w.notes.close_all()
fresh = st.NoteManager(root, w.notes.store.path)
fresh.restore()
check("뗀 메모는 다시 켜도 붙지 않음", fresh.windows == [] and len(fresh.store.notes) == 2)
nw = w.notes.new_note(near=w.root)
root.update()
check("새 메모지는 타이머를 가리지 않음", nw.winfo_x() >= w.root.winfo_x() + w.root.winfo_width()
      or nw.winfo_x() + nw.winfo_width() <= w.root.winfo_x(), (nw.winfo_x(), w.root.winfo_x()))
nw.close()
check("빈 메모지는 닫으면 사라짐", len(w.notes.store.notes) == 2)
w.page.remove("a1")
check("메모 지우기", [x["id"] for x in w.notes.store.notes] == [n["id"]])

# 속도: 길고 많은 메모에서도 버벅이지 않아야 한다 (v3.0.1)
import time
calls = []
real = ui.tkfont.Font.measure
ui.tkfont.Font.measure = lambda self, *a, **k: (calls.append(1), real(self, *a, **k))[1]
extra = [w.notes.add_text(f"긴 메모 {i}\n" + f"협의회 안건 {i} 정리와 보충 계획 " * 60)["id"] for i in range(20)]
w.page.refresh()
check("긴 메모 20개도 글자 폭 재기 400번 이하", len(calls) <= 400, len(calls))
n0 = len(calls)
w.page.refresh()
check("바뀐 것이 없으면 다시 그리지 않음", len(calls) == n0)
ui.tkfont.Font.measure = real
check("말줄임이 폭 안에 들어감", ui.measure(ui.fit("가나다라 " * 500, ui.font(13), 200), ui.font(13)) <= 200
      and ui.fit("짧은 글", ui.font(13), 200) == "짧은 글")
m0 = os.stat(w.notes.store.path).st_mtime_ns
w.notes.store.save()
check("바뀐 것이 없으면 파일을 쓰지 않음", os.stat(w.notes.store.path).st_mtime_ns == m0)
root.update()
a, b, nid = w.page.hits[0]
w.page._click(type("E", (), {"x": 30, "y": (a + b) // 2})())
check("목록의 메모를 누르면 붙음", nid == extra[-1] and any(x.note["id"] == nid for x in w.notes.windows))
w.page._click(type("E", (), {"x": w.page.right - 5, "y": (a + b) // 2})())
check("휴지통을 누르면 지움", w.notes.store.get(nid) is None)
for i in extra[:-1]:
    w.notes.delete_id(i)

# -- D-day ------------------------------------------------------------
today = date(2026, 12, 9)
for s, want in (("1/7", date(2027, 1, 7)), ("1231", date(2026, 12, 31)), ("2027-01-07", date(2027, 1, 7)),
                ("20270107", date(2027, 1, 7)), ("1월 7일", date(2027, 1, 7)), ("2/30", None), ("", None),
                ("방학", None)):
    check(f"날짜 읽기 {s!r}", panels.parse_day(s, today) == want, panels.parse_day(s, today))
tab("dday")
w.page.name.set("개학")
w.page.add()
check("날짜 없이 추가하면 안내", w.page.err.winfo_manager() == "pack" and not w.dday_store.items)
soon = Clock.at.date() + timedelta(days=5)
w.page.when.set(soon.isoformat())
w.page.add()
check("추가하면 탭에 D-5", w.tab_label("dday", "D-day") == "D-5", w.dday_store.items)

# -- 급식 --------------------------------------------------------------
w._meal_data = [("중식@1", "현미밥\n미역국 ")]
tab("meal")
txt = lambda f: [c.cget("text") for c in f.winfo_children() if isinstance(c, tk.Label)]
check("오늘 급식", txt(w.page.list.inner) == ["현미밥", "미역국"], txt(w.page.list.inner))
panels.neis.fetch_meal = lambda *a: [("중식", a[2])]
w.page.move(1)
root.after(600, root.quit)
root.mainloop()
check("다음 날 급식", txt(w.page.list.inner) == ["20261210"], txt(w.page.list.inner))
w.page.move(1)
w.page.move(1)
check("주말은 건너뜀", w.page.day == date(2026, 12, 14), w.page.day)

# -- 색 · 크게 보기 · 설정 --------------------------------------------------
for name in ui.THEMES:
    w.apply_scheme(name)
    for key, _l, _c in panels.PAGES:
        w.show_tab(key)
        root.update()
st._monitor_rect_for = lambda x, y: (0, 0, 1280, 800)
w.open_fullscreen()
root.update()
w._render()
check("크게 보기에 남은 시간", "".join(w.fullscreen.cv.itemcget(i, "text")
      for i in w.fullscreen.cv.find_withtag("big")) == "22:30")
xs = [w.canvas.coords(i)[0] for i in w.canvas.find_withtag("big")]
Clock.at = datetime(2026, 12, 9, 11, 13, 49)       # 21:11
w._render()
check("숫자가 바뀌어도 자리는 그대로", xs == [w.canvas.coords(i)[0] for i in w.canvas.find_withtag("big")]
      and w.canvas.itemcget("big4", "text") == "1", xs)
w.fullscreen.destroy()
w.open_settings("school")
root.update()
check("[학교 고르기] → 설정의 학교 탭", str(w.settings.nb.select()) == str(w.settings.tab_school))
h = w.settings.tab_school.winfo_reqheight()
check("설정: 학교 탭이 창 안에 다 들어감", h <= w.settings.tab_school.winfo_height(),
      (h, w.settings.tab_school.winfo_height()))
w.settings.destroy()

# -- 크기 조절 -----------------------------------------------------------
w.show_tab("tt")
w._start_resize("se", type("E", (), {"x_root": 0, "y_root": 0})())
w._resizer._motion(type("E", (), {"x_root": ui.px(80), "y_root": ui.px(60)})())
root.update()
w._resizer._release(None)
check("끌면 넓어지고 탭이 길어짐", abs(w.w - (st.WIDGET_W + 80)) < 3 and abs(w.ph - (st.PANEL_H + 60)) < 3
      and w.bh == st.BAND_H, (w.w, w.ph, w.bh))
check("화면 오류 없음", not ERR, ERR[:1])

print(f"\n{sum(RESULTS)}/{len(RESULTS)} 통과")
sys.stdout.flush()
os._exit(0 if all(RESULTS) else 1)
