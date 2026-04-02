"""Initial Talent OS schema

Revision ID: 001
Revises:
Create Date: 2026-04-02
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Extensions are created in init.sql but we ensure them here too
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    # ── Enums ────────────────────────────────────────────────────────────
    op.execute("CREATE TYPE persona_enum AS ENUM ('recruiter', 'manager', 'employee')")
    op.execute("CREATE TYPE session_status_enum AS ENUM ('running', 'paused', 'completed', 'failed')")
    op.execute("CREATE TYPE hitl_decision_enum AS ENUM ('pending', 'approved', 'rejected')")
    op.execute("CREATE TYPE proficiency_enum AS ENUM ('beginner', 'intermediate', 'advanced')")
    op.execute("CREATE TYPE skill_level_enum AS ENUM ('nice_to_have', 'preferred', 'required')")
    op.execute("CREATE TYPE job_status_enum AS ENUM ('draft', 'active', 'closed')")
    op.execute("CREATE TYPE learning_status_enum AS ENUM ('in_progress', 'completed', 'cancelled')")

    # ── Users ─────────────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255)),
        sa.Column("persona", sa.Enum("recruiter", "manager", "employee", name="persona_enum"), nullable=False, server_default="employee"),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"])

    # ── Jobs ──────────────────────────────────────────────────────────────
    op.create_table(
        "jobs",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("requirements", sa.Text),
        sa.Column("taxonomy", postgresql.JSONB, server_default="{}"),
        sa.Column("quality_score", sa.Float),
        sa.Column("embedding", Vector(1536)),
        sa.Column("status", sa.Enum("draft", "active", "closed", name="job_status_enum"), server_default="draft"),
        sa.Column("created_by", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.execute("""
        CREATE INDEX idx_jobs_embedding ON jobs
        USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)
    """)
    op.execute("""
        CREATE INDEX idx_jobs_fts ON jobs
        USING gin(to_tsvector('english', description))
    """)
    op.create_index("idx_jobs_status", "jobs", ["status"])

    # ── Job Skills ────────────────────────────────────────────────────────
    op.create_table(
        "job_skills",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("job_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_name", sa.String(255), nullable=False),
        sa.Column("required_level", sa.Enum("nice_to_have", "preferred", "required", name="skill_level_enum"), server_default="required"),
        sa.Column("embedding", Vector(1536)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.execute("""
        CREATE INDEX idx_job_skills_embedding ON job_skills
        USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)
    """)

    # ── Candidates ────────────────────────────────────────────────────────
    op.create_table(
        "candidates",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("name", sa.String(500), nullable=False),
        sa.Column("email", sa.String(255), unique=True),
        sa.Column("resume_text", sa.Text),
        sa.Column("summary", sa.Text),
        sa.Column("years_experience", sa.Integer, server_default="0"),
        sa.Column("embedding", Vector(1536)),
        sa.Column("metadata", postgresql.JSONB, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_candidates_email", "candidates", ["email"])
    op.execute("""
        CREATE INDEX idx_candidates_embedding ON candidates
        USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)
    """)
    op.execute("""
        CREATE INDEX idx_candidates_fts ON candidates
        USING gin(to_tsvector('english', COALESCE(resume_text, '')))
    """)

    # ── Candidate Skills ──────────────────────────────────────────────────
    op.create_table(
        "candidate_skills",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_name", sa.String(255), nullable=False),
        sa.Column("proficiency", sa.Enum("beginner", "intermediate", "advanced", name="proficiency_enum"), server_default="intermediate"),
        sa.Column("years_exp", sa.Integer, server_default="0"),
        sa.Column("embedding", Vector(1536)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.execute("""
        CREATE INDEX idx_candidate_skills_embedding ON candidate_skills
        USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)
    """)

    # ── Candidate Experience ──────────────────────────────────────────────
    op.create_table(
        "candidate_experience",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role_title", sa.String(500)),
        sa.Column("company", sa.String(500)),
        sa.Column("duration_months", sa.Integer, server_default="0"),
        sa.Column("description", sa.Text),
        sa.Column("embedding", Vector(1536)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ── Learning Paths ────────────────────────────────────────────────────
    op.create_table(
        "learning_paths",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("employee_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("manager_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("content", postgresql.JSONB, server_default="{}"),
        sa.Column("status", sa.Enum("in_progress", "completed", "cancelled", name="learning_status_enum"), server_default="in_progress"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ── Succession Plans ──────────────────────────────────────────────────
    op.create_table(
        "succession_plans",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("manager_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(500), nullable=False),
        sa.Column("candidates", postgresql.JSONB, server_default="[]"),
        sa.Column("approved", sa.Boolean, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ── Career Plans ──────────────────────────────────────────────────────
    op.create_table(
        "career_plans",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("employee_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("goals", postgresql.JSONB, server_default="[]"),
        sa.Column("roadmap", postgresql.JSONB, server_default="{}"),
        sa.Column("reflection_count", sa.Integer, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ── Agent Sessions ─────────────────────────────────────────────────────
    op.create_table(
        "agent_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("thread_id", sa.String(255), nullable=False, unique=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("persona", sa.Enum("recruiter", "manager", "employee", name="persona_enum"), nullable=False),
        sa.Column("status", sa.Enum("running", "paused", "completed", "failed", name="session_status_enum"), server_default="running"),
        sa.Column("state_snapshot", postgresql.JSONB, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_sessions_thread_id", "agent_sessions", ["thread_id"])
    op.create_index("idx_sessions_user_status", "agent_sessions", ["user_id", "status"])

    # ── HITL Requests ─────────────────────────────────────────────────────
    op.create_table(
        "hitl_requests",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("agent_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("node_name", sa.String(255), nullable=False),
        sa.Column("prompt", sa.Text),
        sa.Column("payload", postgresql.JSONB, server_default="{}"),
        sa.Column("decision", sa.Enum("pending", "approved", "rejected", name="hitl_decision_enum"), server_default="pending"),
        sa.Column("feedback", sa.Text),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("idx_hitl_session_decision", "hitl_requests", ["session_id", "decision"])

    # ── Audit Logs ────────────────────────────────────────────────────────
    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("agent_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("node_name", sa.String(255), nullable=False),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("payload", postgresql.JSONB, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("idx_audit_session_time", "audit_logs", ["session_id", "created_at"])

    # ── User Memory ───────────────────────────────────────────────────────
    op.create_table(
        "user_memory",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("memory_type", sa.String(100), nullable=False),
        sa.Column("content", postgresql.JSONB, server_default="{}"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("idx_memory_user_type", "user_memory", ["user_id", "memory_type"])


def downgrade() -> None:
    op.drop_table("user_memory")
    op.drop_table("audit_logs")
    op.drop_table("hitl_requests")
    op.drop_table("agent_sessions")
    op.drop_table("career_plans")
    op.drop_table("succession_plans")
    op.drop_table("learning_paths")
    op.drop_table("candidate_experience")
    op.drop_table("candidate_skills")
    op.drop_table("candidates")
    op.drop_table("job_skills")
    op.drop_table("jobs")
    op.drop_table("users")
    op.execute("DROP TYPE IF EXISTS learning_status_enum")
    op.execute("DROP TYPE IF EXISTS job_status_enum")
    op.execute("DROP TYPE IF EXISTS skill_level_enum")
    op.execute("DROP TYPE IF EXISTS proficiency_enum")
    op.execute("DROP TYPE IF EXISTS hitl_decision_enum")
    op.execute("DROP TYPE IF EXISTS session_status_enum")
    op.execute("DROP TYPE IF EXISTS persona_enum")
