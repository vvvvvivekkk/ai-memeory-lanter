r"""
Smoke test: runs one whole memory against the running app
(upload -> question -> answer -> weave story -> make film).

  1. start the app (run.bat)
  2. in another Command Prompt, from the backend folder:
        venv\Scripts\activate
        python test_pipeline.py                      :: test photo + typed answers
        python test_pipeline.py photo.jpg voice.m4a  :: your own photo + a real voice recording
"""
import sys
import tempfile
from pathlib import Path

import requests
from PIL import Image, ImageDraw

BASE = "http://localhost:8000/api"


def step(name, resp, allow=()):
    if resp.status_code in allow:
        print(f"  [OK]   {name} -> {resp.status_code} (expected)")
        return resp.json()
    if not resp.ok:
        print(f"  [FAIL] {name} -> {resp.status_code}\n         {resp.text[:400]}")
        sys.exit(1)
    print(f"  [OK]   {name}")
    return resp.json()


def main():
    tmp = Path(tempfile.mkdtemp())
    photo = Path(sys.argv[1]) if len(sys.argv) > 1 else tmp / "photo.jpg"
    audio = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    if len(sys.argv) <= 1:
        im = Image.new("RGB", (1200, 900), (160, 120, 85))
        ImageDraw.Draw(im).ellipse([450, 200, 750, 550], fill=(225, 195, 160))
        im.save(photo)

    print("AI Memory Lantern - pipeline test\n")
    s = step("status", requests.get(f"{BASE}/status", timeout=10))
    print(f"         ffmpeg={s['ffmpeg']}  whisper={s['whisper']['model']} on {s['whisper']['device']}"
          f"  story AI={s['llm']['provider']} {s['llm'].get('model') or ''}")

    with open(photo, "rb") as f:
        up = step("upload photo", requests.post(f"{BASE}/upload", files={"photo": f},
                  data={"year": "1965", "place": "高雄港", "people": "", "dialect": "mandarin"}, timeout=60))
    mid = up["memory_id"]

    answers = ["那是我年輕的時候，在高雄港邊拍的。", "那天風很大，我們全家一起去看船，大家都很開心。"]
    for i, text in enumerate(answers, 1):
        q = step(f"question {i}", requests.post(f"{BASE}/memory/{mid}/question", timeout=180))
        print(f"         Lantern: {q['question']}   [{q['provider']} {q.get('model') or ''}]")
        if i == 1 and audio:
            with open(audio, "rb") as f:
                a = step(f"answer {i} (voice)", requests.post(f"{BASE}/memory/{mid}/answer",
                         files={"audio": (audio.name, f)}, timeout=600), allow=(422,))
        else:
            a = step(f"answer {i} (typed)", requests.post(f"{BASE}/memory/{mid}/answer",
                     data={"text": text}, timeout=60))
        print(f"         Elder:   {a.get('transcript') or a.get('detail')}")

    st = step("weave story", requests.post(f"{BASE}/memory/{mid}/weave", timeout=300))
    print(f"         {st.get('title_native') or ''} / {st.get('title')}   [{st['provider']}]")
    fm = step("make film", requests.post(f"{BASE}/memory/{mid}/film", json={}, timeout=900))
    print(f"         {round(fm['duration_seconds'])}s, {fm.get('shots')} shots, music: {fm.get('music')}")
    print(f"\n  All good.  Film: http://localhost:8000{fm['tile_url']}")
    print(f"             Wall: http://localhost:8000/wall?open={mid}")


if __name__ == "__main__":
    main()
