# -*- coding: utf-8 -*-
"""SSTW 화면 공통 — 색, 글꼴, 배율, 아이콘, 작은 부품 (v3).

칠판(타이머) + 종이(아래 탭) 두 면으로만 이루어진다. 색은 THEMES 한 곳에서만 정한다.
"""
import ctypes
import sys
import tkinter as tk
import tkinter.font as tkfont

KR = "Malgun Gothic"
NUM = "Bahnschrift"          # Windows 10·11 기본 글꼴 — 표지판 숫자처럼 멀리서도 읽힌다
S = 1.0                      # 화면 배율 (125% 노트북이면 1.25)

# band = 칠판 면, paper = 아래 종이 면
THEMES = {
    "board": {"label": "칠판", "bg": "#1f5245", "fg": "#f4f7f2", "muted": "#afc9be",
              "track": "#3b7263", "accent": "#ffd95a", "on_accent": "#26301f",
              "paper": "#ffffff", "ink": "#1c2a25", "sub": "#64766e", "line": "#dbe4df",
              "field": "#eef4f0", "tint": "#e6f0ea", "key": "#1f5245", "on_key": "#ffffff"},
    "navy": {"label": "남색", "bg": "#26406b", "fg": "#f4f6fb", "muted": "#b3c1da",
             "track": "#45618f", "accent": "#ffd15c", "on_accent": "#262a38",
             "paper": "#ffffff", "ink": "#1b2536", "sub": "#647086", "line": "#dce2ec",
             "field": "#eff3f9", "tint": "#e7edf7", "key": "#26406b", "on_key": "#ffffff"},
    "ink": {"label": "어둡게", "bg": "#2c2f36", "fg": "#f1f2f4", "muted": "#a9afba",
            "track": "#4a4f5a", "accent": "#ffd95a", "on_accent": "#25272c",
            "paper": "#1e2025", "ink": "#eceef1", "sub": "#9aa1ad", "line": "#353941",
            "field": "#2a2d34", "tint": "#2a2e36", "key": "#ffd95a", "on_key": "#25272c"},
    "day": {"label": "밝게", "bg": "#eef2f0", "fg": "#1c2a25", "muted": "#5d6f67",
            "track": "#cbd7d1", "accent": "#1f6b57", "on_accent": "#ffffff",
            "paper": "#ffffff", "ink": "#1c2a25", "sub": "#64766e", "line": "#dbe4df",
            "field": "#eef2f0", "tint": "#e6f0ea", "key": "#1f6b57", "on_key": "#ffffff"},
}
OLD_NAMES = {"dark_amber": "board", "light_navy": "navy", "dark_green": "ink", "warm_light": "day"}
WARN = {"bg": "#f7c93c", "fg": "#2c2610", "muted": "#6b5710", "track": "#d8a91d", "accent": "#2c2610"}
URGENT = {"bg": "#cf3f2e", "fg": "#ffffff", "muted": "#ffd9d2", "track": "#e4705f", "accent": "#ffffff"}
CHANGED = "#d4482f"          # 바뀐 수업 표시


def theme(name):
    return THEMES.get(OLD_NAMES.get(name, name)) or THEMES["board"]


def theme_key(name):
    name = OLD_NAMES.get(name, name)
    return name if name in THEMES else "board"


def band(th, mode):
    """타이머 면의 색 — 끝나기 몇 분 전 노랑, 1분 전 빨강."""
    if mode in ("warn", "urgent"):
        return dict(th, **(WARN if mode == "warn" else URGENT))
    return th


