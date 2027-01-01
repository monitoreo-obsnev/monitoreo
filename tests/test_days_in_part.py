"""The years and seasons with data on a part of their days (coverage.days_in_part, issue 570), and how the warnings say to turn a
filter off, without Earth Engine. The case: the albedo of Landsat of El Ejido, whose summer of 2011 has images only on 19 and 28 June."""
import json
import os
import shutil
import subprocess

import pytest

from monitoreo import assistant, coverage, services, variable, warnings_es

pytestmark = pytest.mark.filterwarnings('ignore')
GEE = os.path.join(os.path.dirname(__file__), '..', 'gee')
# what timeseries.days_seen gave there on 2027-01-01
SEEN = {2007: ('2007-06-01', '2007-08-27'), 2008: ('2008-06-19', '2008-07-28'), 2009: ('2009-06-22', '2009-08-09'), 2010: ('2010-06-16', '2010-08-12'),
        2011: ('2011-06-19', '2011-06-28'), 2013: ('2013-06-08', '2013-08-20')}


def _spec(**more):
	return dict(services.make_spec('ALBEDO', 'Landsat', '2007-01-01', '2013-12-31', season=['06-01', '08-31']), metric='mean', **more)


def _case(seen=None, region='El Ejido'):
	seen = seen or SEEN
	steps = [(f'{y}-06-01', f'{y}-09-01') for y in seen]
	return [{'region': region, 'date': f'{y}-06-01', 'value': .3, 'coverage': .97, 'n_images': 2, 'seen': list(d)} for y, d in seen.items()], steps


def _run(spec, rows, steps, *args):
	with coverage.collect() as notes:
		out = coverage.days_in_part(spec, rows, steps, 'annual', *args)
	return (*out, notes.warnings)


def test_the_summer_of_2011_is_named_with_its_dates_and_2010_is_not():
	rows, part, (text,) = _run(_spec(), *_case())
	assert '2 of the 6 steps' in text and '2011 (2011-06-19 to 2011-06-28, 10 of its 92 days)' in text and '2008 (' in text
	assert '2010' not in text and 'landsat7: "fill"' in text and "check 'Also Landsat 7 after 2003'" in text
	assert [r['date'][:4] for r in rows if r.get('low_coverage')] == ['2008', '2011']
	assert all(r['value'] == .3 and 'seen' not in r for r in rows)  # hollow, and with its value
	assert [(p['label'], p['data_from'], p['data_to'], p['left_out']) for p in part][1] == ('2011', '2011-06-19', '2011-06-28', False)


@pytest.mark.parametrize('left_out, words', [(False, 'do not compare'), (True, 'in the analysis'), ('map', 'the map takes'),
                                             ('period', 'between the periods')])
def test_what_it_says_in_each_analysis_and_in_spanish(left_out, words):
	for seen in (SEEN, {k: v for k, v in SEEN.items() if k != 2008}):  # several steps and one
		text, = _run(_spec(), *_case(seen), left_out)[2]
		assert words in text
		es = warnings_es.spanish(text)
		assert '2011-06-19 a 2011-06-28, 10 de sus 92 días' in es and 'Las imágenes de Landsat 7 pueden rellenarlos' in es
		assert ' the ' not in es and ' its ' not in es


def test_several_regions_and_a_long_list():
	rows, steps = _case()
	more, _ = _case({y: d if y != 2011 else ('2011-06-01', '2011-08-30') for y, d in SEEN.items()}, 'Tabernas')
	text, = _run(_spec(), rows + more, steps)[2]
	assert 'in some of the regions' in text and 'El Ejido: 2011-06-19' in text and 'en alguna de las regiones' in warnings_es.spanish(text)
	many = {2008: ('2008-06-01', '2008-08-30'), **{y: (f'{y}-06-01', f'{y}-06-{20 + y % 5}') for y in range(1990, 2008)}}
	text, = _run(_spec(), *_case(many))[2]
	assert 'more with more days' in text and 'más con más días' in warnings_es.spanish(text)


def test_without_any_step_with_half_of_its_season_no_year_is_named():
	"""Where the snow or the clouds hide the region half of each season, all its years are seen on the same part."""
	rows, part, (text,) = _run(_spec(), *_case({2001: ('2001-07-10', '2001-08-10'), 2002: ('2002-07-12', '2002-08-02')}))
	assert not part and not any(r.get('low_coverage') for r in rows)
	assert text.startswith('No step of ALBEDO (Landsat) has data on half of its season in El Ejido (at most on 32 of 92 days')
	assert warnings_es.spanish(text).startswith('Ningún paso de ALBEDO (Landsat) tiene datos en la mitad de su estación en El Ejido')


