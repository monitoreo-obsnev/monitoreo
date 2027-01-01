"""The trend table by zones (elevation bands, land covers): the trend of the yearly difference between each pair of
zones, corrected for their number with Holm (1979), what the result says of it and the same in every tool. One trend
significant and another not is not evidence of a difference (Gelman & Stern 2006)."""

import csv as csvlib
import json
import math
import os
import random
import shutil
import subprocess

import pytest

from monitoreo import assistant, cli, parameters, readme, report, services, trends, warnings_es

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEE = os.path.join(ROOT, 'gee')
REGION = {'bbox': [0.9, 42.5, 1.1, 42.6]}
ZONES = {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [2000, 2400]}
LABELS = ['below 2000 m', '2000 to 2400 m', '2400 m or more']
SCD = {'variable': 'SCD', 'sensor': 'Modis', 'start': '2000-10-01', 'end': '2026-06-30', 'metric': 'days',
       'season': ['10-01', '06-30']}


def _yearly(slopes, noise=1.0, shared=8.0, years=range(2000, 2026), seed=1, feature='Park', part=0):
	"""Yearly values of a zone per slope: a noise shared by all of them (the winter) and one of its own."""
	rng = random.Random(seed)
	winter = {y: rng.gauss(0, shared) for y in years}
	return [{'region': f'{feature}: {LABELS[z]}', 'feature': feature, 'zone': z, 'zone_label': LABELS[z],
	         'zone_from': [None, 2000, 2400][z], 'zone_to': [2000, 2400, None][z], 'part': part, 'year': y,
	         'date': f'{y}-10-01', 'n_pixels': 90, 'coverage': 1.0,
	         'value': 100 + s * (y - 2000) + winter[y] + rng.gauss(0, noise)} for z, s in enumerate(slopes) for y in years]


def test_holm():
	"""By hand: 0.01 x 3, 0.02 x 2 and 0.04, none lower than the one before it."""
	assert trends.holm([0.04, 0.01, 0.02]) == pytest.approx([0.04, 0.03, 0.04])
	assert trends.holm([0.03, None, 0.02]) == pytest.approx([0.04, None, 0.04])  # not tested, not counted
	assert trends.holm([0.9, 0.8]) == [1.0, 1.0] and trends.holm([]) == [] and trends.holm([None]) == [None]


def test_the_difference_and_not_the_significance_of_each_zone():
	"""The case of the daily check: the winters of every band go together, so their own trends are lost in them (or one
	comes out significant and another not) while their difference is well known."""
	same = _yearly([-0.5, -0.5, -0.5])
	found = trends.zone_differences(same, 'annual')
	assert [(r['zone'], r['other_zone']) for r in found] == [(0, 1), (0, 2), (1, 2)]
	assert not any(r['significant'] for r in found) and all(r['n'] == 26 and r['region'] == 'Park' for r in found)
	mixed = _yearly([-0.4] * 3, noise=3, seed=8)  # the same trend, and one of the zones is not significant
	assert sorted(round(r['p_value'], 2) for r in trends.trend_rows(mixed, 'annual', 2000)) == [0.02, 0.05, 0.11]
	assert not any(r['significant'] for r in trends.zone_differences(mixed, 'annual'))
	other = _yearly([-0.5, -0.5, 0.5])
	found = trends.zone_differences(other, 'annual')
	assert [r['significant'] for r in found] == [False, True, True]
	assert found[1]['slope'] == pytest.approx(-1, abs=0.15)  # zone minus other_zone
	assert all(r['p_adjusted'] >= r['p_value'] for r in found)


def test_the_test_of_a_pair_is_the_mann_kendall_of_its_differences():
	rows = _yearly([0, 0.3])
	values = {(r['zone'], r['year']): r['value'] for r in rows}
	years = sorted({r['year'] for r in rows})
	by_hand = [values[0, y] - values[1, y] for y in years]
	n, tau, z, p = trends.mann_kendall(years, by_hand)
	r, = trends.zone_differences(rows, 'annual', 2000)
	assert (r['n'], r['tau'], r['z'], r['p_value'], r['p_adjusted']) == pytest.approx((n, tau, z, p, p))