# -- 배율 ------------------------------------------------------------------
def dpi_aware():
    """글씨가 흐리지 않게 — 배율 125·150% 화면에서 Windows 가 창을 확대해 뭉개지 않도록."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def init(root):
    global S, NUM
    if sys.platform == "win32":
        try:
            S = max(1.0, min(3.0, root.winfo_fpixels("1i") / 96.0))
        except Exception:
            S = 1.0
        try:
            if NUM not in tkfont.families(root):
                NUM = "Segoe UI"
        except Exception:
            pass
    import collapse
    collapse.set_scale(S)


def px(n):
    return int(round(n * S))


def font(size, bold=False, family=None, strike=False):
    """size = 100% 배율에서의 픽셀 높이."""
    f = (family or KR, -max(1, px(size)))
    extra = [k for k, on in (("bold", bold), ("overstrike", strike)) if on]
    return f + (" ".join(extra),) if extra else f


_fonts, _widths = {}, {}      # 글자 폭은 한 번만 잰다


def measure(text, f):
    key = (text, f)
    w = _widths.get(key)
    if w is None:
        o = _fonts.get(f)
        if o is None:
            o = _fonts[f] = tkfont.Font(font=f)
        if len(_widths) > 6000:        # 오래 켜 두어도 끝없이 늘지 않게
            _widths.clear()
        w = _widths[key] = o.measure(text)
    return w


def fit(text, f, width):
    """폭에 맞게 말줄임."""
    # 긴 글도 잴 횟수가 일정하게 — 보일 수 없는 뒷부분은 먼저 버리고, 반씩 좁혀 찾는다
    short = text[:max(8, int(width) // 2)]
    if len(short) == len(text) and measure(text, f) <= width:
        return text
    lo, hi = 0, len(short)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if measure(short[:mid] + "…", f) <= width:
            lo = mid
        else:
            hi = mid - 1
    return short[:lo].rstrip() + "…"


def clock_width(text, f):
    """시계 숫자 폭 — 숫자는 모두 가장 넓은 숫자의 폭으로 센다."""
    d = max(measure(c, f) for c in "0123456789")
    return sum(d if c.isdigit() else measure(c, f) for c in text)


def draw_clock(cv, x, y, text, f, fill):
    """자리마다 폭을 고정해 그린다 — 초가 바뀔 때 숫자가 좌우로 흔들리지 않게."""
    cv.delete("big")
    d = max(measure(c, f) for c in "0123456789")
    for i, c in enumerate(text):
        w = d if c.isdigit() else measure(c, f)
        cv.create_text(x + w / 2, y, text=c, font=f, fill=fill, tags=("big", f"big{i}"))
        x += w


def set_clock(cv, text):
    """바뀐 자리만 다시 쓴다."""
    for i, c in enumerate(text):
        if cv.itemcget(f"big{i}", "text") != c:
            cv.itemconfig(f"big{i}", text=c)


def round_corners(win):
    """Windows 11 둥근 모서리 + 그림자 (10 에서는 그냥 네모)."""
    if sys.platform != "win32":
        return
    try:
        win.update_idletasks()
        v = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(int(win.wm_frame(), 16)), 33, ctypes.byref(v), 4)
    except Exception:
        pass


# -- 아이콘 (Windows 기본 아이콘 글꼴) ---------------------------------------
_WIN = {"pin": "\ue718", "pinned": "\ue840", "full": "\ue740", "gear": "\ue713",
        "close": "\ue711", "mini": "\ue738", "reload": "\ue72c", "trash": "\ue74d",
        "cal": "\ue787", "prev": "\ue76b", "next": "\ue76c", "plus": "\ue710",
        "check": "\ue73e", "palette": "\ue790", "undo": "\ue7a7", "redo": "\ue7a6"}
_ETC = {"pin": "⚲", "pinned": "⚲", "full": "⛶", "gear": "⚙", "close": "✕", "mini": "−",
        "reload": "↻", "trash": "✕", "cal": "▦", "prev": "‹", "next": "›", "plus": "+",
        "check": "✓", "palette": "◐", "undo": "↶", "redo": "↷"}


def icon(name):
    return _WIN[name] if sys.platform == "win32" else _ETC[name]


def icon_font(size=13):
    return font(size, family="Segoe MDL2 Assets") if sys.platform == "win32" else font(size + 2)


# -- 부품 ------------------------------------------------------------------
class Tip:
    """마우스를 올리면 뜨는 한 줄 설명."""
    def __init__(self, root):
        self.root, self.win, self.job = root, None, None

    def show(self, text, x, y):
        self.hide()
        self.job = self.root.after(450, lambda: self._open(text, x, y))

    def _open(self, text, x, y):
        self.job = None
        try:
            w = self.win = tk.Toplevel(self.root)
            w.overrideredirect(True)
            w.attributes("-topmost", True)
            tk.Label(w, text=text, bg="#20262a", fg="#ffffff", font=font(12),
                     padx=px(8), pady=px(4)).pack()
            w.geometry(f"+{x}+{y}")
        except tk.TclError:
            pass

    def hide(self):
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        if self.win is not None:
            try:
                self.win.destroy()
            except tk.TclError:
                pass
            self.win = None


def link(parent, text, cmd, th, bg=None, size=12, bold=False, color=None, fnt=None):
    """글자 단추 — 올리면 진해진다."""
    base = color or th["sub"]
    lb = tk.Label(parent, text=text, bg=bg or th["paper"], fg=base, cursor="hand2",
                  font=fnt or font(size, bold), padx=px(4), pady=px(2))
    lb.bind("<Button-1>", lambda e: cmd())
    lb.bind("<Enter>", lambda e: lb.config(fg=th["ink"]))
    lb.bind("<Leave>", lambda e: lb.config(fg=base))
    return lb


def button(parent, text, cmd, th):
    lb = tk.Label(parent, text=text, bg=th["key"], fg=th["on_key"], cursor="hand2",
                  font=font(13, True), padx=px(12), pady=px(5))
    lb.bind("<Button-1>", lambda e: cmd())
    return lb


class Field(tk.Frame):
    """입력칸 — 비어 있으면 안내 글, 들어가면 테두리가 또렷해진다."""
    def __init__(self, parent, hint, th, on_enter, width=10):
        super().__init__(parent, bg=th["field"], highlightthickness=1,
                         highlightbackground=th["field"], highlightcolor=th["key"])
        self.entry = tk.Entry(self, bg=th["field"], fg=th["ink"], insertbackground=th["ink"],
                              relief="flat", bd=0, highlightthickness=0, font=font(13), width=width)
        self.entry.pack(fill="x", expand=True, padx=px(9), pady=px(7))
        self.hint = tk.Label(self, text=hint, bg=th["field"], fg=th["sub"], font=font(13),
                             cursor="xterm", bd=0, padx=0, pady=0)
        self.hint.bind("<Button-1>", lambda e: self.entry.focus_set())
        self.entry.bind("<Return>", lambda e: on_enter())
        self.entry.bind("<KP_Enter>", lambda e: on_enter())
        self.entry.bind("<FocusIn>", lambda e: self._sync(True), add="+")
        self.entry.bind("<FocusOut>", lambda e: self._sync(False), add="+")
        self._sync(False)

    def _sync(self, focused):
        self.config(highlightbackground=self["highlightcolor"] if focused else self["bg"])
        if focused or self.entry.get():
            self.hint.place_forget()
        else:
            self.hint.place(x=px(9), rely=0.5, anchor="w")

    def get(self):
        return self.entry.get().strip()

    def set(self, text):
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        self._sync(self.focus_get() is self.entry)


class Scroll(tk.Frame):
    """세로로 흐르는 목록 — 넘칠 때만 얇은 막대가 보인다."""
    def __init__(self, parent, th):
        super().__init__(parent, bg=th["paper"])
        self.th = th
        self.cv = tk.Canvas(self, bg=th["paper"], highlightthickness=0, bd=0)
        self.cv.pack(fill="both", expand=True)
        self.inner = tk.Frame(self.cv, bg=th["paper"])
        self._id = self.cv.create_window(0, 0, window=self.inner, anchor="nw")
        self.bar = tk.Frame(self, bg=th["line"], width=px(5), cursor="hand2")
        self.bar.bind("<Button-1>", self._grab)
        self.bar.bind("<B1-Motion>", self._drag)
        self.inner.bind("<Configure>", self._sync)
        self.cv.bind("<Configure>", self._resize)
        self.on_width = None
        self.drawn = None       # 캔버스에 직접 그린 목록의 전체 높이 (부품으로 채운 목록이면 None)

    def total(self):
        return self.inner.winfo_reqheight() if self.drawn is None else self.drawn

    def _resize(self, e):
        self.cv.itemconfig(self._id, width=e.width - px(8))
        if self.on_width:
            self.on_width(e.width - px(8))
        self._sync()

    def _sync(self, _e=None):
        h, total = self.cv.winfo_height(), self.total()
        self.cv.config(scrollregion=(0, 0, 1, max(h, total)))
        if total <= h or h < 2:
            self.cv.yview_moveto(0)
            self.bar.place_forget()
            return
        a, b = self.cv.yview()
        self.bar.place(relx=1.0, x=-px(5), rely=a, relheight=max(0.08, b - a))

    def _grab(self, e):
        self._y0, self._a0 = e.y_root, self.cv.yview()[0]

    def _drag(self, e):
        self.cv.yview_moveto(self._a0 + (e.y_root - self._y0) / max(1, self.cv.winfo_height()))
        self._sync()

    def wheel(self, e):
        if self.total() > self.cv.winfo_height():
            up = getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0
            self.cv.yview_scroll(-1 if up else 1, "units")
            self._sync()

    def clear(self):
        for w in self.inner.winfo_children():
            w.destroy()


def bind_deep(widget, seq, fn):
    widget.bind(seq, fn, add="+")
    for c in widget.winfo_children():
        bind_deep(c, seq, fn)


def draw_day(cv, x0, x1, y, blocks, sec, col, classes=None, k=1.0, tag="day"):
    """오늘 하루 막대 — 실제 시간 길이대로. 교시는 굵게, 조회·점심은 가늘게,
    공강은 속을 비워서 '내가 들어가는 시간'만 채워져 보인다."""
    cv.delete(tag)
    if not blocks:
        return
    a, b = blocks[0]["start"] * 60, max(q["end"] for q in blocks) * 60
    if b <= a:
        return
    X = lambda s: x0 + (x1 - x0) * (min(max(s, a), b) - a) / (b - a)
    thick, thin = px(9) * k, px(3) * k
    f, fb = font(11 * k), font(11 * k, True)
    import re
    for q in blocks:
        s, e = q["start"] * 60, q["end"] * 60
        m = re.match(r"\s*(\d+)\s*교시", str(q["name"]))
        p = int(m.group(1)) if m else None
        l, r = X(s), max(X(s) + 1, X(e))
        h = (thick if p else thin) / 2
        now = s <= sec < e
        lesson = classes.get(p) if (classes is not None and p) else None
        free = classes is not None and p and not lesson
        base = col["muted"] if (sec >= e) else col["track"]
        if free:
            cv.create_rectangle(l, y - h, r - 1, y + h - 1, outline=base, fill="", tags=tag)
        else:
            cv.create_rectangle(l, y - h, r, y + h, outline="", fill=base, tags=tag)
        if now:
            cv.create_rectangle(l, y - h, X(sec), y + h, outline="", fill=col["accent"], tags=tag)
        if p:
            t = (lesson.split()[0] if lesson else "") if classes is not None else str(p)
            if t and measure(t, fb) > (r - l) + px(8) * k:
                t = str(p)
            cv.create_text((l + r) / 2, y + thick / 2 + px(10) * k, text=t, tags=tag,
                           font=fb if now else f, fill=col["fg"] if now else col["muted"])
    if a < sec < b and not any(q["start"] * 60 <= sec < q["end"] * 60 for q in blocks):
        cv.create_rectangle(X(sec) - 1, y - thick / 2 - px(3) * k, X(sec) + 1, y + thick / 2 + px(3) * k,
                            outline="", fill=col["accent"], tags=tag)


def polish(win, th):
    """설정창 다듬기 — 기본 회색 부품을 흰 바탕·납작한 단추·한 가지 강조색으로."""
    from tkinter import ttk
    st = ttk.Style(win)
    try:
        st.theme_use("clam")
    except tk.TclError:
        pass
    key, on_key = ("#1f5245", "#ffffff") if th["key"] == THEMES["ink"]["key"] else (th["key"], th["on_key"])
    ink, line, field = "#1c2a25", "#d5ddd9", "#f3f6f4"
    st.configure("TNotebook", background="#ffffff", borderwidth=0, tabmargins=(0, 0, 0, 0),
                 bordercolor=line, lightcolor="#ffffff", darkcolor="#ffffff")
    st.configure("TNotebook.Tab", font=font(13), padding=(px(10), px(7)), background="#ffffff",
                 foreground="#64766e", borderwidth=0, bordercolor="#ffffff", lightcolor="#ffffff",
                 focuscolor="")
    st.map("TNotebook.Tab", background=[("selected", key)], foreground=[("selected", on_key)],
           lightcolor=[("selected", key)], bordercolor=[("selected", key)],
           padding=[("selected", (px(10), px(7)))], expand=[("selected", (0, 0, 0, 0))])
    st.configure("TFrame", background="#ffffff")
    st.configure("TCombobox", fieldbackground=field, background=field, bordercolor=line,
                 lightcolor=field, darkcolor=field, arrowcolor=ink, padding=px(3))
    st.map("TCombobox", fieldbackground=[("readonly", field), ("disabled", "#ffffff")])

    def walk(w):
        for c in w.winfo_children():
            k = c.winfo_class()
            try:
                if k in ("Frame", "Label", "Scale", "Checkbutton", "Radiobutton", "Canvas"):
                    if str(c.cget("bg")) in ("#d9d9d9", "SystemButtonFace", "#f0f0f0"):
                        c.config(bg="#ffffff")
                    if k in ("Checkbutton", "Radiobutton"):
                        c.config(activebackground="#ffffff", highlightthickness=0, selectcolor="#ffffff")
                    if k == "Scale":
                        c.config(highlightthickness=0, troughcolor=field, bd=0, sliderrelief="flat",
                                 showvalue=0, background=key, activebackground=key,
                                 width=px(12), sliderlength=px(22))
                elif k == "Button":
                    if str(c.cget("bg")) not in (key, th["accent"]):
                        warn = str(c.cget("fg")) == "#b23a48"
                        c.config(bg="#fbeae8" if warn else "#e9f0ec", fg="#b23a48" if warn else ink)
                    else:
                        c.config(bg=key, fg=on_key, activebackground=key, activeforeground=on_key)
                    c.config(relief="flat", bd=0, padx=px(10), pady=px(4), cursor="hand2", highlightthickness=0)
                elif k in ("Entry", "Spinbox"):
                    c.config(relief="flat", bd=px(3), bg=field, fg=ink, highlightthickness=1,
                             highlightbackground=line, highlightcolor=key)
                    if k == "Spinbox":
                        c.config(buttonbackground=field, bd=1)
            except tk.TclError:
                pass
            walk(c)
    walk(win)
