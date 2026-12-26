import { StatusBadge } from "@/components/StatusBadge";

export default function AboutPage() {
  return (
    <div className="space-y-6 max-w-4xl">
      <div className="border-b border-gray-200 pb-5">
        <h1 className="text-xl font-semibold tracking-tight text-gray-900">
          About TrustDoc AI
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Track 3: Zero Silent Errors — BharatGen Patram 1.5 Hackathon.
        </p>
      </div>

      <section className="rounded-lg border border-gray-200 bg-white p-5 space-y-3">
        <h2 className="text-sm font-semibold text-gray-900">
          Core Principle: &ldquo;An AI system should know when not to answer.&rdquo;
        </h2>
        <p className="text-xs text-gray-600 leading-relaxed">
          Vision-language models like BharatGen Patram 1.5 excel at parsing complex
          Indian financial and administrative layouts, but raw extraction outputs
          still risk silent errors: hallucinated account numbers, missed arithmetic
          discrepancies, conflicting sections, or guesses made on unreadable scans.
          TrustDoc AI wraps extraction with an independent, deterministic
          verification layer so unreliable fields are explicitly flagged or withheld.
        </p>
      </section>

      <section className="rounded-lg border border-gray-200 bg-white p-5 space-y-3">
        <h2 className="text-sm font-semibold text-gray-900">
          Verification Status Taxonomy
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div className="rounded border border-gray-200 bg-gray-50/60 p-3 space-y-1.5">
            <StatusBadge status="VERIFIED" />
            <p className="text-gray-600 leading-relaxed">
              Supported by exact or normalized source evidence and passes format,
              consistency, readability, and arithmetic checks.
            </p>
          </div>
          <div className="rounded border border-gray-200 bg-gray-50/60 p-3 space-y-1.5">
            <StatusBadge status="NEEDS_REVIEW" />
            <p className="text-gray-600 leading-relaxed">
              Partially supported (fuzzy match), degraded visual quality, or
              non-fatal format warning requiring human confirmation.
            </p>
          </div>
          <div className="rounded border border-gray-200 bg-gray-50/60 p-3 space-y-1.5">
            <StatusBadge status="REJECTED" />
            <p className="text-gray-600 leading-relaxed">
              Contradicted by readable source evidence, fails deterministic format
              validation, or fails line-item arithmetic recalculation. Value is
              withheld.
            </p>
          </div>
          <div className="rounded border border-gray-200 bg-gray-50/60 p-3 space-y-1.5">
            <StatusBadge status="ABSTAINED" />
            <p className="text-gray-600 leading-relaxed">
              Evidence is missing, unreadable, or conflicting across document
              sections. TrustDoc abstains instead of fabricating an answer.
            </p>
          </div>
        </div>
      </section>

      <section className="rounded-lg border border-gray-200 bg-white p-5 space-y-3">
        <h2 className="text-sm font-semibold text-gray-900">
          Switching to Live BharatGen Patram 1.5 Inference
        </h2>
        <p className="text-xs text-gray-600 leading-relaxed">
          Model inference is isolated inside{" "}
          <code className="font-mono text-gray-800">
            backend/app/model/patram_adapter.py
          </code>{" "}
          so switching between Demo Mode, a vLLM endpoint serving{" "}
          <code className="font-mono text-gray-800">
            bharatgenai/Patram1.5-7B
          </code>
          , or local HuggingFace{" "}
          <code className="font-mono text-gray-800">transformers</code> requires
          zero changes to the verification engine:
        </p>
        <pre className="rounded-md border border-gray-200 bg-gray-50 p-3 text-xs font-mono text-gray-800 overflow-x-auto">
{`# Option 1: OpenAI-compatible vLLM endpoint serving Patram 1.5
PATRAM_MODE=vllm
PATRAM_ENDPOINT_URL=http://localhost:8000/v1/chat/completions
PATRAM_MODEL_ID=bharatgenai/Patram1.5-7B

# Option 2: Local GPU via HuggingFace transformers
PATRAM_MODE=transformers
HF_TOKEN=hf_your_token_here`}
        </pre>
      </section>
    </div>
  );
}
