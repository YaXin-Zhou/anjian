-- ============================================================
-- 002_seed_data.sql - 初始数据
-- ============================================================

BEGIN;

-- 默认用户（密码需要通过NocoDB或Appsmith设置，此处仅占位）
-- 实际使用时通过NocoDB邀请用户功能创建账号
INSERT INTO users (username, password_hash, display_name, role) VALUES
    ('admin',     '$2b$10$placeholder', '系统管理员',   'project_manager'),
    ('manager01', '$2b$10$placeholder', '项目经理张',   'project_manager'),
    ('lawyer01',  '$2b$10$placeholder', '律师李',       'lead_lawyer'),
    ('lawyer02',  '$2b$10$placeholder', '律师王',       'lead_lawyer'),
    ('assist01',  '$2b$10$placeholder', '助理赵',       'assistant'),
    ('assist02',  '$2b$10$placeholder', '助理钱',       'assistant'),
    ('_service',  '$2b$10$placeholder', '自动化服务账号', 'assistant')
ON CONFLICT (username) DO NOTHING;

COMMIT;
