"""The warnings of the chlorophyll in a coastal lagoon (the Mar Menor): how to keep the steps left out when the coverage jumps at a
date, the wording of the variables of the water, and the Chl-a of MODIS out of the open sea, in the package, its Spanish and the
Earth Engine app, without Earth Engine."""
import itertools
import json
import os
import shutil
import subprocess
import warnings

import pytest

from monitoreo import catalog, coverage, sensors, services, timeseries, warnings_es

GEE = os.path.join(os.path.dirname(__file__), '..', 'gee')
MODIS = catalog.find('Chl-a', 'Modis')
NDVI = catalog.find('NDVI', 'Landsat')
JUMP = 'From 2022 on, the steps see more of the region than before'
COMMON = 'compare the common pixels (common_pixels true, with min_coverage 0) and look whether their values jump on that date too.'


def _rows(shares, region='Mar Menor', first=2003):
	return [{'region': region, 'date': f'{first + i}-07-01', 'value': 3.0 + i, 'coverage': c, 'n_images': 123, 'n_pixels': 3}
	        for i, c in enumerate(shares)]


def _warned(rows, entry=MODIS, step='annual', stat='mean', common=False, least=None, left_out=True):
	spec = {'index': entry['index'], 'sensor': entry['sensor'], 'collection': entry['col'], 'ref': entry['ref'], 'metric': 'mean',
	        'period': ['2003-01-01', '2025-12-31'], 'season': ['07-01', '10-31']}
	steps = sorted({(r['date'], r['date'][:4] + '-11-01') for r in rows})
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		with coverage.collect() as notes:
			coverage.seen_in_part(spec, rows, steps, step, least, stat, left_out, common=common)
	return [w for w in notes.warnings if ' steps of ' in w]


MAR_MENOR = _rows([.3733] * 8 + [.5994] * 2 + [.3733] * 9 + [1] * 4)  # 2003-2021 and 2022-2025


def test_a_jump_suggests_the_common_pixels_first():
	text, = _warned(MAR_MENOR)
	assert 'That is more than half of the steps with a value. ' + JUMP in text and text.endswith(COMMON)
	assert 'longer step' not in text and 'e.g. 0.5' not in text
	assert 'driest' not in text and 'may not be like the others' in text
	es = warnings_es.spanish(text)
	assert 'Desde 2022, los pasos ven más región que antes' in es and 'compara los píxeles comunes' in es
	assert 'no ser como los demás' in es and 'secos' not in es


def test_a_jump_that_the_common_pixels_cannot_compare():
	text, = _warned(MAR_MENOR, stat='median')
	assert JUMP in text and 'common_pixels' not in text and text.endswith('compare only the steps of one side of that date.')
	assert 'solo los pasos de un lado' in warnings_es.spanish(text)


def test_never_what_the_analysis_already_does():
	scattered = _rows([.3, 1, .3, .3, 1, .3, .3, 1, .3])
	text, = _warned(scattered)
	assert text.endswith('with a value: common_pixels with min_coverage 0 would keep more of them.')
	text, = _warned(scattered, common=True)
	assert text.endswith('with a value: min_coverage 0, as the common pixels are on, would keep more of them.')
	assert 'porque los píxeles comunes están activados, se conservarían más.' in warnings_es.spanish(text)
	text, = _warned(MAR_MENOR, common=True)
	assert 'From 2022' not in text and 'common_pixels' not in text and 'min_coverage 0, as' in text
	text, = _warned(scattered, step='monthly')
	assert ': a longer step (e.g. annual, with a season) or common_pixels with min_coverage 0 would keep more of them.' in text
	half = _rows([.6, 1, .6, .6, 1, .6, .6, 1, .6])
	assert ': a smaller min_coverage (e.g. 0.5) or common_pixels' in _warned(half)[0]
	assert ': a smaller min_coverage (e.g. 0.5) or common' in _warned(half, least=.7)[0]
	assert 'e.g. 0.5' not in _warned(_rows([.4, 1, .4, .4, 1, .4, .4, 1, .4]), least=.5)[0]  # the one in use


