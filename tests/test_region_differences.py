"""The trend of the yearly difference between a few regions (a place and its control), which words the homogeneity
warning; the small zones, left out of the pairs and not of the table; and the legend of the charts with many series.
Offline."""

import csv as csvlib
import json
import os
import random
import shutil
import subprocess

import pytest

from monitoreo import assistant, charts, cli, coverage, landcover, readme, report, services, trends, warnings_es

GEE = os.path.join(os.path.dirname(__file__), '..', 'gee')
YEARS = range(1985, 2027)
ARGS = {'variable': 'LSWI', 'sensor': 'Landsat', 'start': '1985-01-01', 'end': '2026-12-31', 'season': ['06-01', '08-31']}


def _series(slopes, noise=None, phi=0.0, seed=1, years=YEARS, shared=2, names=('affected', 'control', 'north', 'south', 'west')):
	"""Yearly values of regions with SLOPES and NOISE, an AR(1) of PHI apart from a variation that they share."""
	random.seed(seed)
	common, out = [random.gauss(0, shared) for _ in years], []
	for name, slope, sd in zip(names, slopes, noise or [1] * len(slopes)):
		e = 0.0
		for i, (year, s) in enumerate(zip(years, common)):
			e = phi * e + random.gauss(0, sd)
			out.append({'region': name, 'part': 0, 'year': year, 'value': slope * i + s + e})
	return out


def _combined(yearly, alpha=0.05):
	return dict(trends.combined_rows(yearly, 'annual', alpha=alpha), region_differences=trends.region_differences(yearly, 'annual', alpha=alpha))


def _row(p, p_ar1, part=0, label='year', a='affected', b='control'):
	return {'region': a, 'other_region': b, 'part': part, 'key': 'year', 'label': label, 'n': 42, 'p_adjusted': p,
	        'significant': None if p is None else p < 0.05, 'p_ar1_adjusted': p_ar1}


def test_the_trend_of_the_difference_is_the_mann_kendall_of_the_yearly_differences():
	yearly = _series((0.1, 0.0))
	row, = trends.region_differences(yearly, 'annual')
	a, b = ({r['year']: r['value'] for r in yearly if r['region'] == n} for n in ('affected', 'control'))
	alone, = trends.trend_rows([{'region': 'd', 'part': 0, 'year': y, 'value': a[y] - b[y]} for y in YEARS], 'annual')
	assert (row['region'], row['other_region'], row['n']) == ('affected', 'control', 42)
	for k in ('tau', 'z', 'p_value', 'slope', 'p_ar1', 'phi'):
		assert row[k] == pytest.approx(alone[k]), k
	assert row['p_adjusted'] == row['p_value'] and row['p_ar1_adjusted'] == row['p_ar1'] and row['significant']


@pytest.mark.parametrize('n, pairs', [(1, 0), (2, 1), (3, 3), (4, 6), (5, 0)])
def test_two_to_four_regions(n, pairs):
	assert len(trends.region_differences(_series([0.0] * n), 'annual')) == pairs


def test_the_same_slope_with_other_noise_is_not_told_as_a_difference():
	"""The homogeneity test compares the Z: with the same slope and 3 times the noise it finds a difference in most cases
	of 42 years; the trend of the difference, in about 5 %."""
	homogeneous = differ = 0
	for seed in range(60):
		c = _combined(_series((0.08, 0.08), noise=(1, 3), shared=0, seed=seed))
		homogeneous += c['regional'][0]['homogeneous'] is False
		differ += c['region_differences'][0]['significant']
	assert homogeneous > 15 and differ <= 8


def test_the_months_are_corrected_together():
	"""A single answer is read from the twelve months: with Holm in each month alone, two places with the same trends
	differed in some month in 34 % of the simulations."""
	false = 0
	for seed in range(60):
		rng = random.Random(seed)
		yearly = [{'region': r, 'part': m, 'year': y, 'value': rng.gauss(0, 1)} for r in 'ab' for m in range(1, 13) for y in range(2000, 2026)]
		rows = trends.region_differences(yearly, 'monthly')
		assert [r['p_adjusted'] for r in rows] == trends.holm([r['p_value'] for r in rows])
		false += any(r['significant'] for r in rows)
	assert len(rows) == 12 and false <= 8
	assert 'by chance alone' not in trends.differences_note(rows, what='regions')


