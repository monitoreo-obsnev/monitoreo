"""The map of standardized anomalies without the trend of the reference (detrend of compare_map and
download_comparison): the prediction of the least-squares line of the reference years for the other period, its
residual standard deviation and Student's t of the prediction (Draper & Smith 1998), in every tool; the |z| that the
FDR asks; and, with Earth Engine, the same numbers as numpy and scipy on pixels of Picos de Europa."""

import inspect
import json
import math
import os
import shutil
import subprocess

import pytest

from monitoreo import assistant, cli, references, report, services, trends

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
REGION = {'bbox': [-3.5, 37.0, -3.4, 37.1]}


def test_the_lever_and_the_z_that_the_fdr_asks():
	"""14 years of reference (2003-2016) and 2017: the mean years 2009.5 and 2017, Sxx = n (n^2 - 1) / 12 = 227.5, and
	the lever 7.5^2 / 227.5; the t of reference (tables): 2.179 for p 0.05 and 12 degrees of freedom."""
	ref, other = list(range(2003, 2017)), [2017]
	lever = trends.detrend_lever(ref, other)
	assert lever == pytest.approx(7.5 ** 2 / 227.5)
	assert trends.z_threshold(0.05, 14, 1, lever) == pytest.approx(2.179 * math.sqrt(1 + 1 / 14 + lever), abs=1e-3)
	# without the trend, a pixel needs more than with the mean: fewer degrees of freedom and the extrapolation
	assert trends.z_threshold(0.05, 14, 1, lever) > trends.z_threshold(0.05, 14, 1)
	assert trends.z_threshold(0.05, 3, 1, 0.5) is None and trends.z_threshold(None, 14, 1, lever) is None
	assert trends.z_threshold(0.05, 4, 1, 0.0) == pytest.approx(trends.student_t(0.05, 2) * math.sqrt(1.25))
	info = services._z_star({'q': 0.1, 'p_star': 0.001}, {'period': ['2003-01-01', '2016-12-31'],
	                                                      'season': ['05-09', '06-25']}, '2017-01-01', '2017-12-31', True)
	assert info['years'] == [14, 1] and info['z_star'] == pytest.approx(trends.z_threshold(0.001, 14, 1, lever))


def test_it_is_checked_before_earth_engine(monkeypatch):
	monkeypatch.setattr(services, '_comparison', lambda *a, **k: pytest.fail('computed before checking detrend'))
	with pytest.raises(ValueError, match='z true'):
		services.compare_map(REGION, 'NDVI', 'Modis', '2010-01-01', '2019-12-31', '2020-01-01', '2020-12-31',
		                     detrend=True)
	with pytest.raises(ValueError, match='at least 4 years'):
		services.download_comparison(REGION, 'NDVI', 'Modis', '2010-01-01', '2012-12-31', '2020-01-01', '2020-12-31',
		                             z=True, detrend=True)
	assert services._z_check(True, '2010-01-01', '2012-12-31', None)  # 3 years: enough for the mean
	for f in (services.compare_map, services.download_comparison):
		assert inspect.signature(f).parameters['detrend'].default is False


def test_the_command_line_the_mcp_server_the_references_and_the_reports(monkeypatch):
	sent = {}
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')
	monkeypatch.setattr(services, 'download_comparison', lambda region, **kw: sent.update(kw) or (_ for _ in ()).throw(
		ValueError('faked')))
	base = ['compare-map', 'NDVI', '--sensor', 'Modis', '--start', '2003-01-01', '--end', '2016-12-31',
	        '--other-start', '2017-01-01', '--other-end', '2017-12-31', '--region', json.dumps(REGION), '--z']
	with pytest.raises(SystemExit):
		cli.main(base + ['--detrend'])
	assert sent['detrend'] is True and sent['z'] is True
	with pytest.raises(SystemExit):
		cli.main(base)
	assert sent['detrend'] is False
	assert '--detrend' in cli.__doc__
	from monitoreo import mcp_server
	for name in ('compare_map', 'download_comparison'):
		tool = getattr(mcp_server, name)
		assert inspect.signature(getattr(tool, 'fn', tool)).parameters['detrend'].default is False
		assert 'detrend' in assistant.HIDDEN_IN[name]  # the big models of the cloud only
	args = {'region': {'wdpa_id': 71213}, 'variable': 'NDVI', 'sensor': 'Modis', 'start': '2003-01-01',
	        'end': '2016-12-31', 'other_start': '2017-01-01', 'other_end': '2017-12-31', 'z': True}
	cited = lambda tool, **more: {r['id']: r.get('doi') for r in references.cite(tool, dict(args, **more))[  # noqa: E731
		'references']}
	assert cited('compare_map', detrend=True)['draper1998'] == '10.1002/9781118625590'
	assert 'draper1998' in cited('download_comparison', detrend=True) and 'draper1998' not in cited('compare_map')
	assert 'draper1998' not in cited('compare_map', detrend=True, z=False)
	assert report.item_title('compare_map', dict(args, detrend=True)).startswith(
		'Standardized anomaly (z) of NDVI (MODIS): 2017 against 2003-2016 without its trend')


