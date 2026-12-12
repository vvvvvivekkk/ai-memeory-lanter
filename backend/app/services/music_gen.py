"""
Nostalgic background music, composed by the computer itself.

Why generate music instead of downloading it?
  * free forever, no copyright problems, works offline
  * every track is made from simple maths: a "note" is a sine wave that
    fades out, a "piano" is several sine waves stacked together, and the
    "old-record" feeling comes from soft crackle + echo (reverb).

Four tracks are made the first time the app starts and saved to
storage/music/library/. Each one matches a story mood:

    nostalgic   -> harbour_memories   (warm piano, like an old film)
    bittersweet -> rainy_afternoon    (slow, gentle minor piano)
    joyful/proud-> temple_fair        (bright music box, pentatonic tune)
    peaceful    -> evening_lullaby    (soft waltz, music box + pad)

Any .mp3/.wav you drop into storage/music/ yourself (for example an old
Taiwanese song the grandparent loves) is also offered in the app.
"""
from __future__ import annotations

import logging
import subprocess
import threading
import wave
from pathlib import Path

import numpy as np

from app.config import MUSIC_DIR, FFMPEG_BIN

log = logging.getLogger("lantern.music")
SR = 44100
LIBRARY = MUSIC_DIR / "library"
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".ogg", ".flac")

TRACKS = {
    "harbour_memories": {"name": "Harbour Memories", "name_native": "港邊的回憶",
                         "feel": "warm piano · old-film feeling", "moods": ["nostalgic"]},
    "rainy_afternoon": {"name": "Rainy Afternoon", "name_native": "雨天的午後",
                        "feel": "slow gentle piano · a little sad", "moods": ["bittersweet"]},
    "temple_fair": {"name": "Temple Fair", "name_native": "廟口的熱鬧",
                    "feel": "bright music box · happy", "moods": ["joyful", "proud"]},
    "evening_lullaby": {"name": "Evening Lullaby", "name_native": "黃昏搖籃曲",
                        "feel": "soft waltz · calm", "moods": ["peaceful"]},
}
DEFAULT_TRACK = "harbour_memories"


# --------------------------------------------------------------- instruments
def _freq(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def _piano(midi: float, length: float, vel: float = 1.0) -> np.ndarray:
    """Soft felt piano: stacked harmonics, upper ones die faster."""
    n = int(SR * length)
    t = np.arange(n) / SR
    f = _freq(midi)
    out = np.zeros(n)
    for k in range(1, 9):
        fk = f * k * (1 + 0.0004 * k * k)            # slight stretch, like real strings
        if fk > SR / 2.2:
            break
        amp = 1.0 / (k ** 1.6)
        decay = np.exp(-t * (0.9 + 0.65 * k) * (1 + (midi - 60) / 60))
        out += amp * decay * np.sin(2 * np.pi * fk * t)
    attack = np.minimum(1, t / 0.006)
    release = np.minimum(1, (length - t) / 0.08)
    return out * attack * release * vel * 0.28


def _music_box(midi: float, length: float, vel: float = 1.0) -> np.ndarray:
    """Music box: a bright tine with a bell-like, slightly 'wrong' overtone."""
    n = int(SR * length)
    t = np.arange(n) / SR
    f = _freq(midi)
    out = (np.sin(2 * np.pi * f * t) * np.exp(-t * 2.2)
           + 0.35 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t * 4.0)
           + 0.18 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 9.0))
    attack = np.minimum(1, t / 0.002)
    release = np.minimum(1, (length - t) / 0.05)
    return out * attack * release * vel * 0.22


def _pad(midis, length: float, vel: float = 1.0) -> np.ndarray:
    """Warm string-like pad: detuned soft tones that swell in and out."""
    n = int(SR * length)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for m in midis:
        f = _freq(m)
        for det in (-0.12, 0.0, 0.12):                  # three slightly detuned voices
            ff = f * 2 ** (det / 12)
            out += np.sin(2 * np.pi * ff * t) + 0.25 * np.sin(2 * np.pi * 2 * ff * t)
    env = np.minimum(1, t / (length * 0.35)) * np.minimum(1, (length - t) / (length * 0.4))
    return out * env * vel * 0.018


# --------------------------------------------------------------- effects
def _lowpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    """Simple 1-pole low-pass via FFT shaping (gentle, cheap)."""
    nfft = 1 << (len(x) - 1).bit_length()           # power-of-two size = fast FFT
    X = np.fft.rfft(x, nfft)
    freqs = np.fft.rfftfreq(nfft, 1 / SR)
    X *= 1 / np.sqrt(1 + (freqs / cutoff) ** 2)
    return np.fft.irfft(X, nfft)[:len(x)]


def _highpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    """Remove low rumble that only muddies small laptop speakers."""
    nfft = 1 << (len(x) - 1).bit_length()
    X = np.fft.rfft(x, nfft)
    freqs = np.fft.rfftfreq(nfft, 1 / SR)
    X *= (freqs / cutoff) ** 2 / (1 + (freqs / cutoff) ** 2)
    return np.fft.irfft(X, nfft)[:len(x)]


