"""The change of the trend within the period (monitoreo.trends.slope_change): a rise that stopped years ago is not a rise
that goes on. The albedo of the summers of El Ejido and Tabernas (Landsat, 1985 to 2026, from Earth Engine on 2027-01-01), a straight
trend, series without a change, and what each tool says, in Python, in Spanish and in the port of the Earth Engine app (gee/core.js,
in Node). Without Earth Engine."""

import csv
import json
import math
import os
import random
import shutil
import subprocess
import warnings

import pytest

from monitoreo import assistant, charts, coverage, publish, readme, references, report, services, trends, warnings_es

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
YEARS = [y for y in range(1985, 2027) if y != 2012]  # 2012 without data
EJIDO = [.2311, .2188, .2259, .2524, .2368, .2464, .2613, .2489, .2582, .2541, .2621, .284, .2822, .3119, .3727, .3685, .3372, .287, .3481,
         .3339, .3317, .333, .3166, .3378, .3598, .335, .2984, .3247, .3249, .3298, .3259, .3342, .3293, .3381, .3411, .3354, .3251, .3412,
         .3365, .3296, .3182]
TABERNAS = [.1696, .1641, .1671, .173, .1618, .1615, .1587, .1538, .1614, .1577, .1527, .1592, .1569, .1569, .1607, .1577, .1598, .1619, .1563,
            .1544, .1607, .1564, .1608, .17, .1612, .1537, .145, .1573, .1638, .1618, .163, .171, .1612, .1638, .1595, .154, .1663, .1562,
            .1609, .1628, .1633]


def series(values, region='El Ejido', part=0, years=YEARS):
	return [{'region': region, 'part': part, 'year': y, 'value': v} for y, v in zip(years, values)]


def noise(n, phi, rng):
	x = [rng.gauss(0, 1)]
	for _ in range(n - 1):
		x.append(phi * x[-1] + math.sqrt(1 - phi * phi) * rng.gauss(0, 1))
	return x


def test_the_albedo_of_el_ejido_stopped_rising_about_2000():
	(row,) = trends.trend_rows(series(EJIDO), 'annual')
	assert row['slope'] == pytest.approx(0.00256, abs=5e-5) and row['p_value'] < 0.001  # the slope of the whole period
	assert row['p_change'] < 0.01 and row['change_year'] == 2000
	assert row['slope_until'] == pytest.approx(0.0066, abs=2e-4) and row['p_until'] < 0.01
	assert abs(row['slope_since']) < 2e-4 and row['p_since'] > 0.5
	assert row['step_year'] == 1999  # Landsat 7 begins: 0.312 in 1998, 0.373 in 1999. The data cannot tell both apart
	text = trends.change_warning([row], unit='')
	assert text.startswith('the trend changes within the period (p_change < 0.05): it rose until about 2000 (+0.0066 per year) and has no '
	                       'significant trend since (+0.0000')
	assert 'by chance' not in text  # of a single trend


def test_a_change_that_one_year_does_not_decide():
	for year in (1999, 2002, 2011):
		keep = [(y, v) for y, v in zip(YEARS, EJIDO) if y != year]
		found = trends.slope_change(*zip(*keep))
		assert found['p_value'] < 0.05 and 1998 <= found['year'] <= 2001


def test_a_straight_trend_and_no_change_give_none():
	rng = random.Random(1)
	for slope in (0, 0.1):
		found = 0
		for _ in range(200):
			x = noise(42, 0.3, rng)
			found += trends.slope_change(range(1985, 2027), [v + slope * i for i, v in enumerate(x)])['p_value'] < 0.05
		assert found <= 18  # 3 to 4 % in the simulations of the docstring: 9 % has a probability under 0.001
	(row,) = trends.trend_rows(series([0.1 * i + v for i, v in enumerate(noise(41, 0, random.Random(4)))]), 'annual')
	assert row['significant'] and row['p_change'] > 0.05 and trends.change_warning([row]) is None
	assert all(row[k] is None for k in trends.CHANGE_COLUMNS[1:]) and trends.change_lines(row) == []


def test_most_rises_that_stopped_are_found():
	rng, found = random.Random(2), []
	for _ in range(100):
		x = [v + 5 * min(i, 17) / 17 for i, v in enumerate(noise(42, 0.3, rng))]
		found.append(trends.slope_change(range(1985, 2027), x))
	yes = [f for f in found if f['p_value'] < 0.05]
	assert len(yes) >= 72  # 86 % in those simulations
	assert sum(abs(f['year'] - 2002) <= 6 for f in yes) >= 0.75 * len(yes)


