# -*- coding: utf-8 -*-
"""타이머 아래 다섯 탭 — 시간표 · 메모 · 체크리스트 · 급식 · D-day (v3)."""
import re
import threading
import tkinter as tk
from datetime import date, datetime, timedelta

import dialogs
import neis
import ui
from dday import CalendarFrame, days_until, dday_text
from ui import font, px

DAYS = "월화수목금토일"


def _int(v):
    try:
        return int(v)
    except Exception:
        return 0


class Page(tk.Frame):
    def __init__(self, parent, app):
        self.app, self.th = app, app.th
        super().__init__(parent, bg=self.th["paper"])
        self.build()

    def build(self):
        pass

    def refresh(self):
        pass

    def wheel(self, e):
        s = getattr(self, "list", None)
        if s is not None:
            s.wheel(e)

    def notice(self, parent, title, body="", action=None, cmd=None):
        """빈 화면 — 무엇을 하면 되는지."""
        f = tk.Frame(parent, bg=self.th["paper"])
        tk.Label(f, text=title, bg=self.th["paper"], fg=self.th["ink"], font=font(14, True),
                 justify="left", anchor="w").pack(anchor="w")
        if body:
            tk.Label(f, text=body, bg=self.th["paper"], fg=self.th["sub"], font=font(13),
                     justify="left", anchor="w", wraplength=px(320)).pack(anchor="w", pady=(px(4), 0))
        if action:
            ui.button(f, action, cmd, self.th).pack(anchor="w", pady=(px(12), 0))
        return f


