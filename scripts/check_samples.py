"""Локальная проверка подготовленных срезов (не заменяет dbt build)."""
import csv
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'sample_data'
for stage, expected in [('stage_1', (2, 2, Decimal('750.00'), 0)),
                        ('stage_2', (3, 4, Decimal('3566.67'), 1))]:
    with (root / stage / 'products.csv').open() as f:
        products = list(csv.DictReader(f))
    with (root / stage / 'product_history.csv').open() as f:
        history = list(csv.DictReader(f))
    assert len({p['product_id'] for p in products}) == len(products)
    versions = defaultdict(list)
    for h in history:
        versions[h['product_id']].append(h)
    assert set(versions) == {p['product_id'] for p in products}
    changes = 0
    for p in products:
        h = sorted(versions[p['product_id']], key=lambda x: x['dbt_valid_from'])
        assert len([r for r in h if not r['dbt_valid_to']]) == 1
        assert h[-1]['dbt_valid_to'] == ''
        assert h[-1]['name'] == p['name']
        assert Decimal(h[-1]['price']) == Decimal(p['price'])
        for a,b in zip(h, h[1:]):
            assert a['dbt_valid_from'] < a['dbt_valid_to'] <= b['dbt_valid_from']
        changes += Decimal(p['price']) != Decimal(h[0]['price'])
    average = (sum(Decimal(p['price']) for p in products)/len(products)).quantize(Decimal('0.01'))
    result = len(products), len(history), average, changes
    assert result == expected, (stage, result, expected)
    print(f"PASS {stage}: products={result[0]}, versions={result[1]}, average_price={result[2]}, changed={result[3]}")
