# SSTW v3.0.2 — 메모 속 인터넷 주소를 눌러 바로 열기
# 실행: xvfb-run -a python3 개발자용/tests/test_v302.py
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

F = lambda s: [s[a:b] for a, b in memo.find_links(s)]
check("https 주소", F("자료 https://naver.com/a?b=1 참고") == ["https://naver.com/a?b=1"])
check("www 주소", F("www.neis.go.kr 접속") == ["www.neis.go.kr"])
check("끝 마침표·괄호 제외", F("(https://a.com/x).") == ["https://a.com/x"], F("(https://a.com/x)."))
check("짝 맞는 괄호는 유지", F("https://ko.wikipedia.org/wiki/A_(B)") ==
      ["https://ko.wikipedia.org/wiki/A_(B)"])
check("한글 뒤 붙은 주소 여러 개", F("링크:http://x.kr, 그리고 https://y.kr") == ["http://x.kr", "https://y.kr"])
check("주소 아님", F("메일 a@b.com, 1.5배, http://") == [])

opened = []
memo.os.startfile = lambda u: opened.append(u)
check("www → https:// 붙여 열기", memo.open_url("www.a.kr") and opened[-1] == "https://www.a.kr")
check("웹 주소 아닌 건 안 엶", memo.open_url("file:///c:/x") is False)

mgr = memo.NoteManager(root, os.path.join(tempfile.mkdtemp(), "notes.json"))
nw = mgr.new_note()
t = nw.text
nw.geometry("400x300+50+50")
t.insert("1.0", "회의 자료 https://example.com/doc 확인")
nw._scan_links()
root.update()
r = t.tag_ranges("link")
check("메모에서 주소에 링크 표시", r and t.get(r[0], r[1]) == "https://example.com/doc",
      [str(x) for x in r])
check("파란 밑줄", str(t.tag_cget("link", "underline")) in ("1", "True") and
      t.tag_cget("link", "foreground") == memo.LINK_COLOR)
check("일반 글자는 링크 아님", "link" not in t.tag_names("1.0"))
# 누르기 → 열기
bb = t.bbox("1.10")
nw._link_down(type("E", (), {"x": bb[0] + 2, "y": bb[1] + 2})())
res = nw._link_up(type("E", (), {"x": bb[0] + 2, "y": bb[1] + 2})())
check("주소 누르면 브라우저로 열림", opened[-1] == "https://example.com/doc" and res == "break", opened)
n = len(opened)
nw._link_down(type("E", (), {"x": bb[0] + 2, "y": bb[1] + 2})())
t.tag_add("sel", "1.8", "1.14")
nw._link_up(type("E", (), {"x": bb[0] + 2, "y": bb[1] + 2})())
check("끌어서 선택할 땐 안 열림", len(opened) == n)
t.tag_remove("sel", "1.0", "end")
# 고치면 다시 찾기
t.delete("1.0", "end")
t.insert("1.0", "그냥 글")
nw._scan_links()
check("주소를 지우면 링크도 사라짐", not t.tag_ranges("link"))
t.insert("end", " www.go.kr")
nw._on_modified()
root.update()
root.after(200, root.quit)
root.mainloop()
r = t.tag_ranges("link")
check("입력하면 잠시 뒤 자동으로 링크", r and t.get(r[0], r[1]) == "www.go.kr", [str(x) for x in r])
check("링크는 저장 서식에 안 섞임", all(x[2] != "link" for x in nw._collect_spans()))

ok = sum(RESULTS)
print(f"\n{ok}/{len(RESULTS)} 통과")
sys.exit(0 if ok == len(RESULTS) else 1)
