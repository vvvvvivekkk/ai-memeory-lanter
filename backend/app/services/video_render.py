"""
Memory film renderer — a small documentary made from one photo.

Owner: Huang Shih-Kai

How it works (in plain words)
-----------------------------
A film is a list of SHOTS. Every shot is the same old photo, but "filmed"
with a different slow camera move, like a documentary:

    zoom in · zoom out · pan left · pan right · tilt up · push towards faces

Shots are joined with soft TRANSITIONS (cross-fade, slide, circle-open …)
instead of hard cuts. The film has up to five chapters:

    1. Title card     blurred photo + title + year/place
    2. Their voice    the elder's own recorded answers + subtitles
    3. The story      AI narrator reads the story (or the story text with music)
    4. End card       "Forever remembered"

The sound is laid on top afterwards: the elder's voice (cleaned up and
levelled), the narrator, and background music that gets quieter whenever
someone speaks ("ducking"). Finally a film LOOK is applied:
warm (default), sepia (old photo) or clean.

Tools: OpenCV/Pillow draw the still frames, FFmpeg does everything that moves.
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Dict, List

import cv2
from PIL import Image, ImageDraw, ImageFont

from app.config import FFMPEG_BIN, KEN_BURNS, SUBTITLE_FONT
from app.services.media_utils import probe_duration

FPS = 25
W, H = 1280, 720
T = 0.9                       # transition length (seconds)
VIDEO = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", str(FPS)]

TRANSITIONS = ["circleopen", "fade", "smoothleft", "dissolve", "smoothup", "fadeblack", "radial", "smoothright"]
MOTIONS = ["zoom_in", "pan_right", "zoom_out", "rise", "pan_left", "push_face"]

LOOKS = {
    "warm": "eq=saturation=0.94:contrast=1.04,colorbalance=rs=0.05:gs=0.015:bs=-0.05:rm=0.03:bm=-0.03,"
            "vignette=angle=PI/5,noise=alls=4:allf=t",
    "sepia": "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131,eq=contrast=1.05,"
             "vignette=angle=PI/4,noise=alls=8:allf=t",
    "clean": "null",
}

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msjhbd.ttc", r"C:\Windows\Fonts\msjh.ttc", r"C:\Windows\Fonts\msyh.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
    "/System/Library/Fonts/PingFang.ttc",
]


def _font(size):
    for f in FONT_CANDIDATES:
        if Path(f).exists():
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _run(cmd, cwd):
    r = subprocess.run([str(c) for c in cmd], cwd=str(cwd), capture_output=True, text=True, timeout=1200)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {r.stderr[-1200:]}")


# ================================================================ still frames
def _read(photo: Path):
    img = cv2.imread(str(photo))
    if img is None:
        raise ValueError(f"Cannot read photo {photo}")
    return img


def _cover(img, w, h, y_bias=0.5):
    """Resize so the image fills w×h, crop the rest (y_bias<0.5 keeps more of the top = faces)."""
    ih, iw = img.shape[:2]
    s = max(w / iw, h / ih)
    r = cv2.resize(img, (int(iw * s) + 2, int(ih * s) + 2), interpolation=cv2.INTER_CUBIC)
    y = int((r.shape[0] - h) * y_bias)
    x = (r.shape[1] - w) // 2
    return r[y:y + h, x:x + w]


def make_canvas(photo: Path, out: Path, w: int = 1920, h: int = 1080, darken: float = 0.45) -> None:
    """Whole photo centred on a blurred, darkened copy of itself (no black bars)."""
    img = _read(photo)
    ih, iw = img.shape[:2]
    bg = cv2.GaussianBlur(_cover(img, w, h), (0, 0), 35)
    bg = (bg * darken).astype("uint8")
    s2 = min(w * 0.9 / iw, h * 0.9 / ih)
    fg = cv2.resize(img, (int(iw * s2), int(ih * s2)), interpolation=cv2.INTER_AREA)
    fy, fx = (h - fg.shape[0]) // 2, (w - fg.shape[1]) // 2
    # soft shadow under the photo
    sh = bg.copy()
    cv2.rectangle(sh, (fx + 14, fy + 18), (fx + fg.shape[1] + 14, fy + fg.shape[0] + 18), (0, 0, 0), -1)
    bg = cv2.addWeighted(cv2.GaussianBlur(sh, (0, 0), 18), 0.55, bg, 0.45, 0)
    bg[fy:fy + fg.shape[0], fx:fx + fg.shape[1]] = fg
    cv2.imwrite(str(out), bg, [cv2.IMWRITE_JPEG_QUALITY, 93])


def make_fill(photo: Path, out: Path, w: int = 1920, h: int = 1080) -> None:
    """Photo filling the whole frame — for close-up pans across the picture."""
    cv2.imwrite(str(out), _cover(_read(photo), w, h, y_bias=0.32), [cv2.IMWRITE_JPEG_QUALITY, 93])


def _card(photo: Path, out: Path, lines, darken=0.36, lantern_y=250):
    src = _read(photo)
    bg = cv2.GaussianBlur(_cover(src, 1920, 1080), (0, 0), 45)
    bg = (bg * darken).astype("uint8")
    img = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(img)
    cx = 960
    # glowing lantern
    for r, col in ((60, (249, 115, 22, 40)), (44, (249, 115, 22, 80))):
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse([cx - r, lantern_y + 34 - r, cx + r, lantern_y + 34 + r], fill=col)
        img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 34, lantern_y, cx + 34, lantern_y + 68], fill=(234, 88, 12))
    d.ellipse([cx - 22, lantern_y + 12, cx + 22, lantern_y + 56], fill=(251, 146, 60))
    d.ellipse([cx - 10, lantern_y + 24, cx + 10, lantern_y + 44], fill=(254, 215, 170))
    for text, y, size, fill in lines:
        if not text:
            continue
        f = _font(size)
        box = d.textbbox((0, 0), text, font=f)
        d.text((cx - (box[2] - box[0]) / 2, y), text, font=f, fill=fill)
    img.save(out, quality=93)


def make_title_card(photo: Path, out: Path, title: str, title_native: str, meta: str) -> None:
    _card(photo, out, [
        (title_native, 370, 96, (255, 250, 242)),
        (title, 500 if title_native else 400, 52, (253, 186, 116)),
        ("———", 585, 30, (249, 115, 22)),
        (meta, 640, 40, (255, 250, 242)),
        ("AI Memory Lantern · 回憶燈籠", 960, 28, (253, 186, 116)),
    ])


def make_end_card(photo: Path, out: Path, title_native: str, meta: str) -> None:
    _card(photo, out, [
        ("永遠記得", 380, 104, (255, 250, 242)),
        ("Forever remembered", 520, 50, (253, 186, 116)),
        (f"「{title_native}」" if title_native else "", 640, 40, (255, 250, 242)),
        (meta, 710, 34, (254, 215, 170)),
        ("Made with love · AI Memory Lantern", 960, 28, (253, 186, 116)),
    ], darken=0.3, lantern_y=240)


# ================================================================ subtitles
def _srt_time(sec):
    ms = int(round(max(sec, 0) * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(cues: List[Dict], path: Path):
    with open(path, "w", encoding="utf-8") as f:
        for i, c in enumerate(cues, 1):
            f.write(f"{i}\n{_srt_time(c['start'])} --> {_srt_time(c['end'])}\n{c['text'].strip()}\n\n")


def _sub_filter(srt_name):
    style = (f"FontName={SUBTITLE_FONT},Fontsize=22,PrimaryColour=&H00F2FAFF,OutlineColour=&H00101830,"
             f"BackColour=&H90000000,BorderStyle=1,Outline=2,Shadow=1,MarginV=34")
    return f"subtitles={srt_name}:force_style='{style}'"


# ================================================================ camera moves
def _motion_filter(motion: str, frames: int) -> str:
    """zoompan expression for one shot. 'p' is eased progress 0→1 (slow start, slow end)."""
    if not KEN_BURNS:
        return f"scale={W}:{H}"
    n = max(frames - 1, 1)
    p = f"((1-cos(PI*on/{n}))/2)"
    Z = 1.16
    cx, cy = "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
    z, x, y = f"{Z}", cx, cy
    if motion == "zoom_in":
        z = f"1+{Z - 1}*{p}"
    elif motion == "zoom_out":
        z = f"{Z}-{Z - 1}*{p}"
    elif motion == "pan_right":
        x = f"(iw-iw/zoom)*{p}"
    elif motion == "pan_left":
        x = f"(iw-iw/zoom)*(1-{p})"
    elif motion == "rise":
        y = f"(ih-ih/zoom)*(1-{p})"
    elif motion == "push_face":
        z = f"1.04+0.2*{p}"
        y = "(ih-ih/zoom)*0.28"
    return (f"scale=2560:1440:flags=lanczos,zoompan=z='{z}':x='{x}':y='{y}':d=1:"
            f"s={W}x{H}:fps={FPS},setsar=1")


def _shot(still: Path, duration: float, motion: str, out: Path, work: Path):
    frames = int(round(duration * FPS))
    _run([FFMPEG_BIN, "-y", "-loop", "1", "-framerate", FPS, "-i", still.name,
          "-vf", _motion_filter(motion, frames) + ",format=yuv420p",
          "-frames:v", frames, *VIDEO, "-an", out.name], work)


def _join_audio(clips: List[Path], out: Path, gap=0.6):
    """Concatenate the elder's answer clips with short pauses. Returns list of start offsets."""
    offsets, t = [], 0.0
    inputs, labels = [], []
    for i, c in enumerate(clips):
        offsets.append(t)
        t += probe_duration(c) + gap
        inputs += ["-i", str(Path(c).resolve())]
        labels.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,apad=pad_dur={gap}[a{i}]")
    filt = ";".join(labels) + ";" + "".join(f"[a{i}]" for i in range(len(clips))) + \
        f"concat=n={len(clips)}:v=0:a=1[out]"
    _run([FFMPEG_BIN, "-y", *inputs, "-filter_complex", filt, "-map", "[out]", str(out.resolve())], out.parent)
    return offsets


