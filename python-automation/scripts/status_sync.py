"""脚本5: 状态同步 - 每小时执行
根据还款/方案状态同步案件状态。"""
import logging
from database import get_session
from models.case import Case

logger = logging.getLogger(__name__)

STATUS_TRANSITIONS = {
    # (当前案件状态, 条件) -> 新状态 的映射由业务逻辑动态判断
}


def run_status_sync():
    session = get_session()

    try:
        # 1. 将所有分期全部还清的repaying案件标记
        repaying_cases = (
            session.query(Case)
            .filter(Case.status == "repaying")
            .all()
        )

        updated = 0
        for case in repaying_cases:
            all_paid = session.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    COUNT(*) FILTER (WHERE payment_status = 'paid') AS paid
                FROM repayment_plans
                WHERE case_id = :case_id AND is_active = TRUE
                """,
                {"case_id": case.id},
            ).fetchone()

            if all_paid and all_paid.total > 0 and all_paid.total == all_paid.paid:
                # 所有分期已还清，closure_trigger会处理可结案标记
                # 此处仅确保状态一致
                pass

        # 2. 将有活跃还款方案的案件从 filed/court_accepted 转为 repaying
        cases_with_plans = session.execute(
            """
            SELECT DISTINCT c.id
            FROM cases c
            JOIN repayment_plans rp ON rp.case_id = c.id AND rp.is_active = TRUE
            WHERE c.status IN ('filed', 'court_accepted')
            """
        ).fetchall()

        for (case_id,) in cases_with_plans:
            case = session.query(Case).get(case_id)
            if case:
                case.status = "repaying"
                updated += 1

        # 3. 立案上传标记同步
        filed_cases = (
            session.query(Case)
            .filter(
                Case.filing_uploaded == True,
                Case.case_filing_status == "not_filed",
            )
            .all()
        )
        for case in filed_cases:
            case.case_filing_status = "filed"
            if case.status == "new":
                case.status = "filed"
            updated += 1

        if updated > 0:
            session.commit()
            logger.info(f"Status sync: {updated} cases updated")
        else:
            logger.debug("Status sync: no changes needed")

    except Exception:
        session.rollback()
        logger.exception("Status sync failed")
        raise
    finally:
        session.close()
