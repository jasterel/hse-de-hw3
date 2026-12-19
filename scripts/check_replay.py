"""Проверка фактических CSV-результатов трёх построений витрины."""
import csv
from collections import Counter
from pathlib import Path

def read(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    result = {r["product_id"]: r for r in rows}
    assert len(result) == len(rows), f"Дубликаты ключей в {path}"
    return result

folder = Path(__file__).resolve().parents[1] / "evidence"
first = read(folder / "run_01.csv")
second = read(folder / "run_02.csv")
repeat = read(folder / "run_03.csv")
assert set(first) == {"1", "2"}
assert set(second) == {"1", "2", "3"}
assert first["1"]["current_price"] == "1000.00"
assert second["1"]["current_price"] == "1200.00"
assert second["1"]["first_price"] == "1000.00"
assert first["1"]["version_count"] == "1"
assert second["1"]["version_count"] == "2"
assert second["1"]["refreshed_at"] != first["1"]["refreshed_at"]
assert first["2"] == second["2"], "Неизменившийся Mouse был перезаписан"
assert Counter(r["change_direction"] for r in first.values()) == {"unchanged": 2}
assert Counter(r["change_direction"] for r in second.values()) == {"unchanged": 2, "increased": 1}
assert second == repeat, "Повтор изменил витрину"
print("PASS: Keyboard обновлён, Monitor добавлен, Mouse сохранён без перезаписи.")
print("PASS: повтор второго среза не меняет ни данные, ни refreshed_at.")
