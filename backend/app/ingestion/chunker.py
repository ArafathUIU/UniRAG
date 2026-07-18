from typing import List, Dict


CHILD_CHUNK_SIZE = 500
CHILD_CHUNK_OVERLAP = 50


class Chunker:
    def split_into_children(self, parent: dict) -> List[dict]:
        content = parent["content"]
        children = []

        if len(content) <= CHILD_CHUNK_SIZE:
            return children

        paragraphs = content.split("\n\n")
        current = ""
        child_idx = 0

        for para in paragraphs:
            if len(current) + len(para) < CHILD_CHUNK_SIZE:
                current += para + "\n\n"
            else:
                if current.strip():
                    children.append(self._make_child_chunk(parent, current.strip(), child_idx))
                    child_idx += 1
                current = para + "\n\n"

        if current.strip():
            if children and len(current) < 100:
                children[-1]["content"] += "\n\n" + current
            else:
                children.append(self._make_child_chunk(parent, current.strip(), child_idx))

        return children

    def _make_child_chunk(self, parent: dict, content: str, idx: int) -> dict:
        return {
            "id": f"{parent['id']}-child-{idx:03d}",
            "content": content,
            "metadata": {
                **parent["metadata"],
                "word_count": len(content.split()),
                "chunk_type": "child",
                "parent_id": parent["id"],
            },
        }

    def make_chunk(self, chunk_id: str, content: str, metadata: dict, hierarchy: dict) -> dict:
        return {
            "id": chunk_id,
            "content": content,
            "metadata": {**metadata, **hierarchy},
        }
