from sqlalchemy import (
    Column, Integer, String, Date, DateTime,
    DECIMAL, Text, ForeignKey,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    contract_number = Column(String(100), nullable=False)
    payment_amount = Column(DECIMAL(15, 2), nullable=False)
    payment_date = Column(Date, nullable=False)
    payment_method = Column(String(50))
    matched_installment_id = Column(Integer, ForeignKey("repayment_plans.id"))
    matched_by = Column(String(30), default="auto")
    screenshot_path = Column(String(500))
    status = Column(String(30), default="pending")
    confirmed_by = Column(Integer, ForeignKey("users.id"))
    confirmed_at = Column(DateTime(timezone=True))
    corrected_by = Column(Integer, ForeignKey("users.id"))
    corrected_at = Column(DateTime(timezone=True))
    correction_reason = Column(Text)
    entered_by = Column(Integer, ForeignKey("users.id"))
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    case = relationship("Case", foreign_keys=[case_id])
    matched_installment = relationship("RepaymentPlan", foreign_keys=[matched_installment_id])
