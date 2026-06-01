from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from typing import Any


@dataclass(frozen=True)
class Model:
    provider_id: str
    provider_name: str
    provider_category: str
    provider_source: str
    id: str
    label: str
    modalities: tuple[str, ...]
    strengths: tuple[str, ...]
    context_tokens: int
    input_usd_per_1m: float | None
    output_usd_per_1m: float | None
    latency_tier: str
    quality_tier: int
    availability: str

    @property
    def price_known(self) -> bool:
        return self.input_usd_per_1m is not None and self.output_usd_per_1m is not None

    def estimated_cost(self, input_tokens: int, output_tokens: int) -> float | None:
        if not self.price_known:
            return None
        assert self.input_usd_per_1m is not None
        assert self.output_usd_per_1m is not None
        return (input_tokens / 1_000_000 * self.input_usd_per_1m) + (
            output_tokens / 1_000_000 * self.output_usd_per_1m
        )


@dataclass(frozen=True)
class TaskProfile:
    id: str
    label: str
    required_strengths: tuple[str, ...]
    preferred_modalities: tuple[str, ...]
    quality_floor: int
    latency_preference: str
    notes: str
    pain_points: tuple[str, ...]
    success_metrics: tuple[str, ...]


@dataclass(frozen=True)
class Catalog:
    last_reviewed: str
    notes: tuple[str, ...]
    signals: tuple[dict[str, str], ...]
    models: tuple[Model, ...]
    tasks: tuple[TaskProfile, ...]

    def get_task(self, task_id: str) -> TaskProfile:
        for task in self.tasks:
            if task.id == task_id:
                return task
        valid = ", ".join(task.id for task in self.tasks)
        raise KeyError(f"Unknown task '{task_id}'. Valid tasks: {valid}")

    def get_model(self, model_id: str) -> Model:
        for model in self.models:
            if model.id == model_id:
                return model
        valid = ", ".join(model.id for model in self.models)
        raise KeyError(f"Unknown model '{model_id}'. Valid models: {valid}")


def load_catalog() -> Catalog:
    with resources.files("ai_ecosystem_tools.data").joinpath("models.json").open(
        encoding="utf-8"
    ) as fh:
        raw = json.load(fh)
    return parse_catalog(raw)


def parse_catalog(raw: dict[str, Any]) -> Catalog:
    models: list[Model] = []
    for provider in raw["providers"]:
        for model in provider["models"]:
            models.append(
                Model(
                    provider_id=provider["id"],
                    provider_name=provider["name"],
                    provider_category=provider["category"],
                    provider_source=provider["source"],
                    id=model["id"],
                    label=model["label"],
                    modalities=tuple(model["modalities"]),
                    strengths=tuple(model["strengths"]),
                    context_tokens=int(model["context_tokens"]),
                    input_usd_per_1m=model["input_usd_per_1m"],
                    output_usd_per_1m=model["output_usd_per_1m"],
                    latency_tier=model["latency_tier"],
                    quality_tier=int(model["quality_tier"]),
                    availability=model["availability"],
                )
            )
    tasks = tuple(
        TaskProfile(
            id=task["id"],
            label=task["label"],
            required_strengths=tuple(task["required_strengths"]),
            preferred_modalities=tuple(task["preferred_modalities"]),
            quality_floor=int(task["quality_floor"]),
            latency_preference=task["latency_preference"],
            notes=task["notes"],
            pain_points=tuple(task.get("pain_points", ())),
            success_metrics=tuple(task.get("success_metrics", ())),
        )
        for task in raw["tasks"]
    )
    return Catalog(
        last_reviewed=raw["last_reviewed"],
        notes=tuple(raw["notes"]),
        signals=tuple(raw["signals"]),
        models=tuple(models),
        tasks=tasks,
    )
