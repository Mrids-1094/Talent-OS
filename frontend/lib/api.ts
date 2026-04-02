/**
 * Typed API client — wraps fetch with auth token injection.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("talent_os_token");
}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || `HTTP ${res.status}`);
  }

  return res.json();
}

export const api = {
  // Auth
  login: (email: string, password: string) =>
    request<{ access_token: string; user: { id: string; persona: string; full_name: string } }>(
      "/v1/auth/login",
      { method: "POST", body: JSON.stringify({ email, password }) }
    ),

  register: (data: { email: string; password: string; full_name?: string; persona: string }) =>
    request<{ access_token: string; user: { id: string; persona: string; full_name: string } }>(
      "/v1/auth/register",
      { method: "POST", body: JSON.stringify(data) }
    ),

  // Agents
  invokeAgent: (data: { persona: string; message: string; target_employee_id?: string; target_role?: string }) =>
    request<{ thread_id: string; session_id: string; status: string }>(
      "/v1/agents/invoke",
      { method: "POST", body: JSON.stringify(data) }
    ),

  getAgentStatus: (threadId: string) =>
    request<{
      thread_id: string;
      status: string;
      current_node?: string;
      interrupted: boolean;
      interrupt_payload?: Record<string, unknown>;
      pending_hitl_id?: string;
    }>(`/v1/agents/${threadId}/status`),

  resumeAgent: (threadId: string, decision: "approved" | "rejected", feedback?: string) =>
    request<{ thread_id: string; status: string; message: string }>(
      `/v1/agents/${threadId}/resume`,
      { method: "POST", body: JSON.stringify({ decision, feedback }) }
    ),

  listSessions: () =>
    request<Array<{ id: string; thread_id: string; persona: string; status: string; created_at: string }>>(
      "/v1/agents/"
    ),

  // Jobs
  listJobs: () => request<unknown[]>("/v1/jobs/"),
  createJob: (data: { title: string; description: string; requirements?: string }) =>
    request<{ id: string; title: string }>("/v1/jobs/", { method: "POST", body: JSON.stringify(data) }),

  // Candidates
  listCandidates: () => request<unknown[]>("/v1/candidates/"),
  searchCandidates: (q: string, limit = 10) =>
    request<{ results: unknown[]; total: number }>(`/v1/candidates/search?q=${encodeURIComponent(q)}&limit=${limit}`),

  // Audit
  getAuditLogs: (threadId: string) =>
    request<unknown[]>(`/v1/audit/logs?thread_id=${threadId}`),
};
