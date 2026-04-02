"use client";
import { useState } from "react";
import { Header } from "@/components/layout/Header";
import { AgentStream } from "@/components/agents/AgentStream";
import { HITLDialog } from "@/components/agents/HITLDialog";
import { useAgentStream } from "@/lib/hooks/useAgentStream";
import { api } from "@/lib/api";
import { Loader2, Wand2 } from "lucide-react";

export default function JDGeneratorPage() {
  const [prompt, setPrompt] = useState("");
  const [threadId, setThreadId] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { events, currentNode, isRunning, isInterrupted, interruptPayload, connect } = useAgentStream();

  const handleGenerate = async () => {
    if (!prompt.trim()) return;
    setIsStarting(true);
    setError(null);
    try {
      const res = await api.invokeAgent({ persona: "recruiter", message: prompt });
      setThreadId(res.thread_id);
      connect(res.thread_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to start agent");
    } finally {
      setIsStarting(false);
    }
  };

  return (
    <div className="flex flex-col h-full">
      <Header title="JD Generator" subtitle="AI-powered job description with quality scoring" />
      <main className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl space-y-6">
          {/* Prompt form */}
          <div className="rounded-xl border bg-white p-6">
            <label className="block text-sm font-medium mb-2">
              Describe the role you want to hire for
            </label>
            <textarea
              className="w-full rounded-lg border px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary resize-none"
              rows={4}
              placeholder="e.g. Senior Python Engineer for our data platform team. 5+ years exp, strong in distributed systems and Kafka..."
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              disabled={isRunning || isStarting}
            />
            {error && <p className="text-xs text-red-600 mt-2">{error}</p>}
            <button
              onClick={handleGenerate}
              disabled={!prompt.trim() || isRunning || isStarting}
              className="mt-3 inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50 transition-colors"
            >
              {isStarting || isRunning ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Wand2 className="h-4 w-4" />
              )}
              {isStarting ? "Starting..." : isRunning ? "Generating..." : "Generate JD"}
            </button>
          </div>

          {/* Agent progress */}
          {(events.length > 0 || isRunning) && (
            <div className="rounded-xl border bg-white p-6">
              <h3 className="text-sm font-medium mb-4">Agent Pipeline</h3>
              <AgentStream events={events} currentNode={currentNode} isRunning={isRunning} />
            </div>
          )}

          {/* HITL dialog */}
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
