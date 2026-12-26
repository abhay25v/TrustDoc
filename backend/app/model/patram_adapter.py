from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from app.config import (
    HF_TOKEN,
    PATRAM_API_KEY,
    PATRAM_ENDPOINT_URL,
    PATRAM_MODE,
    PATRAM_MODEL_ID,
)
from app.ingestion.processor import IngestedDocument
from app.model.demo_extractor import (
    STANDARD_FIELDS,
    RawExtractionResult,
    RawFieldProposal,
    run_demo_extraction,
)
from app.schemas import InferenceMode, InferenceStatus, LineItem

EXTRACTION_SYSTEM_PROMPT = (
    "You are BharatGen Patram 1.5 performing structured document extraction. "
    "Return ONLY valid JSON with keys: document_type (string), fields (object mapping "
    "applicant_name, account_number, document_id, ifsc_code, issue_date, transaction_amount, "
    "total_amount, address to string or null), line_items (list of {description, amount}), "
    "and tax_or_fees (number or null). Do not invent values not present in the document."
)


def _check_gpu_available() -> bool:
    try:
        import torch  # type: ignore

        return bool(torch.cuda.is_available())
    except Exception:
        return False


def _encode_image_b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("utf-8")


def _parse_json_response(text: str) -> Dict[str, Any]:
    cleaned = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fenced:
        cleaned = fenced.group(1)
    else:
        brace = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if brace:
            cleaned = brace.group(0)
    return json.loads(cleaned)


