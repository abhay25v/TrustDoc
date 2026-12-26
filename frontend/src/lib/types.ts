export type VerificationStatus =
  | "VERIFIED"
  | "NEEDS_REVIEW"
  | "REJECTED"
  | "ABSTAINED";

export type DocumentStatus =
  | "VERIFIED"
  | "NEEDS_REVIEW"
  | "REJECTED"
  | "ABSTAINED"
  | "PROCESSING"
  | "FAILED";

export type InferenceMode =
  | "patram_vllm"
  | "patram_transformers"
  | "demo_mode";

export type ReadabilityStatus = "GOOD" | "DEGRADED" | "UNREADABLE";

export interface BoundingBox {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

export interface EvidenceRef {
  page: number;
  snippet: string;
  bbox: BoundingBox | null;
  match_type: "exact" | "normalized" | "fuzzy" | "conflict" | "none";
  match_score: number;
}

export interface CheckResult {
  check_name: string;
  passed: boolean;
  severity: "info" | "warning" | "error";
  message: string;
}

export interface ExtractedField {
  field_name: string;
  field_label: string;
  raw_value: string | null;
  verified_value: string | null;
  status: VerificationStatus;
  reason: string;
  evidence: EvidenceRef | null;
  secondary_evidence: EvidenceRef[];
  checks: CheckResult[];
  confidence: number | null;
  is_required: boolean;
}

export interface LineItem {
  description: string;
  amount: number;
  page: number;
  bbox: BoundingBox | null;
}

export interface ArithmeticSummary {
  applicable: boolean;
  line_item_count: number;
  calculated_subtotal: number | null;
  tax_or_fees: number | null;
  calculated_total: number | null;
  extracted_total: number | null;
  discrepancy: number | null;
  passed: boolean | null;
  message: string;
}

export interface PageArtifact {
  page_number: number;
  width: number;
  height: number;
  image_url: string;
  readability_score: number;
  readability_status: ReadabilityStatus;
  blur_metric: number;
  contrast_metric: number;
  text_length: number;
}

export interface StatusCounts {
  total: number;
  verified: number;
  needs_review: number;
  rejected: number;
  abstained: number;
}

export interface DocumentSummary {
  id: string;
  filename: string;
  file_type: string;
  file_size: number;
  processing_status: string;
  overall_status: DocumentStatus;
  document_type: string;
  inference_mode: InferenceMode;
  demo_mode: boolean;
  model_id: string;
  created_at: string;
  counts: StatusCounts;
  issues_count: number;
  sample_scenario: string | null;
}

export interface DocumentDetail extends DocumentSummary {
  inference_notice: string;
  pages: PageArtifact[];
  fields: ExtractedField[];
  line_items: LineItem[];
  arithmetic_summary: ArithmeticSummary;
  verification_summary: string;
  raw_text_preview: string;
}

export interface InferenceStatus {
  configured_mode: string;
  active_mode: InferenceMode;
  demo_mode: boolean;
  model_id: string;
  endpoint_configured: boolean;
  hf_token_configured: boolean;
  gpu_available: boolean;
  notice: string;
}

export interface DashboardOverview {
  documents_processed: number;
  fields_verified: number;
  issues_detected: number;
  abstentions: number;
  recent_documents: DocumentSummary[];
  inference_status: InferenceStatus;
}

export interface SampleScenarioInfo {
  id: string;
  title: string;
  subtitle: string;
  filename: string;
  expected_behavior: string;
  category: string;
}

export interface SystemMetrics {
  system_name: string;
  field_extraction_accuracy: number;
  field_extraction_accuracy_detail: string;
  unsupported_answer_rate: number;
  unsupported_answer_rate_detail: string;
  error_detection_rate: number;
  error_detection_rate_detail: string;
  correct_abstention_rate: number;
  correct_abstention_rate_detail: string;
  false_rejection_rate: number;
  false_rejection_rate_detail: string;
  verification_coverage: number;
  verification_coverage_detail: string;
}

export interface EvaluationCaseResult {
  case_id: string;
  category: string;
  document_type: string;
  field_name: string;
  field_label: string;
  ground_truth: string | null;
  is_answerable: boolean;
  raw_extracted_value: string | null;
  baseline_output: string | null;
  baseline_correct: boolean;
  baseline_unsupported: boolean;
  proposed_status: VerificationStatus;
  proposed_output: string | null;
  proposed_correct: boolean;
  proposed_unsupported: boolean;
  error_detected: boolean | null;
  abstention_correct: boolean | null;
  false_rejection: boolean | null;
  reason: string;
}

export interface CategoryBreakdown {
  category: string;
  label: string;
  total_cases: number;
  baseline_accuracy: number;
  proposed_accuracy: number;
  baseline_unsupported_rate: number;
  proposed_unsupported_rate: number;
  error_detection_rate: number | null;
}

export interface EvaluationReport {
  generated_at: string;
  benchmark_name: string;
  benchmark_size: number;
  baseline: SystemMetrics;
  proposed: SystemMetrics;
  category_breakdown: CategoryBreakdown[];
  methodology: {
    benchmark_design: string;
    separation_of_concerns: string;
    metric_definitions: Record<string, string>;
    reproducibility_command: string;
  };
  cases: EvaluationCaseResult[];
}
