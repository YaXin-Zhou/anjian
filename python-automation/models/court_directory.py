from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime,
    Text, ForeignKey,
)
from sqlalchemy.sql import func
from database import Base


class CourtDirectory(Base):
    __tablename__ = "court_directory"

    id = Column(Integer, primary_key=True, index=True)
    province = Column(String(50))
    city = Column(String(50))
    district = Column(String(50))
    court_name = Column(String(200), nullable=False)
    court_code = Column(String(50))
    court_level = Column(String(30))
    court_address = Column(Text)
    court_phone = Column(String(50))
    is_sub_court = Column(Boolean, default=False)
    parent_court_id = Column(Integer, ForeignKey("court_directory.id"))
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CourtContact(Base):
    __tablename__ = "court_contacts"

    id = Column(Integer, primary_key=True, index=True)
    court_id = Column(Integer, ForeignKey("court_directory.id", ondelete="CASCADE"), nullable=False)
    contact_name = Column(String(100))
    contact_title = Column(String(100))
    contact_phone = Column(String(50))
    contact_email = Column(String(100))
    is_primary = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