def test_only_the_years_of_both_zones_and_each_part_and_feature_apart():
	rows = _yearly([0, 1], part=1) + _yearly([0, 0], part=2) + _yearly([0, 1], feature='Other', part=1)
	for r in rows:
		if r['feature'] == 'Park' and r['part'] == 1 and r['zone'] == 1 and r['year'] < 2005:
			r['value'] = None
	found = trends.zone_differences(rows, 'monthly', 2000)
	assert [(r['region'], r['part'], r['n']) for r in found] == [('Other', 1, 26), ('Park', 1, 21), ('Park', 2, 26)]
	assert found[1]['first_year'] == 2005 and [r['significant'] for r in found] == [True, True, False]
	assert all(r['p_adjusted'] == r['p_value'] for r in found)  # a pair in each: nothing to correct
	few = trends.zone_differences(_yearly([0, 1], years=[2000]), 'annual')
	assert few[0]['p_value'] is None and few[0]['p_adjusted'] is None and few[0]['significant'] is False


@pytest.mark.parametrize('seed', [3])
def test_equal_trends_seldom_differ(seed):
	"""The error of the test, with equal trends: some pair in about 5 % of the cases or fewer, where comparing which
	zones are significant would find a difference far more often."""
	naive = tested = 0
	for i in range(300):
		rows = _yearly([0.05] * 3, noise=0.77, shared=0.63, seed=1000 * seed + i)
		own = {r['significant'] for r in trends.trend_rows(rows, 'annual', 2000)}
		naive += len(own) > 1
		tested += any(r['significant'] for r in trends.zone_differences(rows, 'annual', 2000))
	assert tested / 300 < 0.08 and naive / 300 > 0.3


def test_the_note_in_both_languages():
	same, other = (trends.zone_differences(_yearly(s), 'annual') for s in ([0, 0, 0], [-0.5, -0.5, 0.5]))
	note = trends.zones_note(same)
	assert note.startswith('The trend is not shown to differ between zones (0 of 3 pairs') and 'not evidence' in note
	assert 'nor does this prove that they are equal' in note
	assert trends.zones_note(same, lang='es').startswith('No se demuestra que la tendencia cambie entre zonas (0 de 3 pares')
	note = trends.zones_note(other)
	assert '2 of 3 pairs' in note and 'below 2000 m and 2400 m or more; 2000 to 2400 m and 2400 m or more.' in note
	assert note.endswith('that of the other is not.')
	es = trends.zones_note(other, lang='es')
	assert 'menos de 2000 m y 2400 m o más' in es and '< 0,05' in es and 'below' not in es
	assert 'nothing to compare' in trends.zones_note([]) and 'nada que comparar' in trends.zones_note([], lang='es')
	alone = trends.zone_differences(_yearly([0, 1], years=[2000]), 'annual')
	assert 'cannot be compared' in trends.zones_note(alone)
	short = trends.zone_differences(_yearly([0, 5, 10], years=range(2000, 2005)), 'annual')  # p 0.027 at best, by 3 pairs
	assert 'too few years' in trends.zones_note(short) and 'pocos años' in trends.zones_note(short, lang='es')
	enough = trends.zone_differences(_yearly([0, 5, 10], years=range(2000, 2006)), 'annual')
	assert '3 of 3 pairs' in trends.zones_note(enough)
	many = [dict(r, region=f'R{i}') for i in range(2300) for r in enough[:1]]
	assert 'of 2300, up to about 120 would' in trends.zones_note(many)
	months = [r for p in range(1, 13) for r in _yearly([0, 1 if p == 5 else 0], part=p, seed=p)]
	note = trends.zones_note(trends.zone_differences(months, 'monthly'))  # each month tested apart
	assert 'of 12 comparisons' in note and 'of 12, up to about 0.6 would show some difference by chance alone' in note
	assert 'de 12, en hasta unos 0,6 saldría' in trends.zones_note(trends.zone_differences(months, 'monthly'), lang='es')


