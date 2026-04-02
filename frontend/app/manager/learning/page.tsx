"use client";
import { useState } from "react";
import { Header } from "@/components/layout/Header";
import { AgentStream } from "@/components/agents/AgentStream";
import { HITLDialog } from "@/components/agents/HITLDialog";
import { useAgentStream } from "@/lib/hooks/useAgentStream";
import { api } from "@/lib/api";
import { Loader2, GraduationCap } from "lucide-react";

export default function LearningPathPage() {
  const [prompt, setPrompt] = useState("");
  const [employeeId, setEmployeeId] = useState("");
  const [threadId, setThreadId] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const { events, currentNode, isRunning, isInterrupted, interruptPayload, connect } = useAgentStream();

  const handleGenerate = async () => {
    if (!prompt.trim()) return;
    setIsStarting(true);
    try {
      const res = await api.invokeAgent({
        persona: "manager",
        message: prompt,
        target_employee_id: employeeId || undefined,
      });
      setThreadId(res.thread_id);
      connect(res.thread_id);
    } finally {
      setIsStarting(false);
    }
  };

  return (
    <div className="flex flex-col h-full">
      <Header title="Learning Paths" subtitle="AI-generated personalized development plans" />
      <main className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl space-y-6">
          <div className="rounded-xl border bg-white p-6 space-y-4">
            <div>
              <label className="text-sm font-medium block mb-1">Employee ID (optional)</label>
              <input
                className="w-full rounded-lg border px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                placeholder="Leave blank for yourself"
                value={employeeId}
                onChange={(e) => setEmployeeId(e.target.value)}
              />
            </div>
            <div>
              <label className="text-sm font-medium block mb-1">Learning goals / context</label>
              <textarea
                className="w-full rounded-lg border px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary resize-none"
                rows={3}
                placeholder="e.g. Develop Python ML skills for a junior data analyst aiming to become a senior data scientist in 12 months..."
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                disabled={isRunning}
              />
            </div>
            <button
              onClick={handleGenerate}
              disabled={!prompt.trim() || isRunning || isStarting}
              className="inline-flex items-center gap-2 rounded-lg bg-purple-600 px-5 py-2 text-sm font-medium text-white hover:bg-purple-700 disabled:opacity-50 transition-colors"
            >
              {isStarting || isRunning ? <Loader2 className="h-4 w-4 animate-spin" /> : <GraduationCap className="h-4 w-4" />}
              {isRunning ? "Generating..." : "Generate Learning Path"}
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
