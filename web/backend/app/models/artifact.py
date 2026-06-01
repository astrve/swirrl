import uuid

from sqlalchemy import ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.domain.enums import ArtifactType
from app.models.base import TimestampMixin, db_enum, new_uuid


class Artifact(Base, TimestampMixin):
    __tablename__ = "artifact"
    __table_args__ = (Index("idx_artifact_session", "session_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workflow_session.id", ondelete="CASCADE"),
        nullable=False,
    )
    step_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("step.id", ondelete="SET NULL"),
        nullable=True,
    )
    type: Mapped[ArtifactType] = mapped_column(db_enum(ArtifactType), nullable=False)
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    # Relative path from data_dir — never expose directly in API (serve via download endpoint).
    path: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    checksum_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
