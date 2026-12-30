"""A report made from files outside the default folder, whose calls are not in the log of the MCP server: their title,
unit and data from the file of parameters next to them, a warning without it; and the table of the recovery with its
names and rounded numbers. Without Earth Engine."""
import json
import os
import shutil
import subprocess
import warnings
from pathlib import Path

import pytest

from monitoreo import parameters, publish, services, timeseries

REGION = {'effis_id': 55350}
ET = {'region': REGION, 'variable': 'ET', 'sensor': 'Modis', 'start': '2018-01-01', 'end': '2024-12-31',
      'step': 'annual', 'metric': 'sum'}
ROWS = [{'region': 'Sierra Bermeja', 'date': f'{y}-01-01', 'value': 500.5 + y - 2018, 'n_pixels': 400, 'n_images': 46}
        for y in range(2018, 2025)]
EVENT = {'region': REGION, 'variable': 'ET', 'sensor': 'Modis', 'start': '2016-01-01', 'end': '2025-12-31',
         'event': '2021-09-08'}
METRICS = {'series': 'affected', 'region': 'Sierra Bermeja', 'direction': 'decrease', 'reference_median': 12.345678901,
           'reference_mad': 1.234567891, 'S95': -5.678901234, 'minimum_effect': -1.111111111, 'impact': -5.678901234,
           'impact_pct': -46.0123456, 'impact_mad': -4.6, 'tINF': '2021-10-01', 'DIT_years': 0.0630136986,
           'RRT_years': None, 'RET_years': None, 'recovered_pct': 61.23456789, 'sen_before': 0.0123456789, 'p_before': 0.0004,
           'steps_abs_z_over_2_after': 12, 'gaps': 0.01234567}


def _build(tmp_path, items, lang='en'):
	"""(report.json, the texts of its warnings) of a report of ITEMS, without a log."""
	folder = tmp_path / f'report_{lang}'
	folder.mkdir()
	spec = {'title': 'Sierra Bermeja', 'summary': 'x', 'lang': lang, 'region': {'name': 'Sierra Bermeja'}, 'results': items}
	with warnings.catch_warnings(record=True) as caught:
		warnings.simplefilter('always')
		rep = publish.build(spec, 'bermeja', str(tmp_path), [], None, str(folder))
	assert publish.check_report(rep, str(folder)) == []
	return rep, [str(w.message) for w in caught]


def _file(tmp_path, name, rows, columns, tool=None, args=None, meta=None):
	path = tmp_path / name
	timeseries.write_csv(rows, str(path), meta or {}, columns)
	if tool:
		parameters.save(tool, args, parameters.path_of(str(path)))
	return str(path)


def test_a_loose_file_takes_its_parameters(tmp_path):
	csv = _file(tmp_path, 'et.csv', ROWS, timeseries.COLUMNS, 'time_series', ET)
	rep, warned = _build(tmp_path, [csv])
	res, = rep['results']
	assert res['title'] == 'Annual time series of ET (MODIS), 2018-2024' and res['step'] == 'annual'
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		unit = services._unit(services.make_spec('ET', 'Modis', ET['start'], ET['end'], metric='sum'), 'mean')
	assert res['unit'] == publish.unit_text(unit) and unit
	assert 'MOD16A2GF' in res['data_source'] and res['call']['tool'] == 'time_series'
	assert [v['variable'] for v in rep['variables']] == ['ET'] and not [w for w in warned if 'parameters' in w]
	assert rep['periods'] == [['2018-01-01', '2024-12-31']]


def test_a_loose_file_without_parameters_warns(tmp_path):
	csv = _file(tmp_path, 'et.csv', ROWS, timeseries.COLUMNS)
	rep, warned = _build(tmp_path, [csv])
	assert rep['results'][0]['title'] == 'Result'
	assert [w for w in warned if 'et.csv' in w and 'et.parameters.json' in w]
	rep, warned = _build(tmp_path, [{'file': csv, 'title': 'A table of ours', 'uses': [{'variable': 'ET', 'sensor': 'Modis'}]}], 'es')
	assert not [w for w in warned if 'parameters' in w]  # it says itself what it is
	(tmp_path / 'et.parameters.json').write_text('{"analysis": "nothing", "parameters": {}}', encoding='utf-8')
	shutil.rmtree(tmp_path / 'report_en')
	assert [w for w in _build(tmp_path, [csv])[1] if "'nothing'" in w]  # not of an analysis: said, not an error