def test_an_abrupt_step_near_an_end_is_named():
	rng, found = random.Random(3), []
	for _ in range(60):
		found.append(trends.slope_change(range(1985, 2027), [v + 5 * (i >= 34) for i, v in enumerate(noise(42, 0, rng))]))
	yes = [f for f in found if f['p_value'] < 0.05]
	assert len(yes) >= 50  # it imitates a change of slope...
	assert sum(f['step'] is not None and abs(f['step'] - 2019) <= 1 for f in yes) >= 0.9 * len(yes)  # ...and the warning says it
	bends = [trends.slope_change(range(1985, 2027), [v + 5 * min(i, 17) / 17 for i, v in enumerate(noise(42, 0, rng))]) for _ in range(60)]
	assert sum(f['step'] is not None for f in bends) <= 25  # 17 % in the simulations


def test_exact_lines():
	years = range(1990, 2020)
	assert trends.slope_change(years, [3.0] * 30)['p_value'] == 1
	assert trends.slope_change(years, [0.01 * y for y in years])['p_value'] == 1
	bent = trends.slope_change(years, [min(y, 2004) * 0.1 for y in years])
	assert bent['year'] == 2004 and bent['p_value'] == trends.CHANGE_P[-1]


def test_it_needs_20_years_and_gaps_do_not_count():
	assert trends.slope_change(YEARS[:19], EJIDO[:19]) is None
	(row,) = trends.trend_rows(series(EJIDO[:19]), 'annual')
	assert all(row[k] is None for k in trends.CHANGE_COLUMNS)
	found = trends.slope_change(YEARS, EJIDO)
	assert trends.slope_change(list(range(1985, 2027)), EJIDO[:27] + [None] + EJIDO[27:]) == found
	assert trends.slope_change(YEARS, [1000 * v + 7 for v in EJIDO])['year'] == found['year']  # whatever the unit
	assert trends.slope_change(YEARS, [1000 * v + 7 for v in EJIDO])['p_value'] == pytest.approx(found['p_value'], rel=1e-6)


def test_the_p_value_follows_its_table():
	for n, cuts in trends.CHANGE_T.items():
		assert list(cuts) == sorted(cuts) and len(cuts) == len(trends.CHANGE_P)
		for t, p in zip(cuts, trends.CHANGE_P):
			assert trends.change_p(-t, n) == pytest.approx(p)
	ps = [trends.change_p(t / 10, 42) for t in range(0, 90)]
	assert ps[0] == 1 and ps == sorted(ps, reverse=True) and ps[-1] == trends.CHANGE_P[-1]


def test_the_words_of_each_case():
	base = dict(change_year=2000, slope_until=0.0066, p_until=0.01, slope_since=-0.02, p_since=0.01)
	assert trends.change_text(base, 'mm') == 'it rose until about 2000 (+0.0066 mm per year) and falls since (-0.020 mm per year)'
	assert '(+0.0066 % per year)' in trends.change_text(base, '[%]')
	assert trends.change_text(dict(base, slope_since=0.002)).endswith('and rises more slowly since (+0.0020 per year)')
	assert trends.change_text(dict(base, slope_since=0.02)).endswith('and rises faster since (+0.020 per year)')
	assert trends.change_text(dict(base, p_until=0.3)).startswith('it has no significant trend until about 2000')
	assert trends.change_text(dict(base, slope_since=0.002), lang='es') == (
		'subió hasta alrededor de 2000 (+0,0066 por año) y sube más despacio desde entonces (+0,0020 por año)')
	neither = dict(base, p_until=0.3, p_since=0.4, step_year=2005)
	assert trends.change_text(neither, '[mm]') == ('its slope changes about 2000, though neither part has a significant trend (+0.0066 mm per year until then, '
	                                             '-0.020 mm per year since), but an abrupt step in 2005 fits at least as well')
	assert trends.change_text(dict(base, step_year=2005), season=('10-01', '06-30')).endswith(', but an abrupt step in 2005-06 fits at least as well')
	for row in (neither, dict(base, step_year=2005), dict(base, p_until=0.3)):  # the same Spanish from the sentence and from its numbers
		said = trends.change_warning([dict(row, region='A', part=0, label='year', p_change=0.01)], unit='days')
		assert trends.change_text(row, 'días', lang='es') in warnings_es.spanish(said)
	ten = [dict(base, region='A', part=i, label='January', p_change=0.01) for i in range(1, 11)]
	assert trends.change_warning(ten).endswith('About 1 of the 10 trends tested may seem to change by chance')
	assert 'about 2000-01 (' in trends.change_text(base, season=('10-01', '06-30'))
	assert trends._signed(1234) == '+1200' and trends._signed(0) == '0' and trends._signed(-3.2e-5) == '-0.000032'


def several():
	"""Two regions with 8 months: every one of them changes in El Ejido."""
	out = []
	for month in range(1, 9):
		out += series(EJIDO, part=month) + series(TABERNAS, 'Tabernas', month)
	return out


