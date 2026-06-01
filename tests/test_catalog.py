from ai_ecosystem_tools.catalog import load_catalog
from ai_ecosystem_tools.scoring import rank_models, shortlist_assessment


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
    assert ranked[0].confidence_percent <= 90


def test_shortlist_assessment_caps_confidence_and_declares_scope() -> None:
    catalog = load_catalog()
    task = catalog.get_task("customer-support")
    ranked = rank_models(catalog.models, task, limit=3)
    assessment = shortlist_assessment(ranked, task)
    assert assessment["confidence_cap"] == 90
    assert 0 <= assessment["confidence_percent"] <= assessment["confidence_cap"]
    assert assessment["scope"] == "shortlist"


def test_shortlist_assessment_does_not_award_unmatched_priced_models() -> None:
    catalog = load_catalog()
    task = catalog.get_task("privacy-sensitive")
    ranked = rank_models(catalog.models, task, limit=3)
    assessment = shortlist_assessment(ranked, task)
    assert assessment["confidence_percent"] < assessment["confidence_cap"]
    assert "task-matching candidate pricing needs" in assessment["basis"][-1]