@pytest.mark.parametrize('lang, titles', [
	('en', ['Recovery of ET (MODIS) after 2021-09-08, 2016-2025', 'Standardized anomalies of ET (MODIS), 2016-2025',
	        'Number of images of ET (MODIS), 2016-2025']),
	('es', ['Recuperación de ET (MODIS) tras 2021-09-08, 2016-2025', 'Anomalías estandarizadas de ET (MODIS), 2016-2025',
	        'Número de imágenes de ET (MODIS), 2016-2025'])])
def test_the_titles_of_the_recovery_and_the_anomalies(lang, titles):
	assert [publish.default_title(t, EVENT, lang) for t in ('recovery_metrics', 'anomalies', 'image_count')] == titles


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
@pytest.mark.parametrize('lang', ['en', 'es'])
def test_the_table_of_the_recovery_is_rounded_and_named(tmp_path, lang):
	csv = _file(tmp_path, 'rec.csv', [METRICS], services.RECOVERY_COLUMNS, 'recovery_metrics', EVENT)
	rep, _ = _build(tmp_path, [csv], lang)
	assert rep['results'][0]['chart'] == 'table'
	assets = Path(publish.__file__).parent / 'viewer' / 'assets'
	script = """
var fs = require('fs'), vm = require('vm');
function el(tag, attrs) {
	var node = {tag: tag, kids: [].concat.apply([], [].slice.call(arguments, 2)), clientWidth: 800, append: function () {
		node.kids = node.kids.concat([].slice.call(arguments)); }, replaceChildren: function () { node.kids = [].slice.call(arguments); },
		attrs: attrs || {}, getAttribute: function (k) { return node.attrs[k]; }, setAttribute: function (k, v) { node.attrs[k] = v; },
		focus: function () {}};
	return node;
}
global.window = {matchMedia: function () { return {matches: false, addEventListener: function () {}}; }};
global.document = {documentElement: {}};
global.getComputedStyle = function () { return {colorScheme: 'light', getPropertyValue: function () { return ''; }}; };
var es = process.argv[2] === 'es', f = new Intl.NumberFormat('en', {maximumSignificantDigits: 4});
global.MO = {el: el, es: es, L: function (a, b) { return es ? b : a; }, css: function () { return '#000000'; }, MONTHS: [], MONTH_NAMES: [],
	num: function (v) { return v === null || v === '' ? '-' : f.format(v); }, pValue: function (p) { return p === null ? '-' : 'p' + f.format(p); },
	text: async function () { return fs.readFileSync(0, 'utf8'); }};
global.vega = {read: function (text) {
	var lines = text.trim().split(/\\r?\\n/), head = lines[0].split(',');
	return lines.slice(1).map(function (l) { var r = {}; l.split(',').forEach(function (v, i) { r[head[i]] = v; }); return r; });
}};
vm.runInThisContext(fs.readFileSync(process.argv[1], 'utf8'));
var box = el('div');
MO.chart.render(box, {id: 'r', chart: 'table', csv: 'rec.csv', title: 'x'}, '').then(function () {
	var rows = [], buttons = [];
	(function walk(n) { if (!n || !n.kids) return; if (/more-columns/.test(n.attrs.class)) buttons.push(n); n.kids.forEach(walk); })(box);
	buttons[0].attrs.onclick();  // all the columns, not only the main ones
	(function walk(n) { if (!n || !n.kids) return; if (n.tag === 'tr') rows.push(n.kids.map(function (c) { return c.kids[0]; })); n.kids.forEach(walk); })(box);
	console.log(JSON.stringify(rows));
});"""
	run = subprocess.run(['node', '-e', script, str(assets / 'charts.js'), lang], input=Path(csv).read_text(encoding='utf-8'),
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	head, row = json.loads(run.stdout.strip().splitlines()[-1])
	shown = dict(zip(head, row))
	assert not [h for h in head if '_' in h], head  # no raw name of a column
	assert not [v for v in row if '.' in str(v) and len(str(v).split('.')[-1]) > 5], row  # 4 significant digits
	name = {'en': ('Reference median', 'p before the event'), 'es': ('Mediana de referencia', 'p antes del suceso')}[lang]
	assert shown[name[0]] == '12.35' and shown['S95'] == '-5.679' and shown[name[1]] == 'p0.0004'
	assert os.path.exists(csv)


def test_a_file_with_its_parameters_is_not_that_of_the_log_with_the_same_name(tmp_path):
	"""The log finds the calls by the name of the file: another s.csv of the MCP server is not this one."""
	(tmp_path / 'mcp').mkdir()
	other = _file(tmp_path / 'mcp', 's.csv', [dict(r, value=0.5) for r in ROWS], timeseries.COLUMNS)
	log = tmp_path / 'calls.jsonl'
	log.write_text(json.dumps({'tool': 'time_series', 'args': dict(ET, variable='NDVI', metric='mean'),
	                           'result': {'csv': other}}) + '\n')
	csv = _file(tmp_path, 's.csv', ROWS, timeseries.COLUMNS, 'time_series', ET)
	item, = publish._items({'results': [csv]}, str(tmp_path), [], str(log))
	assert item['args']['variable'] == 'ET' and item['result']['csv'] == csv
	os.remove(parameters.path_of(csv))  # a copy without its parameters: the call of the log, with the file given
	os.remove(other)
	item, = publish._items({'results': [csv]}, str(tmp_path), [], str(log))
	assert item['args']['variable'] == 'NDVI' and item['result']['csv'] == csv


def test_a_photo_with_its_title_has_no_parameters_to_warn_of(tmp_path):
	photo = tmp_path / 'photo.png'
	photo.write_bytes(b'x')
	with warnings.catch_warnings():
		warnings.simplefilter('error')
		list(publish._items({'results': [{'file': str(photo), 'title': 'The slope in 2022'}]}, str(tmp_path), [], None))


ALBEDO = {'region': REGION, 'variable': 'ALBEDO', 'sensor': 'Landsat', 'start': '1985-06-15', 'end': '1994-09-15',
          'other_start': '2015-06-15', 'other_end': '2024-09-15', 'season': ['06-15', '09-15'], 'metric': 'mean'}


@pytest.mark.parametrize('tool', ['download_comparison', 'compare_series'])
def test_a_comparison_credits_the_data_of_both_periods(tool):
	"""The map of 1985-1994 and 2015-2024 credited only Landsat 5 (daily check of 2026-12-30)."""
	said = publish._result_of(tool, ALBEDO, 'x.tif')['data_source']
	assert all(f'LANDSAT/{c}/C02/T1_L2' in said for c in ('LT05', 'LC08', 'LC09')) and 'LE07' not in said, said
	one = publish._result_of(tool, dict(ALBEDO, other_start='1995-06-15', other_end='1998-09-15'), 'x.tif')['data_source']
	assert 'LT05' in one and 'LC08' not in one  # the same satellite: once
	# the conditions of the pixels are those of the reference period
	where = [{'variable': 'NDVI', 'sensor': 'Landsat', 'min': 0.2}]
	both = publish._result_of(tool, dict(ALBEDO, where=where), 'x.tif')['data_source']
	assert 'LT05' in both and 'LC09' in both


def test_the_other_data_of_a_series_are_credited_too():
	args = {'region': REGION, 'variable': 'NDVI', 'sensor': 'Landsat', 'start': '2015-01-01', 'end': '2024-12-31'}
	said = publish._result_of('anomalies', dict(args, reference=['1990-01-01', '2010-12-31']), 'x.tif')['data_source']
	assert 'LT05' in said and 'LC08' in said
	assert 'LT05' not in publish._result_of('anomalies', args, 'x.tif')['data_source']
	right = dict(args, doy=True, other_variable='SCF', other_sensor='Modis')
	said = publish._result_of('time_series', right, 'x.tif')['data_source']
	assert 'LC08' in said and 'MODIS/061/MOD10A1' in said


def test_the_ramp_of_a_map_of_the_years():
	"""«variable {...}: give index (and sensor)...»: a report failed with any map whose temporal is annual."""
	entry = publish._entry('ALBEDO', 'Landsat')
	assert publish._ramped(0.1, 0.4, entry, dict(ALBEDO, temporal='annual'))['type'] == 'continuous'
	chl = publish._entry('Chl-a', 'Modis')
	args = {'variable': 'Chl-a', 'sensor': 'Modis', 'metric': 'mean', 'temporal': 'annual'}
	assert publish._ramped(0.05, 20, chl, args).get('log')  # and its spread between the years, on a linear scale
	assert not publish._ramped(0.05, 20, chl, dict(args, interannual='std')).get('log')
