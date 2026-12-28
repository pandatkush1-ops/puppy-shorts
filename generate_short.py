import asyncio
import io
import math
import os
import random
import struct
import subprocess
import time
import urllib.parse
import wave
from pathlib import Path

import edge_tts
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageOps

VOICE = "hi-IN-MadhurNeural"
RATE = "+10%"
PITCH = "-2Hz"

CHARACTER = (
    "adorable chibi plush grey-and-white border collie puppy, huge glossy dark brown eyes "
    "with bright catchlights, rosy pink blushing cheeks, tiny white paws, super fluffy soft fur, "
    "3D Pixar animation style render, soft cinematic lighting, ultra detailed, sharp focus"
)
STYLE = "vertical 9:16 composition, cinematic bokeh background, high detail, no text, no watermark"

STORIES = {
    "space": [
        {
            "hook": "मासूम पप्पी अकेला!",
            "title": "Ship me akela puppy — par uski aankhon me kuch chhupa tha 😱 #shorts #puppy",
            "desc": "Space ship me akela puppy... aage kya hua? Part 2 ke liye comment karo! #puppy #space #hindishorts #ai",
            "pinned": "Part 2 chahiye? Comment me likho 'PART 2'!",
            "scenes": [
                ("स्पेसशिप में ये मासूम पप्पी अकेला रह गया...", "__HERO__"),
                ("अचानक सामने एक चमकती हरी रोशनी आई", "standing in dark futuristic spaceship corridor looking at a glowing green alien orb floating in front of him, red warning lights in background"),
                ("पप्पी ने डरकर पीछे देखा", "looking back nervously over shoulder at a shadowy silhouette behind spaceship glass window, tense sci-fi atmosphere"),
                ("रोशनी के अंदर एक छोटा एलियन छुपा था", "curiously peeking into the glowing green orb revealing a tiny cute glowing alien inside, magical sparkles"),
                ("तभी स्पेसशिप का दरवाज़ा बंद होने लगा", "looking scared as heavy metal spaceship door closes with red alarm lights flashing"),
                ("पप्पी ने हिम्मत करके एक बटन दबाया", "bravely pressing a big glowing red button on spaceship control panel with tiny paw, sparks and blue light"),
                ("पूरा स्पेसशिप वार्प स्पीड में चला गया", "holding tight inside spaceship cockpit as stars streak into colorful warp speed tunnel, dramatic lighting"),
                ("क्या पप्पी घर लौट पाएगा? Part 2 कमेंट करो!", "looking out spaceship window at glowing Earth far away, emotional hopeful big glossy eyes, soft warm light"),
            ],
        },
        {
            "hook": "रोबोट पप्पी की ताकत!",
            "title": "Robot puppy ki secret power 😱 Part 1 #shorts #puppy",
            "desc": "Robot puppy ka space mission! #puppy #robot #spaceshorts #ai",
            "pinned": "Next part chahiye toh comment karo!",
            "scenes": [
                ("इस पप्पी के पास एक खास ताकत थी...", "__HERO__"),
                ("उसके कानों पर चमकता हुआ रोबोट डिवाइस लगा था", "standing in futuristic space station wearing a tiny glowing metallic robot earpiece, blue hologram lights around"),
                ("तभी स्टेशन में अलार्म बजने लगा", "looking alert as red alarm lights spin inside futuristic space station corridor, light smoke in background"),
                ("सामने एक बड़ा रोबोट आकर खड़ा हो गया", "looking up bravely at a huge friendly metal robot standing in spaceship hangar, dramatic rim lighting"),
                ("रोबोट ने पप्पी को एक चमकता क्रिस्टल दिया", "tiny paw receiving a glowing blue crystal from giant robot hand, magical sparkles"),
                ("तभी पीछे से एक काली परछाई आई", "turning around startled as a dark shadowy figure looms behind in spaceship corridor"),
                ("पप्पी ने क्रिस्टल को ज़ोर से ऊपर उठाया", "holding glowing blue crystal high with both paws, bright energy shield forming around"),
                ("क्या रोबोट पप्पी जीत पाएगा? Part 2 कमेंट करो!", "determined cute expression with glowing shield and giant robot behind, epic space background"),
            ],
        },
    ],
    "villa": [
        {
            "hook": "विला का रहस्य!",
            "title": "Villa ke andar jo tha... puppy ne dekh liya 😨 #shorts #puppy",
            "desc": "Purane villa ka raaz! #villa #puppy #mystery #hindishorts",
            "pinned": "Villa ke andar kya tha? Guess comment karo!",
            "scenes": [
                ("इस पुराने विला में कुछ छुपा था...", "__HERO__"),
                ("ये मासूम पप्पी विला के बाहर अकेला खड़ा था", "standing in front of a huge old mysterious wooden mansion gate at dusk, fog around, warm window glow"),
                ("दरवाज़ा अपने आप धीरे से खुल गया", "looking curious as giant wooden mansion door slowly opens by itself, golden light spilling out"),
                ("अंदर एक पुराना कमरा और चमकता आईना था", "standing inside dusty old villa room looking at a large antique glowing mirror"),
                ("आईने में पप्पी के पीछे कोई खड़ा दिखा", "looking into mirror reflection where a mysterious friendly shadow stands behind him"),
                ("पप्पी ने पलटकर देखा तो कमरा खाली था", "turning around quickly looking confused in empty dusty room with floating dust particles"),
                ("तभी आईने के पीछे एक गुप्त सीढ़ी दिखी", "discovering a glowing secret staircase behind the mirror with magical light"),
                ("विला के अंदर क्या है? Part 2 कमेंट करो!", "standing bravely at top of glowing secret staircase looking down, mysterious golden light"),
            ],
        },
        {
            "hook": "रेगिस्तान का साया!",
            "title": "Registan ke beech akela puppy — piche koi tha... 😱 #shorts",
            "desc": "Desert me akela puppy! #desert #puppy #mystery #ai",
            "pinned": "Piche kaun tha? Comment karo!",
            "scenes": [
                ("रेगिस्तान में ये पप्पी अकेला था...", "__HERO__"),
                ("अचानक रेत पर बड़े-बड़े पंजों के निशान दिखे", "standing on golden desert sand looking down at huge mysterious footprints leading into distance"),
                ("दूर एक अंधेरी परछाई खड़ी थी", "looking toward a tall dark silhouette standing far away in dusty desert sunset"),
                ("पप्पी ने डरकर भागना शुरू किया", "running fast across desert sand with scared expression, dust flying behind"),
                ("सामने एक बड़ा रेतीला तूफान आ रहा था", "stopping in shock looking at massive sandstorm wall approaching in background"),
                ("पप्पी को रेत में एक चमकता दरवाज़ा दिखा", "noticing a small glowing magical door half-buried in desert sand, blue light"),
                ("पप्पी ने दरवाज़ा खोला और अंदर कूद गया", "jumping through glowing magical doorway in desert sand as sandstorm hits behind"),
                ("दरवाज़े के उस पार क्या था? Part 2 कमेंट करो!", "standing amazed in magical glowing cave world on other side of door, sparkling lights"),
            ],
        },
    ],
}


