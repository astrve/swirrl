import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import DateTime
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column


def db_enum(enum_cls: type[StrEnum]) -> SAEnum:
    """Create a SQLAlchemy Enum column type from a StrEnum.

    Values stored in DB are the string values (not Python names).
    Portable: native_enum=False uses VARCHAR + CHECK constraint on all DBs.
    """
    return SAEnum(
        enum_cls,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
        values_callable=lambda e: [m.value for m in e],
    )


class TimestampMixin:
    """Append-only entities — created_at only."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )


class TimestampUpdateMixin(TimestampMixin):
    """Mutable entities — created_at + updated_at."""

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


def new_uuid() -> uuid.UUID:
    return uuid.uuid4()
