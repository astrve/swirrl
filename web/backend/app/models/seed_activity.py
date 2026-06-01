import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.domain.enums import SeedStatus
from app.models.base import TimestampUpdateMixin, db_enum, new_uuid


class SeedActivity(Base, TimestampUpdateMixin):
    __tablename__ = "seed_activity"
    __table_args__ = (
        UniqueConstraint(
            "release_id", "integration_id", "torrent_hash", name="uq_seed_activity_key"
        ),
        Index("idx_seed_activity_release", "release_id"),
        Index("idx_seed_activity_integration", "integration_id"),
        Index("idx_seed_activity_status", "status"),
        Index("idx_seed_activity_last_seen", "last_seen_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    release_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("release.id", ondelete="CASCADE"),
        nullable=False,
    )
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workflow_session.id", ondelete="SET NULL"),
        nullable=True,
    )
    integration_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("integration_account.id", ondelete="CASCADE"),
        nullable=False,
    )
    torrent_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    tracker_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[SeedStatus] = mapped_column(
        db_enum(SeedStatus), default=SeedStatus.unknown, nullable=False
    )
    ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    uploaded_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    downloaded_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    num_seeds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    num_leechers: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
