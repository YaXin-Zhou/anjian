"""结案触发逻辑测试。"""
from datetime import date, timedelta
from scripts.closure_trigger import run_closure_trigger
from models.repayment_plan import RepaymentPlan
from models.case import Case


def test_marks_ready_to_close(session):
    case = Case(
        case_number="CASE-001",
        borrower_name="测试",
        borrower_id_number="110101199001011234",
        contract_number="CT001",
        status="repaying",
    )
    session.add(case)
    session.flush()

    today = date.today()
    plan = RepaymentPlan(
        case_id=case.id,
        contract_number="CT001",
        total_installments=1,
        total_plan_amount=1000.00,
        installment_number=1,
        installment_amount=1000.00,
        due_date=today,
        is_active=True,
        payment_status="paid",
        paid_amount=1000.00,
    )
    session.add(plan)
    session.commit()

    run_closure_trigger()

    session.refresh(case)
    assert case.closure_status == "ready_to_close"
