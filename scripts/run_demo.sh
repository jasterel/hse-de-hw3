#!/usr/bin/env bash
# Демонстрация на отдельных учебных данных ДЗ3, без изменений ДЗ2.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p evidence
db() {
  docker compose exec -T postgres sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" "$@"' sh "$@"
}
dbt() {
  docker compose run --rm tools dbt "$@"
}
save_result() {
  db -f /app/sql/check_mart.sql | tee "evidence/run_$1.txt"
  db --csv -c 'select * from dm.product_price order by product_id' > "evidence/run_$1.csv"
}

# Начинаем демонстрацию с первого среза. Только здесь полный refresh.
bash scripts/load_ods.sh 1
dbt build --full-refresh 2>&1 | tee evidence/dbt_01.log
save_result 01

bash scripts/load_ods.sh 2
dbt build 2>&1 | tee evidence/dbt_02.log
save_result 02

# Повтор того же входа и без полного refresh.
bash scripts/load_ods.sh 2
dbt build 2>&1 | tee evidence/dbt_03.log
save_result 03

python3 scripts/check_replay.py | tee evidence/replay_check.txt
db -f /app/sql/check_bi.sql | tee evidence/bi_sql_check.txt
db -f /app/sql/benchmark.sql | tee evidence/benchmark.txt
python3 scripts/summarize_benchmark.py | tee evidence/benchmark_summary.txt
