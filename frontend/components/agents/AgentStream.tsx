"use client";
import { CheckCircle2, Circle, Loader2, XCircle } from "lucide-react";
import type { AgentEvent } from "@/lib/types/agent";

interface AgentStreamProps {
  events: AgentEvent[];
  currentNode: string | null;
  isRunning: boolean;
}

const NODE_LABELS: Record<string, string> = {
  router: "Super Agent Router",
  personalization: "Personalization",
  jd_generator: "JD Generator",
  quality_check: "Quality Check",
  talent_search: "Talent Search",
  fetch_profile: "Fetching Profiles",
  compare_profiles: "Comparing Profiles",
  human_review: "Human Review",
  learning_path: "Learning Path",
  succession_plan: "Succession Plan",
  manager_approval: "Manager Approval",
  career_dev: "Career Development",
  self_reflection: "Self Reflection",
  checkpoint: "Checkpoint",
  audit: "Audit",
};

export function AgentStream({ events, currentNode, isRunning }: AgentStreamProps) {
  const completedNodes = events
    .filter((e) => e.node && e.type !== "interrupt")
    .map((e) => e.node as string);

  const uniqueNodes = Array.from(new Set(completedNodes));

  return (
    <div className="space-y-2">
      {uniqueNodes.map((node, i) => {
        const isActive = node === currentNode && isRunning;
        const isDone = !isActive;
        return (
          <div key={`${node}-${i}`} className="flex items-center gap-3 py-1.5">
            {isActive ? (
              <Loader2 className="h-4 w-4 animate-spin text-blue-500" />
            ) : isDone ? (
              <CheckCircle2 className="h-4 w-4 text-green-500" />
            ) : (
              <Circle className="h-4 w-4 text-muted-foreground" />
            )}
            <span className={`text-sm ${isActive ? "font-medium text-blue-700" : "text-foreground"}`}>
              {NODE_LABELS[node] || node}
            </span>
          </div>
        );
      })}
      {isRunning && currentNode && !uniqueNodes.includes(currentNode) && (
        <div className="flex items-center gap-3 py-1.5">
          <Loader2 className="h-4 w-4 animate-spin text-blue-500" />
          <span className="text-sm font-medium text-blue-700">
            {NODE_LABELS[currentNode] || currentNode}
          </span>
        </div>
      )}
      {events.some((e) => e.type === "error") && (
        <div className="flex items-center gap-3 py-1.5">
          <XCircle className="h-4 w-4 text-red-500" />
          <span className="text-sm text-red-600">
            {events.find((e) => e.type === "error")?.message || "An error occurred"}
          </span>
        </div>
      )}
    </div>
  );
}
