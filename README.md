# 案件管理系统

消费金融借贷纠纷案件全流程管理。替代手工Excel，覆盖收案→立案→还款方案→回款核销→结案→对账全流程。

## 技术栈

| 层 | 技术 | 用途 |
|---|---|---|
| 前台 | NocoDB + Appsmith | 日常CRUD（类Excel）+ 仪表盘 |
| 后台 | Python + APScheduler | 5个自动化脚本 |
| 数据库 | PostgreSQL 16 | 全部业务数据 |
| 部署 | Docker Compose | 群晖NAS，4个容器 |
| 远程 | Tailscale | VPN加密访问 |

## 快速开始

### 1. 环境要求

- Docker 29+ / Docker Compose v5+
- Python 3.13+（本地调试用）
- 群晖NAS DSM 7.x+（生产部署）

### 2. 本地启动

```bash
# 复制环境变量
cp .env.example .env
# 编辑 .env 填入随机密码（或直接生成）
python -c "import secrets; print('DB_PASSWORD='+secrets.token_hex(16)); print('JWT_SECRET='+secrets.token_hex(32))"

# 启动数据库和NocoDB
docker compose up -d postgres nocodb

# 浏览器打开 http://localhost:8080
```

### 3. 生产部署（群晖NAS）

```bash
# 复制项目到NAS
scp -r . admin@<nas-ip>:/volume1/docker/anjian/

# SSH进NAS
ssh admin@<nas-ip>
cd /volume1/docker/anjian/

# 配置密码后启动全部服务
nano .env
docker compose up -d
```

### 4. 本地调试Python脚本

```bash
cd python-automation
pip install -r requirements.txt

# 设置环境变量直连本地数据库
$env:DATABASE_URL="postgresql+psycopg2://anjian_app:<密码>@localhost:5432/anjian"

# 手动跑单个脚本
python -c "from scripts.overdue_detection import run_overdue_detection; run_overdue_detection()"

# 或启动调度器（全部5个定时任务）
python scheduler.py
```

## 系统架构

```
浏览器 (Tailscale VPN)
    ├── NocoDB :8080      ← 日常操作（案件/反馈/方案/回款/法院通讯录）
    └── Appsmith :8081    ← 仪表盘（到期提醒/回款率/律师业绩）

Docker容器 (群晖NAS)
    ├── anjian-postgres    PostgreSQL 16 (127.0.0.1:5432)
    ├── anjian-nocodb      NocoDB (127.0.0.1:8080)
    ├── anjian-appsmith    Appsmith (127.0.0.1:8081)
    └── anjian-runner      Python自动化脚本
```

## 数据库表（10张）

| 表 | 用途 | 核心字段 |
|---|---|---|
| users | 用户（3角色） | role: project_manager / lead_lawyer / assistant |
| cases | 案件 | 借款人信息、合同金额、状态流转、分配律师 |
| court_directory | 法院通讯录 | 支持基层法院+派出法庭+多联系方式 |
| court_contacts | 法院联系人 | 一个法院可有多个联系人 |
| court_feedback | 法院反馈共享池 | 认领→处理→邮寄 看板流程 |
| repayment_plans | 还款方案（每行=一期） | plan_version分组，新方案自动失效旧方案 |
| payments | 回款记录 | 待确认→已确认→冲销，自动匹配分期 |
| case_assignments | 案件分配记录 | 支持改派，保留历史 |
| notifications | 通知记录 | 到期/逾期/可结案提醒 |
| operation_logs | 操作日志 | 只追加，完整审计追溯 |

## Python自动化（5个脚本）

| 脚本 | 调度 | 功能 |
|---|---|---|
| `scheduled_scan.py` | 每日8:00 | 今日到期 / 已逾期 / 未来7天 → 生成通知 |
| `overdue_detection.py` | 每3小时 | 计算逾期天数，更新overdue状态 |
| `plan_override.py` | 每小时 | 方案覆盖一致性检查（DB触发器兜底） |
| `closure_trigger.py` | 每6小时 | 检测还清 → 标记可结案 → 推送通知 |
| `status_sync.py` | 每小时 | 上传→立案、有方案→还款中 状态同步 |

## 业务规则（关键设计）

- **方案覆盖**：同一合同号录入新方案，旧方案自动失效（PostgreSQL触发器保证）
- **回款匹配**：录入回款自动建议匹配最早到期未还清分期（先到期先还）
- **结案条件**：所有分期还清 + 回款总额≥方案总额 → 自动标记可结案
- **身份证号**：重复仅警告不阻止（同一客户可能有多个案件）
- **确认后修改**：回款确认后仅项目经理可冲销
- **新方案>旧方案**：以手动录入的方案金额为准，原始欠款仅供参考

## 已完成 vs 待配置

### 已完成（代码层）
- [x] 数据库完整Schema（10表 + 索引 + 触发器 + 权限函数）
- [x] Docker Compose 4容器编排
- [x] 5个Python自动化脚本 + APScheduler调度器
- [x] 回款自动匹配逻辑
- [x] Excel案件导入解析器（含身份证重复检测）
- [x] 对账报表生成（甲方对账 + 律师业绩）
- [x] 通知模块（数据库 + 邮件可选）
- [x] 数据库备份脚本
- [x] 单元测试
- [x] 操作手册 + 管理手册

### 待配置（NocoDB/Appsmith Web界面）
- [ ] NocoDB：中文表名/列名、下拉选项值
- [ ] NocoDB：法院反馈Kanban看板视图
- [ ] NocoDB：角色过滤视图（我的案件/待确认回款/未认领反馈）
- [ ] NocoDB：表单录入页面（还款方案/回款录入）
- [ ] Appsmith：首页仪表盘（到期/逾期/即将到期）
- [ ] Appsmith：统计仪表盘（立案率/回款率/律师业绩）
- [ ] 导入现有法院通讯录Excel数据
- [ ] 导入委托方历史案件数据

## 目录结构

```
anjian/
├── docker-compose.yml           # 服务编排
├── .env / .env.example          # 环境变量
├── database/init/
│   ├── 001_schema.sql           # 建表+触发器+索引
│   ├── 002_seed_data.sql        # 初始用户
│   └── 003_permissions.sql      # 权限函数
├── python-automation/
│   ├── scheduler.py             # APScheduler主入口
│   ├── scripts/                 # 5个自动化脚本
│   ├── matcher/                 # 回款匹配
│   ├── notifier/                # 通知模块
│   ├── excel_importer/          # Excel导入
│   ├── models/                  # SQLAlchemy模型
│   ├── reports/                 # 对账报表
│   └── tests/                   # 单元测试
├── backup/backup.sh             # 自动备份
└── docs/
    ├── 日常操作手册.md
    └── 系统管理手册.md
```

## 维护

- **备份**：每日2:00自动pg_dump，保留30天
- **监控**：`docker compose ps` 确认4个容器均为 Up/Healthy
- **日志**：`docker logs anjian-runner --tail 50` 查看脚本执行情况
- **更新**：`docker compose pull && docker compose up -d`（更新前先备份）
