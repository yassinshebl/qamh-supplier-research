"""Pydantic report schema, deterministic validation rules, and Markdown renderer."""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

CITATION_PATTERN = re.compile(r"\[([A-Za-z0-9_.\-]+\.md)\]")


class CertificateStatus(BaseModel):
    """Status of one required supplier certificate checked against the as-of date."""

    name: str = Field(description="Certificate name, e.g. FSSC 22000, ISO 22000, Halal, NFSA, or Food-Contact DoC.")
    valid_until: str = Field(
        description="Expiry date in YYYY-MM-DD format, or 'Not provided' / 'Not verified' if missing."
    )
    status: Literal[
        "valid",
        "expiring_within_90_days",
        "expired",
        "missing_or_unverified",
    ] = Field(description="Validity status checked against the as-of date.")
    source_file: str = Field(description="Exact markdown filename supporting this status.")


class SupplierRow(BaseModel):
    """Comparison table row for one supplier."""

    supplier: str
    vendor_id: str
    delivered_price_egp_per_tonne: str = Field(
        description="Current delivered price in EGP per tonne with packing and [source_file.md] citation."
    )
    capacity: str = Field(
        description="Authoritative current capacity with [source_file.md] citation."
    )
    certificates: list[CertificateStatus] = Field(default_factory=list)
    specification_check: str = Field(
        description="Comparison against Qamh Foods spec limits with [source_file.md] citation."
    )
    lead_time: str = Field(
        description="Authoritative lead time (preferring Qamh audit notes over claims) with [source_file.md] citation."
    )
    payment_terms: str = Field(
        description="Current payment terms with [source_file.md] citation."
    )
    status: str = Field(
        description="Supplier status (e.g., Shortlisted, On hold, Backup only, Blocked, Not shortlisted) with [source_file.md] citation."
    )


class ShortlistEntry(BaseModel):
    """One shortlisted supplier with volume split, reasons, and risks."""

    supplier: str
    allocated_tonnes_per_month: float = Field(
        description="Recommended monthly volume in tonnes (<= 540 for wheat_flour)."
    )
    share_percent: float = Field(
        description="Percentage share of total monthly volume (<= 60 for wheat_flour)."
    )
    reasons: list[str] = Field(
        description="Reasons for shortlisting, each citing [source_file.md]."
    )
    risks: list[str] = Field(
        description="Key risks and expiring-certificate warnings, each citing [source_file.md]."
    )


class DocumentConflict(BaseModel):
    """Record of two disagreeing documents and how the conflict was resolved."""

    supplier: str
    topic: str
    older_or_supplier_source: str = Field(description="Exact filename of the older or contradicted document.")
    older_or_supplier_value: str = Field(description="Value stated in the older or contradicted document.")
    authoritative_source: str = Field(description="Exact filename of the newer or Qamh internal audit/call note.")
    authoritative_value: str = Field(description="Value kept as current truth.")
    resolution: str = Field(description="Short rule-based explanation for keeping the authoritative value.")


class SupplierComparisonReport(BaseModel):
    """Full structured supplier comparison report produced by Gemini."""

    title: str
    material: str
    as_of_date: str = Field(default="2026-11-15")
    executive_summary: str = Field(
        description="Concise decision summary citing source files in brackets like [file.md]."
    )
    suppliers: list[SupplierRow]
    shortlist: list[ShortlistEntry]
    conflicts: list[DocumentConflict] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)


def check_certificate_expiry(
    valid_until: str, as_of_date: str = "2026-11-15"
) -> tuple[Literal["valid", "expiring_within_90_days", "expired", "missing_or_unverified"], int | None]:
    """Classify a certificate expiry date relative to the as-of date."""
    try:
        expiry = date.fromisoformat(valid_until.strip())
        as_of = date.fromisoformat(as_of_date.strip())
    except ValueError:
        return "missing_or_unverified", None

    days_left = (expiry - as_of).days
    if days_left <= 0:
        return "expired", days_left
    if days_left <= 90:
        return "expiring_within_90_days", days_left
    return "valid", days_left


def normalize_certificate_statuses(
    report: SupplierComparisonReport,
) -> SupplierComparisonReport:
    """Enforce deterministic expiry classification on every certificate in the report."""
    for row in report.suppliers:
        for cert in row.certificates:
            computed_status, _ = check_certificate_expiry(
                cert.valid_until, report.as_of_date
            )
            cert.status = computed_status
    return report


