import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.domain.enums import BatchRunStatus, OnItemFailure
from app.models.base import TimestampUpdateMixin, db_enum, new_uuid


class BatchRun(Base, TimestampUpdateMixin):
    __tablename__ = "batch_run"
    __table_args__ = (
        Index("idx_batch_run_created_by", "created_by"),
        Index("idx_batch_run_status", "status"),
        Index("idx_batch_run_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_account.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[BatchRunStatus] = mapped_column(
        db_enum(BatchRunStatus), default=BatchRunStatus.pending, nullable=False
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("profile.id", ondelete="SET NULL"),
        nullable=True,
    )
    on_item_failure: Mapped[OnItemFailure] = mapped_column(
        db_enum(OnItemFailure), default=OnItemFailure.continue_, nullable=False
    )
    concurrency: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
