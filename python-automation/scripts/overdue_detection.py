"""脚本2: 逾期判定 - 每3小时执行
计算逾期天数，更新分期状态为overdue。"""
import logging
from datetime import date
from database import get_session
from models.repayment_plan import RepaymentPlan

logger = logging.getLogger(__name__)


def run_overdue_detection():
    today = date.today()
    session = get_session()

    try:
        overdue_plans = (
            session.query(RepaymentPlan)
            .filter(
                RepaymentPlan.is_active == True,
                RepaymentPlan.due_date < today,
                RepaymentPlan.payment_status.in_(["unpaid", "partial", "overdue"]),
            )
            .all()
        )

        updated = 0
        for plan in overdue_plans:
            days = (today - plan.due_date).days
            if plan.overdue_days != days or plan.payment_status != "overdue":
                plan.overdue_days = days
                plan.payment_status = "overdue"
                updated += 1

        session.commit()
        logger.info(
            f"Overdue detection: {len(overdue_plans)} overdue, {updated} updated"
        )

    except Exception:
        session.rollback()
        logger.exception("Overdue detection failed")
        raise
    finally:
        session.close()