def test_what_is_a_jump():
	def jump(*regions):
		rows = [r for i, shares in enumerate(regions) for r in _rows(shares, f'R{i}')]
		return coverage.jump([r for r in rows if r['coverage'] < .8], rows, {id(r): r['region'] for r in rows})
	assert jump([.3] * 3 + [1] * 3) == ('2006-07-01', True)
	assert jump([1] * 4 + [.3] * 3) == ('2007-07-01', False)
	assert jump([.3] * 2 + [1] * 5) is None and jump([.3] * 6) is None  # few on a side; no other side
	assert jump([.3] * 3 + [1] * 3 + [.3]) is None  # it comes and goes
	assert jump([.3] * 3 + [1] * 3, [1] * 6) == ('2006-07-01', True)  # a region without steps in part
	assert jump([.3] * 3 + [1] * 4, [.3] * 4 + [1] * 3) is None  # at two dates
	assert jump([.3] * 3 + [1] * 3, [1] * 3 + [.3] * 3) is None  # each in one direction


def test_a_winter_is_not_a_jump():
	months = [{'region': 'Baza', 'date': f'{y}-0{m}-01', 'value': .5, 'coverage': c, 'n_images': 5, 'period': p}
	          for y, p, shares in ((2018, 'reference', (.3, .5, .4)), (2020, 'other', (1, .9, .95))) for m, c in enumerate(shares, 1)]
	for stat in ('mean', 'median'):
		text, = _warned(months, NDVI, 'monthly', stat)
		assert 'of the region than before' not in text and 'one side' not in text


def test_two_periods_are_not_told_to_drop_one():
	rows = [dict(r, period='reference' if r['date'] < '2022' else 'other') for r in MAR_MENOR]
	assert JUMP in _warned(rows)[0]  # the common pixels compare them
	assert 'one side' not in _warned(rows, stat='median')[0]


def test_less_than_half_left_out_also_says_the_jump():
	text, = _warned(_rows([.3] * 3 + [1] * 8))
	assert 'more than half' not in text and 'From 2006 on' in text
	assert 'Desde 2006' in warnings_es.spanish(text)


def test_the_land_keeps_its_words():
	text, = _warned(MAR_MENOR, NDVI)
	assert 'the driest or the greenest ones' in text
	assert coverage._other_cover({'index': 'NDVI', 'sensor': 'Landsat', 'collection': NDVI['col']}) == 'water'
	water = {(e['index'], e['sensor']) for e in catalog.variables() if sensors.of_water(e)}
	assert ('NDCI', 'Sentinel-2') in water and ('NDWI', 'Landsat') in water and ('NDWI', 'Modis') not in water


def test_few_pixels_of_the_water():
	spec = {'index': 'Chl-a', 'sensor': 'Modis', 'collection': MODIS['col']}
	text = timeseries.few_pixels(MAR_MENOR[:1], spec, 4616)
	assert '(e.g. between the shore and the open water)' in text and 'mountain' not in text
	assert 'entre la orilla y el agua abierta' in warnings_es.spanish(text)
	rain = timeseries.few_pixels(MAR_MENOR[:1], {'index': 'PRECIP', 'sensor': 'TerraClimate'}, 4638.3)
	assert 'the relief of a mountain area' in rain and 'el relieve de una zona de montaña' in warnings_es.spanish(rain)


def test_the_cause_without_filters_is_the_land():
	spec = {'index': 'Chl-a', 'sensor': 'Modis', 'collection': MODIS['col']}
	text = coverage._why_no_data(spec)
	assert '(e.g. land, or the edge' in text
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		with coverage.collect() as notes:
			coverage.never_whole_warning(spec, {'Mar Menor': .37}, .8, True)
	assert 'p. ej. la tierra' in warnings_es.spanish(notes.warnings[0])


