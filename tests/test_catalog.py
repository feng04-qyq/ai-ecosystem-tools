from ai_ecosystem_tools.catalog import load_catalog
from ai_ecosystem_tools.scoring import rank_models


def test_catalog_loads_models_and_tasks() -> None:
    catalog = load_catalog()
    assert len(catalog.models) >= 5
    assert catalog.get_task("rag-qa").label == "RAG question answering"
    assert "hallucination" in catalog.get_task("customer-support").pain_points
    assert catalog.get_task("rag-qa").success_metrics


def test_model_ranking_returns_requested_limit() -> None:
    catalog = load_catalog()
    task = catalog.get_task("agentic-coding")
    ranked = rank_models(catalog.models, task, limit=3)
    assert len(ranked) == 3
    assert ranked[0].score >= ranked[-1].score