def _reverb(x: np.ndarray, seconds: float = 2.4, wet: float = 0.32, seed: int = 7) -> np.ndarray:
    """Room echo: convolve with a fading cloud of noise."""
    rng = np.random.default_rng(seed)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * 6.5 / seconds)
    ir = _lowpass(ir, 4500)
    ir /= np.sqrt(np.sum(ir ** 2))
    size = len(x) + n
    nfft = 1 << (size - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)]
    return (1 - wet) * x + wet * y


def _vinyl(n: int, seed: int = 3) -> np.ndarray:
    """Old-record texture: faint hiss plus sparse soft crackles."""
    rng = np.random.default_rng(seed)
    hiss = _lowpass(rng.standard_normal(n), 3000) * 0.0025
    clicks = np.zeros(n)
    idx = rng.integers(0, n, size=int(n / SR * 9))
    clicks[idx] = rng.uniform(-1, 1, size=len(idx)) * rng.uniform(0.02, 0.07, size=len(idx))
    clicks = _lowpass(clicks, 2500)
    return hiss + clicks


# --------------------------------------------------------------- composer
CHORDS = {   # chord name -> midi notes (around middle C)
    "C": [48, 55, 60, 64, 67], "Cmaj7": [48, 55, 59, 64, 67], "Am": [45, 52, 57, 60, 64],
    "Am7": [45, 52, 55, 60, 64], "F": [41, 48, 53, 57, 60], "Fmaj7": [41, 48, 52, 57, 60],
    "G": [43, 50, 55, 59, 62], "Em": [40, 47, 52, 55, 59], "Dm": [38, 45, 50, 53, 57],
    "Dm7": [38, 45, 48, 53, 57], "E": [40, 47, 52, 56, 59], "Bb": [46, 53, 58, 62, 65],
    "Gsus": [43, 50, 55, 60, 62],
}


def _melody_notes(chord, scale, rng, beats, beat_s, low=67, high=81):
    """A gentle tune: chord tones on strong beats, small steps between."""
    tones = [m + 12 * o for m in chord for o in (1, 2) if low <= m + 12 * o <= high]
    pool = [m for m in scale if low <= m <= high]
    patterns = {4: [[2, 1, 1], [1, 1, 2], [3, 1], [2, 2], [4], [1.5, 0.5, 2]],
                3: [[2, 1], [1, 1, 1], [3], [1.5, 0.5, 1]]}[beats]
    rhythm = patterns[rng.integers(len(patterns))]
    notes, pos, prev = [], 0.0, None
    for i, dur in enumerate(rhythm):
        if i == 0 or prev is None:
            m = int(rng.choice(tones))
        else:
            near = [p for p in pool if 0 < abs(p - prev) <= 4]
            m = int(rng.choice(near)) if near and rng.random() < 0.7 else int(rng.choice(tones))
        notes.append((pos * beat_s, m, dur * beat_s))
        prev, pos = m, pos + dur
    return notes


def _compose(spec: dict, seconds: float) -> np.ndarray:
    rng = np.random.default_rng(spec["seed"])
    beat = 60 / spec["bpm"]
    bar = beat * spec["beats"]
    n_bars = int(seconds / bar)
    total = int(SR * (n_bars * bar + 4))
    mix = np.zeros(total)

    def add(sig, start):
        i = int(start * SR)
        j = min(total, i + len(sig))
        mix[i:j] += sig[: j - i]

    lead = _piano if spec["lead"] == "piano" else _music_box
    for b in range(n_bars):
        name = spec["prog"][b % len(spec["prog"])]
        chord = CHORDS[name]
        t0 = b * bar
        add(_pad(chord[1:4], bar + 1.0, spec["pad"]), t0)
        # bass note + arpeggio
        add(_piano(chord[0], bar * 1.2, 0.75), t0)
        arp = chord[1:] + chord[2:4][::-1]
        steps = spec["beats"] * 2
        for s in range(steps):
            if spec["arp_skip"] and s % 2 == 1 and rng.random() < spec["arp_skip"]:
                continue
            m = arp[s % len(arp)]
            add(_piano(m, beat * 2.5, 0.42 + 0.08 * rng.random()), t0 + s * beat / 2 + rng.uniform(0, 0.012))
        # melody (rests every 4th bar so it breathes)
        if b % 4 != 3 and b >= spec.get("intro_bars", 2):
            for (dt, m, d) in _melody_notes(chord, spec["scale"], rng, spec["beats"], beat):
                add(lead(m, d + 1.2, 0.85 + 0.1 * rng.random()), t0 + dt)
    # final chord to close
    end = n_bars * bar
    for m in CHORDS[spec["prog"][0]]:
        add(_piano(m, 3.5, 0.5), end)

    mix = _reverb(mix, wet=spec["reverb"], seed=spec["seed"])
    mix = _lowpass(mix, spec["tone"])           # softer top = "older" sound
    mix = _highpass(mix, 90)
    mix += _vinyl(len(mix), spec["seed"]) * spec["vinyl"]
    mix /= (np.max(np.abs(mix)) + 1e-9)
    fade = np.minimum(1, np.arange(len(mix)) / (SR * 2.0)) * np.minimum(1, (len(mix) - np.arange(len(mix))) / (SR * 3.5))
    return mix * fade * 0.85


