"""多隻同時開的設定測試：各自記位置、共用設定，互相存檔不會蓋掉。
用暫時的 APPDATA，不動實際設定檔。"""
import os, sys, tempfile
from pathlib import Path
tmp = tempfile.mkdtemp(); os.environ["APPDATA"] = tmp
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication
import catpet

app = QApplication(sys.argv)
fails = []
def expect(cond, msg):
    print(("OK  " if cond else "FAIL"), msg, flush=True)
    if not cond: fails.append(msg)

p1, p2 = catpet.Pet(1), catpet.Pet(2)
expect(p1.anchor != p2.anchor, f"第 1、2 隻預設位置不同 {p1.anchor.toTuple()} {p2.anchor.toTuple()}")
p1.set_cfg("size", "小")                                  # 第 1 隻改共用設定
p2.anchor = QPoint(500, 600); p2.save()                   # 第 2 隻被拖到別處（記憶體裡的 size 還是舊的）
cfg = catpet.load_cfg()
expect(cfg.get("size") == "小", f"第 2 隻存檔沒有蓋掉第 1 隻改的大小 size={cfg.get('size')}")
expect(cfg["anchors"].get("1") == list(p1.anchor.toTuple()) and cfg["anchors"].get("2") == [500, 600],
       f"兩隻位置各自保存 {cfg['anchors']}")
p3 = catpet.Pet(2)
expect(p3.anchor.toTuple() == (500, 600) and p3.cfg["size"] == "小", "重新開第 2 隻：回到它的位置、用最新的共用設定")
# 舊版設定檔只有單一 anchor：第 1 隻沿用
catpet.CFG_FILE.write_text('{"size": "中", "anchor": [700, 800]}', encoding="utf-8")
p4 = catpet.Pet(1)
expect(p4.anchor.toTuple() == (700, 800), f"舊版設定的位置給第 1 隻沿用 {p4.anchor.toTuple()}")
print("全部通過" if not fails else f"{len(fails)} 項失敗")
