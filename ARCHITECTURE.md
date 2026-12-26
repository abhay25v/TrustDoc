# TrustDoc AI — System Architecture

## 1. High-Level Pipeline

TrustDoc AI enforces a strict separation between **Document Understanding (Patram 1.5)** and **Verification & Abstention (Deterministic Engine)**:

```
Document Upload (PDF / JPG / PNG)
        │
        ▼
┌──────────────────────────────────────────┐
│ 1. Ingestion Layer (PyMuPDF + Pillow)    │
│  - Renders page PNGs (150 DPI)           │
│  - Extracts text spans + normalized bbox │
│  - Computes Laplacian sharpness/contrast │
└───────────────────┬──────────────────────┘
                    │ IngestedDocument
                    ▼
┌──────────────────────────────────────────┐
│ 2. Model Adapter (PatramAdapter)         │
│  - bharatgenai/Patram1.5-7B via vLLM     │
│  - OR local HuggingFace transformers     │
│  - OR explicitly labelled Demo Mode      │
└───────────────────┬──────────────────────┘
                    │ RawExtractionResult
                    ▼
┌──────────────────────────────────────────┐
│ 3. Independent Verification Engine       │
│  A. Evidence matching (span + bbox)      │
│  B. Completeness (missing required)      │
│  C. Consistency (cross-section conflict) │
│  D. Format validation (Date/IFSC/Acct)   │
│  E. Arithmetic (line items + tax = total)│
│  F. Readability (blur/contrast gate)     │
│  G. Risk & Abstention Decision Engine    │
└───────────────────┬──────────────────────┘
                    │ DocumentDetail (VERIFIED / NEEDS_REVIEW / REJECTED / ABSTAINED)
                    ▼
┌──────────────────────────────────────────┐
│ 4. Persistence & API (SQLite + FastAPI)  │
│  - Stores metadata + full JSON report    │
│  - Serves Next.js Dashboard & Evaluation │
└──────────────────────────────────────────┘
```

## 2. Module Boundaries

| Module | Path | Responsibility |
| --- | --- | --- |
| Ingestion | `backend/app/ingestion/processor.py` | PDF/image loading, page rendering, span bounding-box extraction, Laplacian sharpness & contrast readability scoring. |
| Model Adapter | `backend/app/model/patram_adapter.py` | Isolated BharatGen Patram 1.5 integration (`vllm`, `transformers`, or `demo_mode` fallback). |
| Demo Extractor | `backend/app/model/demo_extractor.py` | Deterministic text-based extraction for Demo Mode (no fabricated confidence scores). |
| Evidence Matcher | `backend/app/verification/evidence.py` | Exact, normalized, and fuzzy matching of extracted values against source spans; multi-section occurrence discovery. |
| Validators | `backend/app/verification/validators.py` | Deterministic Python rules for completeness, format validation (dates, Indian bank accounts, RBI IFSC, IDs, amounts), consistency, arithmetic recalculation, and readability. |
| Decision Engine | `backend/app/verification/engine.py` | Combines check outcomes into `VERIFIED`, `NEEDS_REVIEW`, `REJECTED`, or `ABSTAINED`, withholding `verified_value` whenever a field is rejected or abstained. |
| Evaluation Dataset | `backend/app/evaluation/dataset.py` | 52 synthetic Indian financial/administrative test cases with ground-truth labels strictly isolated from the verification engine. |
| Evaluation Runner | `backend/app/evaluation/runner.py` | Executes Baseline vs. Proposed comparison and computes exact reliability metrics with explicit denominators. |
| Sample Generator | `backend/app/samples/generator.py` | Programmatically generates 5 synthetic demo documents (4 PDFs + 1 blurred PNG) using PyMuPDF and Pillow. |
| API & Storage | `backend/app/api/routes.py`, `backend/app/database.py` | FastAPI endpoints, static page serving, SQLite persistence. |
| Frontend | `frontend/src/` | Next.js + TypeScript + Tailwind CSS light-theme dashboard, interactive document viewer with bounding-box overlays, and evaluation comparison views. |

## 3. Verification Decision Rules

Every field receives a deterministic status evaluated in strict priority order:

1. **Missing Required Field** → `ABSTAINED` (`verified_value = null`)
2. **Unreadable Source Page** (`readability_status == "UNREADABLE"`) → `ABSTAINED` (`verified_value = null`)
3. **Cross-Section Contradiction** (multiple sections disagree on the same field) → `ABSTAINED` (`verified_value = null`, both conflicting snippets attached)
4. **Arithmetic Discrepancy** (`|extracted_total - recalculated_total| > 0.01`) → `REJECTED` (`verified_value = null`)
5. **Definitive Format Failure** (invalid calendar date, invalid IFSC, invalid account number) → `REJECTED` (`verified_value = null`)
6. **No Supporting Evidence**:
   - Readable text layer exists → `REJECTED` (unsupported/hallucinated value)
   - No verifiable text layer → `ABSTAINED` (insufficient evidence)
7. **Partial / Fuzzy Evidence, Degraded Readability, or Non-Fatal Format Warning** → `NEEDS_REVIEW`
8. **All Checks Passed** → `VERIFIED`

## 4. Honest Limitations (Hackathon MVP Scope)

- **Live Patram 1.5 Inference**: `bharatgenai/Patram1.5-7B` is a 7.8B gated vision-language model requiring GPU memory and a HuggingFace access token. When unavailable locally, TrustDoc AI runs in explicitly labelled **Demo Mode**.
- **Scanned Image OCR**: Uploaded image-only files without a PDF text layer rely on visual readability gating and optional `pytesseract` if installed; without a live VLM or OCR engine, TrustDoc intentionally abstains rather than fabricating ungrounded fields.
- **Synthetic Benchmark**: The 52-case benchmark uses synthetic Indian financial/administrative documents so it is 100% reproducible, privacy-safe, and runnable offline without external datasets.