def extract_citations(text: str) -> list[str]:
    """Extract all bracketed markdown source citations from text."""
    return CITATION_PATTERN.findall(text)


def validate_report_rules(
    report: SupplierComparisonReport,
    valid_sources: set[str],
    as_of_date: str = "2026-11-15",
) -> list[str]:
    """Check citations, expiry classification, and wheat flour volume constraints."""
    issues: list[str] = []

    def _check_text(label: str, text: str) -> None:
        cited = extract_citations(text)
        if not cited:
            issues.append(f"Missing source citation in {label}.")
            return
        for src in cited:
            if src not in valid_sources:
                issues.append(f"Unknown cited source '{src}' in {label}.")

    _check_text("executive_summary", report.executive_summary)

    for row in report.suppliers:
        for field_name in (
            "delivered_price_egp_per_tonne",
            "capacity",
            "specification_check",
            "lead_time",
            "payment_terms",
            "status",
        ):
            _check_text(f"{row.supplier}.{field_name}", getattr(row, field_name))

        for cert in row.certificates:
            if cert.source_file not in valid_sources:
                issues.append(
                    f"Unknown certificate source '{cert.source_file}' for {row.supplier} ({cert.name})."
                )
            expected_status, _ = check_certificate_expiry(cert.valid_until, as_of_date)
            if cert.status != expected_status:
                issues.append(
                    f"Certificate status mismatch for {row.supplier} {cert.name}: "
                    f"got '{cert.status}', expected '{expected_status}'."
                )

    for entry in report.shortlist:
        for idx, reason in enumerate(entry.reasons, start=1):
            _check_text(f"shortlist.{entry.supplier}.reason[{idx}]", reason)
        for idx, risk in enumerate(entry.risks, start=1):
            _check_text(f"shortlist.{entry.supplier}.risk[{idx}]", risk)
        if report.material == "wheat_flour":
            if entry.share_percent > 60:
                issues.append(
                    f"Shortlisted supplier {entry.supplier} exceeds 60% cap ({entry.share_percent}%)."
                )
            if entry.allocated_tonnes_per_month > 540:
                issues.append(
                    f"Shortlisted supplier {entry.supplier} exceeds 540 t/month cap "
                    f"({entry.allocated_tonnes_per_month} t/month)."
                )

    for conflict in report.conflicts:
        if conflict.older_or_supplier_source not in valid_sources:
            issues.append(
                f"Unknown conflict source '{conflict.older_or_supplier_source}'."
            )
        if conflict.authoritative_source not in valid_sources:
            issues.append(
                f"Unknown conflict source '{conflict.authoritative_source}'."
            )

    return issues


def _format_certificates_cell(certs: list[CertificateStatus], as_of_date: str) -> str:
    """Format a supplier's certificates cleanly for a Markdown table cell."""
    if not certs:
        return "None verified"

    parts: list[str] = []
    for cert in certs:
        status, days_left = check_certificate_expiry(cert.valid_until, as_of_date)
        if status == "expired":
            tag = f"EXPIRED ({cert.valid_until})"
        elif status == "expiring_within_90_days":
            tag = f"Valid until {cert.valid_until} (EXPIRES IN {days_left} DAYS - <=90d RISK)"
        elif status == "valid":
            tag = f"Valid until {cert.valid_until}"
        else:
            tag = f"Missing/Unverified ({cert.valid_until})"
        parts.append(f"{cert.name}: {tag} [{cert.source_file}]")
    return "<br>".join(parts)


