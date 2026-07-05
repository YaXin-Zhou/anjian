#!/bin/bash
# ============================================================
# 案件管理系统 - 数据库备份脚本
# 用法: /bin/bash backup.sh
# 配置到Synology任务计划，每日凌晨2:00执行
# ============================================================

BACKUP_DIR="/volume1/backups/anjian"
DB_CONTAINER="anjian-postgres"
DB_NAME="anjian"
DB_USER="anjian_app"
RETENTION_DAYS=30

mkdir -p "$BACKUP_DIR"

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/anjian_$TIMESTAMP.sql.gz"

# pg_dump
docker exec "$DB_CONTAINER" pg_dump -U "$DB_USER" -d "$DB_NAME" | gzip > "$BACKUP_FILE"

if [ $? -eq 0 ]; then
    echo "[$(date)] Backup successful: $BACKUP_FILE"
else
    echo "[$(date)] Backup FAILED" >&2
    exit 1
fi

# 清理过期备份（保留30天）
find "$BACKUP_DIR" -name "anjian_*.sql.gz" -mtime +$RETENTION_DAYS -delete

echo "[$(date)] Cleaned backups older than $RETENTION_DAYS days"
