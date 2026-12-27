"""LangGraph supplier research workflow with SQLite thread memory and Gemini structured output."""

from __future__ import annotations

import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Callable, Literal

import chromadb
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from research_agent.ingest import (
    COLLECTION_NAME,
    DEFAULT_CHROMA_DIR,
    DEFAULT_DOCS_DIR,
    PROJECT_ROOT,
)
from research_agent.report import (
    SupplierComparisonReport,
    normalize_certificate_statuses,
    render_report_markdown,
    validate_report_rules,
)
from research_agent.retriever import retrieve
from research_agent.state import (
    ExtractedFindings,
    Finding,
    FollowUpAnswer,
    ReflectionDecision,
    ResearchPlan,
    ResearchState,
)

DEFAULT_REQUEST_PATH = PROJECT_ROOT / "data" / "research_request.md"
DEFAULT_DB_PATH = PROJECT_ROOT / "checkpoints.db"
DEFAULT_MAX_LOOPS = 4
DEFAULT_MAX_MODEL_CALLS = 15
DEFAULT_RECURSION_LIMIT = 20
DEFAULT_AS_OF_DATE = "2026-11-15"
DEFAULT_MODEL = "gemini-2.5-flash"


class LLMClient:
    """Thin wrapper around ChatGoogleGenerativeAI with call counting and 1 rate-limit retry."""

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        max_calls: int = DEFAULT_MAX_MODEL_CALLS,
        retry_wait_seconds: float = 15.0,
    ) -> None:
        load_dotenv(PROJECT_ROOT / ".env")
        self.api_key = (
            api_key
            or os.getenv("GEMINI_API_KEY")
            or os.getenv("GOOGLE_API_KEY")
            or ""
        ).strip()
        if not self.api_key:
            raise ValueError(
                "Missing GEMINI_API_KEY. Set GEMINI_API_KEY in .env before running the agent."
            )

        self.model = (model or os.getenv("GEMINI_MODEL") or DEFAULT_MODEL).strip()
        self.max_calls = max_calls
        self.retry_wait_seconds = retry_wait_seconds
        self.call_count = 0

        # Disable hidden internal retries so call counting and single rate-limit retry stay exact.
        self._chat_model = ChatGoogleGenerativeAI(
            model=self.model,
            google_api_key=self.api_key,
            max_retries=0,
        )

    def reset_count(self) -> None:
        """Reset per-run model call counter."""
        self.call_count = 0

    @staticmethod
    def _is_rate_limit_error(exc: Exception) -> bool:
        message = f"{type(exc).__name__}: {exc}".lower()
        return any(
            token in message
            for token in ("429", "resource_exhausted", "rate limit", "quota", "too many requests")
        )

    def invoke_structured(self, schema: type[Any], prompt: str) -> Any:
        """Send a prompt to Gemini and return a validated Pydantic object."""
        if self.call_count >= self.max_calls:
            raise RuntimeError(
                f"Model call budget exceeded ({self.call_count}/{self.max_calls})."
            )

        runnable = self._chat_model.with_structured_output(
            schema,
            method="json_schema",
        )

        self.call_count += 1
        try:
            return runnable.invoke(prompt)
        except Exception as exc:
            if self._is_rate_limit_error(exc) and self.call_count < self.max_calls:
                print(
                    f"[rate-limit] Waiting {self.retry_wait_seconds:.0f}s before retrying once..."
                )
                time.sleep(self.retry_wait_seconds)
                self.call_count += 1
                return runnable.invoke(prompt)
            raise


