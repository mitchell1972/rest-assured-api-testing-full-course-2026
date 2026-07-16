from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import textwrap
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.common import ROOT, safe_read


WIDTH = 1920
HEIGHT = 1080
FPS = 30
INTRO_SECONDS = 8.0
LESSONS_PATH = ROOT / "generated" / "course_lessons.json"
AUDIO_DIR = ROOT / "artifacts" / "audio"
SCENE_DIR = ROOT / "artifacts" / "scenes"
PART_DIR = ROOT / "artifacts" / "video-parts"
YOUTUBE_DIR = ROOT / "youtube"
FINAL_VIDEO = ROOT / "artifacts" / "rest-assured-api-testing-full-course-2026.mp4"
FINAL_CAPTIONS = ROOT / "artifacts" / "rest-assured-api-testing-full-course-2026.srt"

FONT_REGULAR = "/System/Library/Fonts/SFNS.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_MONO = "/System/Library/Fonts/SFNSMono.ttf"


def font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_MONO if mono else FONT_BOLD if bold else FONT_REGULAR
    return ImageFont.truetype(path, size=size)


def ffprobe_duration(path: Path) -> float:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(result.stdout.strip())


def run(command: list[str], cwd: Path | None = None) -> None:
    subprocess.run(command, cwd=cwd, check=True)


@lru_cache(maxsize=1)
def _background_template() -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), "#07111f")
    pixels = image.load()
    for y in range(HEIGHT):
        for x in range(WIDTH):
            radial = max(0.0, 1.0 - math.dist((x, y), (1450, 180)) / 1300)
            vertical = y / HEIGHT
            pixels[x, y] = (
                int(6 + radial * 7),
                int(15 + radial * 25 + vertical * 5),
                int(29 + radial * 37 + vertical * 8),
            )
    draw = ImageDraw.Draw(image, "RGBA")
    for x in range(0, WIDTH, 80):
        draw.line((x, 0, x, HEIGHT), fill=(73, 212, 190, 16), width=1)
    for y in range(0, HEIGHT, 80):
        draw.line((0, y, WIDTH, y), fill=(73, 212, 190, 12), width=1)
    draw.ellipse((1260, -440, 2140, 440), fill=(28, 210, 181, 22))
    draw.ellipse((-460, 660, 560, 1680), fill=(54, 118, 255, 18))
    return image


def background() -> Image.Image:
    return _background_template().copy()


def rounded(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], radius: int, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def wrap_lines(text: str, width: int) -> list[str]:
    return textwrap.wrap(text, width=width, break_long_words=False, break_on_hyphens=False)


def draw_header(draw: ImageDraw.ImageDraw, lesson: dict, index: int, total: int) -> None:
    rounded(draw, (92, 70, 460, 130), 30, (22, 207, 177, 42), (62, 236, 206, 120), 2)
    draw.text((120, 84), lesson["module"].upper(), font=font(25, bold=True), fill="#73F4D8")
    draw.text((1745, 84), f"{index + 1:02d}/{total}", font=font(27, mono=True), fill="#9CB2C8")
    draw.line((92, 155, 1828, 155), fill=(117, 244, 216, 80), width=2)


def draw_title(draw: ImageDraw.ImageDraw, lesson: dict) -> int:
    y = 194
    lines = wrap_lines(lesson["title"], 32)
    for line in lines[:2]:
        draw.text((94, y), line, font=font(66, bold=True), fill="#F5F8FC")
        y += 78
    return y + 12


def draw_footer(draw: ImageDraw.ImageDraw, lesson: dict, progress: float) -> None:
    y = 1018
    draw.text((94, 1010), "REST ASSURED API TESTING • JAVA • JUNIT • MAVEN", font=font(21, bold=True), fill="#7790A8")
    rounded(draw, (1250, y, 1828, y + 14), 7, (255, 255, 255, 26))
    rounded(draw, (1250, y, int(1250 + 578 * progress), y + 14), 7, (41, 221, 186, 220))


def clean_code(source: str, max_lines: int = 14) -> list[str]:
    if not source:
        return []
    lines = [line.rstrip() for line in source.splitlines()]
    anchors = (
        "given()",
        "new RequestSpecBuilder",
        "server.createContext",
        "public void resetData",
        '"type": "object"',
        "openapi:",
        "name: REST Assured",
        "<dependencies>",
        "private Integer id",
    )
    anchor_index = next(
        (index for index, line in enumerate(lines) if any(anchor in line for anchor in anchors)),
        0,
    )
    lines = lines[max(0, anchor_index - 3) :]
    interesting = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(("package ", "import ")):
            continue
        if not stripped and (not interesting or not interesting[-1].strip()):
            continue
        if len(line) > 112:
            line = line[:109] + "..."
        interesting.append(line.replace("\t", "    "))
        if len(interesting) >= max_lines:
            break
    return interesting


