# -*- coding: utf-8 -*-
"""D-Day 위젯 — 방학/개학 등 남은 날짜 카운트다운 관리 (교사용).

- DDayStore: ddays.json 원자적 저장(tmp+rename) + .bak 백업 + 손상 시 복구
  (memo.py 의 NotesStore 와 동일한 안전 패턴)
- CalendarFrame: 날짜 고르는 달력 (화면은 panels.Ddays 탭)
- days_until(date_str, now=None): 순수 함수 — 남은 일수 (오늘=0, 지나면 음수)
- 전력 절약: 주기적 after() 타이머 절대 없음 — 날짜는 표시 시점에만 계산
"""
import json
import os
import re
import tkinter as tk
import uuid
from datetime import date, datetime
from ui import font, px

DATA_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                        "SSTW")
DATA_PATH = os.path.join(DATA_DIR, "ddays.json")

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ---------------------------------------------------------------------------
# 날짜 계산 (순수 함수)
# ---------------------------------------------------------------------------

def days_until(date_str, now=None):
    """"YYYY-MM-DD" 날짜까지 남은 일수를 int 로 반환한다.

    - 오늘이면 0, 지나면 음수
    - now 에 date 또는 datetime 을 주면 그 날짜 기준 (테스트 용이)
    - 잘못된 형식/존재하지 않는 날짜(예: 2023-02-29)는 ValueError
    """
    if not isinstance(date_str, str) or not _DATE_RE.match(date_str):
        raise ValueError(f"날짜는 YYYY-MM-DD 형식이어야 합니다: {date_str!r}")
    y, m, d = map(int, date_str.split("-"))
    target = date(y, m, d)            # 2023-02-29 등 → ValueError
    if now is None:
        today = date.today()
    elif isinstance(now, datetime):
        today = now.date()
    elif isinstance(now, date):
        today = now
    else:
        raise ValueError(f"now 는 date/datetime 이어야 합니다: {now!r}")
    return (target - today).days


def dday_text(days):
    """남은 일수를 표시 문자열로: 42→'D-42', 0→'D-Day', -3→'D+3'."""
    if days is None:
        return "—"
    if days > 0:
        return f"D-{days}"
    if days == 0:
        return "D-Day"
    return f"D+{-days}"


# ---------------------------------------------------------------------------
# D-Day 저장소 (ddays.json)
# ---------------------------------------------------------------------------

class DDayStore:
    """항목: {"id": str, "title": str, "date": "YYYY-MM-DD", "color": str?}
    리스트 순서를 그대로 보존한다."""

    def __init__(self, path=None):
        self.path = path or DATA_PATH
        self.items = []
        self._load()

    def _load(self):
        data = None
        for path in (self.path, self.path + ".bak"):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                break
            except FileNotFoundError:
                continue
            except Exception:
                # [v2.12] 깨진 파일은 보관 (다음 저장이 덮어써 D-Day 가 사라지는 일 방지)
                try:
                    import shutil
                    import time as _t
                    shutil.copy2(path, path + ".broken-" + _t.strftime("%Y%m%d-%H%M%S"))
                except Exception:
                    pass
                continue
        self.items = [it for it in (data or {}).get("ddays", [])
                      if isinstance(it, dict) and it.get("id")]
        # 불러오기에 성공하면 백업본을 남겨 둔다 (파일 손상에 대비)
        if data is not None:
            try:
                os.makedirs(os.path.dirname(self.path), exist_ok=True)
                with open(self.path + ".bak", "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
            except Exception:
                pass

    def save(self):
        """원자적 저장 — 저장 도중 전원이 나가도 파일이 깨지지 않는다.
        같은 내용을 .bak 에도 남겨 둬서 파일이 깨져도 복구할 수 있다."""
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            payload = json.dumps({"ddays": self.items},
                                 ensure_ascii=False, indent=2)
            for target in (self.path, self.path + ".bak"):
                tmp = target + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write(payload)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, target)
        except Exception:
            pass

    def add(self, title, date_str, color=None):
        item = {"id": uuid.uuid4().hex[:12], "title": title, "date": date_str}
        if color:
            item["color"] = color
        self.items.append(item)       # 순서 보존: 뒤에 추가
        self.save()
        return item

    def get(self, item_id):
        return next((it for it in self.items if it.get("id") == item_id), None)

    def remove(self, item_id):
        self.items = [it for it in self.items if it.get("id") != item_id]
        self.save()