def _months(late=10, gap=True):
	"""Two zones with the same months, warming from July to December; the second one without its first six from 2010."""
	rng = random.Random(3)
	shared = {(y, m): m + (0.1 * (y - 2000) if m > 6 else 0) + rng.gauss(0, 0.2) for y in range(2000, 2026) for m in range(1, 13)}
	return [{'region': f'Park: {LABELS[z]}', 'feature': 'Park', 'zone': z, 'zone_label': LABELS[z], 'part': m, 'year': y,
	         'value': v} for z in (0, 1) for (y, m), v in shared.items() if not (gap and z and m < 7 and y >= 2000 + late)]


def test_the_months_that_only_one_zone_has_are_no_difference():
	rows = _months()
	each = trends.deseasonalized_years([dict(r) for r in rows])
	of = {r['region']: r for r in rows}
	naive, = trends.zone_differences([dict(r, **{k: of[r['region']][k] for k in ('feature', 'zone', 'zone_label')})
	                                  for r in each], 'annual')
	assert naive['significant']  # what the yearly values of each zone would say
	r, = trends.zone_differences(rows, 'annual', deseasonalize=True)
	assert (r['part'], r['n'], r['slope'], r['significant']) == (0, 26, 0, False)


def test_the_rounding_is_no_difference():
	rows = [dict(r, value=0.3 + (r['zone'] * 1e-9 * (r['year'] - 1999))) for r in _yearly([0, 0])]
	r, = trends.zone_differences(rows, 'annual')
	assert r['slope'] == 0 and not r['significant']


def test_the_zones_on_the_grid_of_the_values(monkeypatch):
	"""The bands of coarse data (ERA5-Land) are looked for on the finer pixels of their values, not on pixels of 11 km,
	where a mountain has only one; features of the same name, numbered; those without a zone, without it."""
	from unittest import mock

	from monitoreo import areas, classes, timeseries
	asked, image, regions = {}, mock.MagicMock(), mock.MagicMock()

	def reduce(**kwargs):
		asked.update(kwargs)
		return mock.Mock(getInfo=lambda: {'features': [{'properties': p} for p in (
			{'name': 'Park', 'groups': [{'zone': 0, 'sum': 3}, {'zone': 2, 'sum': 1.5}]},
			{'name': 'Park', 'groups': [{'zone': 1, 'sum': 2}]}, {'name': 'Sea'})]})
	fake = mock.MagicMock(EEException=RuntimeError)  # the hectares of each zone: the area of its pixels
	fake.Image.pixelArea.return_value.divide.return_value.updateMask.return_value.addBands.return_value.reduceRegions = reduce
	monkeypatch.setattr(services, 'ee', fake)
	monkeypatch.setattr(classes, 'classify_breaks', lambda *a: image)
	monkeypatch.setattr(services.variables, 'image', lambda *a: None)
	monkeypatch.setattr(services.variables, 'mask', lambda *a: None)
	monkeypatch.setattr(areas, 'max_area', lambda r: 4e8)
	monkeypatch.setattr(timeseries, 'region_crs', lambda r: 'EPSG:32631')
	named = []
	monkeypatch.setattr(services, '_renamed', lambda r, names: named.append(names) or 'renamed')
	spec = services.make_spec('TMEAN', 'ERA5-Land', '2000-01-01', '2020-12-31')
	scale = 11132.0
	legend, found, out = services._trend_zones(ZONES, spec, regions, scale)
	assert asked['scale'] == pytest.approx(timeseries.fine_pixel(scale, 4e8)) and asked['scale'] < 1000
	assert found == {'Park': {0: 3, 2: 1.5}, 'Park (2)': {1: 2}, 'Sea': {}} and out == 'renamed'
	assert named == [['Park', 'Park (2)', 'Sea']] and [z[0] for z in legend] == [0, 1, 2]
	asked.clear()
	services._trend_zones(ZONES, services.make_spec('SCD', 'Modis', '2000-10-01', '2026-06-30'), regions, 500)
	assert 'crsTransform' in asked and 'scale' not in asked  # on the grid of MODIS


