"""Upgraded renderer. Keep generate_short.py next to this file: stories are read from it."""
import asyncio, io, os, random, shutil, subprocess, time, urllib.parse, wave
from pathlib import Path

import edge_tts, numpy as np, requests
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from generate_short import CHARACTER, STORIES

W, H, FPS, XF, SR = 1080, 1920, 30, 0.35, 44100
KEY = os.environ.get("POLLINATIONS_API_KEY", "").strip()
STYLE = ("vertical 9:16, subject centered, empty space at bottom, volumetric light, "
         "shallow depth of field, rich colors, highly detailed 3D animated film still, no text, no watermark")
VOICES = ["hi-IN-SwaraNeural", "hi-IN-MadhurNeural"]
GRADE = {"space": "colorbalance=bs=.06:bm=.02:rh=.03", "villa": "colorbalance=rm=.05:rh=.04:bs=.03"}


def run(cmd, cwd=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-2000:])
    return r.stdout.strip()


def duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "default=nw=1:nk=1", path]))


# ---------- images ----------
def save_frame(img, path):
    img = ImageOps.fit(img.convert("RGB"), (W, H), Image.Resampling.LANCZOS)
    img.filter(ImageFilter.UnsharpMask(1.2, 60, 2)).save(path, quality=96)


def own_image(pipeline, title_idx, i):
    """Your hand-picked art wins: assets/scenes/<pipeline>_<story>/<scene>.jpg|png"""
    for ext in ("jpg", "jpeg", "png"):
        p = Path(f"assets/scenes/{pipeline}_{title_idx}/{i}.{ext}")
        if p.exists():
            return p
    if i == 0:
        for p in ("puppy_hero.jpg", "puppy_hero.png", "assets/puppy_hero.jpg"):
            if Path(p).exists():
                return Path(p)


def ai_image(prompt, path, seed):
    q = urllib.parse.quote(prompt, safe="")
    base = f"width={W}&height={H}&seed={seed}&nologo=true"
    urls = []
    if KEY:
        urls.append((f"https://gen.pollinations.ai/image/{q}?model=flux&{base}",
                     {"Authorization": f"Bearer {KEY}"}))
    urls.append((f"https://image.pollinations.ai/prompt/{q}?{base}", {}))
    for url, headers in urls:
        for attempt in range(4):
            try:
                r = requests.get(url, headers=headers, timeout=150)
                if r.ok and len(r.content) > 15000:
                    save_frame(Image.open(io.BytesIO(r.content)), path)
                    time.sleep(16)  # anonymous tier is rate limited
                    return
                print("image HTTP", r.status_code)
            except Exception as e:
                print("image error:", type(e).__name__)
            time.sleep(16 * (attempt + 1))
    raise RuntimeError("Image generation failed. Stopping instead of publishing a blank scene.")


def particles(path, seed):
    """Transparent sparkle layer that drifts upward; drawn twice as tall so it loops."""
    rng = random.Random(seed)
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    for _ in range(90):
        x, y, r = rng.randrange(W), rng.randrange(10, H - 10), rng.choice([2, 2, 3, 4, 6])
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 240, 200, rng.randrange(60, 170)))
    layer = layer.filter(ImageFilter.GaussianBlur(1.6))
    tall = Image.new("RGBA", (W, H * 2))
    tall.paste(layer, (0, 0))
    tall.paste(layer, (0, H))
    tall.save(path)


