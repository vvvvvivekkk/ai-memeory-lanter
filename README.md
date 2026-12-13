<p align="center">
  <img src="docs/banner.png" alt="AI Memory Lantern 回憶燈籠 — old photo + a grandparent's voice becomes a moving memory film" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white" alt="Windows">
  <img src="https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-backend-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/React%2019-frontend-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React">
  <br>
  <img src="https://img.shields.io/badge/Whisper-speech%20→%20text-FF6F00?style=for-the-badge" alt="Whisper">
  <img src="https://img.shields.io/badge/Ollama-qwen2.5%3A3b-111111?style=for-the-badge" alt="Ollama qwen2.5:3b">
  <img src="https://img.shields.io/badge/FFmpeg-memory%20film-007808?style=for-the-badge&logo=ffmpeg&logoColor=white" alt="FFmpeg">
  <img src="https://img.shields.io/badge/cost-NT%240-E8590C?style=for-the-badge" alt="Cost NT$0">
</p>

<p align="center">
  <b>Group 5</b> · CCU <i>Introduction to Multimedia Technology</i> (115-1) · Prof. 江振國<br>
  Vivek · Logesh · Praney · 楊証文 Yang Zheng-Wen · 黃士愷 Huang Shih-Kai
</p>

<p align="center">
  <a href="#-what-it-does">What it does</a> •
  <a href="#-quick-start-3-double-clicks">Quick start</a> •
  <a href="#-how-to-use-it">How to use</a> •
  <a href="#-how-it-works-inside">How it works</a> •
  <a href="#-tested">Tested</a> •
  <a href="#-troubleshooting">Troubleshooting</a> •
  <a href="#-team">Team</a>
</p>

---

## 🏮 What it does

A grandparent looks at an **old photo** and **talks** about it. Lantern listens, asks gentle questions,
and turns their **own words and voice** into a **short memory film** the family can keep.

```mermaid
flowchart LR
    A["📷 Share a photo<br/><small>year · place · who</small>"] --> B["🎙️ Talk with Lantern<br/><small>Whisper: speech → text</small>"]
    B --> C["✍️ AI writes a story<br/><small>qwen2.5:3b, on the laptop</small>"]
    C --> D["🎞️ Memory film<br/><small>moving photo · voice · music</small>"]
    D --> E["🏮 Lantern Wall<br/><small>Family TV · print card</small>"]
    classDef a fill:#FFE8D6,stroke:#E8590C,color:#1F263A
    classDef b fill:#D8F0EA,stroke:#2E7466,color:#1F263A
    classDef c fill:#FFF1C9,stroke:#C99A1E,color:#1F263A
    classDef d fill:#F9D7D0,stroke:#C2410C,color:#1F263A
    classDef e fill:#1F263A,stroke:#1F263A,color:#FFD67A
    class A a
    class B b
    class C c
    class D d
    class E e
```

| | |
|---|---|
| 🔒 **Private** | Family photos and voices never leave the computer. No accounts. |
| 💸 **Free** | Only free, open-source tools. No API keys needed. |
| 📴 **Offline** | Works without internet (only the optional narrator voice needs it). |
| 👵 **Elder-friendly** | Big buttons, A+ text, questions read aloud, never guesses who is in the photo. |
| 🗣️ **Languages** | Answer by voice in **Mandarin**; Taiwanese / Hakka answers can be typed by a helper. |

---

## 🚀 Quick start (3 double-clicks)

> [!IMPORTANT]
> **Before you start, install these (all free):**
> **Python 3.11 or 3.12** (tick *“Add python.exe to PATH”*) · **Node.js 20 LTS** · Chrome or Edge.
> FFmpeg and Ollama are installed for you by the scripts below.

**1️⃣ Get the code**

```bat
cd /d D:\
git clone https://github.com/vvvvvivekkk/ai-memeory-lanter.git
cd ai-memeory-lanter
```
No Git? On GitHub click **Code → Download ZIP** and unzip it (for example to `D:\Viv\mm`).

**2️⃣ Double-click, in this order**

| Step | Double-click | What it does | Time | How often |
|:---:|---|---|---|---|
| 🟠 1 | **`setup.bat`** | finds Python, installs FFmpeg, installs packages, downloads Whisper, builds the web page | 5–15 min | once |
| 🟢 2 | **`install_ollama.bat`** | installs Ollama + downloads the story AI `qwen2.5:3b` (1.9 GB) | 5–20 min | once |
| 🔵 3 | **`run.bat`** | starts everything and opens **http://localhost:8000** | ~20 s | every time |

