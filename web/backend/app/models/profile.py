import uuid
from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Index, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import TimestampUpdateMixin, new_uuid


class Profile(Base, TimestampUpdateMixin):
    __tablename__ = "profile"
    __table_args__ = (
        UniqueConstraint("owner_id", "name", name="uq_profile_owner_name"),
        Index("idx_profile_owner", "owner_id"),
        # Partial unique index uq_profile_default_per_user added in migration (not capturable here)
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_account.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    steps_config: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    notification_config: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
