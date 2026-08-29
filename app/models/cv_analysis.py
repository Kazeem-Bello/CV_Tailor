from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import JSONVariant
from app.core.session import Base

if TYPE_CHECKING:
    from app.models.application import Application


class CVAnalysis(Base):
    __tablename__ = "cv_analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    adapted_cv: Mapped[dict] = mapped_column(JSONVariant, nullable=False)
    changes: Mapped[list] = mapped_column(JSONVariant, default=list, nullable=False)
    flags: Mapped[list] = mapped_column(JSONVariant, default=list, nullable=False)
    dimension_scores: Mapped[dict] = mapped_column(JSONVariant, nullable=False)
    total_score: Mapped[int] = mapped_column(Integer, nullable=False)
    projected_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    model_used: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    application: Mapped["Application"] = relationship("Application", back_populates="analysis")
