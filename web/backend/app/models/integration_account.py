import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, LargeBinary, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.domain.enums import IntegrationAccountType
from app.models.base import TimestampUpdateMixin, db_enum, new_uuid


class IntegrationAccount(Base, TimestampUpdateMixin):
    __tablename__ = "integration_account"
    __table_args__ = (Index("idx_integration_owner_type", "owner_id", "type"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_account.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[IntegrationAccountType] = mapped_column(
        db_enum(IntegrationAccountType), nullable=False
    )
    # AES-256-GCM envelope: nonce (12 bytes) || ciphertext || tag (16 bytes)
    # Never expose in API responses or logs.
    config_encrypted: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    key_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_tested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_test_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
