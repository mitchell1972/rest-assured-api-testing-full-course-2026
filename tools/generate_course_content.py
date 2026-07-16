from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from course_blueprint import LESSONS
from tools.common import ROOT, extract_output_text, request_json, safe_read


OUTPUT = ROOT / "generated" / "course_lessons.json"
RESPONSES = ROOT / "generated" / "api-responses"


LESSON_SCHEMA = {
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "module": {"type": "string"},
        "title": {"type": "string"},
        "hook": {"type": "string"},
        "narration": {"type": "string"},
        "bullets": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 4,
            "maxItems": 4,
        },
        "demo_steps": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 3,
            "maxItems": 5,
        },
        "recap": {"type": "string"},
        "code_path": {"type": "string"},
    },
    "required": [
        "id",
        "module",
        "title",
        "hook",
        "narration",
        "bullets",
        "demo_steps",
        "recap",
        "code_path",
    ],
    "additionalProperties": False,
}


def prompt_for(batch: list[dict]) -> str:
    source_blocks = []
    for lesson in batch:
        source = safe_read(lesson["code_path"])
        source_blocks.append(
            "\n".join(
                [
                    f"LESSON {lesson['id']}: {lesson['module']} — {lesson['title']}",
                    "Required topics:",
                    *[f"- {topic}" for topic in lesson["topics"]],
                    f"Verified code path: {lesson['code_path'] or 'none'}",
                    "Verified source excerpt:",
                    source or "(concept lesson; no source excerpt)",
                ]
            )
        )

    return f"""
Write professional spoken scripts for a YouTube course titled:
"REST Assured API Testing Full Course 2026 (Java) | Beginner to Framework + AI".

Audience: beginners who know basic Java, plus working QA engineers who want a production-minded framework.
Voice: warm, precise, practical technical instructor. Natural spoken English, not a textbook and not hype.

For every lesson:
- Return the exact supplied id, module, title, and code_path.
- Write 520 to 650 words of narration. This is voice-over, so do not use markdown, headings, bullets, URLs, or code fences inside narration.
- Open with a concrete reason the lesson matters.
- Explain the mental model before syntax.
- Refer only to facts and code supported by the supplied topics and source excerpt.
- When describing code, pronounce symbols naturally and explain intent; do not read every punctuation mark.
- Include one common mistake and how to avoid it.
- State when a technique is not sufficient on its own.
- End by connecting naturally to the next skill.
- Do not claim REST Assured performs load testing or complete security testing.
- Say "REST Assured" as two words. Use "API" normally.
- The four slide bullets must be short, specific, and non-repetitive.
- Demo steps must describe actions visible in the verified course project.
- The recap is one concise sentence.

Verified release facts for the course:
- REST Assured 6.0.0 was released in December 2025 and requires Java 17 or newer.
- REST Assured 5.5.7 is the maintained Java 8 compatible line.
- The project compiles at Java 17 and the verified Maven suite contains 28 passing tests.

Lessons to write:

{chr(10).join(source_blocks)}
""".strip()


def generate_batch(batch: list[dict], model: str) -> list[dict]:
    first_id = batch[0]["id"]
    last_id = batch[-1]["id"]
    cached_path = RESPONSES / f"lessons_{first_id}_{last_id}.json"
    if cached_path.exists():
        print(f"Reusing cached OpenAI response for lessons {first_id}–{last_id}")
        response = json.loads(cached_path.read_text(encoding="utf-8"))
        parsed = json.loads(extract_output_text(response))
        return normalize_lessons(parsed["lessons"], batch)

    schema = {
        "type": "object",
        "properties": {
            "lessons": {
                "type": "array",
                "items": LESSON_SCHEMA,
                "minItems": len(batch),
                "maxItems": len(batch),
            }
        },
        "required": ["lessons"],
        "additionalProperties": False,
    }
    response = request_json(
        "POST",
        "https://api.openai.com/v1/responses",
        payload={
            "model": model,
            "store": False,
            "input": prompt_for(batch),
            "max_output_tokens": 12_000,
            "text": {
                "verbosity": "high",
                "format": {
                    "type": "json_schema",
                    "name": "course_lesson_batch",
                    "strict": True,
                    "schema": schema,
                },
            },
        },
        timeout=300,
    )
    RESPONSES.mkdir(parents=True, exist_ok=True)
    cached_path.write_text(
        json.dumps(response, indent=2), encoding="utf-8"
    )
    parsed = json.loads(extract_output_text(response))
    return normalize_lessons(parsed["lessons"], batch)


def normalize_lessons(generated: list[dict], requested: list[dict]) -> list[dict]:
    if len(generated) != len(requested):
        raise RuntimeError(
            f"Expected {len(requested)} generated lessons but received {len(generated)}"
        )
    normalized = []
    for item, source in zip(generated, requested):
        item["id"] = source["id"]
        item["module"] = source["module"]
        item["title"] = source["title"]
        item["code_path"] = source["code_path"]
        normalized.append(item)
    return normalized


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="gpt-5-mini")
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    selected = LESSONS[: args.limit] if args.limit else LESSONS
    existing: dict[str, dict] = {}
    if OUTPUT.exists():
        existing = {item["id"]: item for item in json.loads(OUTPUT.read_text(encoding="utf-8"))}

    for start in range(0, len(selected), args.batch_size):
        batch = selected[start : start + args.batch_size]
        missing = [lesson for lesson in batch if lesson["id"] not in existing]
        if not missing:
            print(f"Lessons {batch[0]['id']}–{batch[-1]['id']} already exist")
            continue
        print(f"Generating lessons {missing[0]['id']}–{missing[-1]['id']} with {args.model}")
        generated = generate_batch(missing, args.model)
        for item in generated:
            existing[item["id"]] = item
        ordered = [existing[lesson["id"]] for lesson in selected if lesson["id"] in existing]
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
        words = sum(len(item["narration"].split()) for item in ordered)
        print(f"Saved {len(ordered)} lessons / {words:,} narration words")

    final = json.loads(OUTPUT.read_text(encoding="utf-8"))
    missing_ids = [lesson["id"] for lesson in selected if lesson["id"] not in {x["id"] for x in final}]
    if missing_ids:
        raise SystemExit(f"Missing generated lessons: {', '.join(missing_ids)}")
    total_words = sum(len(item["narration"].split()) for item in final)
    print(f"Complete: {len(final)} lessons, {total_words:,} words, about {total_words / 148:.1f} minutes")


if __name__ == "__main__":
    main()