def _split(section_len: float, target=5.5) -> List[float]:
    n = max(1, round(section_len / target))
    return [section_len / n] * n


# ================================================================ main entry
def render_film(photo: Path, voice_clips: List[Dict], narration: Path | None, story_lines: List[str],
                title: str, title_native: str, meta: str, output: Path,
                music: Path | None = None, music_volume: float = 0.16, look: str = "warm") -> dict:
    """
    voice_clips: [{"path": Path, "cues": [...] (times relative to the clip)}]
    Returns {"duration_seconds", "size_bytes", "chapters", "music", "shots", "transitions", "look"}
    """
    from app.services.gemini_llm import spread_lines

    work = output.parent
    stem = output.stem
    st = {k: work / f"{stem}_{k}.jpg" for k in ("canvas", "fill", "title", "end")}
    make_canvas(photo, st["canvas"])
    make_fill(photo, st["fill"])
    make_title_card(photo, st["title"], title, title_native, meta)
    make_end_card(photo, st["end"], title_native, meta)
    temp: List[Path] = list(st.values())

    # ---------- plan the timeline: list of shots with their "effective" length
    shots: List[Dict] = []          # {still, e, motion}
    cues: List[Dict] = []
    speech: List[tuple] = []        # (start, end) when someone talks → music ducks
    audio_tracks: List[Dict] = []   # {path, at, kind}
    chapters: List[str] = []
    mi = 0                          # motion index

    def section(length, stills_cycle):
        nonlocal mi
        start = sum(s["e"] for s in shots)
        for i, e in enumerate(_split(length)):
            shots.append({"still": stills_cycle[i % len(stills_cycle)], "e": e, "motion": MOTIONS[mi % len(MOTIONS)]})
            mi += 1
        return start

    marks: List[Dict] = []

    def chapter(name, start):
        chapters.append(name)
        marks.append({"name": name, "start": round(start, 2)})

    chapter("title", section(4.2, [st["title"]])); shots[-1]["motion"] = "zoom_in"

    clips = [c for c in voice_clips if c.get("path") and Path(c["path"]).exists()]
    if clips:
        joined = work / f"{stem}_voice.wav"
        offsets = _join_audio([c["path"] for c in clips], joined)
        temp.append(joined)
        dv = probe_duration(joined)
        start = section(0.5 + dv + 0.5, [st["canvas"], st["fill"]])
        at = start + 0.5
        audio_tracks.append({"path": joined, "at": at, "kind": "voice"})
        speech.append((at, at + dv))
        for off, c in zip(offsets, clips):
            cues += [{"start": q["start"] + off + at, "end": q["end"] + off + at, "text": q["text"]} for q in c["cues"]]
        chapter("voice", start)

    if narration and Path(narration).exists():
        dn = probe_duration(narration)
        start = section(0.6 + dn + 0.9, [st["fill"], st["canvas"]])
        at = start + 0.6
        audio_tracks.append({"path": Path(narration), "at": at, "kind": "narration"})
        speech.append((at, at + dn))
        cues += spread_lines(story_lines, dn, offset=at)
        chapter("narration", start)
    elif story_lines:
        chars = sum(len(l) for l in story_lines)
        length = min(max(chars * 0.2, 7.0), 16.0)
        start = section(length, [st["fill"], st["canvas"]])
        cues += spread_lines(story_lines, length - 1.0, offset=start + 0.5)
        chapter("story", start)

    chapter("end", section(4.6, [st["end"]])); shots[-1]["motion"] = "zoom_out"

    # ---------- 1. render every shot (each is `e + T` long so it can overlap the next one)
    files = []
    for i, s in enumerate(shots):
        d = s["e"] + (T if i < len(shots) - 1 else 0)
        f = work / f"{stem}_s{i}.mp4"
        _shot(s["still"], d, s["motion"], f, work)
        files.append(f)
    temp += files

    # ---------- 2. join shots with transitions
    total = sum(s["e"] for s in shots)
    used = []
    if len(files) == 1:
        xf = files[0]
    else:
        parts, prev, offset = [], "[0:v]", 0.0
        for i in range(1, len(files)):
            offset += shots[i - 1]["e"]
            if i == 1:
                tr = "fadeblack" if len(files) == 2 else "circleopen"
            elif i == len(files) - 1:
                tr = "fadeblack"
            else:
                tr = TRANSITIONS[(i + 1) % len(TRANSITIONS)]
            used.append(tr)
            out = f"[v{i}]"
            parts.append(f"{prev}[{i}:v]xfade=transition={tr}:duration={T}:offset={offset:.3f}{out}")
            prev = out
        xf = work / f"{stem}_xf.mp4"
        inputs = []
        for f in files:
            inputs += ["-i", f.name]
        _run([FFMPEG_BIN, "-y", *inputs, "-filter_complex", ";".join(parts), "-map", prev,
              *VIDEO, xf.name], work)
        temp.append(xf)

    # ---------- 3. look + subtitles + sound
    srt = work / f"{stem}.srt"
    write_srt(cues, srt)
    temp.append(srt)
    vf = f"[0:v]{LOOKS.get(look, LOOKS['warm'])},{_sub_filter(srt.name)}," \
         f"fade=t=in:st=0:d=0.8,fade=t=out:st={max(total - 1.2, 0):.2f}:d=1.2,format=yuv420p[v]"

    inputs, afil, mix = ["-i", xf.name], [], []
    idx = 1
    for tr in audio_tracks:
        inputs += ["-i", str(Path(tr["path"]).resolve())]
        ms = int(tr["at"] * 1000)
        clean = "highpass=f=80,dynaudnorm=f=150:g=15:p=0.9," if tr["kind"] == "voice" else ""
        afil.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,{clean}"
                    f"adelay={ms}|{ms},apad[a{idx}]")
        mix.append(f"[a{idx}]")
        idx += 1
    music_name = None
    if music and Path(music).exists():
        inputs += ["-stream_loop", "-1", "-i", str(Path(music).resolve())]
        vol = max(0.0, min(float(music_volume), 0.6))
        loud = min(vol * 4.5, 0.8)
        talking = "+".join(f"between(t,{a - 0.4:.2f},{b + 0.4:.2f})" for a, b in speech) or "0"
        afil.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,"
                    f"volume='if(gt({talking},0),{vol:.3f},{loud:.3f})':eval=frame,"
                    f"afade=t=in:st=0:d=1.5,afade=t=out:st={max(total - 3.5, 0):.2f}:d=3.5[a{idx}]")
        mix.append(f"[a{idx}]")
        music_name = Path(music).name
    if not mix:
        inputs += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        afil.append(f"[{idx}:a]anull[a{idx}]")
        mix.append(f"[a{idx}]")
    afil.append("".join(mix) + f"amix=inputs={len(mix)}:duration=longest:dropout_transition=0:normalize=0,"
                f"alimiter=limit=0.95[a]")
    _run([FFMPEG_BIN, "-y", *inputs, "-filter_complex", vf + ";" + ";".join(afil),
          "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}", *VIDEO,
          "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", output.name], work)

    for t in temp:
        Path(t).unlink(missing_ok=True)
    return {"duration_seconds": probe_duration(output), "size_bytes": output.stat().st_size,
            "chapters": chapters, "music": music_name, "shots": len(shots),
            "transitions": used, "look": look if look in LOOKS else "warm", "chapter_times": marks}
