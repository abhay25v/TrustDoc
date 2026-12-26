from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

VerificationStatus = Literal["VERIFIED", "NEEDS_REVIEW", "REJECTED", "ABSTAINED"]
DocumentStatus = Literal["VERIFIED", "NEEDS_REVIEW", "REJECTED", "ABSTAINED", "PROCESSING", "FAILED"]
InferenceMode = Literal["patram_vllm", "patram_transformers", "demo_mode"]
ReadabilityStatus = Literal["GOOD", "DEGRADED", "UNREADABLE"]


class BoundingBox(BaseModel):
    """Normalized bounding box coordinates in [0.0, 1.0] relative to page width/height."""
    x0: float = Field(..., ge=0.0, le=1.0)
    y0: float = Field(..., ge=0.0, le=1.0)
    x1: float = Field(..., ge=0.0, le=1.0)
    y1: float = Field(..., ge=0.0, le=1.0)


class EvidenceRef(BaseModel):
    page: int = Field(..., ge=1)
    snippet: str
    bbox: Optional[BoundingBox] = None
    match_type: Literal["exact", "normalized", "fuzzy", "conflict", "none"] = "none"
    match_score: float = Field(0.0, ge=0.0, le=1.0)


class CheckResult(BaseModel):
    check_name: str
    passed: bool
    severity: Literal["info", "warning", "error"] = "info"
    message: str


class ExtractedField(BaseModel):
    field_name: str
    field_label: str
    raw_value: Optional[str] = None
    verified_value: Optional[str] = None
    status: VerificationStatus
    reason: str
    evidence: Optional[EvidenceRef] = None
    secondary_evidence: List[EvidenceRef] = Field(default_factory=list)
    checks: List[CheckResult] = Field(default_factory=list)
    confidence: Optional[float] = None  # Only populated if calibrated; None in demo mode
    is_required: bool = True


class LineItem(BaseModel):
    description: str
    amount: float
    page: int = 1
    bbox: Optional[BoundingBox] = None


class ArithmeticSummary(BaseModel):
    applicable: bool = False
    line_item_count: int = 0
    calculated_subtotal: Optional[float] = None
    tax_or_fees: Optional[float] = None
    calculated_total: Optional[float] = None
    extracted_total: Optional[float] = None
    discrepancy: Optional[float] = None
    passed: Optional[bool] = None
    message: str = "Not applicable"


class PageArtifact(BaseModel):
    page_number: int
    width: int
    height: int
    image_url: str
    readability_score: float
    readability_status: ReadabilityStatus
    blur_metric: float
    contrast_metric: float
    text_length: int


class StatusCounts(BaseModel):
    total: int = 0
    verified: int = 0
    needs_review: int = 0
    rejected: int = 0
    abstained: int = 0


class DocumentSummary(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size: int
    processing_status: str
    overall_status: DocumentStatus
    document_type: str
    inference_mode: InferenceMode
    demo_mode: bool
    model_id: str
    created_at: str
    counts: StatusCounts
    issues_count: int
    sample_scenario: Optional[str] = None


class DocumentDetail(DocumentSummary):
    inference_notice: str
    pages: List[PageArtifact] = Field(default_factory=list)
    fields: List[ExtractedField] = Field(default_factory=list)
    line_items: List[LineItem] = Field(default_factory=list)
    arithmetic_summary: ArithmeticSummary = Field(default_factory=ArithmeticSummary)
    verification_summary: str = ""
    raw_text_preview: str = ""


class InferenceStatus(BaseModel):
    configured_mode: str
    active_mode: InferenceMode
    demo_mode: bool
    model_id: str
    endpoint_configured: bool
    hf_token_configured: bool
    gpu_available: bool
    notice: str


class DashboardOverview(BaseModel):
    documents_processed: int
    fields_verified: int
    issues_detected: int
    abstentions: int
    recent_documents: List[DocumentSummary]
    inference_status: InferenceStatus


class SampleScenarioInfo(BaseModel):
    id: str
    title: str
    subtitle: str
    filename: str
    expected_behavior: str
    category: str


class SystemMetrics(BaseModel):
    system_name: str
    field_extraction_accuracy: float
    field_extraction_accuracy_detail: str
    unsupported_answer_rate: float
    unsupported_answer_rate_detail: str
    error_detection_rate: float
    error_detection_rate_detail: str
    correct_abstention_rate: float
    correct_abstention_rate_detail: str
    false_rejection_rate: float
    false_rejection_rate_detail: str
    verification_coverage: float
    verification_coverage_detail: str


class EvaluationCaseResult(BaseModel):
    case_id: str
    category: str
    document_type: str
    field_name: str
    field_label: str
    ground_truth: Optional[str]
    is_answerable: bool
    raw_extracted_value: Optional[str]
    baseline_output: Optional[str]
    baseline_correct: bool
    baseline_unsupported: bool
    proposed_status: VerificationStatus
    proposed_output: Optional[str]
    proposed_correct: bool
    proposed_unsupported: bool
    error_detected: Optional[bool] = None
    abstention_correct: Optional[bool] = None
    false_rejection: Optional[bool] = None
    reason: str


class CategoryBreakdown(BaseModel):
    category: str
    label: str
    total_cases: int
    baseline_accuracy: float
    proposed_accuracy: float
    baseline_unsupported_rate: float
    proposed_unsupported_rate: float
    error_detection_rate: Optional[float] = None


class EvaluationReport(BaseModel):
    generated_at: str
    benchmark_name: str
    benchmark_size: int
    baseline: SystemMetrics
    proposed: SystemMetrics
    category_breakdown: List[CategoryBreakdown]
    methodology: Dict[str, Any]
    cases: List[EvaluationCaseResult]
