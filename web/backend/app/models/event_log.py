import uuid
from typing import Any

from sqlalchemy import JSON, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.domain.enums import EventLogLevel
from app.models.base import TimestampMixin, db_enum, new_uuid


class EventLog(Base, TimestampMixin):
    __tablename__ = "event_log"
    __table_args__ = (
        Index("idx_event_log_created", "created_at"),
        Index("idx_event_log_level", "level", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    level: Mapped[EventLogLevel] = mapped_column(db_enum(EventLogLevel), nullable=False)
    source: Mapped[str] = mapped_column(String(128), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    context: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