def test_the_r_package_and_the_qgis_plugin_take_it():
	root = os.path.dirname(GEE)
	with open(os.path.join(root, 'r', 'monitoreo', 'R', 'monitoreo.R'), encoding='utf-8') as f:
		r = f.read()
	assert r.count('detrend = isTRUE(detrend)') == 2 and r.count('fdr = NULL, detrend = FALSE) {') == 2
	with open(os.path.join(root, 'qgis', 'monitoreo_qgis', 'helptexts.py'), encoding='utf-8') as f:
		assert "'map_detrend':" in f.read()


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_earth_engine_app_computes_the_same():
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO, ref = {period: ['2003-01-01', '2016-12-31'], season: ['05-09', '06-25']}, errors = [];
var info = mo.zStar({q: 0.1, p_star: 0.001, m: 3184, significant: 73}, ref, ['2017-01-01', '2017-12-31'], true);
[3, 4].forEach(function (y) {
	try { mo.checkZ({period: ['2010-01-01', (2009 + y) + '-12-31']}, true); errors.push(null); }
	catch (e) { errors.push(e.message); }
});
process.stdout.write(JSON.stringify({lever: mo.detrendLever([2003, 2004, 2005, 2006], [2010, 2011]),
	z: mo.zThreshold(0.002, 12, 2, 0.3), plain: mo.zThreshold(0.002, 12, 2), info: info, errors: errors}));
