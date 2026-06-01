from ai_ecosystem_tools.cli import main


def test_tasks_command_lists_profiles(capsys) -> None:
    exit_code = main(["tasks", "--format", "csv"])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "agentic-coding" in output
    assert "rag-qa" in output


def test_choose_model_json_command(capsys) -> None:
    exit_code = main(["choose-model", "customer-support", "--limit", "1", "--format", "json"])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "recommendations" in output