# ---------------------------------------------------------------------------
class Timetable(Page):
    def build(self):
        th, n = self.th, self.app.cfg.get("neis") or {}
        self.view = self.app.cfg.get("tt_view") or ("mine" if (n.get("mine") or n.get("teacher")) else "class")
        head = tk.Frame(self, bg=th["paper"])
        head.pack(fill="x", padx=px(12), pady=(px(10), px(4)))
        self.seg = {}
        for key, label in (("mine", "내 수업"), ("class", "우리 반")):
            lb = tk.Label(head, text=label, bg=th["paper"], cursor="hand2", padx=px(4), pady=px(2))
            lb.pack(side="left", padx=(0, px(8)))
            lb.bind("<Button-1>", lambda e, k=key: self.switch(k))
            self.seg[key] = lb
        ui.link(head, ui.icon("reload"), self.reload, th, fnt=ui.icon_font(12)).pack(side="right")
        self.info = tk.Label(head, bg=th["paper"], fg=th["sub"], font=font(11))
        self.info.pack(side="right", padx=(0, px(4)))
        self.cv = tk.Canvas(self, bg=th["paper"], highlightthickness=0, bd=0)
        self.cv.pack(fill="both", expand=True, padx=px(12), pady=(0, px(12)))
        self.cv.bind("<Configure>", lambda e: self.refresh())
        self.msg = None
        self.marks = {}

    def switch(self, key):
        self.view = key
        self.app.cfg["tt_view"] = key
        self.app.save()
        self.refresh()

    def reload(self):
        self.info.config(text="가져오는 중")
        self.app._neis_refresh(force=True)

    def week(self):
        """화면에 그릴 표 → (날짜 5개, {ymd: {교시: 글}}, 바뀐 칸)."""
        a = self.app
        days = neis._week_range(datetime.now().strftime("%Y%m%d"))
        if self.view == "mine":
            wk, chg = a._filter_week(a._teacher_week) or {}, getattr(a, "_tt_changed", None) or set()
            out = {}
            for d in days:
                by = {}
                for p, s, c in wk.get(d) or []:
                    by.setdefault(_int(p), []).append((s, c))
                out[d] = {p: a.merge_period(v) for p, v in by.items()}
            return days, out, {tuple(x) for x in chg}
        return days, {d: {_int(k): v for k, v in (a._tt_week.get(d) or {}).items()} for d in days}, set()

    def refresh(self):
        th, a, cv = self.th, self.app, self.cv
        for k, lb in self.seg.items():
            on = k == self.view
            lb.config(font=font(13, on), fg=th["ink"] if on else th["sub"])
        cv.delete("all")
        self.marks = {}
        if self.msg is not None:
            self.msg.destroy()
            self.msg = None
        n, ymd = a.cfg.get("neis") or {}, datetime.now().strftime("%Y%m%d")
        days, table, changed = self.week()
        off_days = {d: nm for d, nm in (a._holidays or {}).items() if d in days}
        for d in off_days:                 # 쉬는 날 빠진 수업은 '바뀐 수업'이 아니다
            table[d] = {}
        changed = {(d, p) for d, p in changed if d not in off_days}
        note = None
        go = lambda: a.open_settings("school")
        if not (n.get("org") and n.get("code")):
            note = ("학교를 먼저 골라 주세요", "학교를 고르면 컴시간알리미 시간표와 급식을 매일 알아서 가져와요.",
                    "학교 고르기", go)
        elif self.view == "mine" and not (n.get("mine") or n.get("teacher")):
            note = ("선생님 이름을 넣어 주세요", "이름으로 컴시간 시간표에서 들어가는 반을 찾아 채워요.",
                    "이름 넣기", go)
        elif self.view == "class" and not (n.get("grade") and n.get("cls")):
            note = ("담임 반을 넣어 주세요", "학년과 반을 넣으면 우리 반 시간표가 여기에 나와요.",
                    "반 넣기", go)
        elif not any(table.values()):
            if a._neis_day != ymd or a._neis_busy:
                note = ("시간표를 가져오고 있어요",)
            elif len(off_days) == 5:
                note = ("이번 주는 모두 쉬는 날이에요", ", ".join(dict.fromkeys(off_days.values())))
            else:
                note = ("이번 주 시간표가 없어요", "방학이거나 학교에서 아직 올리지 않았어요.",
                        "다시 가져오기", self.reload)
        if note:
            self.info.config(text="")
            self.msg = self.notice(self, *note)
            self.msg.place(x=px(16), y=px(52))
            return
        off = getattr(a, "_neis_note", "")
        self.info.config(text="인터넷 연결 없음" if off else "")
        W, H = cv.winfo_width(), cv.winfo_height()
        if W < 50 or H < 50:
            return
        chg_here = {(d, p) for d, p in changed if d in days}
        maxp = max([p for d in days for p in table[d]] + [p for _d, p in chg_here] + [6])
        cur, nxt = a._period_marks()
        left, top = px(24), px(26)
        foot = px(18) if chg_here else 0
        lunch = px(8) if maxp >= 5 else 0
        rh = (H - top - foot - lunch) / maxp
        cw = (W - left) / 5
        today = days.index(ymd) if ymd in days else None
        y_of = lambda p: top + rh * (p - 1) + (lunch if p > 4 else 0)
        if today is not None:
            cv.create_rectangle(left + cw * today, 0, left + cw * (today + 1), H - foot,
                                fill=th["tint"], outline="")
        for i, d in enumerate(days):
            on = i == today
            cv.create_text(left + cw * (i + .5), top / 2 - 1, text=f"{DAYS[i]} {int(d[6:])}",
                           font=font(12, on), fill=th["ink"] if on else th["sub"])
        big, small = font(14, True), font(11)
        for p in range(1, maxp + 1):
            y = y_of(p)
            if p == 5 and lunch:
                cv.create_rectangle(0, y - lunch, W, y - lunch + 1, fill=th["line"], outline="")
            if not (p == 5 and lunch):
                cv.create_line(0, y, W, y, fill=th["line"])
            else:
                cv.create_line(0, y, W, y, fill=th["line"])
            here = today is not None and p in (cur, nxt)
            cv.create_text(px(9), y + rh / 2, text=str(p), font=font(12, here),
                           fill=th["ink"] if here else th["sub"])
            for i, d in enumerate(days):
                t = table[d].get(p, "")
                ch = (d, p) in chg_here
                x = left + cw * i
                now = i == today and p == cur
                nx = i == today and p == nxt
                fg, sub = th["ink"], th["sub"]
                if now:
                    fill, fg = ("#ffd95a", "#26301f")
                    sub = fg
                    cv.create_rectangle(x + 1, y + 1, x + cw, y + rh, fill=fill, outline="")
                    self.marks["now"] = t
                elif nx:
                    cv.create_rectangle(x + 2, y + 2, x + cw - 1, y + rh - 1, outline=th["key"], width=2)
                    self.marks["next"] = t
                if ch:
                    k = px(9)
                    cv.create_polygon(x + cw - k, y + 1, x + cw, y + 1, x + cw, y + 1 + k,
                                      fill=ui.CHANGED, outline="")
                    if not t:
                        t, fg = "빠짐", th["sub"]
                m = re.match(r"(\d+-\d+)\s+(.+)", t)
                if m and rh >= px(30):
                    cv.create_text(x + cw / 2, y + rh / 2 - px(6), text=m.group(1), font=big, fill=fg)
                    cv.create_text(x + cw / 2, y + rh / 2 + px(9), fill=sub, font=small,
                                   text=ui.fit(m.group(2), small, cw - px(6)))
                elif m:
                    cv.create_text(x + cw / 2, y + rh / 2, text=m.group(1), font=font(13, True), fill=fg)
                elif t:
                    f = font(12, now or ch) if self.view == "class" or t == "빠짐" else font(12, True)
                    cv.create_text(x + cw / 2, y + rh / 2, text=ui.fit(t, f, cw - px(6)), font=f, fill=fg)
        for i, d in enumerate(days):       # 쉬는 날은 칸을 합쳐 한 덩어리로
            if d in off_days:
                x = left + cw * i
                cv.create_rectangle(x + 2, top + 2, x + cw - 1, H - foot - 1, fill=th["field"], outline="")
                y = top + (H - foot - top) / 2
                nm = off_days[d]
                cv.create_text(x + cw / 2, y - px(9), text="휴일", font=font(14, True), fill=th["sub"])
                cv.create_text(x + cw / 2, y + px(10), text=ui.fit(nm, small, cw - px(6)),
                               font=small, fill=th["sub"])
                self.marks.setdefault("off", []).append(nm)
        if foot:
            y = H - foot / 2 + px(2)
            cv.create_polygon(1, y - px(4), 1 + px(9), y - px(4), 1 + px(9), y + px(5), fill=ui.CHANGED)
            cv.create_text(px(15), y, anchor="w", font=font(11), fill=th["sub"],
                           text=f"이번 주 바뀐 수업 {len(chg_here)}칸")


