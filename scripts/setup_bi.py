"""Настройка Superset по примеру lesson_5/scripts/setup_bi.py: подключение, dataset, метрики, графики.

Запуск: docker compose exec superset python /app/course_scripts/setup_bi.py
Скрипт использует модели закреплённого Superset 6.0.0. Чужие объекты не удаляет.
"""
import json
import os
from urllib.parse import quote_plus

from superset.app import create_app
from superset import db, security_manager

TITLE = "Каталог товаров — анализ цен"
SLUG = "hw3-prices"
METRICS = [
    ("product_count", "Товаров, шт.", "COUNT(*)", ",.0f"),
    ("avg_price", "Средняя текущая цена, ₽", "AVG(current_price)", ",.2f"),
    ("changed_count", "Товаров с разницей цен, шт.",
     "SUM(CASE WHEN price_delta <> 0 THEN 1 ELSE 0 END)", ",.0f"),
    ("baseline_price", "Первая цена, ₽", "MAX(first_price)", ",.2f"),
    ("actual_price", "Текущая цена, ₽", "MAX(current_price)", ",.2f"),
    ("versions", "Исторических версий, шт.", "SUM(version_count)", ",.0f"),
]


def main():
    app = create_app()
    with app.app_context():
        from superset.models.core import Database
        from superset.connectors.sqla.models import SqlaTable, SqlMetric
        from superset.models.slice import Slice
        from superset.models.dashboard import Dashboard
        admin = security_manager.find_user(username=os.environ.get("SUPERSET_ADMIN_USERNAME", "teacher"))
        if not admin:
            raise RuntimeError("Сначала выполните docker compose run --rm superset-init")
        existing = db.session.query(Dashboard).filter_by(slug=SLUG).one_or_none()
        if existing:
            print(f"Дашборд уже существует: /superset/dashboard/{SLUG}/ (id={existing.id})")
            return

        # Регистрируем подключение только на чтение к аналитической базе.
        database = db.session.query(Database).filter_by(database_name="ДЗ3 — каталог").one_or_none()
        if database is None:
            database = Database(database_name="ДЗ3 — каталог", expose_in_sqllab=True)
            database.sqlalchemy_uri = (
                "postgresql+psycopg2://bi_reader:"
                + quote_plus(os.environ["BI_READER_PASSWORD"]) + "@postgres:5432/"
                + quote_plus(os.environ.get("POSTGRES_DB", "shop_analytics"))
            )
            db.session.add(database)
            db.session.flush()

        # Dataset хранит описание таблицы; сами строки остаются в PostgreSQL.
        dataset = db.session.query(SqlaTable).filter_by(database_id=database.id,
            schema="dm", table_name="product_price").one_or_none()
        if dataset is None:
            dataset = SqlaTable(database=database, schema="dm", table_name="product_price",
                owners=[admin], main_dttm_col="updated_at")
            db.session.add(dataset)
            db.session.flush()
        dataset.fetch_metadata()
        dataset.main_dttm_col = "updated_at"
        dataset.description = "Гранулярность: один товар из ODS. Первая и текущая цены, число версий."
        for name, label, expression, fmt in METRICS:
            metric = next((m for m in dataset.metrics if m.metric_name == name), None)
            if metric is None:
                metric = SqlMetric(metric_name=name, table=dataset)
                db.session.add(metric)
            metric.verbose_name = label
            metric.expression = expression
            metric.d3format = fmt
        db.session.flush()

        # Все графики используют одни и те же сохранённые метрики dataset.
        common = {"datasource": f"{dataset.id}__table", "time_range": "No filter",
            "granularity_sqla": "updated_at", "adhoc_filters": [], "row_limit": 1000}
        specs = [
            ("Товаров в каталоге, шт.", "big_number_total",
             {"metric": "product_count", "y_axis_format": ",.0f"}),
            ("Средняя текущая цена, ₽", "big_number_total",
             {"metric": "avg_price", "y_axis_format": ",.2f"}),
            ("Товаров с разницей цен, шт.", "big_number_total",
             {"metric": "changed_count", "y_axis_format": ",.0f"}),
            ("Первая и текущая цены по товарам, ₽", "echarts_timeseries_bar",
             {"metrics": ["baseline_price", "actual_price"], "x_axis": "product_label",
              "groupby": [], "order_desc": False, "stack": False,
              "y_axis_format": ",.0f", "x_axis_title": "Товар", "y_axis_title": "Цена, ₽"}),
            ("Количество версий по товарам, шт.", "echarts_timeseries_bar",
             {"metrics": ["versions"], "x_axis": "product_label", "groupby": [],
              "order_desc": False, "y_axis_format": ",.0f",
              "x_axis_title": "Товар", "y_axis_title": "Количество версий, шт."}),
        ]
        charts = []
        for name, kind, options in specs:
            chart = db.session.query(Slice).filter_by(slice_name=name,
                datasource_id=dataset.id, datasource_type="table").first()
            if chart is None:
                chart = Slice(slice_name=name, datasource_id=dataset.id,
                    datasource_type="table", owners=[admin])
                db.session.add(chart)
            chart.viz_type = kind
            chart.description = "Источник: dm.product_price. ДЗ3."
            chart.params = json.dumps({**common, "viz_type": kind, **options}, ensure_ascii=False)
            db.session.flush()
            charts.append(chart)

        # Формируем редактируемое расположение: три KPI и два графика ниже.
        positions = {
            "DASHBOARD_VERSION_KEY": "v2",
            "ROOT_ID": {"id": "ROOT_ID", "type": "ROOT", "children": ["GRID_ID"]},
            "GRID_ID": {"id": "GRID_ID", "type": "GRID", "children": ["ROW-1", "ROW-2"], "parents": ["ROOT_ID"]},
            "HEADER_ID": {"id": "HEADER_ID", "type": "HEADER", "meta": {"text": TITLE}},
        }
        for row, row_charts in [(1, charts[:3]), (2, charts[3:])]:
            row_id = f"ROW-{row}"
            ids = [f"CHART-{c.id}" for c in row_charts]
            positions[row_id] = {"id": row_id, "type": "ROW", "children": ids,
                "parents": ["ROOT_ID", "GRID_ID"], "meta": {"background": "BACKGROUND_TRANSPARENT"}}
            for chart, chart_id in zip(row_charts, ids):
                positions[chart_id] = {"id": chart_id, "type": "CHART", "children": [],
                    "parents": ["ROOT_ID", "GRID_ID", row_id], "meta": {
                        "chartId": chart.id, "sliceName": chart.slice_name,
                        "uuid": str(chart.uuid), "width": 4 if row == 1 else 6,
                        "height": 22 if row == 1 else 50}}
        scope = {"rootPath": ["ROOT_ID"], "excluded": []}
        filters = [
            {"id": "NATIVE_FILTER-direction", "name": "Изменение цены", "filterType": "filter_select",
                "targets": [{"datasetId": dataset.id, "column": {"name": "change_direction"}}],
                "scope": scope, "cascadeParentIds": [], "controlValues": {
                    "multiSelect": False, "enableEmptyFilter": False,
                    "defaultToFirstItem": False, "searchAllOptions": False},
                "defaultDataMask": {"extraFormData": {}, "filterState": {}, "ownState": {}},
                "type": "NATIVE_FILTER"},
        ]
        dashboard = Dashboard(dashboard_title=TITLE, slug=SLUG, published=True,
            owners=[admin], slices=charts, position_json=json.dumps(positions, ensure_ascii=False),
            json_metadata=json.dumps({"native_filter_configuration": filters,
                "color_scheme": "supersetColors", "refresh_frequency": 0}, ensure_ascii=False))
        db.session.add(dashboard)
        db.session.commit()
        print(f"ГОТОВО: /superset/dashboard/{SLUG}/; dataset={dataset.id}; 5 графиков и 1 фильтр")


if __name__ == "__main__":
    main()
