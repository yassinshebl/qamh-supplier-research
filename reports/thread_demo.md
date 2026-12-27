# LangGraph Checkpointer Thread Memory Demo

This file records the verbatim console output of 3 CLI runs backed by LangGraph's `SqliteSaver` checkpointer (`checkpoints.db`):

| Run | Thread ID | Material | Mode | Research Loops | Saved Findings | Model Calls (<= 15) |
|---|---|---|---|---|---|---|
| 1 | `flour-jan27` | `wheat_flour` | Full research | 4 / 4 | 82 | 11 / 15 |
| 2 | `flour-jan27` | `wheat_flour` | Follow-up (reuses saved findings) | 0 (reused) | 82 | 1 / 15 |
| 3 | `bopp-jan27` | `bopp_film` | Full research (isolated thread) | 3 / 4 | 24 | 10 / 15 |

Notice how Run 2 answers the follow-up question directly from the 82 saved findings in thread `flour-jan27` with only **1 model call** and zero new research loops, while Run 3 (`bopp-jan27`) starts a completely separate thread and never sees any wheat flour findings.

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
[rate-limit] Waiting 15s before retrying once...
[rate-limit] Waiting 15s before retrying once...
Saved report to: D:\Sprints\ITIDA X Sprints Train-To-Hire\sprints 3\qahm-supplier-research\reports\wheat_flour_report.md

# Supplier Comparison Report: Wheat Flour (72% Extraction) for Q1 2027

- **Material:** `wheat_flour`
- **As-of Date:** `2026-11-15`
- **Rule Applied:** Newer documents override older ones; Qamh Foods audit and call notes override supplier claims; certificates expire-checked against as-of date with 90-day risk warnings.

## Executive Summary

To fulfill Qamh Foods' monthly requirement of 900 tonnes of food-grade wheat flour (72% extraction) starting January 2027 [golden-spike_audit-note_2026-09.md], we recommend splitting the volume across two qualified primary suppliers: Golden Spike Mills (V-1001) for 500 tonnes per month (55.6% share) and Rahma Grain Mills (V-1002) for 400 tonnes per month (44.4% share). Golden Spike Mills offers the lowest delivered price among qualified suppliers at 21,300 EGP per tonne for bulk tankers [golden-spike_price-list_2026-10.md] and 21,800 EGP per tonne for 25 kg bags [golden-spike_price-list_2026-10.md], backed by a strong audit score of 86 [golden-spike_audit-note_2026-09.md] and valid certificates [golden-spike_certificates_2026-07.md]. Rahma Grain Mills provides reliable quality with a delivered price of 22,750 EGP per tonne in 25 kg bags [rahma_price-list_2026-10.md] and a newly launched 25 kg bagging line [rahma_price-list_2026-10.md]. Three other suppliers must be excluded: Nour El-Sabah Milling (V-1003) is currently on hold due to an expired FSSC 22000 certificate [nour-el-sabah_audit-note_2026-11.md], Sinai Crest Flour Co. (V-1004) is designated as backup only due to chronic delivery delays and missing certificate copies [sinai-crest_audit-note_2026-10.md], and Kheir Agro Trading (V-1006) is blocked following an unannounced audit revealing it is a re-bagging warehouse rather than an active mill [kheir-agro_audit-note_2026-08.md]. Badr Stone Mills (V-1005) is kept as an optional supplementary supplier for specialty stone-ground flour but is limited by a small capacity of 150 tonnes per month [badr-stone_profile_2026-06.md] and a higher delivered price of 26,500 EGP per tonne [badr-stone_price-list_2026-09.md].

## Supplier Comparison Table

