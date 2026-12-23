"""Merge translations into the workbook: tr_merge.py FILE.tsv  (lines: key<TAB>english[<TAB>note])."""
import sys
import openpyxl
sys.path.insert(0, __import__('os').path.dirname(__file__))
from script import XLSX
tr = {}
for ln in open(sys.argv[1], encoding='utf-8'):
    ln = ln.rstrip('\n')
    if not ln.strip() or ln.startswith('#'):
        continue
    parts = ln.split('\t')
    tr[parts[0]] = (parts[1], parts[2] if len(parts) > 2 else None)
wb = openpyxl.load_workbook(XLSX)
n = 0
for ws in wb.worksheets:
    for row in ws.iter_rows(min_row=2):
        k = row[0].value
        if k in tr:
            row[4].value = tr[k][0]
            if tr[k][1]:
                row[5].value = tr[k][1]
            n += 1
# identical Japanese (same speaker) gets the same English
done = {}
for ws in wb.worksheets:
    for row in ws.iter_rows(min_row=2):
        if row[4].value:
            done.setdefault((ws.title, row[1].value, row[3].value), row[4].value)
filled = 0
for ws in wb.worksheets:
    for row in ws.iter_rows(min_row=2):
        k = (ws.title, row[1].value, row[3].value)
        if not row[4].value and k in done:
            row[4].value = done[k]
            filled += 1
print('filled from identical lines:', filled)
wb.save(XLSX)
print('merged', n, 'of', len(tr))
missing = set(tr) - {r[0].value for ws in wb.worksheets for r in ws.iter_rows(min_row=2)}
if missing:
    print('unknown keys:', sorted(missing)[:10])
