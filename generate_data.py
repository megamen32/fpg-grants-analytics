"""Генерация data.js для публичного сайта-аналитики ФПГ.

Читает готовые CSV/JSON из ../parsePresidentFond/docs и detailed_projects.json
(для гистограммы сумм) и пишет data.js с агрегатами.

Запуск: /home/roomhacker/PycharmProjects/parsePresidentFond/.venv/bin/python generate_data.py
"""
import csv
import json
import os
import re

import ijson

SITE = os.path.dirname(os.path.abspath(__file__))
SRC = '/home/roomhacker/PycharmProjects/parsePresidentFond'


def read_csv(path):
    with open(path, encoding='utf-8-sig') as f:
        return list(csv.reader(f, delimiter=';'))


year_rows = read_csv(f'{SRC}/docs/by_year.csv')[1:]
by_year = [{'y': r[0], 'n': int(r[1]), 'sum': round(float(r[2]) / 1e9, 2), 'wins': int(r[3])} for r in year_rows]

dirs = read_csv(f'{SRC}/docs/directions.csv')[1:]
directions = [{'name': r[0], 'n': int(r[1]), 'sum': round(float(r[2]) / 1e9, 2), 'wins': int(r[3])} for r in dirs]

regs = read_csv(f'{SRC}/docs/regions.csv')[1:]
regions = [{'name': r[0], 'n': int(r[1]), 'sum': round(float(r[2]) / 1e9, 2)} for r in regs]

cont = read_csv(f'{SRC}/docs/contests.csv')[1:]
contests = [{'name': r[0], 'n': int(r[1]), 'sum': round(float(r[2]) / 1e9, 2), 'wins': int(r[3]), 'cr': float(r[4])} for r in cont]

orgs = read_csv(f'{SRC}/docs/organizations_top.csv')[1:]
orgs_top = [{'name': r[0], 'inn': r[1], 'region': r[2], 'n': int(r[3]), 'wins': int(r[4]), 'cr': float(r[5]),
             'sum': round(float(r[6]) / 1e9, 2)} for r in orgs]

amounts = json.load(open(f'{SRC}/docs/amounts.json', encoding='utf-8'))

NUM_RE = re.compile(r'[^\d,]')


def to_num(s):
    if not s:
        return None
    try:
        return float(NUM_RE.sub('', s).replace(',', '.'))
    except ValueError:
        return None


NBINS = 40
edges = [round(i * 0.5, 1) for i in range(NBINS + 1)]
hist = [0] * NBINS
over = 0
n = 0
with open(f'{SRC}/detailed_projects.json', 'rb') as f:
    for p in ijson.items(f, 'item'):
        a = to_num(p.get('requested_amount'))
        if a is None:
            continue
        m = a / 1e6
        n += 1
        if m >= edges[-1]:
            over += 1
        else:
            for i in range(NBINS - 1, -1, -1):
                if m >= edges[i]:
                    hist[i] += 1
                    break

data = {
    'generated': '2026-09-07',
    'source': 'президентскиегранты.рф, выгрузка 2026-09-07',
    'totals': {
        'n': amounts['n_total'], 'wins': amounts['n_winners'],
        'sum_all_bln': round(amounts['sum_all'] / 1e9, 1),
        'sum_won_bln': round(amounts['sum_won'] / 1e9, 1),
        'median_all': amounts['median_all'], 'median_won': amounts['median_won'],
        'mean_all': amounts['mean_all'], 'mean_won': amounts['mean_won'],
    },
    'by_year': by_year,
    'directions': directions,
    'regions': regions[:20],
    'contests': contests,
    'orgs_top': orgs_top,
    'hist': {'edges': edges, 'counts': hist, 'over': over, 'n': n},
}
with open(os.path.join(SITE, 'data.js'), 'w', encoding='utf-8') as f:
    f.write('const DATA = ')
    json.dump(data, f, ensure_ascii=False)
    f.write(';\n')
print('data.js written, orgs_top:', len(orgs_top), 'hist n:', n, 'over:', over)