@pytest.fixture
def faked(monkeypatch):
	"""trend_table with the values of _yearly in place of those of Earth Engine; the conditions of each zone, sent."""
	from monitoreo import areas, timeseries
	sent, data = [], {'slopes': [-0.5, -0.5, 0.5], 'ha': {0: 5000.0, 1: 4000.0, 2: 1000.0}}

	class Regions:
		def map(self, f):
			return self

		def geometry(self):
			return None
	monkeypatch.setattr(areas, 'region', lambda r: Regions())
	monkeypatch.setattr(timeseries, 'auto_scale', lambda *a, **k: 500)
	monkeypatch.setattr(services, '_trend_zones', lambda zones, spec, regions, scale: (
		[(z, LABELS[z], [None, 2000, 2400][z], [2000, 2400, None][z], {'zone_mask': lambda region, res, z=z: z})
		 for z in range(3)], {'Park': data['ha']}, regions))

	def seasonal(spec, regions, step, metric, stat, scale, progress, common=None):
		zones = [c for c in spec.get('where') or [] if callable(c.get('zone_mask'))]
		sent.append(spec)
		z = zones[0]['zone_mask'](None, None) if zones else 0
		rows = [r for r in _yearly(data['slopes']) if r['zone'] == z]
		keep = ('region', 'part', 'year', 'date', 'value', 'n_pixels', 'coverage')
		return [{k: r[k] for k in keep} for r in rows], scale or 500
	monkeypatch.setattr(services, '_seasonal_rows', seasonal)
	monkeypatch.setattr(services, '_seen_in_part', lambda spec, rows, *a, **k: (rows, []))
	return sent, data


def test_the_service(faked, tmp_path):
	sent, _ = faked
	where = [{'variable': 'SLOPE', 'sensor': 'Copernicus', 'max': 30}]
	file = str(tmp_path / 't.csv')
	res = services.trend_table(REGION, **SCD, zones=ZONES, where=where, csv=file)
	assert len(sent) == 3 and all(s['where'][0] == where[0] and len(s['where']) == 2 for s in sent)
	assert [(r['region'], r['feature'], r['zone'], r['zone_from'], r['zone_to']) for r in res['rows']] == [
		('Park: below 2000 m', 'Park', 0, None, 2000), ('Park: 2000 to 2400 m', 'Park', 1, 2000, 2400),
		('Park: 2400 m or more', 'Park', 2, 2400, None)]
	assert len(res['zone_differences']) == 3 and '2 of 3 pairs' in res['zones_note'] and res['regional'] == []
	assert 'by ' in res['title'] and 'ELEVATION' in res['title'] and len(res['yearly']) == 78
	with open(file, encoding='utf-8') as f:
		assert next(csvlib.reader(f))[:6] == services.TREND_ZONE_COLUMNS[:6]
	assert res['differences_csv'].endswith('t_differences.csv')
	with open(res['differences_csv'], encoding='utf-8') as f:
		rows = list(csvlib.DictReader(f))
	assert [r['other_zone_label'] for r in rows] == [LABELS[1], LABELS[2], LABELS[2]] and rows[1]['p_adjusted']
	ids = {r['id'] for r in res['references']}
	assert {'gelman2006', 'santer2000', 'holm1979'} <= ids
	written = json.dumps(res['parameters'], default=str) if 'parameters' in res else ''
	assert 'zone_mask' not in written  # the masks stay inside
	for name in [n for n in os.listdir(tmp_path) if n.endswith('.txt') or n.endswith('.md') or n.endswith('.json')]:
		with open(tmp_path / name, encoding='utf-8') as f:
			assert 'zone_mask' not in f.read()


def test_without_zones_nothing_changes(faked):
	res = services.trend_table(REGION, **SCD)
	assert not {'zone_differences', 'zones_note', 'differences_csv'} & set(res)
	assert set(res['rows'][0]) == set(services.TREND_COLUMNS) - set(trends.METRIC_COLUMNS)  # SCD has one metric
	assert not {'gelman2006', 'holm1979'} & {r['id'] for r in res['references']}


def test_wrong_zones_before_earth_engine(monkeypatch):
	from monitoreo import areas
	monkeypatch.setattr(areas, 'region', lambda r: pytest.fail('asked Earth Engine before checking the zones'))
	for zones in ({'variable': 'ELEVATION', 'sensor': 'Copernicus'}, {'variable': 'ELEVATION', 'breaks': [3, 2]},
	              {'landcover': 'CORINE', 'year': 1900}, 'ELEVATION'):
		with pytest.raises(ValueError):
			services.trend_table(REGION, **SCD, zones=zones)


