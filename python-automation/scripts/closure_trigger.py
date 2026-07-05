"""脚本4: 结案触发 - 每6小时执行
检测所有分期还清的案件，标记为"可结案"并通知。"""
import logging
from datetime import datetime
from database import get_session
from models.case import Case
from models.notification import Notification
from models.user import User

logger = logging.getLogger(__name__)


def run_closure_trigger():
    session = get_session()

    try:
        ready_cases = session.execute(
            """
            SELECT c.id, c.case_number, c.assigned_lawyer_id,
                   stats.total_installments, stats.paid_installments,
                   stats.total_paid, stats.total_plan_amount
            FROM cases c
            JOIN (
                SELECT rp.case_id,
                       COUNT(*) AS total_installments,
                       COUNT(*) FILTER (WHERE rp.payment_status = 'paid') AS paid_installments,
                       COALESCE(SUM(rp.paid_amount), 0) AS total_paid,
                       MAX(rp.total_plan_amount) AS total_plan_amount
                FROM repayment_plans rp
                WHERE rp.is_active = TRUE
                GROUP BY rp.case_id
            ) stats ON stats.case_id = c.id
            WHERE stats.total_installments = stats.paid_installments
              AND stats.total_paid >= stats.total_plan_amount
              AND c.status NOT IN ('closed', 'settled')
              AND c.closure_status IS DISTINCT FROM 'ready_to_close'
            """
        ).fetchall()

        if not ready_cases:
            logger.debug("Closure trigger: no new cases ready to close")
            return

        for row in ready_cases:
            case = session.query(Case).get(row.id)
            case.closure_status = "ready_to_close"
            case.updated_at = datetime.now()

            # 通知主办律师
            if case.assigned_lawyer_id:
                Notification.create(
                    session,
                    user_id=case.assigned_lawyer_id,
                    notification_type="ready_to_close",
                    title="案件可结案",
                    content=(
                        f"案件 {case.case_number}（{case.borrower_name}）"
                        f"所有 {row.total_installments} 期还款已完成，"
                        f"回款总额 {row.total_paid} 元，可申请结案"
                    ),
                    related_case_id=case.id,
                )

            # 通知项目经理
            managers = (
                session.query(User.id)
                .filter(User.role == "project_manager", User.is_active == True)
                .all()
            )
            for (mgr_id,) in managers:
                Notification.create(
                    session,
                    user_id=mgr_id,
                    notification_type="ready_to_close",
                    title="案件可结案",
                    content=(
                        f"案件 {case.case_number}（{case.borrower_name}）"
                        f"还款已完成，待律师发起结案申请"
                    ),
                    related_case_id=case.id,
                )

        session.commit()
        logger.info(f"Closure trigger: {len(ready_cases)} cases marked ready_to_close")

    except Exception:
        session.rollback()
        logger.exception("Closure trigger failed")
        raise
    finally:
        session.close()