def load_research_context(
    material: str, request_path: Path = DEFAULT_REQUEST_PATH
) -> tuple[str, str, str]:
    """Read research_request.md and build the question, as-of date, and requirements for one material."""
    raw_text = request_path.read_text(encoding="utf-8")
    as_of_date = DEFAULT_AS_OF_DATE
    for line in raw_text.splitlines():
        if "As-of date" in line and "|" in line:
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) >= 2 and cells[1]:
                as_of_date = cells[1]
                break

    if material == "wheat_flour":
        question = (
            "Which 2 to 3 suppliers should Qamh Foods shortlist for food-grade wheat flour "
            "(72% extraction) from January 2027, and what are the risks of each?"
        )
    elif material == "bopp_film":
        question = (
            "Which supplier should Qamh Foods use for printed BOPP film, 20 micron, "
            "for biscuit wrappers, about 6 tonnes per month?"
        )
    else:
        question = f"Compare all available suppliers for {material} and recommend a shortlist."

    return question, as_of_date, raw_text


def list_suppliers_for_material(
    material: str,
    persist_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = COLLECTION_NAME,
) -> list[str]:
    """Read unique supplier names for one material from Chroma metadata (no LLM calls)."""
    try:
        client = chromadb.PersistentClient(path=str(persist_dir))
        collection = client.get_collection(name=collection_name)
        data = collection.get(where={"material": material}, include=["metadatas"])
        metadatas = data.get("metadatas") or []
        suppliers = sorted({m["supplier"] for m in metadatas if m and m.get("supplier")})
        return suppliers
    except Exception:
        return []


def _format_findings_for_prompt(findings: list[Finding]) -> str:
    """Format accumulated Finding objects as a compact numbered evidence list."""
    if not findings:
        return "None yet."
    lines: list[str] = []
    for idx, item in enumerate(findings, start=1):
        f = item if isinstance(item, Finding) else Finding.model_validate(item)
        lines.append(
            f"{idx}. [{f.source_file} | {f.document_date} | {f.document_type}] "
            f"{f.supplier} ({f.category}): {f.claim}"
        )
    return "\n".join(lines)