def test_a_condition_of_a_zone_is_never_of_a_call():
	from monitoreo import variable
	assert variable.is_zone({'zone_mask': lambda r, s: None}) and not variable.is_zone({'zone_mask': 1})
	assert 'zones' in parameters.accepted('trend_table')


def test_the_command_line(faked, monkeypatch, tmp_path, capsys):
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')
	cli.main(['trend', 'SCD', '--sensor', 'Modis', '--start', '2000-10-01', '--end', '2026-06-30', '--metric', 'days',
	          '--season', '10-01', '06-30', '--region', json.dumps(REGION), '--zones', json.dumps(ZONES),
	          '--csv', str(tmp_path / 't.csv')])
	out = capsys.readouterr().out
	assert 'below 2000 m' in out and 'The trend differs in 2 of 3 pairs' in out and 't_differences.csv' in out


def _item(slopes=(-0.5, -0.5, 0.5), **args):
	rows = _yearly(slopes)
	own = trends.trend_rows(rows, 'annual', 2000)
	of = {r['region']: r for r in rows}
	own = [dict(r, **{k: of[r['region']][k] for k in ('feature', 'zone', 'zone_label', 'zone_from', 'zone_to')}) for r in own]
	differences = trends.zone_differences(rows, 'annual', 2000)
	return {'id': 1, 'tool': 'trend_table', 'args': dict(SCD, region=REGION, zones=ZONES, **args), 'image': None,
	        'title': 'T', 'result': {'title': 'T', 'unit': 'day', 'slope_unit': 'day / year', 'trends': own,
	                                 'zone_differences': differences, 'zones_note': trends.zones_note(differences)}}


def test_the_assistant_says_whether_they_differ():
	en, es = assistant.key_figures(_item()), assistant.key_figures(_item(), 'es')
	assert 'The trend differs in 2 of 3 pairs' in en and 'La tendencia es distinta en 2 de 3 pares' in es
	assert 'below' not in es
	same = assistant.key_figures(_item([0, 0, 0]))
	assert 'not shown to differ' in same
	text = assistant.instructions()
	assert 'one trend_table with zones' in text and 'no evidence of a difference' in text
	assert 'Gelman' in assistant.instructions(big=True)


@pytest.mark.parametrize('ps, en, es', [
	((0.14, 0.3), 'The trend may differ in 2 of 3 pairs', 'La tendencia podría ser distinta en 2 de 3 pares'),
	((0.01, 0.3), 'The trend differs in 2 of 3 pairs', 'La tendencia es distinta en 2 de 3 pares'),
	((0.01, 0.02), 'The trend differs in 2 of 3 pairs', 'La tendencia es distinta en 2 de 3 pares'),
	((None, None), 'The trend differs in 2 of 3 pairs', 'La tendencia es distinta en 2 de 3 pares')])
def test_the_note_says_whether_it_holds_with_mk_ar1(ps, en, es):
	"""A difference that does not hold when each year depends on the one before is a hint, as between regions."""
	rows, left = _item()['result']['zone_differences'], list(ps)
	for r in rows:
		r['p_ar1_adjusted'] = left.pop(0) if r['significant'] else 0.9
	note, spanish = trends.zones_note(rows), trends.zones_note(rows, lang='es')
	assert note.startswith(en) and spanish.startswith(es)
	lost = sum(p is not None and p >= 0.05 for p in ps)
	assert ('does not hold' in note) == ('no se sostiene' in spanish) == bool(lost)
	assert ('does not hold in 1 of them' in note) == (lost == 1)
	assert ('With fewer than 8 years' in note) == ('Con menos de 8 años' in spanish) == (None in ps)
	for r in rows:  # of a result of an older version, without MK-AR1
		r.pop('p_ar1_adjusted')
	assert trends.zones_note(rows).startswith('The trend differs') and 'MK-AR1' not in trends.zones_note(rows)


