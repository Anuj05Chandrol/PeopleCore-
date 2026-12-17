import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence/recordings/technical-walkthrough"
CACHE = ROOT / ".cache/technical-video"
EVIDENCE = ROOT / "evidence/assessments"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
CHAPTERS = json.loads((OUT / "chapters.json").read_text(encoding="utf-8"))
VIDEOS = {
    9: "submits-employee-leave-and-verifies-manager-and-hr-approval-screens.webm",
    11: "prepare-approve-and-execute-a-synthetic-payroll-employee-downloads-pdf.webm",
    12: "hr-can-see-workforce-metrics-and-monthly-chart.webm",
}

def font(size, bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("segoeuib.ttf" if bold else "segoeui.ttf"), size)

def wrapped(draw, wording, x, y, width, size, color, bold=False):
    face = font(size, bold)
    line = ""
    for word in wording.split():
        proposed = (line + " " + word).strip()
        if line and draw.textlength(proposed, font=face) > width:
            draw.text((x, y), line, font=face, fill=color)
            line = word
            y += size + 11
        else:
            line = proposed
    if line:
        draw.text((x, y), line, font=face, fill=color)
    return y + size + 11

def slide(index, title, screenshot, bullets):
    picture = Image.new("RGB", (1280, 720), "#102825")
    d = ImageDraw.Draw(picture)
    d.rectangle((0, 0, 1280, 7), fill="#7ce4b7")
    d.text((53, 36), "PEOPLECORE  /  TECHNICAL WALKTHROUGH", font=font(17, True), fill="#a8d9c9")
    y = wrapped(d, title, 53, 111, 435, 43, "#ffffff", True)
    y = max(y + 38, 270)
    for bullet in bullets:
        d.ellipse((56, y + 9, 65, y + 18), fill="#7ce4b7")
        y = wrapped(d, bullet, 82, y, 365, 25, "#e4f4ec") + 17
    d.text((53, 657), f"{index + 1:02d} / {len(CHAPTERS):02d}", font=font(18, True), fill="#7ce4b7")
    d.rounded_rectangle((503, 120, 1234, 606), radius=22, fill="#1b3c36", outline="#456b60", width=2)
    if screenshot:
        number, filename = (screenshot[1:].split("/", 1) if screenshot.startswith("@") else ("01", screenshot))
        source = EVIDENCE / ("assessment-" + number) / "screenshots" / filename
        with Image.open(source) as asset:
            copied = ImageOps.contain(asset.convert("RGB"), (702, 454))
        picture.paste(copied, (503 + (731 - copied.width)//2, 120 + (486 - copied.height)//2))
        caption = "Recorded browser workflow" if index in VIDEOS else "Project screenshot"
    else:
        for row, bullet in enumerate(bullets):
            top = 166 + row * 129
            d.rounded_rectangle((550, top, 1188, top + 86), radius=13, fill="#234b41")
            d.text((580, top + 22), f"{row+1:02d}", font=font(25, True), fill="#7ce4b7")
            wrapped(d, bullet, 642, top + 23, 510, 25, "#ffffff", True)
        caption = "Technology and data flow"
    d.text((510, 624), caption, font=font(15), fill="#a8d9c9")
    destination = CACHE / f"chapter_{index:02}.png"
    picture.save(destination)
    return destination

def ffmpeg(args):
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)

def timestamp(value):
    seconds = int(value)
    return f"{seconds//60:02}:{seconds%60:02}"

timeline = []
current = 0.0
for index, (title, screenshot, bullets, narration) in enumerate(CHAPTERS):
    art = slide(index, title, screenshot, bullets)
    audio = CACHE / f"chapter_{index:02}.wav"
    with wave.open(str(audio), "rb") as sound:
        duration = sound.getnframes() / sound.getframerate() + 0.4
    timeline.append((current, duration, title))
    current += duration
    arguments = ["-loop", "1", "-framerate", "24", "-i", str(art), "-i", str(audio)]
    recording = ROOT / "evidence/recordings" / VIDEOS[index] if index in VIDEOS else None
    if recording and recording.is_file():
        arguments += ["-stream_loop", "-1", "-i", str(recording), "-filter_complex",
                      "[2:v]fps=24,scale=700:450:force_original_aspect_ratio=decrease,pad=700:450:(ow-iw)/2:(oh-ih)/2:color=0x1b3c36[clip];[0:v][clip]overlay=518:137[out]",
                      "-map", "[out]", "-map", "1:a:0"]
    else:
        arguments += ["-map", "0:v:0", "-map", "1:a:0"]
    segment = CACHE / f"chapter_{index:02}.mp4"
    ffmpeg(arguments + ["-t", f"{duration:.3f}", "-af", "apad", "-c:v", "libx264", "-threads", "2",
                       "-preset", "ultrafast", "-crf", "22", "-pix_fmt", "yuv420p",
                       "-c:a", "aac", "-ar", "48000", "-b:a", "128k", str(segment)])
    print(f"{timestamp(current)} | {title}", flush=True)

concat = CACHE / "segments.txt"
concat.write_text("".join(f"file 'chapter_{i:02}.mp4'\n" for i in range(len(timeline))), encoding="utf-8")
metadata = CACHE / "chapters.txt"
metadata.write_text(";FFMETADATA1\ntitle=PeopleCore technical walkthrough\n" + "".join(
    f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(start*1000)}\nEND={int((start+length)*1000)}\ntitle={title}\n"
    for start, length, title in timeline), encoding="utf-8")
ffmpeg(["-f", "concat", "-safe", "0", "-i", str(concat), "-i", str(metadata),
        "-map", "0", "-map_metadata", "1", "-map_chapters", "1", "-c", "copy",
        "-movflags", "+faststart", str(OUT / "PeopleCore-Technical-Walkthrough.mp4")])
(OUT / "CHAPTERS.md").write_text("# Chapter guide\n\n" + "".join(
    f"- {timestamp(start)} · {title}\n" for start, _, title in timeline), encoding="utf-8")
print(f"Completed {timestamp(current)} total duration.")