def render_concept(lesson: dict, index: int, total: int, path: Path) -> None:
    image = background()
    draw = ImageDraw.Draw(image, "RGBA")
    draw_header(draw, lesson, index, total)
    y = draw_title(draw, lesson)
    rounded(draw, (94, y, 1828, 918), 34, (8, 21, 37, 220), (75, 229, 201, 55), 2)
    draw.text((144, y + 42), "KEY IDEAS", font=font(25, bold=True), fill="#58E7C7")
    bullet_y = y + 108
    for bullet in lesson["bullets"]:
        draw.ellipse((148, bullet_y + 12, 166, bullet_y + 30), fill="#50E6C4")
        for line_index, line in enumerate(wrap_lines(bullet, 62)):
            draw.text((194, bullet_y + line_index * 44), line, font=font(36), fill="#E6EEF7")
        bullet_y += max(84, 44 * len(wrap_lines(bullet, 62)) + 30)
    draw_footer(draw, lesson, (index + 0.20) / total)
    image.save(path, quality=91, optimize=True)


def render_demo(lesson: dict, index: int, total: int, path: Path) -> None:
    image = background()
    draw = ImageDraw.Draw(image, "RGBA")
    draw_header(draw, lesson, index, total)
    y = draw_title(draw, lesson)
    source = safe_read(lesson.get("code_path", ""), max_chars=12_000)
    code = clean_code(source)
    if code:
        rounded(draw, (94, y, 1828, 930), 28, (4, 10, 19, 238), (95, 170, 255, 65), 2)
        rounded(draw, (94, y, 1828, y + 58), 28, (24, 41, 61, 245))
        draw.ellipse((124, y + 20, 142, y + 38), fill="#FF6B6B")
        draw.ellipse((154, y + 20, 172, y + 38), fill="#FFD166")
        draw.ellipse((184, y + 20, 202, y + 38), fill="#52D273")
        label = lesson.get("code_path") or "course demonstration"
        draw.text((236, y + 14), label, font=font(22, mono=True), fill="#AFC1D5")
        code_y = y + 82
        for line_no, line in enumerate(code, start=1):
            draw.text((126, code_y), f"{line_no:>2}", font=font(23, mono=True), fill="#49627B")
            colour = "#8FD3FF"
            stripped = line.strip()
            if stripped.startswith(("//", "#")):
                colour = "#70A486"
            elif any(token in stripped for token in ("given()", ".when()", ".then()", "statusCode", "body(")):
                colour = "#65F0CF"
            draw.text((190, code_y), line, font=font(23, mono=True), fill=colour)
            code_y += 34
    else:
        rounded(draw, (94, y, 1828, 930), 34, (8, 21, 37, 220), (86, 162, 255, 55), 2)
        draw.text((144, y + 42), "DEMO FLOW", font=font(25, bold=True), fill="#7EB7FF")
        step_y = y + 118
        for step_index, step in enumerate(lesson["demo_steps"], start=1):
            rounded(draw, (142, step_y, 214, step_y + 72), 22, (43, 119, 255, 85), (98, 170, 255, 100), 2)
            draw.text((168, step_y + 15), str(step_index), font=font(32, bold=True), fill="#D8E9FF")
            for line_index, line in enumerate(wrap_lines(step, 67)):
                draw.text((246, step_y + 10 + line_index * 38), line, font=font(32), fill="#E6EEF7")
            step_y += max(112, 40 * len(wrap_lines(step, 67)) + 44)
    draw_footer(draw, lesson, (index + 0.55) / total)
    image.save(path, quality=91, optimize=True)


