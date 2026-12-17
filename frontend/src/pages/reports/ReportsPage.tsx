import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { FileSpreadsheet, FileText, FileDown } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useToast } from "../../contexts/ToastContext";
import { LoadingState, ErrorState } from "../../components/ui/Feedback";

interface ReportItem {
  id: string;
  name: string;
  description: string;
}

export const ReportsPage: React.FC = () => {
  const { showToast } = useToast();
  const [downloading, setDownloading] = useState<string>("");

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["reports-catalog"],
    queryFn: async () => (await api.get<{ reports: ReportItem[]; formats: string[] }>("/reports/")).data,
  });

  const handleExport = async (reportId: string, format: string) => {
    setDownloading(`${reportId}-${format}`);
    try {
      const res = await api.get(`/reports/export/${reportId}/`, {
        params: { format },
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement("a");
      a.href = url;
      a.download = `fundcircle-${reportId}.${format}`;
      a.click();
      window.URL.revokeObjectURL(url);
      showToast(`Exported ${reportId} report (${format.toUpperCase()}).`, "success");
    } catch (err) {
      showToast(extractErrorMessage(err), "error");
    } finally {
      setDownloading("");
    }
  };

  if (isLoading) return <LoadingState />;
  if (error) return <ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} />;

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-ink-primary">Reports & Exports</h2>
        <p className="text-sm text-ink-secondary">Download live financial, contribution, auction, payout, and compliance reports in CSV, Excel, or PDF.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {data?.reports.map((rep) => (
          <div key={rep.id} className="fc-card p-5 flex flex-col justify-between gap-4">
            <div>
              <h3 className="text-base font-semibold text-ink-primary">{rep.name}</h3>
              <p className="text-sm text-ink-secondary mt-1">{rep.description}</p>
            </div>
            <div className="flex flex-wrap gap-2 pt-3 border-t border-borderfc">
              <button
                type="button"
                className="fc-btn-secondary text-xs px-3 py-1.5"
                disabled={downloading === `${rep.id}-csv`}
                onClick={() => handleExport(rep.id, "csv")}
              >
                <FileDown className="w-3.5 h-3.5" /> CSV
              </button>
              <button
                type="button"
                className="fc-btn-secondary text-xs px-3 py-1.5"
                disabled={downloading === `${rep.id}-xlsx`}
                onClick={() => handleExport(rep.id, "xlsx")}
              >
                <FileSpreadsheet className="w-3.5 h-3.5 text-forest-700" /> Excel
              </button>
              <button
                type="button"
                className="fc-btn-primary text-xs px-3 py-1.5"
                disabled={downloading === `${rep.id}-pdf`}
                onClick={() => handleExport(rep.id, "pdf")}
              >
                <FileText className="w-3.5 h-3.5" /> PDF
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