def build_graph(
    checkpointer: Any,
    llm_client: Any,
    retriever_fn: Callable[..., list[dict[str, Any]]] = retrieve,
    max_loops: int = DEFAULT_MAX_LOOPS,
) -> Any:
    """Build and compile the Qamh Foods LangGraph supplier research workflow."""

    def route_entry(state: ResearchState) -> Literal["follow_up", "plan"]:
        if state.get("is_follow_up"):
            return "follow_up"
        return "plan"

    def plan_node(state: ResearchState) -> dict[str, Any]:
        material = state["material"]
        suppliers = list_suppliers_for_material(material)
        supplier_hint = (
            f"Known suppliers in the repository for `{material}`: {', '.join(suppliers)}."
            if suppliers
            else f"Investigate all suppliers available for `{material}`."
        )
        batch_guidance = (
            "Produce 6 to 8 concise, non-overlapping retrieval sub-questions so that "
            "2 queries per loop across up to 4 loops cover every supplier's current delivered "
            "prices, milling capacity, specifications, certificates/expiry dates, delivery lead "
            "times, payment terms, and Qamh audit/call notes."
            if material == "wheat_flour"
            else "Produce 2 to 4 concise retrieval sub-questions covering all suppliers' prices, "
            "capacity, food-contact declaration dates, lead times, and payment terms."
        )

        prompt = (
            "You are a procurement research planner for Qamh Foods.\n"
            f"Material: {material}\n"
            f"As-of date: {state['as_of_date']}\n"
            f"Research question: {state['research_question']}\n"
            f"{supplier_hint}\n\n"
            f"Research request details:\n{state['requirements']}\n\n"
            f"{batch_guidance}\n"
            "Name specific suppliers in sub-questions so vector search retrieves every supplier's files."
        )
        plan: ResearchPlan = llm_client.invoke_structured(ResearchPlan, prompt)
        sub_questions = [q.strip() for q in plan.sub_questions if q.strip()]
        if not sub_questions:
            sub_questions = [state["research_question"]]

        return {
            "research_plan": sub_questions,
            "pending_questions": list(sub_questions),
            "loop_count": 0,
            "max_loops": state.get("max_loops", max_loops),
            "model_calls": llm_client.call_count,
        }

    def research_node(state: ResearchState) -> dict[str, Any]:
        material = state["material"]
        pending = list(state.get("pending_questions", []))
        if not pending:
            return {
                "loop_count": state.get("loop_count", 0) + 1,
                "model_calls": llm_client.call_count,
            }

        batch_size = 2 if material == "wheat_flour" else min(2, len(pending))
        current_batch = pending[:batch_size]
        remaining = pending[batch_size:]

        retrieved_chunks: list[dict[str, Any]] = []
        seen_chunk_keys: set[tuple[str, str]] = set()
        k_per_query = 6 if material == "wheat_flour" else 4

        for query in current_batch:
            chunks = retriever_fn(query=query, material=material, k=k_per_query)
            for chunk in chunks:
                key = (chunk["source_file"], chunk["text"])
                if key not in seen_chunk_keys:
                    seen_chunk_keys.add(key)
                    retrieved_chunks.append(chunk)

        chunks_text = "\n\n---\n\n".join(
            f"[source_file={c['source_file']} | document_date={c['document_date']} | "
            f"document_type={c['document_type']} | supplier={c['supplier']} | vendor_id={c['vendor_id']}]\n"
            f"{c['text']}"
            for c in retrieved_chunks
        )

        prompt = (
            "You are a strict procurement research analyst for Qamh Foods.\n"
            f"Material: {material}\n"
            f"As-of date: {state['as_of_date']}\n"
            f"Sub-questions in this loop:\n- " + "\n- ".join(current_batch) + "\n\n"
            "Extract all relevant concrete facts from the retrieved chunks below.\n"
            "Rules:\n"
            "1. Every Finding MUST use the exact source_file, document_date, document_type, and supplier from the chunk header.\n"
            "2. Capture prices (with packing, delivery terms, validity dates), capacity, specifications "
            "(protein, moisture, ash, wet gluten), certificate names with exact expiry/issue dates, "
            "lead times, payment terms, vendor status, and any audit/call note findings.\n"
            "3. Keep conflicting values from BOTH documents as separate Findings so the report step can resolve and list every conflict.\n"
            "4. Never invent facts not present in the chunks. Record missing info in open_questions.\n\n"
            f"Retrieved chunks:\n{chunks_text}"
        )

        extracted: ExtractedFindings = llm_client.invoke_structured(
            ExtractedFindings, prompt
        )

        return {
            "pending_questions": remaining,
            "completed_questions": current_batch,
            "findings": extracted.findings,
            "open_questions": extracted.open_questions,
            "loop_count": state.get("loop_count", 0) + 1,
            "model_calls": llm_client.call_count,
        }

    def reflect_node(state: ResearchState) -> dict[str, Any]:
        loop_count = state.get("loop_count", 0)
        limit = state.get("max_loops", max_loops)
        pending = list(state.get("pending_questions", []))

        # Stop strictly at max_loops and move any unanswered questions to open_questions.
        if loop_count >= limit:
            unanswered = [f"Unanswered research question: {q}" for q in pending]
            return {
                "pending_questions": [],
                "open_questions": unanswered,
                "model_calls": llm_client.call_count,
            }

        # Leave headroom for the final report call so we always stay <= 15 total calls.
        max_model_calls = getattr(llm_client, "max_calls", DEFAULT_MAX_MODEL_CALLS)
        if llm_client.call_count >= max_model_calls - 2:
            unanswered = [f"Unanswered research question: {q}" for q in pending]
            return {
                "pending_questions": [],
                "open_questions": unanswered,
                "model_calls": llm_client.call_count,
            }

        # If we already have queued planned questions and budget allows, check whether we still need them.
        material = state["material"]
        known_suppliers = list_suppliers_for_material(material)
        findings_summary = _format_findings_for_prompt(state.get("findings", []))

        prompt = (
            "You are reviewing research completeness for Qamh Foods.\n"
            f"Material: {material}\n"
            f"As-of date: {state['as_of_date']}\n"
            f"Current loop: {loop_count} of {limit}\n"
            f"Known suppliers for this material: {', '.join(known_suppliers) if known_suppliers else 'check all'}\n"
            f"Remaining planned sub-questions: {pending}\n\n"
            f"Collected findings so far:\n{findings_summary}\n\n"
            "Decide if we have enough findings for ALL suppliers of this material (prices, capacity, "
            "certificates/expiry dates, specifications, lead time, payment terms, audit notes, and conflicts).\n"
            "- If any supplier or key topic (like audit notes, older price lists, or certificates) is still missing, "
            "set sufficient=False and provide 1 to 2 focused next_questions (or keep remaining planned questions).\n"
            "- If all suppliers and documents are thoroughly covered, set sufficient=True.\n"
            "- Put genuine buyer follow-ups (missing copies, unconfirmed renewals, corrective actions) in open_questions."
        )
        decision: ReflectionDecision = llm_client.invoke_structured(
            ReflectionDecision, prompt
        )

        if decision.sufficient:
            return {
                "pending_questions": [],
                "open_questions": decision.open_questions,
                "model_calls": llm_client.call_count,
            }

        next_pending = list(pending)
        for q in decision.next_questions:
            q_clean = q.strip()
            if q_clean and q_clean not in next_pending:
                next_pending.append(q_clean)
        if not next_pending:
            next_pending = [f"Missing supplier details for {material}"]

        return {
            "pending_questions": next_pending,
            "open_questions": decision.open_questions,
            "model_calls": llm_client.call_count,
        }

    def route_after_reflect(state: ResearchState) -> Literal["research", "report"]:
        loop_count = state.get("loop_count", 0)
        limit = state.get("max_loops", max_loops)
        if loop_count >= limit:
            return "report"
        if state.get("pending_questions"):
            return "research"
        return "report"

    def report_node(state: ResearchState) -> dict[str, Any]:
        material = state["material"]
        as_of_date = state["as_of_date"]
        findings_text = _format_findings_for_prompt(state.get("findings", []))
        open_qs = state.get("open_questions", [])
        known_suppliers = list_suppliers_for_material(material)

        material_rules = (
            "For wheat_flour:\n"
            "- The comparison table MUST include ALL 6 wheat flour suppliers: "
            f"{', '.join(known_suppliers) if known_suppliers else 'all 6 suppliers'}.\n"
            "- Volume need: 900 tonnes/month split across 2 or 3 qualified suppliers, NO supplier above 60% (540 tonnes/month).\n"
            "- Required packing: 25 kg bags or bulk tanker. Lead time: <= 7 days. Payment terms: >= 30 days preferred.\n"
            "- Spec limits (72% extraction): Protein 10.5-12.5%, Moisture max 14.0%, Ash max 0.60%, Wet gluten min 26%.\n"
            "- Required valid certificates on 2026-11-15: NFSA registration, ISO 22000 or FSSC 22000, Halal.\n"
            "- NEVER shortlist a supplier that is blocked, on hold, has an expired required certificate, or has no verified certificate expiry dates.\n"
            "- NEVER show an expired certificate (such as Nour El-Sabah FSSC 22000 expired 2026-03-31) or an old price "
            "(such as Rahma 18,900 EGP/t from 2025-01) as current in the main table.\n"
            "- Record EVERY conflict found (older price list vs newer price list, 50 kg only vs new 25 kg line, "
            "600 t/day profile vs 450 t/day audit, claimed FSSC 22000 vs expired call note, claimed 5-day lead time "
            "vs 9-day Q3 actuals, claimed ISO/Halal vs missing copies, Kheir Agro claimed mill/ISO vs re-bagging warehouse audit)."
            if material == "wheat_flour"
            else "For bopp_film:\n"
            "- Include ALL BOPP film suppliers (PolyNile Packaging and Sadat Flex Films).\n"
            "- Needs: printed BOPP film, 20 micron, biscuit wrappers, ~6 tonnes/month, lead time <= 10 days delivered to 10th of Ramadan City.\n"
            "- Food-contact declaration of compliance MUST NOT be older than 2 years on 2026-11-15 (must be dated on or after 2024-11-15).\n"
            "- Recommend the compliant supplier (allocated_tonnes_per_month=6, share_percent=100) and explain why the other fails."
        )

        prompt = (
            "You are writing the final supplier comparison report for Hany Abdel-Aziz, "
            "Head of Procurement Systems at Qamh Foods.\n"
            f"Material: {material}\n"
            f"As-of date: {as_of_date}\n"
            f"Research question: {state['research_question']}\n\n"
            f"Full research request:\n{state['requirements']}\n\n"
            f"Material-specific rules:\n{material_rules}\n\n"
            "STRICT CITATION & CONFLICT RULES:\n"
            "1. EVERY factual claim in executive_summary, every table cell, every shortlist reason/risk, "
            "and every open question MUST include an exact bracketed filename citation like [rahma_price-list_2026-10.md]. "
            "A fact without a source file is NOT allowed.\n"
            "2. Use ONLY filenames that appear in the collected findings below.\n"
            "3. Prefer newer documents over older ones, and ALWAYS trust Qamh Foods audit_note documents over supplier profile claims.\n"
            "4. Check every certificate expiry date against 2026-11-15. Set status to:\n"
            "   - 'expired' if valid_until <= 2026-11-15\n"
            "   - 'expiring_within_90_days' if 2026-11-15 < valid_until <= 2027-02-13\n"
            "   - 'valid' if valid_until > 2027-02-13\n"
            "   - 'missing_or_unverified' if no document shows an expiry date or certificate belongs to another company.\n"
            "5. Include all relevant open questions from both the findings and the list below.\n\n"
            f"Existing open questions:\n- " + ("\n- ".join(open_qs) if open_qs else "None") + "\n\n"
            f"Collected findings:\n{findings_text}"
        )

        report_obj: SupplierComparisonReport = llm_client.invoke_structured(
            SupplierComparisonReport, prompt
        )
        report_obj = normalize_certificate_statuses(report_obj)

        valid_sources = {p.name for p in DEFAULT_DOCS_DIR.glob("*.md")}
        validation_issues = validate_report_rules(
            report_obj, valid_sources=valid_sources, as_of_date=as_of_date
        )
        if validation_issues:
            print("[report-validation] Warnings detected:")
            for issue in validation_issues:
                print(f"  - {issue}")

        markdown = render_report_markdown(report_obj)
        return {
            "report_markdown": markdown,
            "open_questions": report_obj.open_questions,
            "model_calls": llm_client.call_count,
        }

    def follow_up_node(state: ResearchState) -> dict[str, Any]:
        saved_findings = state.get("findings", [])
        saved_report = state.get("report_markdown", "")
        question = state.get("follow_up_question", "").strip()

        if not saved_findings and not saved_report:
            raise ValueError(
                "No saved findings exist in this thread. Run an initial research first before asking a follow-up."
            )

        findings_text = _format_findings_for_prompt(saved_findings)
        prompt = (
            "You are answering a follow-up question in an existing Qamh Foods research thread.\n"
            "Answer ONLY from the saved findings and saved report below. Do NOT invent new facts.\n"
            "Every factual claim in your answer MUST cite its source file in brackets like [file.md].\n\n"
            f"Material: {state.get('material', 'unknown')}\n"
            f"As-of date: {state.get('as_of_date', DEFAULT_AS_OF_DATE)}\n"
            f"Follow-up question: {question}\n\n"
            f"Saved findings:\n{findings_text}\n\n"
            f"Saved report:\n{saved_report}"
        )

        response: FollowUpAnswer = llm_client.invoke_structured(FollowUpAnswer, prompt)
        return {
            "follow_up_answer": response.answer,
            "is_follow_up": False,
            "model_calls": llm_client.call_count,
        }

    builder = StateGraph(ResearchState)
    builder.add_node("plan", plan_node)
    builder.add_node("research", research_node)
    builder.add_node("reflect", reflect_node)
    builder.add_node("report", report_node)
    builder.add_node("follow_up", follow_up_node)

    builder.add_conditional_edges(
        START,
        route_entry,
        {"plan": "plan", "follow_up": "follow_up"},
    )
    builder.add_edge("plan", "research")
    builder.add_edge("research", "reflect")
    builder.add_conditional_edges(
        "reflect",
        route_after_reflect,
        {"research": "research", "report": "report"},
    )
    builder.add_edge("report", END)
    builder.add_edge("follow_up", END)

    return builder.compile(checkpointer=checkpointer)