C_MAJ = [55, 57, 59, 60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84]
C_PENTA = [55, 57, 60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84]
A_MIN = [57, 59, 60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81]
F_MAJ = [57, 58, 60, 62, 64, 65, 67, 69, 70, 72, 74, 76, 77, 79, 81]

SPECS = {
    "harbour_memories": dict(seed=11, bpm=66, beats=4, prog=["Cmaj7", "Am7", "Fmaj7", "G", "C", "Em", "Fmaj7", "Gsus"],
                             scale=C_MAJ, lead="piano", pad=1.0, arp_skip=0.0, reverb=0.34, tone=5200, vinyl=1.0),
    "rainy_afternoon": dict(seed=23, bpm=58, beats=4, prog=["Am", "F", "C", "G", "Dm7", "Am", "E", "Am"],
                            scale=A_MIN, lead="piano", pad=1.2, arp_skip=0.5, reverb=0.40, tone=4200, vinyl=0.8),
    "temple_fair": dict(seed=37, bpm=86, beats=4, prog=["C", "G", "Am", "F", "C", "F", "G", "C"],
                        scale=C_PENTA, lead="box", pad=0.7, arp_skip=0.0, reverb=0.28, tone=7000, vinyl=0.6),
    "evening_lullaby": dict(seed=41, bpm=76, beats=3, prog=["F", "Dm", "Bb", "C", "F", "Dm", "Bb", "C"],
                            scale=F_MAJ, lead="box", pad=1.1, arp_skip=0.3, reverb=0.42, tone=4800, vinyl=0.7,
                            intro_bars=4),
}


def _write_wav(path: Path, x: np.ndarray):
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def _track_file(tid: str) -> Path | None:
    for ext in (".mp3", ".wav"):
        p = LIBRARY / f"{tid}{ext}"
        if p.exists() and p.stat().st_size > 10000:
            return p
    return None


_lock = threading.Lock()


def ensure_library(seconds: float = 96) -> None:
    """Make any missing tracks (takes a few seconds, only the first time)."""
    with _lock:
        LIBRARY.mkdir(parents=True, exist_ok=True)
        for tid, spec in SPECS.items():
            if _track_file(tid):
                continue
            log.info("composing music: %s", tid)
            wav = LIBRARY / f"{tid}.wav"
            _write_wav(wav, _compose(spec, seconds))
            mp3 = LIBRARY / f"{tid}.mp3"
            try:
                subprocess.run([FFMPEG_BIN, "-y", "-loglevel", "error", "-i", str(wav), "-ac", "2",
                                "-b:a", "160k", str(mp3)], check=True, timeout=120)
                wav.unlink(missing_ok=True)
            except Exception as e:                 # no ffmpeg -> keep the wav, it still works
                log.warning("mp3 encode skipped: %s", e)
                mp3.unlink(missing_ok=True)


def ensure_library_async():
    threading.Thread(target=lambda: _safe(ensure_library), daemon=True).start()


def _safe(fn):
    try:
        fn()
    except Exception as e:
        log.warning("music generation failed: %s", e)


def list_tracks() -> list[dict]:
    """Built-in tracks first, then the family's own songs from storage/music/."""
    out = []
    for tid, meta in TRACKS.items():
        p = _track_file(tid)
        out.append({"id": tid, **meta, "builtin": True, "ready": bool(p),
                    "url": f"/files/music/library/{p.name}" if p else None})
    for p in sorted(MUSIC_DIR.iterdir()):
        if p.is_file() and p.suffix.lower() in AUDIO_EXT:
            out.append({"id": f"file:{p.name}", "name": p.stem, "name_native": p.stem,
                        "feel": "your own song", "moods": [], "builtin": False, "ready": True,
                        "url": f"/files/music/{p.name}"})
    return out


def resolve(choice: str | None, mood: str | None) -> tuple[Path | None, str | None]:
    """
    choice: "auto" (pick by story mood) | "off" | a built-in id | "file:<name>"
    Returns (path, track_id).
    """
    choice = (choice or "auto").strip()
    if choice == "off":
        return None, None
    if choice.startswith("file:"):
        p = MUSIC_DIR / Path(choice[5:]).name
        return (p, choice) if p.exists() else (None, None)
    if choice == "auto":
        mood = (mood or "nostalgic").lower()
        choice = next((tid for tid, m in TRACKS.items() if mood in m["moods"]), DEFAULT_TRACK)
    if choice not in TRACKS:
        choice = DEFAULT_TRACK
    p = _track_file(choice)
    if not p:
        try:
            ensure_library()
        except Exception as e:
            log.warning("music generation failed: %s", e)
        p = _track_file(choice)
    return (p, choice) if p else (None, None)


def label(track_id: str | None) -> str | None:
    if not track_id:
        return None
    if track_id in TRACKS:
        return f"{TRACKS[track_id]['name_native']} · {TRACKS[track_id]['name']}"
    return track_id.replace("file:", "")
