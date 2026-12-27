# Retrieval Evaluation Report

## Setup

- **Embedding model:** Chroma built-in local ONNX (`all-MiniLM-L6-v2`)
- **Metadata filter:** `where={"material": material}`
- **Baseline chunking:** Heading-first (`#`, `##`, `###`) then recursive split (`chunk_size=600`, `chunk_overlap=100`)
- **Baseline collection size:** 74 chunks across 25 supplier documents
- **Top-k evaluated:** `k = 4`

## Totals (Baseline, k = 4)

| Metric | Value | Target |
|---|---|---|
| Questions evaluated | 10 | 10 |
| Hits (at least 1 expected source in top 4) | 10 / 10 (100%) | >= 8 / 10 |
| Mean recall across 10 questions | 1.0000 (100.0%) | - |

## Per-Question Results (k = 4)

| ID | Material | Expected Sources | Retrieved Sources (Top 4) | Hit | Recall |
|---|---|---|---|---|---|
| Q01 | `wheat_flour` | `golden-spike_audit-note_2026-09.md` | `golden-spike_audit-note_2026-09.md;golden-spike_profile_2024-05.md;golden-spike_price-list_2026-10.md` | 1 | 1.00 |
| Q02 | `wheat_flour` | `nour-el-sabah_certificates_2023-04.md;nour-el-sabah_audit-note_2026-11.md` | `nour-el-sabah_audit-note_2026-11.md;nour-el-sabah_certificates_2023-04.md` | 1 | 1.00 |
| Q03 | `wheat_flour` | `rahma_price-list_2026-10.md` | `rahma_price-list_2026-10.md;rahma_price-list_2025-01.md;rahma_profile_2025-11.md` | 1 | 1.00 |
| Q04 | `wheat_flour` | `kheir-agro_audit-note_2026-08.md;kheir-agro_profile_2026-02.md` | `kheir-agro_profile_2026-02.md;kheir-agro_audit-note_2026-08.md;kheir-agro_price-list_2026-10.md` | 1 | 1.00 |
| Q05 | `wheat_flour` | `sinai-crest_audit-note_2026-10.md` | `sinai-crest_audit-note_2026-10.md;sinai-crest_profile_2026-03.md;sinai-crest_price-list_2026-10.md` | 1 | 1.00 |
| Q06 | `wheat_flour` | `rahma_price-list_2026-10.md;rahma_profile_2025-11.md` | `rahma_price-list_2026-10.md;rahma_profile_2025-11.md;rahma_price-list_2025-01.md` | 1 | 1.00 |
| Q07 | `wheat_flour` | `badr-stone_price-list_2026-09.md` | `badr-stone_price-list_2026-09.md;badr-stone_profile_2026-06.md` | 1 | 1.00 |
| Q08 | `wheat_flour` | `badr-stone_profile_2026-06.md` | `badr-stone_profile_2026-06.md;badr-stone_price-list_2026-09.md` | 1 | 1.00 |
| Q09 | `wheat_flour` | `golden-spike_certificates_2026-07.md` | `golden-spike_certificates_2026-07.md;nour-el-sabah_audit-note_2026-11.md;golden-spike_price-list_2026-10.md` | 1 | 1.00 |
| Q10 | `bopp_film` | `sadat-flex_compliance_2023-06.md` | `sadat-flex_profile_2025-08.md;sadat-flex_compliance_2023-06.md` | 1 | 1.00 |

## Weakest or Failed Question Analysis

All 10 questions hit with full recall (1.00) at `k = 4`, so the weakest ranking result was **Q10** (`How old is Sadat Flex Films' food-contact declaration of compliance?`), where the expected source `sadat-flex_compliance_2023-06.md` first appeared at chunk rank **#2** instead of #1 (retrieved order: `sadat-flex_profile_2025-08.md;sadat-flex_compliance_2023-06.md`).

Why this happens: in `Q10`, the supplier profile (`sadat-flex_profile_2025-08.md`) contains the exact query phrase "food-contact declaration of compliance" in a short section, so dense vector search ranked that profile chunk ahead of the actual compliance document (`sadat-flex_compliance_2023-06.md`). Keeping `k = 4` (and filtering by `material`) still surfaced the compliance document cleanly within the top 4 results.

## Configuration Change Experiment (Before vs After)

We tested changing the chunking settings from smaller chunks (`chunk_size=250, chunk_overlap=30, k=4`) to our final setting (`chunk_size=600, chunk_overlap=100, k=4`).

| Configuration | Chunks | k | Hits (/10) | Mean Recall |
|---|---|---|---|---|
| Before (chunk_size=250, overlap=30, k=4) | 83 | 4 | 10 / 10 | 1.0000 |
| After (Final: chunk_size=600, overlap=100, k=4) | 74 | 4 | 10 / 10 | 1.0000 |

### Takeaway

Smaller 250-character chunks split tables and short sections into more fragments (83 chunks vs 74 chunks), which can crowd top-4 results with fragments from a single file. Using 600-character chunks with 100-character overlap keeps each markdown heading section intact and maintains strong recall with fewer total chunks.
