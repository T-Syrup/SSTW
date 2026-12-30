# SSTW v3.0.3 — 메모 체크박스 줄 내어쓰기 (둘째 줄이 박스 밑이 아니라 글자 시작에 맞춰)
# 실행: xvfb-run -a python3 개발자용/tests/test_v303.py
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

LONG = " 지도 선생님 섭외 (1학년 비담임 위주) (김봉선, 류진영, 조계향, 김유완, 이현주, 이정민, 등등)"
mgr = memo.NoteManager(root, os.path.join(tempfile.mkdtemp(), "notes.json"))
w = mgr.new_note()
t = w.text
w.geometry("420x300+0+0")
root.update()


def second_x(line):
    nxt = t.index(f"{line}.0 +1 display lines")
    if int(nxt.split(".")[0]) != line:
        return None
    return t.dlineinfo(nxt)[0] - t.dlineinfo(f"{line}.0")[0]


ind = w._chk_indent()
# 1) 서식 있는 체크박스 줄에 한 글자씩 이어 치기 (사용자 실측 버그 재현)
t.insert("1.0", "☐ 교통 안전")
t.tag_add("f_n11", "1.2", "1.end")
w._sync_check_styles()
for ch in LONG:
    t.insert("1.end", ch)
root.update()
check("이어 친 글자로 줄이 넘어가도 둘째 줄 = 글자 시작 위치", second_x(1) == ind, (second_x(1), ind))
check("새 글자도 내어쓰기 태그를 가짐", "chkline" in t.tag_names("1.end-2c"))
check("새 글자는 앞 글자 서식도 이어받음", "f_n11" in t.tag_names("1.end-2c"))
check("새 글자에 박스 글꼴은 안 붙음", "chkbox" not in t.tag_names("1.end-2c"))
# 2) 줄 가운데에 끼워 넣기
t.insert("1.5", "꼭 ")
root.update()
check("가운데 끼워 넣어도 유지", second_x(1) == ind and "chkline" in t.tag_names("1.6"))
# 3) 서식 없는 줄
t.insert("end", "\n☐ 보통")
w._sync_check_styles()
for ch in LONG:
    t.insert("end-1c", ch)
root.update()
check("서식 없는 줄도 둘째 줄 내어쓰기", second_x(2) == ind, second_x(2))
# 4) 체크박스 아닌 줄은 내어쓰기 없음
t.insert("end", "\n그냥 글" + LONG)
w._sync_check_styles()
root.update()
check("일반 줄은 맨 왼쪽부터", second_x(3) == 0, second_x(3))
# 5) 입력이 멈추면 다시 맞춤 (어떤 경로로 태그가 빠져도)
t.tag_remove("chkline", "1.0", "end")
w._scan_links()
root.update()
check("잠시 뒤 자동 복구", second_x(1) == ind and second_x(2) == ind)
# 6) 다시 열어도 그대로
w.save_now()
mgr2 = memo.NoteManager(root, mgr.store.path)
mgr2.show(w.note["id"])
root.update()
w2 = [x for x in mgr2.windows if x.note["id"] == w.note["id"]]
check("저장 후 다시 열어도 내어쓰기", w2 and "chkline" in w2[0].text.tag_names("1.10"),
      [x.note["id"] for x in mgr2.windows])

ok = sum(RESULTS)
print(f"\n{ok}/{len(RESULTS)} 통과")
sys.exit(0 if ok == len(RESULTS) else 1)
