CREATE SCHEMA ods;
CREATE SCHEMA dm;

-- Проекция таблиц ODS из ДЗ2: технический dbt_scd_id в витрине не используется.
CREATE TABLE ods.products (
    product_id integer PRIMARY KEY,
    name text NOT NULL,
    price numeric(12,2) NOT NULL CHECK (price > 0),
    updated_at date NOT NULL
);
CREATE TABLE ods.product_history (
    product_id integer NOT NULL,
    name text NOT NULL,
    price numeric(12,2) NOT NULL CHECK (price > 0),
    updated_at date NOT NULL,
    dbt_valid_from timestamp NOT NULL,
    dbt_valid_to timestamp,
    CHECK (dbt_valid_to IS NULL OR dbt_valid_to > dbt_valid_from)
);
-- Индекс для выборки версий отдельного товара, см. sql/benchmark.sql.
CREATE UNIQUE INDEX history_product_time ON ods.product_history(product_id, dbt_valid_from);
\getenv reader_password BI_READER_PASSWORD
CREATE ROLE bi_reader LOGIN PASSWORD :'reader_password';
GRANT USAGE ON SCHEMA dm TO bi_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA dm TO bi_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA dm GRANT SELECT ON TABLES TO bi_reader;