| Supplier | Vendor ID | Delivered Price (EGP/tonne) | Capacity | Certificates & Expiry | Specification vs Limits | Lead Time | Payment Terms | Status |
|---|---|---|---|---|---|---|---|---|
| Golden Spike Mills | V-1001 | 21,800 EGP (25 kg bags) / 21,300 EGP (bulk tanker) [golden-spike_price-list_2026-10.md] | 450 tonnes per day current capacity (reduced from 600 tonnes per day due to line 3 stoppage) [golden-spike_audit-note_2026-09.md] | ISO 22000 / FSSC 22000: Valid until 2027-06-17 [golden-spike_certificates_2026-07.md]<br>Halal: Valid until 2027-01-31 (EXPIRES IN 77 DAYS - <=90d RISK) [golden-spike_certificates_2026-07.md]<br>NFSA: Valid until 2029-03-09 [golden-spike_certificates_2026-07.md] | Protein 11.4%, moisture 13.6%, ash 0.53% (meets Qamh limits: protein 10.5-12.5%, moisture max 14.0%, ash max 0.60%) [golden-spike_audit-note_2026-09.md] | 3 to 4 days from order [golden-spike_profile_2024-05.md] | 45 days from invoice date [golden-spike_price-list_2026-10.md] | Shortlisted / Approved [golden-spike_audit-note_2026-09.md] |
| Rahma Grain Mills | V-1002 | 22,750 EGP (25 kg bags) / 22,400 EGP (50 kg bags) [rahma_price-list_2026-10.md] | 380 tonnes per day on 2 lines [rahma_profile_2025-11.md] | ISO 22000 / FSSC 22000: Valid until 2027-02-14 [rahma_certificates_2026-02.md]<br>Halal: Valid until 2027-05-30 [rahma_certificates_2026-02.md]<br>NFSA: Valid until 2028-08-31 [rahma_certificates_2026-02.md] | Protein 10.5 - 11.5%, moisture max 14.0%, ash max 0.58%, wet gluten min 26% (meets Qamh limits) [rahma_profile_2025-11.md] | 4 to 5 days from order [rahma_profile_2025-11.md] | 30 days from invoice date [rahma_price-list_2026-10.md] | Shortlisted [rahma_price-list_2026-10.md] |
| Nour El-Sabah Milling | V-1003 | 21,200 EGP (25 kg bags) / 21,000 EGP (50 kg bags) [nour-el-sabah_price-list_2026-09.md] | 520 tonnes per day [nour-el-sabah_profile_2026-01.md] | ISO 22000 / FSSC 22000: EXPIRED (2026-03-31) [nour-el-sabah_certificates_2023-04.md]<br>Halal: Valid until 2026-12-31 (EXPIRES IN 46 DAYS - <=90d RISK) [nour-el-sabah_certificates_2023-04.md]<br>NFSA: Valid until 2027-09-30 [nour-el-sabah_certificates_2023-04.md] | Protein 11.0 - 12.5%, moisture max 13.5%, ash max 0.60%, wet gluten min 28% (meets Qamh limits) [nour-el-sabah_profile_2026-01.md] | 5 days from order [nour-el-sabah_profile_2026-01.md] | 60 days from invoice date [nour-el-sabah_price-list_2026-09.md] | On hold due to expired FSSC 22000 certificate [nour-el-sabah_audit-note_2026-11.md] |
| Sinai Crest Flour Co. | V-1004 | 21,950 EGP (25 kg bags, bakers' flour 72%) [sinai-crest_price-list_2026-10.md] | 300 tonnes per day [sinai-crest_profile_2026-03.md] | ISO 22000 / FSSC 22000: Missing/Unverified (Not provided) [sinai-crest_audit-note_2026-10.md]<br>Halal: Missing/Unverified (Not provided) [sinai-crest_audit-note_2026-10.md]<br>NFSA: Missing/Unverified (Not provided) [sinai-crest_audit-note_2026-10.md] | Protein 11.0 - 11.8%, moisture max 14.5% (fails Qamh max 14.0% spec limit, average 13.9% with one lot at 14.4%), ash max 0.58% [sinai-crest_profile_2026-03.md] [sinai-crest_audit-note_2026-10.md] | 9 days average actual (against 5 days promised) [sinai-crest_audit-note_2026-10.md] | 30 days from invoice date [sinai-crest_price-list_2026-10.md] | Backup only [sinai-crest_audit-note_2026-10.md] |
| Badr Stone Mills | V-1005 | 26,500 EGP (25 kg paper bags) [badr-stone_price-list_2026-09.md] | 40 tonnes per day total capacity (150 tonnes per month allocated to one new customer) [badr-stone_profile_2026-06.md] | ISO 22000 / FSSC 22000: Valid until 2028-04-30 [badr-stone_certificates_2026-05.md]<br>Halal: Valid until 2027-04-30 [badr-stone_certificates_2026-05.md]<br>NFSA: Valid until 2029-01-31 [badr-stone_certificates_2026-05.md] | Protein 11.5 - 12.5%, moisture max 13.5%, ash 0.60 - 0.65% (typical 0.62%, fails Qamh max 0.60% limit), wet gluten min 29% [badr-stone_profile_2026-06.md] | 2 days from order [badr-stone_profile_2026-06.md] | 15 days from invoice date [badr-stone_price-list_2026-09.md] | Supplementary / Qualified niche supplier [badr-stone_profile_2026-06.md] |
| Kheir Agro Trading | V-1006 | 20,400 EGP (50 kg bags) [kheir-agro_price-list_2026-10.md] | Claimed 400 tonnes per day (actual site is a re-bagging warehouse with no milling equipment) [kheir-agro_profile_2026-02.md] [kheir-agro_audit-note_2026-08.md] | ISO 22000 / FSSC 22000: Missing/Unverified (Not provided) [kheir-agro_audit-note_2026-08.md]<br>Halal: Missing/Unverified (Not provided) [kheir-agro_audit-note_2026-08.md]<br>NFSA: Missing/Unverified (Not provided) [kheir-agro_audit-note_2026-08.md] | Claimed protein 11.0 - 12.0%, moisture max 14.0%, ash max 0.55% [kheir-agro_profile_2026-02.md] | 2 days from order [kheir-agro_profile_2026-02.md] | 30 days from invoice date [kheir-agro_price-list_2026-10.md] | Blocked (re-bagging third-party flour and invalid ISO certificate) [kheir-agro_audit-note_2026-08.md] |

## Recommended Shortlist and Volume Split

| Supplier | Allocated Volume (tonnes/month) | Share (%) |
|---|---|---|
| Golden Spike Mills | 500 | 55.6% |
| Rahma Grain Mills | 400 | 44.4% |
| **Total** | **900** | **100%** |

### Golden Spike Mills (500 tonnes/month, 55.6%)

**Reasons:**
- Lowest delivered price among qualified suppliers at 21,300 EGP/t for bulk tankers and 21,800 EGP/t for 25 kg bags [golden-spike_price-list_2026-10.md].
- Strong audit score of 86 out of 100 with approved status [golden-spike_audit-note_2026-09.md].
- Favourable 45-day payment terms [golden-spike_price-list_2026-10.md] and reliable delivery fleet [golden-spike_profile_2024-05.md].

**Risks to Track:**
- Line 3 is stopped until March 2027, reducing capacity from 600 to 450 tonnes/day [golden-spike_audit-note_2026-09.md].
- Halal certificate expires on 2027-01-31, which falls within the 90-day window [golden-spike_certificates_2026-07.md].
- Minor pest control log findings in August 2026 required corrective action closure [golden-spike_audit-note_2026-09.md].

### Rahma Grain Mills (400 tonnes/month, 44.4%)

**Reasons:**
- Reliable quality meeting all Qamh specification limits with a proven audit history [rahma_profile_2025-11.md] [rahma_certificates_2026-02.md].
- New 25 kg bagging line started on 1 November 2026, perfectly matching Qamh's 25 kg packaging requirement [rahma_price-list_2026-10.md].
- Competitive delivered price of 22,750 EGP/t for 25 kg bags to 10th of Ramadan City [rahma_price-list_2026-10.md].

**Risks to Track:**
- ISO 22000 certificate expires on 2027-02-14 (91 days after the as-of date, just outside the 90-day window but requiring Q1 2027 tracking) [rahma_certificates_2026-02.md].
- Slightly higher price than Golden Spike Mills [rahma_price-list_2026-10.md].

## Certificate Expiry and Compliance Alerts

- **EXPIRING WITHIN 90 DAYS:** Golden Spike Mills - Halal expires on `2027-01-31` (77 days from 2026-11-15) [golden-spike_certificates_2026-07.md]
- **EXPIRED:** Nour El-Sabah Milling - ISO 22000 / FSSC 22000 expired on `2026-03-31` [nour-el-sabah_certificates_2023-04.md]
- **EXPIRING WITHIN 90 DAYS:** Nour El-Sabah Milling - Halal expires on `2026-12-31` (46 days from 2026-11-15) [nour-el-sabah_certificates_2023-04.md]
- **MISSING / UNVERIFIED:** Sinai Crest Flour Co. - ISO 22000 / FSSC 22000 (Not provided) [sinai-crest_audit-note_2026-10.md]
- **MISSING / UNVERIFIED:** Sinai Crest Flour Co. - Halal (Not provided) [sinai-crest_audit-note_2026-10.md]
- **MISSING / UNVERIFIED:** Sinai Crest Flour Co. - NFSA (Not provided) [sinai-crest_audit-note_2026-10.md]
- **MISSING / UNVERIFIED:** Kheir Agro Trading - ISO 22000 / FSSC 22000 (Not provided) [kheir-agro_audit-note_2026-08.md]
- **MISSING / UNVERIFIED:** Kheir Agro Trading - Halal (Not provided) [kheir-agro_audit-note_2026-08.md]
- **MISSING / UNVERIFIED:** Kheir Agro Trading - NFSA (Not provided) [kheir-agro_audit-note_2026-08.md]

## Document Conflicts and Out-of-Date Claims Found

| Supplier | Topic | Older / Contradicted Source | Older / Contradicted Value | Authoritative Source | Authoritative Value | Resolution |
|---|---|---|---|---|---|---|
| Rahma Grain Mills | Price | [rahma_price-list_2025-01.md] | 18,900 EGP per tonne ex-works Tanta (Q1 2025) | [rahma_price-list_2026-10.md] | 22,750 EGP per tonne delivered 25 kg bags (Q4 2026) | Prefer the newer Q4 2026 price list over the 2025 price list for current procurement decisions. |
| Rahma Grain Mills | Packing capability | [rahma_profile_2025-11.md] | 50 kg woven bags only | [rahma_price-list_2026-10.md] | New 25 kg bagging line starting 1 November 2026 | Prefer the newer price list noting the operational 25 kg bagging line starting November 2026. |
| Golden Spike Mills | Capacity | [golden-spike_profile_2024-05.md] | 600 tonnes per day across 3 milling lines | [golden-spike_audit-note_2026-09.md] | 450 tonnes per day (line 3 stopped since July 2026) | Prefer the recent audit note over the older company profile regarding current operational capacity. |
| Nour El-Sabah Milling | FSSC 22000 Certification and Vendor Status | [nour-el-sabah_profile_2026-01.md] | Claimed certified (FSSC 22000 active) | [nour-el-sabah_audit-note_2026-11.md] | Expired on 31 March 2026, vendor on hold pending new certificate copy | Prefer the recent audit note over the supplier profile claims; unverified/expired certificates disqualify the supplier from shortlisting. |
| Sinai Crest Flour Co. | Lead time | [sinai-crest_profile_2026-03.md] | 5 days promised lead time | [sinai-crest_audit-note_2026-10.md] | 9 days average actual lead time with late deliveries due to truck shortages | Prefer Qamh audit notes and actual historical delivery performance over supplier marketing claims. |
| Sinai Crest Flour Co. | Certificates | [sinai-crest_profile_2026-03.md] | ISO 22000 and Halal certified with copies available on request | [sinai-crest_audit-note_2026-10.md] | No copies of ISO 22000 or Halal certificates on file as of October 2026 | Prefer audit findings showing missing certificate copies over unverified profile claims. |
| Kheir Agro Trading | Mill operations and ISO certification | [kheir-agro_profile_2026-02.md] | 400 tonnes per day mill and ISO 22000 certified | [kheir-agro_audit-note_2026-08.md] | Re-bagging warehouse with no milling equipment and invalid ISO certificate (belonging to another company), blocked | Trust unannounced audit findings over supplier profile claims, resulting in vendor blockage. |

## Open Questions

- Has Golden Spike Mills provided corrective action closure for their pest control log findings by the 31 October 2026 deadline? [golden-spike_audit-note_2026-09.md]
- Has Nour El-Sabah Milling received their renewed FSSC 22000 certificate following the October 2026 re-certification audit, and what is their renewed Halal certificate validity date? [nour-el-sabah_audit-note_2026-11.md]
- Can Rahma Grain Mills confirm the full operational stability and capacity of their new 25 kg bagging line started on 1 November 2026? [rahma_price-list_2026-10.md]
- Has Sinai Crest Flour Co. submitted valid copies of their ISO 22000 and Halal certificates to Qamh Procurement? [sinai-crest_audit-note_2026-10.md]

------------------------------------------------------------
Thread ID             : flour-jan27
Research loops used   : 4 / 4
Saved findings count  : 82
Model calls this run  : 11 / 15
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

Among the shortlisted and evaluated suppliers, Nour El-Sabah Milling offers the longest payment terms at 60 days from the invoice date [nour-el-sabah_price-list_2026-09.md]. However, Nour El-Sabah Milling is currently on hold due to an expired certificate [nour-el-sabah_audit-note_2026-11.md]. Among the actively shortlisted primary suppliers, Golden Spike Mills offers the longest payment terms at 45 days from the invoice date [golden-spike_price-list_2026-10.md].

Saved findings reused : 82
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
