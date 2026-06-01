from __future__ import annotations

from typing import Any

from ai_ecosystem_tools.catalog import Catalog, Model, TaskProfile
from ai_ecosystem_tools.scoring import rank_models

RISK_MITIGATIONS = {
    "hallucination": "Require citations, add unsupported-answer evals, and log source coverage.",
    "weak-citations": "Use RAG search before generation and test citation faithfulness in evalkit.",
    "cost-spikes": (
        "Set a monthly budget, route simple requests to cheaper models, and monitor tokens."
    ),
    "latency": (
        "Prefer fast tiers for first response, cache stable answers, and reserve heavy models."
    ),
    "privacy": (
        "Keep sensitive corpora in controlled storage and evaluate open-weight/private hosting."
    ),
    "stale-knowledge": "Refresh source docs and catalog snapshots before production decisions.",
    "tool-errors": (
        "Wrap tool calls with timeouts, retries, idempotency keys, and user-visible fallbacks."
    ),
    "permission-leaks": "Filter retrieval by user permissions and include denial cases in evals.",
    "eval-drift": "Run a small golden set on every prompt, model, or retrieval change.",
}


def build_adoption_plan(
    catalog: Catalog,
    task_id: str,
    feature: str,
    requests_per_day: int,
    input_tokens: int,
    output_tokens: int,
    limit: int,
    monthly_budget: float | None,
) -> dict[str, Any]:
    task = catalog.get_task(task_id)
    ranked = rank_models(catalog.models, task, limit=limit)
    recommendations = [
        _recommendation_row(
            score.model,
            score.score,
            score.matched_strengths,
            score.cautions,
            requests_per_day,
            input_tokens,
            output_tokens,
            monthly_budget,
        )
        for score in ranked
    ]
    return {
        "feature": feature,
        "task": {
            "id": task.id,
            "label": task.label,
            "notes": task.notes,
            "pain_points": list(task.pain_points),
            "success_metrics": list(task.success_metrics),
        },
        "traffic": {
            "requests_per_day": requests_per_day,
            "input_tokens_per_request": input_tokens,
            "output_tokens_per_request": output_tokens,
            "monthly_budget_usd": monthly_budget,
        },
        "recommendations": recommendations,
        "risk_controls": _risk_controls(task),
        "next_commands": _next_commands(
            task,
            feature,
            requests_per_day,
            input_tokens,
            output_tokens,
            limit,
        ),
    }


def _recommendation_row(
    model: Model,
    score: float,
    matched_strengths: tuple[str, ...],
    cautions: tuple[str, ...],
    requests_per_day: int,
    input_tokens: int,
    output_tokens: int,
    monthly_budget: float | None,
) -> dict[str, Any]:
    daily_input_tokens = input_tokens * requests_per_day
    daily_output_tokens = output_tokens * requests_per_day
    daily_cost = model.estimated_cost(daily_input_tokens, daily_output_tokens)
    monthly_cost = None if daily_cost is None else round(daily_cost * 30, 4)
    return {
        "model": model.id,
        "provider": model.provider_name,
        "score": score,
        "latency": model.latency_tier,
        "quality": model.quality_tier,
        "matched_strengths": list(matched_strengths),
        "daily_usd": None if daily_cost is None else round(daily_cost, 4),
        "monthly_usd": monthly_cost,
        "budget_status": _budget_status(monthly_cost, monthly_budget),
        "cautions": list(cautions),
    }


def _budget_status(monthly_cost: float | None, monthly_budget: float | None) -> str:
    if monthly_cost is None:
        return "hosting-cost-required"
    if monthly_budget is None:
        return "not-set"
    if monthly_cost <= monthly_budget:
        return "within-budget"
    return "over-budget"


def _risk_controls(task: TaskProfile) -> list[dict[str, str]]:
    pain_points = task.pain_points or ("hallucination", "cost-spikes", "eval-drift")
    return [
        {
            "pain_point": pain_point,
            "control": RISK_MITIGATIONS.get(
                pain_point,
                "Add a targeted eval case and observability field before launch.",
            ),
        }
        for pain_point in pain_points
    ]


def _next_commands(
    task: TaskProfile,
    feature: str,
    requests_per_day: int,
    input_tokens: int,
    output_tokens: int,
    limit: int,
) -> list[dict[str, str]]:
    quoted_feature = feature.replace('"', "'")
    return [
        {
            "step": "scan",
            "command": "aiec scan",
            "why": "Refresh ecosystem assumptions before choosing a provider.",
        },
        {
            "step": "shortlist",
            "command": f"aiec choose-model {task.id} --limit {limit}",
            "why": "Create a task-aware model shortlist.",
        },
        {
            "step": "cost",
            "command": (
                "aiec estimate-cost "
                f"--input-tokens {input_tokens} "
                f"--output-tokens {output_tokens} "
                f"--requests {requests_per_day} --days 30"
            ),
            "why": "Turn traffic assumptions into a monthly cost envelope.",
        },
        {
            "step": "grounding",
            "command": f'aiec rag-search "{quoted_feature}" --path docs --limit 5',
            "why": "Find source material before writing prompts or answers.",
        },
        {
            "step": "evals",
            "command": (
                f'aiec evalkit --profile {task.id} --feature "{quoted_feature}" '
                f'--task "{task.label}" --count 12 --output evals/{task.id}.jsonl'
            ),
            "why": "Create regression cases for hallucination, cost, safety, and UX.",
        },
    ]