def test_the_steps_to_which_it_does_not_apply():
	summer, month = [('2011-06-01', '2011-09-01')], [('2011-06-01', '2011-07-01')]
	assert coverage.sees_days(_spec(), summer) and not coverage.sees_days(_spec(), month)
	assert not coverage.sees_days(dict(_spec(), metric='count'), summer)
	modis = dict(services.make_spec('NDVI', 'Modis', '2008-01-01', '2013-12-31'), metric='mean')
	assert not coverage.sees_days(modis, summer)
	rows, steps = _case()
	rows[4].update(partial=1)  # the one that the period cuts is already told
	assert '2011' not in ''.join(_run(_spec(), rows, steps)[2])
	rows = [{k: v for k, v in r.items() if k != 'seen'} for r in rows]
	assert _run(_spec(), rows, steps) == (rows, [], [])


def test_a_step_that_the_period_cuts_does_not_turn_the_check_off():
	"""The year that is not over, the first summer from August on or the last winter of a period of whole years (found by the review)."""
	cut, whole = ('2005-08-01', '2005-09-01'), ('2011-06-01', '2011-09-01')
	assert coverage.sees_days(_spec(), [cut, whole]) and coverage.long_steps([cut, whole]) == [whole]
	rows, steps = _case()
	rows = [{'region': 'El Ejido', 'date': cut[0], 'value': .3, 'coverage': .9, 'n_images': 1}] + rows
	assert '2011 (' in _run(_spec(), rows, [cut] + steps)[2][0]


def test_it_says_when_earth_engine_could_not_look(monkeypatch):
	from monitoreo import timeseries

	def fails(*_):
		raise RuntimeError('User memory limit exceeded.')
	monkeypatch.setattr(variable, 'native_scale', fails)

	class Region:
		def geometry(self):
			return None
	with coverage.collect() as notes:
		assert timeseries.days_seen(_spec(), Region(), _case()[1]) == {}
	with coverage.collect() as filling:
		coverage.days_not_seen_warning(_spec(), fill=True)
	(a,), (b,) = notes.warnings, filling.warnings
	assert 'each season of ALBEDO (Landsat)' in a and 'n_images' in warnings_es.spanish(a)
	assert 'repite el análisis' in warnings_es.spanish(b)


class _Region:  # an ee.Geometry or ee.FeatureCollection, only for its key
	def serialize(self):
		return 'r'


@pytest.mark.parametrize('fails', [False, True])
def test_fill_without_any_step_with_half_of_its_days_or_without_them(monkeypatch, fails):
	"""No step is filled for a day more where no step has half of its season; and an answer without the days is not kept."""
	from monitoreo import timeseries
	asked = []

	def series(spec, regions, step, metric, stat, scale=None, steps=None, coverage=False, days=False, **_):
		asked.append(len(steps))
		if fails:
			monitoreo_coverage.days_not_seen_warning(spec)
		last = '07-20' if spec['quality'].get('landsat7') is True else '07-19'
		return [{'region': 'r', 'date': a, 'value': 2, 'coverage': .97, 'n_images': 4,
		         **({} if fails else {'seen': [f'{a[:4]}-06-20', f'{a[:4]}-{last}']})} for a, _ in steps], 30
	monitoreo_coverage = coverage
	monkeypatch.setattr(timeseries, 'series', series)
	monkeypatch.setattr(variable, '_filled', {})
	monkeypatch.setattr(variable.ee, 'FeatureCollection', _Region)
	steps = [(f'{y}-06-01', f'{y}-09-01') for y in (2009, 2010, 2011, 2013)]
	for _ in range(2):
		with coverage.collect() as notes:
			assert variable.filled(dict(_spec(), quality={'landsat7': 'fill'}), _Region(), steps, 'annual') == []
		assert ["landsat7 'fill' only looked" in w for w in notes.warnings] == ([True] if fails else [])
	assert asked == ([4, 4] if fails else [4])


def test_fill_takes_landsat_7_in_the_summer_with_few_days(monkeypatch):
	from monitoreo import timeseries

	def series(spec, regions, step, metric, stat, scale=None, steps=None, coverage=False, days=False, **_):
		seven = spec['quality'].get('landsat7') is True
		assert days == 'mean'  # the days with data of the metric, not of the count
		out = [{'region': 'r', 'date': a, 'value': 2, 'coverage': .97, 'n_images': 4,
		        'seen': ['2011-06-10', '2011-08-20'] if seven and a == '2011-06-01' else list(SEEN[int(a[:4])])} for a, _ in steps]
		return out, 30
	monkeypatch.setattr(timeseries, 'series', series)
	variable._filled.clear()
	steps = [(f'{y}-06-01', f'{y}-09-01') for y in (2009, 2010, 2011, 2013)]

	class Region:  # an ee.Geometry or ee.FeatureCollection, only for its key
		def serialize(self):
			return 'r'
	monkeypatch.setattr(variable.ee, 'FeatureCollection', Region)
	with coverage.collect() as notes:
		found = variable.filled(dict(_spec(), quality={'landsat7': 'fill'}), Region(), steps, 'annual')
	variable._filled.clear()
	assert found == [['2011-06-01', '2011-09-01']]
	text, = notes.warnings
	assert 'or on less than 50% of their days' in text and '2011 (10 to 72 of its 92 days)' in text
	assert 'de 10 a 72 de sus 92 días' in warnings_es.spanish(text) and 'o menos del 50 % de sus días' in warnings_es.spanish(text)


