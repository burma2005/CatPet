"""打包免安裝單檔 橘子.exe：
1. assets/ 複製到 build/assets/，PNG 轉 WebP（保留透明），縮小檔案
2. 用睡姿照片做程式圖示
3. PyInstaller --onefile --windowed，輸出到專案根目錄 橘子.exe"""
import shutil, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets"
BUILD = ROOT / "build"
DST = BUILD / "assets"
RELEASE = ROOT  # 橘子.exe 輸出到專案根目錄（不進 git，另外放 GitHub Release）
EXE_NAME = "橘子"
QUALITY = 82


def to_webp(p):
    out = DST / p.relative_to(SRC).with_suffix(".webp")
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.open(p).save(out, "WEBP", quality=QUALITY, method=4)
    return p.stat().st_size, out.stat().st_size


def main():
    shutil.rmtree(DST, ignore_errors=True)
    pngs = []
    for p in SRC.rglob("*"):
        if p.is_dir(): continue
        if p.suffix.lower() == ".png": pngs.append(p)
        else:  # json、jpg、wav 照原樣複製
            out = DST / p.relative_to(SRC); out.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, out)
    with ProcessPoolExecutor() as ex:
        sizes = list(ex.map(to_webp, pngs, chunksize=32))
    before = sum(a for a, _ in sizes); after = sum(b for _, b in sizes)
    print(f"PNG→WebP {len(pngs)} 張：{before / 1e6:.0f} MB → {after / 1e6:.0f} MB")

    # 圖示：捲睡照片裁成正方形
    ico = BUILD / "catpet.ico"
    im = Image.open(SRC / "sleep" / "捲睡.png").convert("RGBA")
    side = max(im.size); sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    sq.save(ico, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
                    "--name", EXE_NAME, "--icon", str(ico),
                    "--add-data", f"{DST};assets",
                    "--distpath", str(RELEASE), "--workpath", str(BUILD / "pyi"), "--specpath", str(BUILD),
                    str(ROOT / "catpet.py")], check=True)
    exe = RELEASE / f"{EXE_NAME}.exe"
    print(f"完成：{exe}（{exe.stat().st_size / 1e6:.0f} MB）")


if __name__ == "__main__":
    main()
