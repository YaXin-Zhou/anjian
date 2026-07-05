from sqlalchemy import (
    Column, Integer, String, Boolean, Date, DateTime,
    Text, ForeignKey,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class CourtFeedback(Base):
    __tablename__ = "court_feedback"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    feedback_type = Column(String(50), nullable=False)
    feedback_content = Column(Text)
    feedback_date = Column(Date, default=func.current_date())
    claimed_by = Column(Integer, ForeignKey("users.id"))
    claimed_at = Column(DateTime(timezone=True))
    status = Column(String(30), default="unclaimed")
    need_mailing = Column(Boolean, default=False)
    mailing_status = Column(String(30))
    mailing_date = Column(Date)
    mailing_confirmed_by = Column(Integer, ForeignKey("users.id"))
    resolution_notes = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    case = relationship("Case", foreign_keys=[case_id])