def test_modis_out_of_the_open_sea(monkeypatch):
	monkeypatch.setattr(services, 'open_sea', lambda region: region == 'far')
	args = {'variable': 'Chl-a', 'sensor': 'Modis'}
	text, = services.valid_area_warnings(dict(args, region='lagoon'))
	assert 'made for the open sea' in text and 'NDCI (Sentinel-2, since 2017)' in text
	assert services.valid_area_warnings(dict(args, region='far')) == []
	es = warnings_es.spanish(text)
	assert es.startswith('Chl-a de Modis está hecha para el mar abierto') and 'NDCI' in es
	assert [e['ref'] for e in catalog.variables() if sensors.open_sea_only(e)] == [17, 18]
	ui = open(os.path.join(GEE, 'ui.js'), encoding='utf-8').read()
	assert ui.count('needsOpenSea(e)') == 3 and 'openSeaFirst(e.openSea, start(), again)' in ui  # asked before, only if needed


def test_the_open_sea_without_asking(monkeypatch):
	def fails(*a, **k):
		raise RuntimeError('asked')
	monkeypatch.setattr(services.areas, 'region', fails)
	assert services.open_sea({'sea': 'Alboran Sea'}) and services.open_sea({'sea_at': [-4, 36]})
	assert services.open_sea({'sea': 'Balearic Sea', 'within': {'bbox': [-.5, 38.2, -.4, 38.3]}}) is False  # a part: asked
	assert services.open_sea(None) is False and services.open_sea({'point': [-.8, 37.7]}) is False  # not known: warned


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_the_app_says_the_same():
	series = [MAR_MENOR, [dict(r, period='reference' if r['date'] < '2022' else 'other') for r in MAR_MENOR], _rows([.3, 1, .3, .3, 1, .3, .3, 1, .3]), _rows([.6, 1, .6, .6, 1, .6, .6]), _rows([1] * 4 + [.3] * 3),
	          _rows([.3] * 3 + [1] * 3) + _rows([.3] * 4 + [1] * 2, 'B')]
	cases = [dict(rows=r, ref=e['ref'], step=step, stat=stat, common=c, least=least, left=left)
	         for r, e, step, stat, c, least, left in itertools.product(
	             series, (MODIS, NDVI), ('annual', 'monthly'), ('mean', 'median'), (False, True), (None, .7), (True, False))]
	entries = {MODIS['ref']: MODIS, NDVI['ref']: NDVI}
	expected = [_warned(c['rows'], entries[c['ref']], c['step'], c['stat'], c['common'], c['least'], c['left']) for c in cases]
	code = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        'var mo = global.MonitorEO, given = JSON.parse(fs.readFileSync(0, "utf8"));'
	        'process.stdout.write(JSON.stringify(given.map(function (c) {'
	        "var s = mo.spec({ref: c.ref, period: ['2003-01-01', '2025-12-31'], metric: 'mean', season: ['07-01', '10-31']});"
	        "var steps = c.rows.map(function (r) { return [r.date, r.date.slice(0, 4) + '-11-01']; }); mo.resetNotes();"
	        'mo.seenInPart(s, c.rows, steps, c.step, c.least, c.stat, c.left, null, c.common);'
	        "return mo.notes().warnings.filter(function (w) { return w.indexOf(' steps of ') >= 0; }); })));")
	run = subprocess.run(['node', '-e', code], input=json.dumps(cases), capture_output=True, text=True, cwd=GEE, timeout=60)
	assert run.returncode == 0, run.stderr[-2000:]
	for case, js, py in zip(cases, json.loads(run.stdout), expected):
		assert js == py, {k: v for k, v in case.items() if k != 'rows'}


@pytest.mark.ee
def test_the_open_sea_in_earth_engine():
	def box(x, y, d):
		return {'bbox': [x - d, y - d, x + d, y + d]}
	services.init()
	assert services.open_sea(box(-4, 36.1, .2)) and services.open_sea(box(-20, 35, 1))
	assert not services.open_sea({'wdpa_id': 555524031}) and not services.open_sea(box(6.5, 46.43, .1))  # the Mar Menor, Lake Geneva
