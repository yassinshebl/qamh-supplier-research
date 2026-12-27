"""Ingest supplier markdown documents into a persistent Chroma collection."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

import chromadb
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DOCS_DIR = PROJECT_ROOT / "data" / "supplier_docs"
DEFAULT_CHROMA_DIR = PROJECT_ROOT / "chroma_db"
COLLECTION_NAME = "supplier_docs"

REQUIRED_METADATA_FIELDS = (
    "source_file",
    "supplier",
    "vendor_id",
    "material",
    "document_type",
    "document_date",
)

TABLE_FIELD_MAP = {
    "supplier": "supplier",
    "qamh vendor id": "vendor_id",
    "vendor id": "vendor_id",
    "material": "material",
    "document type": "document_type",
    "document date": "document_date",
}


def parse_metadata(markdown_text: str, source_file: str) -> dict[str, str]:
    """Read the 6 required metadata fields from the top markdown table."""
    metadata: dict[str, str] = {"source_file": source_file}
    in_table = False

    for raw_line in markdown_text.splitlines():
        line = raw_line.strip()
        if not line:
            if in_table:
                break
            continue

        if line.startswith("|") and line.endswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if len(cells) < 2:
                continue
            key_lower = cells[0].lower()
            value = cells[1].strip()
            if key_lower == "field" and value.lower() == "value":
                in_table = True
                continue
            if re.fullmatch(r"-+", cells[0].replace(":", "").strip()):
                continue
            if in_table and key_lower in TABLE_FIELD_MAP:
                metadata[TABLE_FIELD_MAP[key_lower]] = value
        elif in_table:
            break

    missing = [field for field in REQUIRED_METADATA_FIELDS if not metadata.get(field)]
    if missing:
        raise ValueError(
            f"Missing metadata fields {missing} in document '{source_file}'."
        )
    return metadata


def _strip_top_metadata_table(markdown_text: str) -> str:
    """Remove the top Field/Value metadata table so chunks focus on content."""
    lines = markdown_text.splitlines()
    cleaned: list[str] = []
    skipping_table = False
    table_done = False

    for line in lines:
        stripped = line.strip()
        if not table_done and stripped.startswith("|") and stripped.endswith("|"):
            cells = [cell.strip().lower() for cell in stripped.strip("|").split("|")]
            if len(cells) >= 2 and cells[0] == "field" and cells[1] == "value":
                skipping_table = True
                continue
        if skipping_table:
            if stripped.startswith("|") and stripped.endswith("|"):
                continue
            skipping_table = False
            table_done = True
            if not stripped:
                continue
        cleaned.append(line)

    return "\n".join(cleaned).strip()


def split_document(
    markdown_text: str,
    metadata: dict[str, str],
    chunk_size: int = 600,
    chunk_overlap: int = 100,
) -> list[dict[str, Any]]:
    """Split a markdown document first by headings, then by character length."""
    body = _strip_top_metadata_table(markdown_text)

    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "h1"), ("##", "h2"), ("###", "h3")],
        strip_headers=False,
    )
    header_docs = header_splitter.split_text(body)

    size_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    context_prefix = (
        f"Supplier: {metadata['supplier']} ({metadata['vendor_id']}) | "
        f"Material: {metadata['material']} | "
        f"Type: {metadata['document_type']} | "
        f"Date: {metadata['document_date']} | "
        f"Source: {metadata['source_file']}"
    )

    chunks: list[dict[str, Any]] = []
    chunk_index = 0

    for doc in header_docs:
        section_text = doc.page_content.strip()
        if not section_text:
            continue
        # Skip a lone top-level H1 heading with no section body beneath it.
        section_lines = [ln.strip() for ln in section_text.splitlines() if ln.strip()]
        if len(section_lines) == 1 and section_lines[0].startswith("# "):
            continue

        sub_texts = size_splitter.split_text(section_text)
        for sub_text in sub_texts:
            clean_text = sub_text.strip()
            if not clean_text:
                continue
            chunk_id = f"{metadata['source_file']}::chunk_{chunk_index:03d}"
            chunk_index += 1
            chunks.append(
                {
                    "id": chunk_id,
                    "text": f"{context_prefix}\n{clean_text}",
                    "metadata": dict(metadata),
                }
            )

    return chunks


def ingest_documents(
    docs_dir: Path = DEFAULT_DOCS_DIR,
    persist_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = COLLECTION_NAME,
    chunk_size: int = 600,
    chunk_overlap: int = 100,
    reset: bool = False,
) -> int:
    """Load all markdown files from docs_dir and upsert chunks into Chroma."""
    docs_path = Path(docs_dir)
    md_files = sorted(docs_path.glob("*.md"))
    if not md_files:
        raise FileNotFoundError(f"No markdown documents found in '{docs_path}'.")

    persist_path = Path(persist_dir)
    persist_path.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_path))

    if reset:
        existing_names = [col.name for col in client.list_collections()]
        if collection_name in existing_names:
            client.delete_collection(name=collection_name)

    # Uses Chroma's built-in local ONNX embedding function (no external API calls).
    collection = client.get_or_create_collection(name=collection_name)

    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict[str, str]] = []

    for md_file in md_files:
        text = md_file.read_text(encoding="utf-8")
        metadata = parse_metadata(text, md_file.name)
        file_chunks = split_document(
            markdown_text=text,
            metadata=metadata,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        for chunk in file_chunks:
            ids.append(chunk["id"])
            documents.append(chunk["text"])
            metadatas.append(chunk["metadata"])

    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    return collection.count()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest Qamh Foods supplier markdown documents into Chroma."
    )
    parser.add_argument("--docs-dir", type=Path, default=DEFAULT_DOCS_DIR)
    parser.add_argument("--persist-dir", type=Path, default=DEFAULT_CHROMA_DIR)
    parser.add_argument("--collection", type=str, default=COLLECTION_NAME)
    parser.add_argument("--chunk-size", type=int, default=600)
    parser.add_argument("--chunk-overlap", type=int, default=100)
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Recreate the collection from scratch before ingesting.",
    )
    args = parser.parse_args()

    file_count = len(sorted(args.docs_dir.glob("*.md")))
    total_chunks = ingest_documents(
        docs_dir=args.docs_dir,
        persist_dir=args.persist_dir,
        collection_name=args.collection,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        reset=args.reset,
    )
    print(
        f"Ingested {file_count} files into Chroma collection '{args.collection}' "
        f"at '{args.persist_dir}' ({total_chunks} total chunks)."
    )


if __name__ == "__main__":
    main()