def test_regions_of_the_same_name_are_not_compared():
	assert trends.region_differences(_series((0.1, 0, 0), names=('Park', 'Park', 'control')), 'annual') == []


def _told(p, p_ar1, homogeneous=False):
	return {'regional': [{'part': 0, 'label': 'year', 'homogeneous': homogeneous, 'p_homogeneity': 0.01,
	                      'p_homogeneity_corrected': 0.011}], 'seasonal': [], 'region_differences': [_row(p, p_ar1)]}


@pytest.mark.parametrize('p, p_ar1, homogeneous, en, es', [
	(0.03, 0.14, False, 'may differ: that of their yearly difference is significant, but it does not hold when each year '
	 'depends on the one before (p = 0.03; with MK-AR1, p = 0.14). Take it as a hint', 'un indicio'),
	(0.0004, 0.002, False, 'the trends of the regions differ: that of their yearly difference is significant (p < 0.001; with '
	 'MK-AR1, p = 0.002)', 'son distintas'),
	(0.0004, None, False, 'the trends of the regions differ', 'son distintas'),
	(0.3, 0.5, False, 'the trend of their yearly difference is not significant (p = 0.3; with MK-AR1, p = 0.5)', 'no es significativa'),
	(0.03, 0.14, True, 'may differ', 'un indicio')])
def test_the_homogeneity_warning_says_no_more_than_the_difference(p, p_ar1, homogeneous, en, es):
	text = trends.homogeneity_warning(_told(p, p_ar1, homogeneous))
	assert en in text and 'in its own row' not in text
	spanish = warnings_es.spanish(text)
	assert spanish and es in spanish, spanish
	for word in (' the ', ' of ', ' is ', 'yearly'):
		assert word not in spanish


def test_no_warning_without_any_difference_and_the_old_one_with_many_regions():
	assert trends.homogeneity_warning(_told(0.3, 0.5, True)) is None
	many = dict(_told(0.3, 0.5), region_differences=[])
	assert 'do not share the trend' in trends.homogeneity_warning(many)


def test_the_warning_of_several_parts_of_the_year():
	combined = {'seasonal': [], 'regional': [{'part': m, 'label': trends.part_label('monthly', m), 'homogeneous': m != 3} for m in (1, 2, 3)],
	            'region_differences': [_row(0.01, 0.02, 1), _row(0.03, 0.2, 2), _row(0.6, 0.7, 3)]}
	text = trends.homogeneity_warning(combined)
	assert 'differ (January; 1 of 3 tests)' in text and 'may differ (February; 1 of 3 tests)' in text and '(March; 1 of 3 tests)' in text
	spanish = warnings_es.spanish(text)
	assert spanish and all(m in spanish for m in ('enero', 'febrero', 'marzo')) and ' the ' not in spanish
	both = trends.homogeneity_warning(dict(combined, seasonal=[{'region': 'control', 'homogeneous': False}]))
	spanish = warnings_es.spanish(both)
	assert 'las partes del año' in spanish and 'marzo' in spanish and ' the ' not in spanish


def test_the_note_of_a_place_and_its_control():
	hint = trends.regions_note(_told(0.03, 0.14))
	assert hint.startswith('The trend may differ in 1 of 1 pair of regions (test of the trend of their yearly difference: p = 0.03')
	assert 'affected and control' in hint and '(MK-AR1, p = 0.14)' in hint
	assert 'With fewer than 8 years' in trends.regions_note(_told(0.01, None))
	assert 'Con menos de 8 años' in trends.regions_note(_told(0.01, None), lang='es')
	assert 'tómala como un indicio' in trends.regions_note(_told(0.03, 0.14), lang='es')
	assert trends.regions_note(_told(0.03, 0.01)).startswith('The trend differs in 1 of 1 pair')
	assert trends.regions_note(_told(0.3, 0.4)).startswith('The trend is not shown to differ between regions')
	assert trends.regions_note(_told(0.3, 0.4), lang='es').startswith('No se demuestra que la tendencia cambie entre regiones')


