"""煙霧測試：建立桌寵，各狀態截圖到 work/smoke_*.png 後結束。"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from PySide6.QtWidgets import QApplication
import catpet

app = QApplication(sys.argv)
pet = catpet.Pet(); pet.show()
shots = []

def snap(name):
    pet.grab().save(str(ROOT / "work" / f"smoke_{name}.png")); shots.append(name)

def step(i):
    if i == 0: snap("sleep")
    elif i == 1: pet.play_clip(name="摸頭坐姿"); pet.frame = 30; pet.relayout()
    elif i == 2: snap("pet")
    elif i == 3: pet.back_to_sleep(); pet.play_clip(name="喝水"); pet.frame = 10; pet.relayout()
    elif i == 4: snap("drink")
    else:
        print("ok", shots, "sleep imgs", len(pet.sleep_imgs), "clips", len(pet.clips)); app.quit(); return
    catpet.QTimer.singleShot(400, lambda: step(i + 1))

catpet.QTimer.singleShot(400, lambda: step(0))
app.exec()
