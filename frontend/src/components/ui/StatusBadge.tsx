import React from "react";

const STATUS_STYLES: Record<string, string> = {
  ACTIVE: "bg-forest-100 text-forest-800 border-forest-200",
  VERIFIED: "bg-forest-100 text-forest-800 border-forest-200",
  COMPLETED: "bg-forest-100 text-forest-800 border-forest-200",
  APPROVED: "bg-forest-100 text-forest-800 border-forest-200",
  MATCHED: "bg-forest-100 text-forest-800 border-forest-200",
  RESOLVED: "bg-forest-100 text-forest-800 border-forest-200",
  SUCCESS: "bg-forest-100 text-forest-800 border-forest-200",
  CREDIT: "bg-forest-100 text-forest-800 border-forest-200",
  OPEN: "bg-emerald-50 text-emerald-800 border-emerald-200",
  PUBLISHED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  PENDING: "bg-amberfc-100 text-amberfc-700 border-amber-200",
  PENDING_APPROVAL: "bg-amberfc-100 text-amberfc-700 border-amber-200",
  UNDER_REVIEW: "bg-amberfc-100 text-amberfc-700 border-amber-200",
  UPCOMING: "bg-amberfc-50 text-amberfc-700 border-amber-200",
  DUE: "bg-amberfc-100 text-amberfc-700 border-amber-200",
  ESCALATED: "bg-orange-100 text-orange-800 border-orange-200",
  REJECTED: "bg-red-100 text-red-800 border-red-200",
  FAILED: "bg-red-100 text-red-800 border-red-200",
  SUSPENDED: "bg-red-100 text-red-800 border-red-200",
  OVERDUE: "bg-red-100 text-red-800 border-red-200",
  CANCELLED: "bg-stone-100 text-stone-700 border-stone-200",
  REVERSED: "bg-purple-100 text-purple-800 border-purple-200",
  DEBIT: "bg-rose-100 text-rose-800 border-rose-200",
  DISCREPANCY: "bg-red-100 text-red-800 border-red-200",
  CLOSED: "bg-stone-100 text-stone-700 border-stone-200",
  DRAFT: "bg-stone-100 text-stone-600 border-stone-200",
  EXITED: "bg-stone-100 text-stone-600 border-stone-200",
  LOW: "bg-stone-100 text-stone-700 border-stone-200",
  MEDIUM: "bg-amberfc-50 text-amberfc-700 border-amber-200",
  HIGH: "bg-orange-100 text-orange-800 border-orange-200",
  URGENT: "bg-red-100 text-red-800 border-red-200",
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const key = (status || "").toUpperCase();
  const cls = STATUS_STYLES[key] || "bg-stone-100 text-stone-700 border-stone-200";
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold border whitespace-nowrap ${cls}`}>
      {key.replace(/_/g, " ")}
    </span>
  );
};
