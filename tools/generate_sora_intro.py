from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.common import ROOT, load_openai_key


JOB_FILE = ROOT / "generated" / "sora_job.json"
OUTPUT = ROOT / "artifacts" / "sora_intro.mp4"


def headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {load_openai_key()}"}


def create_job() -> dict:
    prompt = """
An eight-second photorealistic cinematic opening for a professional software education course.
A confident adult technical instructor in a modern but believable studio stands beside a large
display showing abstract API request and response flows, Java code shapes, JSON braces, and green
test checks. Slow camera dolly in, natural gestures, soft key lighting, subtle depth of field,
premium documentary realism, clean dark navy and teal palette. No logos, no brand marks, no
readable text, no subtitles, no distorted hands, no exaggerated science-fiction effects.
Landscape composition with safe empty space for a title overlay.
""".strip()
    response = requests.post(
        "https://api.openai.com/v1/videos",
        headers=headers(),
        files={
            "model": (None, "sora-2"),
            "prompt": (None, prompt),
            "seconds": (None, "8"),
            "size": (None, "1280x720"),
        },
        timeout=120,
    )
    if not response.ok:
        try:
            detail = response.json().get("error", {})
            raise RuntimeError(
                f"Sora create failed with HTTP {response.status_code}: "
                f"{detail.get('type', 'unknown')} / {detail.get('code', 'unknown')} / "
                f"{detail.get('message', 'no message')}"
            )
        except ValueError:
            response.raise_for_status()
    response.raise_for_status()
    return response.json()


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    JOB_FILE.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists() and OUTPUT.stat().st_size > 100_000:
        print(f"Sora intro already exists at {OUTPUT}")
        return

    if JOB_FILE.exists():
        job = json.loads(JOB_FILE.read_text(encoding="utf-8"))
    else:
        job = create_job()
        JOB_FILE.write_text(json.dumps(job, indent=2), encoding="utf-8")
        print(f"Created Sora job {job['id']}")

    video_id = job["id"]
    while True:
        response = requests.get(
            f"https://api.openai.com/v1/videos/{video_id}",
            headers=headers(),
            timeout=60,
        )
        response.raise_for_status()
        job = response.json()
        JOB_FILE.write_text(json.dumps(job, indent=2), encoding="utf-8")
        print(f"Sora status: {job.get('status')} / {job.get('progress', 0)}%")
        if job.get("status") == "completed":
            break
        if job.get("status") in {"failed", "cancelled"}:
            raise RuntimeError(f"Sora generation did not complete: {job}")
        time.sleep(10)

    content = requests.get(
        f"https://api.openai.com/v1/videos/{video_id}/content",
        headers=headers(),
        timeout=180,
    )
    content.raise_for_status()
    OUTPUT.write_bytes(content.content)
    print(f"Downloaded Sora intro to {OUTPUT}")


if __name__ == "__main__":
    main()
