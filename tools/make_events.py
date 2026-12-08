"""照片事件素材：source/photos 的照片做成多步驟事件，輸出 assets/events/<事件>/NN.png 與 events.json；紙盒照片另存成睡姿。"""
import json, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from rembg import remove, new_session

ROOT = Path(__file__).resolve().parent.parent
MEM = ROOT / "source" / "photos"  # 事件與紙盒睡姿用的照片原檔，依檔名排序編號 1–6
OUT = ROOT / "assets" / "events"
session = new_session("birefnet-general-lite")


def halo_cut(im, grow=26, feather=12):
    """保留貓身邊物件（紙盒）並自然淡出。"""
    mask = remove(im, session=session, only_mask=True)
    m = mask.filter(ImageFilter.GaussianBlur(grow)).point(lambda a: 255 if a > 8 else 0)
    m = m.filter(ImageFilter.GaussianBlur(feather))
    out = im.convert("RGBA"); out.putalpha(m)
    return out.crop(m.point(lambda a: 255 if a > 10 else 0).getbbox())


def soft_crop(im, box):
    """圓角柔邊裁切（保留窗上的蝸牛）。"""
    im = im.crop(box).convert("RGBA"); w, h = im.size
    r = int(min(w, h) * 0.18); f = int(min(w, h) * 0.05)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([f, f, w - f, h - f], radius=r, fill=255)
    im.putalpha(m.filter(ImageFilter.GaussianBlur(f * 0.8)))
    return im


def load(n):
    im = ImageOps.exif_transpose(Image.open(sorted(MEM.glob("*.jpg"))[n - 1])).convert("RGB")
    im.thumbnail((1000, 1000)); return im


# 事件：[(圖, 秒數), ...]
EVENTS = {
    "蝸牛": [
        (soft_crop(load(6), (90, 170, 332, 590)), 7),   # 盯著窗上的蝸牛
        (soft_crop(load(5), (140, 170, 332, 530)), 5),  # 伸手去摸
    ],
    # 逗貓後隨機出現：被咬抓傷的手臂 → 牠若無其事捲著睡、被摸
    "咬人": [
        (soft_crop(load(1), (0, 0, 440, 590)), 4),
        (soft_crop(load(2), (0, 0, 750, 1000)), 5),
    ],
}

# 照片裡當睡姿用的（放進睡姿輪播，不是事件）
SLEEP_DIR = ROOT / "assets" / "sleep"
for name, im in {"選舉公報紙盒_坐": halo_cut(load(3)), "選舉公報紙盒_窩": halo_cut(load(4))}.items():
    im.save(SLEEP_DIR / f"{name}.png"); print("睡姿", name, im.size)

shutil.rmtree(OUT, ignore_errors=True)
index = {}
for name, steps in EVENTS.items():
    d = OUT / name; d.mkdir(parents=True)
    index[name] = []
    for i, (im, sec) in enumerate(steps):
        fn = f"{i:02d}.png"; im.save(d / fn)
        index[name].append({"file": fn, "sec": sec})
        print(name, fn, im.size, sec)
(OUT / "events.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")

# 預覽
ims = [Image.open(OUT / n / s["file"]) for n in index for s in index[n]]
W = sum(i.width for i in ims) + 10 * (len(ims) + 1); H = max(i.height for i in ims) + 20
s = Image.new("RGBA", (W, H), (60, 90, 130, 255)); x = 10
for i in ims:
    s.alpha_composite(i, (x, H - 10 - i.height)); x += i.width + 10
s.save(ROOT / "work" / "_events_preview.png")