@pytest.fixture
def two(monkeypatch):
	rows = _series((0.1, 0.0))
	monkeypatch.setattr(services, '_seasonal_rows', lambda *a, **k: ([dict(r) for r in rows], 250))
	monkeypatch.setattr(services.areas, 'region', lambda r: r)


def test_the_service_gives_them(two, tmp_path):
	file = str(tmp_path / 't.csv')
	res = services.trend_table({'bbox': [0, 0, 1, 1]}, **ARGS, csv=file)
	assert [(r['region'], r['other_region']) for r in res['region_differences']] == [('affected', 'control')]
	assert res['regions_note'].startswith('The trend differs') and 'zone_differences' not in res
	with open(res['differences_csv'], encoding='utf-8') as f:
		got = list(csvlib.DictReader(f))
	assert list(got[0])[:2] == ['region', 'other_region'] and not any('zone' in c for c in got[0]) and len(got) == 1
	assert {'gelman2006', 'santer2000', 'holm1979'} <= {r['id'] for r in res['references']}
	caption, labels, rows = report.differences_table(res)
	assert caption == res['regions_note'] and 'Other region' in labels and len(rows) == 1


def test_the_command_line_prints_them(two, monkeypatch, capsys):
	monkeypatch.setattr(services, 'init', lambda *a, **k: None)
	cli.main(['trend', '--region', '{"bbox": [0, 0, 1, 1]}', 'LSWI', '--sensor', 'Landsat', '--start', '1985-01-01', '--end', '2026-12-31'])
	out = capsys.readouterr().out
	assert 'Trend of the yearly difference between the regions' in out and 'The trend differs in 1 of 1 pair' in out


def test_the_assistant_refers_to_it():
	result = {'rows': [], 'region_differences': [_row(0.03, 0.14)], 'regional': []}
	assert 'their yearly difference' in assistant.table_figures({}, result)
	assert assistant.table_figures({}, {'rows': []}) == assistant.FIGURES


def test_the_size_of_the_zones():
	"""Water of 1.1 ha and bare ground of 70 ha in some 40,000 ha, as in Cabañeros with CORINE (pixels of 100 m)."""
	sizes = trends.zone_sizes({'Park': {1: 30000.0, 2: 6000.0, 3: 4000.0, 4: 900.0, 5: 70.0, 6: 1.1}}, 100)['Park']
	assert [z for z, s in sizes.items() if s['small']] == [5, 6] == [z for z, s in sizes.items() if not s['compared']]
	assert sizes[1]['zone_ha'] == 30000 and sum(s['zone_percent'] for s in sizes.values()) == pytest.approx(100)
	few = trends.zone_sizes({'Farm': {1: 29.9, 2: 30.0, 3: 31.0}}, 100)['Farm']  # 30 pixels are 30 ha
	assert [s['small'] for s in few.values()] == [True, False, False]
	one = trends.zone_sizes({'Park': {1: 9990.0, 2: 10.0}}, 100)['Park']  # a pair is left: that one
	assert one[2]['small'] and one[2]['compared'] and one[1]['compared']
	every = trends.zone_sizes({'Park': {1: 5000.0, 2: 4000.0, 3: 1.0}}, 100, all_pairs=True)['Park']
	assert every[3]['small'] and every[3]['compared']


def _small(ha=1.1, compared=False, region='Park', label='Water'):
	return {'region': region, 'zone': 6, 'zone_label': label, 'zone_ha': ha, 'zone_percent': min(ha / 400, 50), 'compared': compared}


