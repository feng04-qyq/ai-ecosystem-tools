from __future__ import annotations

import argparse
from pathlib import Path

from ai_ecosystem_tools import __version__
from ai_ecosystem_tools.catalog import load_catalog
from ai_ecosystem_tools.evalkit import build_eval_cases
from ai_ecosystem_tools.rag import collect_paths, load_chunks, search
from ai_ecosystem_tools.rendering import print_csv, print_json, print_table
from ai_ecosystem_tools.scoring import rank_models, shortlist_assessment
from ai_ecosystem_tools.workflow import build_adoption_plan

RAG_SEARCH_LIMITATIONS = (
    "rag-search is lightweight lexical search, not production-grade support search.",
    "It does not perform semantic retrieval, reranking, or permission filtering.",
)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (KeyError, ValueError, FileNotFoundError) as exc:
        parser.exit(2, f"error: {exc}\n")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aiec",
        description="AI ecosystem tools: analyze, choose, estimate, retrieve, and prepare evals.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(required=True)

    scan = subparsers.add_parser("scan", help="Summarize the current AI ecosystem snapshot.")
    scan.add_argument("--format", choices=["table", "json"], default="table")
    scan.set_defaults(func=cmd_scan)

    tasks = subparsers.add_parser("tasks", help="List built-in task profiles.")
    tasks.add_argument("--format", choices=["table", "json", "csv"], default="table")
    tasks.set_defaults(func=cmd_tasks)

    models = subparsers.add_parser("models", help="List model catalog entries.")
    models.add_argument("--provider", help="Filter by provider id or name.")
    models.add_argument("--format", choices=["table", "json", "csv"], default="table")
    models.set_defaults(func=cmd_models)

    choose = subparsers.add_parser("choose-model", help="Rank models for a product task.")
    choose.add_argument("task", help="Task id, for example: agentic-coding, rag-qa")
    choose.add_argument("--limit", type=positive_int, default=5)
    choose.add_argument("--format", choices=["table", "json", "csv"], default="table")
    choose.set_defaults(func=cmd_choose_model)

    cost = subparsers.add_parser("estimate-cost", help="Estimate model API token costs.")
    cost.add_argument("--model", help="Specific model id. If omitted, all priced models are shown.")
    cost.add_argument("--input-tokens", type=positive_int, required=True)
    cost.add_argument("--output-tokens", type=positive_int, required=True)
    cost.add_argument("--requests", type=positive_int, default=1)
    cost.add_argument("--days", type=positive_int, default=1)
    cost.add_argument("--format", choices=["table", "json", "csv"], default="table")
    cost.set_defaults(func=cmd_estimate_cost)

    rag = subparsers.add_parser("rag-search", help="Search local text or markdown files.")
    rag.add_argument("query")
    rag.add_argument("--path", type=Path, default=Path("."))
    rag.add_argument("--ext", default=".md,.txt,.py,.ts,.tsx,.js,.json")
    rag.add_argument("--limit", type=positive_int, default=5)
    rag.add_argument("--chunk-chars", type=positive_int, default=900)
    rag.add_argument("--format", choices=["table", "json"], default="table")
    rag.set_defaults(func=cmd_rag_search)

    evalkit = subparsers.add_parser(
        "evalkit",
        help="Create seed evaluation cases for an AI feature.",
    )
    evalkit.add_argument("--feature", required=True)
    evalkit.add_argument("--task", required=True)
    evalkit.add_argument("--profile", help="Task profile id used to seed risk areas.")
    evalkit.add_argument("--count", type=positive_int, default=10)
    evalkit.add_argument("--output", type=Path, required=True)
    evalkit.add_argument("--format", choices=["jsonl", "csv"], default="jsonl")
    evalkit.set_defaults(func=cmd_evalkit)

    plan = subparsers.add_parser(
        "plan",
        help="Link scan, model choice, cost, RAG, and evals into one adoption plan.",
    )
    plan.add_argument("task", help="Task id, for example: customer-support, rag-qa")
    plan.add_argument("--feature", default="AI feature")
    plan.add_argument("--requests", type=positive_int, default=10_000)
    plan.add_argument("--input-tokens", type=positive_int, default=1200)
    plan.add_argument("--output-tokens", type=positive_int, default=300)
    plan.add_argument("--monthly-budget", type=positive_float)
    plan.add_argument("--path", type=Path, help="Optional local docs path for evidence search.")
    plan.add_argument("--limit", type=positive_int, default=3)
    plan.add_argument("--format", choices=["table", "json"], default="table")
    plan.set_defaults(func=cmd_plan)

    return parser


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a positive integer") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def positive_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a positive number") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be a positive number")
    return parsed


