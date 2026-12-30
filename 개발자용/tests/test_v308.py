# SSTW v3.0.8 — 메모 체크박스를 줄마다 (OneNote·Apple 메모식)
# 실행: xvfb-run -a python3 개발자용/tests/test_v308.py
import os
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

mgr = memo.NoteManager(root, os.path.join(tempfile.mkdtemp(), "notes.json"))
w = mgr.new_note()
w.geometry("380x320+0+0")
root.update()
t = w.text
T = lambda: t.get("1.0", "end-1c")


def put(txt, at="end"):
    t.mark_set("insert", t.index(at if at != "end" else "end-1c"))
    t.insert("insert", txt)


check("아래 버튼은 켜기/끄기가 아니라 '☐ 체크' 버튼", isinstance(w.chk_btn, tk.Label)
      and w.chk_btn.cget("text") == "☐ 체크")
# 지금 줄에 붙이기 / 떼기
t.insert("1.0", "제목 줄\n할 일 하나")
t.mark_set("insert", "2.3")
w._toggle_lines()
check("커서 줄에만 박스", T() == "제목 줄\n☐ 할 일 하나", T())
w._toggle_lines()
check("다시 누르면 떼기", T() == "제목 줄\n할 일 하나", T())
# 여러 줄 드래그
t.delete("1.0", "end")
t.insert("1.0", "제목\n가\n\n나\n다")
t.tag_add("sel", "2.0", "5.1")
w._toggle_lines()
check("드래그한 줄들에 붙이고 빈 줄은 건너뜀", T() == "제목\n☐ 가\n\n☐ 나\n☐ 다", T())
w._toggle_lines()
check("모두 박스면 한 번에 떼기", T() == "제목\n가\n\n나\n다", T())
t.tag_remove("sel", "1.0", "end")
# Ctrl+1
t.mark_set("insert", "1.1")
w.text.focus_force(); root.update()
t.event_generate("<Control-Key-1>", when="now")
check("Ctrl+1 = 지금 줄 박스", T().startswith("☐ 제목"), T()[:6])

# Enter
t.delete("1.0", "end")
t.insert("1.0", "☐ 우유 사기")
w._sync_check_styles()
t.mark_set("insert", "1.end")
r = w._on_text_return()
check("박스 줄 끝에서 Enter → 다음 줄도 박스", T() == "☐ 우유 사기\n☐ " and r == "break", repr(T()))
put("빵")
w._on_text_return()
r = w._on_text_return()
check("빈 박스 줄에서 Enter → 박스 없어지고 일반 줄", T() == "☐ 우유 사기\n☐ 빵\n" and r == "break",
      repr(T()))
put("일반 글")
r = w._on_text_return()
check("일반 줄 Enter 는 평소대로", r is None)
# 한글 조합 중 Enter
t.delete("1.0", "end")
t.insert("1.0", "☐ 제출")
w._sync_check_styles()
t.mark_set("insert", "1.end")
t.insert("insert", "함", "ime_comp")
r = w._on_text_return()
check("조합 중 Enter 는 확정 뒤 처리", r == "break" and T() == "☐ 제출함")
t.tag_remove("ime_comp", "1.0", "end")           # 조합 확정
root.after(80, root.quit); root.mainloop()
check("한글 치던 중 Enter 도 다음 박스 생김", T() == "☐ 제출함\n☐ ", repr(T()))

# Shift+Enter 이어 쓰기
t.delete("1.0", "end")
t.insert("1.0", "☐ 긴 할 일 첫 부분")
w._sync_check_styles()
t.mark_set("insert", "1.end")
r = w._on_text_shift_return()
put("둘째 줄 이어서")
root.update()
check("Shift+Enter → 박스 없이 같은 할 일", r == "break" and t.get("2.0", "2.end") == "\u200b둘째 줄 이어서"
      and not w._is_box_line(2))
x1 = t.dlineinfo("1.2")[0] if False else t.bbox("1.2")[0]
x2 = t.bbox("2.1")[0]
check("이어 쓴 줄은 박스 뒤 글자 위치에서 시작", abs(x1 - x2) <= 2, (x1, x2))
w._on_text_return()
check("이어 쓴 줄에서 Enter → 새 할 일", t.get("3.0", "3.end") == "☐ ")
t.delete("3.0 -1c", "end")
w._toggle_line_check(1)
check("체크하면 이어 쓴 줄도 취소선", "done" in t.tag_names("2.3"))
check("복사할 땐 보이지 않는 표시 글자 빠짐", "\u200b" not in w._strip_boxes(T()))
# ⌫
t.mark_set("insert", "2.1")
w._on_text_backspace()
check("이어 쓴 줄 맨 앞 ⌫ → 윗줄과 합치기", T() == "☑ 긴 할 일 첫 부분둘째 줄 이어서", repr(T()))
t.mark_set("insert", "1.2")
w._on_text_backspace()
check("박스 바로 뒤 ⌫ → 박스만 떼기", T() == "긴 할 일 첫 부분둘째 줄 이어서", repr(T()))
w._undo()
check("박스 떼기 되돌리기", T().startswith("☑ "), T()[:3])

# 모두 풀기
t.delete("1.0", "end")
t.insert("1.0", "☑ 가\n메모\n☑ 나\n☐ 다")
w._sync_check_styles()
root.update()
check("체크한 줄 있으면 '모두 풀기' 보임", w.unchk_btn.winfo_ismapped())
w._uncheck_all()
root.update()
check("모두 풀기 → 전부 ☐", T() == "☐ 가\n메모\n☐ 나\n☐ 다", repr(T()))
check("체크 없으면 '모두 풀기' 숨김", not w.unchk_btn.winfo_ismapped())
w._undo()
check("모두 풀기도 되돌리기", T().startswith("☑ 가"))
# 박스 클릭 (예전처럼 체크 모드 없이도)
bb = t.bbox("4.0")
w._on_text_click(type("E", (), {"x": bb[0] + 2, "y": bb[1] + 2})())
check("박스 클릭 → 체크", T().endswith("☑ 다"), T()[-4:])
# 예전 메모 (check=True) 그대로
note = {"id": "old1", "text": "☐ 예전\n☑ 했음", "check": True}
mgr.store.notes.append(note)
mgr.show("old1")
root.update()
w2 = [x for x in mgr.windows if x.note["id"] == "old1"][0]
check("기존 메모 박스 그대로", w2.text.get("1.0", "end-1c") == "☐ 예전\n☑ 했음")
w2.text.mark_set("insert", "1.end")
w2._on_text_return()
check("기존 메모에서도 Enter 로 이어 가기", w2.text.get("1.0", "end-1c") == "☐ 예전\n☐ \n☑ 했음",
      repr(w2.text.get("1.0", "end-1c")))

ok = sum(RESULTS)
print(f"\n{ok}/{len(RESULTS)} 통과")
sys.exit(0 if ok == len(RESULTS) else 1)
