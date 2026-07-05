from sqlalchemy import (
    Column, Integer, String, Boolean, Date, DateTime,
    DECIMAL, Text, ForeignKey,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class RepaymentPlan(Base):
    __tablename__ = "repayment_plans"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    contract_number = Column(String(100), nullable=False)
    plan_version = Column(Integer, default=1)
    total_installments = Column(Integer, nullable=False)
    total_plan_amount = Column(DECIMAL(15, 2))
    installment_number = Column(Integer, nullable=False)
    installment_amount = Column(DECIMAL(15, 2), nullable=False)
    due_date = Column(Date, nullable=False)
    plan_source_type = Column(String(50))
    linked_document_path = Column(String(500))
    is_active = Column(Boolean, default=True)
    paid_amount = Column(DECIMAL(15, 2), default=0.00)
    overdue_days = Column(Integer, default=0)
    payment_status = Column(String(30), default="unpaid")
    created_by = Column(Integer, ForeignKey("users.id"))
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    case = relationship("Case", foreign_keys=[case_id])
