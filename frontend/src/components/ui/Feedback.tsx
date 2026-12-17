import React from "react";
import { AlertCircle, Inbox, Loader2, ChevronLeft, ChevronRight } from "lucide-react";

export const LoadingState: React.FC<{ label?: string }> = ({ label = "Loading records..." }) => (
  <div className="flex flex-col items-center justify-center py-12 text-ink-secondary gap-2">
    <Loader2 className="w-6 h-6 animate-spin text-forest-700" />
    <span className="text-sm">{label}</span>
  </div>
);

export const EmptyState: React.FC<{ title: string; description?: string; action?: React.ReactNode }> = ({
  title,
  description,
  action,
}) => (
  <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
    <div className="w-11 h-11 rounded-full bg-forest-50 border border-borderfc flex items-center justify-center mb-3">
      <Inbox className="w-5 h-5 text-forest-700" />
    </div>
    <h4 className="text-sm font-semibold text-ink-primary">{title}</h4>
    {description && <p className="text-sm text-ink-secondary mt-1 max-w-md">{description}</p>}
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({ message, onRetry }) => (
  <div className="flex flex-col items-center justify-center py-10 px-4 text-center bg-red-50/60 border border-red-200 rounded-lg">
    <AlertCircle className="w-6 h-6 text-red-700 mb-2" />
    <p className="text-sm font-medium text-red-800">{message}</p>
    {onRetry && (
      <button type="button" onClick={onRetry} className="fc-btn-secondary mt-3">
        Retry
      </button>
    )}
  </div>
);

export const StatCard: React.FC<{
  label: string;
  value: string | number;
  sublabel?: string;
  icon: React.ReactNode;
  accent?: "forest" | "amber" | "slate" | "rose";
}> = ({ label, value, sublabel, icon, accent = "forest" }) => {
  const accentBg =
    accent === "amber"
      ? "bg-amberfc-50 text-amberfc-700 border-amber-200"
      : accent === "rose"
      ? "bg-rose-50 text-rose-700 border-rose-200"
      : accent === "slate"
      ? "bg-stone-100 text-stone-700 border-stone-200"
      : "bg-forest-50 text-forest-700 border-forest-200";

  return (
    <div className="fc-card p-4 flex items-start justify-between gap-3">
      <div className="min-w-0">
        <p className="text-xs font-semibold uppercase tracking-wide text-ink-secondary truncate">{label}</p>
        <p className="text-2xl font-bold text-ink-primary mt-1 truncate">{value}</p>
        {sublabel && <p className="text-xs text-ink-muted mt-1">{sublabel}</p>}
      </div>
      <div className={`w-10 h-10 rounded-lg border flex items-center justify-center shrink-0 ${accentBg}`}>
        {icon}
      </div>
    </div>
  );
};

export const Pagination: React.FC<{
  currentPage: number;
  totalPages: number;
  totalCount: number;
  onPageChange: (page: number) => void;
}> = ({ currentPage, totalPages, totalCount, onPageChange }) => {
  if (totalPages <= 1) return null;
  return (
    <div className="flex items-center justify-between px-4 py-3 border-t border-borderfc bg-forest-50/40 text-xs text-ink-secondary">
      <span>
        Page <strong>{currentPage}</strong> of <strong>{totalPages}</strong> ({totalCount} total)
      </span>
      <div className="flex items-center gap-1.5">
        <button
          type="button"
          className="fc-btn-secondary px-2.5 py-1 text-xs"
          disabled={currentPage <= 1}
          onClick={() => onPageChange(currentPage - 1)}
        >
          <ChevronLeft className="w-3.5 h-3.5" /> Prev
        </button>
        <button
          type="button"
          className="fc-btn-secondary px-2.5 py-1 text-xs"
          disabled={currentPage >= totalPages}
          onClick={() => onPageChange(currentPage + 1)}
        >
          Next <ChevronRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
};
