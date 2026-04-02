"use client";
import { useState } from "react";
import { Header } from "@/components/layout/Header";
import { AgentStream } from "@/components/agents/AgentStream";
import { HITLDialog } from "@/components/agents/HITLDialog";
import { useAgentStream } from "@/lib/hooks/useAgentStream";
import { api } from "@/lib/api";
import { Loader2, Network } from "lucide-react";

export default function SuccessionPlanPage() {
  const [role, setRole] = useState("");
  const [context, setContext] = useState("");
  const [threadId, setThreadId] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const { events, currentNode, isRunning, isInterrupted, interruptPayload, connect } = useAgentStream();

  const handleGenerate = async () => {
    if (!role.trim()) return;
    setIsStarting(true);
    try {
      const res = await api.invokeAgent({
        persona: "manager",
        message: `Create succession plan for role: ${role}. Context: ${context}`,
        target_role: role,
      });
      setThreadId(res.thread_id);
      connect(res.thread_id);
    } finally {
      setIsStarting(false);
    }
  };

  return (
    <div className="flex flex-col h-full">
      <Header title="Succession Planning" subtitle="Advanced succession analysis with Claude Opus" />
      <main className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl space-y-6">
          <div className="rounded-xl border bg-white p-6 space-y-4">
            <div>
              <label className="text-sm font-medium block mb-1">Role to plan succession for</label>
              <input
                className="w-full rounded-lg border px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                placeholder="e.g. VP of Engineering, Head of Product..."
                value={role}
                onChange={(e) => setRole(e.target.value)}
              />
            </div>
            <div>
              <label className="text-sm font-medium block mb-1">Team context</label>
              <textarea
                className="w-full rounded-lg border px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary resize-none"
                rows={3}
                placeholder="Describe the team, current challenges, and what qualities the successor needs..."
                value={context}
                onChange={(e) => setContext(e.target.value)}
                disabled={isRunning}
              />
            </div>
            <button
              onClick={handleGenerate}
              disabled={!role.trim() || isRunning || isStarting}
              className="inline-flex items-center gap-2 rounded-lg bg-purple-600 px-5 py-2 text-sm font-medium text-white hover:bg-purple-700 disabled:opacity-50 transition-colors"
            >
              {isStarting || isRunning ? <Loader2 className="h-4 w-4 animate-spin" /> : <Network className="h-4 w-4" />}
              {isRunning ? "Analyzing..." : "Generate Succession Plan"}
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