"""
	run = subprocess.run(['node', '-e', script, GEE], capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['lever'] == pytest.approx(trends.detrend_lever([2003, 2004, 2005, 2006], [2010, 2011]), rel=1e-12)
	assert out['z'] == pytest.approx(trends.z_threshold(0.002, 12, 2, 0.3), rel=1e-9)
	assert out['plain'] == pytest.approx(trends.z_threshold(0.002, 12, 2), rel=1e-9)
	assert out['info']['z_star'] == pytest.approx(trends.z_threshold(0.001, 14, 1, trends.detrend_lever(
		list(range(2003, 2017)), [2017])), rel=1e-9)
	assert out['errors'][0].startswith('z needs a reference period of at least 4 years') and out['errors'][1] is None
	with open(os.path.join(GEE, 'ui.js'), encoding='utf-8') as f:
		ui = f.read()
	assert 'mo.zComparisonImage(s, o, geom, state.zDetrend)' in ui and 'if (state.zDetrend) p.detrend = true;' in ui
	with open(os.path.join(GEE, 'monitoreo_app.js'), encoding='utf-8') as f:
		assert 'function detrendedZ(' in f.read()  # the app built (gee/build.py --app-only)


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_picos_de_europa_as_numpy_and_scipy():
	"""The late frost of 2017 in Picos de Europa (MODIS NDVI, spring, 2003-2016): on random pixels, the z, the
	prediction and the p-value of Earth Engine are those of numpy.polyfit and scipy.stats.t on the values of the years
	of the same pixels; and the map with FDR says the |z| that it asks."""
	import ee
	import numpy as np
	from scipy import stats
	services.init()
	season = ['05-09', '06-25']
	spec, regions, img, native, name = services._z_comparison(
		{'wdpa_id': 71213}, 'NDVI', 'Modis', '2003-01-01', '2016-12-31', '2017-01-01', '2017-12-31', 'median', season,
		None, None, {}, detrend=True)
	assert 'without its trend' in name
	geom = regions.geometry()
	years = lambda a, b: trends.yearly_collection(services.make_spec(  # noqa: E731
		'NDVI', 'Modis', a, b, metric='median', temporal='annual', interannual='mean', season=season), geom, native,
		'annual', 0, 'median').toBands()
	both = img.addBands(years('2003-01-01', '2016-12-31')).addBands(
		years('2017-01-01', '2017-12-31').regexpRename('^', 'o'))
	points = ee.FeatureCollection.randomPoints(geom, 12, 7)
	rows = [f['properties'] for f in both.sampleRegions(points, scale=native, geometries=False).getInfo()['features']]
	checked = 0
	for p in rows:
		if 'z' not in p:
			continue
		t = np.array([v for k, v in p.items() if k.endswith('_t') and not k.startswith('o')])
		y = np.array([p[k.replace('_t', '_value')] for k in p if k.endswith('_t') and not k.startswith('o')])
		t_o = np.mean([v for k, v in p.items() if k.startswith('o') and k.endswith('_t')])
		y_o = np.mean([v for k, v in p.items() if k.startswith('o') and k.endswith('_value')])
		n = len(t)
		b, a = np.polyfit(t, y, 1)
		s = math.sqrt(((y - (a + b * t)) ** 2).sum() / (n - 2))
		pred = a + b * t_o
		se = s * math.sqrt(1 + 1 / n + (t_o - t.mean()) ** 2 / ((t - t.mean()) ** 2).sum())
		assert p['reference'] == pytest.approx(pred, abs=1e-5) and p['reference_std'] == pytest.approx(s, rel=1e-4)
		assert p['z'] == pytest.approx((y_o - pred) / s, abs=1e-3)
		assert p['p_value'] == pytest.approx(2 * stats.t.sf(abs(y_o - pred) / se, n - 2), abs=1e-4)
		checked += 1
	assert checked >= 3
	r = services.compare_map({'wdpa_id': 71213}, 'NDVI', 'Modis', '2003-01-01', '2016-12-31', '2017-01-01',
	                         '2017-12-31', metric='median', season=season, z=True, fdr=0.1, detrend=True)
	lever = trends.detrend_lever(list(range(2003, 2017)), [2017])
	assert r['fdr']['years'] == [14, 1] and 'without its trend' in r['name']
	if r['fdr'].get('p_star'):
		assert r['fdr']['z_star'] == pytest.approx(trends.z_threshold(r['fdr']['p_star'], 14, 1, lever))


def test_the_other_period_must_not_overlap_the_reference(monkeypatch):
	"""The p-value of the prediction is that of new years: an other period inside the reference is refused, before
	Earth Engine, in the package and in the app."""
	monkeypatch.setattr(services, '_comparison', lambda *a, **k: pytest.fail('computed before checking detrend'))
	with pytest.raises(ValueError, match='must not overlap the reference'):
		services.compare_map(REGION, 'NDVI', 'Modis', '2003-01-01', '2016-12-31', '2016-01-01', '2017-12-31', z=True,
		                     detrend=True)
	assert services._z_check(True, '2003-01-01', '2016-12-31', None, other=('2010-01-01', '2010-12-31'))  # the mean


def test_the_bands_of_a_detrended_file_say_what_they_are():
	"""The README and the viewer: reference is the prediction of the line, reference_std its residual deviation, and
	the p-value that of a prediction (n - 2 degrees of freedom)."""
	from monitoreo import publish
	bands = services.Z_BANDS
	assert 'Prediction of the line' in publish.band_text('reference', bands, detrend=True)[0]
	assert 'Residual' in publish.band_text('reference_std', bands, detrend=True)[0]
	assert 'n - 2' in publish.band_text('p_value', bands, detrend=True)[0]
	assert 'n - 1' in publish.band_text('p_value', bands)[0] and 'recta' in publish.band_text('z', bands, 'es', True)[0]
