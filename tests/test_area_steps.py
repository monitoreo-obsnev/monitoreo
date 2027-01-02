"""The area of each class of the breaks through time (services.area_by_class with breaks and step: the hectares of water of a
reservoir each September, issue #527), without Earth Engine: its steps, marks and key figures, the step that was ignored and
its refusals in every tool, the parameters saved by older versions, its README, report, warning in Spanish and viewer, and
the same rows and panel in the Earth Engine app (gee/core.js and gee/ui.js in Node). tests/test_ee.py and test_gee.py compute
it in Earth Engine."""

import csv
import datetime as dt
import json
import re
import shutil
import subprocess
import warnings

import pytest

from monitoreo import (__version__, charts, classes, cli, composite, coverage, parameters, publish, readme, references, report, services,
                       warnings_es)

from test_doy_profile_app import CORE, GEE

REGION = {'bbox': [-4.21, 36.845, -4.13, 36.915]}
SEPTEMBER = ['09-01', '09-30']
SNOW = ['10-01', '06-30']
CALL = {'region': REGION, 'variable': 'NDWI', 'sensor': 'Sentinel-2', 'start': '2018-01-01', 'end': '2023-12-31',
        'season': SEPTEMBER, 'breaks': [0], 'step': 'annual'}
WATER = {2018: 300.0, 2019: 280.0, 2020: 90.0, 2021: 220.0, 2022: 150.0, 2023: 120.0}  # 2020 sees half of the region
node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')


@pytest.fixture
def reservoir(monkeypatch):
	"""The services without Earth Engine: a region of 1000 ha with WATER hectares above the last break each September; in 2020
	half of it without data. The calls of classes.hectares_steps."""
	asked = []

	class Regions:
		def geometry(self):
			return None

	def hectares(images, codes, regions, scale, crs, progress=None):
		asked.append({'n': len(images), 'codes': codes, 'scale': scale})
		out = []
		for year, water in list(WATER.items())[:len(images)]:
			hidden = 500.0 if year == 2020 else 0.0
			out.append([('extent', {**{c: 0.0 for c in codes}, codes[-1]: water, codes[0]: 1000.0 - water - hidden,
			                        classes.NO_DATA: hidden})])
		return out
	monkeypatch.setattr(services.areas, 'region', lambda region: Regions())
	monkeypatch.setattr(services.areas, 'max_area', lambda regions: 1e7)
	monkeypatch.setattr(classes, 'scale_for', lambda native, regions: native)
	monkeypatch.setattr(classes, 'hectares_steps', hectares)
	monkeypatch.setattr(classes, 'classify_breaks', lambda img, cuts: img)
	monkeypatch.setattr(classes, 'with_no_data', lambda img, kept: img)
	monkeypatch.setattr(services.timeseries, 'region_crs', lambda regions: 'EPSG:32630')
	monkeypatch.setattr(services.variables, 'satellites', lambda *a, **k: None)
	for name, fake in (('filled', lambda *a, **k: None), ('collection', lambda *a, **k: 'images'), ('mask', lambda *a, **k: None),
	                   ('step_image', lambda spec, col, a, b: (a, b)), ('region_counts', lambda spec, regions, steps: [{a: 6 for a, _ in steps}])):
		monkeypatch.setattr(services.variables, name, fake)
	return asked


# the services -------------------------------------------------------------------------------------------------------

def test_the_water_of_each_september(reservoir, tmp_path):
	path = str(tmp_path / 'water.csv')
	with coverage.collect() as notes:
		res = services.area_by_class(csv=path, **CALL)
	assert reservoir == [{'n': 6, 'codes': [0, 1], 'scale': 10.0}]  # one request for the six steps
	assert (res['mode'], res['step'], res['season'], res['n_steps']) == ('breaks', 'annual', SEPTEMBER, 6)
	assert len(res['rows']) == 12 and [r['date'] for r in res['rows'][::2]] == [f'{y}-09-01' for y in WATER]
	water = [r for r in res['rows'] if r['class'] == 1]
	assert [r['ha'] for r in water] == list(WATER.values()) and water[0]['percent'] == 30.0
	low, = [r for r in water if r.get('low_coverage')]  # half of the region: less than 0.8 of what the others see
	assert (low['date'], low['coverage'], low['no_data_ha'], low['percent']) == ('2020-09-01', 0.5, 500.0, 18.0)
	key = next(s for s in res['summary'] if s['class'] == 1)
	assert key['lowest']['name'] == '2023' and key['lowest']['ha'] == 120.0  # not the 90 ha of the half seen
	assert key['highest']['name'] == '2018' == key['first']['name'] and key['last']['name'] == '2023'
	assert key['changes']['first_last']['percent'] == pytest.approx(-60) and key['left_out'] == ['2020-09-01']
	assert res['classes'][1]['label'] == '0 or more' and res['partial_steps']
	assert any('2020' in w for w in notes.warnings), notes.warnings
	with open(path, encoding='utf-8') as f:
		rows = list(csv.DictReader(f))
	assert len(rows) == 12 and {'date', 'class', 'ha', 'percent', 'coverage', 'no_data_ha', 'low_coverage'} <= set(rows[0])


