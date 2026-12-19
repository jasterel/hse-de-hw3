#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
  1) folder=stage_1 ;;
  2) folder=stage_2 ;;
  actual) folder=actual ;;
  *) echo "Usage: $0 1|2|actual" >&2; exit 1 ;;
esac
docker compose exec -T postgres sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<SQL
BEGIN;
TRUNCATE ods.product_history, ods.products;
\copy ods.products(product_id,name,price,updated_at) FROM '/app/sample_data/$folder/products.csv' WITH (FORMAT csv, HEADER true)
\copy ods.product_history(product_id,name,price,updated_at,dbt_valid_from,dbt_valid_to) FROM '/app/sample_data/$folder/product_history.csv' WITH (FORMAT csv, HEADER true)
COMMIT;
SQL
