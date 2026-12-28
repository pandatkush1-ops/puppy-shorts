import asyncio
import io
import os
import subprocess
import time
import urllib.parse
from pathlib import Path

import edge_tts
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageOps

VOICE = "hi-IN-MadhurNeural"
RATE = "+12%"
PITCH = "-3Hz"

STORIES = {
    "space": [
        {
            "hook": "अकेला पप्पी!",
            "title": "Ship me akela puppy — par uski aankhon me kuch chhupa tha 😱 #shorts #puppy",
            "desc": "Space ship me akela puppy... aage kya hua? Part 2 ke liye comment karo! #puppy #space #hindishorts #ai",
            "pinned": "Part 2 chahiye? Comment me likho 'PART 2'!",
            "scenes": [
                ("स्पेसशिप में ये छोटा पप्पी अकेला रह गया",
                 "tiny cute brown-and-white puppy in glowing blue astronaut suit and clear helmet standing alone in dark spaceship corridor, red emergency lights flashing, cinematic Pixar 3D, ultra detailed, sharp focus, dramatic lighting, vertical 9:16"),
                ("अचानक उसे एक चमकती रोशनी दिखी",
                 "same cute puppy staring at a glowing green alien orb floating inside spaceship, reflection on helmet glass, sci-fi cinematic lighting, Pixar 3D, ultra detailed, sharp, vertical 9:16"),
                ("उस रोशनी के अंदर कुछ छुपा था",
                 "cute puppy leaning closer to glowing green orb revealing a tiny alien creature inside, neon green light on puppy face, suspense, Pixar 3D, ultra detailed, vertical 9:16"),
                ("पप्पी ने धीरे से उसकी तरफ हाथ बढ़ाया",
                 "close-up cute puppy reaching paw toward glowing alien orb, sparkles floating, cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("तभी पीछे से एक अजीब आवाज़ आई",
                 "cute puppy turning head in fear, shadowy alien figure behind in spaceship corridor, red warning lights, suspense Pixar 3D, ultra detailed, vertical 9:16"),
                ("उसने मुड़कर देखा तो आँखें फैल गईं",
                 "cute puppy shocked wide eyes looking at giant alien silhouette behind glass window, neon purple and blue lights, cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("सामने एक विशाल एलियन खड़ा था",
                 "giant mysterious alien standing in front of tiny puppy inside spaceship, dramatic backlight, fog, cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("अब क्या होगा? Part 2 के लिए कमेंट करो",
                 "cute puppy pressing a giant red button as spaceship jumps into glowing warp speed tunnel, dramatic action, Pixar 3D, ultra detailed, vertical 9:16"),
            ],
        },
        {
            "hook": "रोबोट पप्पी!",
            "title": "Robot puppy ka space mission — Part 1 😱 #shorts #puppy",
            "desc": "Robot puppy ka space mission! #puppy #robot #spaceshorts #ai",
            "pinned": "Next part chahiye toh comment karo!",
            "scenes": [
                ("इस रोबोट पप्पी को स्पेस स्टेशन भेजा गया",
                 "cute puppy with small metallic robot ears and glowing blue chest light inside futuristic space station, cinematic Pixar 3D, ultra detailed, sharp, vertical 9:16"),
                ("पर स्टेशन पर कोई और भी था",
                 "cute robot puppy looking at messy broken control panel with glowing footprints, tense mood, sci-fi cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("तभी अलार्म बज उठा और दरवाज़ा बंद हो गया",
                 "cute puppy trapped behind closing heavy metal spaceship door, red alarm lights, dramatic action, Pixar 3D, ultra detailed, vertical 9:16"),
                ("पप्पी अंदर फंस गया",
                 "cute robot puppy banging on closed metal door inside dark spaceship room, panic, red lights, cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("उसने कोने में एक चमकती चीज़ देखी",
                 "cute robot puppy looking at a glowing secret device in dark corner of spaceship, blue light, suspense Pixar 3D, ultra detailed, vertical 9:16"),
                ("वो एक खुफिया डिवाइस थी",
                 "close-up cute robot puppy holding glowing spy device with hologram screen, sci-fi cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("तभी दरवाज़े के बाहर कोई दस्तक देने लगा",
                 "cute puppy looking at metal door shaking as something knocks from outside, red light, dramatic suspense Pixar 3D, ultra detailed, vertical 9:16"),
                ("क्या पप्पी बाहर निकल पाएगा? Part 2 कमेंट करो",
                 "cute robot puppy looking out window at Earth far away, sad big eyes, emotional cinematic space background, Pixar 3D, ultra detailed, vertical 9:16"),
            ],
        },
    ],
    "villa": [
        {
            "hook": "विला का राज़!",
            "title": "Villa ke andar jo tha... puppy ne dekh liya 😨 #shorts #puppy",
            "desc": "Purane villa ka raaz! #villa #puppy #mystery #hindishorts",
            "pinned": "Villa ke andar kya tha? Guess comment karo!",
            "scenes": [
                ("इस पुराने विला का दरवाज़ा सालों से बंद था",
                 "cute puppy standing before huge rusted wooden mansion door in fog, dark mysterious vibe, moonlight, cinematic Pixar 3D, ultra detailed, sharp, vertical 9:16"),
                ("पर पप्पी के जाते ही दरवाज़ा खुद खुल गया",
                 "cute puppy looking inside glowing dark villa entrance as huge door opens by itself, orange light inside, suspense Pixar 3D, ultra detailed, vertical 9:16"),
                ("अंदर अंधेरा था और एक अजीब सी आवाज़",
                 "cute puppy stepping into dark old villa hallway, shadows on walls, dust in light beams, spooky cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("पप्पी धीरे-धीरे अंदर गया",
                 "cute puppy walking slowly on old wooden floor of dark mansion, candle light, suspense Pixar 3D, ultra detailed, vertical 9:16"),
                ("सामने एक पुराना आईना था",
                 "cute puppy standing before tall old dusty mirror in dark villa room, moonlight, mysterious atmosphere, cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("आईने में पप्पी के पीछे कोई खड़ा था",
                 "cute puppy looking in mirror reflection showing dark silhouette standing behind puppy, spooky, cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("पप्पी ने पलटकर देखा",
                 "cute puppy turning around fast in fear in dark villa room, shadow figure fading, dramatic lighting, Pixar 3D, ultra detailed, vertical 9:16"),
                ("वहाँ कौन था? Part 2 कमेंट करो",
                 "cute puppy shocked looking at glowing secret staircase behind mirror, dramatic mystery lighting, Pixar 3D, ultra detailed, vertical 9:16"),
            ],
        },
        {
            "hook": "रेगिस्तान का साया!",
            "title": "Registan ke beech akela puppy — piche koi tha... 😱 #shorts",
            "desc": "Desert me akela puppy! #desert #puppy #mystery #ai",
            "pinned": "Piche kaun tha? Comment karo!",
            "scenes": [
                ("रेगिस्तान के बीच ये पप्पी बिल्कुल अकेला था",
                 "small brown-and-white puppy standing alone in vast golden desert under dramatic sunset, cinematic Pixar 3D, ultra detailed, sharp, vertical 9:16"),
                ("पर रेत पर किसी के निशान थे",
                 "cute puppy looking back at huge mysterious footprints in sand leading toward dark figure in distance, cinematic suspense Pixar 3D, ultra detailed, vertical 9:16"),
                ("पप्पी ने पीछे मुड़कर देखा",
                 "cute puppy turning around in desert, wind blowing sand, tense mood, cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("दूर एक काली परछाई खड़ी थी",
                 "cute puppy staring at tall dark silhouette standing far in desert haze, dramatic sunset backlight, Pixar 3D, ultra detailed, vertical 9:16"),
                ("तभी आसमान में बिजली चमकी",
                 "cute puppy looking up in fear as lightning splits dark storm clouds over desert, silhouette approaching, dramatic Pixar 3D, ultra detailed, vertical 9:16"),
                ("पप्पी भागने लगा",
                 "cute puppy running fast across desert sand, dust trail, action cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("सामने रेत का तूफान आ रहा था",
                 "cute puppy running as giant sandstorm wall approaches in background, epic action cinematic Pixar 3D, ultra detailed, vertical 9:16"),
                ("क्या पप्पी बच पाएगा? Part 2 कमेंट करो",
                 "cute puppy diving behind rock as sandstorm hits, dramatic action, cinematic Pixar 3D, ultra detailed, vertical 9:16"),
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
                    img = img.filter(ImageFilter.UnsharpMask(radius=1.5, percent=80, threshold=2))
                    img.save(path, "JPEG", quality=95)
                    return True
            except Exception as e:
                print(f"{model} attempt {attempt+1} failed: {e}")
            time.sleep(3 * (attempt + 1))
    print("Using fallback image")
    fallback_image(path, prompt[:60])
    return False


async def make_tts(text, path):
    communicate = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
    await communicate.save(str(path))


def ass_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def chunk_text(text, max_chars=22):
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
        "Style: Default,Noto Sans,46,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4,1,2,90,90,340,1",
        "Style: Hook,Noto Sans,70,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,8,60,60,200,1",
        "Style: End,Noto Sans,54,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,60,60,420,1",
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


def build_pipeline(pipeline, base_seed, out_dir):
    stories = STORIES[pipeline]
    story = stories[base_seed % len(stories)]
    work = Path(f"work_{pipeline}_{base_seed}")
    work.mkdir(parents=True, exist_ok=True)

    scene_files = []
    caption_events = []
    current_time = 0.0

    for i, (caption, prompt) in enumerate(story["scenes"]):
        img_path = work / f"scene_{i}.jpg"
        audio_path = work / f"scene_{i}.mp3"
        video_path = work / f"scene_{i}.mp4"

        scene_seed = base_seed + i * 37 + (100 if pipeline == "space" else 500)
        download_image(prompt, img_path, scene_seed)

        asyncio.run(make_tts(caption, audio_path))
        tts_dur = ffprobe_duration(audio_path)
        dur_total = round(tts_dur + 0.45, 2)

        if i % 2 == 0:
            zexpr = f"1+0.16*on/(30*{dur_total})"
        else:
            zexpr = f"1.16-0.16*on/(30*{dur_total})"

        vf = (
            "scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
            f"zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1200x2120:fps=30,"
            f"crop=1080:1920:x='60+25*sin(t*4.5+{i})':y='100+25*cos(t*3.8+{i})',"
            "eq=contrast=1.08:saturation=1.18:brightness=0.01,"
            "vignette=PI/5,format=yuv420p"
        )

        run([
            "ffmpeg", "-y",
            "-loop", "1", "-framerate", "30", "-t", f"{dur_total:.2f}",
            "-i", img_path.name,
            "-i", audio_path.name,
            "-filter_complex",
            f"[0:v]{vf}[v];[1:a]adelay=150|150,apad=pad_dur=0.2,volume=1.05[a]",
            "-map", "[v]", "-map", "[a]",
            "-t", f"{dur_total:.2f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-r", "30",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            video_path.name,
        ], cwd=work)

        chunks = chunk_text(caption, 22)
        total_chars = sum(len(c) for c in chunks)
        t = current_time
        for c in chunks:
            cd = dur_total * len(c) / max(1, total_chars)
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

    total = current_time
    hook_end = min(2.2, total)
    end_start = max(0, total - 1.8)

    ass_path = work / "captions.ass"
    make_ass(
        caption_events,
        story["hook"],
        hook_end,
        "Part 2 के लिए Follow करो!",
        end_start,
        total,
        ass_path,
    )

    T = f"{total:.2f}"
    tfade = f"{max(0, total - 1.0):.2f}"

    final_path = out_dir / f"{pipeline}_short_{base_seed}.mp4"

    run([
        "ffmpeg", "-y",
        "-i", "combined.mp4",
        "-f", "lavfi", "-i", f"sine=frequency=55:duration={T}",
        "-f", "lavfi", "-i", f"sine=frequency=82.4:duration={T}",
        "-f", "lavfi", "-i", f"anoisesrc=color=brown:duration={T}",
        "-f", "lavfi", "-i", "sine=frequency=48:duration=0.9,afade=t=out:st=0.1:d=0.8",
        "-filter_complex",
        "[1:a][2:a]amix=inputs=2:normalize=0,lowpass=f=200,tremolo=f=1.5:d=0.35,volume=0.25[m1];"
        "[3:a]lowpass=f=300,volume=0.08[m2];"
        "[m1][m2]amix=inputs=2:normalize=0,afade=t=in:st=0:d=0.6,"
        f"afade=t=out:st={tfade}:d=1[mus];"
        "[4:a]volume=0.9[boom];"
        "[mus][boom]amix=inputs=2:duration=longest:normalize=0[bgm];"
        "[0:a]volume=1.0[voice];"
        "[voice][bgm]amix=inputs=2:duration=first:dropout_transition=0[aout];"
        "[0:v]subtitles=captions.ass[vout]",
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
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
    print(f"Done: {final_path} ({current_time:.1f}s)")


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
