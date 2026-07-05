"""脚本3: 方案覆盖 - 每小时执行
数据库触发器已自动处理方案失效，此脚本为一致性检查。
检查是否有同一合同号下多个活跃方案，如有则仅保留最新的。"""
import logging
from database import get_session
from models.repayment_plan import RepaymentPlan
from sqlalchemy import func

logger = logging.getLogger(__name__)


def run_plan_override():
    session = get_session()

    try:
        # 查找同一合同号下有多个活跃方案的异常情况
        duplicates = (
            session.query(
                RepaymentPlan.contract_number,
                func.count(RepaymentPlan.id).label("active_count"),
            )
            .filter(RepaymentPlan.is_active == True)
            .group_by(RepaymentPlan.contract_number)
            .having(func.count(RepaymentPlan.id) > 1)
            .all()
        )

        fixed = 0
        for contract_number, count in duplicates:
            # 按创建时间降序，保留最新的
            plans = (
                session.query(RepaymentPlan)
                .filter(
                    RepaymentPlan.contract_number == contract_number,
                    RepaymentPlan.is_active == True,
                )
                .order_by(RepaymentPlan.created_at.desc())
                .all()
            )

            latest = plans[0]
            for plan in plans[1:]:
                plan.is_active = False
                fixed += 1

            logger.info(
                f"Plan override: contract {contract_number}, "
                f"kept version {latest.plan_version}, deactivated {len(plans) - 1} old plans"
            )

        if fixed > 0:
            session.commit()
            logger.info(f"Plan override consistency check: {fixed} plans deactivated")
        else:
            logger.debug("Plan override: no inconsistencies found")

    except Exception:
        session.rollback()
        logger.exception("Plan override check failed")
        raise
    finally:
        session.close()
