"""Retrieve supplier document chunks from Chroma filtered by material."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import chromadb

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_agent.ingest import COLLECTION_NAME, DEFAULT_CHROMA_DIR


def retrieve(
    query: str,
    material: str,
    k: int = 4,
    persist_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = COLLECTION_NAME,
) -> list[dict[str, Any]]:
    """Return the top k chunks for one material with text, source file, and date."""
    client = chromadb.PersistentClient(path=str(persist_dir))
    collection = client.get_collection(name=collection_name)

    results = collection.query(
        query_texts=[query],
        where={"material": material},
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    chunks: list[dict[str, Any]] = []
    for text, meta, distance in zip(documents, metadatas, distances):
        chunks.append(
            {
                "text": text,
                "source_file": meta["source_file"],
                "document_date": meta["document_date"],
                "supplier": meta["supplier"],
                "vendor_id": meta["vendor_id"],
                "material": meta["material"],
                "document_type": meta["document_type"],
                "distance": round(float(distance), 4),
            }
        )
    return chunks


def format_chunks(chunks: list[dict[str, Any]]) -> str:
    """Format retrieved chunks for readable console output."""
    lines: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        lines.append(
            f"[{idx}] source={chunk['source_file']} | date={chunk['document_date']} | "
            f"supplier={chunk['supplier']} | distance={chunk['distance']}"
        )
        lines.append(chunk["text"])
        lines.append("-" * 60)
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query the Qamh Foods Chroma collection filtered by material."
    )
    parser.add_argument("--query", required=True, help="Search query text.")
    parser.add_argument("--material", required=True, help="Material filter value.")
    parser.add_argument("--k", type=int, default=4, help="Number of chunks to return.")
    parser.add_argument("--persist-dir", type=Path, default=DEFAULT_CHROMA_DIR)
    parser.add_argument("--collection", type=str, default=COLLECTION_NAME)
    args = parser.parse_args()

    chunks = retrieve(
        query=args.query,
        material=args.material,
        k=args.k,
        persist_dir=args.persist_dir,
        collection_name=args.collection,
    )
    print(format_chunks(chunks))


if __name__ == "__main__":
    main()