# ---------------------------------------------------------------------------
class Memos(Page):
    def build(self):
        th = self.th
        row = tk.Frame(self, bg=th["paper"])
        row.pack(fill="x", padx=px(12), pady=(px(12), px(8)))
        ui.button(row, "새 메모지", lambda: self.app.new_note(), th).pack(side="right", fill="y")
        self.field = ui.Field(row, "메모를 적고 Enter", th, self.add)
        self.field.pack(side="left", fill="x", expand=True, padx=(0, px(8)))
        self.foot = tk.Frame(self, bg=th["paper"])
        self.foot.pack(side="bottom", fill="x", padx=px(12), pady=(px(2), px(8)))
        self.list = ui.Scroll(self, th)
        self.list.pack(fill="both", expand=True, padx=(px(12), px(10)))
        cv = self.list.cv
        cv.bind("<ButtonRelease-1>", self._click)
        cv.bind("<Motion>", lambda e: cv.config(cursor="hand2" if self._at(e)[0] else ""))
        self.list.on_width = lambda w: self.refresh()      # 폭이 바뀌면 말줄임도 다시
        self.refresh()

    def add(self):
        t = self.field.get()
        if t:
            self.app.notes.add_text(t)
            self.field.set("")
            self.refresh()

    def refresh(self):
        """목록 그리기 — 메모마다 부품을 만들지 않고 캔버스 한 장에 그린다 (많아도 가볍게).
        보이는 내용이 그대로면 아무것도 하지 않는다."""
        th, mgr = self.th, self.app.notes
        from memo import NOTE_TEXT, _palette_of, _shade
        shown = {w.note["id"] for w in mgr.windows if w not in mgr.collapsed}
        W = self.list.cv.winfo_width()
        W = (W if W > 50 else px(self.app.w) - px(22)) - px(8)
        rows = []
        for n in reversed(mgr.store.notes):
            lines = [s.strip() for s in (n.get("text") or "")[:600].splitlines() if s.strip()]
            title = (n.get("title") or "").strip()
            head = title or (lines[0] if lines else "빈 메모")
            rest = " ".join(lines if title else lines[1:])[:200]
            rows.append((n["id"], head[:200], rest, _palette_of(n.get("color"))[0], n["id"] in shown))
        sig = (W, rows)
        if sig == getattr(self, "_sig", None):
            return
        self._sig = sig
        cv = self.list.cv
        cv.delete("card")
        self.list.clear()
        for w in self.foot.winfo_children():
            w.destroy()
        self.hits = []                # (위, 아래, 메모 id)
        if not rows:
            self.list.drawn = None
            self.notice(self.list.inner, "메모가 없어요",
                        "위에 바로 적거나, [새 메모지]로 바탕화면에 붙이는 메모를 만드세요."
                        ).pack(anchor="w", padx=px(4), pady=px(10))
            self.list._sync()
            return
        f1, f2, f3, fi = font(13, True), font(12), font(11), ui.icon_font(12)
        tag = "붙어 있음"
        tag_w = ui.measure(tag, f3) + px(12)
        y = 0
        for nid, head, rest, bg, on in rows:
            h = px(54 if rest else 36)
            cv.create_rectangle(0, y, W, y + h, fill=bg, outline="", tags="card")
            room = W - px(10) - px(34) - (tag_w if on else 0)
            cv.create_text(px(10), y + px(18), anchor="w", text=ui.fit(head, f1, room), font=f1,
                           fill=NOTE_TEXT, tags="card")
            if rest:
                cv.create_text(px(10), y + px(37), anchor="w", text=ui.fit(rest, f2, room), font=f2,
                               fill=_shade(bg, .45), tags="card")
            if on:
                cv.create_text(W - px(34), y + h / 2, anchor="e", text=tag, font=f3,
                               fill=_shade(bg, .5), tags="card")
            cv.create_text(W - px(15), y + h / 2, text=ui.icon("trash"), font=fi,
                           fill=_shade(bg, .62), tags="card")
            self.hits.append((y, y + h, nid))
            y += h + px(6)
        self.right = W
        self.list.drawn = y
        self.list._sync()
        if len(shown) < len(rows):
            ui.link(self.foot, "모두 바탕화면에 붙이기", lambda: (mgr.open_closed(), mgr.expand_all()), th).pack(side="left")
        if shown:
            ui.link(self.foot, "모두 떼어 두기", mgr.close_all, th).pack(side="right")

    def _at(self, e):
        """마우스 아래 메모 → (id, 휴지통인가)."""
        y = self.list.cv.canvasy(e.y)
        for a, b, nid in getattr(self, "hits", ()):
            if a <= y < b and e.x < self.right:
                return nid, e.x > self.right - px(30)
        return None, False

    def _click(self, e):
        nid, trash = self._at(e)
        if nid:
            (self.remove if trash else self.open)(nid)

    def open(self, nid):
        self.app.notes.show(nid, near=self.app.root)

    def remove(self, nid):
        n = self.app.notes.store.get(nid)
        if n is None:
            return
        if (n.get("text") or n.get("title") or "").strip() and not dialogs.askyesno(
                "메모 지우기", "이 메모를 지울까요?\n지우면 되돌릴 수 없어요.", parent=self.app.root):
            return
        self.app.notes.delete_id(nid)


