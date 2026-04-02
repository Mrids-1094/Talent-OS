"use client";
import { useState } from "react";
import { Header } from "@/components/layout/Header";
import { AgentStream } from "@/components/agents/AgentStream";
import { useAgentStream } from "@/lib/hooks/useAgentStream";
import { api } from "@/lib/api";
import { Loader2, TrendingUp } from "lucide-react";

export default function CareerDevPage() {
  const [prompt, setPrompt] = useState("");
  const [threadId, setThreadId] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const { events, currentNode, isRunning, connect } = useAgentStream();

  const handleGenerate = async () => {
    if (!prompt.trim()) return;
    setIsStarting(true);
    try {
      const res = await api.invokeAgent({ persona: "employee", message: prompt });
      setThreadId(res.thread_id);
      connect(res.thread_id);
    } finally {
      setIsStarting(false);
    }
  };

  return (
    <div className="flex flex-col h-full">
      <Header title="Career Development" subtitle="AI career plan with Reflexion pattern (up to 3 iterations)" />
      <main className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl space-y-6">
          <div className="rounded-xl border bg-white p-6">
            <label className="text-sm font-medium block mb-2">Your career goals</label>
            <textarea
              className="w-full rounded-lg border px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary resize-none"
              rows={4}
              placeholder="e.g. I'm a junior developer wanting to become a senior engineer in 2 years. I'm strong in React but need to improve backend skills and system design..."
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              disabled={isRunning}
            />
            <button
              onClick={handleGenerate}
              disabled={!prompt.trim() || isRunning || isStarting}
              className="mt-3 inline-flex items-center gap-2 rounded-lg bg-green-600 px-5 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50 transition-colors"
            >
              {isStarting || isRunning ? <Loader2 className="h-4 w-4 animate-spin" /> : <TrendingUp className="h-4 w-4" />}
              {isRunning ? "Planning..." : "Create Career Plan"}
            </button>
          </div>

          {events.length > 0 && (
            <div className="rounded-xl border bg-white p-6">
              <h3 className="text-sm font-medium mb-1">Agent Pipeline</h3>
              <p className="text-xs text-muted-foreground mb-4">Career dev uses Reflexion: self-critiques up to 3 times until quality ≥ 0.75</p>
              <AgentStream events={events} currentNode={currentNode} isRunning={isRunning} />
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
