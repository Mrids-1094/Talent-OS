"use client";
import { useState } from "react";
import { api } from "@/lib/api";

interface UseHITLResult {
  isSubmitting: boolean;
  error: string | null;
  approve: (threadId: string, feedback?: string) => Promise<void>;
  reject: (threadId: string, feedback?: string) => Promise<void>;
}

export function useHITL(onResolved?: () => void): UseHITLResult {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (
    threadId: string,
    decision: "approved" | "rejected",
    feedback?: string
  ) => {
    setIsSubmitting(true);
    setError(null);
    try {
      await api.resumeAgent(threadId, decision, feedback);
      onResolved?.();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to submit decision");
    } finally {
      setIsSubmitting(false);
    }
  };

  return {
    isSubmitting,
    error,
    approve: (threadId, feedback) => submit(threadId, "approved", feedback),
    reject: (threadId, feedback) => submit(threadId, "rejected", feedback),
  };
}
