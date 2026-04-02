"use client";
import { useState } from "react";
import { Header } from "@/components/layout/Header";
import { AgentStream } from "@/components/agents/AgentStream";
import { HITLDialog } from "@/components/agents/HITLDialog";
import { useAgentStream } from "@/lib/hooks/useAgentStream";
import { api } from "@/lib/api";
import { Loader2, Users } from "lucide-react";

export default function ProfilesPage() {
  const [jobContext, setJobContext] = useState("");
  const [threadId, setThreadId] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const { events, currentNode, isRunning, isInterrupted, interruptPayload, connect } = useAgentStream();

  const handleRun = async () => {
    if (!jobContext.trim()) return;
    setIsStarting(true);
    try {
      const res = await api.invokeAgent({
        persona: "recruiter",
        message: `Compare top candidates for: ${jobContext}`,
      });
      setThreadId(res.thread_id);
      connect(res.thread_id);
    } finally {
      setIsStarting(false);
    }
  };

  return (
    <div className="flex flex-col h-full">
      <Header title="Profile Comparison" subtitle="Fan-out parallel fetch + RAG comparison via Claude Sonnet" />
      <main className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl space-y-6">
          <div className="rounded-xl border bg-white p-6">
            <label className="text-sm font-medium block mb-2">Job context for comparison</label>
            <textarea
              className="w-full rounded-lg border px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary resize-none"
              rows={3}
              placeholder="Describe the role or paste the job description to compare top candidates..."
              value={jobContext}
              onChange={(e) => setJobContext(e.target.value)}
              disabled={isRunning}
            />
            <button
              onClick={handleRun}
              disabled={!jobContext.trim() || isRunning || isStarting}
              className="mt-3 inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50 transition-colors"
            >
              {isStarting || isRunning ? <Loader2 className="h-4 w-4 animate-spin" /> : <Users className="h-4 w-4" />}
              {isRunning ? "Comparing..." : "Compare Top Candidates"}
            </button>
          </div>

          {events.length > 0 && (
            <div className="rounded-xl border bg-white p-6">
              <h3 className="text-sm font-medium mb-4">Agent Pipeline</h3>
              <AgentStream events={events} currentNode={currentNode} isRunning={isRunning} />
            </div>
          )}

          {isInterrupted && interruptPayload && threadId && (
            <HITLDialog
              threadId={threadId}
              payload={interruptPayload}
              onResolved={() => threadId && connect(threadId)}
            />
          )}
        </div>
      </main>
    </div>
  );
}
