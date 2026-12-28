# -*- coding: utf-8 -*-
"""체크리스트 저장소 (todos.json) — 메모와 같은 안전 저장(원자적 교체 + .bak)."""
import json
import os
import time
import uuid


class TodoStore:
    """항목: {"id", "text", "done": bool} — 리스트 순서를 그대로 보존한다."""

    def __init__(self, path):
        self.path = path
        self.items = []
        for p in (path, path + ".bak"):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.items = [i for i in data.get("todos", [])
                              if isinstance(i, dict) and i.get("id") and i.get("text")]
                break
            except FileNotFoundError:
                continue
            except Exception:
                try:      # 깨진 파일은 지우지 않고 옆에 보관
                    os.replace(p, p + ".broken-" + time.strftime("%Y%m%d-%H%M%S"))
                except OSError:
                    pass

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            payload = json.dumps({"todos": self.items}, ensure_ascii=False, indent=1)
            for target in (self.path, self.path + ".bak"):
                with open(target + ".tmp", "w", encoding="utf-8") as f:
                    f.write(payload)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(target + ".tmp", target)
        except Exception:
            pass

    def get(self, tid):
        return next((i for i in self.items if i["id"] == tid), None)

    def add(self, text):
        text = " ".join(str(text).split())
        if not text:
            return None
        it = {"id": uuid.uuid4().hex[:12], "text": text, "done": False}
        self.items.append(it)
        self.save()
        return it

    def toggle(self, tid):
        it = self.get(tid)
        if it:
            it["done"] = not it.get("done")
            self.save()

    def edit(self, tid, text):
        text = " ".join(str(text).split())
        it = self.get(tid)
        if it and text:
            it["text"] = text
            self.save()

    def remove(self, tid):
        self.items = [i for i in self.items if i["id"] != tid]
        self.save()

    def clear_done(self):
        self.items = [i for i in self.items if not i.get("done")]
        self.save()

    def ordered(self):
        """할 일 먼저, 끝낸 일은 아래로."""
        return ([i for i in self.items if not i.get("done")] +
                [i for i in self.items if i.get("done")])
