from sqlalchemy import (
    Column, Integer, String, Boolean, Date, DateTime,
    DECIMAL, Text, ForeignKey,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Case(Base):
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, index=True)
    case_number = Column(String(50), unique=True, nullable=False)
    borrower_name = Column(String(100), nullable=False)
    borrower_id_number = Column(String(18), nullable=False)
    borrower_phone = Column(String(20))
    province = Column(String(50))
    city = Column(String(50))
    contract_number = Column(String(100))
    loan_principal = Column(DECIMAL(15, 2))
    remaining_principal = Column(DECIMAL(15, 2))
    remaining_interest = Column(DECIMAL(15, 2))
    assigned_lawyer_id = Column(Integer, ForeignKey("users.id"))
    status = Column(String(30), default="new")
    client_name = Column(String(100))
    batch_number = Column(String(50))
    business_type = Column(String(50))
    filing_date = Column(Date)
    court_id = Column(Integer, ForeignKey("court_directory.id"))
    case_filing_status = Column(String(30), default="not_filed")
    filing_uploaded = Column(Boolean, default=False)
    closure_date = Column(Date)
    closure_status = Column(String(30))
    notes = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    assigned_lawyer = relationship("User", foreign_keys=[assigned_lawyer_id])
    court = relationship("CourtDirectory", foreign_keys=[court_id])