# ---------------------------------------------------------------------------
class Todos(Page):
    def build(self):
        th = self.th
        self.field = ui.Field(self, "할 일을 적고 Enter", th, self.add)
        self.field.pack(fill="x", padx=px(12), pady=(px(12), px(6)))
        self.foot = tk.Frame(self, bg=th["paper"])
        self.foot.pack(side="bottom", fill="x", padx=px(12), pady=(px(2), px(8)))
        self.list = ui.Scroll(self, th)
        self.list.pack(fill="both", expand=True, padx=(px(12), px(10)))
        self.labels = []
        self.list.on_width = self._wrap
        self.refresh()

    def _wrap(self, w):
        for lb in self.labels:
            try:
                lb.config(wraplength=max(px(80), w - px(66)))
            except tk.TclError:
                pass

    def add(self):
        if self.app.todos.add(self.field.get()):
            self.field.set("")
            self.refresh()

    def refresh(self):
        th, st = self.th, self.app.todos
        self.list.clear()
        self.labels = []
        for w in self.foot.winfo_children():
            w.destroy()
        items = st.ordered()
        if not items:
            self.notice(self.list.inner, "할 일이 없어요",
                        "가정통신문 걷기, 수행평가 입력처럼 잊으면 안 되는 일을 적어 두세요."
                        ).pack(anchor="w", padx=px(4), pady=px(10))
            return
        for it in items:
            self._row(it)
        self._wrap(self.list.cv.winfo_width() - px(8) if self.list.cv.winfo_width() > 50 else px(330))
        done = sum(1 for i in items if i.get("done"))
        left = len(items) - done
        tk.Label(self.foot, text=f"{left}개 남음" if left else "모두 끝냈어요", bg=th["paper"],
                 fg=th["sub"], font=font(12)).pack(side="left", padx=px(4))
        if done:
            ui.link(self.foot, f"끝낸 일 {done}개 지우기",
                    lambda: (st.clear_done(), self.refresh()), th).pack(side="right")

    def _row(self, it):
        th, done = self.th, bool(it.get("done"))
        r = tk.Frame(self.list.inner, bg=th["paper"])
        r.pack(fill="x")
        k = px(18)
        box = tk.Canvas(r, width=k + 2, height=k + 2, bg=th["paper"], highlightthickness=0, cursor="hand2")
        box.pack(side="left", anchor="n", padx=(px(4), px(8)), pady=px(7))
        box.create_rectangle(1, 1, k, k, outline=th["key"] if done else th["sub"],
                             fill=th["key"] if done else th["paper"], width=1)
        if done:
            box.create_text(k / 2 + 1, k / 2 + 1, text=ui.icon("check"), font=ui.icon_font(12), fill=th["on_key"])
        x = ui.link(r, ui.icon("trash"), lambda: (self.app.todos.remove(it["id"]), self.refresh()), th,
                    fnt=ui.icon_font(12), color=th["line"])
        x.pack(side="right", anchor="n", pady=px(5))
        lb = tk.Label(r, text=it["text"], bg=th["paper"], fg=th["sub"] if done else th["ink"],
                      font=font(13, strike=done), justify="left", anchor="w", cursor="hand2")
        lb.pack(side="left", fill="x", expand=True, pady=px(5))
        self.labels.append(lb)
        tk.Frame(self.list.inner, bg=th["line"], height=1).pack(fill="x")
        box.bind("<Button-1>", lambda e: self.toggle(it["id"]))
        lb.bind("<Button-1>", lambda e: self._click(it["id"]))
        lb.bind("<Double-Button-1>", lambda e: self.edit(it, r, lb))

    def _click(self, tid):
        """한 번 = 체크, 두 번 = 고치기 — 두 번째 클릭을 잠깐 기다린다."""
        self._job = self.after(230, lambda: self.toggle(tid))

    def toggle(self, tid):
        self.app.todos.toggle(tid)
        self.refresh()

    def edit(self, it, row, lb):
        if getattr(self, "_job", None):
            self.after_cancel(self._job)
            self._job = None
        lb.pack_forget()

        def done(save=True):
            if ent.winfo_exists():
                t = ent.get()
                if save:
                    self.app.todos.edit(it["id"], t)
                self.after_idle(self.refresh)
        ent = tk.Entry(row, bg=self.th["field"], fg=self.th["ink"], insertbackground=self.th["ink"],
                       relief="flat", font=font(13))
        ent.insert(0, it["text"])
        ent.pack(side="left", fill="x", expand=True, ipady=px(3))
        ent.focus_set()
        ent.icursor("end")
        ent.bind("<Return>", lambda e: done())
        ent.bind("<Escape>", lambda e: done(False))
        ent.bind("<FocusOut>", lambda e: done())


