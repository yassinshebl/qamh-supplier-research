# LangGraph Checkpointer Thread Memory Demo

This file records the verbatim console output of 3 CLI runs backed by LangGraph's `SqliteSaver` checkpointer (`checkpoints.db`):

| Run | Thread ID | Material | Mode | Research Loops | Saved Findings | Model Calls (<= 15) |
|---|---|---|---|---|---|---|
| 1 | `flour-jan27` | `wheat_flour` | Full research | 4 / 4 | 74 | 9 / 15 |
| 2 | `flour-jan27` | `wheat_flour` | Follow-up (reuses saved findings) | 0 (reused) | 74 | 1 / 15 |
| 3 | `bopp-jan27` | `bopp_film` | Full research (isolated thread) | 3 / 4 | 24 | 10 / 15 |

Notice how Run 2 answers the follow-up question directly from the 74 saved findings in thread `flour-jan27` with only **1 model call** and zero new research loops, while Run 3 (`bopp-jan27`) starts a completely separate thread and never sees any wheat flour findings.

---

## Run 1: Wheat Flour Thread (`flour-jan27`)

Command:

```powershell
$env:PYTHONPATH="src"
.venv\Scripts\python.exe -m research_agent --material wheat_flour --thread flour-jan27 --output reports\wheat_flour_report.md
```

Console output:

