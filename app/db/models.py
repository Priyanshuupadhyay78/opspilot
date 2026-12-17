import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Merchant(Base):
    __tablename__ = "merchants"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(160), unique=True)
    category: Mapped[str] = mapped_column(String(60))
    region: Mapped[str] = mapped_column(String(60))
    tier: Mapped[str] = mapped_column(String(20))  # basic | growth | enterprise
    account_manager: Mapped[str] = mapped_column(String(120))
    onboarded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    transactions: Mapped[list["Transaction"]] = relationship(back_populates="merchant")
    activities: Mapped[list["MerchantActivity"]] = relationship(
        back_populates="merchant"
    )
    followups: Mapped[list["FollowupDraft"]] = relationship(back_populates="merchant")


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    merchant_id: Mapped[int] = mapped_column(ForeignKey("merchants.id"), index=True)
    amount_minor: Mapped[int] = mapped_column(Integer)  # paise, not rupees
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    status: Mapped[str] = mapped_column(String(20))  # success | failed | refunded
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    merchant: Mapped[Merchant] = relationship(back_populates="transactions")


class MerchantActivity(Base):
    __tablename__ = "merchant_activities"

    id: Mapped[int] = mapped_column(primary_key=True)
    merchant_id: Mapped[int] = mapped_column(ForeignKey("merchants.id"), index=True)
    activity_type: Mapped[str] = mapped_column(
        String(30)
    )  # call | email | meeting | note | agent_followup
    note: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    merchant: Mapped[Merchant] = relationship(back_populates="activities")


class Campaign(Base):
    __tablename__ = "campaigns"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    channel: Mapped[str] = mapped_column(String(20))  # email | sms
    body: Mapped[str] = mapped_column(Text)
    submitted_by: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(
        String(20), default="pending"
    )  # pending | passed | failed | needs_review
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    checks: Mapped[list["CampaignCheck"]] = relationship(back_populates="campaign")


class CampaignCheck(Base):
    __tablename__ = "campaign_checks"

    id: Mapped[int] = mapped_column(primary_key=True)
    campaign_id: Mapped[int] = mapped_column(ForeignKey("campaigns.id"), index=True)
    run_id: Mapped[str | None] = mapped_column(
        ForeignKey("agent_runs.id"), nullable=True
    )
    verdict: Mapped[str] = mapped_column(String(20))  # pass | fail | needs_review
    issues: Mapped[list] = mapped_column(
        JSON, default=list
    )  # [{rule, quote, suggestion}]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    campaign: Mapped[Campaign] = relationship(back_populates="checks")


class FollowupDraft(Base):
    __tablename__ = "followup_drafts"
    __table_args__ = (
        # The database itself refuses a second draft with the same key.
        UniqueConstraint(
            "merchant_id", "idempotency_key", name="uq_followup_idempotency"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    merchant_id: Mapped[int] = mapped_column(ForeignKey("merchants.id"), index=True)
    run_id: Mapped[str | None] = mapped_column(
        ForeignKey("agent_runs.id"), nullable=True
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(120)
    )  # e.g. "followup:42:2025-06-02"
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(20), default="pending_approval"
    )  # pending_approval | approved | rejected | sent
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
    decided_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    merchant: Mapped[Merchant] = relationship(back_populates="followups")


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    agent_name: Mapped[str] = mapped_column(String(60), index=True)
    trigger: Mapped[str] = mapped_column(String(60))  # n8n_schedule | webhook | manual
    status: Mapped[str] = mapped_column(
        String(20), default="running"
    )  # running | success | failed
    prompt_version: Mapped[str] = mapped_column(String(20))
    model: Mapped[str] = mapped_column(String(60))
    input_json: Mapped[dict] = mapped_column(JSON, default=dict)
    output_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    tool_calls: Mapped[list] = mapped_column(JSON, default=list)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(
        Float, default=0.0
    )  # tracking estimate, not billing
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