def render_recap(lesson: dict, index: int, total: int, next_lesson: dict | None, path: Path) -> None:
    image = background()
    draw = ImageDraw.Draw(image, "RGBA")
    draw_header(draw, lesson, index, total)
    y = draw_title(draw, lesson)
    rounded(draw, (94, y + 12, 1828, 886), 40, (10, 25, 42, 224), (74, 229, 200, 60), 2)
    draw.text((144, y + 62), "TAKEAWAY", font=font(25, bold=True), fill="#54E7C7")
    quote_y = y + 142
    for line in wrap_lines(lesson["recap"], 48):
        draw.text((144, quote_y), line, font=font(47, bold=True), fill="#F2F6FA")
        quote_y += 60
    draw.line((144, quote_y + 28, 1778, quote_y + 28), fill=(114, 242, 215, 56), width=2)
    if next_lesson:
        draw.text((144, quote_y + 70), "NEXT", font=font(24, bold=True), fill="#7892AA")
        for line_index, line in enumerate(wrap_lines(next_lesson["title"], 55)):
            draw.text((144, quote_y + 116 + line_index * 48), line, font=font(38), fill="#BBD0E3")
    else:
        draw.text((144, quote_y + 82), "Run the suite. Extend the API. Review every generated idea.", font=font(38), fill="#BBD0E3")
    draw_footer(draw, lesson, (index + 1) / total)
    image.save(path, quality=91, optimize=True)


def render_images(lessons: list[dict], force: bool = False) -> None:
    SCENE_DIR.mkdir(parents=True, exist_ok=True)
    for index, lesson in enumerate(lessons):
        paths = [SCENE_DIR / f"{lesson['id']}_{variant}.jpg" for variant in ("concept", "demo", "recap")]
        if all(path.exists() for path in paths) and not force:
            continue
        print(f"Rendering lesson {lesson['id']} visuals")
        render_concept(lesson, index, len(lessons), paths[0])
        render_demo(lesson, index, len(lessons), paths[1])
        render_recap(lesson, index, len(lessons), lessons[index + 1] if index + 1 < len(lessons) else None, paths[2])


def render_lesson_video(lesson: dict, index: int, total: int, force: bool) -> tuple[Path, float]:
    PART_DIR.mkdir(parents=True, exist_ok=True)
    output = PART_DIR / f"{lesson['id']}.mp4"
    audio = AUDIO_DIR / f"{lesson['id']}.mp3"
    if not audio.exists():
        raise FileNotFoundError(f"Missing narration audio: {audio}")
    duration = ffprobe_duration(audio)
    images = [SCENE_DIR / f"{lesson['id']}_{variant}.jpg" for variant in ("concept", "demo", "recap")]
    newest_input = max([audio.stat().st_mtime, *[image.stat().st_mtime for image in images]])
    if (
        output.exists()
        and output.stat().st_size > 100_000
        and output.stat().st_mtime >= newest_input
        and not force
    ):
        return output, duration
    segment = duration / 3
    video_filter = (
        f"[0:v]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
        f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
        f"trim=duration={segment:.6f},setpts=PTS-STARTPTS[v0];"
        f"[1:v]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
        f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
        f"trim=duration={segment:.6f},setpts=PTS-STARTPTS[v1];"
        f"[2:v]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
        f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
        f"trim=duration={segment:.6f},setpts=PTS-STARTPTS[v2];"
        f"[v0][v1][v2]concat=n=3:v=1:a=0,fps={FPS},format=yuv420p[v]"
    )
    print(f"Encoding lesson {lesson['id']} ({duration / 60:.1f} min)")
    run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            f"{segment:.6f}",
            "-i",
            str(images[0]),
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            f"{segment:.6f}",
            "-i",
            str(images[1]),
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            f"{segment:.6f}",
            "-i",
            str(images[2]),
            "-i",
            str(audio),
            "-filter_complex",
            video_filter,
            "-map",
            "[v]",
            "-map",
            "3:a:0",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-tune",
            "stillimage",
            "-crf",
            "28",
            "-r",
            str(FPS),
            "-c:a",
            "aac",
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-b:a",
            "160k",
            "-ar",
            "48000",
            "-t",
            f"{duration:.6f}",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )
    return output, duration


def make_intro_overlay() -> Path:
    path = PART_DIR / "intro_overlay.png"
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    draw.rectangle((0, 0, 1210, HEIGHT), fill=(2, 9, 18, 145))
    draw.polygon([(1050, 0), (1320, 0), (980, HEIGHT), (710, HEIGHT)], fill=(2, 9, 18, 70))
    rounded(draw, (86, 112, 410, 174), 28, (42, 225, 188, 238))
    draw.text((118, 126), "COMPLETE COURSE", font=font(27, bold=True), fill="#07151E")
    y = 246
    for line in ("REST ASSURED", "API TESTING"):
        draw.text((86, y), line, font=font(78, bold=True), fill="#FFFFFF")
        y += 92
    draw.text((88, 464), "JAVA • JUNIT 5 • MAVEN", font=font(35, bold=True), fill="#73F0D7")
    draw.text((88, 526), "BEGINNER → FRAMEWORK → AI", font=font(31), fill="#D6E3EE")
    draw.line((88, 598, 870, 598), fill=(111, 239, 215, 150), width=3)
    draw.text((88, 638), "2026 EDITION", font=font(29, bold=True), fill="#9DB1C3")
    overlay.save(path)
    return path


