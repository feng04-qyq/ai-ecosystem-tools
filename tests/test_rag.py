from pathlib import Path

from ai_ecosystem_tools.rag import collect_paths, load_chunks, search


def test_rag_search_finds_relevant_text(tmp_path: Path) -> None:
    doc = tmp_path / "policy.md"
    doc.write_text("RAG evaluation needs citations and escalation rules.", encoding="utf-8")
    paths = collect_paths(tmp_path, (".md",))
    chunks = load_chunks(paths)
    hits = search(chunks, "citations escalation", limit=1)
    assert hits
    assert hits[0].path == doc
