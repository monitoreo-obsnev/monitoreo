"""The trend test for years that depend on the one before (mk-ar1, monitoreo.trends): its phi and p-value, also with
missing years, beside the test chosen in every table, and the warning when both disagree, in Python, in Spanish and in
the port of the Earth Engine app (gee/core.js, in Node). Without Earth Engine."""

import json
import math
import os
import random
import shutil
import subprocess
import warnings

import pytest

from monitoreo import assistant, coverage, readme, references, report, report_es, services, trends, warnings_es

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')


def ar1(n, phi, rng, slope=0.0):
	x = [rng.gauss(0, 1)]
	for _ in range(n - 1):
		x.append(phi * x[-1] + math.sqrt(1 - phi * phi) * rng.gauss(0, 1))
	return [v + slope * i for i, v in enumerate(x)]


def expected(years, values):
	"""(phi, p) written again from the definition, pair by pair, for the years with a value."""
	n = len(years)
	pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
	slopes = sorted((values[j] - values[i]) / (years[j] - years[i]) for i, j in pairs)
	k = len(slopes)
	slope = (slopes[(k - 1) // 2] + slopes[k // 2]) / 2
	d = [v - slope * y for y, v in zip(years, values)]
	mean = sum(d) / n
	products = [(d[i] - mean) * (d[i + 1] - mean) for i in range(n - 1) if years[i + 1] - years[i] == 1]
	r = sum(products) / len(products) / (sum((x - mean) ** 2 for x in d) / (n - 1)) if products else 0
	phi = min(max((n * r + 2) / (n - 4), 0), 0.99)
	factor = 1 + 2 / (n * (n - 1) * (n - 2)) * sum(
		(n - i) * (n - i - 1) * (n - i - 2) * 6 / math.pi * math.asin(phi ** i / 2) for i in range(1, n - 2))
	s = sum((values[j] > values[i]) - (values[j] < values[i]) for i, j in pairs)
	z = max(abs(s) - 1, 0) / math.sqrt(n * (n - 1) * (2 * n + 5) / 18 * factor)
	return phi, math.erfc(z / math.sqrt(2))


def test_phi_and_p_also_with_missing_years():
	rng = random.Random(3)
	for case in range(60):
		n = rng.randint(8, 40)
		values = ar1(n, rng.choice([0, 0.3, 0.7]), rng, 0.03)
		keep = sorted(rng.sample(range(n), max(8, int(n * rng.choice([1, 0.8, 0.6])))))
		years, values = [2000 + i for i in keep], [values[i] for i in keep]
		phi, p = expected(years, values)
		got, mk = trends.trend_test(years, values, 'mk-ar1'), trends.trend_test(years, values)
		assert got['p_value'] == pytest.approx(p, rel=1e-9) and trends.ar1_test(years, values)['phi'] == pytest.approx(phi, abs=1e-9)
		assert got['tau'] == mk['tau'] and got['p_value'] >= mk['p_value'] and got['n_ratio'] >= 1 and got['r1'] is None
		(row,) = trends.trend_rows([{'region': 'R', 'part': 0, 'year': y, 'value': v} for y, v in zip(years, values)], 'annual')
		assert (row['p_value'], row['p_ar1']) == (mk['p_value'], got['p_value']) and row['n_ratio'] is None


def test_few_years_a_line_and_equal_values():
	"""Under 8 years phi cannot be estimated (2 / (n - 4) with r = 0); values on a line, or all equal, have no autocorrelation of their own: that of
	the rounding is not taken."""
	few = trends.trend_test(range(2001, 2008), [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0], 'mk-ar1')
	assert few['n'] == 7 and few['tau'] is few['z'] is few['p_value'] is None
	assert trends.ar1_test(range(8), range(8))['p_value'] < 0.05  # a perfect line of 8 years resists it
	for values in ([0.1 * i for i in range(20)], [1e6 + 0.1 * i for i in range(20)], [7.0] * 20):
		assert trends.ar1_test(range(2000, 2020), values)['phi'] == pytest.approx(2 / 16)
	# years that never follow one another: no pair, r = 0
	assert trends.ar1_test(range(2000, 2020, 2), [3, 1, 4, 1, 5, 9, 2, 6, 5, 3])['phi'] == pytest.approx(2 / 6)


def test_fewer_false_trends_than_the_others():
	"""600 series of 26 years without a trend, phi 0.45: the share significant at 0.05 (in the study with 20,000: mk 19 %,
	mk-ar1 7 %)."""
	rng = random.Random(11)
	years, found = list(range(26)), {'mk': 0, 'mk-ar1': 0}
	for _ in range(600):
		x = ar1(26, 0.45, rng)
		for test in found:
			found[test] += trends.trend_test(years, x, test)['p_value'] < 0.05
	assert found['mk'] / 600 > 0.14 and found['mk-ar1'] / 600 < 0.10


def rows_of(**series):
	return [{'region': r, 'part': p, 'year': 2001 + i, 'value': v} for (r, p), s in series['s'].items() for i, v in enumerate(s)]


def dependent():
	"""A series of 26 years significant with Mann-Kendall and not with mk-ar1, and one significant with both."""
	rng = random.Random(5)
	while True:
		x = ar1(26, 0.6, rng)
		if trends.trend_test(range(26), x)['p_value'] < 0.03 and trends.ar1_test(range(26), x)['p_value'] > 0.08:
			return x, [0.3 * i + rng.gauss(0, 1) for i in range(26)]


def test_the_warning_names_the_trends_that_do_not_resist():
	weak, strong = dependent()
	yearly = rows_of(s={('A', 1): weak, ('A', 7): strong, ('B', 1): strong, ('B', 7): weak})
	rows = trends.trend_rows(yearly, 'monthly')
	text = trends.ar1_warning(rows)
	assert text.startswith('2 of the 4 significant trends (A January, B July) are not significant with MK-AR1 (p_ar1 >= 0.05)')
	es = warnings_es.spanish(text)
	assert es.startswith('2 de las 4 tendencias significativas (A enero, B julio) no lo son con MK-AR1 (p_ar1 >= 0,05)')
	assert trends.ar1_warning([r for r in rows if r['region'] == 'A' and r['part'] == 7]) is None
	one = trends.ar1_warning(trends.trend_rows(rows_of(s={('A', 0): weak}), 'annual'))
	assert one.startswith('the only significant trend is not significant with MK-AR1')
	assert warnings_es.spanish(one).startswith('la única tendencia significativa no lo es con MK-AR1 (p_ar1 >= 0,05)')
	# regions whose name is a number, or has that of a month
	named = trends.ar1_warning([dict(r, region={'A': 7, 'B': 'May Creek'}[r['region']], label='July') for r in rows])
	assert '(7 July, May Creek July)' in named and '(7 julio, May Creek julio)' in warnings_es.spanish(named)
	high = [dict(rows[0], p_ar1=0.01, phi=0.8), dict(rows[1], p_ar1=0.2)]
	both = trends.ar1_warning(high, test='tfpw')
	assert 'TFPW may see' in both and 'the years of 1 significant trend (January) depend much' in both
	assert 'los años de 1 tendencia significativa (enero) dependen mucho' in warnings_es.spanish(both)


def test_the_tests_that_do_not_mend_it():
	assert trends.test_warning('mk') is None and trends.test_warning('mk-ar1') is None
	for test, share in (('hamed-rao', 16), ('tfpw', 14)):
		text = trends.test_warning(test)
		assert f'{share} % instead of 5 %' in text and 'Mejor la prueba mk-ar1' in warnings_es.spanish(text)


def test_the_common_trend():
	"""The seasonal and the regional Kendall tests with p_ar1: p_corrected with its z divided by sqrt(n/n*)."""
	weak, _ = dependent()
	rng = random.Random(2)
	months = {('A', m): [v + rng.gauss(0, 0.2) for v in weak] for m in range(1, 13)}
	out = trends.combined_rows(rows_of(s=months), 'monthly')
	(c,) = out['seasonal']
	assert c['phi'] > 0.3 and c['p_ar1'] > c['p_corrected']
	z = c['z_corrected'] / math.sqrt(trends.ar1_ratio(26, c['phi']))
	assert c['p_ar1'] == pytest.approx(math.erfc(abs(z) / math.sqrt(2)))
	out['seasonal'][0].update(significant=True, p_ar1=0.2)
	text = trends.combined_ar1_warning(dict(out, regional=[dict(c, label='July'), dict(c, label='May', p_ar1=0.001)]))
	assert text.startswith('the common trend of the seasonal Kendall test and the common trend of the regional Kendall test (July) are')
	assert warnings_es.spanish(text).startswith('la tendencia común de la prueba de Kendall estacional y la tendencia común de la '
	                                              'prueba de Kendall regional (julio) no son significativas')
	assert text.endswith('they rest on taking the years as independent')
	two = trends.combined_ar1_warning({'seasonal': [dict(c, region=r, significant=True, p_ar1=0.2) for r in (3, 'P (n) and the rest', 'Q')],
	                                   'regional': []})
	assert '(3, P (n) and the rest, Q) is not' in two and '(3, P (n) and the rest, Q) no es' in warnings_es.spanish(two)
	assert trends.combined_ar1_warning({'seasonal': [], 'regional': []}) is None


def test_the_differences_between_zones():
	"""p_ar1 of the difference of each pair of zones, corrected with Holm, and the warning of those that do not resist it."""
	weak, strong = dependent()
	zones = {1: [0.0] * 26, 2: weak, 3: strong}
	yearly = [{'feature': 'A', 'zone': z, 'zone_label': str(z), 'part': 0, 'year': 2001 + i, 'value': v}
	          for z, s in zones.items() for i, v in enumerate(s)]
	rows = trends.zone_differences(yearly, 'annual')
	assert [r['p_ar1_adjusted'] for r in rows] == trends.holm([r['p_ar1'] for r in rows])
	assert trends.zones_ar1_warning([dict(r, significant=True, p_ar1_adjusted=0.01) for r in rows]) is None
	text = trends.zones_ar1_warning([dict(r, significant=True, p_ar1_adjusted=p) for r, p in zip(rows, (0.01, 0.2, 0.3))])
	assert text.startswith('2 of the 3 significant differences between the trends of the zones do not resist MK-AR1 (p_ar1_adjusted >= 0.05)')
	assert warnings_es.spanish(text).startswith('2 de las 3 diferencias significativas entre las tendencias de las zonas no resisten MK-AR1 '
	                                            '(p_ar1_adjusted >= 0,05), que tiene')


def test_a_map_of_a_short_period_is_refused():
	spec = services.make_spec('NDVI', 'Modis', '2015-01-01', '2021-12-31', metric='mean')
	with pytest.raises(ValueError, match='needs 8 years with data, and the period has 7'):
		trends.trend_image(spec, None, 250, test='mk-ar1')


def test_the_table_warns_and_describes_itself(monkeypatch, tmp_path):
	weak, _ = dependent()
	yearly = [dict(r, n_pixels=9, n_images=20, coverage=1.0) for r in rows_of(s={('A', 0): weak})]
	monkeypatch.setattr(services.areas, 'region', lambda r: r)
	monkeypatch.setattr(services, '_seasonal_rows', lambda *a, **k: (yearly, 250))
	monkeypatch.setattr(services, '_seen_in_part', lambda spec, rows, *a, **k: (rows, []))
	args = dict(region={'wdpa_id': 1}, variable='NDVI', sensor='Modis', start='2001-01-01', end='2026-12-31')
	with pytest.warns(coverage.AutocorrelationWarning, match='not significant with MK-AR1'):
		res = services.trend_table(**args, csv=str(tmp_path / 't.csv'))
	(row,) = res['rows']
	assert row['significant'] and row['p_ar1'] > 0.05 and row['phi'] > 0.2
	head = [line for line in open(res['csv'], encoding='utf-8') if not line.startswith('#')][0]
	assert 'p_ar1' in head and 'phi' in head and {'p_ar1', 'phi'} <= set(readme.COLUMNS)
	assert 'Marriott' in json.dumps(res['references']) and 'Giersbergen' in json.dumps(res['references'])
	labels, body = report.item_table('trend_table', res)
	assert 'p-value (MK-AR1)' in labels and 'φ' in labels
	with warnings.catch_warnings(record=True) as seen:
		warnings.simplefilter('always')
		services.trend_table(**args, test='tfpw')
	assert any('TFPW finds more false trends' in str(w.message) for w in seen)
	item = {'tool': 'trend_table', 'args': args, 'result': res}
	assert 'significant at 0.05, but not if each year depends on the one before (MK-AR1, p = ' in assistant.key_figures(item)
	assert 'significativa al 0,05, pero no si cada año depende del anterior (MK-AR1, p = ' in assistant.key_figures(item, 'es')


def test_it_is_cited_and_named():
	ids = {r['id'] for r in references.cite('trend_map', {'region': {'wdpa_id': 1}, 'variable': 'NDVI', 'sensor': 'Modis',
	                                                       'start': '2001-01-01', 'end': '2020-12-31', 'test': 'mk-ar1'})['references']}
	assert {'hamed1998', 'marriott1954', 'vangiersbergen2005', 'mann1945'} <= ids
	text = dict(report.item_facts('trend_map', {'test': 'mk-ar1', 'region': {'wdpa_id': 1}}))['Trend test']
	assert 'MK-AR1' in text and trends.test_note('mk-ar1') == ', MK-AR1 test'
	assert 'corregida por la autocorrelación de primer orden' in report_es.fact('Trend test', text)[1]


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_earth_engine_app_warns_the_same():
	weak, strong = dependent()
	yearly = rows_of(s={('A', 1): weak, ('A', 7): strong, ('B', 1): strong, ('B', 7): weak})
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO, out = {};
['en', 'es'].forEach(function (lang) {
	var rows = mo.trendRows(input, 'monthly', 2001, lang), high = rows.map(function (r) { return Object.assign({}, r, {p_ar1: 0.01, phi: 0.8}); });
	var one = mo.trendRows(input.filter(function (r) { return r.region === 'A' && r.part === 1; }), 'monthly', 2001, lang);
	out[lang] = [mo.ar1Warning(one, null, 'mk', lang), mo.ar1Warning(rows, null, 'mk', lang), mo.ar1Warning(high, 0.05, 'tfpw', lang), mo.testWarning('tfpw', lang),
		mo.testWarning('hamed-rao', lang), mo.testWarning('mk-ar1', lang)];
});
process.stdout.write(JSON.stringify(out));
"""
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(yearly), capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	rows = trends.trend_rows(yearly, 'monthly')
	want = [trends.ar1_warning([r for r in rows if r['region'] == 'A' and r['part'] == 1]), trends.ar1_warning(rows), trends.ar1_warning([dict(r, p_ar1=0.01, phi=0.8) for r in rows], test='tfpw'),
	        trends.test_warning('tfpw'), trends.test_warning('hamed-rao'), None]
	assert out['en'] == want
	assert out['es'] == [w and warnings_es.spanish(w) for w in want]
