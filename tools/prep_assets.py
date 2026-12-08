"""整理桌寵執行用素材到 assets/：睡姿圖、嚕貓動畫（統一裁切框），並縮小尺寸。"""
import shutil
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
A = ROOT / "assets"
MAX = 700  # 執行用素材最長邊


def shrink(im, m=MAX):
    im = im.copy(); im.thumbnail((m, m), Image.LANCZOS); return im


# 1. 睡姿：場景式 7 張＋乾淨去背 3 張
sd = A / "sleep"; sd.mkdir(parents=True, exist_ok=True)  # 不清空：make_events.py 也會放睡姿進來
for p in sorted((WORK / "test2").glob("scene_*.png")):
    shrink(Image.open(p)).save(sd / (p.stem.replace("scene_", "") + ".png"))
for name in ["捲睡", "側睡", "翻肚"]:
    shrink(Image.open(WORK / "cutout_test" / f"{name}.png")).save(sd / f"{name}.png")

# 2. 嚕貓動畫：所有畫格用同一個裁切框（聯集），保持位置不跳動
pd = A / "anim" / "pet"; shutil.rmtree(pd, ignore_errors=True); pd.mkdir(parents=True)
frames = sorted((WORK / "test2" / "v23").glob("cut_f*.png"))
box = None
for f in frames:
    b = Image.open(f).getchannel("A").point(lambda a: 255 if a > 20 else 0).getbbox()
    box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
for i, f in enumerate(frames):
    shrink(Image.open(f).crop(box)).save(pd / f"{i:03d}.png")

print("sleep:", sorted(p.name for p in sd.iterdir()))
print("pet frames:", len(frames), "box", box)
