# Qamh Foods Supplier Research Agent

A LangGraph and Chroma RAG agent that compares Qamh Foods' suppliers across profiles, certificate summaries, price lists, and internal audit notes. Every factual claim cites its exact source markdown file, conflicts are resolved by document date and audit priority, and certificate expiry dates are checked against `2026-11-15`.

## Features

- **Chroma RAG ingestion (`src/research_agent/ingest.py`)**: Loads all 25 markdown files in `data/supplier_docs/`, splits by markdown headings first and then by character size (`chunk_size=600`, `chunk_overlap=100`), attaches 6 metadata fields (`source_file`, `supplier`, `vendor_id`, `material`, `document_type`, `document_date`), and uses stable chunk IDs so re-running ingestion creates zero duplicates.
- **Material-filtered retrieval (`src/research_agent/retriever.py`)**: Queries Chroma with `where={"material": material}` using Chroma's built-in local ONNX embeddings (`all-MiniLM-L6-v2`, zero API calls).
- **Bounded LangGraph workflow (`src/research_agent/graph.py`)**: Typed `ResearchState` with deduplicating reducers for `findings` and `open_questions`, 5 nodes (`plan`, `research`, `reflect`, `report`, `follow_up`), conditional edges, a hard cap of 4 research loops (moving unanswered sub-questions to `open_questions`), and `recursion_limit=20` as a second safety net. See [docs/graph.md](docs/graph.md).
- **Per-thread SQLite memory**: Uses LangGraph `SqliteSaver` (`checkpoints.db`) keyed by `thread_id` so follow-up questions reuse saved findings without repeating research, and different materials (`wheat_flour` vs `bopp_film`) stay isolated.
- **Structured comparison reports (`src/research_agent/report.py`)**: Generates validated Pydantic reports (`SupplierComparisonReport`), deterministically checks certificate expiries against `2026-11-15` (flagging certificates expiring within 90 days), and renders cited Markdown.
- **Free-tier Gemini API use**: Uses the Gemini API free tier (`gemini-3.5-flash-lite`, configurable via `GEMINI_MODEL` in `.env`), counts and prints model calls per run (capped at 15 calls), and retries once after a short wait on rate-limit errors.

## Project Structure

```text
qamh-supplier-research/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── data/
│   ├── supplier_docs/
│   └── research_request.md
├── src/research_agent/
│   ├── __init__.py
│   ├── __main__.py
│   ├── ingest.py
│   ├── retriever.py
│   ├── state.py
│   ├── graph.py
│   └── report.py
├── eval/
│   ├── eval_questions.csv
│   ├── run_retrieval_eval.py
│   ├── retrieval_results.csv
│   └── retrieval_eval.md
├── reports/
│   ├── wheat_flour_report.md
│   └── thread_demo.md
└── docs/
    └── graph.md
```

## Setup

Requires Python 3.11 or newer (tested on Python 3.12 with `uv`).

1. Create a virtual environment and install dependencies:

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```

Or with standard `pip`:

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Create `.env` from `.env.example` and add your Gemini API key (free tier):

```powershell
Copy-Item .env.example .env
```

Edit `.env`:

```env
GEMINI_API_KEY=your_real_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Never commit `.env` (it is listed in `.gitignore`).

## How to Run

### 1. Ingest the 25 supplier documents into Chroma

PowerShell:
```powershell
$env:PYTHONPATH="src"
.venv\Scripts\python.exe -m research_agent.ingest
```

Bash / macOS / Linux:
```bash
PYTHONPATH=src python -m research_agent.ingest
```

Running this command twice produces the same `74` chunks with no duplicates.

### 2. Run a retrieval query

PowerShell:
```powershell
$env:PYTHONPATH="src"
.venv\Scripts\python.exe -m research_agent.retriever --query "current price of 72% flour" --material wheat_flour --k 4
```

Sample output for `'current price of 72% flour'` (`material="wheat_flour"`, `k=4`):