def test_the_warning_of_several_trends_and_its_spanish():
	rows = trends.trend_rows(several(), 'monthly')
	text = trends.change_warning(rows, unit='mm')
	assert 'El Ejido January: it rose until about 2000' in text and '; and 13 more. The slope' in text
	assert text.endswith('. About 1 of the 16 trends tested may seem to change by chance')
	for one in (text, trends.change_warning(rows[:1]), trends.change_warning(trends.trend_rows(series(EJIDO) + series(TABERNAS, 'Tabernas'), 'annual'))):
		es = warnings_es.spanish(one)
		assert es.startswith('la tendencia cambia dentro del periodo (p_change < 0,05): ') and 'hasta alrededor de 2000 (+0,0066 ' in es
		assert not any(w in es for w in (' since', 'until', 'trend', 'January', 'per year', '; and'))
	assert 'El Ejido enero: subió hasta' in warnings_es.spanish(text) and '; y 13 más. La pendiente' in warnings_es.spanish(text)


@pytest.fixture
def table(monkeypatch, tmp_path):
	yearly = [dict(r, date=f"{r['year']}-06-01", n_pixels=9, n_images=20, coverage=1.0) for r in series(EJIDO) + series(TABERNAS, 'Tabernas')]
	monkeypatch.setattr(services.areas, 'region', lambda r: r)
	monkeypatch.setattr(services, '_seasonal_rows', lambda *a, **k: (yearly, 30))
	monkeypatch.setattr(services, '_seen_in_part', lambda spec, rows, *a, **k: (rows, []))
	args = dict(region={'wdpa_id': 1}, variable='ALBEDO', sensor='Landsat', start='1985-01-01', end='2026-12-31', season=['06-01', '08-31'])
	with warnings.catch_warnings(record=True) as seen:
		warnings.simplefilter('always')
		res = services.trend_table(**args, csv=str(tmp_path / 't.csv'))
	return args, res, [w for w in seen if w.category is coverage.TrendChangeWarning], yearly


def test_the_table_says_it_everywhere(table, tmp_path):
	args, res, seen, yearly = table
	assert len(seen) == 1 and 'El Ejido: it rose until about 2000 (+0.0066 per year)' in str(seen[0].message)  # without '[unitless]'
	with open(res['csv'], encoding='utf-8') as f:
		rows = list(csv.DictReader(line for line in f if not line.startswith('#')))
	assert rows[0]['change_year'] == '2000' and set(trends.CHANGE_COLUMNS) <= set(rows[0]) <= set(readme.COLUMNS) | {'region'}
	cited = json.dumps(res['references'])
	assert 'Beaulieu' in cited and 'Davies' in cited
	labels, body = report.item_table('trend_table', res)
	assert 'Changes about' in labels and "Sen's slope since then (per year)" in labels
	item = {'tool': 'trend_table', 'args': args, 'result': res}
	assert 'and it changes within the period: it rose until about 2000 (+0.0066' in assistant.key_figures(item)
	es = assistant.key_figures(item, 'es')
	assert 'y cambia dentro del periodo: subió hasta alrededor de 2000 (+0,0066' in es and 'no tiene tendencia significativa desde entonces' in es
	assert charts.trends_png(yearly, res['rows'])[:4] == b'\x89PNG'


def test_the_key_line_of_many_trends_names_those_that_change():
	rng = random.Random(6)
	months = [r for m in range(1, 13) for r in series([-abs(i - 20) / 5 + v / 3 for i, v in enumerate(noise(41, 0, rng))], part=m)]
	rows = trends.trend_rows(months, 'monthly')
	assert all(r['change_year'] for r in rows) and sum(r['significant'] for r in rows) < 4
	item = {'tool': 'trend_table', 'args': {'step': 'monthly'}, 'result': {'rows': rows, 'unit': ''}}
	assert '; 12 change within the period. ' in assistant.key_figures(item) and 'falls since' in assistant.key_figures(item)
	assert '; 12 cambian dentro del periodo. ' in assistant.key_figures(item, 'es')


def test_a_published_report_cites_it_from_20_years_on():
	def ids(end):
		return {r['id'] for r in references.cite('trend_table', {'region': {'wdpa_id': 1}, 'variable': 'NDVI', 'sensor': 'Modis',
		                                                         'start': '2001-01-01', 'end': end})['references']}
	assert {'beaulieu2024', 'davies1987'} <= ids('2020-12-31') and 'beaulieu2024' not in ids('2019-12-31')


