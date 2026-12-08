"""用本機 Whisper 找出聲音檔裡的人聲段落，印出時間與辨識文字（判斷要消音哪裡）。
用法：python find_voice.py <wav 或 mp4>"""
import sys
import whisper

model = whisper.load_model("small")
r = model.transcribe(sys.argv[1], language="zh", word_timestamps=False, no_speech_threshold=0.5, condition_on_previous_text=False)
for s in r["segments"]:
    print(f"{s['start']:6.2f}-{s['end']:6.2f}  no_speech={s['no_speech_prob']:.2f}  logprob={s['avg_logprob']:.2f}  {s['text']}")
if not r["segments"]:
    print("沒有偵測到人聲")
