"""去背測試：挑代表姿勢，用 rembg 去背，輸出透明 PNG 與深色預覽總表。"""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
from rembg import remove, new_session

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source"
OUT = ROOT / "work" / "cutout_test"
OUT.mkdir(parents=True, exist_ok=True)
model = sys.argv[1] if len(sys.argv) > 1 else "isnet-general-use"

# 名稱: (檔名, 影片取格秒數或 None)
PICKS = {
    "坐_正面": ("PXL_20260702_123233553.mp4", 0.2),
    "捲睡": ("PXL_20261031_054114237.MP.jpg", None),
    "側睡": ("PXL_20260714_045949082.MP.jpg", None),
    "翻肚": ("PXL_20260718_113554447.MP.jpg", None),
    "趴著抬頭": ("PXL_20261105_003043938.MP.jpg", None),
    "伸懶腰": ("PXL_20250327_004152478.MP.jpg", None),
}

session = new_session(model)
results = []
for name, (fn, t) in PICKS.items():
    f = SRC / fn
    if t is not None:
        tmp = OUT / f"{name}_frame.png"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", str(f), "-frames:v", "1", str(tmp)], check=True)
        im = Image.open(tmp)
    else:
        im = ImageOps.exif_transpose(Image.open(f))
    im = im.convert("RGB")
    im.thumbnail((1600, 1600))
    cut = remove(im, session=session)
    bbox = cut.getchannel("A").point(lambda a: 255 if a > 20 else 0).getbbox()
    cut = cut.crop(bbox)
    cut.save(OUT / f"{name}.png")
    results.append((name, cut))
    print(name, cut.size)

# 深色預覽總表
font = ImageFont.truetype("msjh.ttc", 32)
cell = 500
sheet = Image.new("RGB", (3 * cell, 2 * cell), (30, 30, 34))
d = ImageDraw.Draw(sheet)
for k, (name, cut) in enumerate(results):
    c = cut.copy(); c.thumbnail((cell - 20, cell - 60))
    x, y = (k % 3) * cell, (k // 3) * cell
    sheet.paste(c, (x + (cell - c.width) // 2, y + 50 + (cell - 60 - c.height) // 2), c)
    d.text((x + 10, y + 8), name, fill="white", font=font)
sheet.save(OUT / f"_preview_{model}.png")
