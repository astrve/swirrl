import uuid

from sqlalchemy import ForeignKey, Index, Integer, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.domain.enums import BatchItemStatus
from app.models.base import TimestampUpdateMixin, db_enum, new_uuid


class BatchItem(Base, TimestampUpdateMixin):
    __tablename__ = "batch_item"
    __table_args__ = (
        UniqueConstraint("batch_run_id", "order", name="uq_batch_item_run_order"),
        UniqueConstraint("batch_run_id", "release_id", name="uq_batch_item_run_release"),
        Index("idx_batch_item_batch_run", "batch_run_id"),
        Index("idx_batch_item_release", "release_id"),
        Index("idx_batch_item_status", "batch_run_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    batch_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("batch_run.id", ondelete="CASCADE"),
        nullable=False,
    )
    release_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("release.id", ondelete="RESTRICT"),
        nullable=False,
    )
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workflow_session.id", ondelete="SET NULL"),
        nullable=True,
    )
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("profile.id", ondelete="SET NULL"),
        nullable=True,
    )
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[BatchItemStatus] = mapped_column(
        db_enum(BatchItemStatus), default=BatchItemStatus.pending, nullable=False
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
