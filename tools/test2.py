"""測試 2：場景式去背（保留周圍物件、邊緣淡出）＋影片片段逐格去背。"""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageOps, ImageFilter, ImageDraw, ImageFont
from rembg import remove, new_session

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source"
OUT = ROOT / "work" / "test2"
OUT.mkdir(parents=True, exist_ok=True)
session = new_session("birefnet-general-lite")
font = ImageFont.truetype("msjh.ttc", 28)


def halo_cut(im, grow, feather):
    """貓的遮罩往外擴 grow 像素，再羽化 feather，保留貓身邊的物件並自然淡出。"""
    mask = remove(im, session=session, only_mask=True)
    m = mask.filter(ImageFilter.GaussianBlur(grow)).point(lambda a: 255 if a > 8 else 0)
    m = m.filter(ImageFilter.GaussianBlur(feather))
    out = im.convert("RGBA"); out.putalpha(m)
    return out.crop(m.point(lambda a: 255 if a > 10 else 0).getbbox())


def sheet(items, path, cols=3, cell=460):
    rows = (len(items) + cols - 1) // cols
    s = Image.new("RGB", (cols * cell, rows * cell), (30, 30, 34)); d = ImageDraw.Draw(s)
    for k, (name, c) in enumerate(items):
        c = c.copy(); c.thumbnail((cell - 16, cell - 50))
        x, y = (k % cols) * cell, (k // cols) * cell
        s.paste(c, (x + (cell - c.width) // 2, y + 44 + (cell - 50 - c.height) // 2), c)
        d.text((x + 8, y + 6), name, fill="white", font=font)
    s.save(path)


def part_scenes():
    picks = {"紙箱趴": "PXL_20250623_083353074.MP.jpg", "椅子睡": "PXL_20250707_110326313.MP.jpg",
             "沙發仰睡": "PXL_20250709_222143723.MP.jpg", "紙箱睡": "PXL_20250918_025957222.MP.jpg",
             "托盤睡": "PXL_20250923_055026960.MP.jpg", "沙發側睡": "PXL_20260712_175854142.MP.jpg",
             "沙發捲睡": "PXL_20261025_063305135.MP.jpg"}
    items = []
    for name, fn in picks.items():
        im = ImageOps.exif_transpose(Image.open(SRC / fn)).convert("RGB"); im.thumbnail((1200, 1200))
        c = halo_cut(im, grow=28, feather=14)
        c.save(OUT / f"scene_{name}.png"); items.append((name, c)); print(name, c.size)
    sheet(items, OUT / "_scenes.png", cols=4)


def part_video(tag, fn, start, dur, fps):
    fdir = OUT / f"v{tag}"; fdir.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(start), "-i", str(SRC / fn), "-t", str(dur),
                    "-vf", f"fps={fps},scale=900:-2", str(fdir / "f%03d.png")], check=True)
    frames = sorted(fdir.glob("f*.png")); items = []
    for i, f in enumerate(frames):
        c = remove(Image.open(f).convert("RGB"), session=session)
        c.save(fdir / f"cut_{f.name}")
        if i % max(1, len(frames) // 12) == 0 and len(items) < 12:
            bg = Image.new("RGBA", c.size, (30, 30, 34, 255)); bg.alpha_composite(c); items.append((f"{tag} #{i}", bg))
    print(tag, len(frames), "frames")
    sheet(items, OUT / f"_video{tag}.png", cols=4, cell=400)


what = sys.argv[1:] or ["scenes", "v03", "v23"]
if "scenes" in what: part_scenes()
if "v03" in what: part_video("03", "PXL_20230903_130800350.mp4", 68, 4, 10)
if "v23" in what: part_video("23", "PXL_20260702_123233553.mp4", 3, 9, 6)
