from datetime import datetime, timezone
from typing import TYPE_CHECKING, List

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.session import Base
from app.schemas.application_schema import ApplicationStatus

if TYPE_CHECKING:
    from app.models.cover_letter import CoverLetter
    from app.models.cv_analysis import CVAnalysis
    from app.models.document import Document
    from app.models.gap import Gap
    from app.models.user import User


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    employer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ApplicationStatus] = mapped_column(
        Enum(ApplicationStatus), default=ApplicationStatus.draft, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user: Mapped["User"] = relationship("User", back_populates="applications")
    analysis: Mapped["CVAnalysis | None"] = relationship(
        "CVAnalysis", back_populates="application", cascade="all, delete-orphan", uselist=False
    )
    gaps: Mapped[List["Gap"]] = relationship(
        "Gap", back_populates="application", cascade="all, delete-orphan"
    )
    cover_letter: Mapped["CoverLetter | None"] = relationship(
        "CoverLetter", back_populates="application", cascade="all, delete-orphan", uselist=False
    )
    documents: Mapped[List["Document"]] = relationship(
        "Document", back_populates="application", cascade="all, delete-orphan"
    )
