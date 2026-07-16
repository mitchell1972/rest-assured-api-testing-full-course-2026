from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.common import ROOT, load_openai_key


LESSONS_PATH = ROOT / "generated" / "course_lessons.json"
AUDIO_DIR = ROOT / "artifacts" / "audio"


def split_text(text: str, limit: int = 3_700) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        candidate = f"{current} {sentence}".strip()
        if len(candidate) <= limit:
            current = candidate
            continue
        if current:
            chunks.append(current)
        if len(sentence) <= limit:
            current = sentence
        else:
            words = sentence.split()
            current = ""
            for word in words:
                candidate = f"{current} {word}".strip()
                if len(candidate) > limit:
                    chunks.append(current)
                    current = word
                else:
                    current = candidate
    if current:
        chunks.append(current)
    return chunks


def create_speech(text: str, output: Path, model: str, voice: str, speed: float) -> None:
    response = requests.post(
        "https://api.openai.com/v1/audio/speech",
        headers={
            "Authorization": f"Bearer {load_openai_key()}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "voice": voice,
            "input": text,
            "instructions": (
                "Warm, confident professional technical instructor. Natural British-neutral English. "
                "Clear and conversational, with short pauses between ideas. Energetic but never salesy. "
                "Pronounce REST Assured as two words and API as A P I. Do not rush code terms."
            ),
            "response_format": "mp3",
            "speed": speed,
        },
        timeout=300,
    )
    response.raise_for_status()
    output.write_bytes(response.content)


def concat_parts(parts: list[Path], output: Path) -> None:
    concat_file = output.with_suffix(".concat.txt")
    concat_file.write_text(
        "\n".join(f"file '{part.name}'" for part in parts) + "\n",
        encoding="utf-8",
    )
    subprocess.run(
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
            concat_file.name,
            "-c",
            "copy",
            output.name,
        ],
        cwd=output.parent,
        check=True,
    )
    concat_file.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="gpt-4o-mini-tts-2025-12-15")
    parser.add_argument("--voice", default="cedar")
    parser.add_argument("--speed", type=float, default=0.92)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
    if args.limit:
        lessons = lessons[: args.limit]
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    for lesson in lessons:
        final_path = AUDIO_DIR / f"{lesson['id']}.mp3"
        if not args.force and final_path.exists() and final_path.stat().st_size > 10_000:
            print(f"Audio {lesson['id']} already exists")
            continue
        chunks = split_text(lesson["narration"])
        parts: list[Path] = []
        for index, chunk in enumerate(chunks, start=1):
            part = AUDIO_DIR / f"{lesson['id']}.part{index:02d}.mp3"
            if not part.exists() or part.stat().st_size < 5_000:
                print(f"Generating lesson {lesson['id']} audio part {index}/{len(chunks)}")
                create_speech(chunk, part, args.model, args.voice, args.speed)
            parts.append(part)
        concat_parts(parts, final_path)
        for part in parts:
            part.unlink(missing_ok=True)
        print(f"Saved {final_path.name}")


if __name__ == "__main__":
    main()
