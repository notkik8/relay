#!/bin/sh
# Восстановление из копии. Текущие данные базы будут заменены.
# Использование: ./scripts/restore.sh backups/2026-11-30
set -eu
[ $# -eq 1 ] && [ -f "$1/db.dump" ] && [ -f "$1/media.tar" ] || {
    echo "Использование: $0 <папка с db.dump и media.tar>" >&2
    exit 1
}
dir=$(cd "$1" && pwd)
cd "$(dirname "$0")/.."

printf 'Текущая база будет заменена копией из %s. Продолжить? [yes/no] ' "$dir"
read -r answer
[ "$answer" = "yes" ] || exit 1

docker compose up -d --wait db
docker compose stop api
docker compose exec -T db sh -c '
    dropdb -U "$POSTGRES_USER" --force --if-exists "$POSTGRES_DB" &&
    createdb -U "$POSTGRES_USER" "$POSTGRES_DB"'
docker compose exec -T db sh -c \
    'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --exit-on-error' < "$dir/db.dump"
docker compose run --rm --no-deps -T api tar -C /data/media -xf - < "$dir/media.tar"
docker compose up -d
echo "Данные восстановлены"
