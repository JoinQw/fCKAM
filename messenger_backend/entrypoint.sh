#!/bin/bash
set -e

# Функция, вызываемая при остановке
backup_on_exit() {
    echo "Received termination signal, creating backup..."
    BACKUP_DIR="/backups"
    TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
    BACKUP_FILE="$BACKUP_DIR/db_backup_$TIMESTAMP.dump"
    LATEST_LINK="$BACKUP_DIR/latest.dump"

    # Создаём дамп
    PGPASSWORD=$POSTGRES_PASSWORD pg_dump -U $POSTGRES_USER -Fc -f "$BACKUP_FILE" $POSTGRES_DB

    # Копируем как latest.dump (в Windows символические ссылки могут не работать, поэтому используем cp)
    cp "$BACKUP_FILE" "$LATEST_LINK" 2>/dev/null || ln -sf "$BACKUP_FILE" "$LATEST_LINK"

    echo "Backup saved to $BACKUP_FILE"
    # Завершаем основной процесс
    kill -TERM $PG_PID
    wait $PG_PID
    exit 0
}

# Запускаем стандартный entrypoint PostgreSQL в фоновом режиме
docker-entrypoint.sh postgres &
PG_PID=$!

# Устанавливаем обработчики сигналов
trap backup_on_exit SIGTERM SIGINT SIGQUIT

# Ждём завершения процесса PostgreSQL
wait $PG_PID