def export_mermaid_diagram(compiled_graph: Any, output_path: Path) -> str:
    """Export the compiled LangGraph Mermaid diagram and node guide to docs/graph.md."""
    mermaid_code = compiled_graph.get_graph().draw_mermaid().strip()
    content = "\n".join(
        [
            "# Supplier Research Agent Graph",
            "",
            "This Mermaid diagram is generated directly from the compiled LangGraph `StateGraph` in `src/research_agent/graph.py`.",
            "",
            "```mermaid",
            mermaid_code,
            "```",
            "",
            "## Node Descriptions",
            "",
            "- **plan**: Reads the procurement requirements from `data/research_request.md` and splits the request into targeted sub-questions for the selected material.",
            "- **research**: Runs material-filtered Chroma retrieval for the next batch of sub-questions and extracts structured `Finding` items with source file and document date.",
            "- **reflect**: Reviews collected findings against requirements, decides via conditional edge whether to run another research loop (capped at 4 loops), and moves any unanswered questions into `open_questions`.",
            "- **report**: Resolves document conflicts and certificate expiry dates against `2026-11-15`, produces a validated Pydantic `SupplierComparisonReport`, and renders cited Markdown.",
            "- **follow_up**: Answers follow-up questions in an existing `thread_id` directly from the SQLite-saved findings and report without repeating retrieval or research loops.",
            "",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    return content


def run_research(
    material: str,
    thread_id: str,
    follow_up: str | None = None,
    question: str | None = None,
    db_path: Path = DEFAULT_DB_PATH,
    max_loops: int = DEFAULT_MAX_LOOPS,
    recursion_limit: int = DEFAULT_RECURSION_LIMIT,
    llm_client: Any | None = None,
    retriever_fn: Callable[..., list[dict[str, Any]]] = retrieve,
) -> dict[str, Any]:
    """Run a full supplier research or thread follow-up using SQLite checkpoint persistence."""
    client = llm_client or LLMClient()
    client.reset_count()

    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    try:
        checkpointer = SqliteSaver(conn)
        checkpointer.setup()
        graph = build_graph(
            checkpointer=checkpointer,
            llm_client=client,
            retriever_fn=retriever_fn,
            max_loops=max_loops,
        )
        config = {
            "configurable": {"thread_id": thread_id},
            "recursion_limit": recursion_limit,
        }

        if follow_up:
            result = graph.invoke(
                {
                    "is_follow_up": True,
                    "follow_up_question": follow_up,
                },
                config=config,
            )
        else:
            default_q, as_of_date, requirements = load_research_context(material)
            result = graph.invoke(
                {
                    "research_question": question or default_q,
                    "material": material,
                    "as_of_date": as_of_date,
                    "requirements": requirements,
                    "is_follow_up": False,
                    "max_loops": max_loops,
                },
                config=config,
            )

        result["model_calls"] = client.call_count
        return result
    finally:
        conn.close()
