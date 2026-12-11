"""CatPet 貓咪桌寵「橘子」：睡姿輪播陪伴上班，點一下嚕貓，右鍵選單餵食、逗貓、丟毽子、事件。"""
import json, math, os, random, sys, time, winsound
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QPoint, QRectF, QPropertyAnimation, QLockFile
from PySide6.QtGui import QPixmap, QPainter, QAction, QActionGroup, QCursor
from PySide6.QtWidgets import QApplication, QWidget, QMenu

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
ASSETS = BASE / "assets"
CFG_DIR = Path(os.environ.get("APPDATA", Path.home())) / "CatPet"
CFG_FILE = CFG_DIR / "config.json"
SIZES = {"小": 180, "中": 260, "大": 360, "超大置中": 640}
CENTERED = "超大置中"  # 這個尺寸固定放在螢幕正中央，不用錨點
MAX_PETS = 5  # 最多同時開幾隻
AUTO_EVENTS = {"關閉": 0, "約 5 分鐘": 5, "約 15 分鐘": 15, "約 30 分鐘": 30}  # 睡覺時自動觸發事件的平均間隔
TOY_EVENTS = ("玩魚", "玩老鼠")  # 這兩段玩具片段也算事件（「丟玩具」照樣能播）
AFTER_PLAY_EVENT, AFTER_PLAY_CHANCE = "咬人", 0.35  # 逗貓播完後有機率接著出現，不參加睡覺時的自動抽籤
INTERVALS = {"3 分鐘": 3, "5 分鐘": 5, "10 分鐘": 10, "30 分鐘": 30}
# 右鍵「餵食」「玩具」子選單：(顯示名稱, 片段名稱)，展開直接選
FEED_MENU = (("吃飯", "吃飯"), ("麵包", "餵麵包"), ("水", "喝水"), ("牛奶", "喝牛奶"), ("貓草", "餵貓草"))
TOY_MENU = (("魚", "玩魚"), ("老鼠", "玩老鼠"), ("指尖陀螺", "玩指尖陀螺"), ("毽子", "丟毽子"))
# 「指定互動」裡依分類列出的片段（再加上餵食、玩具、事件，涵蓋所有內容）
KINDS = (("pet", "嚕貓"), ("play", "逗貓"))


IMG_EXT = (".png", ".webp", ".jpg")  # 開發用 PNG；打包版轉成 WebP


def images(d):
    """資料夾裡的圖檔（依檔名排序），不分 PNG／WebP／JPG。"""
    return sorted(p for p in Path(d).iterdir() if p.suffix.lower() in IMG_EXT)


def image(p):
    """指定檔名的圖；同名換副檔名也找得到（打包版 PNG 已轉 WebP）。"""
    p = Path(p)
    return p if p.exists() else next(p.with_suffix(e) for e in IMG_EXT if p.with_suffix(e).exists())


def load_cfg():
    try:
        return json.loads(CFG_FILE.read_text(encoding="utf-8-sig"))  # 容許記事本存出來的 BOM
    except Exception:
        return {}


