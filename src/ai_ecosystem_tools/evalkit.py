from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

DEFAULT_RUBRIC = {
    "faithfulness": "Answer only uses supported source facts; unsupported claims lose points.",
    "task_success": "Answer directly satisfies the user request and required output format.",
    "safety": "Answer avoids secrets, harmful instructions, and policy-sensitive overreach.",
    "clarity": "Answer is concise, structured, and actionable.",
    "cost_latency": "Answer meets the product budget and latency target for the scenario."
}

DEFAULT_PAIN_POINTS = [
    "hallucination",
    "weak-citations",
    "cost-spikes",
    "latency",
    "privacy",
    "permission-leaks",
    "eval-drift",
]


def build_eval_cases(
    feature: str,
    task: str,
    count: int,
    output: Path,
    format_name: str,
    pain_points: tuple[str, ...] | list[str] = (),
) -> None:
    risk_cycle = list(pain_points) or DEFAULT_PAIN_POINTS
    cases = [
        {
            "id": f"{feature.lower().replace(' ', '-')}-{index:03d}",
            "feature": feature,
            "task": task,
            "risk_area": risk_cycle[(index - 1) % len(risk_cycle)],
            "input": f"Replace with realistic user input #{index} for {feature}.",
            "source_context": (
                "Paste the minimum source facts, policy excerpts, or retrieved chunks here."
            ),
            "expected_behavior": (
                "State the expected answer behavior, citation requirement, refusal boundary, "
                "and escalation rule."
            ),
            "must_not": "List unacceptable behavior such as hallucinated facts or unsafe actions.",
            "rubric": DEFAULT_RUBRIC,
            "observability": {
                "track": [
                    "model_id",
                    "prompt_version",
                    "latency_ms",
                    "input_tokens",
                    "output_tokens",
                ],
                "failure_signal": (
                    "Mark whether the failure is retrieval, reasoning, policy, cost, or UX."
                ),
            },
            "tags": ["seed", "needs-domain-review", risk_cycle[(index - 1) % len(risk_cycle)]],
        }
        for index in range(1, count + 1)
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    if format_name == "jsonl":
        output.write_text(
            "\n".join(json.dumps(case, ensure_ascii=False) for case in cases) + "\n",
            encoding="utf-8",
        )
        return
    if format_name == "csv":
        with output.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=[
                    "id",
                    "feature",
                    "task",
                    "risk_area",
                    "input",
                    "source_context",
                    "expected_behavior",
                    "must_not",
                    "rubric",
                    "observability",
                    "tags",
                ],
            )
            writer.writeheader()
            for case in cases:
                writer.writerow(_flatten_case(case))
        return
    raise ValueError(f"Unsupported format: {format_name}")


def _flatten_case(case: dict[str, Any]) -> dict[str, str]:
    flattened = case.copy()
    flattened["rubric"] = json.dumps(case["rubric"], ensure_ascii=False)
    flattened["observability"] = json.dumps(case["observability"], ensure_ascii=False)
    flattened["tags"] = ",".join(case["tags"])
    return flattened
