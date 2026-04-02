import uuid
from datetime import datetime
from typing import Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean, Column, DateTime, Enum, Float, ForeignKey,
    Index, Integer, String, Text, func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


# ── Enums ─────────────────────────────────────────────────────────────────────

PersonaEnum = Enum("recruiter", "manager", "employee", name="persona_enum")
SessionStatusEnum = Enum("running", "paused", "completed", "failed", name="session_status_enum")
HITLDecisionEnum = Enum("pending", "approved", "rejected", name="hitl_decision_enum")
ProficiencyEnum = Enum("beginner", "intermediate", "advanced", name="proficiency_enum")
SkillLevelEnum = Enum("nice_to_have", "preferred", "required", name="skill_level_enum")
JobStatusEnum = Enum("draft", "active", "closed", name="job_status_enum")
LearningStatusEnum = Enum("in_progress", "completed", "cancelled", name="learning_status_enum")


def _uuid():
    return str(uuid.uuid4())


# ── Users ─────────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    persona = Column(PersonaEnum, nullable=False, default="employee")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    sessions = relationship("AgentSession", back_populates="user", cascade="all, delete-orphan")
    memory = relationship("UserMemory", back_populates="user", cascade="all, delete-orphan")


# ── Jobs ──────────────────────────────────────────────────────────────────────

class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    requirements = Column(Text)
    taxonomy = Column(JSONB, default=dict)          # structured skill taxonomy
    quality_score = Column(Float)                   # JD quality check score
    embedding = Column(Vector(1536))                # bi-encoder embedding
    status = Column(JobStatusEnum, default="draft")
    created_by = Column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="SET NULL"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    skills = relationship("JobSkill", back_populates="job", cascade="all, delete-orphan")
    creator = relationship("User", foreign_keys=[created_by])

    __table_args__ = (
        Index("idx_jobs_embedding", "embedding", postgresql_using="ivfflat",
              postgresql_with={"lists": 100},
              postgresql_ops={"embedding": "vector_cosine_ops"}),
        Index("idx_jobs_fts", func.to_tsvector("english", description),
              postgresql_using="gin"),
        Index("idx_jobs_status", "status"),
    )


class JobSkill(Base):
    __tablename__ = "job_skills"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    job_id = Column(UUID(as_uuid=False), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    skill_name = Column(String(255), nullable=False)
    required_level = Column(SkillLevelEnum, default="required")
    embedding = Column(Vector(1536))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    job = relationship("Job", back_populates="skills")

    __table_args__ = (
        Index("idx_job_skills_embedding", "embedding", postgresql_using="ivfflat",
              postgresql_with={"lists": 100},
              postgresql_ops={"embedding": "vector_cosine_ops"}),
    )


# ── Candidates ────────────────────────────────────────────────────────────────

class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    name = Column(String(500), nullable=False)
    email = Column(String(255), unique=True, index=True)
    resume_text = Column(Text)
    summary = Column(Text)
    years_experience = Column(Integer, default=0)
    embedding = Column(Vector(1536))                # overall profile embedding
    metadata_ = Column("metadata", JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    skills = relationship("CandidateSkill", back_populates="candidate", cascade="all, delete-orphan")
    experience = relationship("CandidateExperience", back_populates="candidate", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_candidates_embedding", "embedding", postgresql_using="ivfflat",
              postgresql_with={"lists": 100},
              postgresql_ops={"embedding": "vector_cosine_ops"}),
        Index("idx_candidates_fts", func.to_tsvector("english", resume_text),
              postgresql_using="gin"),
    )


class CandidateSkill(Base):
    __tablename__ = "candidate_skills"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    candidate_id = Column(UUID(as_uuid=False), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)
    skill_name = Column(String(255), nullable=False)
    proficiency = Column(ProficiencyEnum, default="intermediate")
    years_exp = Column(Integer, default=0)
    embedding = Column(Vector(1536))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    candidate = relationship("Candidate", back_populates="skills")

    __table_args__ = (
        Index("idx_candidate_skills_embedding", "embedding", postgresql_using="ivfflat",
              postgresql_with={"lists": 100},
              postgresql_ops={"embedding": "vector_cosine_ops"}),
    )


class CandidateExperience(Base):
    __tablename__ = "candidate_experience"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    candidate_id = Column(UUID(as_uuid=False), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)
    role_title = Column(String(500))
    company = Column(String(500))
    duration_months = Column(Integer, default=0)
    description = Column(Text)
    embedding = Column(Vector(1536))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    candidate = relationship("Candidate", back_populates="experience")


# ── Learning & Succession ─────────────────────────────────────────────────────

class LearningPath(Base):
    __tablename__ = "learning_paths"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    employee_id = Column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    manager_id = Column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="SET NULL"))
    title = Column(String(500), nullable=False)
    content = Column(JSONB, default=dict)           # modules, milestones, resources
    status = Column(LearningStatusEnum, default="in_progress")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class SuccessionPlan(Base):
    __tablename__ = "succession_plans"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    manager_id = Column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(500), nullable=False)
    candidates = Column(JSONB, default=list)        # [{candidate_id, rank, score, rationale}]
    approved = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CareerPlan(Base):
    __tablename__ = "career_plans"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    employee_id = Column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    goals = Column(JSONB, default=list)             # [{goal, timeline, metric}]
    roadmap = Column(JSONB, default=dict)           # {milestones, skills_gap, actions}
    reflection_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ── Agent Sessions & HITL ─────────────────────────────────────────────────────

class AgentSession(Base):
    __tablename__ = "agent_sessions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    thread_id = Column(String(255), unique=True, nullable=False, index=True)
    user_id = Column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    persona = Column(PersonaEnum, nullable=False)
    status = Column(SessionStatusEnum, default="running")
    state_snapshot = Column(JSONB, default=dict)   # last-known state for display
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="sessions")
    audit_logs = relationship("AuditLog", back_populates="session", cascade="all, delete-orphan")
    hitl_requests = relationship("HITLRequest", back_populates="session", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_sessions_user_status", "user_id", "status"),
    )


class HITLRequest(Base):
    __tablename__ = "hitl_requests"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    session_id = Column(UUID(as_uuid=False), ForeignKey("agent_sessions.id", ondelete="CASCADE"), nullable=False)
    node_name = Column(String(255), nullable=False)
    prompt = Column(Text)                           # what the agent is asking for review
    payload = Column(JSONB, default=dict)           # JD / profiles / career plan for display
    decision = Column(HITLDecisionEnum, default="pending")
    feedback = Column(Text)
    decided_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("AgentSession", back_populates="hitl_requests")

    __table_args__ = (
        Index("idx_hitl_session_decision", "session_id", "decision"),
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    session_id = Column(UUID(as_uuid=False), ForeignKey("agent_sessions.id", ondelete="CASCADE"), nullable=False)
    node_name = Column(String(255), nullable=False)
    event_type = Column(String(100), nullable=False)   # node_start | node_end | error | hitl
    payload = Column(JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("AgentSession", back_populates="audit_logs")

    __table_args__ = (
        Index("idx_audit_session_time", "session_id", "created_at"),
    )


# ── User Memory (personalization) ─────────────────────────────────────────────

class UserMemory(Base):
    __tablename__ = "user_memory"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    user_id = Column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    memory_type = Column(String(100), nullable=False)   # preferences | history | context
    content = Column(JSONB, default=dict)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="memory")

    __table_args__ = (
        Index("idx_memory_user_type", "user_id", "memory_type"),
    )
