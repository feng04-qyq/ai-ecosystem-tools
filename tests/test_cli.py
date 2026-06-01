import json

import pytest

from ai_ecosystem_tools.cli import main


def test_models_command_lists_catalog(capsys) -> None:
    exit_code = main(["models", "--provider", "deepseek", "--format", "csv"])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "deepseek-v4-flash" in output
    assert "DeepSeek" in output


def test_models_command_rejects_unknown_provider(capsys) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["models", "--provider", "missing-provider"])
    captured = capsys.readouterr()
    assert exc_info.value.code == 2
    assert "No models matched provider filter" in captured.err


def test_tasks_command_lists_profiles(capsys) -> None:
    exit_code = main(["tasks", "--format", "csv"])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "agentic-coding" in output
    assert "rag-qa" in output


def test_choose_model_json_command(capsys) -> None:
    exit_code = main(["choose-model", "customer-support", "--limit", "1", "--format", "json"])
    output = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert len(output["recommendations"]) == 1
    assert output["assessment"]["confidence_cap"] == 90
    assert output["assessment"]["scope"] == "shortlist"
    assert "not a replacement for real business evaluation" in output["assessment"][
        "limitations"
    ][0]
    assert output["recommendations"][0]["confidence_percent"] <= 90


def test_choose_model_privacy_assessment_does_not_use_unmatched_priced_models(
    capsys,
) -> None:
    exit_code = main(["choose-model", "privacy-sensitive", "--limit", "3", "--format", "json"])
    output = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert output["assessment"]["confidence_percent"] < output["assessment"]["confidence_cap"]
    assert "task-matching candidate pricing needs" in output["assessment"]["basis"][-1]


def test_estimate_cost_supports_days(capsys) -> None:
    exit_code = main(
        [
            "estimate-cost",
            "--model",
            "gpt-5.4-mini",
            "--input-tokens",
            "1000",
            "--output-tokens",
            "1000",
            "--requests",
            "10",
            "--days",
            "30",
            "--format",
            "json",
        ]
    )
    output = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert output[0]["days"] == 30
    assert output[0]["requests"] == 300


def test_plan_command_links_tools(capsys) -> None:
    exit_code = main(
        [
            "plan",
            "customer-support",
            "--feature",
            "Support bot",
            "--requests",
            "100",
            "--monthly-budget",
            "50",
        ]
    )
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "AI adoption plan: Support bot" in output
    assert "aiec choose-model customer-support" in output
    assert "aiec evalkit --profile customer-support" in output


def test_plan_json_includes_workflow_sections(capsys) -> None:
    exit_code = main(
        [
            "plan",
            "rag-qa",
            "--feature",
            "Citation bot",
            "--path",
            "examples",
            "--limit",
            "2",
            "--format",
            "json",
        ]
    )
    output = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert output["task"]["id"] == "rag-qa"
    assert output["recommendations"]
    assert output["traffic"]["requests_per_day"] == 10_000
    assert output["risk_controls"]
    assert output["next_commands"]
    assert "evidence" in output
    assert output["readiness"]["confidence_cap"] == 90
    assert output["readiness"]["scope"] == "pre-launch checklist"
    assert "production latency" in output["readiness"]["required_next_validation"][-1]
    assert "not a replacement for security review" in output["limitations"][0]


def test_plan_with_over_budget_options_withholds_budget_credit(capsys) -> None:
    exit_code = main(
        [
            "plan",
            "customer-support",
            "--feature",
            "Support bot",
            "--requests",
            "100",
            "--monthly-budget",
            "0.001",
            "--format",
            "json",
        ]
    )
    output = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert "no recommendation is within the monthly budget" in output["readiness"]["blockers"]
    assert output["readiness"]["confidence_percent"] < output["readiness"]["confidence_cap"]
    assert "budget fit is not proven" in output["readiness"]["basis"]


def test_rag_search_json_reports_lexical_confidence_and_limits(capsys) -> None:
    exit_code = main(
        [
            "rag-search",
            "citation escalation",
            "--path",
            "examples",
            "--format",
            "json",
        ]
    )
    output = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert output["confidence"]["scope"] == "lexical evidence search"
    assert output["confidence"]["confidence_cap"] == 70
    assert "not production-grade support search" in output["limitations"][0]


def test_positive_integer_validation_rejects_negative_limit(capsys) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["choose-model", "rag-qa", "--limit", "-1"])
    captured = capsys.readouterr()
    assert exc_info.value.code == 2
    assert "must be a positive integer" in captured.err


@pytest.mark.parametrize(
    "argv",
    [
        [
            "estimate-cost",
            "--input-tokens",
            "0",
            "--output-tokens",
            "100",
        ],
        [
            "evalkit",
            "--feature",
            "Support bot",
            "--task",
            "Answer with citations",
            "--count",
            "0",
            "--output",
            "tmp.jsonl",
        ],
    ],
)
def test_positive_integer_validation_rejects_zero_values(argv, capsys) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(argv)
    captured = capsys.readouterr()
    assert exc_info.value.code == 2
    assert "must be a positive integer" in captured.err