@pytest.mark.parametrize('kw, words', [
	({'landcover': 'CORINE'}, 'a land cover map has one map per year'),
	({'variable': 'ECOREGION', 'sensor': 'RESOLVE'}, 'categorical layer'),
	({'variable': 'NDWI', 'sensor': 'Sentinel-2', 'breaks': [0], 'step': 'weekly'}, 'unknown step weekly'),
	({'variable': 'NDWI', 'sensor': 'Sentinel-2', 'breaks': [0], 'temporal': 'annual'}, "temporal 'annual' gives one map"),
	({'variable': 'NDWI', 'sensor': 'Sentinel-2', 'breaks': [0], 'interannual': 'max'}, "interannual 'max'"),
	({'variable': 'NDWI', 'sensor': 'Sentinel-2', 'breaks': [0], 'alpha': 0.01}, 'alpha: only for the classes of the trend'),
	({'variable': 'NDWI', 'sensor': 'Sentinel-2', 'breaks': [0], 'test': 'tfpw'}, 'test: only for the classes of the trend'),
	({'variable': 'NDWI', 'sensor': 'Sentinel-2', 'breaks': [0], 'year': 2020}, 'year is for the classes of a land cover map'),
	({'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [1000]}, 'area by class in steps')])
def test_a_step_is_used_or_refused(kw, words):
	"""Never ignored, as it was with breaks (the same table of the whole period, in silence)."""
	with pytest.raises(ValueError, match=words):
		services.area_by_class(REGION, start='2018-01-01', end='2023-12-31', **{'step': 'annual', **kw})


@pytest.mark.parametrize('variable, sensor, metric', [('NPP', 'Modis', None), ('GPP', 'Modis', None), ('SMOD', 'Modis', 'melt')])
def test_a_yearly_variable_without_step_is_the_whole_period(variable, sensor, metric):
	"""The step annual of the variables with a value per year (with_defaults) is not that of their classes without a step."""
	import inspect
	sig = inspect.signature(services.area_by_class)
	base = {'region': REGION, 'variable': variable, 'sensor': sensor, 'breaks': [100]}
	call = sig.bind(*(got := services.with_defaults(sig, (), base))[0], **got[1]).arguments
	assert call.get('step') is None and call.get('metric') == metric
	call = sig.bind(*(got := services.with_defaults(sig, (), dict(base, trend=True)))[0], **got[1]).arguments
	assert call['step'] == 'annual'


def test_the_step_of_the_trend_is_annual_and_that_of_the_breaks_none(monkeypatch):
	class Asked(Exception):
		pass

	def image(*args, step=None, **kw):
		raise Asked(step)
	monkeypatch.setattr(services, '_class_image', image)
	single = dict(CALL)
	del single['step']
	with pytest.raises(Asked) as e:
		services.area_by_class(**single)
	assert e.value.args[0] is None
	monkeypatch.undo()
	seen = []
	monkeypatch.setattr(services, '_trend', lambda *a, **k: seen.append(a) or (_ for _ in ()).throw(Asked()))
	with pytest.raises(Asked):
		services.area_by_class(REGION, 'NDVI', 'Modis', '2005-01-01', '2024-12-31', trend=True)
	assert 'annual' in seen[0]


# the steps ----------------------------------------------------------------------------------------------------------

def test_the_steps_that_are_not_whole():
	years = [('2018-09-01', '2019-01-01'), ('2019-01-01', '2020-01-01'), ('2020-01-01', '2020-10-01')]
	cut = classes.cut_steps(years, 'annual', ['2018-09-01', '2020-09-30'], today=dt.date(2026, 1, 1))
	assert cut == [years[0], years[2]]  # a part of 2018 and of 2020: not the water of the year
	whole = [(f'{y}-09-01', f'{y}-10-01') for y in (2018, 2019)]
	assert classes.cut_steps(whole, 'annual', ['2018-09-01', '2019-09-30'], SEPTEMBER, dt.date(2026, 1, 1)) == []
	assert classes.cut_steps(whole, 'annual', ['2018-09-01', '2019-09-30'], SEPTEMBER, dt.date(2019, 9, 10)) == [whole[1]]
	text = classes.cut_text(cut, 'annual')
	es = warnings_es.spanish(text) if hasattr(warnings_es, 'spanish') else warnings_es.translate(text)
	assert '2018, 2020' in es and 'cifras clave' in es and es != text


def test_a_change_that_the_clouds_could_turn_round():
	row = lambda ha, hidden: {'ha': ha, 'no_data_ha': hidden}  # noqa: E731
	assert classes.change(row(300, 0), row(200, 20)) == {'ha': -100, 'percent': pytest.approx(-100 / 3), 'unsure': False}
	assert classes.change(row(300, 0), row(200, 150))['unsure']  # the 150 ha not seen could all be water
	assert classes.change(row(300, 160), row(200, 150))['unsure']  # also where every step lacks the same: it may be the clouds
	assert classes.change(row(200, 150), row(300, 0))['unsure'] and not classes.change(row(200, 0), row(300, 150))['unsure']
	assert classes.change(row(0, 0), row(5, 0))['percent'] is None  # from 0: the hectares, not a percent


def test_a_change_is_always_in_hectares_and_in_percent():
	def row(ha, day='2020'):
		return {'region': 'a', 'class': 1, 'label': '0.6 or more', 'date': f'{day}-07-15', 'ha': ha, 'percent': 100 * ha / 11472,
		        'coverage': 1, 'no_data_ha': 0.0}
	said = lambda a, b: classes.change_text(classes.change(row(a), row(b)))  # noqa: E731
	assert said(100, 50) == '-50.0 ha (-50.0%)'  # a reservoir under 1 % of its municipality that loses half of its water
	assert said(16.1, 9324.8) == '+9,308.7 ha (+57,818.0%)'  # from almost nothing: the hectares show it
	assert said(0, 5) == '+5.0 ha' and said(5, 0) == '-5.0 ha (-100.0%)'  # from 0 there is no percent
	text = classes.summary_text(classes.summary([row(9102.0, '2010'), row(16.1, '2012'), row(9324.8, '2014')], 'annual')[0])
	assert '[-9,085.9 ha (-99.8%) from the first]' in text and '[+9,308.7 ha (+57,818.0%) from the lowest]' in text


def test_why_a_step_is_empty():
	legend = [(c, label, {}) for c, label, _, _ in classes.break_classes([0])]
	steps = [(f'{y}-07-15', f'{y}-09-01') for y in (2011, 2012, 2013)]
	none, some = {0: 0.0, 1: 0.0, classes.NO_DATA: 10.0}, {0: 6.0, 1: 4.0}
	season = ['07-15', '08-31']
	rows = classes.step_rows(steps, [[('a', some), ('b', none)], [('a', none), ('b', none)], [('a', some), ('b', some)]], legend,
	                         [{'2011-07-15': n, '2012-07-15': 0, '2013-07-15': 4} for n in (5, 3)])
	items = classes.empty_steps(rows, 'annual', season, {'2012-07-15'})
	assert [(i['region'], i['name'], i['n_images'], i['fill']) for i in items] == [
		('a', '2012', 0, True), ('b', '2011', 3, False), ('b', '2012', 0, True)]
	assert classes.empty_text(items, 2, season, '--landsat7-fill') == [
		'b, 2011: no valid pixel in its images (clouds, the pixel filters or the mask)',  # its own images, not those of a
		'2012: no images in the season; --landsat7-fill may fill it']
	many = [dict(items[0], date=f'{y}-07-15', name=str(y), fill=False) for y in range(1990, 1998)]
	assert classes.empty_text(many) == ['1990, 1991, 1992, 1993, 1994, 1995 and 2 more: no images']
	assert classes.empty_text([dict(items[1], region='a')]) == [
		'2011: no valid pixel in its images (clouds, the pixel filters or the mask)']
	scene = classes.empty_steps(rows, 'annual', season, (), True)
	assert classes.empty_text(scene, 2, season)[-1] == '2012: no images in the season that pass the filter of the clouds of the scene'
	assert classes.empty_steps(rows[:2], 'annual') == [] and classes.empty_text([]) == []


def test_a_step_without_data_has_no_hectares():
	legend = [(c, label, {}) for c, label, _, _ in classes.break_classes([0])]
	steps = [('2020-09-01', '2020-10-01'), ('2021-09-01', '2021-10-01')]
	rows = classes.step_rows(steps, [[('a', {0: 6.0, 1: 4.0})], [('a', {0: 0.0, 1: 0.0, classes.NO_DATA: 10.0})]], legend)
	assert [r['ha'] for r in rows] == [6.0, 4.0, None, None]  # not 0 ha of water
	key = classes.summary(rows, 'annual')[1]
	assert key['n_steps'] == 1 and key['changes'] is None and 'lowest 4.0 ha (2020)' in classes.summary_text(key)


def test_the_chart_has_a_panel_per_class_from_0(reservoir, monkeypatch, tmp_path):
	figs = []
	png = charts._png
	monkeypatch.setattr(charts, '_png', lambda fig, *a, **k: figs.append(fig) or png(fig, *a, **k))
	res = services.area_by_class(chart=str(tmp_path / 'w.png'), **CALL)
	assert res['chart'] and [ax.get_ylim()[0] for ax in figs[0].axes] == [0, 0]
	words = ' '.join(t.get_text() for t in figs[0].findobj(lambda o: hasattr(o, 'get_text')))
	assert charts.LOW_AREA_LABEL in ' '.join(words.split())


def test_the_empty_year_of_landsat_is_said_under_the_table(reservoir, monkeypatch, capsys):
	"""2012 has no images of Landsat 5 nor 8: its row was empty, and only a warning far above the table said it."""
	fake = classes.hectares_steps

	def hectares(*a, **k):
		out = fake(*a, **k)
		out[2] = [('extent', {**{c: 0.0 for c in out[2][0][1]}, classes.NO_DATA: 1000.0})]
		return out
	monkeypatch.setattr(classes, 'hectares_steps', hectares)
	monkeypatch.setattr(services.variables, 'region_counts', lambda spec, regions, steps: [{a: 0 if a[:4] == '2012' else 6 for a, _ in steps}])
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'project')
	call = dict(CALL, variable='NDVI', sensor='Landsat', start='2010-01-01', end='2014-12-31')
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		assert [(i['name'], i['n_images'], i['fill']) for i in services.area_by_class(**call)['empty_steps']] == [('2012', 0, True)]
		filled = services.area_by_class(**call, quality={'landsat7': 'fill'})
		assert not filled['empty_steps'][0]['fill']  # already asked for: not offered again
		cli.main(['areas', 'NDVI', '--region', json.dumps(REGION), '--sensor', 'Landsat', '--start', '2010-01-01', '--end', '2014-12-31',
		          '--season', *CALL['season'], '--breaks', '0', '--step', 'annual'])
	out = capsys.readouterr().out
	assert out.index('2012  0') < out.index('2012: no images in the season; --landsat7-fill may fill it') < out.index('first ')


# the tools ----------------------------------------------------------------------------------------------------------

def test_the_command_line_and_the_mcp_server_pass_the_step(reservoir, monkeypatch, tmp_path, capsys):
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'project')
	line = ['areas', 'NDWI', '--region', json.dumps(REGION), '--sensor', 'Sentinel-2', '--start', '2018-01-01',
	        '--end', '2023-12-31', '--season', *SEPTEMBER, '--breaks', '0', '--step', 'annual']
	cli.main(line)
	out = capsys.readouterr().out
	assert 'lowest 120.0 ha (2023) [-180.0 ha (-60.0%) from the first]' in out and '90.0' in out
	mcp_server = pytest.importorskip('monitoreo.mcp_server')
	monkeypatch.setattr(mcp_server, 'OUTPUT', str(tmp_path))
	monkeypatch.setattr(mcp_server, '_ready', lambda: None)
	out = mcp_server.area_by_class(**CALL)
	answer = json.loads(out[0] if isinstance(out, list) else out)
	assert answer['step'] == 'annual' and answer['n_steps'] == 6 and 'annual' in answer['csv']
	assert next(s for s in answer['summary'] if s['class'] == 1)['lowest']['name'] == '2023'
	with pytest.raises(Exception, match='one map per year'):
		mcp_server.area_by_class(REGION, landcover='CORINE', step='annual')


@pytest.mark.parametrize('version, kept', [('0.3.120', False), (__version__, True), ('99.0.0', True)])
def test_the_step_that_older_versions_saved_without_using_it(version, kept):
	saved = {'monitoreo': version, 'analysis': 'area_by_class', 'parameters': CALL}
	checked = parameters.check(saved)
	params = checked['parameters']
	assert ('step' in params) is kept, checked
	assert kept or any(s['name'] == 'step' for s in checked['not_applied'])
	trend = {k: v for k, v in CALL.items() if k != 'breaks'}
	saved = {'monitoreo': version, 'analysis': 'area_by_class', 'parameters': dict(trend, trend=True, step='monthly', part=7)}
	assert parameters.check(saved)['parameters']['step'] == 'monthly'


# its files ----------------------------------------------------------------------------------------------------------

def test_its_readme_and_its_report(reservoir, tmp_path):
	res = services.area_by_class(csv=str(tmp_path / 'w.csv'), **CALL)
	text = readme.text('area_by_class', CALL, res, computed='2026-12-31T10:00:00+01:00')
	for column in ('date', 'no_data_ha', 'low_coverage', 'coverage'):
		assert f'`{column}`' in text or f'- {column}' in text or column in text
	assert "step='annual'" in text or 'step' in text
	labels, body = report.item_table('area_by_class', res, CALL)
	assert 'Date' in labels and 'Hectares without data' in labels and len(body) == 12
	facts = dict(report.item_facts('area_by_class', CALL, res))
	assert facts['Method'] == report.METHODS['area_by_class_steps'] and 'Step' in facts


def test_the_step_that_an_older_version_did_not_use_is_not_in_its_report(reservoir, tmp_path):
	table = tmp_path / 'old.csv'
	table.write_text('region,class,label,value_from,value_to,ha,percent\nextent,1,below 0,,0,700,70\n', encoding='utf-8')
	for result in ({'csv': str(table)}, {'rows': [{'region': 'extent', 'class': 1, 'label': 'below 0', 'ha': 700.0}]}):
		assert 'step' not in publish.used_args('area_by_class', CALL, result)
		facts = dict(report.item_facts('area_by_class', CALL, result))
		assert facts['Method'] == report.METHODS['area_by_class_breaks'] and 'Step' not in facts
		assert 'each year' not in report.item_title('area_by_class', CALL, result)
	res = services.area_by_class(csv=str(tmp_path / 'w.csv'), **CALL)
	assert publish.used_args('area_by_class', CALL, res) == publish.used_args('area_by_class', CALL, {'csv': res['csv']}) == CALL
	for version, kept in (('0.3.172', False), (__version__, True)):  # the parameters next to it, also of its chart
		png = tmp_path / f'{version}.png'
		png.write_bytes(b'')
		parameters_file = parameters.path_of(str(png))
		with open(parameters_file, 'w', encoding='utf-8') as f:
			json.dump({'monitoreo': version, 'analysis': 'area_by_class', 'parameters': CALL}, f)
		assert ('step' in publish._saved_call(str(png))['args']) is kept


def test_two_features_with_the_same_name_do_not_share_their_images(reservoir, monkeypatch):
	one = classes.hectares_steps
	monkeypatch.setattr(classes, 'hectares_steps', lambda *a, **k: [[('Baza', by) for _, by in s * 2] for s in one(*a, **k)])
	monkeypatch.setattr(services.variables, 'region_counts', lambda spec, regions, steps: [{a: n for a, _ in steps} for n in (6, 9)])
	asked = []
	monkeypatch.setattr(services.variables, 'satellites', lambda spec, region, items: asked.extend(items))
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		res = services.area_by_class(**CALL)
	assert {p['region'] for p in res['partial_steps']} == {'Baza', 'Baza (2)'} and asked == []
	assert {r['region'] for r in res['rows'] if r.get('low_coverage')} == {'Baza', 'Baza (2)'}
	assert {(r['region'], r['n_images']) for r in res['rows']} == {('Baza', 6), ('Baza (2)', 9)}  # the images of each one


@node
def test_the_viewer_draws_them_over_time(reservoir, tmp_path):
	from test_annual_charts import _viewer
	res = services.area_by_class(csv=str(tmp_path / 'w.csv'), **CALL)
	spec = {'title': 'Water', 'summary': 'Water', 'results': [{'tool': 'area_by_class', 'args': CALL,
	                                                           'result': {k: v for k, v in res.items() if k != 'rows'}}]}
	folder = tmp_path / 'report'
	folder.mkdir()
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		rep = publish.build(spec, 'water', str(tmp_path), [], None, str(folder))
	assert publish.check_report(rep, str(folder)) == []
	r = rep['results'][0]
	assert r['step'] == 'annual' and 'each year' in r['title'] and r['classes'] == res['classes']
	out = _viewer(r, (folder / r['csv']).read_text(encoding='utf-8'))
	drawn = json.dumps(out['specs'][0])
	assert 'temporal' in drawn and res['classes'][1]['colour'] in drawn and '"ha"' in drawn


# the Earth Engine app -----------------------------------------------------------------------------------------------

SCRIPT = CORE[:CORE.index('var mo = MonitorEO;')] + r"""
var mo = MonitorEO;
process.stdout.write(JSON.stringify({
	cut: input.cuts.map(function (c) { return mo.cutSteps(c[0], c[1], c[2], c[3], c[4]); }),
	rows: input.rows.map(function (c) { return mo.stepAreaRows(c.steps, c.by, c.legend, c.images); }),
	summary: input.rows.map(function (c) { return mo.areaSummary(c.marked, 'annual', c.season); }),
	empty: input.rows.map(function (c) { return mo.emptySteps(c.marked, c.steps, 'annual', {ref: input.landsat, season: c.season}); }),
	old: input.versions.map(mo.unusedAreaStep)}));
"""


def _same(a, b):
	if isinstance(a, dict):
		return isinstance(b, dict) and set(a) == set(b) and all(_same(a[k], b[k]) for k in a)
	if isinstance(a, (list, tuple)):
		return isinstance(b, list) and len(a) == len(b) and all(map(_same, a, b))
	if isinstance(a, float) or isinstance(b, float):
		return a is not None and b is not None and a == pytest.approx(b, rel=1e-9, abs=1e-9)
	return a == b


SUMMER = ['06-01', '08-31']


def _years(ha, no_data=lambda i: 0.0, first=1985):
	"""The rows of a class with HA hectares in each year, and the rest of 1,000 ha in the other class, without NO_DATA(i)."""
	when = [(f'{first + i}-06-01', f'{first + i}-09-01') for i in range(len(ha))]
	by = [[('a', {1: h, 0: 1000 - h - no_data(i), classes.NO_DATA: no_data(i)})] for i, h in enumerate(ha)]
	return classes.step_rows(when, by, [(0, 'below 0', {}), (1, '0 or more', {})])


def test_the_trend_of_the_hectares_of_each_class():
	"""The hectares fall 5 a year, but the first and the last year, both odd, say the opposite."""
	ha = [500 - 5 * i + (i * 7) % 11 for i in range(30)]
	ha[0], ha[-1] = 300, 480
	low, high = classes.summary(_years(ha), 'annual', SUMMER)
	t = high['trend']
	assert high['changes']['first_last']['ha'] == 180 and t['slope'] == pytest.approx(-5, abs=0.5)
	assert t['significant'] and t['p_value'] < 0.001 and (t['n'], t['first_year'], t['last_year'], t['unsure']) == (30, 1985, 2014, False)
	assert low['trend']['slope'] == pytest.approx(-t['slope']) and low['trend']['p_value'] == pytest.approx(t['p_value'])
	assert '; trend -' in classes.summary_text(high) and 'ha per year, significant (p < 0.001; 1985-2014, 30 years)' in classes.summary_text(high)
	# only by years, and with enough of them
	assert classes.summary(_years(ha), 'monthly')[1]['trend'] is None
	assert classes.summary(_years(ha[:classes.TREND_YEARS - 1]), 'annual')[1]['trend'] is None
	assert classes.summary(_years(ha[:classes.TREND_YEARS]), 'annual')[1]['trend']['n'] == classes.TREND_YEARS
	assert '; trend' not in classes.summary_text(classes.summary(_years(ha[:5]), 'annual')[1])
	same = classes.summary(_years([100.0] * 12), 'annual')[1]['trend']
	assert same['slope'] == 0 and same['p_value'] == 1 and classes.trend_text(same).startswith('0 ha per year, not significant')


def test_a_class_with_no_hectares_in_most_years_says_its_direction():
	t = classes.summary(_years([0.0] * 25 + [1.0, 2.0, 3.0, 4.0, 5.0]), 'annual')[1]['trend']
	assert t['slope'] == 0 and t['significant'] and t['tau'] > 0
	assert '; it rises, although many years are equal' in classes.trend_text(t)
	from monitoreo import assistant
	assert 'sube, aunque muchos años son iguales' in assistant.trend_words(t, True)


def test_the_trend_of_the_pixels_without_data_is_not_sure():
	"""The class is always half of what is seen, and every year sees less: its hectares fall, its share does not."""
	rows = _years([(1000 - 8 * i) / 2 for i in range(20)], lambda i: 8.0 * i)
	t = classes.summary(rows, 'annual')[1]['trend']
	assert t['significant'] and t['slope'] == pytest.approx(-4) and t['unsure'] and 'not sure' in classes.trend_text(t)


def test_a_trend_of_years_that_depend_on_the_one_before_says_so():
	t = {'slope': -12.34, 'tau': -0.3, 'p_value': 0.0496, 'significant': True, 'p_ar1': 0.2, 'phi': 0.5, 'n': 30, 'first_year': 1985, 'last_year': 2014,
	     'unsure': False}
	assert classes.trend_text(t) == ('-12.3 ha per year, significant (p = 0.0496; 1985-2014, 30 years), but not if each year depends on the '
	                                 'one before (MK-AR1, p = 0.2)')
	assert classes.p_text(0.04999) == 'p = 0.04999' and classes.p_text(0.31) == 'p = 0.31' and classes.p_text(1.0) == 'p = 1'
	assert classes.slope_text(0.0423) == '+0.042' and classes.slope_text(-1234.5) == '-1,234.5'


def test_the_trend_of_the_hectares_is_cited():
	ids = lambda **kw: {r['id'] for r in references.cite('area_by_class', dict(CALL, **kw))['references']}  # noqa: E731
	long = ids(start='1985-06-01', end='2026-08-31', step='annual', sensor='Landsat')
	assert {'mann1945', 'sen1968', 'hamed1998'} <= long
	assert 'mann1945' not in ids(start='2015-10-01', end='2024-05-31', step='annual', sensor='Landsat', season=['10-01', '05-31'])  # 9 winters
	assert 'mann1945' not in ids(start='2018-09-01', end='2024-09-30', step='annual')
	assert 'mann1945' not in ids(start='2000-09-01', end='2024-09-30', step='monthly', sensor='Landsat')


@node
def test_the_app_has_the_same_rows_and_key_figures():
	def steps(period, step, season):
		return [(a.isoformat(), b.isoformat()) for w in composite.windows(period, season)
		        for _, a, b in ([w] if step == 'annual' else composite.bins(w, step))]
	cuts = [(steps(p, step, season), step, p, season, today)
	        for p in (['2018-09-01', '2026-09-30'], ['2020-01-01', '2022-12-31'], ['2019-11-15', '2022-05-01'])
	        for step in ('annual', 'monthly', '16-day') for season in (None, SNOW) for today in ('2022-01-15', '2027-01-01')]
	legend = [(c, label, {'value_from': lo, 'value_to': hi}) for c, label, lo, hi in classes.break_classes([0, 0.1])]
	cases = []
	for names in (['a'], ['a', 'b', 'a']):
		when = [(f'{2000 + i}-10-01', f'{2001 + i}-07-01') for i in range(6)]
		by = [[(g, {c: (7.3 * (i + 1) * (c + 2) + k) % 50 for c in (0, 1, 2)} | {classes.NO_DATA: 3.7 * i * (k + 1)})
		       for k, g in enumerate(names)] for i in range(6)]
		by[2] = [(g, {0: 0.0, 1: 0.0, 2: 0.0, classes.NO_DATA: 60.0}) for g in names]  # a step without data
		images = [{a: 10 * k + i for i, (a, _) in enumerate(when)} for k in range(len(names))]
		rows = classes.step_rows(when, by, legend, images)
		marked = [dict(r, **({'partial': 1} if r['date'] == '2000-10-01' else {}),
		               **({'low_coverage': 1} if r['date'] == '2004-10-01' else {})) for r in rows]
		cases.append({'steps': when, 'by': by, 'legend': legend, 'images': images, 'marked': marked, 'season': SNOW, 'want': rows})
	when = [(f'{1985 + i}-06-01', f'{1985 + i}-09-01') for i in range(14)]  # with a trend: 12 years are used
	for hidden in (0.0, 30.0):  # the years without data of the second case hide the trend of the first
		by = [[('a', {0: 50 - 2 * i - (i % 3), 1: 30 + (i * 7) % 5, 2: 20 + 2 * i, classes.NO_DATA: hidden * (i % 2) + hidden * i / 10})]
		      for i in range(14)]
		images = [{a: i + 1 for i, (a, _) in enumerate(when)}]
		rows = classes.step_rows(when, by, legend, images)
		marked = [dict(r, **({'low_coverage': 1} if r['date'][:4] in ('1987', '1990') else {})) for r in rows]
		cases.append({'steps': when, 'by': by, 'legend': legend, 'images': images, 'marked': marked, 'season': SUMMER, 'want': rows})
	from monitoreo import catalog
	versions = ['0.3.173', '0.3.52', '0.4.0', 'dev']
	run = subprocess.run(['node', '-e', SCRIPT, GEE], capture_output=True, text=True, timeout=60,
	                     input=json.dumps({'cuts': cuts, 'rows': cases, 'versions': versions,
	                                       'landsat': catalog.find('NDVI', 'Landsat')['ref']}))
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	want = [classes.cut_steps(*c[:4], today=dt.date.fromisoformat(c[4])) for c in cuts]
	assert _same(want, out['cut']) and any(want)
	assert _same([c['want'] for c in cases], out['rows'])
	assert _same([classes.summary(c['marked'], 'annual', c['season']) for c in cases], out['summary'])
	assert [s['trend']['n'] for s in out['summary'][-1]] == [12, 12, 12] and out['summary'][0][0]['trend'] is None
	for c, got in zip(cases[:2], out['empty']):
		items = classes.empty_steps(c['marked'], 'annual', SNOW)
		assert got == [{'regions': None, 'names': [items[0]['name']], 'none': False, 'fill': got[0]['fill'], 'scene': False}]
	assert out['old'][1] and not out['old'][2] and not out['old'][3]


# the group Area by class driven as a user would: NDWI of Sentinel-2, break 0, a table of each year, only September; the
# region of 1000 ha of the fixture reservoir
PANEL_STEPS = r"""
var out = {}, water = input.water;
answer = {info: {area: 1e7, centroid: [-4.17, 36.88], total: 1e7, boundsArea: 1e7}, n: 1};
selectWith('view').opts.onChange('view');
button('Use the map view').opts.onClick();
selectWith('water').opts.onChange('water');
selectWith(input.ref).opts.onChange(input.ref);
textbox(function (w) { return w.opts.value === '2025-01-01'; }).opts.onChange('2018-01-01');
textbox(function (w) { return w.opts.value === '2025-12-31'; }).opts.onChange('2023-12-31');
check(input.season).opts.onChange(true);
textbox(function (w) { return w.opts.value === '06-01'; }).opts.onChange('09-01');
textbox(function (w) { return w.opts.value === '08-31'; }).opts.onChange('09-30');
selectWith('breaks').opts.onChange('breaks');
var steps = selectWith('none');
out.steps = steps.opts.items.map(function (i) { return i.value; });
steps.opts.onChange('monthly');  // then a variable with a value per year and a fixed layer, and back
function variable(ref) {
	selectWith('all').opts.onChange('all');
	selectWith(ref).opts.onChange(ref);
	var w = selectWith('none');
	return w ? w.opts.value : null;
}
out.after = [variable(input.yearly), variable(input.fixed), variable(input.ref)];
selectWith('none').opts.onChange('annual');
field(input.placeholder).opts.onChange('0');
var asked = 0;
answer = function () {  // first the images of each step, then the hectares of its classes
	asked += 1;
	if (asked === 1) return {features: [{properties: {n: water.map(function () { return 6; })}}]};
	var p = {name: 'Map view'};
	water.forEach(function (w, i) {
		p['s' + i + 'c0'] = 1000 - w - (i === 2 ? 500 : 0);
		p['s' + i + 'c1'] = w;
		p['s' + i + 'c2'] = i === 2 ? 500 : 0;
	});
	return {features: [{properties: p}]};
};
button('Compute the areas').opts.onClick();
out.texts = last().texts;
out.charts = find(results, 'Chart').map(function (c) {
	return {type: c.opts.type, rows: (c.opts.table.rows || c.opts.table).length, options: c.opts.options};
});
asked = 0;
answer = function () {  // from 5 ha of water in the first year to 300; the third one without images
	asked += 1;
	if (asked === 1) return {features: [{properties: {n: water.map(function (w, i) { return i === 2 ? 0 : 6; })}}]};
	var p = {name: 'Map view'};
	water.forEach(function (w, i) {
		var h = i === 2 ? 0 : i ? 300 : 5;
		p['s' + i + 'c0'] = i === 2 ? 0 : 1000 - h;
		p['s' + i + 'c1'] = h;
		p['s' + i + 'c2'] = i === 2 ? 1000 : 0;
	});
	return {features: [{properties: p}]};
};
button('Compute the areas').opts.onClick();
out.again = last().texts;
process.stdout.write(JSON.stringify(out));
"""


def _season():  # the English label of the checkbox of the season
	with open(f'{GEE}/ui.js', encoding='utf-8') as f:
		ui = f.read()
	return re.findall(r"[ \t{]season: '([^']+)'", ui)[1]


@node
def test_the_panel_of_the_app():
	from test_themes import GEE as FOLDER, PANEL, _build
	from monitoreo import catalog
	ref = catalog.find('NDWI', 'Sentinel-2')['ref']
	script = PANEL[:PANEL.index('var out = {};')].replace("} : answer;\n", "} : typeof answer === 'function' ? answer() : answer;\n") \
		+ PANEL_STEPS
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': {}, 'ref': ref,
	        'yearly': catalog.find('NPP', 'Modis')['ref'], 'fixed': catalog.find('ELEVATION', 'Copernicus')['ref'],
	        'water': list(WATER.values()), 'placeholder': 'e.g. 1500, 2000 or 0,1; 0,2', 'season': _season()}
	run = subprocess.run(['node', '-e', script, FOLDER], input=json.dumps(data), capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr[-3000:]
	out = json.loads(run.stdout)
	assert out['steps'] == ['none', 'annual', 'monthly', '16-day']
	assert out['after'] == ['annual', None, 'none']  # never a step that the variable has not
	charted = [c for c in out['charts'] if c['type'] == 'AreaChart']
	assert [(c['options']['title'], c['rows'], c['options']['vAxis']['viewWindow']['min']) for c in charted] == [
		('below 0', 6, 0), ('0 or more', 6, 0)]  # a chart per class, every step, from 0
	assert [c['options']['colors'][0] for c in charted] == [f'#{c}' for c in classes.break_colours([0], catalog.find('NDWI', 'Sentinel-2'))]
	key = next(t for t in out['texts'] if t.startswith('0 or more'))
	assert '120 ha (2023) [-180 ha (-60 %) from the first]' in key and '300 ha (2018)' in key and '90' not in key  # not the September half seen
	assert any('Hollow' in t or 'hollow' in t for t in out['texts']), out['texts']
	key = next(t for t in out['again'] if t.startswith('0 or more'))
	assert '[+295 ha (+5900 %) from the first]' in key  # from 5 ha of 1000: the percent too
	assert '2020: no images in the season' in out['again'], out['again']  # Sentinel-2: nothing about Landsat 7
	table = next(c for c in out['charts'] if c['type'] == 'Table')
	assert table['rows'] == 13  # its header and the two classes of the six years


@node
def test_the_bars_of_many_classes_have_room():
	"""The bar chart of the areas of the app grows with its rows: with a fixed height, those of 8 regions of 11 classes were not
	seen (issue #523)."""
	with open(f'{GEE}/ui.js', encoding='utf-8') as f:
		ui = f.read()
	code = ui[ui.index('	function barRows('):]
	code = code[:code.index('\n	}\n') + 4] + 'process.stdout.write(JSON.stringify([barRows(4, 60, {}), barRows(88, 20, {}), barRows(28, 55, {})]));'
	few, many, long = json.loads(subprocess.run(['node', '-e', code], capture_output=True, text=True, timeout=60).stdout)
	assert few == {} and many['height'] >= 88 * 16 and "'BarChart', barRows(" in ui
	# the names in a single line, or room for their lines: Google Charts leaves out every other name that it folds
	assert many['chartArea']['left'] >= 20 * 6 and long['chartArea']['left'] <= 190 and long['height'] >= 28 * 30


@node
def test_a_white_bar_has_an_edge():
	"""The class of the highest elevations is white in the ramp of the elevation: its bar was not seen on the white chart."""
	from monitoreo import catalog
	with open(f'{GEE}/ui.js', encoding='utf-8') as f:
		ui = f.read()
	assert 'ffffff' in classes.break_colours([1000, 3500], catalog.find('ELEVATION', 'Copernicus'))
	code = ui[ui.index('	function barStyle('):]
	code = code[:code.index('\n	}\n') + 4] + "process.stdout.write(barStyle('#ffffff'));"
	style = subprocess.run(['node', '-e', code], capture_output=True, text=True, timeout=60).stdout
	assert style.startswith('color: #ffffff; ') and 'stroke-color: #555555' in style and 'barStyle(colour[r.label])' in ui
