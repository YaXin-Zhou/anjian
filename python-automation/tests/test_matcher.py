"""回款匹配逻辑测试。"""
from datetime import date, timedelta
from matcher.payment_matcher import suggest_installment
from models.repayment_plan import RepaymentPlan


def test_suggest_earliest_unpaid(session):
    today = date.today()
    # 创建3期还款方案
    plans = [
        RepaymentPlan(
            case_id=1,
            contract_number="CT001",
            total_installments=3,
            installment_number=i,
            installment_amount=1000.00,
            due_date=today + timedelta(days=i * 30),
            is_active=True,
            payment_status="unpaid",
        )
        for i in range(1, 4)
    ]
    for p in plans:
        session.add(p)
    session.commit()

    result = suggest_installment(session, "CT001", 500.00)
    assert result is not None
    assert result.installment_number == 1  # 最早到期的


def test_suggest_partially_paid(session):
    today = date.today()
    plans = [
        RepaymentPlan(
            case_id=1,
            contract_number="CT002",
            total_installments=2,
            installment_number=1,
            installment_amount=1000.00,
            due_date=today,
            is_active=True,
            payment_status="partial",
            paid_amount=600.00,
        ),
        RepaymentPlan(
            case_id=1,
            contract_number="CT002",
            total_installments=2,
            installment_number=2,
            installment_amount=1000.00,
            due_date=today + timedelta(days=30),
            is_active=True,
            payment_status="unpaid",
        ),
    ]
    for p in plans:
        session.add(p)
    session.commit()

    result = suggest_installment(session, "CT002", 400.00)
    assert result is not None
    assert result.installment_number == 1  # 仍有余额的第一期


def test_suggest_none_when_all_paid(session):
    today = date.today()
    plan = RepaymentPlan(
        case_id=1,
        contract_number="CT003",
        total_installments=1,
        installment_number=1,
        installment_amount=1000.00,
        due_date=today,
        is_active=True,
        payment_status="paid",
        paid_amount=1000.00,
    )
    session.add(plan)
    session.commit()

    result = suggest_installment(session, "CT003", 500.00)
    assert result is None  # 已还清，无匹配


def test_suggest_inactive_skipped(session):
    today = date.today()
    plans = [
        RepaymentPlan(
            case_id=1,
            contract_number="CT004",
            total_installments=2,
            installment_number=1,
            installment_amount=1000.00,
            due_date=today,
            is_active=False,  # 已失效
            payment_status="unpaid",
        ),
        RepaymentPlan(
            case_id=1,
            contract_number="CT004",
            total_installments=2,
            installment_number=1,
            installment_amount=1000.00,
            due_date=today,
            is_active=True,
            payment_status="unpaid",
        ),
    ]
    for p in plans:
        session.add(p)
    session.commit()

    result = suggest_installment(session, "CT004", 500.00)
    assert result is not None
    assert result.is_active is True  # 只匹配活跃方案
