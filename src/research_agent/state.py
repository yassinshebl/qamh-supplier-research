"""Typed LangGraph state definition, extraction schemas, and state reducers."""

from __future__ import annotations

from typing import Annotated, TypedDict

from pydantic import BaseModel, Field


class Finding(BaseModel):
    """One verified factual claim extracted from a supplier document."""

    claim: str = Field(description="Concise factual claim directly supported by the chunk.")
    supplier: str = Field(description="Supplier name from the chunk metadata.")
    vendor_id: str = Field(default="", description="Qamh vendor ID from the chunk metadata, e.g. V-1001.")
    source_file: str = Field(description="Exact markdown filename, e.g. rahma_price-list_2026-10.md.")
    document_date: str = Field(description="Document date in YYYY-MM-DD format.")
    document_type: str = Field(
        default="unknown",
        description="Document type: profile, price_list, certificate_summary, or audit_note.",
    )
    category: str = Field(
        default="general",
        description="Topic such as price, capacity, certificate, specification, logistics, payment, status, or conflict.",
    )


class ResearchPlan(BaseModel):
    """Structured list of focused research sub-questions."""

    sub_questions: list[str] = Field(
        description="Ordered list of specific sub-questions to investigate using RAG."
    )


class ExtractedFindings(BaseModel):
    """Structured findings and open questions extracted in one research loop."""

    findings: list[Finding] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)


class ReflectionDecision(BaseModel):
    """Decision on whether another research loop is needed."""

    sufficient: bool = Field(
        description="True when collected findings cover all suppliers and requirements."
    )
    next_questions: list[str] = Field(
        default_factory=list,
        description="Additional targeted queries if more research is needed.",
    )
    open_questions: list[str] = Field(
        default_factory=list,
        description="Unresolved buyer questions to include in the final report.",
    )
    reason: str = Field(description="Short reason for continuing or stopping.")


class FollowUpAnswer(BaseModel):
    """Structured answer to a follow-up question answered from saved thread findings."""

    answer: str = Field(
        description="Direct answer citing source files in brackets like [file.md]."
    )
    cited_sources: list[str] = Field(
        default_factory=list,
        description="Exact filenames cited in the answer.",
    )


def merge_findings(left: list[Finding] | None, right: list[Finding] | None) -> list[Finding]:
    """Reducer that appends new findings while avoiding exact duplicates."""
    combined: list[Finding] = []
    seen: set[tuple[str, str, str]] = set()

    for item in (left or []) + (right or []):
        finding = item if isinstance(item, Finding) else Finding.model_validate(item)
        key = (
            finding.supplier.strip().lower(),
            finding.source_file.strip().lower(),
            finding.claim.strip().lower(),
        )
        if key not in seen:
            seen.add(key)
            combined.append(finding)
    return combined


def merge_unique_strings(left: list[str] | None, right: list[str] | None) -> list[str]:
    """Reducer that appends unique non-empty strings while preserving order."""
    combined: list[str] = []
    seen: set[str] = set()

    for item in (left or []) + (right or []):
        text = str(item).strip()
        if not text:
            continue
        norm = text.lower()
        if norm not in seen:
            seen.add(norm)
            combined.append(text)
    return combined


class ResearchState(TypedDict, total=False):
    """Typed graph state persisted per thread_id by the LangGraph checkpointer."""

    research_question: str
    material: str
    as_of_date: str
    requirements: str
    research_plan: list[str]
    pending_questions: list[str]
    completed_questions: Annotated[list[str], merge_unique_strings]
    findings: Annotated[list[Finding], merge_findings]
    open_questions: Annotated[list[str], merge_unique_strings]
    loop_count: int
    max_loops: int
    model_calls: int
    report_markdown: str
    follow_up_question: str
    follow_up_answer: str
    is_follow_up: bool
