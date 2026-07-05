"""回款自动匹配逻辑。
策略：找到同一合同号活跃方案中，最早到期且未还清的那一期。"""
import logging
from database import get_session
from models.repayment_plan import RepaymentPlan

logger = logging.getLogger(__name__)


def suggest_installment(session, contract_number: str, payment_amount: float):
    """为回款自动匹配最早到期且未还清的分期。

    Args:
        session: 数据库会话
        contract_number: 合同号
        payment_amount: 回款金额

    Returns:
        RepaymentPlan or None: 匹配到的分期，无匹配返回None
    """
    candidates = (
        session.query(RepaymentPlan)
        .filter(
            RepaymentPlan.contract_number == contract_number,
            RepaymentPlan.is_active == True,
            RepaymentPlan.payment_status.in_(["unpaid", "partial", "overdue"]),
            RepaymentPlan.installment_amount > RepaymentPlan.paid_amount,
        )
        .order_by(RepaymentPlan.due_date.asc())
        .all()
    )

    if not candidates:
        logger.warning(f"No unpaid installment found for contract {contract_number}")
        return None

    # 返回最早到期且仍有余额的分期
    matched = candidates[0]
    remaining = float(matched.installment_amount) - float(matched.paid_amount)
    logger.info(
        f"Auto-matched payment {payment_amount} to contract {contract_number}, "
        f"installment #{matched.installment_number} (due {matched.due_date}, "
        f"remaining {remaining})"
    )
    return matched