def run(cmd, cwd=None):
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{res.stderr[-1500:]}")
    return res.stdout.strip()


def ffprobe_duration(path):
    out = run([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "default=nw=1:nk=1", str(path)
    ])
    return float(out)


def find_hero():
    for p in [Path("puppy_hero.jpg"), Path("assets/puppy_hero.jpg"), Path("puppy_hero.jpeg"), Path("puppy_hero.png")]:
        if p.exists():
            return p
    return None


def prepare_hero(dst):
    hero = find_hero()
    if hero:
        img = Image.open(hero).convert("RGB")
        img = ImageOps.fit(img, (1080, 1920), method=Image.Resampling.LANCZOS)
        img = img.filter(ImageFilter.UnsharpMask(radius=1.4, percent=70, threshold=2))
        img.save(dst, "JPEG", quality=95)
        return True
    return False


def fallback_image(path, text):
    img = Image.new("RGB", (1080, 1920), (10, 12, 24))
    draw = ImageDraw.Draw(img)
    for y in range(1920):
        shade = int(18 + (y / 1920) * 30)
        draw.line([(0, y), (1080, y)], fill=(shade, shade + 5, shade + 20))
    draw.text((80, 880), text[:60], fill=(255, 220, 90))
    img.save(path, "JPEG", quality=95)


def download_image(prompt, path, seed):
    models = ["flux", "turbo"]
    for model in models:
        url = (
            "https://image.pollinations.ai/prompt/"
            + urllib.parse.quote(prompt)
            + f"?width=1080&height=1920&seed={seed}&nologo=true&model={model}&enhance=true"
        )
        for attempt in range(3):
            try:
                r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=120)
                if r.status_code == 200 and len(r.content) > 15000:
                    img = Image.open(io.BytesIO(r.content)).convert("RGB")
                    img = ImageOps.fit(img, (1080, 1920), method=Image.Resampling.LANCZOS)
                    img = img.filter(ImageFilter.UnsharpMask(radius=1.5, percent=85, threshold=2))
                    img.save(path, "JPEG", quality=95)
                    return True
            except Exception as e:
                print(f"{model} attempt {attempt+1} failed: {e}")
            time.sleep(3 * (attempt + 1))
    print("Using fallback image")
    fallback_image(path, prompt[:60])
    return False


