from typing import List, Dict


def format_citations(chunks: List[Dict]) -> List[Dict]:
    citations = []
    for i, chunk in enumerate(chunks, 1):
        citations.append({
            "index": i,
            "chunk_id": chunk.get("id", ""),
            "university": chunk.get("metadata", {}).get("university", ""),
            "section_title": chunk.get("metadata", {}).get("section_title", ""),
            "content": chunk.get("content", "")[:200],
            "relevance_score": chunk.get("relevance_score", 0),
        })
    return citations


def format_context(chunks: List[Dict]) -> str:
    parts = []
    for i, chunk in enumerate(chunks, 1):
        meta = chunk.get("metadata", {})
        source = f"[{i}] {meta.get('university', 'Unknown')} — {meta.get('section_title', 'Untitled')}"
        parts.append(f"{source}\n{chunk['content']}")
    return "\n\n".join(parts)
