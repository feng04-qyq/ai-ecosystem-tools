from __future__ import annotations

from dataclasses import dataclass

from ai_ecosystem_tools.catalog import Model, TaskProfile

LATENCY_SCORE = {
    "fast": 3,
    "medium": 2,
    "slow": 1,
    "depends-on-hosting": 1,
}


@dataclass(frozen=True)
class ModelScore:
    model: Model
    score: float
    matched_strengths: tuple[str, ...]
    matched_modalities: tuple[str, ...]
    cautions: tuple[str, ...]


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
    )


def rank_models(models: tuple[Model, ...], task: TaskProfile, limit: int = 5) -> list[ModelScore]:
    scored = [score_model(model, task) for model in models]
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:limit]


def _latency_score(model: Model, task: TaskProfile) -> int:
    if task.latency_preference == "depends-on-hosting":
        return 2
    if model.latency_tier == task.latency_preference:
        return 3
    return LATENCY_SCORE.get(model.latency_tier, 1)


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