async def make_tts(text, path, retries=4):
    """
    Try generating speech with Edge-TTS.
    Rotates between voices and retries with backoff if blocked/rate-limited.
    Falls back to 1 second silence if all attempts fail so the pipeline does not crash.
    """
    voices_to_try = [
        VOICE,
        "hi-IN-SwaraNeural",
        "en-IN-NeerjaNeural",
    ]

    for attempt in range(retries):
        current_voice = voices_to_try[attempt % len(voices_to_try)]
        print(f"TTS attempt {attempt + 1}/{retries} using voice: {current_voice}")

        try:
            communicate = edge_tts.Communicate(
                text,
                current_voice,
                rate=RATE,
                pitch=PITCH,
                max_retries=2,
                retry_delay=1.5,
            )
            await communicate.save(str(path))
            print(f"TTS success: {path}")
            return
        except Exception as e:
            print(f"TTS failed on attempt {attempt + 1}: {e}")
            if attempt < retries - 1:
                await asyncio.sleep(4 * (attempt + 1))

    print("All TTS attempts failed. Generating silent fallback audio.")
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-t", "1",
        "-c:a", "aac",
        str(path)
    ], check=True)

def ass_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def chunk_text(text, max_chars=20):
    words = text.split()
    chunks, cur = [], ""
    for w in words:
        if len(cur) + len(w) + 1 <= max_chars or not cur:
            cur = (cur + " " + w).strip()
        else:
            chunks.append(cur)
            cur = w
    if cur:
        chunks.append(cur)
    return chunks


def clean(text):
    return text.replace("\n", " ").replace("{", "(").replace("}", ")")


def make_ass(events, hook, hook_end, end_text, end_start, total, out_path):
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,Noto Sans Devanagari,52,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,70,70,360,1",
        "Style: Hook,Noto Sans Devanagari,66,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,8,60,60,250,1",
        "Style: End,Noto Sans Devanagari,50,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,8,60,60,250,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    lines.append(
        f"Dialogue: 1,{ass_time(0)},{ass_time(hook_end)},Hook,,0,0,0,,{clean(hook)}"
    )

    for start, end, style, text in events:
        lines.append(
            f"Dialogue: 0,{ass_time(start)},{ass_time(end)},{style},,0,0,0,,{clean(text)}"
        )

    lines.append(
        f"Dialogue: 2,{ass_time(end_start)},{ass_time(total)},End,,0,0,0,,{clean(end_text)}"
    )

    Path(out_path).write_text("\n".join(lines), encoding="utf-8")


def make_sfx(scene_starts, total, path):
    sr = 44100
    n = int(total * sr) + 1
    buf = [0.0] * n
    rng = random.Random(42)

    for idx, st in enumerate(scene_starts):
        start = int(st * sr)
        dur = 0.38
        m = int(dur * sr)
        for k in range(m):
            pos = start + k
            if pos >= n:
                break
            t = k / sr
            env = math.exp(-t * 8)
            freq = 72 - 22 * t
            boom = math.sin(2 * math.pi * freq * t) * env * (0.55 if idx == 0 else 0.30)
            buf[pos] += boom

        if idx > 0:
            wdur = 0.20
            wm = int(wdur * sr)
            wstart = max(0, start - int(0.06 * sr))
            for k in range(wm):
                pos = wstart + k
                if pos >= n:
                    break
                t = k / sr
                env = math.sin(math.pi * t / wdur) ** 2
                noise = rng.uniform(-1, 1) * 0.18 * env
                buf[pos] += noise

    with wave.open(str(path), "w") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for v in buf:
            s = max(-1.0, min(1.0, v))
            intv = int(s * 32767)
            frames += struct.pack("<hh", intv, intv)
        wf.writeframes(frames)


