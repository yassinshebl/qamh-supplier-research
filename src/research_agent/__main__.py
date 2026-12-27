"""CLI entrypoint for running Qamh Foods supplier research threads."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_agent.graph import (
    DEFAULT_DB_PATH,
    DEFAULT_MAX_LOOPS,
    DEFAULT_RECURSION_LIMIT,
    LLMClient,
    build_graph,
    export_mermaid_diagram,
    run_research,
)
from research_agent.ingest import (
    COLLECTION_NAME,
    DEFAULT_CHROMA_DIR,
    DEFAULT_DOCS_DIR,
    PROJECT_ROOT,
    ingest_documents,
)


def _ensure_chroma_ready() -> None:
    """Ingest supplier documents automatically if the persistent Chroma folder is missing."""
    if not DEFAULT_CHROMA_DIR.exists():
        print("Chroma database not found. Running initial document ingestion...")
        count = ingest_documents(
            docs_dir=DEFAULT_DOCS_DIR,
            persist_dir=DEFAULT_CHROMA_DIR,
            collection_name=COLLECTION_NAME,
        )
        print(f"Ingested 25 documents ({count} chunks).")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m research_agent",
        description="Qamh Foods Supplier Research Agent (Chroma RAG + LangGraph).",
    )
    parser.add_argument(
        "--material",
        default="wheat_flour",
        choices=["wheat_flour", "bopp_film"],
        help="Material filter to research (wheat_flour or bopp_film).",
    )
    parser.add_argument(
        "--thread",
        required=False,
        default="flour-jan27",
        help="Thread ID for LangGraph SQLite checkpointer memory.",
    )
    parser.add_argument(
        "--followup",
        type=str,
        default=None,
        help="Follow-up question answered from saved findings in --thread.",
    )
    parser.add_argument(
        "--question",
        type=str,
        default=None,
        help="Optional custom research question overriding data/research_request.md.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path to save the generated Markdown report.",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to SQLite checkpointer database.",
    )
    parser.add_argument(
        "--export-graph",
        type=Path,
        default=None,
        help="Export the compiled LangGraph Mermaid diagram to a Markdown file and exit.",
    )
    args = parser.parse_args()

    if args.export_graph is not None:
        graph = build_graph(checkpointer=None, llm_client=None)
        export_mermaid_diagram(graph, args.export_graph)
        print(f"Exported LangGraph Mermaid diagram to {args.export_graph}")
        return

    _ensure_chroma_ready()

    client = LLMClient()
    mode = "follow-up" if args.followup else "full research"
    print(f"=== Qamh Supplier Research Agent ({mode}) ===")
    print(f"Thread ID   : {args.thread}")
    print(f"Material    : {args.material}")
    print(f"Model       : {client.model}")
    if args.followup:
        print(f"Follow-up   : {args.followup}")
    print("-" * 60)

    result = run_research(
        material=args.material,
        thread_id=args.thread,
        follow_up=args.followup,
        question=args.question,
        db_path=args.db_path,
        max_loops=DEFAULT_MAX_LOOPS,
        recursion_limit=DEFAULT_RECURSION_LIMIT,
        llm_client=client,
    )

    if args.followup:
        print("\nAnswer (from saved thread findings):\n")
        print(result.get("follow_up_answer", ""))
        print(f"\nSaved findings reused : {len(result.get('findings', []))}")
        print(f"Model calls this run  : {result['model_calls']} / {client.max_calls}")
    else:
        report_md = result.get("report_markdown", "")
        if args.output:
            output_path = args.output
            if not output_path.is_absolute():
                output_path = PROJECT_ROOT / output_path
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(report_md, encoding="utf-8")
            print(f"Saved report to: {output_path}")
        print("\n" + report_md)
        print("-" * 60)
        print(f"Thread ID             : {args.thread}")
        print(f"Research loops used   : {result.get('loop_count', 0)} / {DEFAULT_MAX_LOOPS}")
        print(f"Saved findings count  : {len(result.get('findings', []))}")
        print(f"Model calls this run  : {result['model_calls']} / {client.max_calls}")


if __name__ == "__main__":
    main()