> [!TIP]
> Keep the black **run.bat** window open while you use the app. Close it to stop.
> Something wrong? Double-click **`check_setup.bat`** — it tells you exactly what to fix.

> [!WARNING]
> Keep **10–15 GB free on drive C:**. When C: is full, Windows can't grow its page file and
> Whisper fails with `mkl_malloc: failed to allocate memory`.

<details>
<summary><b>🛠️ Prefer typing commands? Manual setup, step by step (click to open)</b></summary>

<br>

Open **Command Prompt** (press `Win`, type `cmd`, Enter).

**One-time setup**
```bat
:: go to YOUR project folder
cd /d D:\Viv\mm

:: check the tools (each prints a version)
python --version
ffmpeg -version
ollama --version
node --version

:: Python packages in a private "virtual environment"
cd backend
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env

:: download the AI models
python download_models.py
ollama pull qwen2.5:3b

:: build the web page
cd ..\frontend
npm install
npm run build
```

**Every time**
```bat
:: window 1 – story AI (skip if the Ollama llama icon is in the taskbar tray)
ollama serve

:: window 2 – the app
cd /d D:\Viv\mm\backend
venv\Scripts\activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Wait for `Uvicorn running on http://0.0.0.0:8000`, then open **http://localhost:8000**. Stop with **Ctrl + C**.

