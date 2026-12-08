"""拖曳測試：模擬左鍵按住、移動、放開，檢查視窗有沒有跟著移動。"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from PySide6.QtCore import QPoint, Qt, QPointF, QEvent
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication
import catpet

app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)
pet = catpet.Pet(); pet.save = lambda: None  # 不寫進實際設定檔
pet.cfg["size"] = "中"; pet.show(); pet.relayout()


def send(kind, local, buttons):
    g = pet.mapToGlobal(local)
    ev = QMouseEvent(kind, QPointF(local), QPointF(g), Qt.LeftButton if kind != QEvent.MouseMove else Qt.NoButton,
                     buttons, Qt.NoModifier)
    QApplication.sendEvent(pet, ev)


def run():
    start = pet.geometry().topLeft()
    mid = QPoint(pet.width() // 2, pet.height() // 2)
    send(QEvent.MouseButtonPress, mid, Qt.LeftButton)
    for k in range(1, 11):  # 往左上拖 300, 200
        send(QEvent.MouseMove, mid + QPoint(-30 * k, -20 * k) - (pet.geometry().topLeft() - start), Qt.LeftButton)
    send(QEvent.MouseButtonRelease, mid + QPoint(-300, -200) - (pet.geometry().topLeft() - start), Qt.NoButton)
    end = pet.geometry().topLeft()
    print("開始", start.toTuple(), "結束", end.toTuple(), "位移", (end - start).toTuple(), "模式", pet.mode)
    app.quit()


catpet.QTimer.singleShot(300, run)
app.exec()