class PatramAdapter:
    """Dedicated adapter for BharatGen Patram 1.5 (bharatgenai/Patram1.5-7B).

    Supports:
    - patram_vllm: OpenAI-compatible vLLM server serving Patram 1.5
    - patram_transformers: Local HuggingFace transformers AutoModelForImageTextToText
    - demo_mode: Explicitly labelled deterministic fallback when live inference is unavailable
    """

    def __init__(self) -> None:
        self.configured_mode = PATRAM_MODE
        self.model_id = PATRAM_MODEL_ID
        self.endpoint_url = PATRAM_ENDPOINT_URL
        self.api_key = PATRAM_API_KEY
        self.hf_token = HF_TOKEN
        self._transformers_model = None
        self._transformers_processor = None

    def resolve_mode(self) -> InferenceMode:
        if self.configured_mode == "demo":
            return "demo_mode"
        if self.configured_mode == "vllm" and self.endpoint_url:
            return "patram_vllm"
        if self.configured_mode == "transformers" and self.hf_token:
            return "patram_transformers"
        # Auto resolution
        if self.endpoint_url:
            return "patram_vllm"
        if self.hf_token and _check_gpu_available():
            try:
                import transformers  # type: ignore  # noqa: F401

                return "patram_transformers"
            except Exception:
                pass
        return "demo_mode"

    def get_status(self) -> InferenceStatus:
        active = self.resolve_mode()
        gpu = _check_gpu_available()
        if active == "patram_vllm":
            notice = f"Connected to Patram 1.5 vLLM endpoint ({self.endpoint_url})."
        elif active == "patram_transformers":
            notice = f"Local HuggingFace transformers mode configured for {self.model_id}."
        else:
            notice = (
                "Live Patram 1.5 inference is not configured (no PATRAM_ENDPOINT_URL and no "
                "local GPU + HF_TOKEN detected). Running in explicitly labelled Demo Mode."
            )
        return InferenceStatus(
            configured_mode=self.configured_mode,
            active_mode=active,
            demo_mode=(active == "demo_mode"),
            model_id=self.model_id,
            endpoint_configured=bool(self.endpoint_url),
            hf_token_configured=bool(self.hf_token),
            gpu_available=gpu,
            notice=notice,
        )

    def extract(
        self,
        doc: IngestedDocument,
        scenario_hint: Optional[str] = None,
    ) -> RawExtractionResult:
        active = self.resolve_mode()
        if active == "patram_vllm":
            try:
                return self._extract_via_vllm(doc)
            except Exception as exc:
                fallback = run_demo_extraction(doc, self.model_id, scenario_hint=scenario_hint)
                fallback.inference_notice = (
                    f"Patram 1.5 vLLM endpoint unreachable ({exc.__class__.__name__}); "
                    "fell back to explicitly labelled Demo Mode."
                )
                return fallback

        if active == "patram_transformers":
            try:
                return self._extract_via_transformers(doc)
            except Exception as exc:
                fallback = run_demo_extraction(doc, self.model_id, scenario_hint=scenario_hint)
                fallback.inference_notice = (
                    f"Local Patram 1.5 transformers inference unavailable ({exc.__class__.__name__}); "
                    "fell back to explicitly labelled Demo Mode."
                )
                return fallback

        return run_demo_extraction(doc, self.model_id, scenario_hint=scenario_hint)

    def _build_result_from_payload(
        self,
        payload: Dict[str, Any],
        mode: InferenceMode,
        notice: str,
    ) -> RawExtractionResult:
        raw_fields = payload.get("fields", {}) or {}
        proposals: List[RawFieldProposal] = []
        for field_name, field_label, is_required in STANDARD_FIELDS:
            val = raw_fields.get(field_name)
            str_val = str(val).strip() if val is not None and str(val).strip() else None
            if str_val is None and not is_required:
                continue
            proposals.append(
                RawFieldProposal(
                    field_name=field_name,
                    field_label=field_label,
                    raw_value=str_val,
                    is_required=is_required,
                    confidence=None,
                )
            )
        line_items: List[LineItem] = []
        for item in payload.get("line_items", []) or []:
            try:
                line_items.append(
                    LineItem(
                        description=str(item["description"]),
                        amount=float(item["amount"]),
                        page=1,
                    )
                )
            except Exception:
                continue

        tax = payload.get("tax_or_fees")
        tax_val = float(tax) if tax is not None else None
        return RawExtractionResult(
            document_type=str(payload.get("document_type", "Financial / Administrative Document")),
            fields=proposals,
            line_items=line_items,
            tax_or_fees=tax_val,
            inference_mode=mode,
            demo_mode=False,
            model_id=self.model_id,
            inference_notice=notice,
        )

    def _extract_via_vllm(self, doc: IngestedDocument) -> RawExtractionResult:
        content: List[Dict[str, Any]] = [{"type": "text", "text": EXTRACTION_SYSTEM_PROMPT}]
        for page in doc.pages[:3]:
            b64 = _encode_image_b64(page.image_path)
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{b64}"},
                }
            )

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        body = {
            "model": self.model_id,
            "messages": [{"role": "user", "content": content}],
            "temperature": 0.0,
            "max_tokens": 1024,
        }
        with httpx.Client(timeout=45.0) as client:
            resp = client.post(self.endpoint_url, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()

        raw_text = data["choices"][0]["message"]["content"]
        payload = _parse_json_response(raw_text)
        return self._build_result_from_payload(
            payload,
            mode="patram_vllm",
            notice=f"Extracted live via BharatGen Patram 1.5 ({self.model_id}) vLLM endpoint.",
        )

    def _extract_via_transformers(self, doc: IngestedDocument) -> RawExtractionResult:
        import torch  # type: ignore
        from PIL import Image
        from transformers import AutoModelForImageTextToText, AutoProcessor  # type: ignore

        if self._transformers_model is None or self._transformers_processor is None:
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
            self._transformers_processor = AutoProcessor.from_pretrained(
                self.model_id, trust_remote_code=True, token=self.hf_token
            )
            self._transformers_model = AutoModelForImageTextToText.from_pretrained(
                self.model_id,
                trust_remote_code=True,
                torch_dtype=torch.bfloat16 if device.startswith("cuda") else torch.float32,
                device_map=device,
                token=self.hf_token,
            ).eval()

        first_image = Image.open(doc.pages[0].image_path).convert("RGB")
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image"},
                    {"type": "text", "text": EXTRACTION_SYSTEM_PROMPT},
                ],
            }
        ]
        prompt = self._transformers_processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        device = next(self._transformers_model.parameters()).device
        inputs = self._transformers_processor(
            text=[prompt], images=[first_image], return_tensors="pt"
        ).to(device)
        with torch.no_grad():
            output_ids = self._transformers_model.generate(
                **inputs, max_new_tokens=768, do_sample=False
            )
        decoded = self._transformers_processor.batch_decode(
            output_ids[:, inputs["input_ids"].shape[1] :], skip_special_tokens=True
        )[0]
        payload = _parse_json_response(decoded)
        return self._build_result_from_payload(
            payload,
            mode="patram_transformers",
            notice=f"Extracted live via local BharatGen Patram 1.5 ({self.model_id}).",
        )


patram_adapter = PatramAdapter()