Changing frontend code? Use **`dev.bat`** (auto-reload on :8000 + Vite on http://localhost:5173).

</details>

<details>
<summary><b>💻 Computer requirements & what gets downloaded</b></summary>

<br>

| | Minimum | Our demo laptop |
|---|---|---|
| OS | Windows 10 / 11 | Windows 11 (ASUS ROG Strix G16) |
| RAM | 8 GB | 16 GB |
| Free disk on **C:** | 15 GB | — |
| GPU | not required (but much faster) | RTX 4060 8 GB |
| Microphone | built-in is fine | — |

| Downloaded once | Size | Saved in |
|---|---|---|
| Python packages | ~1 GB | `backend\venv\` |
| Whisper **small** | ~460 MB | `C:\Users\<you>\.cache\huggingface\` |
| Ollama **qwen2.5:3b** | ~1.9 GB | `C:\Users\<you>\.ollama\models\` |
| Music (4 tracks, made by the app) | ~8 MB | `backend\storage\music\library\` (first start) |
| Web page | — | `frontend\dist\` (built by `setup.bat`) |

</details>

---

## 🎬 How to use it

| # | Do this | You'll see |
|:---:|---|---|
| 1 | **Home → ✨ Start a memory** | the new-memory page |
| 2 | Drop a photo, type **year / place / who**, choose **國語 / 台語 / 客語** → **Start talking with Lantern** | the photo + Lantern's first question |
| 3 | Tap the **orange mic** (or press **Space**), speak ~20 cm from the laptop, tap **stop** | your words appear in an orange bubble |
| 4 | After 2–3 answers → **✨ Finish & weave memory** | the story types itself, then the film is made (≈30–60 s) |
| 5 | Try **🎞️ Film look** (warm / old photo / clean) and **🎵 Music** | the film is re-made |
| 6 | **🖨 Memory card** · **🏮 Lantern Wall** · **📺 Family TV** | print it · see all memories · play them all |

> [!NOTE]
> `qwen2.5:3b` **cannot see the photo**, so Lantern relies on the year / place / people you type.
> It never invents relatives (阿嬤, 阿姨…) that nobody mentioned. No mic or a noisy room? Use **⌨️ Type instead**.

Extras: **A+** bigger text · **🎵 on** soft music while talking · **⛶ Theater** big film · chapter buttons *Title / Their voice / Story / End*.

---

## 🧠 How it works inside

```mermaid
flowchart TB
    subgraph LAPTOP["💻 One Windows laptop — nothing goes to the cloud"]
        direction TB
        UI["🌐 Web page<br/>React 19 · Vite · Tailwind<br/><small>mic · story · film player</small>"]
        API["🐍 Python server<br/>FastAPI + SQLite"]
        subgraph TOOLS["AI & media tools"]
            direction LR
            W["🎙️ faster-whisper<br/>speech → text"]
            Q["✍️ Ollama · qwen2.5:3b<br/>questions + story"]
            I["🖼️ OpenCV + Pillow<br/>photo restore"]
            F["🎞️ FFmpeg<br/>shots · transitions · mix"]
            M["🎵 NumPy<br/>music composer"]
            T["🔊 edge-tts<br/>narrator (optional)"]
        end
        UI <--> API
        API --> W & Q & I & F & M & T
    end
    classDef ui fill:#D8F0EA,stroke:#2E7466,color:#1F263A
    classDef api fill:#FFE8D6,stroke:#E8590C,color:#1F263A
    classDef tool fill:#FFF8EF,stroke:#C99A1E,color:#1F263A
    class UI ui
    class API api
    class W,Q,I,F,M,T tool
    style LAPTOP fill:#FBF3EA,stroke:#E8590C,stroke-width:2px,stroke-dasharray: 6 4
    style TOOLS fill:#FFFFFF,stroke:#E0CDB8
```

**One memory uses all four kinds of media from our course:**

| 🖼️ Image | 🔊 Audio | ✍️ Text | 🎞️ Video |
|---|---|---|---|
| fix rotation (EXIF) · restore faded colours (CLAHE) · blur-fill · thumbnails | resample to 16 kHz · Whisper speech recognition · music from sine waves · ducking under speech | AI questions · bilingual story · mood tag · subtitles | Ken Burns zoom & pan · xfade transitions · burned subtitles · H.264 + AAC |

<details>
<summary><b>⚙️ Settings & story-AI options</b></summary>

<br>

Most settings are on the **AI Models** page (saved in `backend/storage/settings.json`).
Start-up defaults are in **`backend/.env`** (copied from `.env.example`) — restart `run.bat` after editing:

```ini
LLM_PROVIDER=auto            # auto | ollama | gemini | none
OLLAMA_MODEL=qwen2.5:3b      # or gemma3:4b (3.3 GB, can "see" the photo)
GEMINI_API_KEY=              # optional online alternative
WHISPER_MODEL=small          # tiny | base | small | medium
WHISPER_DEVICE=auto          # cpu on Windows unless NVIDIA cuBLAS + cuDNN are installed
```

| Story model | Size | Sees the photo | Notes |
|---|---|:---:|---|
| `qwen2.5:1.5b` | 1.0 GB | ❌ | smallest, simpler stories |
| **`qwen2.5:3b`** ⭐ default | 1.9 GB | ❌ | best Chinese for its size |
| `gemma3:4b` | 3.3 GB | ✅ | asks about what it sees |
| Gemini (online) | — | ✅ | needs internet + free key; photos go to Google |

</details>

<details>
<summary><b>📁 Project files</b></summary>

<br>

```
mm/
├─ 📄 README.md            this file
├─ 🟠 setup.bat            one-time setup
├─ 🟢 install_ollama.bat   installs Ollama + qwen2.5:3b
├─ 🔵 run.bat              start the app
├─ 🧪 check_setup.bat      checks everything is installed
├─ 🔧 dev.bat              developer mode (hot reload)
├─ 📷 test/                your own test photos (ignored by Git, never uploaded)
├─ 🖼️ docs/                README images
│
├─ backend/                         🐍 Python · FastAPI
│  ├─ requirements.txt · .env.example · download_models.py · test_pipeline.py
│  ├─ app/
│  │  ├─ main.py                    starts the server, serves frontend/dist
│  │  ├─ config.py · settings_store.py
│  │  ├─ models/                    SQLite database (memories, turns, story, film)
│  │  ├─ routes/                    upload · session · models · tiles · …
│  │  └─ services/
│  │     ├─ image_proc.py           photo restore + thumbnail         (Yang)
│  │     ├─ whisper_asr.py          speech → text, low-memory safe     (Logesh)
│  │     ├─ gemini_llm.py           questions + story (Ollama/Gemini)  (Vivek)
│  │     ├─ video_render.py         moving shots, transitions, film   (Huang)
│  │     ├─ music_gen.py            composes the nostalgic music
│  │     └─ tts.py · media_utils.py narrator voice · FFmpeg helpers
│  └─ storage/                      photos · audio · films · music · db.sqlite
│
└─ frontend/                        ⚛️ React 19 · Vite · Tailwind      (Praney)
   ├─ src/pages/       Home · NewMemory · Session · Weave · LanternWall · Models · MemoryCard
   ├─ src/components/  FilmPlayer · FamilyTV · MusicPicker · MemoryTile · Waveform …
   └─ dist/            built web page (made by setup.bat)
```

Live API docs while running: **http://localhost:8000/docs**

</details>

---

## ✅ Tested

**Real test run — 13 Dec 2026.** Four of our own photos (mountain road, group of friends, autumn park,
beach) from a local `test/` folder, answered **by voice in Mandarin**.

| Step | Result |
|---|:---:|
| Add photo + year / place / people, choose 國語 | ✅ |
| Voice answer 「這是我們跟朋友一起去山上玩的照片…」 → Whisper *small* (offline) | ✅ written down correctly |
| Follow-up question from qwen2.5:3b | ✅ 「那天山上風聲如何？」 |
| Story + mood | ✅ 「山中歡樂 · Mountain Joy」 · *joyful* |
| Memory films (voice · subtitles · transitions · music) | ✅ 4 films, 25–42 s |
| Lantern Wall · Family TV · memory card | ✅ |

| ⚡ Speed on the demo laptop (RTX 4060) | |
|---|---|
| follow-up question | **~3.5 s** |
| transcribe a 7-second answer | **~0.6 s** |
| film with 9 moving shots + 8 transitions | **44 s** long |

> [!CAUTION]
> On a computer **without a graphics card** it still works, but slowly — a question can take 1–2 minutes
> and a story several minutes. Use a GPU laptop for live demos.

**Known limits**
- 🗣️ Whisper understands Mandarin well, but Taiwanese and Hakka poorly — a helper can type those answers.
- 🔤 `qwen2.5:3b` sometimes mixes an English word into the Chinese story — press *Finish & weave* again for a new one.
- 👂 Whisper can mishear similar sounds (笑到 → 孝道) — correct it by typing if needed.
- 🩺 A memory aid for families and care centres — **not** a medical treatment.

---

## 🧯 Troubleshooting

| 😟 You see | 🤔 Why | ✅ Fix |
|---|---|---|
| `mkl_malloc: failed to allocate memory` · `paging file is too small` · `os error 112` | RAM or **C: drive** full | free 10–15 GB on C:, close big apps, restart `run.bat` |
| `[Errno 10048] only one usage of each socket address` | app already running | close the old black window, then `run.bat` |
| Blank page or `{"detail":"Not Found"}` | `frontend\dist` missing | install Node.js, run `setup.bat` |
| "Lantern couldn't hear any words" | silent recording | speak closer; check Windows mic; allow mic in Chrome |
| Mic button does nothing | browser blocked the mic | open exactly **http://localhost:8000** → 🔒 → allow Microphone |
| Story shows *sample* / *question bank* | Ollama not running | `ollama serve` + `ollama pull qwen2.5:3b`; AI Models page → ⚡ Test |
| `unexpected keyword argument 'metadata_errors'` | PyAV 19 too new for faster-whisper | `pip install "av<19"` (already pinned) |
| `ffmpeg is not recognized` | not on PATH | `winget install Gyan.FFmpeg`, open a **new** window |
| Chinese subtitles show boxes | font missing | `SUBTITLE_FONT=Microsoft JhengHei` in `.env` |
| Old design after an update | browser cache | **Ctrl + F5** |
| Start fresh before a demo | — | stop the app, delete `backend\storage\db.sqlite` and the files in `photos\ audio\ thumbs\ tiles\` |

---

## 🎞️ Demo materials

Kept outside the repo because the files are large (ask the team for a copy):

| File | What |
|---|---|
| 📊 `AI_Memory_Lantern_Final_Presentation.pptx` | final slides with speaker notes + test video |
| 🎥 `AI_Memory_Lantern_Real_Test_Recording.mp4` | 3½-minute screen recording of the real test |
| 🎙️ `AI_Memory_Lantern_Demo_VoiceOver.mp4` | guided demo with English voice-over |

---

## 👥 Team

| | Member | Part |
|:---:|---|---|
| 🟠 | **Vivek** (415410902) | AI questions + story (`gemini_llm.py`), integration |
| 🟢 | **Logesh** (415410904) | Speech recognition (`whisper_asr.py`) |
| 🟡 | **Praney** (415410908) | Frontend & user experience (React) |
| 🔵 | **楊証文 Yang Zheng-Wen** (412410034) | Photo processing (`image_proc.py`) |
| 🟤 | **黃士愷 Huang Shih-Kai** (413410026) | Backend API + film making (`video_render.py`) |

<p align="center">
  <b>🏮 Every old photo holds a story — let's keep it before it fades.</b><br>
  <sub>Made for families and day-care centres in Chiayi · USR: Co-Creating a Happy Life for Older Adults</sub>
</p>
