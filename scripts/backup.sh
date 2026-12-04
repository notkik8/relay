#!/bin/sh
# Резервная копия базы данных и загруженных изображений.
# Использование: ./scripts/backup.sh backups/2026-11-30
set -eu
[ $# -eq 1 ] || { echo "Использование: $0 <новая папка>" >&2; exit 1; }
[ ! -e "$1" ] || { echo "Папка $1 уже существует" >&2; exit 1; }
mkdir -p "$1"
dir=$(cd "$1" && pwd)
cd "$(dirname "$0")/.."

# Сервер останавливается на время копирования, чтобы база и файлы совпадали.
trap 'docker compose start api >/dev/null' EXIT
docker compose stop api
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > "$dir/db.dump"
docker compose run --rm --no-deps -T api tar -C /data/media -cf - . > "$dir/media.tar"
echo "Копия сохранена в $dir"
