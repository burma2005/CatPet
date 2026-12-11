# CatPet — 橘子 陪伴桌寵

橘子是一隻橘虎斑貓。這個 Windows 桌寵用牠的真實照片和影片做成，平常在螢幕角落睡覺陪你上班，可以摸牠、餵牠、陪牠玩。

![橘子在工作畫面上：拖曳、嚕貓、右鍵選單餵麵包、玩魚、指定互動](docs/demo.gif)

## 下載與執行

到 [Releases](../../releases) 下載，點兩下就能執行：

- `CatPet.exe`：直接下載就能執行（GitHub 不支援中文附件檔名，所以叫這個名字）。
- `CatPet-v版本.zip`：解壓後是 `橘子.exe`，內容跟上面相同。

說明：

- 免安裝、單一檔案，複製到別台電腦也能直接用。
- 適用 Windows 10／11（64 位元）。第一次開啟要等幾秒。
- 如果 Windows 跳出「Windows 已保護您的電腦」，點「其他資訊」→「仍要執行」。
- **關閉**：在橘子身上按右鍵 →「結束」。關掉就完全結束，不會留在背景。
- **開很多隻**：再點一次 exe 就多一隻，最多同時 5 隻。每隻各自記住位置；大小、聲音等設定共用。

## 怎麼玩

| 操作 | 效果 |
|---|---|
| 左鍵點橘子 | 嚕貓（隨機一段） |
| 左鍵按住拖曳 | 移動位置，下次開啟會記得 |
| 右鍵 | 打開選單 |

右鍵選單：

- **餵食** ▸ 吃飯、麵包、水、牛奶、貓草
- **玩具** ▸ 魚、老鼠、指尖陀螺、毽子
- **嚕貓**、**逗貓**：隨機播一段；逗完貓有時會被咬
- **指定互動** ▸ 所有內容都能直接點：嚕貓、逗貓、餵食、玩具、事件（蝸牛、咬人、門上下不來、窗外野貓、玩魚、玩老鼠）
- **換睡姿**
- **大小**：小、中、大、超大置中
- **自動換睡姿**：3、5、10、30 分鐘
- **自動事件**：睡覺時偶爾自己發生事件；關閉、約 5、15、30 分鐘
- **聲音**：預設靜音，打勾後有聲音的片段會出聲（目前是窗外野貓）
- **結束**

設定存在 `%APPDATA%\CatPet\config.json`，刪掉這個檔案就會回到預設值。

---

## 開發

素材（照片、影片）不放在這個 repo，只有程式碼。要自己重做，請把原始照片、影片放進 `source\`；每段片段用哪支影片、哪個時段，寫在 `tools\make_clips.py` 的 `CLIPS`。

### 環境

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install "rembg[cpu]" pillow PySide6-Essentials pyinstaller
```

另外需要 `ffmpeg`、`ffprobe` 在 PATH 上。檢查人聲用的 `tools\find_voice.py` 需要 `openai-whisper`。

### 產生素材（依序執行）

| 步驟 | 腳本 | 產出 |
|---|---|---|
| 1 | `tools\cutout_test.py birefnet-general-lite` | 乾淨去背的睡姿（`work\cutout_test\`） |
| 2 | `tools\test2.py scenes v23` | 保留周圍物件的睡姿、摸頭坐姿畫格（`work\test2\`） |
| 3 | `tools\prep_assets.py` | `assets\sleep\`、`assets\anim\pet\` |
| 4 | `tools\make_clips.py` | 互動與影片事件片段 `assets\clips\`（有聲音的片段另存 `audio.wav`） |
| 5 | `tools\make_events.py` | 照片事件 `assets\events\`、選舉公報紙盒睡姿 |

### 執行與測試

```powershell
.\.venv\Scripts\pythonw catpet.py                   # 執行
.\.venv\Scripts\python tools\test_interactions.py   # 互動自動測試
.\.venv\Scripts\python tools\test_drag.py           # 拖曳測試
```
### 打包

```powershell
.\.venv\Scripts\python tools\build.py
```

素材 PNG 轉成 WebP（約 385 MB → 35 MB）後，用 PyInstaller 打包成單檔 `橘子.exe`，輸出在專案根目錄。