def cmd_scan(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    if args.format == "json":
        print_json(
            {
                "last_reviewed": catalog.last_reviewed,
                "signals": catalog.signals,
                "notes": catalog.notes,
                "providers": sorted({model.provider_name for model in catalog.models}),
                "model_count": len(catalog.models),
                "task_profiles": [task.id for task in catalog.tasks],
            }
        )
        return 0
    print(f"AI ecosystem snapshot, reviewed {catalog.last_reviewed}")
    print()
    for signal in catalog.signals:
        print(f"- {signal['name']}: {signal['summary']}")
        print(f"  Implication: {signal['implication']}")
    print()
    print_table(
        ["Provider", "Model", "Category", "Context", "Price in/out per 1M", "Best for"],
        [
            [
                model.provider_name,
                model.label,
                model.provider_category,
                model.context_tokens,
                _price_label(model.input_usd_per_1m, model.output_usd_per_1m),
                ", ".join(model.strengths[:3]),
            ]
            for model in catalog.models
        ],
    )
    return 0


def cmd_tasks(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    rows = [
        {
            "task": task.id,
            "label": task.label,
            "quality_floor": task.quality_floor,
            "latency": task.latency_preference,
            "strengths": ",".join(task.required_strengths),
            "pain_points": ",".join(task.pain_points),
            "notes": task.notes,
        }
        for task in catalog.tasks
    ]
    if args.format == "json":
        print_json(rows)
    elif args.format == "csv":
        print_csv(rows)
    else:
        print_table(
            ["Task", "Label", "Quality", "Latency", "Pain points"],
            [
                [
                    row["task"],
                    row["label"],
                    row["quality_floor"],
                    row["latency"],
                    row["pain_points"].replace(",", ", ") or "-",
                ]
                for row in rows
            ],
        )
    return 0


def cmd_models(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    provider_filter = args.provider.lower() if args.provider else None
    models = [
        model
        for model in catalog.models
        if provider_filter is None
        or provider_filter in model.provider_id.lower()
        or provider_filter in model.provider_name.lower()
    ]
    rows = [
        {
            "model": model.id,
            "label": model.label,
            "provider": model.provider_name,
            "category": model.provider_category,
            "context": model.context_tokens,
            "price": _price_label(model.input_usd_per_1m, model.output_usd_per_1m),
            "latency": model.latency_tier,
            "strengths": ",".join(model.strengths[:4]),
        }
        for model in models
    ]
    if provider_filter and not rows:
        raise ValueError(f"No models matched provider filter: {args.provider}")
    if args.format == "json":
        print_json(rows)
    elif args.format == "csv":
        print_csv(rows)
    else:
        print_table(
            ["Model", "Provider", "Category", "Context", "Price", "Latency", "Strengths"],
            [
                [
                    row["model"],
                    row["provider"],
                    row["category"],
                    row["context"],
                    row["price"],
                    row["latency"],
                    row["strengths"].replace(",", ", "),
                ]
                for row in rows
            ],
        )
    return 0


def cmd_choose_model(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    task = catalog.get_task(args.task)
    ranked = rank_models(catalog.models, task, limit=args.limit)
    assessment = shortlist_assessment(ranked, task)
    rows = [
        {
            "rank": index,
            "model": score.model.id,
            "provider": score.model.provider_name,
            "score": score.score,
            "confidence_percent": score.confidence_percent,
            "quality": score.model.quality_tier,
            "latency": score.model.latency_tier,
            "matched_strengths": ",".join(score.matched_strengths),
            "matched_modalities": ",".join(score.matched_modalities),
            "cautions": "; ".join(score.cautions),
        }
        for index, score in enumerate(ranked, start=1)
    ]
    if args.format == "json":
        print_json({"task": task.__dict__, "assessment": assessment, "recommendations": rows})
    elif args.format == "csv":
        print_csv(rows)
    else:
        print(f"Task: {task.label}")
        print(f"Note: {task.notes}")
        print(
            "Shortlist confidence: "
            f"{assessment['confidence_percent']}% "
            f"(cap {assessment['confidence_cap']}%; {assessment['scope']})"
        )
        print(f"Limit: {assessment['limitations'][0]}")
        print_table(
            [
                "Rank",
                "Model",
                "Provider",
                "Score",
                "Confidence",
                "Quality",
                "Latency",
                "Matched strengths",
                "Cautions",
            ],
            [
                [
                    row["rank"],
                    row["model"],
                    row["provider"],
                    row["score"],
                    f"{row['confidence_percent']}%",
                    row["quality"],
                    row["latency"],
                    row["matched_strengths"] or "-",
                    row["cautions"] or "-",
                ]
                for row in rows
            ],
        )
    return 0


def cmd_estimate_cost(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    models = [catalog.get_model(args.model)] if args.model else list(catalog.models)
    total_requests = args.requests * args.days
    input_tokens = args.input_tokens * total_requests
    output_tokens = args.output_tokens * total_requests
    rows = []
    for model in models:
        cost = model.estimated_cost(input_tokens, output_tokens)
        if cost is None:
            if args.model:
                rows.append(
                    {
                        "model": model.id,
                        "provider": model.provider_name,
                        "requests": total_requests,
                        "days": args.days,
                        "estimated_usd": "unknown",
                        "note": "open-weight or missing token price",
                    }
                )
            continue
        rows.append(
            {
                "model": model.id,
                "provider": model.provider_name,
                "requests": total_requests,
                "days": args.days,
                "estimated_usd": round(cost, 6),
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
            }
        )
    if args.format == "json":
        print_json(rows)
    elif args.format == "csv":
        print_csv(rows)
    else:
        print_table(
            ["Model", "Provider", "Days", "Requests", "Input tokens", "Output tokens", "USD"],
            [
                [
                    row["model"],
                    row["provider"],
                    row.get("days", args.days),
                    row["requests"],
                    row.get("input_tokens", "-"),
                    row.get("output_tokens", "-"),
                    row["estimated_usd"],
                ]
                for row in rows
            ],
        )
    return 0


def cmd_rag_search(args: argparse.Namespace) -> int:
    extensions = tuple(ext.strip() for ext in args.ext.split(",") if ext.strip())
    paths = collect_paths(args.path, extensions)
    chunks = load_chunks(paths, chunk_chars=args.chunk_chars)
    hits = search(chunks, args.query, limit=args.limit)
    rows = [
        {
            "path": str(hit.path),
            "chunk": hit.index,
            "score": hit.score,
            "snippet": hit.snippet,
        }
        for hit in hits
    ]
    if args.format == "json":
        print_json(
            {
                "query": args.query,
                "searched_files": len(paths),
                "chunks": len(chunks),
                "confidence": _rag_confidence(paths, chunks, rows),
                "hits": rows,
                "next_step": _rag_next_step(paths, rows),
                "limitations": list(RAG_SEARCH_LIMITATIONS),
            }
        )
    else:
        print(f"Searched {len(paths)} files, {len(chunks)} chunks")
        confidence = _rag_confidence(paths, chunks, rows)
        print(
            "Lexical evidence confidence: "
            f"{confidence['confidence_percent']}% "
            f"(cap {confidence['confidence_cap']}%; {confidence['scope']})"
        )
        print(f"Limit: {RAG_SEARCH_LIMITATIONS[0]}")
        if rows:
            print_table(
                ["Path", "Chunk", "Score", "Snippet"],
                [[r["path"], r["chunk"], r["score"], r["snippet"]] for r in rows],
            )
        print(f"Next: {_rag_next_step(paths, rows)}")
    return 0


def cmd_evalkit(args: argparse.Namespace) -> int:
    pain_points: tuple[str, ...] = ()
    if args.profile:
        pain_points = load_catalog().get_task(args.profile).pain_points
    build_eval_cases(args.feature, args.task, args.count, args.output, args.format, pain_points)
    print(f"Wrote {args.count} {args.format} eval cases to {args.output}")
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    plan = build_adoption_plan(
        catalog=catalog,
        task_id=args.task,
        feature=args.feature,
        requests_per_day=args.requests,
        input_tokens=args.input_tokens,
        output_tokens=args.output_tokens,
        limit=args.limit,
        monthly_budget=args.monthly_budget,
    )
    evidence = _collect_plan_evidence(args.path, args.feature, args.limit) if args.path else []
    plan["evidence"] = evidence
    if args.format == "json":
        print_json(plan)
        return 0
    print(f"AI adoption plan: {plan['feature']}")
    print(f"Task: {plan['task']['label']}")
    print(f"Pain points: {', '.join(plan['task']['pain_points']) or '-'}")
    print(
        "Readiness confidence: "
        f"{plan['readiness']['confidence_percent']}% "
        f"(cap {plan['readiness']['confidence_cap']}%; {plan['readiness']['scope']})"
    )
    print(f"Limit: {plan['limitations'][0]}")
    print()
    print_table(
        [
            "Rank",
            "Model",
            "Provider",
            "Score",
            "Confidence",
            "Daily USD",
            "Monthly USD",
            "Budget",
            "Cautions",
        ],
        [
            [
                index,
                row["model"],
                row["provider"],
                row["score"],
                f"{row['confidence_percent']}%",
                _money_label(row["daily_usd"]),
                _money_label(row["monthly_usd"]),
                row["budget_status"],
                "; ".join(row["cautions"]) or "-",
            ]
            for index, row in enumerate(plan["recommendations"], start=1)
        ],
    )
    print()
    print_table(
        ["Pain point", "Control"],
        [[row["pain_point"], row["control"]] for row in plan["risk_controls"]],
    )
    print()
    print_table(
        ["Step", "Command", "Why"],
        [[row["step"], row["command"], row["why"]] for row in plan["next_commands"]],
    )
    print()
    print_table(
        ["Required validation"],
        [[item] for item in plan["readiness"]["required_next_validation"]],
    )
    if evidence:
        print()
        print_table(
            ["Path", "Chunk", "Score", "Snippet"],
            [[row["path"], row["chunk"], row["score"], row["snippet"]] for row in evidence],
        )
    return 0


def _price_label(input_price: float | None, output_price: float | None) -> str:
    if input_price is None or output_price is None:
        return "hosting cost"
    return f"${input_price:g}/${output_price:g}"


def _money_label(value: float | None) -> str:
    if value is None:
        return "unknown"
    return f"${value:g}"


def _rag_next_step(paths: list[Path], rows: list[dict[str, object]]) -> str:
    if not paths:
        return "No files matched --path/--ext. Check the path or add document extensions."
    if not rows:
        return "No hits found. Try a broader query or index the missing source docs."
    return "Review snippets, then convert the strongest source gaps into evalkit cases."


def _rag_confidence(
    paths: list[Path],
    chunks: list[object],
    rows: list[dict[str, object]],
) -> dict[str, object]:
    cap = 70
    if not paths:
        percent = 0
        basis = ["no files matched the requested path and extensions"]
    elif not rows:
        percent = 25
        basis = [
            f"searched {len(paths)} files and {len(chunks)} chunks",
            "no lexical matches were found",
        ]
    else:
        best_score = max(float(row["score"]) for row in rows)
        percent = min(cap, 35 + min(round(best_score * 40), 25) + min(len(rows) * 5, 10))
        basis = [
            f"searched {len(paths)} files and {len(chunks)} chunks",
            f"returned {len(rows)} lexical hits",
            "confidence is capped below production search because no semantic retrieval, "
            "reranking, or permission filtering is performed",
        ]
    return {
        "confidence_percent": percent,
        "confidence_cap": cap,
        "scope": "lexical evidence search",
        "basis": basis,
    }


def _collect_plan_evidence(path: Path, feature: str, limit: int) -> list[dict[str, object]]:
    paths = collect_paths(path, (".md", ".txt", ".py", ".ts", ".tsx", ".js", ".json"))
    chunks = load_chunks(paths)
    hits = search(chunks, feature, limit=limit)
    return [
        {
            "path": str(hit.path),
            "chunk": hit.index,
            "score": hit.score,
            "snippet": hit.snippet,
        }
        for hit in hits
    ]


if __name__ == "__main__":
    raise SystemExit(main())
