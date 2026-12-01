#!/bin/bash
RESTORE_FILE="/messenger_backend/backups/latest.dump"
if [ -f "$RESTORE_FILE" ]; then
    echo "Found backup: $RESTORE_FILE"
    TABLE_COUNT=$(psql -U postgres -d messenger_db -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public';" | xargs)
    if [ "$TABLE_COUNT" -eq 0 ]; then
        echo "Database is empty. Restoring..."
        pg_restore -U postgres -d messenger_db --clean --if-exists "$RESTORE_FILE"
        echo "Restore completed."
    else
        echo "Database already has tables. Skipping restore."
    fi
else
    echo "No backup found. Starting with empty DB."
fi