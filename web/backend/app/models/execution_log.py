import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.domain.enums import LogStream
from app.models.base import db_enum, new_uuid


class ExecutionLog(Base):
    __tablename__ = "execution_log"
    __table_args__ = (
        Index("idx_exec_log_execution", "execution_id"),
        Index("idx_exec_log_timestamp", "timestamp"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    execution_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("execution.id", ondelete="CASCADE"),
        nullable=False,
    )
    stream: Mapped[LogStream] = mapped_column(db_enum(LogStream), nullable=False)
    line: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
