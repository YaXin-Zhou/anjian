"""逾期判定逻辑测试。"""
from datetime import date, timedelta
from scripts.overdue_detection import run_overdue_detection
from models.repayment_plan import RepaymentPlan


def test_marks_overdue(session):
    past = date.today() - timedelta(days=5)
    plan = RepaymentPlan(
        case_id=1,
        contract_number="CT001",
        total_installments=1,
        installment_number=1,
        installment_amount=1000.00,
        due_date=past,
        is_active=True,
        payment_status="unpaid",
    )
    session.add(plan)
    session.commit()

    # 手动调用（绕过APScheduler）
    run_overdue_detection()

    session.refresh(plan)
    assert plan.payment_status == "overdue"
    assert plan.overdue_days >= 5


def test_paid_not_affected(session):
    past = date.today() - timedelta(days=10)
    plan = RepaymentPlan(
        case_id=1,
        contract_number="CT002",
        total_installments=1,
        installment_number=1,
        installment_amount=1000.00,
        due_date=past,
        is_active=True,
        payment_status="paid",
    )
    session.add(plan)
    session.commit()

    run_overdue_detection()

    session.refresh(plan)
    assert plan.payment_status == "paid"
    assert plan.overdue_days == 0
