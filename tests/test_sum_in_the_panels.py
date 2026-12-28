"""The metric Sum in the lists of the QGIS plugin and of the Earth Engine app: offered for the evapotranspiration, the
precipitation and the water balance (catalog.SUMMED), whose sum is a total, and for no other variable; without QGIS nor
Earth Engine. In the real QGIS: qgis/test_analyses_offline.py."""
import re
import shutil

import pytest

from monitoreo import catalog
from test_aerosols import _core
from test_parameters_qgis import plugin  # noqa: F401 (a fixture)
from test_rgb_gee import _read

SUMMED = {'ET', 'PRECIP', 'PET', 'AET', 'CWD'}
CALL = {'region': {'effis_id': 55350}, 'start': '2016-01-01', 'end': '2025-12-31', 'metric': 'sum', 'step': 'annual'}


def test_the_variables_with_a_total():
	assert set(catalog.SUMMED) == SUMMED
	assert not catalog.is_summed({'index': 'NDVI'}) and not catalog.is_summed({'index': 'BIO12', 'static': True})
	assert {v['index'] for v in catalog.variables() if catalog.is_summed(v)} == SUMMED


@pytest.mark.parametrize('variable, sensor, taken', [('ET', 'Modis', True), ('PRECIP', 'TerraClimate', True),
                                                     ('CWD', 'TerraClimate', True), ('NDVI', 'Modis', False)])
@pytest.mark.parametrize('analysis, name', [('time_series', 'ts_metric'), ('trend_table', 'trend_metric'),
                                            ('map_layer', 'map_metric'), ('timelapse', 'anim_metric'),
                                            ('anomalies', 'ts_metric')])
def test_the_plugin_takes_the_sum(plugin, analysis, name, variable, sensor, taken):  # noqa: F811
	params = {k: v for k, v in dict(CALL, variable=variable, sensor=sensor).items()
	          if not (k == 'step' and analysis == 'map_layer')}
	_, fields, reports = plugin.dock.panel_fields(analysis, params)
	assert (name in fields and fields[name]['value'] == 'sum') is taken
	assert any(r['name'] == 'metric' for r in reports) is not taken


def test_the_right_axis_of_the_plugin(plugin):  # noqa: F811
	ok = plugin.dock.right_axis_ok
	et = {'variable': 'ET', 'sensor': 'Modis'}
	assert ok({'variable': 'PRECIP', 'sensor': 'TerraClimate'}, 'sum', et)
	assert not ok({'variable': 'NDVI', 'sensor': 'Modis'}, 'sum', et) and ok({'variable': 'NDVI', 'sensor': 'Modis'}, 'mean', et)


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_the_app_offers_the_same():
	entries = [{'index': v['index']} for v in catalog.variables()]
	assert _core('input.map(function (e) { return mo.isSummed(e); })', entries) == [catalog.is_summed(e) for e in entries]
	assert _core('mo.isSummed({index: "ET", custom: true})', {}) is False
	ui = _read('ui.js')
	uses = [m for m in re.findall(r"^.*\bMETRICS\b.*$", ui, re.M) if "interannual" not in m]
	# every list of the metrics of the images comes from metricsOf(e)
	assert all('var METRICS' in m or 'METRICS.concat' in m for m in uses), uses


APP = r"""
var base = {region: {bbox: [-5.3, 36.4, -5.0, 36.6]}, variable: 'ET', sensor: 'Modis', start: '2016-01-01',
	end: '2025-12-31', step: 'monthly', metric: 'sum', doy: true, interannual: 'median'};
function run(other, sensor) {
	return apply({analysis: 'time_series', parameters: Object.assign({}, base, {other_variable: other, other_sensor: sensor})});
}
out.ndvi = run('NDVI', 'Modis').report;
out.rain = run('PRECIP', 'TerraClimate').report;
out.right = find(controls, 'Select', function (w) {  // the list of the right axis: that of None
	return (w.opts.items || []).some(function (i) { return i.value === 'none' && i.label === input.none; });
}).map(function (w) { return w.opts.items.map(function (i) { return i.label; }); })[0];
"""


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_the_right_axis_of_the_app():
	"""As in the plugin (right_axis_ok): with the sum, only another variable with a total."""
	from test_themes import _ui_texts
	from test_parameters_gee import _app, _not_applied
	out = _app(APP, none=_ui_texts(_read('ui.js'), 'en')['noOther'])
	assert 'Sum' in _not_applied(out['ndvi'])['other_variable'], out['ndvi']
	assert not _not_applied(out['rain']), out['rain']
	assert any('PRECIP' in x for x in out['right']) and not any('NDVI' in x for x in out['right'])


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_the_series_of_a_pixel_marks_the_incomplete_steps():
	ui = _read('ui.js')
	body = ui[ui.index('function pixelSeries('):]
	body = body[:body.index('\n\t}\n')]
	assert 'markedRows(ls.spec, rows, ls.steps, ls.left, false)' in body and 'hollowNote(rows' in body
	assert 'left: left' in ui[ui.index('lastSeries = doy || ring'):][:600]
