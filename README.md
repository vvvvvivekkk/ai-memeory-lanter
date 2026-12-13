# 🏮 AI Memory Lantern · 回憶燈籠

**Turning old family photos and an elder's own voice into a memory film — 100% on one laptop.**

Group 5 · CCU *Introduction to Multimedia Technology* (115-1) · Prof. 江振國
Vivek · Logesh · Praney · Yang Zheng-Wen · Huang Shih-Kai

**Code:** https://github.com/vvvvvivekkk/ai-memeory-lanter
**Status (Dec 2026):** working end to end — tested with real photos, Mandarin voice answers, Whisper, Qwen2.5-3B and FFmpeg (see [§ 9 Tested](#9-tested)).

---

## 1. What it does

1. A family member uploads an **old photo** (plus year / place / people if they know them).
2. **Lantern** (an AI companion) asks the elder gentle questions, out loud, one at a time.
3. The elder **answers by speaking** — Whisper turns speech into text (or a helper can type).
4. A local AI (**Ollama · qwen2.5:3b**) writes a short **memory story** in Chinese + English.
5. FFmpeg makes a **memory film**: moving camera across the photo, soft transitions, the elder's
   real voice with subtitles, an AI narrator, nostalgic music and an ending card.
6. Everything is saved on the **Lantern Wall** — watch, download, print a memory card, or play all
   films in **Family TV** mode.

No cloud, no accounts, no API keys needed. Family photos never leave the computer.

---

## 2. What you need

### Computer
| | Minimum | Our demo laptop |
|---|---|---|
| OS | Windows 10 / 11 | Windows 11 (ASUS ROG Strix G16) |
| RAM | 8 GB | 16 GB |
| Free disk on **C:** | **15 GB** (models + Windows needs room for its page file) | — |
| GPU | not required | RTX 4060 8 GB (Ollama uses it automatically) |
| Microphone | built-in is fine | — |

> ⚠️ **Keep at least 10–15 GB free on C:**. When C: is full Windows cannot grow its page file,
> and Whisper fails with `mkl_malloc: failed to allocate memory`.

### Software (all free)
| Software | Version | Why | Get it |
|---|---|---|---|
| **Python** | 3.11 or 3.12 | runs the backend | https://www.python.org/downloads/ — tick **"Add python.exe to PATH"** |
| **FFmpeg** | any recent | audio conversion + making the film | `winget install Gyan.FFmpeg` (setup.bat does this) |
| **Ollama** | latest | the local story AI | `install_ollama.bat` or https://ollama.com/download |
| **Node.js** | 20 LTS or newer | builds the web page (`setup.bat` needs it) | https://nodejs.org |
| Git | any | only to download the code with `git clone` | https://git-scm.com |
| Chrome / Edge | latest | to use the app (mic works on `localhost`) | — |

### Downloaded once (automatic)
| File | Size | Where it goes |
|---|---|---|
| Python packages (`backend/requirements.txt`) | ~1 GB | `backend/venv/` |
| Whisper **small** speech model | ~460 MB | `C:\Users\<you>\.cache\huggingface\` |
| Ollama **qwen2.5:3b** story model | ~1.9 GB | `C:\Users\<you>\.ollama\models\` |
| Music (4 tracks, composed by the app) | ~8 MB | `backend/storage/music/library/` (made automatically on first start) |
| Frontend | — | `frontend/dist/` (built by `setup.bat`; not stored on GitHub) |

---

## 3. Get the code

**Option A — Git** (in Command Prompt):
```bat
cd /d D:\
git clone https://github.com/vvvvvivekkk/ai-memeory-lanter.git
cd ai-memeory-lanter
```
**Option B — ZIP:** on the GitHub page click **Code → Download ZIP**, then unzip it (for example to `D:\Viv\mm`).

> In this README, *project folder* means the folder that contains `README.md` and `run.bat`
> (for example `D:\Viv\mm` on our demo laptop). Avoid folders with spaces or Chinese characters in the path.

---

## 4. Start the project — the easy way (double-click)

Do steps 1–2 **once**, then step 3 every time.

| Step | Double-click | What happens | Time |
|---|---|---|---|
| 1 | **`setup.bat`** | finds Python, installs FFmpeg, creates `backend\venv`, installs packages, downloads Whisper, builds the frontend | 5–15 min |
| 2 | **`install_ollama.bat`** | installs Ollama and downloads `qwen2.5:3b` (1.9 GB) | 5–20 min |
| 3 | **`run.bat`** | starts Ollama + the app, opens **http://localhost:8000** | ~20 s |

Keep the black **run.bat** window open while you use the app. Close it to stop the app.

---

## 5. Start the project — manually (step by step)

Use this if a `.bat` file fails, or if you want to see exactly what happens.
Open **Command Prompt** (press `Win`, type `cmd`, Enter) and run these commands one by one.

### 5.1 One-time setup
```bat
:: 1. go to the project folder (change this to where YOUR copy is)
cd /d D:\Viv\mm

:: 2. check the tools are installed (each should print a version)
python --version
ffmpeg -version
ollama --version
node --version

:: 3. create the Python virtual environment (a private folder for this project's packages)
cd backend
python -m venv venv

:: 4. switch into it  (your prompt now starts with "(venv)")
venv\Scripts\activate

:: 5. install the Python packages
python -m pip install --upgrade pip
pip install -r requirements.txt

:: 6. create your settings file
copy .env.example .env

:: 7. download the Whisper speech model (~460 MB)
python download_models.py

:: 8. download the story AI model (~1.9 GB)
ollama pull qwen2.5:3b
```

### 5.2 Every time you start
**Window 1 — the story AI** (skip if the Ollama llama icon is already in the taskbar tray):
```bat
ollama serve
```

**Window 2 — the app:**
```bat
cd /d D:\Viv\mm\backend
venv\Scripts\activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Wait for these lines:
```
[whisper] Loaded 'small' on cpu
Uvicorn running on http://0.0.0.0:8000
[llm] Ollama qwen2.5:3b loaded and ready
```
Then open **http://localhost:8000** in Chrome. Stop the app with **Ctrl + C**.

### 5.3 Build the web page (first time, and after you change frontend code)
```bat
cd /d D:\Viv\mm\frontend
npm install
npm run build        :: makes frontend\dist, which the backend serves
```
For live editing use **`dev.bat`** (backend auto-reload on :8000 + Vite on http://localhost:5173).

---

## 6. How to use it (demo flow, ~3 minutes)

1. **Home → ✨ Start a memory**
2. Drop a photo, fill in **year / place / people** (the AI uses these — it cannot see the photo
   with qwen2.5:3b), choose 國語 / 台語 / 客語 → **Start talking with Lantern**
3. Lantern asks a question (read aloud). Tap the **orange mic** (or press **Space**), speak
   ~20 cm from the laptop, tap **stop**. Your words appear with a green *whisper* tag.
   No mic / noisy room? Use **⌨️ Type instead**.
4. After 2–3 answers → **✨ Finish & weave memory**. The story types itself, then the film
   is made (≈30–60 s) and opens like a cinema curtain.
5. Change **🎞️ Film look** (warm / old photo / clean) or **🎵 Music** — the film is re-made.
6. **🖨 Memory card** prints an A4 page. **🏮 Lantern Wall → 📺 Family TV** plays every film.

Extras: **A+** = bigger text for elders · **🎵 on** = soft music while talking (pauses while
recording) · **⛶ Theater** = big film · chapter buttons jump to *Title / Their voice / Story / End*.

---

## 7. Settings

Most settings are on the **AI Models** page in the app (saved to `backend/storage/settings.json`):
story AI provider + model, Whisper size, narrator voice, music, film look, questions per session.

Start-up defaults live in **`backend/.env`** (copied from `.env.example`):

```ini
LLM_PROVIDER=auto            # auto | ollama | gemini | none
OLLAMA_MODEL=qwen2.5:3b      # or gemma3:4b (3.3 GB, can "see" the photo)
GEMINI_API_KEY=              # optional online alternative: https://aistudio.google.com/apikey
WHISPER_MODEL=small          # tiny | base | small | medium  (bigger = more accurate, more RAM)
WHISPER_DEVICE=auto          # cpu on Windows unless you installed NVIDIA cuBLAS + cuDNN
```
Restart `run.bat` after editing `.env`.

**Story AI options**

| Model | Size | Sees the photo | Notes |
|---|---|---|---|
| `qwen2.5:1.5b` | 1.0 GB | ✗ | smallest, simpler stories |
| **`qwen2.5:3b`** (default) | 1.9 GB | ✗ | best Chinese for its size |
| `gemma3:4b` | 3.3 GB | ✓ | asks about clothes / places it sees |
| Gemini (online) | 0 | ✓ | needs internet + free key; photos go to Google |

With a text-only model Lantern never guesses what is in the photo: the first question is a
generic opener (「這張照片裡有誰呢？」) and any question that invents a relative
(阿嬤, 阿姨, 兒子…) the elder never mentioned is thrown away.

---

## 8. Project files

```
mm/
├─ README.md               ← this file
├─ setup.bat               ← one-time setup (Python packages, FFmpeg, Whisper, frontend build)
├─ install_ollama.bat      ← installs Ollama + qwen2.5:3b
├─ run.bat                 ← start the app (starts Ollama too)
├─ dev.bat                 ← developer mode with hot reload
├─ check_setup.bat         ← checks that everything needed is installed
├─ test/                   ← your own test photos (ignored by Git, never uploaded)
│
├─ backend/                         Python · FastAPI
│  ├─ requirements.txt              packages to pip install
│  ├─ .env.example → .env           start-up settings
│  ├─ download_models.py            pre-downloads Whisper
│  ├─ test_pipeline.py              quick API test
│  ├─ app/
│  │  ├─ main.py                    starts the server, serves frontend/dist
│  │  ├─ config.py                  reads .env
│  │  ├─ settings_store.py          settings changed from the AI Models page
│  │  ├─ models/db.py, schemas.py   SQLite database (memories, turns, story, film)
│  │  ├─ routes/
│  │  │  ├─ upload.py               POST /api/upload            photo + details
│  │  │  ├─ session.py              POST /api/memory/{id}/question | answer | weave | film
│  │  │  ├─ models.py               GET/POST /api/models…, GET /api/music
│  │  │  └─ tiles.py                GET /api/tiles, GET/DELETE /api/tile/{id}
│  │  └─ services/
│  │     ├─ image_proc.py           photo restore + thumbnail        (Yang)
│  │     ├─ whisper_asr.py          speech → text, low-memory safe    (Logesh)
│  │     ├─ gemini_llm.py           questions + story (Ollama/Gemini) (Vivek)
│  │     ├─ tts.py                  narrator voice (edge-tts)
│  │     ├─ music_gen.py            composes the nostalgic music
│  │     ├─ video_render.py         moving shots, transitions, film  (Huang)
│  │     └─ media_utils.py          FFmpeg helpers
│  └─ storage/                      everything the app saves
│     ├─ photos/ audio/ thumbs/ tiles/   uploads, recordings, films
│     ├─ music/library/             built-in music · put your own .mp3 in music/
│     ├─ db.sqlite                  the database (created on first run)
│     └─ settings.json              AI Models page choices
│
└─ frontend/                        React 19 · Vite · Tailwind          (Praney)
   ├─ src/pages/   Home, NewMemory, Session, Weave, LanternWall, Models, MemoryCard
   ├─ src/components/   FilmPlayer, FamilyTV, MusicPicker, MemoryTile, Waveform, …
   └─ dist/        built website served by the backend (made by setup.bat / npm run build)
```

API documentation (live, while running): **http://localhost:8000/docs**

---

## 9. Tested

**Real test run — 13 Dec 2026.** We used 4 of our own photos (mountain road, group of friends,
autumn park, beach) from a local `test/` folder and answered Lantern **by voice in Mandarin**.

| Step | Result |
|---|---|
| Add photo + year / place / people, choose 國語 | ✅ |
| Voice answer 「這是我們跟朋友一起去山上玩的照片…」 | ✅ Whisper *small* wrote it down correctly (offline) |
| Follow-up question from Qwen2.5-3B | ✅ 「那天山上風聲如何？」 |
| Story | ✅ 「山中歡樂 · Mountain Joy」, mood *joyful* |
| Memory films | ✅ 4 films, 25–42 s, with voice, subtitles, transitions, music |
| Lantern Wall · Family TV · memory card | ✅ all 4 memories shown and played |

**Speed** (on the demo laptop with an RTX 4060): about **3.5 s** per follow-up question,
**0.6 s** to transcribe a 7-second answer, a **44 s** film with 9 moving shots and 8 transitions.
On a computer **without a graphics card** everything still works but is much slower
(a question can take 1–2 minutes and a story several minutes) — use a GPU laptop for live demos.

**Known limits**
- Whisper understands Mandarin well, but Taiwanese and Hakka poorly — a helper can type those answers.
- `qwen2.5:3b` cannot see the photo, and it sometimes mixes an English word into the Chinese story.
  Press *Finish & weave* again for a new story, or use `gemma3:4b` (sees the photo, 3.3 GB).
- Whisper can mishear similar-sounding words (e.g. 笑到 → 孝道) — fix the text by typing if needed.
- A memory aid for families and care centres — **not** a medical treatment.

---

## 10. Troubleshooting

| You see | Why | Fix |
|---|---|---|
| `Answer failed` / `mkl_malloc: failed to allocate memory` / `paging file is too small` | RAM full **or C: drive full** | Free 10–15 GB on C: (Settings → System → Storage → Temporary files), close training scripts / big apps, restart `run.bat`. The app also falls back to a smaller Whisper model automatically. |
| `not enough space on the disk (os error 112)` | C: full | same as above |
| `[Errno 10048] … only one usage of each socket address` | the app is already running in another window | close the old black window (shows `GET /api/…` lines), then `run.bat` |
| "Lantern couldn't hear any words" | recording was silent | speak louder / closer; check Windows mic (Settings → Sound → Input); allow mic in Chrome |
| Mic button does nothing | browser blocked the mic | open exactly **http://localhost:8000** (not the IP); click the 🔒 icon → allow Microphone |
| Story AI shows *sample* / *question bank* | Ollama not running or no model | run `ollama serve` and `ollama pull qwen2.5:3b`; AI Models page → ⚡ Test |
| Questions mention people who aren't there | old version | update to this version (text-only models now use generic questions) |
| Film takes long | CPU is doing ~8 moving shots | normal: 30–60 s. Choose film look *clean* for a bit faster |
| Chinese subtitles show boxes | font missing | `SUBTITLE_FONT=Microsoft JhengHei` in `.env` |
| `ffmpeg is not recognized` | FFmpeg not on PATH | `winget install Gyan.FFmpeg`, then open a **new** window; or set `FFMPEG_BIN=` in `.env` |
| Old design after an update | browser cache | press **Ctrl + F5** |
| Blank page or `{"detail":"Not Found"}` at localhost:8000 | `frontend\dist` missing (fresh GitHub copy) | install Node.js, then run `setup.bat` (or `npm install` + `npm run build` in `frontend`) |
| `decode_audio … unexpected keyword argument 'metadata_errors'` | PyAV 19 is too new for faster-whisper 1.2 | `pip install "av<19"` (already pinned in `requirements.txt`) |
| Start fresh before the demo | — | stop the app, delete `backend\storage\db.sqlite` and the files in `photos\ audio\ thumbs\ tiles\` |

Run **`check_setup.bat`** any time — it checks Python, FFmpeg, Ollama + model, packages,
Whisper, free disk space and whether port 8000 is free, and tells you what to fix.

---

## 11. Demo materials

Kept outside the repo because the files are large (ask the team for a copy):
- `AI_Memory_Lantern_Final_Presentation.pptx` — final slides with speaker notes and the test video inside
- `AI_Memory_Lantern_Real_Test_Recording.mp4` — 3½-minute screen recording of the real test run
- `AI_Memory_Lantern_Demo_VoiceOver.mp4` — guided demo with English voice-over

---

## 12. Team

| Member | Part |
|---|---|
| Vivek | AI questions + story (`gemini_llm.py`), system integration |
| Logesh | Speech recognition (`whisper_asr.py`) |
| Praney | Frontend (React) |
| Yang Zheng-Wen | Photo processing (`image_proc.py`) |
| Huang Shih-Kai | Backend API + film making (`video_render.py`) |

USR connection: designed for families and day-care centres in Chiayi to support reminiscence
activities with older adults — private, offline and free.