def test_without_a_change_the_report_has_no_columns_of_it():
	rows = trends.trend_rows(series([0.1 * i + v for i, v in enumerate(noise(41, 0, random.Random(4)))]), 'annual')
	labels, _ = report.item_table('trend_table', {'rows': rows, 'unit': ''})
	assert 'Changes about' not in labels and "Sen's slope (per year)" in labels


def test_the_viewer(table, tmp_path):
	_, res, _, yearly = table
	rows = publish._read_csv(res['csv'])
	said = publish._trend_changes(rows, 0.05, '', None, 'es')
	assert [c['region'] for c in said] == ['El Ejido', 'Tabernas'] and said[0]['text'].startswith('Subió hasta alrededor de 2000 (+0,0066')
	assert said[0]['label'] is None
	months = [dict(r, label='March', key='m03') for r in rows] + rows
	assert publish._trend_changes(months, 0.05, '', None, 'es')[0]['label'] == 'marzo'
	old = [{k: v for k, v in r.items() if k not in trends.CHANGE_COLUMNS} for r in rows]  # a table made before
	assert publish._trend_changes(old, 0.05, '', None, 'en') == []
	with open(tmp_path / 's.csv', 'w', encoding='utf-8', newline='') as f:
		w = csv.DictWriter(f, ['region', 'date', 'value'], extrasaction='ignore')
		w.writeheader()
		w.writerows(yearly[:41])
	entry = {'csv': 's.csv', 'unit': ''}
	lines = publish._own_trend(entry, str(tmp_path))
	assert [(x['from'], x['to'], x['significant']) for x in lines] == [(1985, 2026, True), (1985, 2000, True), (2000, 2026, False)]
	assert entry['changes'][0]['text'].startswith('It rose until about 2000')
	json.dumps(lines, allow_nan=False)


def test_the_differences_of_zones_do_not_have_it():
	yearly = [{'feature': 'A', 'zone': z, 'zone_label': str(z), 'part': 0, 'year': y, 'value': v}
	          for z, s in ((1, EJIDO), (2, TABERNAS)) for y, v in zip(YEARS, s)]
	(row,) = trends.zone_differences(yearly, 'annual')
	assert not set(trends.CHANGE_COLUMNS) & set(row)


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_earth_engine_app_computes_and_says_the_same():
	rng, yearly = random.Random(7), several()
	yearly += [dict(region=f'S{k}', part=0, year=1985 + i, value=4 * (i >= 34) + v) for k in range(4) for i, v in enumerate(noise(42, 0.3, rng))]
	for k in range(12):  # random series of 18 to 60 years, with gaps, a few of one value
		n, phi = rng.randint(18, 60), rng.choice([0, 0.3, 0.7, 0.95])
		values = [v + 5 * min(i / n, 0.4) * rng.choice([0, 2, -4]) for i, v in enumerate(noise(n, phi, rng))]
		yearly += [dict(region=f'R{k}', part=0, year=1960 + i, value=None if rng.random() < 0.1 else v) for i, v in enumerate(values)]
	yearly += series([5.0] * 41, 'flat') + series([min(y, 2004) * 0.1 for y in YEARS], 'bent')
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO, rows = mo.trendRows(input, 'monthly', 1960, 'en'), out = {rows: rows}, season = ['10-01', '06-30'];
['en', 'es'].forEach(function (lang) {
	var named = mo.trendRows(input, 'monthly', 1960, lang);
	out[lang] = [mo.changeWarning(named, null, 'mm', null, lang), mo.changeWarning(named.slice(0, 1), null, '[unitless]', season, lang)];
});
out.lines = [mo.changeLine(rows[0], 2000), mo.changeLine(rows[0], 2010)];
process.stdout.write(JSON.stringify(out));
"""
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(yearly), capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	rows = trends.trend_rows(yearly, 'monthly', 1960)
	js = {(r['region'], r['part']): r for r in out['rows']}
	assert sum(r['change_year'] is not None for r in rows) > 10 and sum(r['step_year'] is not None for r in rows) > 2
	for r in rows:
		got = js[r['region'], r['part']]
		for k in trends.CHANGE_COLUMNS:
			assert got[k] == (None if r[k] is None else pytest.approx(r[k], rel=1e-6, abs=1e-9)), (r['region'], k)
	one = [next(r for r in rows if r['region'] == out['rows'][0]['region'] and r['part'] == out['rows'][0]['part'])]
	order = [next(r for r in rows if (r['region'], r['part']) == (j['region'], j['part'])) for j in out['rows']]
	want = [trends.change_warning(order, unit='mm'), trends.change_warning(one, season=('10-01', '06-30'))]
	assert out['en'] == want and out['es'] == [warnings_es.spanish(w) for w in want]
	assert out['lines'] == pytest.approx([one[0]['value_until'], one[0]['value_since'] + 10 * one[0]['slope_since']])
