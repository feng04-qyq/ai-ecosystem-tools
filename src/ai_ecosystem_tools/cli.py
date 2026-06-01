from __future__ import annotations

import argparse
from pathlib import Path

from ai_ecosystem_tools import __version__
from ai_ecosystem_tools.catalog import load_catalog
from ai_ecosystem_tools.evalkit import build_eval_cases
from ai_ecosystem_tools.rag import collect_paths, load_chunks, search
from ai_ecosystem_tools.rendering import print_csv, print_json, print_table
from ai_ecosystem_tools.scoring import rank_models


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

    choose = subparsers.add_parser("choose-model", help="Rank models for a product task.")
    choose.add_argument("task", help="Task id, for example: agentic-coding, rag-qa")
    choose.add_argument("--limit", type=int, default=5)
    choose.add_argument("--format", choices=["table", "json", "csv"], default="table")
    choose.set_defaults(func=cmd_choose_model)

    cost = subparsers.add_parser("estimate-cost", help="Estimate model API token costs.")
    cost.add_argument("--model", help="Specific model id. If omitted, all priced models are shown.")
    cost.add_argument("--input-tokens", type=int, required=True)
    cost.add_argument("--output-tokens", type=int, required=True)
    cost.add_argument("--requests", type=int, default=1)
    cost.add_argument("--format", choices=["table", "json", "csv"], default="table")
    cost.set_defaults(func=cmd_estimate_cost)

    rag = subparsers.add_parser("rag-search", help="Search local text or markdown files.")
    rag.add_argument("query")
    rag.add_argument("--path", type=Path, default=Path("."))
    rag.add_argument("--ext", default=".md,.txt,.py,.ts,.tsx,.js,.json")
    rag.add_argument("--limit", type=int, default=5)
    rag.add_argument("--chunk-chars", type=int, default=900)
    rag.add_argument("--format", choices=["table", "json"], default="table")
    rag.set_defaults(func=cmd_rag_search)

    evalkit = subparsers.add_parser(
        "evalkit",
        help="Create seed evaluation cases for an AI feature.",
    )
    evalkit.add_argument("--feature", required=True)
    evalkit.add_argument("--task", required=True)
    evalkit.add_argument("--count", type=int, default=10)
    evalkit.add_argument("--output", type=Path, required=True)
    evalkit.add_argument("--format", choices=["jsonl", "csv"], default="jsonl")
    evalkit.set_defaults(func=cmd_evalkit)

    return parser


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
            ["Task", "Label", "Quality", "Latency", "Required strengths"],
            [
                [
                    row["task"],
                    row["label"],
                    row["quality_floor"],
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
    rows = [
        {
            "rank": index,
            "model": score.model.id,
            "provider": score.model.provider_name,
            "score": score.score,
            "quality": score.model.quality_tier,
            "latency": score.model.latency_tier,
            "matched_strengths": ",".join(score.matched_strengths),
            "matched_modalities": ",".join(score.matched_modalities),
            "cautions": "; ".join(score.cautions),
        }
        for index, score in enumerate(ranked, start=1)
    ]
    if args.format == "json":
        print_json({"task": task.__dict__, "recommendations": rows})
    elif args.format == "csv":
        print_csv(rows)
    else:
        print(f"Task: {task.label}")
        print(f"Note: {task.notes}")
        print_table(
            [
                "Rank",
                "Model",
                "Provider",
                "Score",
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
    input_tokens = args.input_tokens * args.requests
    output_tokens = args.output_tokens * args.requests
    rows = []
    for model in models:
        cost = model.estimated_cost(input_tokens, output_tokens)
        if cost is None:
            if args.model:
                rows.append(
                    {
                        "model": model.id,
                        "provider": model.provider_name,
                        "requests": args.requests,
                        "estimated_usd": "unknown",
                        "note": "open-weight or missing token price",
                    }
                )
            continue
        rows.append(
            {
                "model": model.id,
                "provider": model.provider_name,
                "requests": args.requests,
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
            ["Model", "Provider", "Requests", "Input tokens", "Output tokens", "Estimated USD"],
            [
                [
                    row["model"],
                    row["provider"],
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
    if args.limit <= 0:
        raise ValueError("--limit must be greater than zero")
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
        print_json({"query": args.query, "searched_files": len(paths), "hits": rows})
    else:
        print(f"Searched {len(paths)} files, {len(chunks)} chunks")
        print_table(
            ["Path", "Chunk", "Score", "Snippet"],
            [[r["path"], r["chunk"], r["score"], r["snippet"]] for r in rows],
        )
    return 0


def cmd_evalkit(args: argparse.Namespace) -> int:
    if args.count <= 0:
        raise ValueError("--count must be greater than zero")
    build_eval_cases(args.feature, args.task, args.count, args.output, args.format)
    print(f"Wrote {args.count} {args.format} eval cases to {args.output}")
    return 0


def _price_label(input_price: float | None, output_price: float | None) -> str:
    if input_price is None or output_price is None:
        return "hosting cost"
    return f"${input_price:g}/${output_price:g}"


if __name__ == "__main__":
    raise SystemExit(main())