def test_the_warning_of_the_small_zones():
	text = trends.small_zones_warning([_small(), _small(70, label='Bare ground')])
	assert 'Water (1.1 ha, 0.0028 %)' in text and 'Bare ground (70 ha, 0.17 %)' in text and '"all_pairs": true' in text
	spanish = warnings_es.spanish(text)
	assert '1,1 ha' in spanish and 'fuera de la comparación' in spanish and 'all_pairs' in spanish
	assert 'all_pairs' not in trends.small_zones_warning([_small()], option=False)
	assert 'all the same' in trends.small_zones_warning([_small(compared=True)])
	assert 'de todos modos' in warnings_es.spanish(trends.small_zones_warning([_small(compared=True)]))
	assert 'Park: Water' in trends.small_zones_warning([_small(), _small(region='Farm')]) and trends.small_zones_warning([]) is None


def test_the_service_leaves_them_out_of_the_pairs_not_of_the_table(monkeypatch):
	labels, ha = ['Trees', 'Shrubs', 'Water'], {0: 30000.0, 1: 9000.0, 2: 1.1}
	slopes = iter(())

	def rows(spec, regions, *a, **k):
		z = spec['where'][-1]['z']
		return [{'region': f'Park: {labels[z]}', 'part': 0, 'year': r['year'], 'value': r['value']} for r in
		        _series((0.1, 0.0, 0.3)) if r['region'] == ('affected', 'control', 'north')[z]], 30
	monkeypatch.setattr(services, '_seasonal_rows', rows)
	monkeypatch.setattr(services.variables, 'filled', lambda *a, **k: None)
	monkeypatch.setattr(services.areas, 'region', lambda r: type('R', (), {'map': lambda self, f: self})())
	monkeypatch.setattr(services, '_trend_zones', lambda zones, spec, regions, scale: (
		[(z, labels[z], None, None, {'z': z}) for z in range(3)], {'Park': ha}, regions))
	zones = {'landcover': 'CORINE', 'year': 2018}
	call = lambda z: services.trend_table({'bbox': [0, 0, 1, 1]}, **ARGS, scale=30, zones=z)  # noqa: E731
	with pytest.warns(coverage.SmallZonesWarning, match=r'Water \(1.1 ha'):
		res = call(zones)
	assert [r['zone_label'] for r in res['rows']] == labels and [r['zone_ha'] for r in res['rows']] == list(ha.values())
	assert [(r['zone_label'], r['other_zone_label']) for r in res['zone_differences']] == [('Trees', 'Shrubs')]
	assert [(r['zone_label'], r['compared']) for r in res['small_zones']] == [('Water', False)]
	with pytest.raises(ValueError, match='all_pairs is for the zones of trend_table'):
		services.region_stats({'bbox': [0, 0, 1, 1]}, 'LSWI', 'Landsat', '2020-01-01', '2020-12-31', zones={**zones, 'all_pairs': True})
	with pytest.warns(coverage.SmallZonesWarning, match='all the same'):
		every = call({**zones, 'all_pairs': True})
	assert len(every['zone_differences']) == 3 and every['small_zones'][0]['compared']
	assert list(slopes) == []