# ---------- voice ----------
async def speak(text, path):
    for attempt in range(5):
        try:
            com = edge_tts.Communicate(text, VOICES[attempt // 3], rate="+8%",
                                       pitch="+2Hz", boundary="WordBoundary")
            words = []
            with open(path, "wb") as f:
                async for c in com.stream():
                    if c["type"] == "audio":
                        f.write(c["data"])
                    elif c["type"] == "WordBoundary":
                        s = c["offset"] / 1e7
                        words.append((s, s + c["duration"] / 1e7, c["text"]))
            return words
        except Exception as e:
            print("TTS error:", e)
            await asyncio.sleep(5 * (attempt + 1))
    raise RuntimeError("Voice generation failed; not making a silent video.")


# ---------- original music (composed here, so there is no third-party track) ----------
def make_music(path, total, mood, seed):
    rng = random.Random(seed)
    out = np.zeros(int(total * SR) + SR * 4)
    beat = 60 / (84 if mood == "space" else 76)
    chords = ([[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]] if mood == "space"
              else [[50, 53, 57], [46, 50, 53], [43, 46, 50], [45, 49, 52]])

    def add(at, midi, length, vol, attack, decay):
        t = np.arange(int(length * SR)) / SR
        f = 440 * 2 ** ((midi - 69) / 12)
        tone = np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t) + .1 * np.sin(6 * np.pi * f * t)
        env = np.minimum(1, t / attack) * np.exp(-t * decay) * np.minimum(1, (length - t) / .08)
        i = int(at * SR)
        n = min(len(t), len(out) - i)
        out[i:i + n] += (tone * env * vol)[:n]

    bar, at = 0, 0.0
    while at < total:
        chord = chords[bar % 4]
        for n in chord:
            add(at, n, beat * 4.4, .07, .6, .15)           # soft pad
        add(at, chord[0] - 12, beat * 4, .16, .05, .5)     # bass
        for k in range(8):                                  # music-box arpeggio
            add(at + k * beat / 2, rng.choice(chord) + 12, beat * 1.5, .07, .005, 3.5)
        at += beat * 4
        bar += 1

    out = out[:int(total * SR)]
    out /= max(1e-6, np.abs(out).max()) / .8
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((out * 32767).astype("<i2").tobytes())


def make_whoosh(path, times, total):
    out = np.zeros(int(total * SR))
    rng = np.random.default_rng(1)
    n = int(.45 * SR)
    sweep = np.convolve(rng.uniform(-1, 1, n), np.ones(12) / 12, "same") * np.sin(np.linspace(0, np.pi, n)) ** 3
    for t in times:
        i = max(0, int((t - .2) * SR))
        out[i:i + n] += sweep[:len(out) - i] * .5
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((np.clip(out, -1, 1) * 32767).astype("<i2").tobytes())


# ---------- captions ----------
def ts(s):
    c = int(round(s * 100))
    return f"{c // 360000}:{c // 6000 % 60:02d}:{c // 100 % 60:02d}.{c % 100:02d}"


def write_ass(path, scenes, hook):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Noto Sans Devanagari,82,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,7,3,2,90,130,430,1
Style: Hook,Noto Sans Devanagari,96,&H0000E5FF,&H0000E5FF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,8,4,8,60,60,240,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    pop = r"{\fad(80,80)\t(0,140,\fscx112\fscy112)\t(140,240,\fscx100\fscy100)}"
    lines = [f"Dialogue: 1,{ts(0)},{ts(2.0)},Hook,,0,0,0,,{pop}{hook}"]
    for start, end, words in scenes:
        groups = [words[i:i + 3] for i in range(0, len(words), 3)]
        for g, group in enumerate(groups):
            g_end = groups[g + 1][0][0] if g + 1 < len(groups) else end - XF
            for k, (ws, _, _) in enumerate(group):
                a = start + (group[0][0] if k == 0 else ws)
                b = start + (group[k + 1][0] if k + 1 < len(group) else g_end)
                text = " ".join(("{\\c&H00E5FF&}" + w + "{\\c&HFFFFFF&}") if j == k else w
                                for j, (_, _, w) in enumerate(group))
                lines.append(f"Dialogue: 0,{ts(a)},{ts(max(b, a + .05))},Cap,,0,0,0,,{text}")
    Path(path).write_text(head + "\n".join(lines), encoding="utf-8")


# ---------- render ----------
def motion(i, frames):
    p = f"(on/{frames})"
    ease = f"({p}*{p}*(3-2*{p}))"
    cx, cy = "iw/2-iw/zoom/2", "ih/2-ih/zoom/2"
    z, x, y = [(f"1+.16*{ease}", cx, cy),
               ("1.14", f"(iw-iw/zoom)*{ease}", cy),
               (f"1.18-.16*{ease}", cx, cy),
               ("1.14", cx, f"(ih-ih/zoom)*(1-{ease})")][i % 4]
    return f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={FPS}"


