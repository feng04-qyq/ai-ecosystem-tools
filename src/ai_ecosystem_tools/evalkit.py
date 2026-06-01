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


def build_eval_cases(
    feature: str,
    task: str,
    count: int,
    output: Path,
    format_name: str,
) -> None:
    cases = [
        {
            "id": f"{feature.lower().replace(' ', '-')}-{index:03d}",
            "feature": feature,
            "task": task,
            "input": f"Replace with realistic user input #{index}.",
            "expected_behavior": (
                "State the expected behavior, required citations, and escalation rule."
            ),
            "must_not": "List unacceptable behavior such as hallucinated facts or unsafe actions.",
            "rubric": DEFAULT_RUBRIC,
            "tags": ["seed", "needs-domain-review"]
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
                    "input",
                    "expected_behavior",
                    "must_not",
                    "rubric",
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
    flattened["tags"] = ",".join(case["tags"])
    return flattened
