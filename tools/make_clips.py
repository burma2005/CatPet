"""互動片段：從影片切段、裁切，套圓角柔邊透明遮罩，輸出到 assets/clips/<名稱>/。
AUDIO 裡的片段另外輸出 audio.wav（同樣的分段），程式開了聲音才播。"""
import json, shutil, subprocess, sys, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source"
OUT = ROOT / "assets" / "clips"
FPS = 10
MAXSIDE = 420

V27 = "PXL_20260715_055555172.mp4"
V28 = "PXL_20260717_054438978.mp4"
V41 = "PXL_20220513_041229079.mp4"
FETCH = "VID_20181213_001213.mp4"  # 丟毽子原檔（舊手機）
# 名稱: (分類, 檔名, 起點秒, 長度秒, 裁切框比例 (左, 上, 右, 下))
# 起點可給多段 [(起, 長), ...] 或 [(起, 長, 倍速), ...]，依序接起來（長度欄填 None）
AUDIO = {"窗外野貓"}  # 有聲音的片段
CLIPS = {
    "玩魚": ("toy", "PXL_20250608_121304924.mp4", 0, 7.4, (0.0, 0.05, 1.0, 0.75)),
    "玩老鼠": ("toy", "VID_20181123_210345.mp4", 3, 13, (0.0, 0.0, 1.0, 1.0)),
    "玩指尖陀螺": ("toy", "VID_20210105_104845.mp4", 0, 11.5, (0.0, 0.0, 1.0, 0.58)),
    "手指打地鼠": ("play", "PXL_20250903_030556664.mp4", 44, 15, (0.0, 0.0, 1.0, 1.0)),
    "門上下不來": ("event", "MOV_0526.mp4", 0, 17, (0.0, 0.0, 1.0, 0.6)),
    "窗外野貓": ("event", "PXL_20220720_022332355.mp4", [(15, 10), (29, 3.5)], None, (0.0, 0.0, 1.0, 1.0)),
    "吃飯": ("eat", "PXL_20211114_225902209.mp4", 8, 11, (0.0, 0.0, 1.0, 0.55)),
    "餵麵包": ("bread", "PXL_20210926_045837640.mp4", 1.8, 5, (0.0, 0.0, 1.0, 1.0)),
    "餵貓草": ("grass", "PXL_20260922_024354507.mp4", [(1.5, 3), (7, 10.5)], None, (0.0, 0.0, 1.0, 1.0)),
    "喝牛奶": ("milk", "VID_20210607_085811.mp4", 0, 12, (0.0, 0.0, 1.0, 0.85)),
    "喝水": ("drink", "PXL_20250525_100306049.mp4", 0, 12, (0.0, 0.125, 1.0, 0.807)),
    # 丟出去→追→叼回來→再丟→再追→再叼回來；空走廊等待段 3 倍快轉
    "丟毽子": ("fetch", FETCH, [(0, 3), (3, 5.5, 3), (8.5, 6.5), (15, 5.5, 3), (20.5, 2.2)], None, (0.0, 0.0, 1.0, 1.0)),
    "叼回來": ("fetch", FETCH, [(51, 5.7)], None, (0.0, 0.0, 1.0, 1.0)),
    "被窩裡摸頭": ("pet", "PXL_20261118_234651639.mp4", 0, 6.4, (0.0, 0.0, 1.0, 0.6)),
    "摸頭瞇眼": ("pet", V27, 31, 8, (0.0, 0.0, 0.75, 1.0)),
    "蹭手": ("pet", V27, 0, 7, (0.0, 0.0, 0.85, 1.0)),
    "抓住你": ("play", V27, 59, 6, (0.05, 0.0, 0.95, 1.0)),
    "躺著玩手": ("play", V28, 40, 12, (0.0, 0.28, 1.0, 0.88)),
    "抱手": ("play", V41, 9, 5, (0.0, 0.0, 1.0, 1.0)),
    "坐著撥手": ("play", V41, 27, 7, (0.25, 0.0, 0.85, 1.0)),
}


def soft_mask(w, h):
    r = int(min(w, h) * 0.18); f = int(min(w, h) * 0.05)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([f, f, w - f, h - f], radius=r, fill=255)
    return m.filter(ImageFilter.GaussianBlur(f * 0.8))


only = sys.argv[1:]
index = {}
for name, (kind, fn, start, dur, (l, t, r, b)) in CLIPS.items():
    index[name] = {"kind": kind, "fps": FPS} | ({"audio": "audio.wav"} if name in AUDIO else {})
    if only and name not in only: continue
    d = OUT / name; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    segs = start if isinstance(start, list) else [(start, dur)]
    n = 0; wavs = []
    for k, (ss, tt, *sp) in enumerate(segs):
        speed = sp[0] if sp else 1
        vf = (f"crop=iw*{r-l}:ih*{b-t}:iw*{l}:ih*{t},scale='if(gt(iw,ih),{MAXSIDE},-2)':'if(gt(iw,ih),-2,{MAXSIDE})',"
              f"setpts=PTS/{speed},fps={FPS}")
        # -t 放在 -i 前：限制讀取的原片長度（快轉段才會真的變短）
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", str(tt), "-i", str(SRC / fn),
                        "-vf", vf, "-start_number", str(n), str(d / "%03d.png")], check=True)
        n = len(list(d.glob("*.png")))
        if name in AUDIO:  # 每段音訊長度對齊這段輸出的畫格數
            w = d / f"_seg{k}.wav"; wavs.append(w)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", str(tt), "-i", str(SRC / fn),
                            "-vn", "-ac", "1", "-ar", "22050", "-af", f"atempo={speed}" if speed != 1 else "anull", str(w)], check=True)
    if wavs:
        with wave.open(str(d / "audio.wav"), "wb") as out:
            for i, w in enumerate(wavs):
                with wave.open(str(w)) as src:
                    if i == 0: out.setparams(src.getparams())
                    out.writeframes(src.readframes(src.getnframes()))
                w.unlink()
    frames = sorted(d.glob("[0-9]*.png")); mask = None
    for f in frames:
        im = Image.open(f).convert("RGBA")
        mask = mask or soft_mask(*im.size)
        im.putalpha(mask); im.save(f)
    print(name, kind, len(frames), "frames", frames[0] and Image.open(frames[0]).size)

(OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")

# 預覽：每段取中間一格
items = [(n, Image.open(sorted((OUT / n).glob("*.png"))[len(list((OUT / n).glob("*.png"))) // 2])) for n in CLIPS]
W = sum(i.width for _, i in items) + 10 * (len(items) + 1); H = max(i.height for _, i in items) + 20
s = Image.new("RGBA", (W, H), (60, 90, 130, 255)); x = 10
for _, i in items:
    s.alpha_composite(i, (x, H - 10 - i.height)); x += i.width + 10
s.save(ROOT / "work" / "_clips_preview.png")
