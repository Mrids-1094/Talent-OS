"use client";
import { useState } from "react";
import { CheckCircle2, XCircle, AlertTriangle } from "lucide-react";
import ReactMarkdown from "react-markdown";
import { useHITL } from "@/lib/hooks/useHITL";

interface HITLDialogProps {
  threadId: string;
  payload: Record<string, unknown>;
  onResolved: () => void;
}

export function HITLDialog({ threadId, payload, onResolved }: HITLDialogProps) {
  const [feedback, setFeedback] = useState("");
  const { isSubmitting, error, approve, reject } = useHITL(onResolved);

  const prompt = payload.prompt as string || "Please review and approve or reject.";
  const report = payload.comparison_report as string || payload.learning_path as string || null;
  const node = payload.node as string || "hitl";

  return (
    <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 space-y-4">
      <div className="flex items-center gap-2 text-amber-700">
        <AlertTriangle className="h-5 w-5" />
        <h3 className="font-semibold text-base">Human Review Required</h3>
      </div>

      <p className="text-sm text-amber-800">{prompt}</p>

      {report && (
        <div className="rounded-lg border bg-white p-4 max-h-96 overflow-y-auto text-sm prose prose-sm max-w-none">
          <ReactMarkdown>{String(report).slice(0, 3000)}</ReactMarkdown>
        </div>
      )}

      {payload.recommended_candidates && (
        <div className="space-y-1">
          <p className="text-xs font-medium text-amber-700 uppercase tracking-wide">Recommended Candidates</p>
          {(payload.recommended_candidates as Array<{ name: string; rank: number }>).map((c) => (
            <div key={c.rank} className="flex items-center gap-2 text-sm">
              <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-amber-200 text-xs font-bold text-amber-800">
                {c.rank}
              </span>
              {c.name}
            </div>
          ))}
        </div>
      )}

      <div>
        <label className="text-xs font-medium text-amber-700 mb-1 block">
          Feedback (optional)
        </label>
        <textarea
          className="w-full rounded-md border border-amber-200 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
          rows={2}
          placeholder="Add any comments or feedback..."
          value={feedback}
          onChange={(e) => setFeedback(e.target.value)}
        />
      </div>

      {error && <p className="text-xs text-red-600">{error}</p>}

      <div className="flex gap-3">
        <button
          onClick={() => approve(threadId, feedback)}
          disabled={isSubmitting}
          className="flex-1 inline-flex items-center justify-center gap-2 rounded-lg bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50 transition-colors"
        >
          <CheckCircle2 className="h-4 w-4" />
          {isSubmitting ? "Processing..." : "Approve"}
        </button>
        <button
          onClick={() => reject(threadId, feedback)}
          disabled={isSubmitting}
          className="flex-1 inline-flex items-center justify-center gap-2 rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50 transition-colors"
        >
          <XCircle className="h-4 w-4" />
          Reject
        </button>
      </div>
    </div>
  );
}