def test_the_filters_are_turned_off_without_code():
	"""First how to do it in the tools with a window; in the assistant, what to ask it."""
	rows = [{'region': 'El Ejido', 'date': d, 'value': 1, 'coverage': c} for d, c in (('2010-06-01', .99), ('2011-06-01', .98), ('2015-06-01', .6), ('2016-06-01', .6))]
	steps = [(r['date'], r['date'][:4] + '-09-01') for r in rows]
	text = coverage.aerosols_warning(_spec(), rows, steps)
	assert "without it: uncheck 'aerosols' in 'Remove pixels with' (QGIS plugin, Earth Engine app); in code" in text
	lost = coverage.lost_text(_spec(), 'El Ejido', {'now': .5, 'none': .95, 'aerosols': .9})
	texts = [text, f'ALBEDO (Landsat) has data only on 50% of El Ejido: the statistics are those of that part, and may not be those of the whole region. {lost}']
	for w in texts:
		es = warnings_es.spanish(w)
		assert "desmarca 'aerosoles' en 'Quitar píxeles con'" in es
		assert 'ask me to repeat it without the aerosols filter.' in assistant.in_words(w)
		assert 'pídeme que lo repita sin el filtro de aerosoles.' in assistant.in_words(es)
		for said in (assistant.in_words(w), assistant.in_words(es)):
			assert 'quality' not in said and '--' not in said and 'QGIS' not in said


@pytest.mark.parametrize('name', list(coverage.FILTER_OFF))
def test_each_filter_in_the_words_of_the_assistant(name):
	en = f'To turn it off: {coverage.how_off(name)}. The end.'
	assert assistant.in_words(en) == f"To turn it off: ask me to repeat it without the {name.replace('_', ' ')} filter. The end."


def test_landsat_7_in_the_words_of_the_assistant():
	text, = _run(_spec(), *_case())[2]
	assert assistant.in_words(text).endswith('The images of Landsat 7 may fill them: ask me to repeat it with the images of Landsat 7 in those steps.')
	assert assistant.in_words(warnings_es.spanish(text)).endswith('pueden rellenarlos: pídeme que lo repita con las imágenes de Landsat 7 en esos pasos.')
	assert assistant.in_words(None) is None


def test_the_assistant_gives_the_model_the_dates():
	_, part, _ = _run(_spec(), *_case())
	assert '2011: 97 % of the region, data only from 2011-06-19 to 2011-06-28' in assistant.partial_text({'partial_steps': part})


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_the_earth_engine_app_says_the_same():
	"""mo.daysInPart, mo.howOff and mo.filledWarning of gee/core.js, with the texts, the rows and the partial_steps of Python."""
	half = {2001: ('2001-07-10', '2001-08-10'), 2002: ('2002-07-12', '2002-08-02')}
	two = (_case()[0] + _case({y: d if y != 2010 else ('2010-07-02', '2010-08-12') for y, d in SEEN.items()}, 'Tabernas')[0], _case()[1])
	many = {2008: ('2008-06-01', '2008-08-30'), **{y: (f'{y}-06-01', f'{y}-06-{20 + y % 5}') for y in range(1990, 2008)}}
	cases, steps = [], []
	for (rows, bounds), left in ((_case(), False), (_case(), True), (_case(half), False), (two, 'period'), (_case(many), 'map')):
		out, part, texts = _run(_spec(), rows, bounds, left)
		cases.append([rows, bounds, left])
		steps.append({'rows': out, 'partial': part, 'warnings': texts})
	code = ("const vm = require('vm'), fs = require('fs'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        "const given = JSON.parse(fs.readFileSync(0, 'utf8')), mo = global.MonitorEO;"
	        "console.log(JSON.stringify({how: given.filters.map(mo.howOff), cases: given.cases.map(function (c) {"
	        "  const s = mo.spec(Object.assign({ref: given.ref}, given.spec)), noted = mo.noNotes(); let out;"
	        "  mo.withNotes(noted, function () { out = mo.daysInPart(s, c[0], c[1], 'annual', c[2]); });"
	        "  return {rows: out.rows, partial: out.partial, warnings: noted.warnings};}),"
	        "  cut: mo.seesDays(mo.spec(Object.assign({ref: given.ref}, given.spec)), [['2005-08-01', '2005-09-01'], ['2011-06-01', '2011-09-01']])}));")
	given = {'cases': cases, 'filters': list(coverage.FILTER_OFF),
	         'ref': variable.entry_of(_spec())['ref'], 'spec': {'period': ['2007-01-01', '2013-12-31'], 'season': ['06-01', '08-31'], 'metric': 'mean'}}
	run = subprocess.run(['node', '-e', code], input=json.dumps(given), capture_output=True, text=True, cwd=GEE, timeout=60)
	assert run.returncode == 0, run.stderr
	got = json.loads(run.stdout)
	assert got['cut'] is True
	assert got['how'] == [coverage.how_off(f) for f in coverage.FILTER_OFF]
	for mine, theirs in zip(got['cases'], steps):
		assert mine == theirs