def build_pipeline(pipeline, base_seed, out_dir):
    stories = STORIES[pipeline]
    story = stories[base_seed % len(stories)]
    work = Path(f"work_{pipeline}_{base_seed}")
    work.mkdir(parents=True, exist_ok=True)

    scene_files = []
    caption_events = []
    scene_starts = []
    current_time = 0.0

    hero_ok = prepare_hero(work / "scene_0.jpg")

    for i, (caption, prompt) in enumerate(story["scenes"]):
        img_path = work / f"scene_{i}.jpg"
        audio_path = work / f"scene_{i}.mp3"
        video_path = work / f"scene_{i}.mp4"

        scene_starts.append(current_time)

        if i == 0:
            if not hero_ok:
                full_prompt = f"{CHARACTER}, {prompt if prompt != '__HERO__' else 'sitting cute looking at camera'}, {STYLE}"
                download_image(full_prompt, img_path, base_seed + 100)
        else:
            full_prompt = f"{CHARACTER}, {prompt}, {STYLE}"
            scene_seed = base_seed + i * 37 + (100 if pipeline == "space" else 500)
            download_image(full_prompt, img_path, scene_seed)

        asyncio.run(make_tts(caption, audio_path))
        tts_dur = ffprobe_duration(audio_path)
        dur_total = round(tts_dur + 0.50, 2)

        if i % 2 == 0:
            zexpr = f"1+0.18*on/(30*{dur_total})"
        else:
            zexpr = f"1.18-0.18*on/(30*{dur_total})"

        vf = (
            "scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
            f"zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1200x2120:fps=30,"
            f"crop=1080:1920:x='60+22*sin(t*4.2+{i})':y='100+22*cos(t*3.6+{i})',"
            "unsharp=5:5:0.6:5:5:0.0,"
            "eq=contrast=1.07:saturation=1.14:brightness=0.01,"
            "vignette=PI/5.5,format=yuv420p"
        )

        run([
            "ffmpeg", "-y",
            "-loop", "1", "-framerate", "30", "-t", f"{dur_total:.2f}",
            "-i", img_path.name,
            "-i", audio_path.name,
            "-filter_complex",
            f"[0:v]{vf}[v];[1:a]adelay=140|140,apad=pad_dur=0.25,volume=1.05[a]",
            "-map", "[v]", "-map", "[a]",
            "-t", f"{dur_total:.2f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-r", "30",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            video_path.name,
        ], cwd=work)

        chunks = chunk_text(caption, 20)
        total_chars = sum(len(c) for c in chunks) or 1
        cap_start = current_time + 0.14
        cap_end = current_time + dur_total - 0.10
        span = max(0.4, cap_end - cap_start)
        t = cap_start
        for c in chunks:
            cd = span * len(c) / total_chars
            caption_events.append((t, t + cd, "Default", c))
            t += cd

        scene_files.append(video_path.name)
        current_time += dur_total

    concat_txt = work / "concat.txt"
    concat_txt.write_text(
        "\n".join([f"file '{f}'" for f in scene_files]),
        encoding="utf-8"
    )

    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", "concat.txt", "-c", "copy", "combined.mp4"
    ], cwd=work)

    total = round(current_time, 2)
    hook_end = min(2.2, total)
    end_start = max(0.0, total - 1.9)

    ass_path = work / "captions.ass"
    make_ass(
        caption_events,
        story["hook"],
        hook_end,
        "Part 2 के लिए Follow + Comment करो!",
        end_start,
        total,
        ass_path,
    )

    sfx_path = work / "sfx.wav"
    make_sfx(scene_starts, total, sfx_path)

    T = f"{total:.2f}"
    tfade = f"{max(0.0, total - 0.9):.2f}"
    final_path = out_dir / f"{pipeline}_short_{base_seed}.mp4"

    run([
        "ffmpeg", "-y",
        "-i", "combined.mp4",
        "-i", sfx_path.name,
        "-f", "lavfi", "-i", f"sine=frequency=55:duration={T}",
        "-f", "lavfi", "-i", f"sine=frequency=82.4:duration={T}",
        "-f", "lavfi", "-i", f"anoisesrc=color=brown:duration={T}",
        "-filter_complex",
        "[2:a][3:a]amix=inputs=2:normalize=0,lowpass=f=180,tremolo=f=1.2:d=0.3,volume=0.18[drone];"
        "[4:a]lowpass=f=280,volume=0.05[air];"
        "[drone][air]amix=inputs=2:normalize=0,"
        f"afade=t=in:st=0:d=0.5,afade=t=out:st={tfade}:d=1[bgm];"
        "[0:a]volume=1.0[voice];"
        "[1:a]volume=0.75[sfx];"
        "[voice][bgm][sfx]amix=inputs=3:duration=first:normalize=0[aout];"
        "[0:v]subtitles=captions.ass[vout]",
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-t", T,
        "-movflags", "+faststart",
        str(final_path.resolve()),
    ], cwd=work)

    meta_path = out_dir / f"{pipeline}_metadata_{base_seed}.txt"
    meta_path.write_text(
        f"PIPELINE: {pipeline}\n"
        f"TITLE: {story['title']}\n"
        f"DESCRIPTION: {story['desc']}\n"
        f"PINNED COMMENT: {story['pinned']}\n"
        "YOUTUBE SETTINGS: Audience = No, it's not made for kids | Comments = Allow\n",
        encoding="utf-8"
    )
    print(f"Done: {final_path} ({total:.1f}s)")


def main():
    choice = os.environ.get("PIPELINE", "space").strip().lower()
    raw_seed = os.environ.get("SEED", "").strip()
    base_seed = int(raw_seed) if raw_seed.isdigit() else int(time.time()) % 100000

    pipelines = ["space", "villa"] if choice == "both" else [choice]
    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)

    for idx, p in enumerate(pipelines):
        if p not in STORIES:
            raise ValueError(f"Unknown pipeline: {p}")
        build_pipeline(p, base_seed + idx * 11, out_dir)


if __name__ == "__main__":
    main()