def build(pipeline, seed, out_dir):
    idx = seed % len(STORIES[pipeline])
    story = STORIES[pipeline][idx]
    work = Path(f"work_{pipeline}_{seed}")
    work.mkdir(exist_ok=True)

    clips, voices, starts, timed, now = [], [], [], [], 0.0
    for i, (caption, prompt) in enumerate(story["scenes"]):
        img, mp3, clip = work / f"{i}.jpg", work / f"{i}.mp3", work / f"{i}.mp4"
        mine = own_image(pipeline, idx, i)
        if mine:
            save_frame(Image.open(mine), img)
        else:
            action = "sitting, looking at camera" if prompt == "__HERO__" else prompt
            ai_image(f"{CHARACTER}, {action}, {STYLE}", img, seed)  # same seed helps consistency

        words = asyncio.run(speak(caption, mp3))
        dur = round(duration(mp3) + .15, 2)
        if not words:
            parts = caption.split()
            words = [(k * dur / len(parts), (k + 1) * dur / len(parts), w) for k, w in enumerate(parts)]
        frames = round((dur + XF) * FPS)
        run(["ffmpeg", "-y", "-i", img, "-vf",
             f"scale={W*2}:{H*2}:flags=lanczos,{motion(i, frames)},format=yuv420p",
             "-frames:v", frames, "-c:v", "libx264", "-preset", "fast", "-crf", "16", clip])
        clips.append(clip.name); voices.append(mp3.name)
        starts.append(now); timed.append((now, now + dur + XF, words))
        now += dur

    total = round(now + XF, 2)
    write_ass(work / "cap.ass", timed, story["hook"])
    particles(work / "dust.png", seed)
    make_whoosh(work / "whoosh.wav", starts[1:], total)

    custom = sorted(Path("assets/music").glob("*.mp3"))
    if custom:
        shutil.copy(custom[seed % len(custom)], work / "music.audio")
    else:
        make_music(work / "music.audio", total, pipeline, seed)

    n = len(clips)
    cmd = ["ffmpeg", "-y"]
    for c in clips:
        cmd += ["-i", c]
    for v in voices:
        cmd += ["-i", v]
    cmd += ["-stream_loop", "-1", "-i", "music.audio", "-i", "whoosh.wav",
            "-loop", "1", "-framerate", FPS, "-i", "dust.png"]
    music, whoosh, dust = 2 * n, 2 * n + 1, 2 * n + 2

    fx, last = [], "0:v"
    styles = ["fade", "smoothleft", "circleopen", "fadewhite", "smoothup"]
    for i in range(1, n):
        fx.append(f"[{last}][{i}:v]xfade=transition={styles[i % 5]}:duration={XF}:offset={starts[i]:.3f}[x{i}]")
        last = f"x{i}"
    fx.append(f"[{dust}:v]format=rgba[d]")
    fx.append(f"[{last}][d]overlay=0:'-mod(t*70,{H})':shortest=0,{GRADE[pipeline]},"
              f"eq=contrast=1.05:saturation=1.12,vignette=PI/5,ass=cap.ass,"
              f"format=yuv420p[v]")
    for i in range(n):
        ms = int(starts[i] * 1000) + 60
        fx.append(f"[{n+i}:a]aresample={SR},adelay={ms}:all=1[s{i}]")
    fx.append("".join(f"[s{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,apad,asplit[vo][key]")
    fx.append(f"[{music}:a]aresample={SR},volume=.35,afade=t=in:d=0.6,afade=t=out:st={total-1.2}:d=1.2[m]")
    fx.append("[m][key]sidechaincompress=threshold=.03:ratio=6:attack=20:release=350[duck]")
    fx.append(f"[{whoosh}:a]volume=.35[w]")
    fx.append("[vo][duck][w]amix=inputs=3:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")

    final = (out_dir / f"{pipeline}_short_{seed}.mp4").resolve()
    cmd += ["-filter_complex", ";".join(fx), "-map", "[v]", "-map", "[a]", "-t", total,
            "-r", FPS, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-c:a", "aac", "-b:a", "192k", "-ar", SR, "-movflags", "+faststart", final]
    run(cmd, cwd=work)

    run(["ffmpeg", "-y", "-i", final, "-vf", f"fps=8/{total},scale=270:480,tile=4x2",
         "-frames:v", "1", out_dir / f"{pipeline}_preview_{seed}.jpg"])
    (out_dir / f"{pipeline}_metadata_{seed}.txt").write_text(
        f"TITLE: {story['title']}\nDESCRIPTION: {story['desc']}\nPINNED COMMENT: {story['pinned']}\n",
        encoding="utf-8")
    print(f"Done: {final} ({total:.1f}s)")


def main():
    choice = os.environ.get("PIPELINE", "space").strip().lower()
    raw = os.environ.get("SEED", "").strip()
    seed = int(raw) if raw.isdigit() else int(time.time()) % 100000
    out = Path("output"); out.mkdir(exist_ok=True)
    for k, p in enumerate(["space", "villa"] if choice == "both" else [choice]):
        build(p, seed + k * 11, out)


if __name__ == "__main__":
    main()