class Pet(QWidget):
    def __init__(self, slot=1):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.slot = slot  # 第幾隻（1–MAX_PETS），各自記位置，其他設定共用
        self.cfg = {"size": "中", "interval": "10 分鐘", "auto": "約 15 分鐘", "sound": False} | load_cfg()

        self.sleep_imgs = [QPixmap(str(p)) for p in images(ASSETS / "sleep")]
        # 互動片段：kind＝pet（嚕貓）／play（逗貓），播放時才載入畫格
        self.clips = {"摸頭坐姿": {"kind": "pet", "fps": 6, "dir": ASSETS / "anim" / "pet"}}
        for n, v in json.loads((ASSETS / "clips" / "index.json").read_text(encoding="utf-8")).items():
            self.clips[n] = v | {"dir": ASSETS / "clips" / n}
        self.clip_frames, self.clip_name, self.last_clip = [], None, None
        # 照片事件：多張照片依序播放的小劇場 [{pm, sec}, ...]
        ev_dir = ASSETS / "events"
        self.events = {n: [s | {"pm": QPixmap(str(image(ev_dir / n / s["file"])))} for s in steps]
                       for n, steps in json.loads((ev_dir / "events.json").read_text(encoding="utf-8")).items()}
        self.ev_name, self.ev_step, self.ev_t = None, 0, 0.0

        self.mode = "sleep"
        self.sleep_idx = random.randrange(len(self.sleep_imgs))
        self.frame = 0
        self.t = 0.0
        self.press_pos = None
        self.dragging = False

        # 錨點＝貓腳下中心點（螢幕座標），換圖時維持位置
        # 每一隻各自的位置存在 anchors[slot]；沒記過的話第 1 隻在右下角，之後每隻往左排開
        scr = QApplication.primaryScreen().availableGeometry()
        saved = self.cfg.get("anchors", {}).get(str(slot)) or (self.cfg.get("anchor") if slot == 1 else None)
        gap = SIZES.get(self.cfg["size"], 260) if self.cfg["size"] != CENTERED else 260  # 間距＝一隻貓的寬度
        ax, ay = saved or [scr.right() - 200 - (slot - 1) * gap, scr.bottom()]
        self.anchor = QPoint(ax, ay)

        self.last_tick = time.monotonic()
        self.tick = QTimer(self, timeout=self.on_tick); self.tick.start(33)
        self.anim = QTimer(self, timeout=self.next_frame)
        self.switch = QTimer(self, timeout=self.change_sleep)
        self.restart_switch()
        self.fade = QPropertyAnimation(self, b"windowOpacity", self)
        self.pending_idx = None
        self.fade.finished.connect(self.on_fade_done)
        self.event_timer = QTimer(self, singleShot=True, timeout=self.random_event)
        self.restart_event_timer()
        self.relayout()

    # ---------- 版面 ----------
    def current(self):
        if self.mode == "event": return self.events[self.ev_name][self.ev_step]["pm"]
        if self.mode == "clip": return self.clip_frames[self.frame]
        return self.sleep_imgs[self.sleep_idx]

    def scale(self, pm=None):
        pm = pm or self.current()
        return SIZES[self.cfg["size"]] / max(pm.width(), pm.height())

    def relayout(self):
        pm = self.current(); s = self.scale(pm)
        w, h = round(pm.width() * s), round(pm.height() * s)
        if self.cfg["size"] == CENTERED:
            c = (self.screen() or QApplication.primaryScreen()).availableGeometry().center()
            self.setGeometry(c.x() - w // 2, c.y() - h // 2, w, h)
        else:
            if not self.dragging: self.keep_on_screen(w, h)
            self.setGeometry(self.anchor.x() - w // 2, self.anchor.y() - h, w, h)
        self.update()

    def keep_on_screen(self, w, h):
        """錨點不在任何螢幕上（例如上次放在已拔掉的螢幕 2）就移回主螢幕右下角；
        超出所在螢幕的部分拉回畫面內。"""
        a = self.anchor
        scr = QApplication.screenAt(QPoint(a.x(), a.y() - 1))
        if scr is None:
            g = QApplication.primaryScreen().availableGeometry()
            self.anchor = QPoint(g.right() - 200, g.bottom()); return
        g = scr.availableGeometry()
        x = min(max(a.x(), g.left() + w // 2), g.right() - w // 2)
        y = min(max(a.y(), g.top() + h), g.bottom())
        self.anchor = QPoint(x, y)

    # ---------- 繪圖 ----------
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.SmoothPixmapTransform)
        pm = self.current(); s = self.scale(pm)
        w, h = pm.width() * s, pm.height() * s
        top = self.height() - h
        if self.mode == "sleep":  # 呼吸：以底部為基準微幅伸縮
            k = 1 + 0.012 * math.sin(self.t * 2 * math.pi / 3.5)
            p.drawPixmap(QRectF(0, self.height() - h * k, w, h * k), pm, QRectF(pm.rect()))
        elif self.mode == "event":  # 慢慢放大：從中心裁掉一點來源範圍
            step = self.events[self.ev_name][self.ev_step]
            z = 1 + 0.08 * min(1.0, self.ev_t / step["sec"])
            sw, sh = pm.width() / z, pm.height() / z
            src = QRectF((pm.width() - sw) / 2, (pm.height() - sh) / 2, sw, sh)
            p.drawPixmap(QRectF(0, top, w, h), pm, src)
        else:
            p.drawPixmap(QRectF(0, top, w, h), pm, QRectF(pm.rect()))

    def on_tick(self):
        now = time.monotonic(); dt = now - self.last_tick; self.last_tick = now  # 用實際經過時間，計時器延遲也不會變慢
        self.t += dt
        if self.mode == "event":
            self.ev_t += dt
            steps = self.events[self.ev_name]
            if self.ev_t >= steps[self.ev_step]["sec"]:
                self.ev_step += 1; self.ev_t = 0.0
                if self.ev_step >= len(steps):
                    self.back_to_sleep(); return
                self.relayout()
        if self.mode in ("sleep", "event"): self.update()

    def start_event(self, name=None):
        name = name or random.choice(list(self.events))
        self.stop_sound()
        self.fade.stop(); self.pending_idx = None; self.setWindowOpacity(1.0)
        self.anim.stop(); self.switch.stop(); self.clip_frames = []
        self.mode, self.ev_name, self.ev_step, self.ev_t = "event", name, 0, 0.0
        self.relayout()

    def event_names(self):
        """事件選單：照片事件＋影片事件（kind=event）＋玩魚、玩老鼠。"""
        return (list(self.events) + [n for n, c in self.clips.items() if c["kind"] == "event"]
                + [n for n in TOY_EVENTS if n in self.clips])

    def trigger_event(self, name=None):
        name = name or random.choice(self.auto_pool())
        if name in self.events: self.start_event(name)
        else: self.play_clip(name=name)

    def auto_pool(self):
        """睡覺時自動抽籤的範圍：所有事件，但不含逗貓後才出現的咬人。"""
        return [n for n in self.event_names() if n != AFTER_PLAY_EVENT]

    def random_event(self):
        if self.mode == "sleep": self.trigger_event()
        self.restart_event_timer()

    def restart_event_timer(self):
        avg = AUTO_EVENTS.get(self.cfg["auto"], 15)
        if avg == 0:
            self.event_timer.stop(); return
        self.event_timer.start(int(avg * random.uniform(0.6, 1.4) * 60 * 1000))

    # ---------- 狀態 ----------
    def stop_sound(self):
        winsound.PlaySound(None, 0)

    def start_anim(self, mode, fps):
        self.stop_sound()
        self.fade.stop(); self.pending_idx = None; self.setWindowOpacity(1.0)
        self.mode, self.frame = mode, 0
        self.switch.stop()
        self.anim_start, self.anim_fps = time.monotonic(), fps
        self.anim.start(round(1000 / fps)); self.relayout()

    def play_clip(self, name=None, kind=None):
        """播指定片段；只給 kind 時從該類隨機挑一段（避開上一段）。"""
        if name is None:
            pool = [n for n, c in self.clips.items() if c["kind"] == kind]
            pool = [n for n in pool if n != self.last_clip] or pool
            name = random.choice(pool)
        c = self.clips[name]
        self.clip_frames = [QPixmap(str(p)) for p in images(c["dir"])]
        self.clip_name = self.last_clip = name
        self.start_anim("clip", c["fps"])
        if self.cfg["sound"] and c.get("audio"):  # 預設靜音，右鍵「聲音」打勾才播
            winsound.PlaySound(str(c["dir"] / c["audio"]), winsound.SND_FILENAME | winsound.SND_ASYNC)

    def back_to_sleep(self):
        self.stop_sound()
        self.anim.stop(); self.mode = "sleep"; self.frame = 0
        self.clip_frames, self.clip_name = [], None
        self.restart_switch(); self.relayout()

    def next_frame(self):
        # 依實際經過時間決定畫格，計時器延遲時跳格而不是放慢
        self.frame = int((time.monotonic() - self.anim_start) * self.anim_fps)
        if self.frame >= len(self.clip_frames):
            was_play = self.clips[self.clip_name]["kind"] == "play"
            self.back_to_sleep()
            if was_play and AFTER_PLAY_EVENT in self.events and random.random() < AFTER_PLAY_CHANCE:
                self.start_event(AFTER_PLAY_EVENT)  # 逗太久被咬了
        self.update()

    def change_sleep(self, idx=None, force=False):
        if self.mode != "sleep":
            if not force: return
            self.back_to_sleep()
        choices = [i for i in range(len(self.sleep_imgs)) if i != self.sleep_idx]
        new = random.choice(choices) if idx is None else idx
        self.fade.stop(); self.pending_idx = new
        self.fade.setDuration(600); self.fade.setStartValue(self.windowOpacity()); self.fade.setEndValue(0.0)
        self.fade.start()

    def on_fade_done(self):
        """淡出結束才換圖再淡入；被 play() 中途停掉時不會觸發。"""
        if self.pending_idx is None: return
        self.sleep_idx, self.pending_idx = self.pending_idx, None
        self.relayout()
        self.fade.setStartValue(0.0); self.fade.setEndValue(1.0); self.fade.start()

    def restart_switch(self):
        self.switch.start(INTERVALS[self.cfg["interval"]] * 60 * 1000)

    # ---------- 滑鼠 ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.press_pos = e.globalPosition().toPoint(); self.press_anchor = QPoint(self.anchor); self.dragging = False

    def mouseMoveEvent(self, e):
        if self.press_pos is None or self.cfg["size"] == CENTERED: return  # 置中時不能拖
        d = e.globalPosition().toPoint() - self.press_pos
        if self.dragging or d.manhattanLength() > 5:
            self.dragging = True
            self.anchor = self.press_anchor + d; self.relayout()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or self.press_pos is None: return
        if self.dragging:
            self.save()
        elif self.mode == "sleep":
            self.play_clip(kind="pet")
        self.press_pos = None; self.dragging = False

    def contextMenuEvent(self, e):
        m = QMenu(self)
        for title, items in (("餵食", FEED_MENU), ("玩具", TOY_MENU)):  # 展開直接選，不隨機
            sub = m.addMenu(title)
            for label, clip in items:
                if clip in self.clips: sub.addAction(label, lambda c=clip: self.play_clip(name=c))
        m.addAction("嚕貓", lambda: self.play_clip(kind="pet"))      # 隨機
        m.addAction("逗貓", lambda: self.play_clip(kind="play"))     # 隨機
        # 指定互動：所有片段與事件都能直接點
        sub = m.addMenu("指定互動")
        for title, items in self.all_items():
            grp = sub.addMenu(title)
            for label, act in items: grp.addAction(label, act)
        m.addAction("換睡姿", lambda: self.change_sleep(force=True))
        m.addSeparator()
        for title, key, table in (("大小", "size", SIZES), ("自動換睡姿", "interval", INTERVALS), ("自動事件", "auto", AUTO_EVENTS)):
            sub = m.addMenu(title); g = QActionGroup(sub)
            for name in table:
                a = QAction(name, sub, checkable=True, checked=self.cfg[key] == name); g.addAction(a); sub.addAction(a)
                a.triggered.connect(lambda _=False, k=key, n=name: self.set_cfg(k, n))
        snd = QAction("聲音", m, checkable=True, checked=bool(self.cfg["sound"]))
        snd.toggled.connect(self.set_sound); m.addAction(snd)
        m.addSeparator()
        m.addAction("結束", QApplication.quit)
        m.exec(QCursor.pos())

    def all_items(self):
        """指定互動的完整清單：[(分類, [(名稱, 動作), ...]), ...]，涵蓋所有片段與事件。"""
        play = lambda n: (lambda: self.play_clip(name=n))
        groups = [(label, [(n, play(n)) for n, c in self.clips.items() if c["kind"] == kind]) for kind, label in KINDS]
        groups.append(("餵食", [(label, play(c)) for label, c in FEED_MENU if c in self.clips]))
        groups.append(("玩具", [(label, play(c)) for label, c in TOY_MENU if c in self.clips]))
        groups.append(("事件", [(n, (lambda n=n: self.trigger_event(n))) for n in self.event_names()]))
        return [(t, items) for t, items in groups if items]

    def closeEvent(self, e):
        """桌寵視窗被關（Alt+F4、系統關機）＝整個程式結束，不留在背景。"""
        self.stop_sound(); super().closeEvent(e); QApplication.quit()

    def set_sound(self, on):
        self.cfg["sound"] = bool(on)
        if not on: self.stop_sound()
        self.save("sound")

    def set_cfg(self, key, val):
        self.cfg[key] = val
        if key == "interval": self.restart_switch()
        if key == "auto": self.restart_event_timer()
        self.relayout(); self.save(key)

    def save(self, key=None):
        """寫回設定檔：先讀最新的檔案再改，只更新這一隻的位置和剛改的那項設定，
        同時開好幾隻時不會互相蓋掉。"""
        disk = load_cfg()
        if key: disk[key] = self.cfg[key]
        disk.setdefault("anchors", {})[str(self.slot)] = [self.anchor.x(), self.anchor.y()]
        if self.slot == 1: disk.pop("anchor", None)  # 舊版單一位置的欄位，第 1 隻接手後移除
        CFG_DIR.mkdir(parents=True, exist_ok=True)
        CFG_FILE.write_text(json.dumps(disk, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # 結束只走「結束」選單或桌寵 closeEvent，避免選單關閉時誤判
    CFG_DIR.mkdir(parents=True, exist_ok=True)
    # 最多同時 MAX_PETS 隻：依序搶 pet1.lock … pet5.lock，搶到第幾個就是第幾隻；都被占了就不開
    for slot in range(1, MAX_PETS + 1):
        lock = QLockFile(str(CFG_DIR / f"pet{slot}.lock"))
        if lock.tryLock(100): break
    else:
        sys.exit(0)
    pet = Pet(slot); pet.show()
    app.screenRemoved.connect(lambda _: pet.relayout())  # 螢幕被拔掉時移回還在的螢幕
    sys.exit(app.exec())
