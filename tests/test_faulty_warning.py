"""The warning of the scenes of Landsat 5 left out for their shutter (coverage.faulty_warning, issue 523) and the axis of
dates of the anomalies of the Earth Engine app, whose bars ended in 2011 for the months of 2001-2023."""

import json
import os
import shutil
import subprocess
import warnings

import pytest

from monitoreo import catalog, coverage, sensors, warnings_es

from test_single_date_chart import FUNCTIONS, UI, _function

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
CAMPO = os.path.join(os.path.dirname(GEE), 'campo', 'app', 'src', 'main', 'assets', 'www', 'lib')
FIRST, SECOND = '2001-08-21 to 2001-10-18', '2002-01-29 to 2002-04-30'
# (variable, sensor, period, season, the days that the warning names or None)
CASES = [('NDVI', 'Landsat', ['1984-01-01', '2024-12-31'], None, f'{FIRST} and {SECOND}'),
         ('LST', 'Landsat', ['2001-01-01', '2001-12-31'], None, FIRST),
         ('NDVI', 'Landsat', ['2001-10-18', '2002-01-28'], None, FIRST),  # the last day of the first one
         ('NDVI', 'Landsat', ['2001-10-19', '2002-01-28'], None, None),  # between both
         ('NDVI', 'Landsat', ['2002-04-30', '2003-01-01'], None, SECOND),
         ('NDVI', 'Landsat', ['2002-05-01', '2020-12-31'], None, None),
         ('NDVI', 'Landsat', ['1990-01-01', '2020-12-31'], ['06-01', '08-15'], None),  # no summer has those days
         ('NDVI', 'Landsat', ['1990-01-01', '2020-12-31'], ['06-01', '09-30'], FIRST),
         ('NDVI', 'Landsat', ['1990-10-01', '2020-04-30'], ['12-01', '02-28'], SECOND),  # across the new year
         ('NDSI', 'Landsat', ['2001-01-01', '2001-12-31'], None, FIRST),  # the snow keeps them, maybe with the stripes
         ('NDSI', 'Landsat', ['2001-12-01', '2002-02-28'], None, SECOND),  # before the first flag of USGS
         ('ALBEDO', 'Landsat', ['1984-01-01', '2024-12-31'], None, f'{FIRST} and {SECOND}'),
         ('SCD', 'Landsat', ['2002-05-01', '2003-12-31'], None, None),
         ('NDVI', 'Modis', ['2001-01-01', '2002-12-31'], None, None),
         ('NDVI', 'Sentinel-2', ['2018-01-01', '2020-12-31'], None, None)]


def _warned(index, sensor, period, season):
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		return coverage.faulty_warning({'period': period, 'season': season, 'quality': {}}, catalog.find(index, sensor))


@pytest.mark.parametrize('index, sensor, period, season, days', CASES)
def test_the_days_left_out(index, sensor, period, season, days):
	text = _warned(index, sensor, period, season)
	if days is None:
		assert text is None
		return
	some = index in sensors.KEEP_SATURATED
	assert text.startswith(f"{'Some' if some else 'All the'} images of Landsat 5 of {days} {'may have' if some else 'are left out'}")
	assert ('take the values of those days with care' in text) == some
	es = warnings_es.spanish(text)
	assert days.replace(' to ', ' a ').replace(' and ', ' y ') in es and 'left out' not in es


def test_the_check_of_the_period_gives_it_once():
	"""coverage.check, which every service calls: the answer of each tool has it."""
	spec = {'period': ['2000-01-01', '2005-12-31'], 'season': None, 'quality': {'harmonize': True}}
	with coverage.collect() as notes, pytest.warns(coverage.FaultyScenesWarning):
		for _ in range(2):
			coverage.check(spec, catalog.find('NDVI', 'Landsat'))
	assert len([w for w in notes.warnings if ' images of Landsat 5 of ' in w]) == 1


def test_a_condition_says_whose_it_is():
	with coverage.collect() as notes, coverage.labelled('where, the condition on NDVI (Landsat): '):
		_warned(*CASES[0][:4])
	assert warnings_es.spanish(notes.warnings[0]).startswith('where, la condición sobre NDVI (Landsat): Todas las imágenes')


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
@pytest.mark.parametrize('folder', [GEE, CAMPO])
def test_the_apps_say_the_same(folder):
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
process.stdout.write(JSON.stringify(input.map(function (c) {
	var s = {ref: c[0], period: c[1], season: c[2], quality: {}};
	MonitorEO.resetNotes();
	MonitorEO.checkPeriod(s, '2026-12-31');
	var found = MonitorEO.notes().warnings.filter(function (w) { return / images of Landsat 5 of /.test(w); });
	return found.length > 1 ? found : found[0] || null;
})));"""
	given = [[catalog.find(i, s)['ref'], p, season] for i, s, p, season, _ in CASES]
	run = subprocess.run(['node', '-e', script, folder], input=json.dumps(given), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr[-2000:]
	assert json.loads(run.stdout) == [_warned(*c[:4]) for c in CASES]


# the axis of the anomalies of the app ----------------------------------------------------------------------------------

def _anomalies(rows, season=None):
	source = UI.read_text(encoding='utf-8')
	script = '\n'.join(_function(source, n) for n in FUNCTIONS + ('anomalyChart',)) + """
var MOST_SEASONS = 12;
var mo = {hollow: function (r) { return r.z !== null && r.coverage < 0.5; }, stepName: function (d) {
	return d.slice(0, 4) + '-' + String(Number(d.slice(0, 4)) + 1).slice(2); }};
function t(x) { return x; }
function num(x) { return String(x); }
var ui = {Chart: function (table, type, options) { return {table: table, type: type, options: options}; }};
console.log(JSON.stringify(anomalyChart(%s, 'A', 1.5, ['8c510a', '01665e'], %s)));""" % (json.dumps(rows), json.dumps(season))
	return json.loads(subprocess.run(['node', '-e', script], capture_output=True, text=True, check=True).stdout)


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_anomalies_have_an_axis_of_dates():
	months = [f'{y}-{m:02}-01' for y in range(2001, 2024) for m in range(1, 13)]
	chart = _anomalies([{'date': d, 'z': None if d == '2001-01-01' else 0.5, 'coverage': 1} for d in months])
	assert chart['table']['cols'][0] == {'id': 'd', 'label': 'date', 'type': 'date'}
	dates = [r['c'][0]['v'] for r in chart['table']['rows']]
	assert len(dates) == 276 and dates[0] == 'Date(2001, 0, 1, 12)' and dates[-1] == 'Date(2023, 11, 1, 12)'
	assert chart['options']['hAxis'] == {}  # Google Charts chooses the labels, over the whole period


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_anomalies_of_the_seasons_and_of_a_single_step():
	chart = _anomalies([{'date': f'{y}-10-01', 'z': 1, 'coverage': 1} for y in range(2000, 2024)], ['10-01', '06-30'])
	ticks = chart['options']['hAxis']['ticks']
	assert [x['f'] for x in ticks][:2] == ['2000-01', '2002-03'] and len(ticks) == 12
	assert chart['table']['rows'][0]['c'][0]['f'] == '2000-01'  # the tooltip
	one = _anomalies([{'date': '2020-01-01', 'z': 2, 'coverage': 1}])
	assert one['options']['hAxis']['ticks'][0]['f'] == '2020-01-01'  # an axis with width: else nothing is drawn