def test_all_pairs_is_a_key_of_the_zones():
	services.zones_of({'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [2000], 'all_pairs': True})
	landcover.check_zones({'landcover': 'CORINE', 'year': 2018, 'all_pairs': True})


def test_the_columns_are_explained():
	for name in ('zone_ha', 'zone_percent', 'other_region'):
		assert name in open(readme.__file__, encoding='utf-8').read()
	assert 'zone_ha' in services.TREND_ZONE_COLUMNS and not any('zone' in c for c in services.REGION_DIFFERENCE_COLUMNS)


@pytest.mark.parametrize('n, below', [(2, False), (3, False), (4, True), (6, True)])
def test_the_legend_covers_no_point(monkeypatch, n, below):
	"""With more than three series the legend is under the axes, out of all of them."""
	seen = {}

	def png(fig, path=None):
		fig.canvas.draw()
		seen['fig'] = fig
		return b''
	monkeypatch.setattr(charts, '_png', png)
	yearly = _series([0.0] * n, names=[f'Park: a long name of a zone {i}' for i in range(n)])
	charts.trends_png(yearly, trends.trend_rows(yearly, 'annual'), title='LSWI', source='MonitorEO')
	fig = seen['fig']
	inside, under = fig.axes[0].get_legend(), fig.legends
	assert bool(under) == below and bool(inside) != below
	if below:
		box, axes = under[0].get_window_extent(), fig.axes[0].get_window_extent()
		assert box.y1 <= axes.y0 and len(under[0].get_texts()) == n
		assert box.x0 >= 0 and box.x1 <= fig.bbox.width and box.y0 >= 0


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_earth_engine_app_says_the_same():
	"""The port in gee/core.js: the same differences, notes and warnings, in both languages."""
	series = [_series(s, phi=phi, seed=i) for i, (s, phi) in enumerate([
		((0.1, 0), 0), ((0, 0), 0), ((0.04, 0), 0.5), ((0.05, 0), 0.6), ((0.1, 0, 0, 0.04), 0.3), ((0, 0, 0, 0, 0), 0), ((0.05, 0, 0), 0.5)])]
	series += [_series((0.3, 0), years=range(2000, 2007)), _series((0.1, 0), names=('Park', 'Park')),
	           [dict(r, part=m, value=r['value'] * m) for m in (1, 2, 3) for r in _series((0.05, 0, 0), seed=m)]]
	notes = [[_row(p, q)] for p, q in ((0.03, 0.14), (0.0496, 0.0502), (0.0004, 0.002), (0.3, 0.4), (0.04, None), (None, None))]
	notes += [[_row(0.01, 0.02, m), _row(0.03, 0.2, m, a='north'), _row(0.6, 0.7, m, a='south')] for m in (1,)]
	areas = [{'Park': {'1': 30000.0, '2': 6000.0, '5': 70.0, '6': 1.1}}, {'A': {'1': 29.9, '2': 30.0}, 'B': {'1': 9990.0, '2': 10.0}}]
	def _zone(*a, **k):
		return _small(*a, **{'label': 'Z6', **k})  # (the names of the zones reach the app in its language)
	small = [[_zone()], [_zone(), _zone(70, label='Z5')], [_zone(compared=True)], [_zone(), _zone(1234.6, region='Farm')],
	         [_zone(i + 0.55) for i in range(12)], [_zone(1000000.4), _zone(99.96), _zone(9.96)]]
	script = """
	const fs = require('fs'), path = require('path'), vm = require('vm');
	const nothing = () => new Proxy(function () {}, {get: () => nothing(), apply: nothing});
	global.ee = nothing();
	for (const f of ['catalog.js', 'core.js']) vm.runInThisContext(fs.readFileSync(path.join(process.argv[1], f), 'utf8'), {filename: f});
	const mo = MonitorEO;
	const c = JSON.parse(require('fs').readFileSync(0, 'utf8')), langs = ['en', 'es'];
	console.log(JSON.stringify({
		rows: c.series.map(y => mo.regionDifferences(y, 'annual')),
		notes: c.notes.map(d => langs.map(l => mo.zonesNote(d, 0.05, l, 'regions'))),
		sizes: c.areas.map(a => mo.zoneSizes(a, 100)),
		small: c.small.map(s => langs.map(l => mo.smallZonesWarning(s, l)))}));"""
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps({'series': series, 'notes': notes, 'areas': areas, 'small': small}),
	                     capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	for got, yearly in zip(out['rows'], series):
		want = trends.region_differences(yearly, 'annual')
		assert len(got) == len(want)
		for a, b in zip(got, want):
			for k in ('region', 'other_region', 'n', 'significant', 'p_value', 'p_adjusted', 'p_ar1_adjusted', 'slope', 'phi'):
				assert a[k] == (pytest.approx(b[k], rel=1e-6, abs=1e-9) if isinstance(b[k], float) else b[k]), k
	assert out['notes'] == [[trends.differences_note(d, 0.05, l, 'regions') for l in ('en', 'es')] for d in notes]
	for got, a in zip(out['sizes'], areas):
		assert got == {f: {z: {k: pytest.approx(v) for k, v in s.items()} for z, s in zones.items()}
		               for f, zones in trends.zone_sizes(a, 100).items()}
	for got, s in zip(out['small'], small):
		text = trends.small_zones_warning(s, option=False)
		assert got == [text, warnings_es.spanish(text)]
