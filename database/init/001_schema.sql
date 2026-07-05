-- ============================================================
-- 案件管理系统 - 数据库初始化脚本
-- Version: 1.0.0
-- 包含: 10张业务表 + 索引 + 触发器 + 函数
-- ============================================================

BEGIN;

-- ============================================================
-- 1. 用户表
-- ============================================================
CREATE TABLE users (
    id              SERIAL PRIMARY KEY,
    username        VARCHAR(50)  UNIQUE NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    display_name    VARCHAR(100) NOT NULL,
    role            VARCHAR(30)  NOT NULL CHECK (role IN ('project_manager','lead_lawyer','assistant')),
    email           VARCHAR(100),
    phone           VARCHAR(20),
    is_active       BOOLEAN      DEFAULT TRUE,
    created_at      TIMESTAMPTZ  DEFAULT NOW(),
    updated_at      TIMESTAMPTZ  DEFAULT NOW()
);

-- ============================================================
-- 2. 法院通讯录（先建，cases表引用）
-- ============================================================
CREATE TABLE court_directory (
    id              SERIAL PRIMARY KEY,
    province        VARCHAR(50),
    city            VARCHAR(50),
    district        VARCHAR(50),
    court_name      VARCHAR(200) NOT NULL,
    court_code      VARCHAR(50),
    court_level     VARCHAR(30) CHECK (court_level IN ('supreme','high','intermediate','basic','sub_court')),
    court_address   TEXT,
    court_phone     VARCHAR(50),
    is_sub_court    BOOLEAN DEFAULT FALSE,
    parent_court_id INTEGER REFERENCES court_directory(id),
    notes           TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_court_province_city ON court_directory(province, city);
CREATE INDEX idx_court_parent ON court_directory(parent_court_id);

-- ============================================================
-- 3. 法院联系人
-- ============================================================
CREATE TABLE court_contacts (
    id              SERIAL PRIMARY KEY,
    court_id        INTEGER NOT NULL REFERENCES court_directory(id) ON DELETE CASCADE,
    contact_name    VARCHAR(100),
    contact_title   VARCHAR(100),
    contact_phone   VARCHAR(50),
    contact_email   VARCHAR(100),
    is_primary      BOOLEAN DEFAULT FALSE,
    is_active       BOOLEAN DEFAULT TRUE,
    notes           TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_court_contacts_court ON court_contacts(court_id);

-- ============================================================
-- 4. 案件表
-- ============================================================
CREATE TABLE cases (
    id                  SERIAL PRIMARY KEY,
    case_number         VARCHAR(50)  UNIQUE NOT NULL,
    borrower_name       VARCHAR(100) NOT NULL,
    borrower_id_number  VARCHAR(18)  NOT NULL,
    borrower_phone      VARCHAR(20),
    province            VARCHAR(50),
    city                VARCHAR(50),
    contract_number     VARCHAR(100),
    loan_principal      DECIMAL(15,2),
    remaining_principal DECIMAL(15,2),
    remaining_interest  DECIMAL(15,2),
    assigned_lawyer_id  INTEGER      REFERENCES users(id),
    status              VARCHAR(30)  DEFAULT 'new'
        CHECK (status IN ('new','filing','filed','court_accepted','repaying','closed','settled')),
    client_name         VARCHAR(100),
    batch_number        VARCHAR(50),
    business_type       VARCHAR(50),
    filing_date         DATE,
    court_id            INTEGER      REFERENCES court_directory(id),
    case_filing_status  VARCHAR(30)  DEFAULT 'not_filed',
    filing_uploaded     BOOLEAN      DEFAULT FALSE,
    closure_date        DATE,
    closure_status      VARCHAR(30),
    notes               TEXT,
    created_by          INTEGER      REFERENCES users(id),
    created_at          TIMESTAMPTZ  DEFAULT NOW(),
    updated_at          TIMESTAMPTZ  DEFAULT NOW()
);

CREATE INDEX idx_cases_status ON cases(status);
CREATE INDEX idx_cases_lawyer ON cases(assigned_lawyer_id);
CREATE INDEX idx_cases_contract ON cases(contract_number);
CREATE INDEX idx_cases_id_number ON cases(borrower_id_number);
CREATE INDEX idx_cases_client_batch ON cases(client_name, batch_number);
CREATE INDEX idx_cases_province ON cases(province);
CREATE INDEX idx_cases_business_type ON cases(business_type);
CREATE INDEX idx_cases_id_number_contract ON cases(borrower_id_number, contract_number);
CREATE INDEX idx_cases_active ON cases(id) WHERE status NOT IN ('closed','settled');

-- ============================================================
-- 5. 案件分配记录
-- ============================================================
CREATE TABLE case_assignments (
    id              SERIAL PRIMARY KEY,
    case_id         INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    lawyer_id       INTEGER NOT NULL REFERENCES users(id),
    assigned_by     INTEGER REFERENCES users(id),
    assigned_at     TIMESTAMPTZ DEFAULT NOW(),
    unassigned_at   TIMESTAMPTZ,
    is_current      BOOLEAN DEFAULT TRUE
);
CREATE INDEX idx_ca_case ON case_assignments(case_id);
CREATE INDEX idx_ca_lawyer ON case_assignments(lawyer_id, is_current);

-- ============================================================
-- 6. 法院反馈表（共享池）
-- ============================================================
CREATE TABLE court_feedback (
    id                SERIAL PRIMARY KEY,
    case_id           INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    feedback_type     VARCHAR(50) NOT NULL,
    feedback_content  TEXT,
    feedback_date     DATE DEFAULT CURRENT_DATE,
    claimed_by        INTEGER REFERENCES users(id),
    claimed_at        TIMESTAMPTZ,
    status            VARCHAR(30) DEFAULT 'unclaimed'
        CHECK (status IN ('unclaimed','claimed','processing','completed','pending_mail','mailed')),
    need_mailing      BOOLEAN DEFAULT FALSE,
    mailing_status    VARCHAR(30),
    mailing_date      DATE,
    mailing_confirmed_by INTEGER REFERENCES users(id),
    resolution_notes  TEXT,
    created_by        INTEGER REFERENCES users(id),
    created_at        TIMESTAMPTZ DEFAULT NOW(),
    updated_at        TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_cf_status ON court_feedback(status);
CREATE INDEX idx_cf_case ON court_feedback(case_id);
CREATE INDEX idx_cf_claimed ON court_feedback(claimed_by) WHERE claimed_by IS NOT NULL;

-- ============================================================
-- 7. 还款方案表（每行=一期还款，plan_version分组）
-- ============================================================
CREATE TABLE repayment_plans (
    id                    SERIAL PRIMARY KEY,
    case_id               INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    contract_number       VARCHAR(100) NOT NULL,
    plan_version          INTEGER DEFAULT 1,
    total_installments    INTEGER NOT NULL CHECK (total_installments BETWEEN 1 AND 12),
    total_plan_amount     DECIMAL(15,2),
    installment_number    INTEGER NOT NULL CHECK (installment_number >= 1),
    installment_amount    DECIMAL(15,2) NOT NULL,
    due_date              DATE NOT NULL,
    plan_source_type      VARCHAR(50) CHECK (plan_source_type IN (
        'mediation_agreement','judgment','settlement_agreement','self_negotiation','other'
    )),
    linked_document_path  VARCHAR(500),
    is_active             BOOLEAN DEFAULT TRUE,
    paid_amount           DECIMAL(15,2) DEFAULT 0.00,
    overdue_days          INTEGER DEFAULT 0,
    payment_status        VARCHAR(30) DEFAULT 'unpaid'
        CHECK (payment_status IN ('unpaid','partial','paid','overdue')),
    created_by            INTEGER REFERENCES users(id),
    notes                 TEXT,
    created_at            TIMESTAMPTZ DEFAULT NOW(),
    updated_at            TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_rp_case ON repayment_plans(case_id);
CREATE INDEX idx_rp_contract ON repayment_plans(contract_number);
CREATE INDEX idx_rp_active ON repayment_plans(is_active) WHERE is_active = TRUE;
CREATE INDEX idx_rp_due_date ON repayment_plans(due_date) WHERE is_active = TRUE;
CREATE INDEX idx_rp_payment_status ON repayment_plans(payment_status);

-- ============================================================
-- 8. 回款记录表
-- ============================================================
CREATE TABLE payments (
    id                      SERIAL PRIMARY KEY,
    case_id                 INTEGER NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    contract_number         VARCHAR(100) NOT NULL,
    payment_amount          DECIMAL(15,2) NOT NULL,
    payment_date            DATE NOT NULL,
    payment_method          VARCHAR(50),
    matched_installment_id  INTEGER REFERENCES repayment_plans(id),
    matched_by              VARCHAR(30) DEFAULT 'auto',
    screenshot_path         VARCHAR(500),
    status                  VARCHAR(30) DEFAULT 'pending'
        CHECK (status IN ('pending','confirmed','corrected','cancelled')),
    confirmed_by            INTEGER REFERENCES users(id),
    confirmed_at            TIMESTAMPTZ,
    corrected_by            INTEGER REFERENCES users(id),
    corrected_at            TIMESTAMPTZ,
    correction_reason       TEXT,
    entered_by              INTEGER REFERENCES users(id),
    notes                   TEXT,
    created_at              TIMESTAMPTZ DEFAULT NOW(),
    updated_at              TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_pay_case ON payments(case_id);
CREATE INDEX idx_pay_status ON payments(status);
CREATE INDEX idx_pay_installment ON payments(matched_installment_id);
CREATE INDEX idx_pay_date ON payments(payment_date);

-- ============================================================
-- 9. 通知记录
-- ============================================================
CREATE TABLE notifications (
    id                SERIAL PRIMARY KEY,
    user_id           INTEGER REFERENCES users(id),
    notification_type VARCHAR(50),
    title             VARCHAR(200),
    content           TEXT,
    related_case_id   INTEGER REFERENCES cases(id),
    related_plan_id   INTEGER REFERENCES repayment_plans(id),
    is_read           BOOLEAN DEFAULT FALSE,
    created_at        TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_notif_user ON notifications(user_id, is_read, created_at DESC);

-- ============================================================
-- 10. 操作日志（只追加，不删除）
-- ============================================================
CREATE TABLE operation_logs (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER REFERENCES users(id),
    action          VARCHAR(100) NOT NULL,
    target_type     VARCHAR(50) NOT NULL,
    target_id       INTEGER NOT NULL,
    detail          JSONB,
    client_ip       VARCHAR(50),
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_opl_target ON operation_logs(target_type, target_id);
CREATE INDEX idx_opl_user ON operation_logs(user_id);
CREATE INDEX idx_opl_created ON operation_logs(created_at);

-- ============================================================
-- 通用函数：自动更新 updated_at 字段
-- ============================================================
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOR tbl IN
        SELECT table_name FROM information_schema.columns
        WHERE column_name = 'updated_at' AND table_schema = 'public'
    LOOP
        EXECUTE format(
            'CREATE TRIGGER trg_updated_at_%I
             BEFORE UPDATE ON %I
             FOR EACH ROW EXECUTE FUNCTION update_updated_at()',
            tbl, tbl
        );
    END LOOP;
END $$;

-- ============================================================
-- 触发器：插入新还款方案时，自动失效同合同号旧方案
-- ============================================================
CREATE OR REPLACE FUNCTION invalidate_old_plans()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE repayment_plans
    SET is_active = FALSE,
        updated_at = NOW()
    WHERE contract_number = NEW.contract_number
      AND id != NEW.id
      AND is_active = TRUE;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_invalidate_old_plans
    AFTER INSERT ON repayment_plans
    FOR EACH ROW EXECUTE FUNCTION invalidate_old_plans();

-- ============================================================
-- 触发器：自动分配 plan_version
-- ============================================================
CREATE OR REPLACE FUNCTION set_plan_version()
RETURNS TRIGGER AS $$
BEGIN
    SELECT COALESCE(MAX(plan_version), 0) + 1
    INTO NEW.plan_version
    FROM repayment_plans
    WHERE contract_number = NEW.contract_number;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_set_plan_version
    BEFORE INSERT ON repayment_plans
    FOR EACH ROW EXECUTE FUNCTION set_plan_version();

-- ============================================================
-- 触发器：回款确认后自动更新还款方案的已付金额
-- ============================================================
CREATE OR REPLACE FUNCTION update_plan_paid_amount()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'confirmed' AND (OLD.status IS NULL OR OLD.status != 'confirmed') THEN
        UPDATE repayment_plans
        SET paid_amount = paid_amount + NEW.payment_amount,
            payment_status = CASE
                WHEN paid_amount + NEW.payment_amount >= installment_amount THEN 'paid'
                ELSE 'partial'
            END,
            updated_at = NOW()
        WHERE id = NEW.matched_installment_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_update_plan_paid_amount
    AFTER UPDATE OF status ON payments
    FOR EACH ROW
    WHEN (NEW.status = 'confirmed')
    EXECUTE FUNCTION update_plan_paid_amount();

-- ============================================================
-- 操作日志触发器（关键表）
-- ============================================================
CREATE OR REPLACE FUNCTION log_operation()
RETURNS TRIGGER AS $$
DECLARE
    v_action VARCHAR(100);
BEGIN
    v_action := TG_OP || '_' || TG_TABLE_NAME;
    INSERT INTO operation_logs (user_id, action, target_type, target_id, detail)
    VALUES (
        COALESCE(
            NEW.created_by,
            NEW.entered_by,
            NEW.confirmed_by,
            NEW.claimed_by,
            NULL
        ),
        v_action, TG_TABLE_NAME, NEW.id, to_jsonb(NEW)
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_log_cases AFTER INSERT OR UPDATE ON cases
    FOR EACH ROW EXECUTE FUNCTION log_operation();

CREATE TRIGGER trg_log_payments AFTER INSERT OR UPDATE ON payments
    FOR EACH ROW EXECUTE FUNCTION log_operation();

CREATE TRIGGER trg_log_plans AFTER INSERT OR UPDATE ON repayment_plans
    FOR EACH ROW EXECUTE FUNCTION log_operation();

CREATE TRIGGER trg_log_feedback AFTER INSERT OR UPDATE ON court_feedback
    FOR EACH ROW EXECUTE FUNCTION log_operation();

COMMIT;