```text
=== Qamh Supplier Research Agent (full research) ===
Thread ID   : flour-jan27
Material    : wheat_flour
Model       : gemini-3.5-flash-lite
------------------------------------------------------------
Saved report to: D:\Sprints\ITIDA X Sprints Train-To-Hire\sprints 3\qahm-supplier-research\reports\wheat_flour_report.md

# Supplier Comparison Report: Food-Grade Wheat Flour (72% Extraction) for January 2027

- **Material:** `wheat_flour`
- **As-of Date:** `2026-11-15`
- **Rule Applied:** Newer documents override older ones; Qamh Foods audit and call notes override supplier claims; certificates expire-checked against as-of date with 90-day risk warnings.

## Executive Summary

To fulfill Qamh Foods' monthly requirement of 900 tonnes of food-grade wheat flour (72% extraction) starting January 2027, we evaluated all 6 registered wheat flour suppliers [badr-stone_profile_2026-06.md]. Based on pricing, valid certification, audit performance, and compliance with our delivery and spec requirements, we recommend a split award between Golden Spike Mills (V-1001) and Rahma Grain Mills (V-1002) [golden-spike_price-list_2026-10.md] [rahma_price-list_2026-10.md]. Golden Spike Mills is shortlisted for 540 tonnes per month (60%) [golden-spike_price-list_2026-10.md], offering competitive pricing (21,300 EGP/t bulk tanker) [golden-spike_price-list_2026-10.md] and valid FSSC 22000 certification [golden-spike_certificates_2026-07.md], though monitoring is required for a minor pest control audit finding [golden-spike_audit-note_2026-09.md] and reduced capacity [golden-spike_audit-note_2026-09.md]. Rahma Grain Mills is shortlisted for 360 tonnes per month (40%) [rahma_price-list_2026-10.md], providing reliable delivery of 25 kg bags at 22,750 EGP/t delivered [rahma_price-list_2026-10.md] and valid ISO/Halal/NFSA certificates [rahma_certificates_2026-02.md], with an expiring ISO certificate warning on 2027-02-14 [rahma_certificates_2026-02.md]. Badr Stone Mills is kept as a high-cost backup option due to premium pricing (26,500 EGP/t) [badr-stone_price-list_2026-09.md]. Nour El-Sabah Milling is on hold pending receipt of its renewed FSSC 22000 certificate [nour-el-sabah_audit-note_2026-11.md]. Sinai Crest Flour Co. is restricted to backup status due to lead time delays [sinai-crest_audit-note_2026-10.md] and missing certificate copies [sinai-crest_audit-note_2026-10.md]. Kheir Agro Trading is permanently blocked following an unannounced audit revealing fraudulent re-bagging and no milling equipment [kheir-agro_audit-note_2026-08.md].

## Supplier Comparison Table

| Supplier | Vendor ID | Delivered Price (EGP/tonne) | Capacity | Certificates & Expiry | Specification vs Limits | Lead Time | Payment Terms | Status |
|---|---|---|---|---|---|---|---|---|
| Badr Stone Mills | V-1005 | 26,500 EGP per tonne delivered in 25 kg paper bags, excluding 14% VAT [badr-stone_price-list_2026-09.md] | 40 tonnes per day total; up to 150 tonnes per month available for one new customer [badr-stone_profile_2026-06.md] | ISO 22000: Valid until 2028-04-30 [badr-stone_certificates_2026-05.md]<br>Halal: Valid until 2027-04-30 [badr-stone_certificates_2026-05.md]<br>NFSA: Valid until 2029-01-31 [badr-stone_certificates_2026-05.md] | Protein 11.5 - 12.5% (PASS), Moisture max 13.5% (PASS), Ash 0.60 - 0.65% (FAIL - exceeds max 0.60% limit), Wet gluten min 29% (PASS) [badr-stone_profile_2026-06.md] | 2 days from order [badr-stone_profile_2026-06.md] | 15 days from invoice date [badr-stone_price-list_2026-09.md] | Backup only - high price and high ash spec [badr-stone_price-list_2026-09.md] [badr-stone_profile_2026-06.md] |
| Golden Spike Mills | V-1001 | 21,800 EGP per tonne in 25 kg bags; 21,300 EGP per tonne in bulk tanker delivered, excluding 14% VAT [golden-spike_price-list_2026-10.md] | 450 tonnes per day current capacity (reduced from 600 tonnes per day due to line 3 stoppage) [golden-spike_profile_2024-05.md] [golden-spike_audit-note_2026-09.md] | FSSC 22000: Valid until 2027-06-17 [golden-spike_certificates_2026-07.md]<br>Halal: Valid until 2027-01-31 (EXPIRES IN 77 DAYS - <=90d RISK) [golden-spike_certificates_2026-07.md]<br>NFSA: Valid until 2029-03-09 [golden-spike_certificates_2026-07.md] | Protein 11.4% (PASS), Moisture 13.6% (PASS), Ash 0.53% (PASS), Wet gluten min 27% (PASS) [golden-spike_audit-note_2026-09.md] [golden-spike_profile_2024-05.md] | 3 to 4 days from order [golden-spike_profile_2024-05.md] | 45 days from invoice date [golden-spike_price-list_2026-10.md] | Shortlisted (Primary supplier, 60% volume share) [golden-spike_price-list_2026-10.md] |
| Kheir Agro Trading | V-1006 | 20,400 EGP per tonne delivered in 50 kg bags [kheir-agro_price-list_2026-10.md] | Claimed 400 tonnes per day (fraudulent claim, actual site is a re-bagging warehouse) [kheir-agro_profile_2026-02.md] [kheir-agro_audit-note_2026-08.md] | ISO 22000: Missing/Unverified (Not provided) [kheir-agro_audit-note_2026-08.md]<br>Halal: Missing/Unverified (Not provided) [kheir-agro_audit-note_2026-08.md]<br>NFSA: Missing/Unverified (Not provided) [kheir-agro_audit-note_2026-08.md] | Protein 11.0 - 12.0% (PASS), Moisture max 14.0% (PASS), Ash max 0.55% (PASS) [kheir-agro_profile_2026-02.md] | 2 days anywhere in Greater Cairo and Sharqia [kheir-agro_profile_2026-02.md] | 30 days from invoice date [kheir-agro_price-list_2026-10.md] | Blocked (Blocked on 25 August 2026 due to invalid cert, no milling equipment, and re-bagging Rahma flour) [kheir-agro_audit-note_2026-08.md] |
| Nour El-Sabah Milling | V-1003 | 21,200 EGP per tonne for 25 kg bags delivered, excluding 14% VAT [nour-el-sabah_price-list_2026-09.md] | 520 tonnes per day [nour-el-sabah_profile_2026-01.md] | FSSC 22000: EXPIRED (2026-03-31) [nour-el-sabah_certificates_2023-04.md]<br>Halal: Valid until 2026-12-31 (EXPIRES IN 46 DAYS - <=90d RISK) [nour-el-sabah_certificates_2023-04.md]<br>NFSA: Valid until 2027-09-30 [nour-el-sabah_certificates_2023-04.md] | Protein 11.0 - 12.5% (PASS), Moisture max 13.5% (PASS), Ash max 0.60% (PASS), Wet gluten min 28% (PASS) [nour-el-sabah_profile_2026-01.md] | 5 days for the 250 km distance to 10th of Ramadan City [nour-el-sabah_profile_2026-01.md] | 60 days from invoice date [nour-el-sabah_price-list_2026-09.md] | On hold (FSSC 22000 expired 31 March 2026; re-certification passed 20 October 2026 awaiting certificate copy) [nour-el-sabah_audit-note_2026-11.md] |
| Rahma Grain Mills | V-1002 | 22,750 EGP per tonne for 72% extraction in 25 kg bags delivered 10th of Ramadan City, excluding 14% VAT [rahma_price-list_2026-10.md] | 380 tonnes per day on 2 lines [rahma_profile_2025-11.md] | ISO 22000: Valid until 2027-02-14 [rahma_certificates_2026-02.md]<br>Halal: Valid until 2027-05-30 [rahma_certificates_2026-02.md]<br>NFSA: Valid until 2028-08-31 [rahma_certificates_2026-02.md] | Protein 10.5 - 11.5% (PASS), Moisture max 14.0% (PASS), Ash max 0.58% (PASS), Wet gluten min 26% (PASS) [rahma_profile_2025-11.md] | 4 to 5 days for the 120 km distance to 10th of Ramadan City [rahma_profile_2025-11.md] [rahma_price-list_2026-10.md] | 30 days from invoice date [rahma_price-list_2026-10.md] | Shortlisted (Secondary supplier, 40% volume share) [rahma_price-list_2026-10.md] |
| Sinai Crest Flour Co. | V-1004 | 21,950 EGP per tonne for bakers' flour 72% extraction delivered in 25 kg bags, excluding 14% VAT [sinai-crest_price-list_2026-10.md] | 300 tonnes per day [sinai-crest_profile_2026-03.md] | ISO 22000: Missing/Unverified (Not provided) [sinai-crest_audit-note_2026-10.md]<br>Halal: Missing/Unverified (Not provided) [sinai-crest_audit-note_2026-10.md]<br>NFSA: Missing/Unverified (Not provided) [sinai-crest_audit-note_2026-10.md] | Protein 11.0 - 11.8% (PASS), Moisture max 14.5% (FAIL - exceeds Qamh max 14.0% limit, accepted with deviation on lot arrival at 14.4%), Ash max 0.58% (PASS) [sinai-crest_profile_2026-03.md] [sinai-crest_audit-note_2026-10.md] | 9 days average (exceeds promised 5 days due to truck shortages) [sinai-crest_audit-note_2026-10.md] | 30 days from invoice date [sinai-crest_price-list_2026-10.md] | Backup only (Restricted due to delivery delays and missing certificate copies) [sinai-crest_audit-note_2026-10.md] |

## Recommended Shortlist and Volume Split

| Supplier | Allocated Volume (tonnes/month) | Share (%) |
|---|---|---|
| Golden Spike Mills | 540 | 60% |
| Rahma Grain Mills | 360 | 40% |
| **Total** | **900** | **100%** |

### Golden Spike Mills (540 tonnes/month, 60%)

**Reasons:**
- Offers the lowest delivered price for bulk tankers (21,300 EGP/t) and 25 kg bags (21,800 EGP/t) [golden-spike_price-list_2026-10.md].
- Favorable 45-day payment terms [golden-spike_price-list_2026-10.md].
- Strong audit score (86/100) and valid FSSC 22000 and NFSA registration [golden-spike_audit-note_2026-09.md] [golden-spike_certificates_2026-07.md].

**Risks to Track:**
- Halal certificate expires on 2027-01-31, which is within 90 days of the as-of date [golden-spike_certificates_2026-07.md].
- Line 3 is stopped until March 2027, reducing capacity to 450 tonnes/day [golden-spike_audit-note_2026-09.md].
- Minor pest control audit finding required corrective action by 31 October 2026 [golden-spike_audit-note_2026-09.md].

### Rahma Grain Mills (360 tonnes/month, 40%)

**Reasons:**
- Reliable delivery of 25 kg bags (22,750 EGP/t delivered) starting November 2026 [rahma_price-list_2026-10.md].
- Valid ISO 22000, Halal, and NFSA registrations [rahma_certificates_2026-02.md].
- Compliant specification and 30-day payment terms [rahma_profile_2025-11.md] [rahma_price-list_2026-10.md].

**Risks to Track:**
- ISO 22000 certificate expires on 2027-02-14, which falls within the 90-day risk window [rahma_certificates_2026-02.md].
- New 25 kg bagging line started 1 November 2026 requires continuous QA monitoring [rahma_price-list_2026-10.md].

## Certificate Expiry and Compliance Alerts

- **EXPIRING WITHIN 90 DAYS:** Golden Spike Mills - Halal expires on `2027-01-31` (77 days from 2026-11-15) [golden-spike_certificates_2026-07.md]
- **MISSING / UNVERIFIED:** Kheir Agro Trading - ISO 22000 (Not provided) [kheir-agro_audit-note_2026-08.md]
- **MISSING / UNVERIFIED:** Kheir Agro Trading - Halal (Not provided) [kheir-agro_audit-note_2026-08.md]
- **MISSING / UNVERIFIED:** Kheir Agro Trading - NFSA (Not provided) [kheir-agro_audit-note_2026-08.md]
- **EXPIRED:** Nour El-Sabah Milling - FSSC 22000 expired on `2026-03-31` [nour-el-sabah_certificates_2023-04.md]
- **EXPIRING WITHIN 90 DAYS:** Nour El-Sabah Milling - Halal expires on `2026-12-31` (46 days from 2026-11-15) [nour-el-sabah_certificates_2023-04.md]
- **MISSING / UNVERIFIED:** Sinai Crest Flour Co. - ISO 22000 (Not provided) [sinai-crest_audit-note_2026-10.md]
- **MISSING / UNVERIFIED:** Sinai Crest Flour Co. - Halal (Not provided) [sinai-crest_audit-note_2026-10.md]
- **MISSING / UNVERIFIED:** Sinai Crest Flour Co. - NFSA (Not provided) [sinai-crest_audit-note_2026-10.md]

## Document Conflicts and Out-of-Date Claims Found

| Supplier | Topic | Older / Contradicted Source | Older / Contradicted Value | Authoritative Source | Authoritative Value | Resolution |
|---|---|---|---|---|---|---|
| Rahma Grain Mills | Price list and packing | [rahma_price-list_2025-01.md] | 18,900 EGP per tonne ex-works Tanta in 50 kg bags only (Q1 2025) | [rahma_price-list_2026-10.md] | 22,750 EGP per tonne delivered in 25 kg bags (Q4 2026) | Prefer the newer Q4 2026 price list and note the introduction of the 25 kg bagging line. |
| Golden Spike Mills | Mill capacity | [golden-spike_profile_2024-05.md] | 600 tonnes of wheat per day across 3 lines | [golden-spike_audit-note_2026-09.md] | 450 tonnes per day current capacity due to line 3 stoppage | Prefer Qamh audit notes over older supplier profile claims. |
| Sinai Crest Flour Co. | Lead time | [sinai-crest_profile_2026-03.md] | 5 days delivery lead time | [sinai-crest_audit-note_2026-10.md] | 9 days average lead time with delays over 10 days | Prefer Qamh Q3 delivery performance review over supplier profile claims. |
| Nour El-Sabah Milling | FSSC 22000 certificate status | [nour-el-sabah_profile_2026-01.md] | Claimed FSSC 22000 certified | [nour-el-sabah_audit-note_2026-11.md] | Certificate expired on 31 March 2026; re-certification audit passed 20 October 2026 | Trust Qamh audit note showing certificate expiration and pending certificate copy. |
| Kheir Agro Trading | Mill facility and ISO status | [kheir-agro_profile_2026-02.md] | Modern flour mill in Qalyub with ISO 22000 | [kheir-agro_audit-note_2026-08.md] | No milling equipment found, re-bagging Rahma flour, invalid ISO 22000 certificate | Prefer unannounced audit findings over supplier profile claims, resulting in supplier block. |

## Open Questions

- Has Golden Spike Mills closed its minor pest control audit finding from August 2026 [golden-spike_audit-note_2026-09.md]?
- Has Nour El-Sabah Milling received its new FSSC 22000 certificate following the 20 October 2026 re-certification audit [nour-el-sabah_audit-note_2026-11.md]?
- Can Sinai Crest Flour Co. provide physical copies of its ISO 22000 and Halal certificates [sinai-crest_audit-note_2026-10.md]?

------------------------------------------------------------
Thread ID             : flour-jan27
Research loops used   : 4 / 4
Saved findings count  : 74
Model calls this run  : 9 / 15
```

