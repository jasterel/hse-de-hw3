"""Извлекаем реальные показатели из сохранённых EXPLAIN ANALYZE."""
import re
from pathlib import Path

text = (Path(__file__).resolve().parents[1] / "evidence/benchmark.txt").read_text()
before = text.split('BEFORE: no index', 1)[1].split('AFTER:', 1)[0]
after = text.split('AFTER:', 1)[1]

def stats(plan):
    scan = re.search(r'(Seq Scan|Index Only Scan|Index Scan|Bitmap Heap Scan).*?bench_history', plan)
    elapsed = re.search(r'Execution Time:\s+([0-9.]+) ms', plan)
    # Счётчики первой строки Buffers относятся к верхнему узлу плана.
    line = re.search(r'Buffers:.*?local ([^\r\n]+)', plan)
    if not scan or not elapsed or not line:
        raise ValueError("Не удалось разобрать EXPLAIN; сравнить планы вручную")
    counters = dict(re.findall(r'(hit|read)=(\d+)', line.group(1)))
    buffers = sum(int(counters.get(k, 0)) for k in ('hit', 'read'))
    return scan.group(1), float(elapsed.group(1)), buffers

a, b = stats(before), stats(after)
print(f"До: {a[0]}, Execution Time = {a[1]} ms, local hit+read = {a[2]}")
print(f"После: {b[0]}, Execution Time = {b[1]} ms, local hit+read = {b[2]}")
if b[2]:
    print(f"Отношение количества затронутых буферов до/после: {a[2]/b[2]:.2f}")
if b[1]:
    print(f"Отношение времени до/после: {a[1]/b[1]:.2f}")
print("Время зависит от кеша; эксперимент относится к точечному запросу на масштабированной истории.")
