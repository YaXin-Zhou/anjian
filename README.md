<p align="center">
  <h1 align="center">案件管理系统</h1>
  <p align="center">消费金融借贷纠纷案件全流程管理 · 替代手工Excel</p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/PostgreSQL-16-blue?logo=postgresql" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Python-3.13-blue?logo=python" alt="Python">
  <img src="https://img.shields.io/badge/Docker-29-blue?logo=docker" alt="Docker">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
</p>

## Overview

A self-hosted case management system for consumer finance litigation firms handling 1,000+ small-amount lending disputes monthly. Replaces manual Excel workflows with a full lifecycle system: case intake → court filing → repayment plans → payment reconciliation → case closure → settlement reporting.

- **Frontend**: NocoDB (CRUD, spreadsheet-like) + Appsmith (dashboards)
- **Backend**: 5 Python automation scripts via APScheduler
- **Database**: PostgreSQL 16 with triggers for business logic
- **Deploy**: Docker Compose on Synology NAS, Tailscale VPN for remote access
- **Data Sovereignty**: All data stays on your own hardware — no cloud, no third-party servers

## Table of Contents

- [Quick Start](#quick-start)
- [Architecture](#architecture)
- [Database Schema](#database-schema)
- [Automation Scripts](#automation-scripts)
- [Business Rules](#business-rules)
- [Project Status](#project-status)
- [Project Structure](#project-structure)
- [Deployment](#deployment)
- [Development](#development)
- [Maintenance](#maintenance)
- [Documentation](#documentation)
- [License](#license)

## Quick Start

### Prerequisites

- Docker 29+ with Docker Compose v5+
- Python 3.13+ (for local debugging only)
- Synology NAS DSM 7.x+ (production deployment)

### Local Development

```bash
# Clone
git clone <repo-url> anjian && cd anjian

# Generate secrets and start
python -c "import secrets; print('DB_PASSWORD='+secrets.token_hex(16)); print('JWT_SECRET='+secrets.token_hex(32))" > .env
docker compose up -d postgres nocodb

# Open http://localhost:8080
```

The database schema auto-initializes on first PostgreSQL start from `database/init/`.

### Production (Synology NAS)

```bash
scp -r . admin@<nas-ip>:/volume1/docker/anjian/
ssh admin@<nas-ip>
cd /volume1/docker/anjian/

# Edit .env with real passwords, then:
docker compose up -d
```

## Architecture

```
Users (Browser + Tailscale VPN)
    │
    ├── NocoDB :8080      Daily CRUD — cases, court feedback, repayment plans, payments
    └── Appsmith :8081    Dashboards — due today, overdue, recovery rates, lawyer performance

Docker Containers (Synology NAS, all ports bound to 127.0.0.1)
    ├── anjian-postgres    PostgreSQL 16.4-alpine        (127.0.0.1:5432, 512MB limit)
    ├── anjian-nocodb      NocoDB 0.258.10               (127.0.0.1:8080, 512MB limit)
    ├── anjian-appsmith    Appsmith CE 1.50              (127.0.0.1:8081, 768MB limit)
    └── anjian-runner      Python 3.13 + APScheduler     (internal only)
```

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Frontend | NocoDB | 90% of daily ops — CRUD tables, forms, file attachments, Kanban |
| Frontend | Appsmith | 2 dashboard pages — due/overdue alerts, recovery statistics |
| Backend | Python 3.13 + SQLAlchemy | 5 scheduled automation scripts |
| Scheduler | APScheduler 3.11 | In-process job scheduling (no Redis/Celery needed) |
| Database | PostgreSQL 16 | All business data, triggers enforce core logic |
| VPN | Tailscale | Encrypted tunnel, no ports exposed to internet |
| Storage | Docker named volumes | Files stored on NAS RAID, Hyper Backup daily |

### Roles & Permissions

| Role | NocoDB Level | Access |
|------|-------------|--------|
| 项目经理 (Project Manager) | Workspace Creator | Full access, confirm payments, approve closures, view all reports |
| 主办律师 (Lead Lawyer) | Editor (filtered views) | Own assigned cases only, enter repayment plans, initiate closure |
| 公用助理 (Assistant) | Editor | All tables (shared pool), import cases, record feedback, enter payments |

## Database Schema

10 tables with indexes, triggers, and stored procedures.

| Table | Purpose | Key Design |
|-------|---------|------------|
| `users` | 3-role user management | `role`: project_manager / lead_lawyer / assistant |
| `cases` | Case master data | Borrower info, contract amounts, status lifecycle, assigned lawyer |
| `court_directory` | Court contact book | Basic courts + sub-courts, hierarchy via `parent_court_id` |
| `court_contacts` | Per-court contacts | Multiple contacts per court, primary/active flags |
| `court_feedback` | Shared task pool | Kanban flow: unclaimed → claimed → processing → completed → mailed |
| `repayment_plans` | Installment plans | One row per installment, `plan_version` groups installments |
| `payments` | Payment records | pending → confirmed → (corrected/cancelled), auto-matches installment |
| `case_assignments` | Assignment history | Supports reassignment, retains history via `is_current` flag |
| `notifications` | In-app notifications | Due/overdue/closure alerts, per-user with read/unread |
| `operation_logs` | Audit trail | Append-only, every INSERT/UPDATE on key tables logged as JSONB |

### Key Triggers (Database-enforced)

- **Plan override**: Inserting a new plan for a contract auto-invalidates the old plan
- **Plan versioning**: Auto-increments `plan_version` on insert
- **Paid amount sync**: Confirming a payment auto-updates `repayment_plans.paid_amount`
- **Auto `updated_at`**: Every table with `updated_at` gets a BEFORE UPDATE trigger
- **Operation logging**: INSERT/UPDATE on cases, payments, plans, feedback auto-logged

### Permission Functions

- `confirm_payment(payment_id, user_id)` — Only project_manager can confirm
- `cancel_payment(payment_id, user_id, reason)` — Only project_manager can cancel confirmed payments
- `approve_closure(case_id, user_id)` — Only project_manager can approve closure
- `claim_feedback(feedback_id, user_id)` — Anyone can claim unclaimed feedback

## Automation Scripts

All scripts run via APScheduler in a single Python process, backed by SQLAlchemy ORM.

| Script | Schedule | Function |
|--------|----------|----------|
| `scheduled_scan.py` | Daily 08:00 CST | Scan due-today / overdue / next-7-days installments → create notifications |
| `overdue_detection.py` | Every 3 hours | Calculate `overdue_days`, set `payment_status = 'overdue'` |
| `plan_override.py` | Every 1 hour | Consistency check — ensure only one active plan per contract (DB trigger is primary) |
| `closure_trigger.py` | Every 6 hours | Detect all-installments-paid + amount-met → mark `ready_to_close` |
| `status_sync.py` | Every 1 hour | Sync case status: filing_uploaded → filed, has_plans → repaying |

### Additional Modules

- **`matcher/payment_matcher.py`** — Auto-suggests earliest unpaid installment for a payment (FIFO)
- **`excel_importer/parser.py`** — Parses client Excel files with Chinese column headers
- **`excel_importer/dedup.py`** — Detects duplicate ID numbers / contract numbers (warns, doesn't block)
- **`reports/settlement_report.py`** — Generates 2 Excel reports: client settlement + lawyer performance
- **`notifier/`** — DB-backed in-app notifications + optional SMTP email

## Business Rules

- **Plan Override**: For the same contract, a new repayment plan auto-invalidates the previous one. Enforced by PostgreSQL trigger — no Python dependency.
- **Payment Matching**: When recording a payment, the system auto-suggests the earliest-due unpaid installment (FIFO). The project manager confirms or adjusts.
- **Closure Condition**: All installments paid + total confirmed payments ≥ total plan amount → auto-flagged `ready_to_close`. Lawyer initiates, manager approves.
- **Duplicate ID Numbers**: Warned but not blocked. Same borrower can have multiple cases.
- **Payment Mutation**: After confirmation, only the project manager can cancel (correct) a payment. Canceled payments refund the matched installment's `paid_amount`.
- **Manual Plans Trump Original Debt**: Repayment plans are manually entered (negotiated/settled amounts). The original loan amounts from the client Excel are for reference only.

## Project Status

### Done (Code Complete)

- [x] Full database schema (10 tables + indexes + 5 triggers + 4 permission functions)
- [x] Docker Compose with 4 services
- [x] 5 Python automation scripts + APScheduler
- [x] Payment auto-matching logic (FIFO)
- [x] Excel case import parser with dedup detection
- [x] Settlement report generator (client + lawyer)
- [x] Notification module (DB + optional email)
- [x] Automated backup script
- [x] Unit tests (matcher, overdue, closure, import)
- [x] Operations manual + Admin manual (Chinese)

### To Do (NocoDB / Appsmith Web UI Configuration)

- [ ] NocoDB: Chinese display names for tables and columns, dropdown option values
- [ ] NocoDB: Court feedback Kanban board view
- [ ] NocoDB: Role-filtered views (My Cases / Pending Payments / Unclaimed Feedback)
- [ ] NocoDB: Data entry forms (repayment plan, payment recording)
- [ ] Appsmith: Homepage dashboard (due today, overdue, upcoming 7 days)
- [ ] Appsmith: Statistics dashboard (filing rate, recovery rate, lawyer performance)
- [ ] Import existing court directory Excel data
- [ ] Import historical case data from client Excel files

## Project Structure

```
anjian/
├── docker-compose.yml              # Service orchestration
├── .env.example                     # Environment variable template
├── .gitignore
├── database/init/
│   ├── 001_schema.sql               # Tables + triggers + indexes
│   ├── 002_seed_data.sql            # Default users
│   └── 003_permissions.sql          # Permission functions
├── python-automation/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── scheduler.py                 # APScheduler entry point
│   ├── config.py                    # Environment config
│   ├── database.py                  # SQLAlchemy engine + session
│   ├── scripts/                     # 5 automation scripts
│   ├── matcher/                     # Payment auto-matching
│   ├── notifier/                    # Notification module
│   ├── excel_importer/              # Excel import + dedup
│   ├── models/                      # SQLAlchemy ORM models
│   ├── reports/                     # Settlement report generator
│   └── tests/                       # Unit tests
├── backup/backup.sh                 # Daily pg_dump script
└── docs/
    ├── 日常操作手册.md              # Daily operations guide (Chinese)
    └── 系统管理手册.md              # System admin guide (Chinese)
```

## Deployment

### Requirements

- Synology NAS with DSM 7.x+, Docker package installed, ≥ 4GB RAM
- All 4 containers combined use ~2GB RAM
- Tailscale native Synology package for remote access

### Environment Variables

| Variable | Description |
|----------|-------------|
| `DB_PASSWORD` | PostgreSQL password (32-char random) |
| `JWT_SECRET` | NocoDB JWT secret (64-char random) |
| `APPSMITH_ENCRYPTION_PASSWORD` | Appsmith encryption password |
| `APPSMITH_ENCRYPTION_SALT` | Appsmith encryption salt |
| `TAILSCALE_IP` | NAS Tailscale IP address |
| `SMTP_*` | Optional email notification settings |

### Backup Strategy

- **Daily**: `pg_dump` via Synology Task Scheduler at 02:00, 30-day retention
- **Files**: Synology Hyper Backup (incremental) of Docker volumes
- **Monthly**: Keep one backup per month for 12 months

## Development

```bash
cd python-automation

# Install dependencies
pip install -r requirements.txt

# Run a single script directly
$env:DATABASE_URL="postgresql+psycopg2://anjian_app:<password>@localhost:5432/anjian"
python -c "from scripts.overdue_detection import run_overdue_detection; run_overdue_detection()"

# Run the full scheduler
python scheduler.py

# Run tests
python -m pytest tests/ -v
```

## Maintenance

| Task | Command |
|------|---------|
| Check status | `docker compose ps` |
| View runner logs | `docker logs anjian-runner --tail 50` |
| Manual DB backup | `docker exec anjian-postgres pg_dump -U anjian_app anjian \| gzip > backup.sql.gz` |
| Restore DB | `gunzip -c backup.sql.gz \| docker exec -i anjian-postgres psql -U anjian_app -d anjian` |
| Update images | `docker compose pull && docker compose up -d` (backup first) |
| Check disk usage | `du -sh /volume1/docker/volumes/anjian_uploads/_data/` |

## Documentation

- [日常操作手册](docs/日常操作手册.md) — 6-phase workflow guide for all 3 roles
- [系统管理手册](docs/系统管理手册.md) — Deployment, backup, troubleshooting

## License

MIT
