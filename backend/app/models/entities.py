"""Database models. One local user for the MVP (id=1); schema keeps user_id FKs so
multi-user support and a PostgreSQL migration need no redesign."""
from datetime import datetime, date

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), default="")
    email: Mapped[str] = mapped_column(String(200), default="")
    college: Mapped[str] = mapped_column(String(200), default="")
    education: Mapped[list] = mapped_column(JSON, default=list)
    skills: Mapped[list] = mapped_column(JSON, default=list)
    experience: Mapped[list] = mapped_column(JSON, default=list)
    projects: Mapped[list] = mapped_column(JSON, default=list)
    interests: Mapped[list] = mapped_column(JSON, default=list)
    career_goals: Mapped[str] = mapped_column(Text, default="")
    preferred_domains: Mapped[list] = mapped_column(JSON, default=list)
    preferred_locations: Mapped[list] = mapped_column(JSON, default=list)
    resume_text: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class Startup(Base):
    __tablename__ = "startups"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    domain: Mapped[str] = mapped_column(String(80))
    location: Mapped[str] = mapped_column(String(120), default="")
    stage: Mapped[str | None] = mapped_column(String(60), nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")
    website: Mapped[str] = mapped_column(String(300), default="")
    tags: Mapped[list] = mapped_column(JSON, default=list)
    source_urls: Mapped[list] = mapped_column(JSON, default=list)
    # field_status maps field name -> verified | listed | inferred | unknown
    field_status: Mapped[dict] = mapped_column(JSON, default=dict)
    # verified = checked against public sources in the dataset; unverified = not source-checked yet
    verification_status: Mapped[str] = mapped_column(String(20), default="unverified")
    last_checked: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    founders: Mapped[list["Founder"]] = relationship(back_populates="startup", cascade="all, delete-orphan")


class Founder(Base):
    __tablename__ = "founders"
    id: Mapped[int] = mapped_column(primary_key=True)
    startup_id: Mapped[int] = mapped_column(ForeignKey("startups.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(120))
    designation: Mapped[str] = mapped_column(String(120), default="Founder")
    bio: Mapped[str] = mapped_column(Text, default="")
    experience: Mapped[list] = mapped_column(JSON, default=list)
    education: Mapped[list] = mapped_column(JSON, default=list)
    skills: Mapped[list] = mapped_column(JSON, default=list)
    linkedin_url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    public_email: Mapped[str | None] = mapped_column(String(200), nullable=True)
    email_status: Mapped[str] = mapped_column(String(30), default="unknown")
    source_urls: Mapped[list] = mapped_column(JSON, default=list)
    field_status: Mapped[dict] = mapped_column(JSON, default=dict)
    verification_status: Mapped[str] = mapped_column(String(20), default="unverified")
    last_checked: Mapped[date | None] = mapped_column(Date, nullable=True)
    startup: Mapped[Startup] = relationship(back_populates="founders")
    sources: Mapped[list["FounderSource"]] = relationship(back_populates="founder", cascade="all, delete-orphan")


class FounderSource(Base):
    """A public page that supports facts about a founder (name, role, education, LinkedIn link...)."""
    __tablename__ = "founder_sources"
    __table_args__ = (UniqueConstraint("founder_id", "url"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"))
    url: Mapped[str] = mapped_column(String(500))
    title: Mapped[str] = mapped_column(String(300), default="")
    publisher: Mapped[str] = mapped_column(String(120), default="")
    supports: Mapped[str] = mapped_column(String(300), default="")
    accessed_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    founder: Mapped[Founder] = relationship(back_populates="sources")


class SavedFounder(Base):
    __tablename__ = "saved_founders"
    __table_args__ = (UniqueConstraint("user_id", "founder_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user_profiles.id", ondelete="CASCADE"), default=1)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"))
    saved_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    founder: Mapped[Founder] = relationship()


class EmailDraft(Base):
    __tablename__ = "email_drafts"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user_profiles.id", ondelete="CASCADE"), default=1)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"))
    subject: Mapped[str] = mapped_column(String(300), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    facts_used: Mapped[list] = mapped_column(JSON, default=list)
    generator: Mapped[str] = mapped_column(String(40), default="template")
    recipient: Mapped[str] = mapped_column(String(200), default="")  # always the user's own address
    test_send_status: Mapped[str] = mapped_column(String(20), default="none")  # none | simulated | sent | failed
    test_sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    test_send_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    founder: Mapped[Founder] = relationship()


OUTREACH_STATUSES = ["draft", "ready_for_review", "test_sent", "follow_up_due", "replied", "closed"]


class OutreachRecord(Base):
    __tablename__ = "outreach_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user_profiles.id", ondelete="CASCADE"), default=1)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"))
    draft_id: Mapped[int | None] = mapped_column(ForeignKey("email_drafts.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="draft")
    send_mode: Mapped[str | None] = mapped_column(String(20), nullable=True)  # smtp_test | simulated
    notes: Mapped[str] = mapped_column(Text, default="")
    next_follow_up: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_activity: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    created_at: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now(), nullable=True)
    reply_recorded_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # set only by the user, manually
    founder: Mapped[Founder] = relationship()
    draft: Mapped["EmailDraft | None"] = relationship(foreign_keys=[draft_id])


class OutreachEvent(Base):
    """Append-only activity log that feeds the tracker history and the Overview's recent activity."""
    __tablename__ = "outreach_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    outreach_id: Mapped[int | None] = mapped_column(ForeignKey("outreach_records.id", ondelete="SET NULL"), nullable=True)
    kind: Mapped[str] = mapped_column(String(30))
    text: Mapped[str] = mapped_column(String(300))
    at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
