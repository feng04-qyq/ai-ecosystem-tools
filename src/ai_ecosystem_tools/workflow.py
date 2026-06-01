from __future__ import annotations

from typing import Any

from ai_ecosystem_tools.catalog import Catalog, Model, TaskProfile
from ai_ecosystem_tools.scoring import rank_models, shortlist_assessment

PLAN_CONFIDENCE_CAP = 90

PLAN_LIMITATIONS = (
    "plan is a pre-launch checklist, not a replacement for security review.",
    "plan is not a replacement for vendor evaluation or production monitoring.",
)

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
    model_assessment = shortlist_assessment(ranked, task)
    recommendations = [
        _recommendation_row(
            score.model,
            score.score,
            score.matched_strengths,
            score.confidence_percent,
            score.cautions,
            requests_per_day,
            input_tokens,
            output_tokens,
            monthly_budget,
        )
        for score in ranked
    ]
    risk_controls = _risk_controls(task)
    readiness = _readiness_assessment(
        model_assessment=model_assessment,
        task=task,
        recommendations=recommendations,
        risk_controls=risk_controls,
        monthly_budget=monthly_budget,
    )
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
        "readiness": readiness,
        "limitations": list(PLAN_LIMITATIONS),
        "recommendations": recommendations,
        "risk_controls": risk_controls,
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
    confidence_percent: int,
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
        "confidence_percent": confidence_percent,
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


def _readiness_assessment(
    model_assessment: dict[str, object],
    task: TaskProfile,
    recommendations: list[dict[str, Any]],
    risk_controls: list[dict[str, str]],
    monthly_budget: float | None,
) -> dict[str, object]:
    priced_recommendations = [row for row in recommendations if row["monthly_usd"] is not None]
    budget_known = monthly_budget is not None
    within_budget = any(row["budget_status"] == "within-budget" for row in recommendations)
    risk_coverage = _coverage(len(risk_controls), len(task.pain_points))
    success_metric_coverage = _coverage(len(task.success_metrics), 4)
    if budget_known:
        budget_component = 15 if within_budget else 0
    else:
        budget_component = 8 if priced_recommendations else 0
    percent = min(
        PLAN_CONFIDENCE_CAP,
        round(
            (int(model_assessment["confidence_percent"]) * 0.45)
            + (risk_coverage * 20)
            + (success_metric_coverage * 10)
            + budget_component
            + 5
        ),
    )
    blockers: list[str] = []
    if not recommendations:
        blockers.append("no model recommendations were produced")
    if monthly_budget is not None and not within_budget:
        blockers.append("no recommendation is within the monthly budget")
    if not task.success_metrics:
        blockers.append("task profile has no success metrics")
    return {
        "confidence_percent": percent,
        "confidence_cap": PLAN_CONFIDENCE_CAP,
        "scope": "pre-launch checklist",
        "basis": [
            f"model shortlist confidence is {model_assessment['confidence_percent']}%",
            f"risk controls cover {len(risk_controls)}/{len(task.pain_points)} pain points",
            f"task profile defines {len(task.success_metrics)} success metrics",
            "at least one recommendation is within budget"
            if within_budget
            else "budget fit is not proven",
        ],
        "blockers": blockers,
        "required_next_validation": [
            "run a task-specific evaluation set",
            "complete security and privacy review",
            "complete vendor or hosting review",
            "monitor production latency, cost, errors, and quality drift",
        ],
    }


def _coverage(matched: int, required: int) -> float:
    if required <= 0:
        return 1.0
    return min(matched / required, 1.0)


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