# ---------------------------------------------------------------------------
class Meal(Page):
    def build(self):
        th = self.th
        self.day = None                  # None = 오늘 (자정이 지나도 따라간다)
        self.mem, self.busy = {}, set()
        head = tk.Frame(self, bg=th["paper"])
        head.pack(fill="x", padx=px(12), pady=(px(10), px(2)))
        self.when = tk.Label(head, bg=th["paper"], fg=th["ink"], font=font(13, True))
        self.when.pack(side="left", padx=px(4))
        ui.link(head, ui.icon("next"), lambda: self.move(1), th, fnt=ui.icon_font(12)).pack(side="right")
        ui.link(head, ui.icon("prev"), lambda: self.move(-1), th, fnt=ui.icon_font(12)).pack(side="right")
        self.back = ui.link(head, "오늘", lambda: self.go(None), th)
        self.list = ui.Scroll(self, th)
        self.list.pack(fill="both", expand=True, padx=(px(12), px(10)), pady=(0, px(10)))
        self.refresh()

    def move(self, d):
        t = (self.day or datetime.now().date()) + timedelta(days=d)
        while t.weekday() > 4:            # 주말 급식은 없다
            t += timedelta(days=d)
        self.go(t)

    def go(self, d):
        self.day = None if d == datetime.now().date() else d
        self.refresh()

    def _fetch(self, ymd, n):
        self.busy.add(ymd)

        def work():
            try:
                got = neis.fetch_meal(n.get("org"), n.get("code"), ymd, n.get("key") or None)
            except Exception:
                got = None

            def done():
                self.busy.discard(ymd)
                self.mem[ymd] = got
                if self.winfo_exists():
                    self.refresh()
            try:
                self.app.root.after(0, done)
            except Exception:
                pass
        threading.Thread(target=work, daemon=True).start()

    def refresh(self):
        th, a, now = self.th, self.app, datetime.now().date()
        d = self.day or now
        self.list.clear()
        ymd = d.strftime("%Y%m%d")
        self.when.config(text=f"{d.month}월 {d.day}일 {DAYS[d.weekday()]}요일" + (" 급식" if d != now else " 오늘 급식"))
        self.back.pack_forget()
        if d != now:
            self.back.pack(side="right", padx=px(6))
        n = a.cfg.get("neis") or {}

        def say(*x):
            self.notice(self.list.inner, *x).pack(anchor="w", padx=px(4), pady=px(10))
        if not (n.get("org") and n.get("code")):
            return say("학교를 먼저 골라 주세요", "학교를 고르면 급식을 매일 알아서 가져와요.",
                       "학교 고르기", lambda: a.open_settings("school"))
        if d == now:
            if a._neis_day != ymd:
                a._neis_refresh()
                return say("급식을 가져오고 있어요")
            meals = a._meal_data
        elif ymd in self.mem:
            meals = self.mem[ymd]
            if meals is None:
                return say("급식을 가져오지 못했어요", "인터넷 연결을 확인해 주세요.", "다시 가져오기",
                           lambda: (self.mem.pop(ymd, None), self.refresh()))
        else:
            if ymd not in self.busy:
                self._fetch(ymd, n)
            return say("급식을 가져오고 있어요")
        if not meals:
            return say("급식이 없는 날이에요", "방학, 휴업일이거나 아직 올라오지 않았어요.")
        for name, menu in meals:
            if len(meals) > 1:
                tk.Label(self.list.inner, text=str(name).split("@")[0].strip(), bg=th["paper"],
                         fg=th["sub"], font=font(12, True), anchor="w").pack(fill="x", padx=px(4), pady=(px(8), 0))
            for dish in str(menu).splitlines():
                dish = re.sub(r"\s*\(\s*\)|[*#]", "", dish).strip(" .")
                if dish:
                    tk.Label(self.list.inner, text=dish, bg=th["paper"], fg=th["ink"], font=font(15),
                             anchor="w", justify="left", wraplength=px(330)).pack(fill="x", padx=px(4), pady=px(3))


