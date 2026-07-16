from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import requests


ROOT = Path(__file__).resolve().parents[1]


def load_openai_key() -> str:
    value = os.environ.get("OPENAI_API_KEY")
    if value:
        return value

    candidates = [
        ROOT / ".env.local",
        ROOT.parent / ".env.local",
        ROOT / ".env",
        ROOT.parent / ".env",
    ]
    for path in candidates:
        if not path.exists():
            continue
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, raw_value = line.split("=", 1)
            if name.strip() == "OPENAI_API_KEY":
                return raw_value.strip().strip('"').strip("'")
    raise RuntimeError("OPENAI_API_KEY was not found in the environment or a parent .env.local file")


def openai_headers(content_type: str = "application/json") -> dict[str, str]:
    headers = {"Authorization": f"Bearer {load_openai_key()}"}
    if content_type:
        headers["Content-Type"] = content_type
    return headers


def request_json(
    method: str,
    url: str,
    *,
    payload: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
    timeout: int = 180,
    attempts: int = 5,
) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            response = requests.request(
                method,
                url,
                headers=openai_headers("" if data is not None else "application/json"),
                json=payload,
                data=data,
                timeout=timeout,
            )
            if response.status_code in {408, 409, 429, 500, 502, 503, 504}:
                delay = min(2 ** attempt, 20)
                print(f"OpenAI returned HTTP {response.status_code}; retrying in {delay}s")
                time.sleep(delay)
                continue
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, json.JSONDecodeError) as exc:
            last_error = exc
            if attempt == attempts:
                break
            delay = min(2 ** attempt, 20)
            print(f"OpenAI request failed; retrying in {delay}s")
            time.sleep(delay)
    raise RuntimeError(f"OpenAI request failed after {attempts} attempts: {last_error}")


def extract_output_text(response: dict[str, Any]) -> str:
    chunks: list[str] = []
    for item in response.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                chunks.append(content.get("text", ""))
    if not chunks:
        raise RuntimeError("The OpenAI response contained no output_text")
    return "".join(chunks)


def safe_read(path_text: str, max_chars: int = 9_000) -> str:
    if not path_text:
        return ""
    path = ROOT / path_text
    if path.is_dir():
        names = sorted(
            str(child.relative_to(ROOT))
            for child in path.rglob("*")
            if child.is_file() and "target" not in child.parts
        )
        return "\n".join(names)[:max_chars]
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")[:max_chars]

