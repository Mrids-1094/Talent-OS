"use client";
import { useEffect, useState } from "react";
import { Header } from "@/components/layout/Header";
import { HITLDialog } from "@/components/agents/HITLDialog";
import { api } from "@/lib/api";
import { Loader2, Inbox } from "lucide-react";

interface Session {
  id: string;
  thread_id: string;
  persona: string;
  status: string;
  created_at: string;
}

export default function HumanReviewPage() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [selected, setSelected] = useState<Session | null>(null);
  const [statusData, setStatusData] = useState<{
    interrupted: boolean;
    interrupt_payload?: Record<string, unknown>;
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadSessions = async () => {
    const data = await api.listSessions();
    const paused = data.filter((s: Session) => s.status === "paused" && s.persona === "recruiter");
    setSessions(paused);
    setIsLoading(false);
  };

  useEffect(() => { loadSessions(); }, []);

  const handleSelect = async (session: Session) => {
    setSelected(session);
    const status = await api.getAgentStatus(session.thread_id);
    setStatusData(status);
  };

  return (
    <div className="flex flex-col h-full">
      <Header title="Human Review" subtitle="Pending AI recommendations awaiting your approval" />
      <main className="flex-1 overflow-y-auto p-6">
        <div className="max-w-3xl space-y-4">
          {isLoading ? (
            <div className="flex justify-center py-12">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : sessions.length === 0 ? (
            <div className="flex flex-col items-center py-16 text-muted-foreground">
              <Inbox className="h-10 w-10 mb-3 opacity-40" />
              <p className="text-sm">No pending reviews</p>
            </div>
          ) : (
            sessions.map((s) => (
              <div
                key={s.id}
                onClick={() => handleSelect(s)}
                className="rounded-xl border bg-white p-5 cursor-pointer hover:shadow-md transition-all"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-sm font-medium">Session {s.thread_id.slice(0, 8)}...</div>
                    <div className="text-xs text-muted-foreground mt-0.5">
                      {new Date(s.created_at).toLocaleString()}
                    </div>
                  </div>
                  <span className="inline-flex rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-medium text-amber-800">
                    Awaiting Review
                  </span>
                </div>
              </div>
            ))
          )}

          {selected && statusData?.interrupted && statusData.interrupt_payload && (
            <HITLDialog
              threadId={selected.thread_id}
              payload={statusData.interrupt_payload}
              onResolved={() => {
                setSelected(null);
                setStatusData(null);
                loadSessions();
              }}
            />
          )}
        </div>
      </main>
    </div>
  );
}