def test_the_assistant_warns_of_separate_trends():
	"""Several areas in a table, one significant and another not, without the test of their difference."""
	item = _item()
	item['args'].pop('zones')
	rows = [{k: v for k, v in r.items() if k in services.TREND_COLUMNS} for r in item['result']['trends']]
	for r, p in zip(rows, (0.011, 0.018, 0.12)):  # those of the daily check
		r.update(p_value=p, significant=p < 0.05)
	item['result'] = {'title': 'T', 'unit': 'day', 'slope_unit': 'day / year', 'trends': rows}
	assert assistant.NOT_A_DIFFERENCE['en'] in assistant.key_figures(item)
	assert assistant.NOT_A_DIFFERENCE['es'] in assistant.key_figures(item, 'es')
	for r in rows:
		r.update(p_value=0.01, significant=True)
	assert assistant.NOT_A_DIFFERENCE['en'] not in assistant.key_figures(item)


def test_when_the_trends_disagree():
	def item(rows, **args):
		return {'tool': 'trend_table', 'args': dict(SCD, region=REGION, **args), 'result': {'trends': [
			{'region': a, 'part': m, 'label': str(m), 'p_value': p, 'significant': p < 0.05} for a, m, p in rows]}}
	assert assistant.disagree([item([('A', 1, 0.01), ('A', 2, 0.3)])])  # the months of an area
	assert assistant.disagree([item([('A', 0, 0.01)]), item([('B', 0, 0.3)])])  # each area in its result
	assert not assistant.disagree([item([('A', 0, 0.01)]), item([('B', 0, 0.02)])])
	assert not assistant.disagree([item([('A', 0, 0.01)]), item([('A', 0, 0.3)], variable='SMOD')])  # other variables
	assert not assistant.disagree([item([('A', 0, 0.01)]), item([('A', 0, 0.3)], test='tfpw')])  # another test of the same
	many = [(a, 0, 0.3) for a in 'CDEFGH']
	assert assistant.disagree([item([('A', 0, 0.01)]), item(many)])  # a table without any significant
	assert not assistant.disagree([_item([0, 0, 0.5])])  # by zones: their difference is tested


def test_the_report_and_the_readme():
	item = _item()
	caption, labels, rows = report.differences_table(item['result'])
	assert len(rows) == 3 and len(labels) == len(rows[0])
	assert report.differences_table({'trends': []}) is None
	columns = {**readme.COLUMNS, **readme.COLUMNS_DIFFERENCES}
	assert not [c for c in services.TREND_ZONE_COLUMNS + services.ZONE_DIFFERENCE_COLUMNS if not columns.get(c)]


def test_every_tool_takes_them():
	def read(*path):
		with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
			return f.read()
	assert 'zones <- as_zones(zones)' in read('r', 'monitoreo', 'R', 'monitoreo.R')
	assert r'\item{zones}' in read('r', 'monitoreo', 'man', 'mo_trend_table.Rd')
	assert "'trend_zones':" in read('qgis', 'monitoreo_qgis', 'helptexts.py')
	assert 'por las franjas de Gradientes' in read('qgis', 'monitoreo_qgis', 'i18n', 'monitoreo_es.ts')
	assert "if (zoned) zonedSeries(" in read('gee', 'ui.js') and 'function zoneDifferences(' in read('gee', 'monitoreo_app.js')
	for page, title in (('Concepts', 'Trends by zones: does the trend depend on the elevation?'),
	                    ('Conceptos', 'Tendencias por zonas: ¿depende la tendencia de la altitud?')):
		assert f'### {title}' in read('wiki', f'{page}.md')


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_earth_engine_app_computes_the_same():
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO, input = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify({holm: input.ps.map(mo.holm), cases: input.cases.map(function (c) {
	var d = mo.zoneDifferences(c.rows, c.step, 2000, 'en', null, null, c.test, c.des);
	return {rows: d, note: mo.zonesNote(d, null, 'en'), es: mo.zonesNote(d, null, 'es'),
		ar1: [mo.zonesAr1Warning(d, null, 'en'), mo.zonesAr1Warning(d, null, 'es')]};
}), found: mo.zonesFound([{properties: {name: 'A', zones: [{zone: 0, sum: 1.5}, {zone: 2, sum: 5}]}}, {properties: {name: 'B'}}]),
	again: mo.zonesFound([{properties: {name: 'A'}}, {properties: {name: 'A', zones: [{zone: 1, sum: 1}]}}])}));
