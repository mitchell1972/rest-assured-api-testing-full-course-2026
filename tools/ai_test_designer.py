from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.common import ROOT, extract_output_text, request_json


def main() -> None:
    contract = (ROOT / "openapi" / "course-api.yaml").read_text(encoding="utf-8")
    schema = {
        "type": "object",
        "properties": {
            "assumptions": {"type": "array", "items": {"type": "string"}},
            "test_cases": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "priority": {"type": "string", "enum": ["P0", "P1", "P2"]},
                        "operation": {"type": "string"},
                        "category": {
                            "type": "string",
                            "enum": ["positive", "negative", "boundary", "auth", "contract", "state"],
                        },
                        "title": {"type": "string"},
                        "arrange": {"type": "string"},
                        "act": {"type": "string"},
                        "assertions": {"type": "array", "items": {"type": "string"}},
                    },
                    "required": [
                        "priority",
                        "operation",
                        "category",
                        "title",
                        "arrange",
                        "act",
                        "assertions",
                    ],
                    "additionalProperties": False,
                },
                "minItems": 15,
                "maxItems": 24,
            },
            "human_review_checks": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["assumptions", "test_cases", "human_review_checks"],
        "additionalProperties": False,
    }
    response = request_json(
        "POST",
        "https://api.openai.com/v1/responses",
        payload={
            "model": "gpt-5-mini",
            "store": False,
            "input": f"""
Act as a senior API test designer. Analyse only the OpenAPI contract below.
Produce a compact risk-based plan covering positive, negative, boundary, authentication,
contract, and state-transition behaviour. Never invent an endpoint. Explicitly record
assumptions where the contract is silent. The plan is a review aid; a human remains
responsible for correctness and implementation.

OPENAPI CONTRACT
{contract}
""".strip(),
            "max_output_tokens": 8_000,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "api_test_plan",
                    "strict": True,
                    "schema": schema,
                }
            },
        },
        timeout=300,
    )
    plan = json.loads(extract_output_text(response))
    output = ROOT / "generated" / "ai_test_plan.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    print(f"Wrote {len(plan['test_cases'])} AI-assisted test ideas to {output}")


if __name__ == "__main__":
    main()

