from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime,
    Text, ForeignKey,
)
from sqlalchemy.sql import func
from database import Base


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    notification_type = Column(String(50))
    title = Column(String(200))
    content = Column(Text)
    related_case_id = Column(Integer, ForeignKey("cases.id"))
    related_plan_id = Column(Integer, ForeignKey("repayment_plans.id"))
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    @staticmethod
    def create(session, **kwargs):
        notif = Notification(**kwargs)
        session.add(notif)
        return notif
