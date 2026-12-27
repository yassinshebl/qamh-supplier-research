# Supplier Research Agent Graph

This Mermaid diagram is generated directly from the compiled LangGraph `StateGraph` in `src/research_agent/graph.py`.

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	plan(plan)
	research(research)
	reflect(reflect)
	report(report)
	follow_up(follow_up)
	__end__([<p>__end__</p>]):::last
	__start__ -.-> follow_up;
	__start__ -.-> plan;
	plan --> research;
	reflect -.-> report;
	reflect -.-> research;
	research --> reflect;
	follow_up --> __end__;
	report --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

## Node Descriptions

- **plan**: Reads the procurement requirements from `data/research_request.md` and splits the request into targeted sub-questions for the selected material.
- **research**: Runs material-filtered Chroma retrieval for the next batch of sub-questions and extracts structured `Finding` items with source file and document date.
- **reflect**: Reviews collected findings against requirements, decides via conditional edge whether to run another research loop (capped at 4 loops), and moves any unanswered questions into `open_questions`.
- **report**: Resolves document conflicts and certificate expiry dates against `2026-11-15`, produces a validated Pydantic `SupplierComparisonReport`, and renders cited Markdown.
- **follow_up**: Answers follow-up questions in an existing `thread_id` directly from the SQLite-saved findings and report without repeating retrieval or research loops.
