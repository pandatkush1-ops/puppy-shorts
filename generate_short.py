import asyncio
import io
import os
import subprocess
import time
import urllib.parse
from pathlib import Path

import edge_tts
import requests
from PIL import Image, ImageDraw, ImageOps

VOICE = "en-IN-PrabhatNeural"
RATE = "+8%"

STORIES = {
    "space": [
        {
            "title": "Ship me akela puppy — par uski aankhon me kuch chhupa tha 😱 #shorts #puppy",
            "desc": "Space ship me akela puppy... aage kya hua? Part 2 ke liye comment karo! #puppy #space #hindishorts #ai",
            "pinned": "Part 2 chahiye? Comment me likho 'PART 2'!",
            "scenes": [
                ("Space ship me ye chota puppy akela reh gaya...",
                 "Small brown-and-white puppy in glowing blue astronaut suit and transparent helmet inside a dark spaceship corridor, red warning lights flashing, cinematic Pixar 3D style, vertical 9:16"),
                ("Tabhi usko ek chamakti hui alien light dikhi...",
                 "Same cute puppy staring at a glowing green alien orb floating inside spaceship, reflection on helmet glass, dramatic sci-fi lighting, Pixar 3D style, vertical 9:16"),
                ("Us light ke andar chhupa tha ek khatarnak raaz...",
                 "Cute puppy looking scared as giant shadowy alien silhouette appears behind spaceship glass window, neon purple and blue lights, cinematic Pixar 3D, vertical 9:16"),
                ("Aur tabhi... part 2 me kya hua? Comment karo!",
                 "Cute puppy pressing a giant red button as spaceship jumps into glowing warp speed tunnel, dramatic action, Pixar 3D style, vertical 9:16"),
            ],
        },
        {
            "title": "Robot puppy ne space me kya kiya? 😱 Part 1 #shorts #puppy",
            "desc": "Robot puppy ka space mission! #puppy #robot #spaceshorts #ai",
            "pinned": "Next part chahiye toh comment karo!",
            "scenes": [
                ("Is robot puppy ko space station ne bheja tha...",
                 "Cute puppy with small metallic robot ears and glowing blue chest light inside futuristic space station, cinematic Pixar 3D, vertical 9:16"),
                ("Par station me koi aur bhi jag chuka tha...",
                 "Cute robot puppy looking at messy broken control panel with glowing footprints, tense mood, sci-fi cinematic Pixar 3D, vertical 9:16"),
                ("Tabhi alarm baj utha — aur darwaza khud band ho gaya...",
                 "Cute puppy trapped behind closing heavy metal spaceship door, red alarm lights, dramatic action, Pixar 3D, vertical 9:16"),
                ("Kya ye wapas ghar pahunch payega? Part 2 me...",
                 "Cute robot puppy looking out window at Earth far away, sad big eyes, emotional cinematic space background, Pixar 3D, vertical 9:16"),
            ],
        },
        {
            "title": "Mars par akela puppy — ye usne kya dekh liya? 😨 #shorts",
            "desc": "Mars mission puppy ka raaz! #mars #puppy #hindishorts #ai",
            "pinned": "Kya puppy ko bachaya ja sakta hai? Comment karo!",
            "scenes": [
                ("Mars par is puppy ka mission khatam ho chuka tha...",
                 "Cute brown-and-white puppy in astronaut helmet standing on red Mars desert, crashed spaceship behind, cinematic Pixar 3D, vertical 9:16"),
                ("Par usko ret me kuch chamakta hua mila...",
                 "Cute puppy digging red Mars sand and finding glowing blue alien crystal, dramatic light on puppy face, Pixar 3D, vertical 9:16"),
                ("Jab usne crystal uthaya — to piche se aawaz aayi...",
                 "Cute puppy turning around in fear as huge robot rover silhouette looms in Mars dust storm, dramatic lighting, Pixar 3D, vertical 9:16"),
                ("Aage kya hoga? Part 2 ke liye comment karo!",
                 "Cute puppy holding glowing crystal as spaceship light beam shines down from sky, epic reveal, Pixar 3D style, vertical 9:16"),
            ],
        },
    ],
    "villa": [
        {
            "title": "Villa ke andar jo tha... puppy ne dekh liya 😨 #shorts #puppy",
            "desc": "Purane villa ka raaz! #villa #puppy #mystery #hindishorts",
            "pinned": "Villa ke andar kya tha? Guess comment karo!",
            "scenes": [
                ("Villa ke andar jo tha... ye puppy ne dekh liya...",
                 "Small fluffy grey-and-white puppy with big sad eyes standing inside dark luxurious old villa hallway, moonlight through tall windows, cinematic Pixar 3D, vertical 9:16"),
                ("Andar jaate hi purana darwaza khud band ho gaya...",
                 "Cute puppy looking back at huge old wooden door closing by itself, dust particles in light beam, spooky cinematic Pixar 3D, vertical 9:16"),
                ("Tabhi andar se ek ajeeb si aawaz aayi...",
                 "Cute puppy walking toward glowing mysterious room with old mirror, candle light, suspenseful atmosphere, Pixar 3D, vertical 9:16"),
                ("Aur phir puppy ne jo dekha... part 2 me!",
                 "Cute puppy shocked looking at glowing secret staircase behind mirror, dramatic mystery lighting, Pixar 3D style, vertical 9:16"),
            ],
        },
        {
            "title": "Registan ke beech akela puppy — piche koi tha... 😱 #shorts",
            "desc": "Desert me akela puppy! #desert #puppy #mystery #ai",
            "pinned": "Piche kaun tha? Comment karo!",
            "scenes": [
                ("Registan ke beech ye puppy bilkul akela tha...",
                 "Small brown-and-white puppy standing alone in vast golden desert under dramatic sunset, cinematic Pixar 3D, vertical 9:16"),
                ("Par uske piche ret par kisi ke nishaan the...",
                 "Cute puppy looking back at huge mysterious footprints in sand leading toward a dark figure in distance, cinematic suspense, Pixar 3D, vertical 9:16"),
                ("Tabhi aasman me bijli chamki — aur puppy ko samajh aa gaya...",
                 "Cute puppy looking up in fear as lightning splits dark storm clouds over desert, silhouette approaching, dramatic Pixar 3D, vertical 9:16"),
                ("Kya puppy bach payega? Part 2 ke liye comment karo!",
                 "Cute puppy running across desert as giant sandstorm wall approaches in background, epic action cinematic Pixar 3D, vertical 9:16"),
            ],
        },
        {
            "title": "Purane villa ka darwaza — puppy ke andar jaate hi... 😱",
            "desc": "Band villa ka dark secret! #villa #puppy #horror #hindishorts",
            "pinned": "Andar kya nikla? Comment me batao!",
            "scenes": [
                ("Is purane villa ka darwaza saalon se band tha...",
                 "Cute puppy standing before huge rusted wooden mansion door in fog, dark mysterious vibe, cinematic Pixar 3D, vertical 9:16"),
                ("Par puppy ke jaate hi darwaza khud khul gaya...",
                 "Cute puppy looking inside glowing dark villa entrance as door opens by itself, orange light inside, suspense Pixar 3D, vertical 9:16"),
                ("Andar ek chhota kamra tha — aur usme koi tha...",
                 "Cute puppy peeking into small room with old dusty chair and glowing shadow on wall, spooky cinematic lighting, Pixar 3D, vertical 9:16"),
                ("Puppy ne jo dekha, wo koi nahi jaan paya... Part 2 me!",
                 "Cute puppy stepping back in shock as mysterious glowing door appears behind wall, dramatic Pixar 3D style, vertical 9:16"),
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
    img = Image.new("RGB", (1080, 1920), (15, 15, 35))
    draw = ImageDraw.Draw(img)
    draw.rectangle([60, 700, 1020, 1220], fill=(35, 35, 80))
    draw.text((90, 880), text[:90], fill=(255, 220, 80))
    img.save(path, "JPEG", quality=92)


def download_image(prompt, path, seed):
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt)
        + f"?width=1080&height=1920&seed={seed}&nologo=true&model=flux"
    )
    headers = {"User-Agent": "Mozilla/5.0"}
    for attempt in range(4):
        try:
            r = requests.get(url, headers=headers, timeout=120)
            if r.status_code == 200 and len(r.content) > 10000:
                img = Image.open(io.BytesIO(r.content)).convert("RGB")
                img = ImageOps.fit(img, (1080, 1920), method=Image.Resampling.LANCZOS)
                img.save(path, "JPEG", quality=92)
                return True
        except Exception as e:
            print(f"Image attempt {attempt+1} failed: {e}")
        time.sleep(4 * (attempt + 1))

    print("Using fallback image card")
    fallback_image(path, prompt[:80])
    return False


async def make_tts(text, path):
    communicate = edge_tts.Communicate(text, VOICE, rate=RATE)
    await communicate.save(str(path))


def ass_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def make_ass(captions, out_path):
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,DejaVu Sans,64,&H0000FFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,70,70,280,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for start, end, text in captions:
        safe = text.replace("\n", "\\N").replace("{", "(").replace("}", ")")
        lines.append(
            f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Default,,0,0,0,,{safe}"
        )
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")


def build_pipeline(pipeline, base_seed, out_dir):
    stories = STORIES[pipeline]
    story = stories[base_seed % len(stories)]
    work = Path(f"work_{pipeline}_{base_seed}")
    work.mkdir(parents=True, exist_ok=True)

    scene_files = []
    captions = []
    current_time = 0.0

    for i, (caption, prompt) in enumerate(story["scenes"]):
        img_path = work / f"scene_{i}.jpg"
        audio_path = work / f"scene_{i}.mp3"
        video_path = work / f"scene_{i}.mp4"

        scene_seed = base_seed + i * 37 + (100 if pipeline == "space" else 500)
        download_image(prompt, img_path, scene_seed)

        asyncio.run(make_tts(caption, audio_path))
        dur = ffprobe_duration(audio_path)
        dur_total = round(dur + 0.35, 2)

        vf = (
            "scale=1620:2880:force_original_aspect_ratio=increase,"
            "crop=1620:2880,"
            "zoompan=z='min(zoom+0.0010,1.15)':"
            "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            "d=1:s=1080x1920:fps=30,format=yuv420p"
        )

        run([
            "ffmpeg", "-y",
            "-loop", "1", "-framerate", "30", "-t", f"{dur_total:.2f}",
            "-i", img_path.name,
            "-i", audio_path.name,
            "-vf", vf,
            "-af", "apad=pad_dur=0.35,volume=1.1",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-r", "30",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-t", f"{dur_total:.2f}",
            video_path.name,
        ], cwd=work)

        scene_files.append(video_path.name)
        captions.append((current_time, current_time + dur_total, caption))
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

    ass_path = work / "captions.ass"
    make_ass(captions, ass_path)

    final_path = out_dir / f"{pipeline}_short_{base_seed}.mp4"
    run([
        "ffmpeg", "-y", "-i", "combined.mp4",
        "-vf", "subtitles=captions.ass",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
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