class CalendarFrame(tk.Frame):
    """한 달 달력 — 날짜 클릭 선택, 공휴일/휴업일 빨강, 년·월 클릭 변경.

    공휴일은 학교 정보가 설정돼 있으면 NEIS 학교일정에서 읽어온다
    (월 단위 조회 — 전력 절약). 바깥에 테두리를 두른다.
    """

    def __init__(self, master, on_pick, bg, fg, accent, mute, font_=None,
                 widget_ref=None):
        super().__init__(master, bg=mute, padx=2, pady=2)   # 테두리(2px)
        self._widget_ref = widget_ref   # [v2.12] 첫 달 휴업일도 표시되도록 그리기 전에 연결
        self.on_pick = on_pick
        self.bg, self.fg, self.accent, self.mute = bg, fg, accent, mute
        self.font = font_ or font(12)
        today = date.today()
        self.year, self.month = today.year, today.month
        self.holidays = {}
        inner = tk.Frame(self, bg=bg)
        inner.pack(fill="x")
        top = tk.Frame(inner, bg=bg)
        top.pack(fill="x", pady=(4, 0))
        b1 = tk.Label(top, text="‹", bg=bg, fg=fg, font=font(13, True),
                      cursor="hand2", padx=6)
        b1.pack(side="left")
        b1.bind("<Button-1>", lambda e: self._shift(-1))
        b2 = tk.Label(top, text="›", bg=bg, fg=fg, font=font(13, True),
                      cursor="hand2", padx=6)
        b2.pack(side="right")
        b2.bind("<Button-1>", lambda e: self._shift(1))
        # 년 / 월 — 클릭하면 바로 변경
        mid = tk.Frame(top, bg=bg)
        mid.pack(side="left", expand=True)
        self.year_lbl = tk.Label(mid, text="", bg=bg, fg=fg, cursor="hand2",
                                 font=font(13, True))
        self.year_lbl.pack(side="left")
        self.month_lbl = tk.Label(mid, text="", bg=bg, fg=self.accent, cursor="hand2",
                                  font=font(13, True))
        self.month_lbl.pack(side="left")
        self.year_lbl.bind("<Button-1>", lambda e: self._edit_ym("y"))
        self.month_lbl.bind("<Button-1>", lambda e: self._edit_ym("m"))
        self.gridf = tk.Frame(inner, bg=bg)
        self.gridf.pack(padx=4, pady=4)
        self._rebuild()

    def _edit_ym(self, which):
        """년(또는 월) 클릭 → 작은 팝업에서 숫자를 바꾼다."""
        pop = tk.Toplevel(self)
        pop.overrideredirect(True)
        pop.configure(bg=self.accent, padx=2, pady=2)
        f = tk.Frame(pop, bg=self.bg)
        f.pack(padx=8, pady=6)
        tk.Label(f, text="년" if which == "y" else "월", bg=self.bg, fg=self.fg,
                 font=font(12)).pack(side="left")
        v = tk.StringVar(value=str(self.year if which == "y" else self.month))
        sp = tk.Spinbox(f, from_=(1900 if which == "y" else 1),
                        to=(2100 if which == "y" else 12),
                        textvariable=v, width=6, font=font(13))
        sp.pack(side="left", padx=4)

        def ok(_e=None):
            try:
                val = int(sp.get())
            except ValueError:
                val = None
            if val is not None:
                if which == "y":
                    self.year = max(1900, min(2100, val))
                else:
                    self.month = max(1, min(12, val))
            pop.destroy()
            self._rebuild()
        tk.Button(f, text="확인", command=ok, font=font(12),
                  bg=self.accent, fg="white", bd=0, padx=8).pack(side="left")
        sp.bind("<Return>", ok)
        try:
            pop.geometry(f"+{self.winfo_rootx() + 60}+{self.winfo_rooty() + 24}")
            sp.focus_force()
            sp.select_range(0, tk.END)
        except Exception:
            pass

    def _shift(self, delta):
        m = self.month + delta
        y = self.year
        if m < 1:
            y, m = y - 1, 12
        elif m > 12:
            y, m = y + 1, 1
        self.year, self.month = y, m
        self._rebuild()

    _HOL_CACHE = {}     # (org, code, yyyymm) → {ymd: 일정명} — 실행 중에만 기억

    def _load_holidays(self):
        """[v2.12] 학사일정은 백그라운드에서 — 예전엔 달을 넘길 때마다 화면 스레드에서
        NEIS 를 기다려 학교망에서 달력이 수십 초씩 멈췄다. 받기 전엔 일요일만 빨강."""
        try:
            widget = getattr(self, "_widget_ref", None)
            n = dict((widget.cfg.get("neis") or {}) if widget is not None else {})
        except Exception:
            n = {}
        yyyymm = f"{self.year:04d}{self.month:02d}"
        if not (n.get("org") and n.get("code")):
            self.holidays = {}
            return
        key = (n.get("org"), n.get("code"), yyyymm)
        if key in self._HOL_CACHE:
            self.holidays = self._HOL_CACHE[key]
            return
        self.holidays = {}
        if getattr(self, "_hol_busy", None) == key:
            return
        self._hol_busy = key

        def _work():
            try:
                import neis
                got = neis.holidays_month(n, yyyymm)
            except Exception:
                got = {}

            def _done():
                self._hol_busy = None
                self._HOL_CACHE[key] = got
                try:
                    if self.winfo_exists() and f"{self.year:04d}{self.month:02d}" == yyyymm and got:
                        self.holidays = got
                        self._draw_grid()
                except Exception:
                    pass
            try:
                self.after(0, _done)
            except Exception:
                pass
        import threading
        threading.Thread(target=_work, daemon=True).start()

    def _rebuild(self):
        self.year_lbl.config(text=f"{self.year}년")
        self.month_lbl.config(text=f" {self.month}월")
        self._load_holidays()
        self._draw_grid()

    def _draw_grid(self):
        for c in self.gridf.winfo_children():
            c.destroy()
        for d, lbl in enumerate(("일", "월", "화", "수", "목", "금", "토")):
            tk.Label(self.gridf, text=lbl, bg=self.bg, fg=self.mute,
                     font=font(11), width=4).grid(row=0, column=d)
        import calendar as _cal
        cal = _cal.Calendar(firstweekday=6)     # 일요일 시작
        for r, week in enumerate(cal.monthdayscalendar(self.year, self.month), start=1):
            for ccol, day in enumerate(week):
                if not day:
                    tk.Label(self.gridf, text="", bg=self.bg, width=4).grid(row=r, column=ccol)
                    continue
                ymd = f"{self.year:04d}{self.month:02d}{day:02d}"
                dow = ccol                          # 0=일
                ev = self.holidays.get(ymd, "")
                hol = (dow == 0 or "휴업" in ev or "공휴" in ev or "명절" in ev
                       or "설날" in ev or "추석" in ev or "성탄" in ev)
                col = ("#d93025" if hol else self.fg)
                txt = str(day) + ("·" if ev else "")
                cell = tk.Label(self.gridf, text=txt, bg=self.bg, fg=col,
                                font=self.font, width=4, cursor="hand2")
                if ymd == date.today().strftime("%Y%m%d"):
                    cell.config(bg=self.accent, fg=self.bg)
                cell.grid(row=r, column=ccol, pady=1)
                cell.bind("<Button-1>", lambda e, y=self.year, m=self.month, dd=day:
                          self.on_pick(f"{y:04d}-{m:02d}-{dd:02d}"))