---

## Run 2: Follow-up Question in Same Thread (`flour-jan27`)

Command:

```powershell
$env:PYTHONPATH="src"
.venv\Scripts\python.exe -m research_agent --material wheat_flour --thread flour-jan27 --followup "Which shortlisted supplier has the longest payment terms?"
```

Console output:

```text
=== Qamh Supplier Research Agent (follow-up) ===
Thread ID   : flour-jan27
Material    : wheat_flour
Model       : gemini-3.5-flash-lite
Follow-up   : Which shortlisted supplier has the longest payment terms?
------------------------------------------------------------

Answer (from saved thread findings):

Among the shortlisted suppliers (Golden Spike Mills and Rahma Grain Mills), Golden Spike Mills has the longest payment terms at 45 days from the invoice date [golden-spike_price-list_2026-10.md], while Rahma Grain Mills offers payment terms of 30 days from the invoice date [rahma_price-list_2026-10.md].

Saved findings reused : 74
Model calls this run  : 1 / 15
```

---

## Run 3: Isolated BOPP Film Thread (`bopp-jan27`)

Command:

```powershell
$env:PYTHONPATH="src"
.venv\Scripts\python.exe -m research_agent --material bopp_film --thread bopp-jan27
```

Console output:

```text
=== Qamh Supplier Research Agent (full research) ===
Thread ID   : bopp-jan27
Material    : bopp_film
Model       : gemini-3.5-flash-lite
------------------------------------------------------------
[rate-limit] Waiting 15s before retrying once...
[rate-limit] Waiting 15s before retrying once...

# Supplier Comparison Report: Printed BOPP Film, 20 Micron

- **Material:** `bopp_film`
- **As-of Date:** `2026-11-15`
- **Rule Applied:** Newer documents override older ones; Qamh Foods audit and call notes override supplier claims; certificates expire-checked against as-of date with 90-day risk warnings.

## Executive Summary

PolyNile Packaging is the recommended sole supplier for printed 20 micron BOPP film at 6 tonnes per month, fulfilling all requirements with a valid food-contact declaration dated 15 February 2026 [polynile_profile_2026-04.md] and a delivered price of 121,500 EGP per tonne [polynile_price-list_2026-10.md]. Sadat Flex Films is disqualified because its food-contact declaration of compliance is dated 10 June 2023, violating the 2-year freshness requirement as of 2026-11-15 [sadat-flex_compliance_2023-06.md].

## Supplier Comparison Table

| Supplier | Vendor ID | Delivered Price (EGP/tonne) | Capacity | Certificates & Expiry | Specification vs Limits | Lead Time | Payment Terms | Status |
|---|---|---|---|---|---|---|---|---|
| PolyNile Packaging | V-1007 | 121,500 EGP per tonne [polynile_price-list_2026-10.md] | 25 tonnes per month [polynile_profile_2026-04.md] | Food-Contact DoC: Valid until 2028-02-15 [polynile_profile_2026-04.md] | Printed 20 micron BOPP film suitable for biscuit wrappers [polynile_profile_2026-04.md] [polynile_price-list_2026-10.md]. | 3 days for repeat designs and 10 days for new designs [polynile_profile_2026-04.md] | 45 days [polynile_profile_2026-04.md] | Shortlisted [polynile_price-list_2026-10.md] [polynile_profile_2026-04.md] |
| Sadat Flex Films | V-1008 | 116,000 EGP per tonne [sadat-flex_profile_2025-08.md] | 60 tonnes per month [sadat-flex_profile_2025-08.md] | Food-Contact DoC: EXPIRED (2025-06-10) [sadat-flex_compliance_2023-06.md] | Suitable for dry food contact such as biscuits and snacks [sadat-flex_compliance_2023-06.md]. | 10 days [sadat-flex_profile_2025-08.md] | 30 days [sadat-flex_profile_2025-08.md] | Not shortlisted [sadat-flex_compliance_2023-06.md] |

## Recommended Shortlist and Volume Split

| Supplier | Allocated Volume (tonnes/month) | Share (%) |
|---|---|---|
| PolyNile Packaging | 6 | 100% |
| **Total** | **6** | **100%** |

### PolyNile Packaging (6 tonnes/month, 100%)

**Reasons:**
- Meets all food-contact compliance rules with a declaration dated 15 February 2026, which is within the 2-year window as of 2026-11-15 [polynile_profile_2026-04.md].
- Lead time is 3 days for repeat designs and 10 days for new designs, meeting the requirement of 10 days or less [polynile_profile_2026-04.md].
- Delivered location is in 10th of Ramadan City, only 6 km from the Qamh Foods factory [polynile_profile_2026-04.md].

**Risks to Track:**
- Cylinder setup fee of 9,500 EGP per colour applies once for new prints [polynile_price-list_2026-10.md].

## Certificate Expiry and Compliance Alerts

- **EXPIRED:** Sadat Flex Films - Food-Contact DoC expired on `2025-06-10` [sadat-flex_compliance_2023-06.md]

## Document Conflicts and Out-of-Date Claims Found

| Supplier | Topic | Older / Contradicted Source | Older / Contradicted Value | Authoritative Source | Authoritative Value | Resolution |
|---|---|---|---|---|---|---|
| Sadat Flex Films | Food-Contact DoC Date | [sadat-flex_profile_2025-08.md] | Available on request | [sadat-flex_compliance_2023-06.md] | 10 June 2023 | Prefer specific compliance documentation date over general profile statements. |

## Open Questions

- What is the current updated price list for Sadat Flex Films for Q4 2026 [sadat-flex_profile_2025-08.md]?

------------------------------------------------------------
Thread ID             : bopp-jan27
Research loops used   : 3 / 4
Saved findings count  : 24
Model calls this run  : 10 / 15
```
