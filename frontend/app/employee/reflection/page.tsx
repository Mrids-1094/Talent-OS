"use client";
import { useEffect, useState } from "react";
import { Header } from "@/components/layout/Header";
import { api } from "@/lib/api";
import { Loader2, CheckCircle2, RefreshCw } from "lucide-react";

export default function ReflectionPage() {
  const [sessions, setSessions] = useState<Array<{ id: string; thread_id: string; status: string; created_at: string }>>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    api.listSessions()
      .then((data) => setSessions(data.filter((s: { persona: string }) => s.persona === "employee")))
      .finally(() => setIsLoading(false));
  }, []);

  return (
    <div className="flex flex-col h-full">
      <Header title="Self Reflection" subtitle="Review how your career plans improved through AI self-critique" />
      <main className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl">
          <div className="rounded-xl border bg-white p-6 mb-6">
            <h3 className="text-sm font-semibold mb-2">How Reflexion Works</h3>
            <div className="flex gap-4 text-sm text-muted-foreground">
              <div className="flex-1 rounded-lg bg-green-50 p-3">
                <div className="font-medium text-green-800 mb-1">1. Generate</div>
                Career & Dev agent creates your plan
              </div>
              <div className="flex-1 rounded-lg bg-blue-50 p-3">
                <div className="font-medium text-blue-800 mb-1">2. Reflect</div>
                Self Reflection evaluates quality (0-1 score)
              </div>
              <div className="flex-1 rounded-lg bg-purple-50 p-3">
                <div className="font-medium text-purple-800 mb-1">3. Improve</div>
                Loops up to 3× until score ≥ 0.75
              </div>
            </div>
          </div>

          {isLoading ? (
            <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-muted-foreground" /></div>
          ) : sessions.length === 0 ? (
            <div className="text-center py-12 text-sm text-muted-foreground">
              No career sessions yet. <a href="/employee/career" className="text-primary hover:underline">Create your first career plan.</a>
            </div>
          ) : (
            <div className="space-y-3">
              {sessions.map((s) => (
                <div key={s.id} className="rounded-xl border bg-white p-5 flex items-center gap-4">
                  {s.status === "completed" ? (
                    <CheckCircle2 className="h-5 w-5 text-green-500 flex-shrink-0" />
                  ) : (
                    <RefreshCw className="h-5 w-5 text-blue-500 flex-shrink-0" />
                  )}
                  <div className="flex-1">
                    <div className="text-sm font-medium">Session {s.thread_id.slice(0, 12)}...</div>
                    <div className="text-xs text-muted-foreground">{new Date(s.created_at).toLocaleString()}</div>
                  </div>
                  <span className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-medium ${
                    s.status === "completed" ? "bg-green-100 text-green-800" :
                    s.status === "running" ? "bg-blue-100 text-blue-800" :
                    s.status === "failed" ? "bg-red-100 text-red-800" : "bg-gray-100 text-gray-700"
                  }`}>
                    {s.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
