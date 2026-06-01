import uuid

from sqlalchemy import ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.domain.enums import MediaType, ReleaseStatus
from app.models.base import TimestampUpdateMixin, db_enum, new_uuid


class Release(Base, TimestampUpdateMixin):
    __tablename__ = "release"
    __table_args__ = (
        Index("idx_release_status", "status"),
        Index("idx_release_created_by", "created_by"),
        Index("idx_release_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_account.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    source_path: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int | None] = mapped_column(nullable=True)
    media_type: Mapped[MediaType] = mapped_column(db_enum(MediaType), nullable=False)
    status: Mapped[ReleaseStatus] = mapped_column(
        db_enum(ReleaseStatus), default=ReleaseStatus.pending, nullable=False
    )
    nfo_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
