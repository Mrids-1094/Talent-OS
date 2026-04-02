"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import type { AgentEvent } from "@/lib/types/agent";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface UseAgentStreamResult {
  events: AgentEvent[];
  currentNode: string | null;
  isRunning: boolean;
  isInterrupted: boolean;
  interruptPayload: Record<string, unknown> | null;
  error: string | null;
  connect: (threadId: string) => void;
  disconnect: () => void;
}

export function useAgentStream(): UseAgentStreamResult {
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [currentNode, setCurrentNode] = useState<string | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [isInterrupted, setIsInterrupted] = useState(false);
  const [interruptPayload, setInterruptPayload] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const esRef = useRef<EventSource | null>(null);

  const disconnect = useCallback(() => {
    if (esRef.current) {
      esRef.current.close();
      esRef.current = null;
    }
    setIsRunning(false);
  }, []);

  const connect = useCallback(
    (threadId: string) => {
      disconnect();
      setEvents([]);
      setCurrentNode(null);
      setIsInterrupted(false);
      setInterruptPayload(null);
      setError(null);
      setIsRunning(true);

      const token = typeof window !== "undefined" ? localStorage.getItem("talent_os_token") : null;
      const url = `${API_BASE}/v1/agents/${threadId}/stream`;

      // EventSource doesn't support custom headers natively,
      // so we pass the token as a query param (backend accepts it too).
      const es = new EventSource(token ? `${url}?token=${token}` : url);
      esRef.current = es;

      es.onmessage = (e) => {
        try {
          const data: AgentEvent = JSON.parse(e.data);
          setEvents((prev) => [...prev, data]);

          if (data.node) setCurrentNode(data.node);

          if (data.type === "interrupt") {
            setIsInterrupted(true);
            setInterruptPayload((data.payload as Record<string, unknown>) ?? null);
            setIsRunning(false);
            es.close();
          } else if (data.type === "completed" || data.type === "timeout") {
            setIsRunning(false);
            es.close();
          } else if (data.type === "error") {
            setError(data.message ?? "Unknown error");
            setIsRunning(false);
            es.close();
          }
        } catch {
          // ignore parse errors
        }
      };

      es.onerror = () => {
        setError("Stream connection lost");
        setIsRunning(false);
        es.close();
      };
    },
    [disconnect]
  );

  useEffect(() => () => disconnect(), [disconnect]);

  return { events, currentNode, isRunning, isInterrupted, interruptPayload, error, connect, disconnect };
}
