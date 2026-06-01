import pytest

from ai_ecosystem_tools.catalog import load_catalog


def test_estimated_cost_uses_input_and_output_prices() -> None:
    catalog = load_catalog()
    model = catalog.get_model("gpt-5.4-mini")
    assert model.estimated_cost(input_tokens=1_000_000, output_tokens=1_000_000) == pytest.approx(
        2.625
    )


def test_open_weight_cost_is_unknown() -> None:
    catalog = load_catalog()
    model = catalog.get_model("llama-open-weight")
    assert model.estimated_cost(input_tokens=100, output_tokens=100) is None
