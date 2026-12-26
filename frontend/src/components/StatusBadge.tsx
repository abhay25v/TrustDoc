import {
  AlertTriangle,
  CheckCircle2,
  CircleSlash,
  XCircle,
} from "lucide-react";
import type { DocumentStatus, VerificationStatus } from "@/lib/types";

type AnyStatus = VerificationStatus | DocumentStatus;

const STYLES: Record<
  AnyStatus,
  { label: string; classes: string; icon: typeof CheckCircle2 }
> = {
  VERIFIED: {
    label: "Verified",
    classes: "bg-emerald-50 text-emerald-800 border-emerald-200",
    icon: CheckCircle2,
  },
  NEEDS_REVIEW: {
    label: "Needs Review",
    classes: "bg-amber-50 text-amber-800 border-amber-200",
    icon: AlertTriangle,
  },
  REJECTED: {
    label: "Rejected",
    classes: "bg-red-50 text-red-800 border-red-200",
    icon: XCircle,
  },
  ABSTAINED: {
    label: "Abstained",
    classes: "bg-slate-100 text-slate-700 border-slate-300",
    icon: CircleSlash,
  },
  PROCESSING: {
    label: "Processing",
    classes: "bg-gray-100 text-gray-700 border-gray-200",
    icon: AlertTriangle,
  },
  FAILED: {
    label: "Failed",
    classes: "bg-red-50 text-red-800 border-red-200",
    icon: XCircle,
  },
};

export function StatusBadge({ status }: { status: AnyStatus }) {
  const cfg = STYLES[status] ?? STYLES.NEEDS_REVIEW;
  const Icon = cfg.icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-xs font-medium whitespace-nowrap ${cfg.classes}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" />
      <span>{cfg.label}</span>
    </span>
  );
}
