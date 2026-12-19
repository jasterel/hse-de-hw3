#!/usr/bin/env bash
# Экспорт только необходимых полей из уже запущенной БД ДЗ2.
set -euo pipefail
cd "$(dirname "$0")/.."
hw2_dir="${1:?Usage: export_hw2.sh /path/to/hw_2}"
mkdir -p sample_data/actual
tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT
# Обе выборки читаем в одной транзакции. PostgreSQL COPY пишет в stdout,
# маркеры разделяют два CSV. ДЗ2 в момент экспорта лучше не запускать.
docker compose --project-directory "$hw2_dir" -f "$hw2_dir/docker-compose.yml" exec -T postgres \
  sh -c 'psql -X -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > "$tmp_dir/export.txt" <<'SQL'
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
COPY (SELECT product_id,name,price,updated_at FROM ods.products ORDER BY product_id) TO STDOUT WITH CSV HEADER;
\echo __HISTORY__
COPY (SELECT product_id,name,price,updated_at,dbt_valid_from,dbt_valid_to FROM ods.product_history ORDER BY product_id,dbt_valid_from) TO STDOUT WITH CSV HEADER;
COMMIT;
SQL
awk '/^__HISTORY__$/ {history=1; next} !history {print}' "$tmp_dir/export.txt" > "$tmp_dir/products.csv"
awk '/^__HISTORY__$/ {history=1; next} history {print}' "$tmp_dir/export.txt" > "$tmp_dir/product_history.csv"
grep -q '^product_id,name,price,updated_at' "$tmp_dir/products.csv"
grep -q '^product_id,name,price,updated_at,dbt_valid_from,dbt_valid_to' "$tmp_dir/product_history.csv"
cp "$tmp_dir/"*.csv sample_data/actual/
echo 'ODS exported to sample_data/actual/'