# ---------------------------------------------------------------------------
def parse_day(text, today=None):
    """'2027-01-07' · '20270107' · '1/7' · '0107' · '1월 7일' → date (해가 없으면 다가오는 날)."""
    today = today or date.today()
    s = str(text or "").strip()
    nums = [int(x) for x in re.findall(r"\d+", s)]
    if len(nums) == 1:
        d = re.sub(r"\D", "", s)
        nums = ([int(d[:4]), int(d[4:6]), int(d[6:])] if len(d) == 8 else
                [int(d[:2]), int(d[2:])] if len(d) == 4 else [])
    try:
        if len(nums) == 3:
            y = nums[0] + (2000 if nums[0] < 100 else 0)
            return date(y, nums[1], nums[2])
        if len(nums) == 2:
            d = date(today.year, *nums)
            return d if d >= today else date(today.year + 1, *nums)
    except ValueError:
        pass
    return None


class Ddays(Page):
    def build(self):
        th = self.th
        row = tk.Frame(self, bg=th["paper"])
        row.pack(fill="x", padx=px(12), pady=(px(12), px(6)))
        ui.button(row, "추가", self.add, th).pack(side="right", fill="y")
        self.when = ui.Field(row, "날짜", th, self.add, width=10)
        self.when.pack(side="right", padx=px(8))
        self.name = ui.Field(row, "이름 (예: 겨울방학)", th, self._name_enter)
        self.name.pack(side="left", fill="x", expand=True)
        self.when.entry.bind("<FocusIn>", lambda e: self._cal(True), add="+")
        self.when.hint.bind("<Button-1>", lambda e: self._cal(True), add="+")
        self.err = tk.Label(self, bg=th["paper"], fg=ui.CHANGED, font=font(12), anchor="w")
        self.cal = None
        self.row = row
        self.list = ui.Scroll(self, th)
        self.list.pack(fill="both", expand=True, padx=(px(12), px(10)), pady=(0, px(10)))
        self.refresh()

    def _name_enter(self):
        if parse_day(self.when.get()):
            self.add()
        else:
            self.when.entry.focus_set()

    def _cal(self, on):
        if on and self.cal is None:
            th = self.th
            self.cal = CalendarFrame(self, self._pick, th["paper"], th["ink"], th["key"], th["sub"],
                                     font_=font(12), widget_ref=self.app)
            self.cal.config(bg=th["line"], padx=1, pady=1)
            self.cal.pack(after=self.row, padx=px(12), pady=(0, px(6)), anchor="e")
        elif not on and self.cal is not None:
            self.cal.destroy()
            self.cal = None

    def _pick(self, ymd):
        self.when.set(ymd)
        self._cal(False)
        (self.name if not self.name.get() else self.when).entry.focus_set()
        self._cal(False)

    def add(self):
        name, d = self.name.get(), parse_day(self.when.get())
        self.err.pack_forget()
        if not name or not d:
            self.err.config(text="이름을 적어 주세요" if not name else "날짜는 1/7 이나 2027-01-07 처럼 적어 주세요")
            self.err.pack(after=self.row, fill="x", padx=px(16))
            return
        self.app.dday_store.add(name, d.isoformat())
        self.name.set("")
        self.when.set("")
        self._cal(False)
        self.app.root.focus_set()
        self.refresh()
        self.app.draw_tabs()

    def remove(self, it):
        if dialogs.askyesno("D-day 지우기", f"'{it.get('title', '')}'을(를) 지울까요?", parent=self.app.root):
            self.app.dday_store.remove(it["id"])
            self.refresh()
            self.app.draw_tabs()

    def refresh(self):
        th = self.th
        self.list.clear()
        rows, today = [], datetime.now().date()
        for it in self.app.dday_store.items:
            try:
                rows.append((days_until(it.get("date", ""), today), it))
            except ValueError:
                continue
        rows.sort(key=lambda r: (r[0] < 0, abs(r[0])))
        if not rows:
            self.notice(self.list.inner, "기다리는 날이 없어요",
                        "방학식, 시험 첫날, 성적 마감일을 넣으면 남은 날을 세어 드려요."
                        ).pack(anchor="w", padx=px(4), pady=px(10))
        numf = font(24, True, ui.NUM)
        wide = max([ui.measure(dday_text(n), numf) for n, _ in rows] or [0]) + px(14)
        for i, (n, it) in enumerate(rows):
            r = tk.Frame(self.list.inner, bg=th["paper"])
            r.pack(fill="x")
            past = n < 0
            c = tk.Frame(r, bg=th["paper"], width=wide, height=px(48))
            c.pack(side="left", padx=(px(4), 0))
            c.pack_propagate(False)
            tk.Label(c, text=dday_text(n), bg=th["paper"], anchor="w", font=numf,
                     fg=th["sub"] if past else (ui.CHANGED if n <= 3 else th["key"])).pack(side="left")
            ui.link(r, ui.icon("trash"), lambda it=it: self.remove(it), th, fnt=ui.icon_font(12),
                    color=th["line"]).pack(side="right")
            b = tk.Frame(r, bg=th["paper"])
            b.pack(side="left", fill="x", expand=True)
            d = date.fromisoformat(it["date"])
            yr = f"{d.year}년 " if d.year != today.year else ""
            tk.Label(b, text=it.get("title", ""), bg=th["paper"], fg=th["sub"] if past else th["ink"],
                     font=font(14, True), anchor="w", pady=0).pack(fill="x")
            tk.Label(b, text=f"{yr}{d.month}월 {d.day}일 {DAYS[d.weekday()]}요일", bg=th["paper"],
                     fg=th["sub"], font=font(12), anchor="w", pady=0).pack(fill="x")
            tk.Frame(self.list.inner, bg=th["line"], height=1).pack(fill="x")


PAGES = (("tt", "시간표", Timetable), ("memo", "메모", Memos), ("todo", "체크리스트", Todos),
         ("meal", "급식", Meal), ("dday", "D-day", Ddays))
