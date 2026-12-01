#!/bin/bash
BACKUP_DIR="/messenger_backend/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="$BACKUP_DIR/db_backup_$TIMESTAMP.dump"
LATEST_LINK="$BACKUP_DIR/latest.dump"

echo "Creating backup..."
pg_dump -U postgres -Fc -f "$BACKUP_FILE" messenger_db
ln -sf "$BACKUP_FILE" "$LATEST_LINK"
echo "Backup saved to $BACKUP_FILE"