# TrustDoc AI — Zero Silent Errors

**Track 3: Zero Silent Errors · BharatGen Patram 1.5 Hackathon**

TrustDoc AI is a document intelligence reliability and verification engine built around a single principle:

> **"An AI system should know when not to answer."**

Rather than blindly surfacing raw vision-language model extractions as facts, TrustDoc AI verifies every extracted field against the original document using independent, deterministic Python checks (evidence grounding, completeness, cross-section consistency, format validation, line-item arithmetic recalculation, and image readability) and explicitly abstains or rejects when evidence is missing, contradictory, unreadable, or invalid.

---

## Features

1. **Document Ingestion (`PyMuPDF` + `Pillow`)**: Accepts PDF, JPG, JPEG, and PNG documents, renders page previews, extracts text spans with normalized bounding boxes, and computes deterministic visual readability (Laplacian sharpness variance + contrast).
2. **Dedicated BharatGen Patram 1.5 Adapter**: Cleanly separated model adapter (`bharatgenai/Patram1.5-7B`) supporting:
   - OpenAI-compatible **vLLM** inference (`PATRAM_MODE=vllm`)
   - Local HuggingFace **transformers** inference (`PATRAM_MODE=transformers`)
   - Explicitly labelled **Demo Mode** (`PATRAM_MODE=demo` / `auto` fallback) when no GPU, `HF_TOKEN`, or inference endpoint is configured. Demo Mode never fabricates calibrated confidence scores or pretends simulated outputs came from live Patram inference.
3. **Independent Deterministic Verification Engine**:
   - **A. Evidence Verification**: Exact, normalized, and fuzzy span matching with page numbers and bounding-box overlays.
   - **B. Completeness Verification**: Flags missing or placeholder required fields.
   - **C. Consistency Verification**: Detects contradictory values across different sections/pages of the same document.
   - **D. Format Validation**: Validates calendar dates, Indian bank account numbers (9–18 digits), RBI IFSC codes (`[A-Z]{4}0[A-Z0-9]{6}`), document IDs, and currency amounts.
   - **E. Arithmetic Verification**: Recalculates line items + taxes/fees and compares against the extracted total.
   - **F. Readability Verification**: Flags degraded or unreadable low-quality scans.
   - **G. Abstention**: Withholds unreliable answers (`ABSTAINED` / `REJECTED`) instead of guessing.
4. **Reproducible 52-Case Reliability Evaluation Module**:
   - Compares **Baseline (Raw Patram Extraction)** vs. **Proposed (Patram + TrustDoc Verification)** across 7 categories with ground-truth labels strictly separated from the verification engine.
   - Computes Field Extraction Accuracy, Unsupported Answer Rate, Error Detection Rate, Correct Abstention Rate, False Rejection Rate, and Verification Coverage with exact numerators and denominators.
   - Exportable as JSON/CSV from the UI or reproduced via CLI (`backend/scripts/run_evaluation.py`).
5. **5 Ready-to-Run Sample Scenarios**:
   - Clean Financial Statement
   - Missing Required Field
   - Contradictory Sections
   - Incorrect Arithmetic Total
   - Blurred / Unreadable Scan

---

## Quickstart (Local Setup)

### Prerequisites
- Python 3.10+ (tested on Python 3.12)
- Node.js 18+ (tested on Node 22)

### 1. Environment Configuration (Optional)
Copy `.env.example` to `.env` if you want to customize settings or connect live Patram 1.5 inference:
```bash
cp .env.example .env
```
By default (`PATRAM_MODE=auto`), TrustDoc AI starts in explicitly labelled **Demo Mode** if no vLLM endpoint or local GPU + `HF_TOKEN` is detected.

### 2. Start the Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Backend API docs will be available at `http://127.0.0.1:8000/docs`.

### 3. Start the Frontend (Next.js)
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## Reproducing Evaluation Metrics (CLI)

Run the standalone evaluation script from the repository root:
```bash
python backend/scripts/run_evaluation.py
```
To save the full JSON report:
```bash
python backend/scripts/run_evaluation.py --output evaluation_report.json
```

## Running Automated Tests

```bash
cd backend
pytest -v
```

---

## Switching to Live BharatGen Patram 1.5 Inference

No changes to the verification engine or frontend are required. Set one of the following in `.env`:

**Option A: vLLM OpenAI-compatible server (`bharatgenai/Patram1.5-7B`)**
```env
PATRAM_MODE=vllm
PATRAM_ENDPOINT_URL=http://localhost:8000/v1/chat/completions
PATRAM_MODEL_ID=bharatgenai/Patram1.5-7B
```

**Option B: Local HuggingFace `transformers` (requires GPU + gated model access)**
```env
PATRAM_MODE=transformers
PATRAM_MODEL_ID=bharatgenai/Patram1.5-7B
HF_TOKEN=hf_your_token_here
```

---

## Project Structure

See [ARCHITECTURE.md](./ARCHITECTURE.md) for detailed module boundaries, data flow, and verification decision rules.
