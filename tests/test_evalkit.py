import json
from pathlib import Path

from ai_ecosystem_tools.evalkit import build_eval_cases


def test_evalkit_writes_jsonl(tmp_path: Path) -> None:
    output = tmp_path / "cases.jsonl"
    build_eval_cases("Support bot", "Answer with citations", 2, output, "jsonl")
    lines = output.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["feature"] == "Support bot"
