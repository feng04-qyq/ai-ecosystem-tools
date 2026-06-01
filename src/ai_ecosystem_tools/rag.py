from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

TOKEN_RE = re.compile(r"[A-Za-z0-9_\-\u4e00-\u9fff]+")


@dataclass(frozen=True)
class DocumentChunk:
    path: Path
    index: int
    text: str
    tokens: Counter[str]


@dataclass(frozen=True)
class SearchHit:
    path: Path
    index: int
    score: float
    snippet: str


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def load_chunks(paths: list[Path], chunk_chars: int = 900) -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []
    for path in paths:
        text = _read_text(path)
        for index, chunk_text in enumerate(_split_text(text, chunk_chars=chunk_chars), start=1):
            tokens = Counter(tokenize(chunk_text))
            if tokens:
                chunks.append(DocumentChunk(path=path, index=index, text=chunk_text, tokens=tokens))
    return chunks


def search(chunks: list[DocumentChunk], query: str, limit: int = 5) -> list[SearchHit]:
    query_tokens = Counter(tokenize(query))
    if not query_tokens:
        return []
    document_frequency: Counter[str] = Counter()
    for chunk in chunks:
        document_frequency.update(chunk.tokens.keys())

    scored: list[SearchHit] = []
    total_docs = len(chunks)
    for chunk in chunks:
        score = _bm25_like_score(query_tokens, chunk, document_frequency, total_docs)
        if score <= 0:
            continue
        scored.append(
            SearchHit(
                path=chunk.path,
                index=chunk.index,
                score=round(score, 4),
                snippet=_make_snippet(chunk.text, query_tokens),
            )
        )
    scored.sort(key=lambda hit: hit.score, reverse=True)
    return scored[:limit]


def collect_paths(root: Path, extensions: tuple[str, ...]) -> list[Path]:
    if root.is_file():
        return [root]
    normalized = tuple(ext if ext.startswith(".") else f".{ext}" for ext in extensions)
    return sorted(
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in normalized and not _ignored(path)
    )


def _bm25_like_score(
    query_tokens: Counter[str],
    chunk: DocumentChunk,
    document_frequency: Counter[str],
    total_docs: int,
) -> float:
    score = 0.0
    length_norm = 1 / math.sqrt(max(sum(chunk.tokens.values()), 1))
    for token, query_weight in query_tokens.items():
        term_frequency = chunk.tokens.get(token, 0)
        if not term_frequency:
            continue
        idf = math.log((total_docs + 1) / (document_frequency[token] + 0.5)) + 1
        score += query_weight * term_frequency * idf * length_norm
    return score


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="ignore")


def _split_text(text: str, chunk_chars: int) -> list[str]:
    paragraphs = [
        paragraph.strip() for paragraph in re.split(r"\n\s*\n", text) if paragraph.strip()
    ]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if len(current) + len(paragraph) + 2 <= chunk_chars:
            current = f"{current}\n\n{paragraph}".strip()
        else:
            if current:
                chunks.append(current)
            if len(paragraph) > chunk_chars:
                chunks.extend(
                    paragraph[index : index + chunk_chars]
                    for index in range(0, len(paragraph), chunk_chars)
                )
                current = ""
            else:
                current = paragraph
    if current:
        chunks.append(current)
    return chunks


def _make_snippet(text: str, query_tokens: Counter[str], size: int = 260) -> str:
    lowered = text.lower()
    first_match = min(
        (lowered.find(token) for token in query_tokens if lowered.find(token) >= 0),
        default=0,
    )
    start = max(first_match - size // 3, 0)
    snippet = text[start : start + size].replace("\n", " ")
    if start > 0:
        snippet = "..." + snippet
    if start + size < len(text):
        snippet += "..."
    return " ".join(snippet.split())


def _ignored(path: Path) -> bool:
    ignored_parts = {".git", ".venv", "venv", "__pycache__", "node_modules", "dist", "build"}
    return any(part in ignored_parts for part in path.parts)