"""
	gaps = _yearly([0, 1, 0.2], seed=4)
	for r in gaps[::7]:
		r['value'] = None
	months = [r for p in (1, 2) for f in 'BA' for r in _yearly([0, 0.4 * p, 0], feature=f, part=p, seed=p)]
	run_of_years = _yearly([0, 0, 0])
	for r in run_of_years:  # a zone with a slow wave: its differences do not resist MK-AR1
		if r['zone'] == run_of_years[0]['zone']:
			r['value'] += 3 * math.sin((r['year'] - 2000) / 5)
	cases = [(run_of_years, 'annual', 'mk'), (_yearly([-0.5, -0.5, 0.5]), 'annual', 'mk'), (gaps, 'annual', 'hamed-rao'), (gaps, 'annual', 'tfpw'),
	         (months, 'monthly', 'mk'), (_yearly([0, 0, 0]), 'annual', 'mk'), (_months(), 'annual', 'mk'),
	         (_yearly([0, 5, 10], years=range(2000, 2005)), 'annual', 'mk'), (_yearly([0]), 'annual', 'mk')]
	ps = [[0.04, 0.01, 0.02], [0.03, None, 0.02], [0.9, 0.8], []]
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps({'ps': ps, 'cases': [
		{'rows': r, 'step': s, 'test': t, 'des': len(r[0]) < 9} for r, s, t in cases]}), capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	for got, p in zip(out['holm'], ps):
		assert got == pytest.approx(trends.holm(p))
	for got, (rows, step, test) in zip(out['cases'], cases):
		want = trends.zone_differences(rows, step, 2000, test=test, deseasonalize=len(rows[0]) < 9)
		assert len(got['rows']) == len(want) and got['note'] == trends.zones_note(want)
		spanish = trends.zones_note(want, lang='es')  # the app gets the names of the zones already in Spanish
		assert got['es'].split(':')[0] == spanish.split(':')[0] and ('no se sostiene' in got['es']) == ('no se sostiene' in spanish)
		text = trends.zones_ar1_warning(want)
		assert got['ar1'] == [text, text and warnings_es.spanish(text)]
		for a, b in zip(got['rows'], want):
			assert {k: a[k] for k in b} == {k: pytest.approx(v, rel=1e-6, abs=1e-9) if isinstance(v, float) else v
			                               for k, v in b.items()}
	assert out['cases'][0]['ar1'][0] and out['cases'][0]['note'].startswith('The trend may differ')
	assert out['found'] == {'found': {'A': [0, 2], 'B': []}, 'areas': {'A': {'0': 1.5, '2': 5}, 'B': {}}, 'codes': [0, 2], 'names': None}
	assert out['again'] == {'found': {'A': [], 'A (2)': [1]}, 'areas': {'A': {}, 'A (2)': {'1': 1}}, 'codes': [1], 'names': ['A', 'A (2)']}


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_each_zone_as_its_own_condition():
	"""With Earth Engine: the trends of the elevation bands of a small area are those of separate computations with the
	band as the condition of where, on the same pixels."""
	services.init()
	args = {'region': {'bbox': [-3.40, 37.02, -3.28, 37.10]}, 'variable': 'NDVI', 'sensor': 'Modis',
	        'start': '2001-01-01', 'end': '2012-12-31', 'season': ['06-01', '08-31'], 'metric': 'median'}
	res = services.trend_table(**args, zones=ZONES)
	bounds = [{'max': 1999.9999}, {'min': 2000, 'max': 2399.9999}, {'min': 2400}]
	for r, b in zip(res['rows'], bounds):
		alone, = services.trend_table(**args, where=[{'variable': 'ELEVATION', 'sensor': 'Copernicus', **b}])['rows']
		assert (r['n'], r['slope'], r['p_value']) == pytest.approx((alone['n'], alone['slope'], alone['p_value']), rel=1e-6)
