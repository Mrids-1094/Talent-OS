export type Persona = "recruiter" | "manager" | "employee";

export type SessionStatus = "running" | "paused" | "completed" | "failed";

export interface AgentSession {
  id: string;
  thread_id: string;
  persona: Persona;
  status: SessionStatus;
  created_at: string;
}

export interface AgentStatusResponse {
  thread_id: string;
  status: SessionStatus;
  current_node?: string;
  interrupted: boolean;
  interrupt_payload?: Record<string, unknown>;
  pending_hitl_id?: string;
}

export interface AgentEvent {
  type?: "interrupt" | "completed" | "error" | "timeout";
  node?: string;
  status?: string;
  persona?: string;
  payload?: Record<string, unknown>;
  message?: string;
}

export interface HITLDecision {
  decision: "approved" | "rejected";
  feedback?: string;
}
