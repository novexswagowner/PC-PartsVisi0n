#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
backup_dir="$(realpath "${1:?Usage: bash deploy/restore-mlflow.sh /path/to/backup}")"
compose=(docker compose --env-file .env.vps -f compose.vps.yaml)

(cd "$backup_dir" && sha256sum -c SHA256SUMS)
"${compose[@]}" up -d --wait postgres
"${compose[@]}" build mlflow

# Restore only into a fresh database and artifact volume.
tables=$("${compose[@]}" exec -T postgres psql -U mlflow -d mlflow -Atc "SELECT count(*) FROM pg_tables WHERE schemaname = 'public';")
if [[ "$tables" != 0 ]]; then
    echo 'Destination database already contains tables. Use a fresh deployment.' >&2
    exit 1
fi
"${compose[@]}" run --rm --no-deps --entrypoint sh mlflow -c 'test -z "$(ls -A /mlartifacts)"'

"${compose[@]}" run --rm --no-deps -v "$backup_dir:/backup:ro" --entrypoint tar mlflow -xzf /backup/mlartifacts.tar.gz -C /mlartifacts
"${compose[@]}" cp "$backup_dir/mlflow.dump" postgres:/tmp/mlflow.dump
"${compose[@]}" exec -T postgres pg_restore -U mlflow -d mlflow --no-owner --no-acl --exit-on-error --single-transaction /tmp/mlflow.dump
"${compose[@]}" exec -T postgres rm /tmp/mlflow.dump
"${compose[@]}" up -d --wait