```text
[1] source=sinai-crest_price-list_2026-10.md | date=2026-10-01 | supplier=Sinai Crest Flour Co. | distance=0.9481
Supplier: Sinai Crest Flour Co. (V-1004) | Material: wheat_flour | Type: price_list | Date: 2026-10-01 | Source: sinai-crest_price-list_2026-10.md
## Conditions
- Valid from 1 October 2026 to 31 December 2026.
- Minimum order 20 tonnes.
- Moisture max 14.0% is guaranteed for biscuit flour; bakers' flour is max 14.5%.
- Payment 30 days from invoice date.
- Prices exclude 14% VAT.
------------------------------------------------------------
[2] source=sinai-crest_price-list_2026-10.md | date=2026-10-01 | supplier=Sinai Crest Flour Co. | distance=0.9701
Supplier: Sinai Crest Flour Co. (V-1004) | Material: wheat_flour | Type: price_list | Date: 2026-10-01 | Source: sinai-crest_price-list_2026-10.md
# Sinai Crest Flour Co. - Price List Q4 2026
## Prices (EGP per tonne, delivered, 25 kg bags)
| Product | Price |
|---|---|
| Bakers' flour 72% extraction | 21,950 |
| Biscuit flour (low protein) | 21,400 |
------------------------------------------------------------
[3] source=sinai-crest_audit-note_2026-10.md | date=2026-10-12 | supplier=Sinai Crest Flour Co. | distance=1.0134
Supplier: Sinai Crest Flour Co. (V-1004) | Material: wheat_flour | Type: audit_note | Date: 2026-10-12 | Source: sinai-crest_audit-note_2026-10.md
## Quality on arrival
- Average moisture 13.9%. One lot arrived at 14.4% and was accepted with a deviation note.
------------------------------------------------------------
[4] source=golden-spike_price-list_2026-10.md | date=2026-10-01 | supplier=Golden Spike Mills | distance=1.0505
Supplier: Golden Spike Mills (V-1001) | Material: wheat_flour | Type: price_list | Date: 2026-10-01 | Source: golden-spike_price-list_2026-10.md
# Golden Spike Mills - Price List Q4 2026
## Prices (EGP per tonne, delivered to customer site in Greater Cairo, Sharqia and Qalyubia)
| Product | Packing | Price |
|---|---|---|
| Flour 72% extraction | 25 kg bags | 21,800 |
| Flour 72% extraction | bulk tanker | 21,300 |
| Flour 82% extraction | 50 kg bags | 19,900 |
------------------------------------------------------------
```

### 3. Run the 10-question retrieval evaluation

```powershell
.venv\Scripts\python.exe eval\run_retrieval_eval.py
```

**Evaluation totals (`k = 4`):**
- **Hits:** `10 / 10` (100%, target >= 8 / 10)
- **Mean recall:** `1.0000` (100.0%)
- **Chunking experiment (before vs after):** `chunk_size=250, overlap=30` produced 83 chunks (`10/10` hits, `1.0000` recall) vs final `chunk_size=600, overlap=100` with 74 chunks (`10/10` hits, `1.0000` recall), keeping section tables intact with fewer fragments.
- Full per-question results and analysis are in [eval/retrieval_results.csv](eval/retrieval_results.csv) and [eval/retrieval_eval.md](eval/retrieval_eval.md).

### 4. Run the supplier research agent

Full wheat flour comparison report (Run 1):
```powershell
$env:PYTHONPATH="src"
.venv\Scripts\python.exe -m research_agent --material wheat_flour --thread flour-jan27 --output reports\wheat_flour_report.md
```

Follow-up question in the same thread without repeating research (Run 2):
```powershell
$env:PYTHONPATH="src"
.venv\Scripts\python.exe -m research_agent --material wheat_flour --thread flour-jan27 --followup "Which shortlisted supplier has the longest payment terms?"
```

Separate BOPP film research thread (Run 3):
```powershell
$env:PYTHONPATH="src"
.venv\Scripts\python.exe -m research_agent --material bopp_film --thread bopp-jan27
```

Export the Mermaid graph diagram:
```powershell
$env:PYTHONPATH="src"
.venv\Scripts\python.exe -m research_agent --export-graph docs\graph.md
```

## Outputs

- [reports/wheat_flour_report.md](reports/wheat_flour_report.md): Final comparison report for all 6 wheat flour suppliers with citations, resolved conflicts, 90-day expiry warnings, shortlist, volume split, and open questions.
- [reports/thread_demo.md](reports/thread_demo.md): Console output of the 3 thread runs (`flour-jan27`, follow-up, and `bopp-jan27`) with thread IDs and model call counts.
- [docs/graph.md](docs/graph.md): Exported Mermaid diagram and node summary.

## Known Limits

- **Free-tier Gemini limits**: The free tier enforces per-minute and daily rate limits. The agent caps each run at 15 model calls and retries once after 15 seconds on rate-limit or temporary 503 errors, but heavy repeated runs can still hit daily quota limits.
- **Dense retrieval without a re-ranker**: As seen in evaluation question `Q10`, short supplier profile lines that repeat exact query phrasing can outrank a dedicated compliance document at rank #1, though `k = 4` still retrieves the compliance file.
- **Local markdown scope**: Only reads the structured markdown files in `data/supplier_docs/` (no PDF parsing, web search, multi-agent orchestration, or web UI).
- **LLM narrative nuance**: Certificate validity statuses in the table and expiry alerts are verified deterministically in Python against `2026-11-15`, while free-text narrative bullets (for example, noting Rahma's ISO 22000 expiry on `2027-02-14`, which is 91 days away) are generated by the model and should still be reviewed by a buyer before signing a contract.

## AI Assistant Disclosure

An AI coding assistant was used during this project to help design the LangGraph state and modular structure, draft Python implementation and test scripts, debug package compatibility (`tokenizers` version constraint for Chroma ONNX embeddings and current free-tier Gemini model selection), and review generated reports against the client's procurement rules. All commands, evaluations, tests, and live Gemini runs were executed and verified locally.