def normalise_intro(force: bool) -> Path | None:
    source = ROOT / "artifacts" / "sora_intro.mp4"
    output = PART_DIR / "00_sora_intro_normalised.mp4"
    if not source.exists():
        return None
    PART_DIR.mkdir(parents=True, exist_ok=True)
    if output.exists() and not force:
        return output
    overlay = make_intro_overlay()
    run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(source),
            "-loop",
            "1",
            "-i",
            str(overlay),
            "-f",
            "lavfi",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-filter_complex",
            f"[0:v]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={WIDTH}:{HEIGHT},fps={FPS}[base];"
            f"[1:v]format=rgba[overlay];"
            f"[base][overlay]overlay=0:0:format=auto,format=yuv420p[v]",
            "-map",
            "[v]",
            "-map",
            "2:a",
            "-t",
            str(INTRO_SECONDS),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "24",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )
    return output


def concat_videos(parts: list[Path]) -> None:
    concat = PART_DIR / "course.concat.txt"
    concat.write_text("\n".join(f"file '{path}'" for path in parts) + "\n", encoding="utf-8")
    run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(FINAL_VIDEO),
        ]
    )


def timestamp(seconds: float, srt: bool = False) -> str:
    milliseconds = int(round(seconds * 1000))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    separator = "," if srt else ":"
    if srt:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}{separator}{millis:03d}"
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def caption_chunks(text: str, max_words: int = 15) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks: list[str] = []
    current: list[str] = []
    for sentence in sentences:
        words = sentence.split()
        while words:
            room = max_words - len(current)
            current.extend(words[:room])
            words = words[room:]
            if len(current) >= max_words:
                chunks.append(" ".join(current))
                current = []
        if current and len(current) >= 8:
            chunks.append(" ".join(current))
            current = []
    if current:
        chunks.append(" ".join(current))
    return chunks


def write_captions_and_chapters(lessons: list[dict], durations: list[float], intro_duration: float) -> None:
    srt_lines: list[str] = []
    chapters: list[str] = ["00:00:00 Course introduction"]
    cue = 1
    cursor = intro_duration
    for lesson, duration in zip(lessons, durations):
        chapters.append(f"{timestamp(cursor)} {lesson['id']} — {lesson['title']}")
        chunks = caption_chunks(lesson["narration"])
        weights = [max(1, len(chunk)) for chunk in chunks]
        total_weight = sum(weights)
        local = cursor
        for chunk, weight in zip(chunks, weights):
            chunk_duration = duration * weight / total_weight
            end = local + chunk_duration
            srt_lines.extend(
                [
                    str(cue),
                    f"{timestamp(local, True)} --> {timestamp(end, True)}",
                    chunk,
                    "",
                ]
            )
            cue += 1
            local = end
        cursor += duration
    FINAL_CAPTIONS.write_text("\n".join(srt_lines), encoding="utf-8")
    YOUTUBE_DIR.mkdir(parents=True, exist_ok=True)
    (YOUTUBE_DIR / "chapters.txt").write_text("\n".join(chapters) + "\n", encoding="utf-8")


def make_thumbnail() -> None:
    YOUTUBE_DIR.mkdir(parents=True, exist_ok=True)
    sora = ROOT / "artifacts" / "sora_intro.mp4"
    frame = ROOT / "artifacts" / "thumbnail_source.jpg"
    if sora.exists():
        run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                "3",
                "-i",
                str(sora),
                "-frames:v",
                "1",
                str(frame),
            ]
        )
        base = Image.open(frame).convert("RGB").resize((1280, 720))
        base = ImageEnhance.Contrast(base).enhance(1.08)
        base = ImageEnhance.Color(base).enhance(0.82)
        overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        overlay_draw.rectangle((0, 0, 1280, 720), fill=(2, 10, 20, 105))
        overlay_draw.rectangle((0, 0, 760, 720), fill=(2, 10, 20, 150))
        base = Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")
    else:
        base = background().resize((1280, 720))

    draw = ImageDraw.Draw(base, "RGBA")
    rounded(draw, (52, 52, 286, 104), 24, (36, 222, 185, 235))
    draw.text((78, 63), "FULL COURSE", font=font(24, bold=True), fill="#06141F")
    y = 145
    for line, size in [("REST ASSURED", 67), ("API TESTING", 67), ("JAVA", 64)]:
        draw.text((52, y), line, font=font(size, bold=True), fill="#FFFFFF")
        y += 78
    rounded(draw, (52, 420, 694, 490), 20, (8, 20, 34, 220), (81, 237, 206, 120), 2)
    draw.text((78, 439), "BEGINNER → FRAMEWORK → AI", font=font(27, bold=True), fill="#72F0D5")
    rounded(draw, (52, 536, 290, 638), 28, (255, 190, 51, 245))
    draw.text((85, 555), "2+ HOURS", font=font(37, bold=True), fill="#111821")
    output = YOUTUBE_DIR / "thumbnail.jpg"
    base.save(output, quality=94, optimize=True)


