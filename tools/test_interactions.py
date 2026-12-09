"""互動測試：每段片段都能播、餵食播完回到睡覺、吃飯中加碗、動畫中切換。"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from PySide6.QtWidgets import QApplication
import catpet

app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)
pet = catpet.Pet(); pet.show()
fails = []
def expect(cond, msg):
    print(("OK  " if cond else "FAIL"), msg, flush=True)
    if not cond: fails.append(msg)

steps = []
for name, c in pet.clips.items():  # 每段片段載得到畫格、會開始播
    steps += [(0, lambda n=name: pet.play_clip(name=n)),
              (300, lambda n=name: expect(pet.mode == "clip" and pet.clip_name == n and len(pet.clip_frames) > 20 and pet.frame > 0,
                                          f"片段 {n}：{len(pet.clip_frames)} 格，播到第 {pet.frame} 格"))]
def auto_set(v):
    pet.cfg["auto"] = v; pet.restart_event_timer()
def check_all_items():
    """指定互動要涵蓋所有片段與事件，各出現一次（片段用餵食／玩具顯示名稱時對回片段名）。"""
    names = []
    label_to_clip = dict(catpet.FEED_MENU + catpet.TOY_MENU)
    for title, items in pet.all_items():
        for label, _ in items:
            names.append(label_to_clip.get(label, label) if title in ("餵食", "玩具") else label)
    want = set(pet.clips) | set(pet.events)
    dups = sorted({n for n in names if names.count(n) > 1})
    expect(set(names) == want and dups == sorted(catpet.TOY_EVENTS),
           f"指定互動涵蓋全部 {len(want)} 項（片段 {len(pet.clips)}＋照片事件 {len(pet.events)}），"
           f"重複只有玩具兼事件的 {dups}，分類 {[t for t, _ in pet.all_items()]}")


import winsound
played = []
_orig_play = winsound.PlaySound
def spy(sound, flags):  # 記錄播放呼叫，測試時不真的出聲
    played.append(sound)
catpet.winsound.PlaySound = spy
def last_wav(): return [p for p in played if p]
steps += [
    (0,     lambda: expect(pet.cfg["sound"] is False or "sound" in catpet.load_cfg(), f"聲音預設 {pet.cfg['sound']}")),
    (0,     lambda: (played.clear(), pet.cfg.__setitem__("sound", False), pet.play_clip(name="窗外野貓"))),
    (100,   lambda: expect(not last_wav(), f"靜音時不播聲音 {last_wav()}")),
    (0,     lambda: (played.clear(), pet.cfg.__setitem__("sound", True), pet.play_clip(name="窗外野貓"))),
    (100,   lambda: expect(len(last_wav()) == 1 and last_wav()[0].endswith("audio.wav"), f"開聲音後播 {last_wav()}")),
    (0,     lambda: (played.clear(), pet.play_clip(name="抱手"))),
    (100,   lambda: expect(not last_wav() and None in played, f"切到沒聲音的片段會停掉聲音 {played}")),
    (0,     lambda: (pet.cfg.__setitem__("sound", False), pet.back_to_sleep())),
    (0,     lambda: expect(len(pet.clip_frames) == 0 and len([f for f in (catpet.ASSETS / "clips" / "丟毽子").glob("*.png")]) == 154,
                           "丟毽子重剪後 154 格（15.4 秒）")),
]
def size_set(v):
    pet.cfg["size"] = v; pet.relayout()
def centered_ok():
    c = pet.screen().availableGeometry().center(); g = pet.geometry()
    return abs(g.center().x() - c.x()) <= 2 and abs(g.center().y() - c.y()) <= 2 and max(g.width(), g.height()) == 640
def anchor_set(x, y):
    pet.anchor = catpet.QPoint(x, y); pet.relayout()
def on_screen():
    g = pet.geometry()
    return any(s.availableGeometry().contains(g) for s in app.screens())
steps += [
    (0,     lambda: (pet.back_to_sleep(), anchor_set(9000, 749))),  # 上次放在已經不存在的螢幕
    (100,   lambda: expect(on_screen(), f"位置在不存在的螢幕 → 移回主螢幕 {pet.geometry().getRect()}")),
    (0,     lambda: anchor_set(5, 300)),                             # 一半跑出左邊界
    (100,   lambda: expect(on_screen(), f"位置超出畫面 → 拉回畫面內 {pet.geometry().getRect()}")),
    (0,     lambda: anchor_set(1719, 1151)),
]
steps += [
    (0,     lambda: pet.back_to_sleep()),
    (0,     lambda: setattr(pet, "_g", pet.geometry()) or size_set("超大置中")),
    (100,   lambda: expect(centered_ok(), f"超大置中：視窗 {pet.geometry().getRect()}，螢幕中心 {pet.screen().availableGeometry().center().toTuple()}")),
    (0,     lambda: pet.play_clip(name="餵貓草")),
    (100,   lambda: expect(centered_ok(), f"超大置中播片段仍置中 {pet.geometry().getRect()}")),
    (0,     lambda: pet.back_to_sleep()),
    (0,     lambda: size_set("中")),
    (100,   lambda: expect(pet.geometry().bottom() == pet._g.bottom() and pet.geometry().center().x() == pet._g.center().x(),
                           f"切回中尺寸回到原位 {pet.geometry().getRect()}")),
    (0,     lambda: expect(len(pet.sleep_imgs) == 12, f"睡姿 {len(pet.sleep_imgs)} 張（含選舉公報紙盒 2 張）")),
    (0,     lambda: expect(set(pet.auto_pool()) == {"蝸牛", "門上下不來", "窗外野貓", "玩魚", "玩老鼠"},
                           f"自動觸發範圍 {pet.auto_pool()}")),
    (0,     lambda: auto_set("關閉")),
    (0,     lambda: expect(not pet.event_timer.isActive(), "自動事件關閉後計時器停止")),
    (0,     lambda: auto_set("約 5 分鐘")),
    (0,     lambda: expect(pet.event_timer.isActive() and 180_000 <= pet.event_timer.interval() <= 420_000,
                           f"約 5 分鐘：本次間隔 {pet.event_timer.interval() / 60000:.1f} 分鐘")),
    (0,     lambda: pet.back_to_sleep()),
    (0,     lambda: pet.random_event()),
    (300,   lambda: expect(pet.mode in ("clip", "event") and (pet.clip_name or pet.ev_name) in pet.auto_pool(),
                           f"睡覺中自動觸發 → {pet.clip_name or pet.ev_name}")),
    (0,     lambda: pet.play_clip(kind="eat")),
    (100,   lambda: expect(pet.clip_name == "吃飯", f"餵食 {pet.clip_name}")),
    (0,     lambda: pet.play_clip(kind="bread")),
    (100,   lambda: expect(pet.clip_name == "餵麵包", f"餵麵包 {pet.clip_name}")),
    (0,     lambda: pet.play_clip(kind="grass")),
    (100,   lambda: expect(pet.clip_name == "餵貓草", f"餵貓草 {pet.clip_name}")),
    (0,     lambda: pet.play_clip(kind="milk")),
    (100,   lambda: expect(pet.clip_name == "喝牛奶", f"喝牛奶 {pet.clip_name}")),
    (0,     lambda: expect([c for _, c in catpet.TOY_MENU] == ["玩魚", "玩老鼠", "玩指尖陀螺", "丟毽子"] and "叼回來" not in pet.clips,
                           f"玩具子選單 {[l for l, _ in catpet.TOY_MENU]}，叼回來已移除")),
    (0,     lambda: check_all_items()),
    (0,     lambda: expect(pet.clips["手指打地鼠"]["kind"] == "play", "手指打地鼠歸在逗貓（隨機）")),
    (0,     lambda: pet.trigger_event("窗外野貓")),
    (300,   lambda: expect(pet.mode == "clip" and pet.clip_name == "窗外野貓", f"影片事件 {pet.clip_name}")),
    (0,     lambda: expect(set(pet.event_names()) == {"蝸牛", "咬人", "門上下不來", "窗外野貓", "玩魚", "玩老鼠"},
                           f"事件清單 {pet.event_names()}")),
    (0,     lambda: pet.start_event("蝸牛")),
    (300,   lambda: expect(pet.mode == "event" and pet.ev_step == 0 and pet.height() > 40, f"蝸牛事件開始 step={pet.ev_step}")),
    (7500,  lambda: expect(pet.mode == "event" and pet.ev_step == 1, f"7.5 秒後進到第 2 步 step={pet.ev_step}")),
    (5000,  lambda: expect(pet.mode == "sleep", f"蝸牛事件 12 秒播完回到睡覺 mode={pet.mode}")),
    (0,     lambda: pet.trigger_event("門上下不來")),
    (100,   lambda: pet.play_clip(kind="pet")),
    (100,   lambda: expect(pet.mode == "clip", f"事件中可以切去嚕貓 mode={pet.mode}")),
    (0,     lambda: pet.start_event()),
    (100,   lambda: expect(pet.mode == "event" and pet.ev_name in pet.events, f"隨機事件挑到 {pet.ev_name}")),
    (0,     lambda: pet.change_sleep(force=True)),
    (1500,  lambda: expect(pet.mode == "sleep" and pet.windowOpacity() > 0.99, f"事件中換睡姿 mode={pet.mode}")),
    (0,     lambda: expect(all(c in pet.clips for _, c in catpet.FEED_MENU + catpet.TOY_MENU),
                           f"餵食／玩具子選單的片段都存在 {[c for _, c in catpet.FEED_MENU + catpet.TOY_MENU]}")),
    # 逗貓播完一定被咬（測試時把機率設成 1）
    (0,     lambda: (setattr(catpet, "AFTER_PLAY_CHANCE", 1.0), pet.play_clip(name="抱手"))),
    (5500,  lambda: expect(pet.mode == "event" and pet.ev_name == "咬人", f"逗貓後出現咬人 mode={pet.mode} {pet.ev_name}")),
    (0,     lambda: (setattr(catpet, "AFTER_PLAY_CHANCE", 1.0), pet.play_clip(name="被窩裡摸頭"))),
    (7000,  lambda: expect(pet.mode == "sleep", f"嚕貓播完不會出現咬人 mode={pet.mode}")),
    (0,     lambda: setattr(catpet, "AFTER_PLAY_CHANCE", 0.35)),
    (0,     lambda: pet.play_clip(kind="play")),
    (100,   lambda: expect(pet.clips[pet.clip_name]["kind"] == "play", f"隨機逗貓挑到 {pet.clip_name}")),
    (0,     lambda: pet.play_clip(kind="pet")),
    (100,   lambda: expect(pet.clips[pet.clip_name]["kind"] == "pet", f"隨機嚕貓挑到 {pet.clip_name}")),
    (0,     lambda: pet.play_clip(kind="drink")),
    (2000,  lambda: expect(pet.clip_name == "喝水" and pet.frame >= 15, f"喝水播放中 frame={pet.frame}")),
    (0,     lambda: pet.play_clip(kind="drink")),
    (100,   lambda: expect(pet.clip_name == "喝水" and pet.frame <= 2, f"喝水中再按從頭播 frame={pet.frame}")),
    (0,     lambda: pet.play_clip(kind="play")),
    (100,   lambda: expect(pet.mode == "clip" and pet.clip_name != "喝水", f"喝水中切逗貓 {pet.clip_name}")),
    (0,     lambda: setattr(pet, "_old", pet.sleep_idx) or pet.change_sleep(force=True)),
    (1500,  lambda: expect(pet.mode == "sleep" and pet.sleep_idx != pet._old and pet.windowOpacity() > 0.99 and not pet.clip_frames,
                           f"動畫中換睡姿 idx {pet._old}->{pet.sleep_idx} opacity={pet.windowOpacity():.2f} 片段已釋放={not pet.clip_frames}")),
    (0,     lambda: (setattr(catpet, "AFTER_PLAY_CHANCE", 0.0), pet.play_clip(name="抱手"))),
    (5500,  lambda: expect(pet.mode == "sleep" and not pet.anim.isActive(), f"片段播完回到睡覺 mode={pet.mode}")),
    (0,     lambda: setattr(catpet, "AFTER_PLAY_CHANCE", 0.35)),
    (0,     lambda: pet.play_clip(kind="drink")),
    (13000, lambda: expect(pet.mode == "sleep" and not pet.anim.isActive(), f"喝水播完回到睡覺 mode={pet.mode}")),
]
def run(i=0):
    if i >= len(steps):
        print("全部通過" if not fails else f"{len(fails)} 項失敗"); app.quit(); return
    delay, fn = steps[i]
    catpet.QTimer.singleShot(delay, lambda: (fn(), run(i + 1)))
run()
app.exec()
