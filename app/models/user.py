from datetime import UTC, datetime
from uuid import UUID, uuid4
from sqlalchemy import Boolean, DateTime, String, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('customer', 'admin')", name="ck_users_role"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key = True,
        default=uuid4
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True
    )

    username: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default= True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable= False,
        default=lambda: datetime.now(UTC)
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="customer",
        server_default="customer",
    )