def write_youtube_package(lessons: list[dict], total_duration: float) -> None:
    YOUTUBE_DIR.mkdir(parents=True, exist_ok=True)
    title = "REST Assured API Testing Full Course 2026 (Java) | Beginner to Framework + AI"
    (YOUTUBE_DIR / "title.txt").write_text(title + "\n", encoding="utf-8")
    chapters = (YOUTUBE_DIR / "chapters.txt").read_text(encoding="utf-8")
    description = f"""Learn REST Assured API testing with Java in this complete, project-based full course.
Start with HTTP and your first test, then build CRUD workflows, JSON/XML assertions, authentication,
schema validation, reusable specifications, filters, CI, a maintainable API automation framework,
and a safe AI-assisted testing workflow.

COURSE PROJECT
• REST Assured 6.0.0 with Java 17+
• Maven and JUnit 5
• 28 verified passing API tests
• Deterministic local Books API
• GET, POST, PUT, PATCH, DELETE
• JsonPath, XmlPath, POJOs, generics, JSON Schema, multipart
• Basic and bearer authentication
• Framework architecture and GitHub Actions
• OpenAPI-driven AI test design

CHAPTERS
{chapters}

SOURCE CODE
Add your public repository link here before publishing.

SEARCH TOPICS
REST Assured API testing tutorial, REST Assured full course, REST Assured tutorial for beginners,
API testing with Java, RestAssured framework, Java API automation, JUnit 5, Maven, JSON schema
validation, OAuth bearer token testing, API automation framework, OpenAPI AI testing.

Synthetic-content note: this video uses OpenAI-generated narration and an AI-generated introductory
visual. The source code, assertions, technical claims, and all 28 automated tests were independently
verified. Set YouTube Studio's altered/synthetic content disclosure to Yes during upload.

Approximate duration: {timestamp(total_duration)}

#RestAssured #APITesting #Java #TestAutomation #SoftwareTesting
"""
    (YOUTUBE_DIR / "description.md").write_text(description, encoding="utf-8")
    tags = [
        "rest assured api testing",
        "rest assured full course",
        "rest assured tutorial for beginners",
        "rest assured java",
        "api testing full course",
        "api testing with java",
        "restassured framework",
        "java api automation",
        "rest assured junit 5",
        "rest assured maven",
        "json schema validation",
        "api automation framework",
        "oauth api testing",
        "openapi testing",
        "ai software testing",
        "sdet tutorial",
        "software testing",
        "test automation",
    ]
    (YOUTUBE_DIR / "tags.txt").write_text(", ".join(tags) + "\n", encoding="utf-8")
    (YOUTUBE_DIR / "pinned-comment.md").write_text(
        "Which section should become a separate deep-dive next: OAuth, framework architecture, "
        "WireMock, or AI-assisted test design? The course project and chapters are in the description.\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
    if args.limit:
        lessons = lessons[: args.limit]
    render_images(lessons, args.force)

    parts: list[Path] = []
    intro = normalise_intro(args.force)
    intro_duration = INTRO_SECONDS if intro else 0.0
    if intro:
        parts.append(intro)

    durations: list[float] = []
    for index, lesson in enumerate(lessons):
        part, duration = render_lesson_video(lesson, index, len(lessons), args.force)
        parts.append(part)
        durations.append(duration)

    FINAL_VIDEO.parent.mkdir(parents=True, exist_ok=True)
    concat_videos(parts)
    total_duration = intro_duration + sum(durations)
    write_captions_and_chapters(lessons, durations, intro_duration)
    write_youtube_package(lessons, total_duration)
    make_thumbnail()
    print(f"Final video: {FINAL_VIDEO}")
    print(f"Duration: {timestamp(total_duration)}")
    print(f"Captions: {FINAL_CAPTIONS}")


if __name__ == "__main__":
    main()
