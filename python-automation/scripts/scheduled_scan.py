"""脚本1: 定时扫描 - 每日8:00执行
扫描今日到期、已逾期、未来7天到期的分期，生成通知记录。"""
import logging
from datetime import date, timedelta
from database import get_session
from models.repayment_plan import RepaymentPlan
from models.case import Case
from models.notification import Notification
from models.user import User
from sqlalchemy import and_

logger = logging.getLogger(__name__)


def run_scheduled_scan():
    today = date.today()
    next_week = today + timedelta(days=7)
    session = get_session()

    try:
        # 1. 今日到期
        due_today = (
            session.query(RepaymentPlan)
            .join(Case, RepaymentPlan.case_id == Case.id)
            .filter(
                RepaymentPlan.is_active == True,
                RepaymentPlan.due_date == today,
                RepaymentPlan.payment_status.in_(["unpaid", "partial", "overdue"]),
            )
            .all()
        )
        for plan in due_today:
            _notify_lawyer_and_manager(
                session, plan,
                notification_type="due_today",
                title="今日到期提醒",
                content=f"案件 {plan.case.case_number}（{plan.case.borrower_name}）第{plan.installment_number}/{plan.total_installments}期今日到期，金额 {plan.installment_amount} 元",
            )

        # 2. 已逾期
        overdue = (
            session.query(RepaymentPlan)
            .join(Case, RepaymentPlan.case_id == Case.id)
            .filter(
                RepaymentPlan.is_active == True,
                RepaymentPlan.due_date < today,
                RepaymentPlan.payment_status.in_(["unpaid", "partial", "overdue"]),
            )
            .all()
        )
        for plan in overdue:
            overdue_days = (today - plan.due_date).days
            _notify_lawyer_and_manager(
                session, plan,
                notification_type="overdue",
                title="逾期提醒",
                content=f"案件 {plan.case.case_number}（{plan.case.borrower_name}）第{plan.installment_number}期已逾期{overdue_days}天，金额 {plan.installment_amount} 元",
            )

        # 3. 未来7天到期
        upcoming = (
            session.query(RepaymentPlan)
            .join(Case, RepaymentPlan.case_id == Case.id)
            .filter(
                RepaymentPlan.is_active == True,
                RepaymentPlan.due_date > today,
                RepaymentPlan.due_date <= next_week,
                RepaymentPlan.payment_status.in_(["unpaid", "partial"]),
            )
            .all()
        )
        for plan in upcoming:
            days_left = (plan.due_date - today).days
            _notify_lawyer_and_manager(
                session, plan,
                notification_type="upcoming",
                title="即将到期提醒",
                content=f"案件 {plan.case.case_number}（{plan.case.borrower_name}）第{plan.installment_number}期将于{days_left}天后到期，金额 {plan.installment_amount} 元",
            )

        session.commit()
        logger.info(
            f"Scan complete: {len(due_today)} due today, "
            f"{len(overdue)} overdue, {len(upcoming)} upcoming"
        )

    except Exception:
        session.rollback()
        logger.exception("Scheduled scan failed")
        raise
    finally:
        session.close()


def _notify_lawyer_and_manager(session, plan, notification_type, title, content):
    """通知主办律师和所有项目经理"""
    notified = set()

    # 通知主办律师
    case = plan.case
    if case and case.assigned_lawyer_id and case.assigned_lawyer_id not in notified:
        Notification.create(
            session,
            user_id=case.assigned_lawyer_id,
            notification_type=notification_type,
            title=title,
            content=content,
            related_case_id=case.id,
            related_plan_id=plan.id,
        )
        notified.add(case.assigned_lawyer_id)

    # 通知所有项目经理
    managers = (
        session.query(User.id)
        .filter(User.role == "project_manager", User.is_active == True)
        .all()
    )
    for (mgr_id,) in managers:
        if mgr_id not in notified:
            Notification.create(
                session,
                user_id=mgr_id,
                notification_type=notification_type,
                title=title,
                content=content,
                related_case_id=case.id if case else None,
                related_plan_id=plan.id,
            )
            notified.add(mgr_id)
