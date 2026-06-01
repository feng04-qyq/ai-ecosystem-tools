from __future__ import annotations

from dataclasses import dataclass

from ai_ecosystem_tools.catalog import Model, TaskProfile

LATENCY_SCORE = {
    "fast": 3,
    "medium": 2,
    "slow": 1,
    "depends-on-hosting": 1,
}

SHORTLIST_CONFIDENCE_CAP = 90

CHOOSE_MODEL_LIMITATIONS = (
    "choose-model is a shortlist helper, not a replacement for real business evaluation.",
    "Run task-specific evals before selecting a production model.",
)


@dataclass(frozen=True)
class ModelScore:
    model: Model
    score: float
    matched_strengths: tuple[str, ...]
    matched_modalities: tuple[str, ...]
    cautions: tuple[str, ...]
    confidence_percent: int
    confidence_basis: tuple[str, ...]


def score_model(model: Model, task: TaskProfile) -> ModelScore:
    matched_strengths = tuple(
        strength for strength in task.required_strengths if strength in model.strengths
    )
    matched_modalities = tuple(
        modality for modality in task.preferred_modalities if modality in model.modalities
    )
    strength_score = len(matched_strengths) * 18
    modality_score = len(matched_modalities) * 10
    quality_score = model.quality_tier * 8
    latency_score = _latency_score(model, task) * 5
    context_score = min(model.context_tokens / 200_000, 5) * 3
    price_score = _price_score(model)

    cautions: list[str] = []
    if model.quality_tier < task.quality_floor:
        cautions.append(
            f"quality tier {model.quality_tier} is below task floor {task.quality_floor}"
        )
    if model.availability == "open-weight":
        cautions.append("requires hosting and operations planning")
    if not model.price_known:
        cautions.append("API token price is not represented in the catalog")

    total = (
        strength_score
        + modality_score
        + quality_score
        + latency_score
        + context_score
        + price_score
    )
    if model.quality_tier < task.quality_floor:
        total -= 15
    return ModelScore(
        model=model,
        score=round(total, 2),
        matched_strengths=matched_strengths,
        matched_modalities=matched_modalities,
        cautions=tuple(cautions),
        confidence_percent=_model_confidence(model, task, matched_strengths, matched_modalities),
        confidence_basis=_confidence_basis(model, task, matched_strengths, matched_modalities),
    )


def rank_models(models: tuple[Model, ...], task: TaskProfile, limit: int = 5) -> list[ModelScore]:
    scored = [score_model(model, task) for model in models]
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:limit]


def shortlist_assessment(scores: list[ModelScore], task: TaskProfile) -> dict[str, object]:
    matched_strengths = {strength for score in scores for strength in score.matched_strengths}
    matched_modalities = {modality for score in scores for modality in score.matched_modalities}
    strength_coverage = _coverage(len(matched_strengths), len(task.required_strengths))
    modality_coverage = _coverage(len(matched_modalities), len(task.preferred_modalities))
    has_quality_candidate = any(score.model.quality_tier >= task.quality_floor for score in scores)
    has_latency_candidate = any(
        task.latency_preference == "depends-on-hosting"
        or score.model.latency_tier == task.latency_preference
        for score in scores
    )
    task_matching_scores = [
        score
        for score in scores
        if score.matched_strengths
    ]
    has_priced_candidate = any(score.model.price_known for score in task_matching_scores)
    has_low_caution_candidate = any(not score.cautions for score in task_matching_scores)
    percent = min(
        SHORTLIST_CONFIDENCE_CAP,
        round(
            10
            + (strength_coverage * 35)
            + (modality_coverage * 15)
            + (15 if has_quality_candidate else 0)
            + (10 if has_latency_candidate else 0)
            + (10 if has_priced_candidate else 0)
            + (5 if has_low_caution_candidate else 0)
        ),
    )
    missing_strengths = [
        strength for strength in task.required_strengths if strength not in matched_strengths
    ]
    return {
        "confidence_percent": percent,
        "confidence_cap": SHORTLIST_CONFIDENCE_CAP,
        "scope": "shortlist",
        "basis": [
            f"covered {len(matched_strengths)}/{len(task.required_strengths)} required strengths",
            (
                f"covered {len(matched_modalities)}/{len(task.preferred_modalities)} "
                "preferred modalities"
            ),
            "has a candidate at or above the task quality floor"
            if has_quality_candidate
            else "no candidate meets the task quality floor",
            "has a candidate matching the latency preference"
            if has_latency_candidate
            else "no candidate matches the latency preference",
            "has public token pricing for at least one task-matching candidate"
            if has_priced_candidate
            else "task-matching candidate pricing needs hosting or provider verification",
        ],
        "missing_strengths": missing_strengths,
        "limitations": list(CHOOSE_MODEL_LIMITATIONS),
    }


def _latency_score(model: Model, task: TaskProfile) -> int:
    if task.latency_preference == "depends-on-hosting":
        return 2
    if model.latency_tier == task.latency_preference:
        return 3
    return LATENCY_SCORE.get(model.latency_tier, 1)


def _model_confidence(
    model: Model,
    task: TaskProfile,
    matched_strengths: tuple[str, ...],
    matched_modalities: tuple[str, ...],
) -> int:
    strength_coverage = _coverage(len(matched_strengths), len(task.required_strengths))
    modality_coverage = _coverage(len(matched_modalities), len(task.preferred_modalities))
    quality_component = 15 if model.quality_tier >= task.quality_floor else 5
    latency_component = 10 if _latency_score(model, task) >= 3 else 5
    price_component = 10 if model.price_known else 3
    caution_penalty = 5 if model.availability == "open-weight" or not model.price_known else 0
    return max(
        0,
        min(
            SHORTLIST_CONFIDENCE_CAP,
            round(
                10
                + (strength_coverage * 35)
                + (modality_coverage * 15)
                + quality_component
                + latency_component
                + price_component
                - caution_penalty
            ),
        ),
    )


def _confidence_basis(
    model: Model,
    task: TaskProfile,
    matched_strengths: tuple[str, ...],
    matched_modalities: tuple[str, ...],
) -> tuple[str, ...]:
    basis = [
        f"matched {len(matched_strengths)}/{len(task.required_strengths)} required strengths",
        f"matched {len(matched_modalities)}/{len(task.preferred_modalities)} preferred modalities",
        "quality tier meets the task floor"
        if model.quality_tier >= task.quality_floor
        else "quality tier is below the task floor",
        "public token pricing is represented"
        if model.price_known
        else "token pricing needs provider or hosting verification",
        (
            f"confidence is capped at {SHORTLIST_CONFIDENCE_CAP}% "
            "because this is only an initial shortlist"
        ),
    ]
    return tuple(basis)


def _coverage(matched: int, required: int) -> float:
    if required <= 0:
        return 1.0
    return matched / required


def _price_score(model: Model) -> float:
    if not model.price_known:
        return 2
    assert model.input_usd_per_1m is not None
    assert model.output_usd_per_1m is not None
    blended = model.input_usd_per_1m + model.output_usd_per_1m
    if blended <= 1:
        return 12
    if blended <= 4:
        return 9
    if blended <= 12:
        return 6
    if blended <= 25:
        return 3
    return 0
