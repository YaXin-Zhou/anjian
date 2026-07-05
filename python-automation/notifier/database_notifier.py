"""数据库通知：直接写入notifications表，用户在NocoDB中查看。"""
import logging
from database import get_session
from models.notification import Notification

logger = logging.getLogger(__name__)


def create_notification(
    user_id: int,
    notification_type: str,
    title: str,
    content: str,
    related_case_id: int = None,
    related_plan_id: int = None,
):
    session = get_session()
    try:
        Notification.create(
            session,
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            content=content,
            related_case_id=related_case_id,
            related_plan_id=related_plan_id,
        )
        session.commit()
        logger.debug(f"Notification created: {title} -> user {user_id}")
    except Exception:
        session.rollback()
        logger.exception("Failed to create notification")
        raise
    finally:
        session.close()
