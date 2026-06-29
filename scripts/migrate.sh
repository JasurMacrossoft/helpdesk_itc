#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# migrate.sh  —  Run all SQL migrations against the running DB container
#
# Usage:
#   ./scripts/migrate.sh
#
# Run this any time you add a new migration file.
# It is safe to run multiple times — already-applied migrations are skipped.
# ─────────────────────────────────────────────────────────────────────────────

set -e

CONTAINER="helpdesk_done-db-1"   # docker ps name of your DB container
DB_USER="postgres"
DB_NAME="helpdesk"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  HelpDesk DB Migrations"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Check the container is running
if ! docker ps --format '{{.Names}}' | grep -q "^${CONTAINER}$"; then
  # Try alternate naming (docker compose v2 uses project-service-1)
  CONTAINER=$(docker ps --format '{{.Names}}' | grep "db" | head -1)
  if [ -z "$CONTAINER" ]; then
    echo "❌  DB container not found. Make sure 'docker compose up -d' is running."
    exit 1
  fi
  echo "ℹ️   Using container: $CONTAINER"
fi

# Create a tracking table if it doesn't exist
docker exec -i "$CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" -q <<'SQL'
CREATE TABLE IF NOT EXISTS _migrations (
    filename   VARCHAR(255) PRIMARY KEY,
    applied_at TIMESTAMPTZ DEFAULT NOW()
);
SQL

# Loop through every migration file in order
MIGRATIONS_DIR="$(dirname "$0")/../migrations"
for FILE in $(ls "$MIGRATIONS_DIR"/*.sql | sort); do
    FILENAME=$(basename "$FILE")

    # Check if already applied
    APPLIED=$(docker exec -i "$CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" -tAq \
        -c "SELECT COUNT(*) FROM _migrations WHERE filename = '$FILENAME';")

    if [ "$APPLIED" = "1" ]; then
        echo "  ⏭️   $FILENAME  (already applied)"
    else
        echo "  ▶️   Applying $FILENAME ..."
        docker exec -i "$CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" < "$FILE"
        docker exec -i "$CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" -q \
            -c "INSERT INTO _migrations (filename) VALUES ('$FILENAME') ON CONFLICT DO NOTHING;"
        echo "  ✅  $FILENAME done"
    fi
done

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  All migrations complete!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
