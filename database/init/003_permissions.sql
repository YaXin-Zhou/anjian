-- ============================================================
-- 003_permissions.sql - 权限和安全函数
-- ============================================================

BEGIN;

-- ============================================================
-- 确认回款（仅项目经理）
-- ============================================================
CREATE OR REPLACE FUNCTION confirm_payment(
    p_payment_id INTEGER,
    p_user_id INTEGER
)
RETURNS TABLE(success BOOLEAN, message TEXT) AS $$
DECLARE
    v_role VARCHAR(30);
    v_status VARCHAR(30);
BEGIN
    SELECT role INTO v_role FROM users WHERE id = p_user_id;

    IF v_role IS NULL THEN
        RETURN QUERY SELECT FALSE, '用户不存在';
        RETURN;
    END IF;

    IF v_role != 'project_manager' THEN
        RETURN QUERY SELECT FALSE, '仅项目经理可确认回款';
        RETURN;
    END IF;

    SELECT status INTO v_status FROM payments WHERE id = p_payment_id;

    IF v_status IS NULL THEN
        RETURN QUERY SELECT FALSE, '回款记录不存在';
        RETURN;
    END IF;

    IF v_status != 'pending' THEN
        RETURN QUERY SELECT FALSE, '仅待确认状态的回款可确认';
        RETURN;
    END IF;

    UPDATE payments
    SET status = 'confirmed',
        confirmed_by = p_user_id,
        confirmed_at = NOW(),
        updated_at = NOW()
    WHERE id = p_payment_id;

    RETURN QUERY SELECT TRUE, '回款已确认';
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- ============================================================
-- 冲销回款（仅项目经理，且回款已确认）
-- ============================================================
CREATE OR REPLACE FUNCTION cancel_payment(
    p_payment_id INTEGER,
    p_user_id INTEGER,
    p_reason TEXT
)
RETURNS TABLE(success BOOLEAN, message TEXT) AS $$
DECLARE
    v_role VARCHAR(30);
    v_status VARCHAR(30);
    v_installment_id INTEGER;
    v_amount DECIMAL(15,2);
BEGIN
    SELECT role INTO v_role FROM users WHERE id = p_user_id;

    IF v_role != 'project_manager' THEN
        RETURN QUERY SELECT FALSE, '仅项目经理可冲销回款';
        RETURN;
    END IF;

    SELECT status, matched_installment_id, payment_amount
    INTO v_status, v_installment_id, v_amount
    FROM payments WHERE id = p_payment_id;

    IF v_status IS NULL THEN
        RETURN QUERY SELECT FALSE, '回款记录不存在';
        RETURN;
    END IF;

    IF v_status != 'confirmed' THEN
        RETURN QUERY SELECT FALSE, '仅已确认的回款可冲销';
        RETURN;
    END IF;

    -- 回退还款方案的已付金额
    IF v_installment_id IS NOT NULL THEN
        UPDATE repayment_plans
        SET paid_amount = GREATEST(0, paid_amount - v_amount),
            payment_status = CASE
                WHEN paid_amount - v_amount <= 0 THEN 'unpaid'
                WHEN paid_amount - v_amount >= installment_amount THEN 'paid'
                ELSE 'partial'
            END,
            updated_at = NOW()
        WHERE id = v_installment_id;
    END IF;

    UPDATE payments
    SET status = 'cancelled',
        corrected_by = p_user_id,
        corrected_at = NOW(),
        correction_reason = p_reason,
        updated_at = NOW()
    WHERE id = p_payment_id;

    RETURN QUERY SELECT TRUE, '回款已冲销';
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- ============================================================
-- 审批结案（仅项目经理）
-- ============================================================
CREATE OR REPLACE FUNCTION approve_closure(
    p_case_id INTEGER,
    p_user_id INTEGER
)
RETURNS TABLE(success BOOLEAN, message TEXT) AS $$
DECLARE
    v_role VARCHAR(30);
    v_case cases%ROWTYPE;
BEGIN
    SELECT role INTO v_role FROM users WHERE id = p_user_id;

    IF v_role != 'project_manager' THEN
        RETURN QUERY SELECT FALSE, '仅项目经理可审批结案';
        RETURN;
    END IF;

    SELECT * INTO v_case FROM cases WHERE id = p_case_id;

    IF v_case.id IS NULL THEN
        RETURN QUERY SELECT FALSE, '案件不存在';
        RETURN;
    END IF;

    IF v_case.closure_status != 'ready_to_close' THEN
        RETURN QUERY SELECT FALSE, '案件不可结案：还款未完成';
        RETURN;
    END IF;

    UPDATE cases
    SET status = 'closed',
        closure_status = 'approved',
        closure_date = CURRENT_DATE,
        updated_at = NOW()
    WHERE id = p_case_id;

    RETURN QUERY SELECT TRUE, '案件已结案';
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- ============================================================
-- 认领法院反馈（任何助理或律师）
-- ============================================================
CREATE OR REPLACE FUNCTION claim_feedback(
    p_feedback_id INTEGER,
    p_user_id INTEGER
)
RETURNS TABLE(success BOOLEAN, message TEXT) AS $$
DECLARE
    v_status VARCHAR(30);
BEGIN
    SELECT status INTO v_status FROM court_feedback WHERE id = p_feedback_id;

    IF v_status IS NULL THEN
        RETURN QUERY SELECT FALSE, '反馈记录不存在';
        RETURN;
    END IF;

    IF v_status != 'unclaimed' THEN
        RETURN QUERY SELECT FALSE, '该反馈已被认领';
        RETURN;
    END IF;

    UPDATE court_feedback
    SET status = 'claimed',
        claimed_by = p_user_id,
        claimed_at = NOW(),
        updated_at = NOW()
    WHERE id = p_feedback_id;

    RETURN QUERY SELECT TRUE, '反馈已认领';
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

COMMIT;
