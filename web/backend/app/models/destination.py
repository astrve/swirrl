import uuid

from sqlalchemy import Boolean, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.domain.enums import DestinationType
from app.models.base import TimestampMixin, db_enum, new_uuid


class Destination(Base, TimestampMixin):
    __tablename__ = "destination"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_account.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[DestinationType] = mapped_column(db_enum(DestinationType), nullable=False)
    rclone_remote: Mapped[str | None] = mapped_column(String(255), nullable=True)
    base_path: Mapped[str] = mapped_column(String(4096), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
