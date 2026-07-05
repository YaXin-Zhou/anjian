"""APScheduler调度器主入口。
注册全部5个自动化脚本的定时任务。"""
import logging
import sys
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from config import LOG_LEVEL
from scripts.scheduled_scan import run_scheduled_scan
from scripts.overdue_detection import run_overdue_detection
from scripts.plan_override import run_plan_override
from scripts.closure_trigger import run_closure_trigger
from scripts.status_sync import run_status_sync

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("scheduler")

scheduler = BlockingScheduler()

# 脚本1: 每日8:00 定时扫描
scheduler.add_job(
    run_scheduled_scan,
    CronTrigger(hour=8, minute=0, timezone="Asia/Shanghai"),
    id="scheduled_scan",
    name="Daily due/overdue/upcoming scan",
    misfire_grace_time=3600,
)

# 脚本2: 每3小时 逾期判定
scheduler.add_job(
    run_overdue_detection,
    IntervalTrigger(hours=3),
    id="overdue_detection",
    name="Overdue installment detection",
)

# 脚本3: 每小时 方案覆盖一致性检查
scheduler.add_job(
    run_plan_override,
    IntervalTrigger(hours=1),
    id="plan_override",
    name="Plan override consistency check",
)

# 脚本4: 每6小时 结案触发
scheduler.add_job(
    run_closure_trigger,
    IntervalTrigger(hours=6),
    id="closure_trigger",
    name="Auto-detect ready-to-close cases",
)

# 脚本5: 每小时 状态同步
scheduler.add_job(
    run_status_sync,
    IntervalTrigger(hours=1),
    id="status_sync",
    name="Case status synchronization",
)

logger.info("APScheduler started with 5 jobs")
scheduler.start()