def render_report_markdown(report: SupplierComparisonReport) -> str:
    """Render a validated SupplierComparisonReport object into clean Markdown."""
    normalized = normalize_certificate_statuses(report)
    lines: list[str] = [
        f"# {normalized.title}",
        "",
        f"- **Material:** `{normalized.material}`",
        f"- **As-of Date:** `{normalized.as_of_date}`",
        "- **Rule Applied:** Newer documents override older ones; Qamh Foods audit and call notes override supplier claims; certificates expire-checked against as-of date with 90-day risk warnings.",
        "",
        "## Executive Summary",
        "",
        normalized.executive_summary,
        "",
        "## Supplier Comparison Table",
        "",
        "| Supplier | Vendor ID | Delivered Price (EGP/tonne) | Capacity | Certificates & Expiry | Specification vs Limits | Lead Time | Payment Terms | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]

    for row in normalized.suppliers:
        certs_cell = _format_certificates_cell(row.certificates, normalized.as_of_date)
        cells = [
            row.supplier,
            row.vendor_id,
            row.delivered_price_egp_per_tonne,
            row.capacity,
            certs_cell,
            row.specification_check,
            row.lead_time,
            row.payment_terms,
            row.status,
        ]
        escaped = [c.replace("\n", " ").replace("|", "/") for c in cells]
        lines.append("| " + " | ".join(escaped) + " |")

    lines.extend(["", "## Recommended Shortlist and Volume Split", ""])
    if normalized.shortlist:
        lines.extend(
            [
                "| Supplier | Allocated Volume (tonnes/month) | Share (%) |",
                "|---|---|---|",
            ]
        )
        total_vol = 0.0
        total_share = 0.0
        for entry in normalized.shortlist:
            total_vol += entry.allocated_tonnes_per_month
            total_share += entry.share_percent
            lines.append(
                f"| {entry.supplier} | {entry.allocated_tonnes_per_month:g} | {entry.share_percent:g}% |"
            )
        lines.append(f"| **Total** | **{total_vol:g}** | **{total_share:g}%** |")
        lines.append("")

        for entry in normalized.shortlist:
            lines.append(
                f"### {entry.supplier} ({entry.allocated_tonnes_per_month:g} tonnes/month, {entry.share_percent:g}%)"
            )
            lines.append("")
            lines.append("**Reasons:**")
            for reason in entry.reasons:
                lines.append(f"- {reason}")
            lines.append("")
            lines.append("**Risks to Track:**")
            for risk in entry.risks:
                lines.append(f"- {risk}")
            lines.append("")
    else:
        lines.append("No suppliers met all requirements on the as-of date.")
        lines.append("")

    # Dedicated expiry summary section so <=90-day and expired certificates are unmistakable.
    expiry_alerts: list[str] = []
    for row in normalized.suppliers:
        for cert in row.certificates:
            status, days_left = check_certificate_expiry(
                cert.valid_until, normalized.as_of_date
            )
            if status == "expired":
                expiry_alerts.append(
                    f"- **EXPIRED:** {row.supplier} - {cert.name} expired on `{cert.valid_until}` [{cert.source_file}]"
                )
            elif status == "expiring_within_90_days":
                expiry_alerts.append(
                    f"- **EXPIRING WITHIN 90 DAYS:** {row.supplier} - {cert.name} expires on `{cert.valid_until}` ({days_left} days from {normalized.as_of_date}) [{cert.source_file}]"
                )
            elif status == "missing_or_unverified":
                expiry_alerts.append(
                    f"- **MISSING / UNVERIFIED:** {row.supplier} - {cert.name} ({cert.valid_until}) [{cert.source_file}]"
                )

    if expiry_alerts:
        lines.extend(["## Certificate Expiry and Compliance Alerts", ""])
        lines.extend(expiry_alerts)
        lines.append("")

    lines.extend(["## Document Conflicts and Out-of-Date Claims Found", ""])
    if normalized.conflicts:
        lines.extend(
            [
                "| Supplier | Topic | Older / Contradicted Source | Older / Contradicted Value | Authoritative Source | Authoritative Value | Resolution |",
                "|---|---|---|---|---|---|---|",
            ]
        )
        for conflict in normalized.conflicts:
            row_cells = [
                conflict.supplier,
                conflict.topic,
                f"[{conflict.older_or_supplier_source}]",
                conflict.older_or_supplier_value,
                f"[{conflict.authoritative_source}]",
                conflict.authoritative_value,
                conflict.resolution,
            ]
            escaped = [c.replace("\n", " ").replace("|", "/") for c in row_cells]
            lines.append("| " + " | ".join(escaped) + " |")
        lines.append("")
    else:
        lines.append("No document conflicts found for this material.")
        lines.append("")

    lines.extend(["## Open Questions", ""])
    if normalized.open_questions:
        for question in normalized.open_questions:
            lines.append(f"- {question}")
    else:
        lines.append("- None.")
    lines.append("")

    return "\n".join(lines)
