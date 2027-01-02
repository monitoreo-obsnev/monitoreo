"""The parameters of an analysis (monitoreo.parameters, issue #85) in the QGIS plugin, without QGIS and without Earth
Engine: the parameters that the button Parameters of each analysis of the panel copies or saves are the arguments that
its button gives to monitoreo.services (one function builds them for both), the panel takes back what it saves, the
mapping of some parameters to the fields of the panel reports what it cannot apply (with the reason), the window of a
result shows and saves the parameters of its analysis, and the help explains them. The module dock is imported with
QGIS and Qt replaced by empty classes (as tests/test_rgb_qgis.py), its panel made of small fakes of its widgets, and
the services are faked; qgis/test_parameters_offline.py applies them to the real panel with the Python of QGIS."""

import ast
import inspect
import json
import os
import sys
import types

import pytest

from monitoreo import parameters, sensors, services

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, 'qgis', 'monitoreo_qgis')
QT = ('qgis', 'qgis.core', 'qgis.gui', 'qgis.PyQt', 'qgis.PyQt.QtCore', 'qgis.PyQt.QtGui', 'qgis.PyQt.QtWidgets')
REGION = {'bbox': [-3.62, 36.86, -3.5, 36.93]}
LINE = [[-3.6, 37.15], [-3.45, 37.1]]
OUTPUTS = ('csv', 'path', 'folder', 'chart')
# the button of each analysis of the panel (dock.PANEL) and the method it runs
RUNS = {'series': 'run_series', 'trend_table': 'run_trend_table', 'trend_map': 'run_trend_map', 'map': 'run_map',
        'areas': 'run_areas', 'zones': 'run_zones', 'transect': 'run_transect', 'animation': 'run_timelapse',
        'export_map': 'run_export_image', 'export_series': 'run_export_series', 'burn': 'run_burn',
        'images': 'run_images', 'anomalies': 'run_anomalies', 'recovery': 'run_recovery',
        'changes': 'run_changes'}


def _read(name):
	with open(os.path.join(PLUGIN, name), encoding='utf-8') as f:
		return f.read()


class _Qt(types.ModuleType):
	"""A module of QGIS or Qt whose names are empty classes: enough to import the plugin without QGIS."""

	def __getattr__(self, name):
		if name.startswith('__'):
			raise AttributeError(name)
		cls = type(name, (), {})
		setattr(self, name, cls)
		return cls


def _forget_plugin():
	return {m: sys.modules.pop(m) for m in [m for m in sys.modules if m.startswith('monitoreo_qgis')]}


@pytest.fixture
def plugin(monkeypatch):
	"""The modules dock, results and helptexts of the plugin, imported with QGIS and Qt replaced by empty classes."""
	for name in QT:
		monkeypatch.setitem(sys.modules, name, _Qt(name))
	monkeypatch.syspath_prepend(os.path.join(ROOT, 'qgis'))
	before = _forget_plugin()
	import monitoreo_qgis.dock as dock
	import monitoreo_qgis.helptexts as helptexts
	import monitoreo_qgis.results as results
	yield types.SimpleNamespace(dock=dock, results=results, helptexts=helptexts)
	_forget_plugin()
	sys.modules.update(before)


@pytest.fixture
def fake(monkeypatch):
	"""The services that the buttons of the panel call, faked (with the signatures of the real ones, which
	monitoreo.parameters reads): the calls they get, (service, arguments)."""
	calls = []

	def tool(name, first='region'):
		def call(*args, **kw):
			if args:
				kw = dict(kw, **{first: args[0]})
			calls.append((name, kw))
			return {'file': kw.get('path'), 'resolution': 30.0, 'native_resolution': 10.0, 'rows': [],
			        'operation': 'op', 'name': name}
		call.__signature__ = inspect.signature(getattr(services, name))
		monkeypatch.setattr(services, name, call)

	for name in ('time_series', 'compare_series', 'trend_table', 'download_trend', 'trend_map', 'download_image',
	             'map_layer', 'download_rgb', 'rgb_map', 'download_comparison', 'compare_map', 'area_by_class',
	             'region_stats', 'timelapse', 'export_image', 'time_series_to_drive', 'burn_severity', 'image_count',
	             'anomalies', 'recovery_metrics', 'breaks_map'):
		tool(name)
	tool('transect', 'line')
	# the pixels of the maps fit (issue #86), without Earth Engine; not a call of an analysis
	monkeypatch.setattr(services, 'check_pixels', lambda region, max_pixels, *args, **kw: {'pixels': 1})
	return calls


class _Combo:
	"""A QComboBox of (label, value), with its text when it is editable and empty."""

	def __init__(self, items, value=None, text=''):
		self.items, self.index, self.enabled, self.tip, self.text = list(items), 0, True, '', text
		if value is not None:
			self.index = [v for _, v in self.items].index(value)

	def currentData(self):
		return self.items[self.index][1] if self.items else None

	def currentText(self):
		return self.items[self.index][0] if self.items else self.text

	def currentIndex(self):
		return self.index

	def setCurrentIndex(self, i):
		self.index = i

	def count(self):
		return len(self.items)

	def findData(self, value):
		return next((i for i, (_, v) in enumerate(self.items) if v == value), -1)

	def itemData(self, i):
		return self.items[i][1]

	def isEnabled(self):
		return self.enabled

	def toolTip(self):
		return self.tip


class _Check:
	def __init__(self, on=False):
		self.on, self.enabled = on, True

	def isChecked(self):
		return self.on

	def setChecked(self, on):
		self.on = on

	def isEnabled(self):
		return self.enabled

	def setEnabled(self, on):
		self.enabled = on

	def setToolTip(self, tip):
		self.tip = tip


class _Date:
	"""A QDateEdit with the day DAY (its date() is itself, and toString the day)."""

	def __init__(self, day):
		self.day = day

	def date(self):
		return self

	def toString(self, fmt):
		return self.day


class _Checkable(_Combo):
	"""A QgsCheckableComboBox of (label, value): the values checked."""

	def __init__(self, items):
		super().__init__(items)
		self.checked = set()

	def setItemCheckState(self, i, state):
		(self.checked.add if state == 'checked' else self.checked.discard)(self.items[i][1])

	def itemCheckState(self, i):
		return 'checked' if self.items[i][1] in self.checked else 'unchecked'


class _Layer:
	"""A QgsMapLayerComboBox: the layer chosen (None: none)."""

	def __init__(self, layer=None):
		self.layer = layer

	def currentLayer(self):
		return self.layer

	def setLayer(self, layer):
		self.layer = layer


class _Text:
	def __init__(self, text=''):
		self.value, self.enabled = text, True

	def text(self):
		return self.value

	def setText(self, text):
		self.value = text

	def isEnabled(self):
		return self.enabled


class _Spin:
	def __init__(self, value=0.0):
		self.number = value

	def value(self):
		return self.number

	def setValue(self, value):
		self.number = value

	def setEnabled(self, on):
		self.enabled = on

	def minimum(self):
		return 1


class _Colours:
	"""The Colour range of a group of the panel (dock.ColourRange) on fakes of its fields: its percentiles (by default
	1 and 99), minimum and maximum, with the methods of the plugin."""

	def __init__(self, dock):
		self.low, self.high, self.vmin, self.vmax = _Spin(1.0), _Spin(99.0), _Text(''), _Text('')
		for name in ('percentiles', 'given', 'args', 'put'):
			setattr(self, name, getattr(dock.ColourRange, name).__get__(self))


def _row(variable, sensor):
	return next(v for v in services.list_variables(lang='en') if v['variable'] == variable and v['sensor'] == sensor)


def _panel(plugin, monkeypatch, tmp_path):
	"""The panel (dock.MonitorEODock, without building it) with fakes of its widgets: the NDVI of Sentinel-2 from
	2021 to 2023 over REGION, every pixel filter, the options of each group at their defaults; the tasks run at once,
	without their done (which opens windows)."""
	d = plugin.dock
	monkeypatch.setattr(d.tempfile, 'mkdtemp', lambda prefix='': str(tmp_path))
	p = d.MonitorEODock.__new__(d.MonitorEODock)
	p.variable = _Combo([('NDVI · Sentinel-2', _row('NDVI', 'Sentinel-2'))])
	p.region = lambda: REGION
	p.line_points = lambda: LINE
	p.where, p.landcover_box = [], _Check(False)
	p.start, p.end = _Date('2021-01-01'), _Date('2023-12-31')
	p.season_on, p.season_start, p.season_end = _Check(False), _Text('06-01'), _Text('09-30')
	p.filters = {k: _Check(True) for k in sensors.FILTERS}
	p.water_mode = _Combo(d.WATER_MODES)  # the water of the water filter: as each analysis
	p.cloud_score, p.set_filters, p.chosen_filters = _Check(True), set(), None
	p.topographic = _Check(False)  # the topographic correction: off by default
	p.snow_ndsi = _Check(False)  # the snow by its NDSI: off by default
	# Landsat 5 and 7 as 8 and 9: on by default (sensors.OPTIONS); Landsat 7 after 2003: off
	p.harmonize, p.landsat7, p.landsat7_gap, p.landsat7_fill = _Check(True), _Check(False), _Check(False), _Check(False)
	# the view zenith angle of the daily NDWI and LSWI of MODIS: checked, 40 degrees, greyed out for the others
	p.view_zenith, p.view_zenith_degrees = _Check(True), _Spin(float(sensors.VIEW_ZENITH_DEFAULT))
	p.view_zenith.enabled = False
	p.min_coverage, p.common_pixels = _Combo(d.MIN_COVERAGE), _Check(False)  # as each analysis, not on common pixels
	p.tide = _Check(False)
	# the control ring of the series and the recovery: off, 150 m off the region, 1500 m wide
	p.ring_on, p.ring_gap, p.ring_width = _Check(False), _Spin(150.0), _Spin(1500.0)
	p.ring_exclude = _Text('')  # and nothing left out of it
	# the anomalies: the whole period as the reference, |z| ≥ 1.5; the recovery after a fire of 2022
	p.anomaly_start, p.anomaly_end, p.anomaly_threshold = _Text(''), _Text(''), _Spin(1.5)
	p.recovery_event, p.recovery_step = _Text('2022-07-15'), _Combo(d.RECOVERY_STEPS, 'monthly')
	p.recovery_years, p.recovery_equilibrium = _Spin(1), _Spin(0.05)
	p.recovery_direction = _Combo(d.RECOVERY_DIRECTIONS, None)  # that of the first year after the event
	p.recovery_affected, p.recovery_control = _Text(''), _Text('')  # a control of its own: none
	# the change map: the greatest decrease of the period, without filters, LandTrendr at its defaults
	p.change_metric, p.change_direction = _Combo(d.METRICS, 'median'), _Combo(d.CHANGE_DIRECTIONS, 'decrease')
	p.change_sort, p.change_min, p.change_duration = _Combo(d.CHANGE_SORTS, 'greatest'), _Text(''), _Spin(0)
	p.change_first, p.change_last = _Text(''), _Text('')
	p.change_segments, p.change_recovery, p.change_pval = _Spin(6), _Spin(0.25), _Spin(0.05)
	p.compare_on, p.other_start, p.other_end = _Check(False), _Date('2024-01-01'), _Date('2024-12-31')
	p.step, p.ts_metric, p.stat = _Combo(d.STEPS, 'monthly'), _Combo(d.METRICS, 'mean'), _Combo(d.STATS, 'mean')
	p.doy, p.doy_interannual = _Check(False), _Combo(d.DOY_INTERANNUAL)
	p.doy_other = _Combo([('None', None), ('NDSI (Sentinel-2)', {'variable': 'NDSI', 'sensor': 'Sentinel-2'})])
	p.trend_step, p.trend_part = _Combo(d.TREND_STEPS, 'annual'), _Combo([('the year', 0)])
	p.trend_metric, p.trend_alpha = _Combo(d.METRICS, 'mean'), _Check(True)
	p.trend_test = _Combo(d.TREND_TESTS, 'mk')
	p.trend_fdr, p.trend_fdr_q = _Check(False), _Spin(0.1)  # the false discovery rate: off by default
	p.trend_deseasonalize = _Check(False)  # each year from its months (the annual step): off
	p.trend_min_years = _Spin(1)  # the years with data of each pixel: the default of the service
	p.map_metric, p.temporal = _Combo(d.METRICS, 'median'), _Combo(d.TEMPORAL, 'period')
	p.interannual, p.map_kind = _Combo(d.METRICS, 'mean'), _Combo(d.MAP_KINDS, 'index')
	p.map_z = _Check(False)  # the difference of two periods in standardized anomalies: off
	p.map_detrend = _Check(False)  # against the line of the reference years: off
	p.map_fdr, p.map_fdr_q = _Check(False), _Spin(0.1)  # only its significant pixels: off
	p.trend_colours, p.map_colours, p.anim_colours = _Colours(d), _Colours(d), _Colours(d)
	p.map_same, p.anim_same = _Check(False), _Check(False)
	p.area_kind, p.area_breaks = _Combo(d.AREA_KINDS, 'landcover'), _Text('0.2, 0.4')
	p.area_step = _Combo(d.AREA_STEPS)
	p.area_map, p.area_change = _Combo([('CORINE Land Cover · 100 m · Europe', 'CORINE')]), _Check(False)
	p.area_year, p.area_other_year = _Combo([('2018', 2018), ('2012', 2012)]), _Combo([('2018', 2018)])
	p.zones_on = _Check(True)  # by bands (unchecked: the whole region)
	p.trend_zones = _Check(False)  # the trend table by those bands
	p.zone_variable, p.zone_breaks = _Combo([('ELEVATION · Copernicus', _row('ELEVATION', 'Copernicus'))]), \
		_Text('1500, 2000')
	p.anim_step, p.anim_metric, p.anim_fps = _Combo(d.ANIMATION_STEPS, 'annual'), _Combo(d.METRICS, 'median'), \
		_Spin(2.0)
	p.resolution, p.folder = _Spin(0.0), _Text('MonitorEO')
	p.fire_index, p.fire_sensor = _Combo(d.FIRE_INDICES, 'dNBR'), _Combo(d.FIRE_SENSORS + d.FIRE_MODIS, 'Sentinel-2')
	p.fire_dates = {k: _Date(v) for k, v in d.FIRE_DATES.items()}
	p.fire_metric = _Combo(d.FIRE_METRICS, 'median')  # the metric of the images of each period, and their season
	p.fire_season_on, p.fire_season_start, p.fire_season_end = _Check(False), _Text('06-01'), _Text('09-30')
	p.fire_perimeter, p.fire_burned_min, p.fire_min_ha = _Check(True), _Text('0,27'), _Spin(2.0)
	p.fire_keep, p.fire_seed, p.fire_offset = _Combo(d.FIRE_KEEP, 'all'), _Text(''), _Layer(None)
	p.messages, p.tasks = [], []
	p.message = lambda text, lvl='Info', duration=6: p.messages.append((lvl, text))
	p.run_task = lambda description, work, done: p.tasks.append(work())
	return p


def _given(args):
	"""ARGS without its outputs (its files) and those left empty (None: the defaults of the services)."""
	return {k: v for k, v in args.items() if k not in OUTPUTS and v is not None}


def _same_as_run(plugin, panel, fake, key):
	"""The parameters of the analysis KEY of PANEL: those of its builder, checked to be what its button sends to
	monitoreo.services, and those the panel takes back without reports."""
	analysis, args = panel.call_of(key, **({'folder': plugin.dock.tempfile.mkdtemp()} if key == 'burn' else {}))
	fake.clear()
	getattr(panel, RUNS[key])()
	assert panel.messages == [], panel.messages
	sent = (fake[-1][0], _given(fake[-1][1]))
	assert sent == (analysis, _given(args)), (key, sent, (analysis, args))
	assert parameters.make(*sent) == parameters.make(analysis, args)
	saved = parameters.make(analysis, args)
	checked = parameters.check(saved)
	assert checked['not_applied'] == [], (key, checked['not_applied'])
	group, fields, reports = plugin.dock.panel_fields(analysis, checked['parameters'])
	assert group == key and reports == [], (key, reports)
	return analysis, args, fields


def test_every_analysis_has_its_group_its_builder_and_its_button(plugin):
	dock = plugin.dock
	assert set(dock.GROUPS) == set(parameters.ANALYSES) - set(parameters.NOT_IN_PANELS)
	assert set(dock.GROUPS.values()) == set(dock.PANEL) == set(RUNS)
	source = _read('dock.py')
	tree = ast.parse(source)
	methods = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
	for key, (builder, what, button) in dock.PANEL.items():
		assert builder in methods, builder
		run = ast.get_source_segment(source, methods[RUNS[key]])
		assert f"self.call_of('{key}'" in run, f'{RUNS[key]} does not build its arguments with {builder}'
		assert f"QPushButton(tr('{button}'))" in source, button
	for name in dock.FIELDS:  # each field of the parameters has its list or its function to set it
		assert name in dock.COMBOS or f'put_{name}' in methods, name
	assert "self.with_parameters(b, 'series')" in source and "self.parameters_button('export_map', 'export_series')" \
		in source and 'row.addWidget(self.apply_button())' in source


def test_the_time_series_and_its_comparison(plugin, monkeypatch, tmp_path, fake):
	panel = _panel(plugin, monkeypatch, tmp_path)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'series')
	assert analysis == 'time_series' and args['region'] == REGION and args['doy'] is False
	assert {k: args[k] for k in ('variable', 'sensor', 'start', 'end', 'step', 'metric', 'stat')} == \
		{'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2021-01-01', 'end': '2023-12-31', 'step': 'monthly',
		 'metric': 'mean', 'stat': 'mean'}
	assert fields['region']['value'] == ('extent', REGION['bbox']) and fields['compare']['value'] is None
	assert fields['season']['value'] is None and fields['where']['value'] == {'conditions': [], 'landcover': None}
	assert fields['quality']['value']['filters'] == dict({f: True for f in sensors.FILTERS}, water_mode=True, cloud_score=True, topographic=False, snow_ndsi=False, harmonize=None, landsat7=False)
	assert (fields['step']['value'], fields['ts_metric']['value'], fields['doy_other']['value']) == \
		('monthly', 'mean', None)
	assert fields['variable']['value']['collection'] == 'COPERNICUS/S2_SR_HARMONIZED'
	saved = parameters.make(analysis, args)
	assert saved['analysis'] == 'time_series' and 'csv' not in saved['parameters']

	# the seasonal profile with a variable on the right axis: each axis with the filters chosen, as 'auto'
	panel.doy.setChecked(True)
	panel.doy_interannual.setCurrentIndex(2)  # the median
	panel.doy_other.setCurrentIndex(1)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'series')
	assert (args['doy'], args['interannual'], args['other_variable'], args['other_sensor']) == \
		(True, 'median', 'NDSI', 'Sentinel-2')
	assert args['quality']['snow'] == 'auto' and fields['quality']['value']['filters']['snow'] == 'auto'
	assert fields['doy_other']['value'] == {'variable': 'NDSI', 'sensor': 'Sentinel-2'}
	panel.doy_other.setCurrentIndex(0)
	panel.doy.setChecked(False)

	# Compare with: the comparison of the periods, refused with the daily step (no service called)
	panel.compare_on.setChecked(True)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'series')
	assert analysis == 'compare_series' and (args['other_start'], args['other_end']) == ('2024-01-01', '2024-12-31')
	assert fields['compare']['value'] == ('2024-01-01', '2024-12-31')
	panel.step.setCurrentIndex(3)  # daily
	fake.clear()
	panel.run_series()
	assert fake == [] and panel.messages[-1] == ('Warning', 'To compare periods, choose the step Monthly, 16 days or '
	                                                        'Annual')
	assert panel.call_of('series') is None


def test_the_count_of_images_and_observations(plugin, monkeypatch, tmp_path, fake):
	"""Count images and observations (in Time series): services.image_count with the variable, its filters, the region
	and the step of the series, and its parameters applied back to the same group."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	panel.step.setCurrentIndex(panel.step.findData('annual'))
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'images')
	assert analysis == 'image_count' and args['step'] == 'annual' and args['region'] == REGION
	assert {k: args[k] for k in ('variable', 'sensor', 'start', 'end')} == \
		{'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2021-01-01', 'end': '2023-12-31'}
	assert 'metric' not in args and 'stat' not in args and fields['step']['value'] == 'annual'
	group, fields, reports = plugin.dock.panel_fields('image_count', {'variable': 'NDVI', 'sensor': 'Landsat',
	                                                                  'region': REGION, 'step': 'weekly'})
	assert group == 'images' and [r['name'] for r in reports] == ['step']


def test_the_trends_the_map_and_the_exports(plugin, monkeypatch, tmp_path, fake):
	panel = _panel(plugin, monkeypatch, tmp_path)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'trend_table')
	assert analysis == 'trend_table' and (args['step'], args['metric'], args['stat']) == ('annual', 'mean', 'mean')
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'trend_map')
	assert analysis == 'download_trend' and args['alpha'] == plugin.dock.ALPHA and args['part'] is None
	assert 'max_pixels' not in args and fields['trend_alpha']['value'] is True  # always the pixels of the data (#86)
	assert 'part' not in parameters.make(analysis, args)['parameters']  # annual: no part, as the area by class
	assert 'zones' not in args and fields['trend_deseasonalize']['value'] in (False, None)
	panel.trend_zones.setChecked(True)  # by the bands of Gradients
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'trend_table')
	assert args['zones'] == {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [1500.0, 2000.0]}
	assert fields['trend_zones']['value'] == args['zones']
	panel.trend_zones.setChecked(False)
	panel.trend_step.setCurrentIndex(1)  # months: that chosen
	panel.trend_part = _Combo([('July', 7)])
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'trend_map')
	assert (args['step'], args['part']) == ('monthly', 7) and fields['trend_part']['value'] == 7
	panel.trend_step.setCurrentIndex(0)
	panel.trend_part = _Combo([('the year', 0)])
	# the false discovery rate of Benjamini-Hochberg instead of p < 0.05: its q goes to the services and comes back
	panel.trend_alpha.setChecked(False)
	panel.trend_fdr.setChecked(True)
	panel.trend_fdr_q.setValue(0.2)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'trend_map')
	assert (args['alpha'], args['fdr']) == (None, 0.2) and fields['trend_fdr']['value'] == 0.2
	assert fields['trend_alpha']['value'] is False and parameters.make(analysis, args)['parameters']['fdr'] == 0.2
	_, fields, reports = plugin.dock.panel_fields('download_trend', dict(_given(args), fdr=2))
	assert [r['name'] for r in reports] == ['fdr'] and 'trend_fdr' not in fields or not fields['trend_fdr']['given']
	_, fields, reports = plugin.dock.panel_fields('download_trend', dict(_given(args), fdr=0.12345))
	assert [r['name'] for r in reports] == ['fdr']  # the box of q has 4 decimals: not silently rounded
	panel.trend_fdr.setChecked(False)
	panel.trend_alpha.setChecked(True)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'map')
	assert analysis == 'download_image' and (args['metric'], args['temporal'], args['interannual']) == \
		('median', 'period', 'mean')
	assert fields['map_kind']['value'] == 'index'
	panel.map_kind.setCurrentIndex(1)  # the true colour alone
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'map')
	assert analysis == 'download_rgb' and fields['map_kind']['value'] == 'rgb'
	panel.map_kind.setCurrentIndex(2)  # both: the parameters of the map (its true colour has the same)
	assert panel.call_of('map')[0] == 'download_image'
	panel.compare_on.setChecked(True)  # the difference of the periods
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'map')
	assert analysis == 'download_comparison' and args['other_start'] == '2024-01-01'
	panel.compare_on.setChecked(False)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'export_map')
	assert analysis == 'export_image' and args['resolution'] is None and 'folder' not in args
	assert fake[-1][1]['folder'] == 'MonitorEO'
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'export_series')
	assert analysis == 'time_series_to_drive' and args['step'] == 'monthly'


def test_the_ring_of_the_panel_is_taken_back_without_warnings(plugin, monkeypatch, tmp_path):
	"""Its default ring, matched by strata, was «Not applied: ring.match ([])»; what the panel cannot compute is said."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	for ring in (True, {'gap': 200, 'width': 1000}, {'strata': {'elevation_step': 100, 'aspect_classes': 8}}):
		assert plugin.dock.MonitorEODock.put_ring(panel, ring, {}, 'ring') == [] and panel.ring_on.isChecked()
	for ring, key in (({'match': ['SLOPE']}, 'match'), ({'strata': False}, 'strata'),
	                  ({'strata': {'elevation_step': 50}}, 'strata'), ({'within': {'wdpa_id': 1}}, 'within')):
		out = plugin.dock.MonitorEODock.put_ring(panel, ring, {}, 'ring')
		assert any(f'ring.{key}' in str(x) for x in out), (ring, out)


def test_the_other_fires_left_out_of_the_ring_of_the_panel(plugin, monkeypatch, tmp_path, fake):
	"""The field Leave out of the ring: effis, the IDs of burnt areas or a region, sent and taken back; not «Not applied»."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	panel.ring_on.setChecked(True)
	for text, exclude in (('effis', 'effis'), ('203085', {'effis_id': [203085]}), ('203085, 50364;7', {
			'effis_id': [203085, 50364, 7]}), ('{"file": "/x/f.gpkg"}', {'file': '/x/f.gpkg'})):
		panel.ring_exclude.setText(text)
		assert panel.ring_args()['ring']['exclude'] == exclude
		panel.ring_exclude.setText('')
		assert plugin.dock.MonitorEODock.put_ring(panel, {'exclude': exclude}, {}, 'ring') == []
		assert panel.ring_args()['ring']['exclude'] == exclude
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'series')
	assert args['ring']['exclude'] == {'file': '/x/f.gpkg'}
	assert plugin.dock.MonitorEODock.put_ring(panel, True, {}, 'ring') == [] and panel.ring_exclude.text() == ''
	assert plugin.dock.exclude_text({'effis_id': 7}) == '7'
	for text in ('sierra', '[1]', '20 km'):
		panel.ring_exclude.setText(text)
		with pytest.raises(ValueError, match='Leave out of the ring'):
			panel.ring_args()


def test_the_ring_the_anomalies_the_recovery_and_the_rest_of_the_app(plugin, monkeypatch, tmp_path, fake):
	"""What the Earth Engine app has too: the control ring of the series, the standardized anomalies, the recovery after
	a disturbance (with its ring as the control), the trends of the years from their months, the difference of two
	periods in standardized anomalies and the statistics of the whole region; each with its parameters applied back."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	d = plugin.dock
	panel.ring_on.setChecked(True)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'series')
	assert args['ring'] == {'gap': 150.0, 'width': 1500.0} and fields['ring']['value'] == args['ring']
	panel.doy.setChecked(True)  # the ring: not with a line per year nor the comparison of periods
	assert panel.call_of('series') is None and 'day of the year' in panel.messages.pop()[1]
	panel.doy.setChecked(False)
	panel.compare_on.setChecked(True)
	assert panel.call_of('series') is None and 'comparison of two periods' in panel.messages.pop()[1]
	panel.compare_on.setChecked(False)

	analysis, args, fields = _same_as_run(plugin, panel, fake, 'recovery')
	assert analysis == 'recovery_metrics' and fake[-1][0] == 'recovery_metrics'
	assert (args['event'], args['step'], args['reference_years'], args['equilibrium'], args['ring']) == \
		('2022-07-15', 'monthly', 1, 0.05, {'gap': 150.0, 'width': 1500.0})
	assert fields['recovery_event']['value'] == '2022-07-15' and fields['recovery_step']['value'] == 'monthly'
	assert 'direction' not in args and fields['recovery_direction']['value'] is None  # that of the first year
	panel.recovery_direction.index = 1  # a decrease given (a fire, a frost): sent, saved and taken back
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'recovery')
	assert args['direction'] == 'decrease' and fields['recovery_direction']['value'] == 'decrease'
	panel.recovery_direction.index = 0
	panel.recovery_event.setText('2021-03-01')  # no year of reference before it: refused before Earth Engine
	assert panel.call_of('recovery') is None and panel.messages.pop()[0] == 'Warning'
	panel.recovery_event.setText('2022-07-15')
	panel.ring_on.setChecked(False)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'recovery')
	assert 'ring' not in args and fields['ring']['value'] is None
	# a control of its own (e2e P5): two features of the layer of the region, by their names; pairs, not
	_, fields, reports = d.panel_fields('recovery_metrics', {'region': REGION, 'variable': 'NBR', 'sensor': 'Landsat',
	                                                         'event': '2022-07-15', 'affected': 'a', 'control': 'b',
	                                                         'pairs': [['a', 'b']]})
	assert [r['name'] for r in reports] == ['pairs'] and 'Affected and Control' in reports[0]['reason']
	assert (fields['recovery_affected']['value'], fields['recovery_control']['value']) == ('a', 'b')
	panel.recovery_affected.setText('a')  # only one: refused; over a box (not a layer): refused
	assert panel.call_of('recovery') is None and 'both names' in panel.messages.pop()[1]
	panel.recovery_control.setText('b')
	assert panel.call_of('recovery') is None and 'choose Region → Layer' in panel.messages.pop()[1]
	two = {'geojson': {'type': 'FeatureCollection', 'features': [
		{'type': 'Feature', 'properties': {'name': n}, 'geometry': None} for n in ('a', 'b')]}}
	panel.name_field = types.SimpleNamespace(currentField=lambda: '')  # the features by their ids: refused
	with pytest.raises(ValueError, match='choose that field'):
		panel.control_args(two)
	panel.name_field = types.SimpleNamespace(currentField=lambda: 'zona')
	assert panel.control_args(two) == {'affected': 'a', 'control': 'b'}
	panel.recovery_control.setText('c')
	with pytest.raises(ValueError, match='c is not a feature of the region'):
		panel.control_args(two)
	panel.ring_on.setChecked(True)
	with pytest.raises(ValueError, match='not both'):
		panel.control_args(two)
	panel.ring_on.setChecked(False)
	panel.recovery_affected.setText('')
	panel.recovery_control.setText('')
	for name in ('compare_series', 'time_series_to_drive'):  # no ring: unchecked (the anomalies leave it as it is)
		params = {'region': REGION, 'variable': 'NDVI', 'sensor': 'Landsat'}
		if name == 'compare_series':
			params.update(other_start='2023-01-01', other_end='2023-12-31')
		assert d.panel_fields(name, params)[1]['ring'] == {'value': None, 'given': False, 'name': 'ring'}, name
	map_fields = d.panel_fields('map_layer', {'region': REGION, 'variable': 'NDVI', 'sensor': 'Landsat'})[1]
	assert map_fields['map_z']['value'] is False  # the map of a period: not in standardized anomalies

	analysis, args, fields = _same_as_run(plugin, panel, fake, 'anomalies')
	assert analysis == 'anomalies' and (args['reference'], args['threshold'], args['step']) == (None, 1.5, 'monthly')
	panel.anomaly_start.setText('2021-01-01')
	panel.anomaly_end.setText('2023-06-30')  # 3 years, as min_years
	panel.anomaly_threshold.setValue(2.0)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'anomalies')
	assert args['reference'] == ['2021-01-01', '2023-06-30'] and args['threshold'] == 2.0
	assert fields['anomaly_reference']['value'] == args['reference'] and fields['anomaly_threshold']['value'] == 2.0
	panel.anomaly_end.setText('')  # one day of the reference only
	assert panel.call_of('anomalies') is None and 'both days' in panel.messages.pop()[1]
	panel.anomaly_start.setText('')
	_, fields, reports = d.panel_fields('anomalies', {'region': REGION, 'variable': 'NDVI', 'sensor': 'Landsat',
	                                                  'min_years': 5})
	assert [r['name'] for r in reports] == ['min_years']

	panel.trend_deseasonalize.setChecked(True)  # the annual step: each year from its months
	for key in ('trend_table', 'trend_map'):
		analysis, args, fields = _same_as_run(plugin, panel, fake, key)
		assert args['deseasonalize'] is True and fields['trend_deseasonalize']['value'] is True, key
	panel.trend_step.setCurrentIndex(1)  # months: not taken
	assert 'deseasonalize' not in panel.call_of('trend_table')[1]
	panel.trend_step.setCurrentIndex(0)

	panel.compare_on.setChecked(True)
	panel.map_z.setChecked(True)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'map')
	assert analysis == 'download_comparison' and args['z'] is True and fields['map_z']['value'] is True
	assert 'fdr' not in args and not fields.get('map_fdr', {}).get('value')
	panel.map_fdr.setChecked(True)  # only the pixels significant at a false discovery rate (Benjamini-Hochberg)
	panel.map_fdr_q.setValue(0.05)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'map')
	assert args['z'] is True and args['fdr'] == 0.05 and fields['map_fdr']['value'] == 0.05
	_, _, reports = d.panel_fields('compare_map', {'region': REGION, 'variable': 'NDVI', 'sensor': 'Landsat',
	                                               'other_start': '2024-01-01', 'other_end': '2024-12-31', 'fdr': 0.1})
	assert [r['name'] for r in reports] == ['fdr']  # without z: no p-values
	panel.map_fdr.setChecked(False)
	panel.map_detrend.setChecked(True)  # against the line of the reference years
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'map')
	assert args['z'] is True and args['detrend'] is True and fields['map_detrend']['value'] is True
	_, _, reports = d.panel_fields('compare_map', {'region': REGION, 'variable': 'NDVI', 'sensor': 'Landsat',
	                                               'other_start': '2024-01-01', 'other_end': '2024-12-31',
	                                               'detrend': True})
	assert [r['name'] for r in reports] == ['detrend']  # without z: no line of the years
	panel.map_detrend.setChecked(False)
	assert 'detrend' not in panel.call_of('map')[1]
	panel.compare_on.setChecked(False)
	assert 'z' not in panel.call_of('map')[1]

	panel.zones_on.setChecked(False)  # the statistics of the whole region
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'zones')
	assert analysis == 'region_stats' and 'zones' not in args and args['stats'] == d.REGION_STATS
	assert fields['zones']['value'] is None


def test_the_areas_the_gradients_and_the_animation(plugin, monkeypatch, tmp_path, fake):
	panel = _panel(plugin, monkeypatch, tmp_path)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'areas')
	assert args == {'region': REGION, 'landcover': 'CORINE', 'year': 2018}
	assert fields['area_kind']['value'] == 'landcover' and fields['where']['value']['conditions'] == []
	panel.area_change.setChecked(True)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'areas')
	assert args['other_year'] == 2018 and fields['area_map']['value']['other_year'] == 2018
	panel.landcover_box.setChecked(True)  # refused, as services
	assert panel.call_of('areas') is None and 'uncheck them' in panel.messages.pop()[1]
	panel.landcover_box.setChecked(False)
	panel.area_kind.setCurrentIndex(1)  # breaks
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'areas')
	assert args['breaks'] == [0.2, 0.4] and args['metric'] == 'median' and fields['area_breaks']['value'] == '0.2, 0.4'
	assert parameters.make(analysis, args)['parameters']['breaks'] == [0.2, 0.4]  # numbers, as the app and the MCP
	assert plugin.dock.panel_fields(analysis, dict(args, breaks='0.2; 0.4'))[1]['area_breaks']['value'] == '0.2; 0.4'
	assert 'step' not in args and args['temporal'] == 'period' and fields['area_step']['value'] is None
	panel.area_step.setCurrentIndex(1)  # each year: the metric of its images, without aggregation of the years
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'areas')
	assert args['step'] == 'annual' == fields['area_step']['value'] and not {'temporal', 'interannual'} & set(args)
	panel.area_step.setCurrentIndex(0)
	panel.area_breaks.setText('0.4, abc')  # refused, as services
	assert panel.call_of('areas') is None and 'breaks are numbers' in panel.messages.pop()[1]
	panel.area_breaks.setText('0.2, 0.4')
	panel.area_kind.setCurrentIndex(2)  # trend
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'areas')
	assert args['trend'] is True and 'part' not in parameters.make(analysis, args)['parameters']
	panel.area_kind.setCurrentIndex(3)  # the classes of a categorical layer
	assert panel.call_of('areas') is None and 'ECOREGION or BIOME' in panel.messages.pop()[1]
	panel.variable = _Combo([('BIOME · RESOLVE', _row('BIOME', 'RESOLVE'))])
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'areas')
	assert args['variable'] == 'BIOME' and fields['area_kind']['value'] == 'classes'
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'zones')
	assert args['stats'] == ['mode']  # class codes: the majority class of each band
	panel.variable = _Combo([('NDVI · Sentinel-2', _row('NDVI', 'Sentinel-2'))])
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'zones')
	assert args['zones'] == {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [1500.0, 2000.0]}  # numbers
	assert args['stats'] == plugin.dock.ZONE_STATS and fields['zones']['value'] == args['zones']
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'transect')
	assert args['line'] == LINE and 'region' not in args and fields['line']['value'] == LINE
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'animation')
	assert (args['step'], args['metric'], args['fps']) == ('annual', 'median', 2.0) and fields['anim_fps']['value'] == 2


def test_the_burn_severity(plugin, monkeypatch, tmp_path, fake):
	panel = _panel(plugin, monkeypatch, tmp_path)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'burn')
	assert analysis == 'burn_severity' and args['perimeter'] == str(tmp_path / 'burn_severity_perimeter.gpkg')
	assert (args['burned_min'], args['min_ha'], args['sensor']) == (0.27, 2.0, 'Sentinel-2')
	assert fake[-1][1]['path'] == str(tmp_path / 'burn_severity.tif')
	assert parameters.make(analysis, args)['parameters']['perimeter'] == 'burn_severity_perimeter.gpkg'
	assert panel.burn_call()[1]['perimeter'] == 'burn_severity_perimeter.gpkg'  # copied or saved: no folder
	assert fields['fire_before']['value'] == ('2023-05-15', '2023-08-14')
	assert fields['fire_perimeter']['value'] == {'on': True, 'burned_min': 0.27, 'min_ha': 2.0, 'keep': 'all'}
	assert 'offset_region' not in args and 'seed' not in args and 'largest' not in args
	assert fields['quality']['value']['own'] is True and 'season' not in fields
	assert 'metric' not in args and 'season' not in args and fields['fire_season']['value'] is None  # the defaults
	assert fields['fire_metric']['value'] == 'median'
	# the metric of the images and the season of each year of both periods (services.burn_severity)
	panel.fire_metric.setCurrentIndex(panel.fire_metric.findData('p25'))
	panel.fire_season_on.setChecked(True)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'burn')
	assert args['metric'] == 'p25' and args['season'] == ['06-01', '09-30']
	assert fields['fire_metric']['value'] == 'p25' and fields['fire_season']['value'] == ['06-01', '09-30']
	panel.fire_season_on.setChecked(False)
	panel.fire_metric.setCurrentIndex(0)
	panel.fire_index.setCurrentIndex(2)  # the RdNBR of MODIS Aqua
	panel.fire_sensor.setCurrentIndex(3)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'burn')
	assert (args['sensor'], args['collection'], args['index']) == ('Modis', 'MODIS/061/MYD09GA', 'RdNBR')
	assert fields['fire_sensor']['value'] == 'MODIS/061/MYD09GA' and fields['fire_index']['value'] == 'RdNBR'
	panel.fire_burned_min.value = 'abc'  # refused, as before
	assert panel.call_of('burn') is None and panel.messages.pop()[1].startswith('Burned from: write a number')


def test_the_patch_of_the_fire_and_the_offset_region(plugin, monkeypatch, tmp_path, fake):
	"""Keep: the largest patch or that nearest to a point (seed), back to the panel; the Offset region: the polygons of
	a layer, which the parameters cannot give back (a report)."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	panel.fire_keep.setCurrentIndex(1)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'burn')
	assert args['largest'] is True and 'seed' not in args and fields['fire_perimeter']['value']['keep'] == 'largest'
	panel.fire_keep.setCurrentIndex(2)
	panel.fire_seed.value = '-3.49; 36.98'
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'burn')
	assert args['seed'] == [-3.49, 36.98] and 'largest' not in args
	assert fields['fire_perimeter']['value']['keep'] == 'seed' and fields['fire_perimeter']['value']['seed'] == [-3.49, 36.98]
	panel.fire_seed.value = '-3.49   36.98'  # spaces too
	assert panel.call_of('burn', folder=str(tmp_path))[1]['seed'] == [-3.49, 36.98]
	for wrong in ('-3.49', ''):  # an empty point is an error, not every patch
		panel.fire_seed.value = wrong
		assert panel.call_of('burn') is None and 'lon, lat' in panel.messages.pop()[1]
	panel.put_fire_perimeter({'on': True, 'keep': 'seed', 'seed': [-123.456789, 36.123456]}, True, 'perimeter')
	assert panel.fire_seed.value == '-123.456789, 36.123456'  # every digit back
	panel.fire_keep.setCurrentIndex(0)
	offset = {'bbox': [-3.6, 36.9, -3.5, 37.0]}
	panel.fire_offset.layer = 'ring'
	panel.layer_region = lambda layer, field: offset if layer == 'ring' else None
	analysis, args = panel.call_of('burn', folder=str(tmp_path))
	assert args['offset_region'] == offset
	saved = parameters.check(parameters.make(analysis, args))['parameters']
	group, fields, reports = plugin.dock.panel_fields(analysis, saved)
	assert [r for r in reports if 'offset_region' in str(r)]


def test_the_data_of_earth_engine_by_their_id(plugin, monkeypatch, tmp_path, fake):
	panel = _panel(plugin, monkeypatch, tmp_path)
	panel.variable = _Combo([('Earth Engine data (by its ID)', {'custom': True})])
	panel.asset_id, panel.asset_info, panel.saved_bands = _Text('IDAHO_EPSCOR/TERRACLIMATE'), None, []
	panel.band_reducer, panel.asset_bands = _Combo(plugin.dock.REDUCERS, ''), _Combo([])
	panel.asset_band, panel.asset_use = _Combo([], text='pr'), _Combo(plugin.dock.USES, 'collection')
	panel.band_scale, panel.band_offset, panel.asset_unit = _Text('0.1'), _Text(''), _Text('mm')
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'series')
	assert {k: args.get(k) for k in ('collection', 'band', 'band_scale', 'unit', 'variable', 'quality')} == \
		{'collection': 'IDAHO_EPSCOR/TERRACLIMATE', 'band': 'pr', 'band_scale': 0.1, 'unit': 'mm', 'variable': None,
		 'quality': None}
	value = fields['variable']['value']
	assert value == {'custom': True, 'use': 'collection', 'asset': 'IDAHO_EPSCOR/TERRACLIMATE', 'bands': ['pr'],
	                 'band_reducer': '', 'band_scale': 0.1, 'band_offset': None, 'unit': 'mm'}
	assert 'quality' not in fields  # their own mask: the filters of the panel are left as they are


def test_the_regions_of_the_panel(plugin):
	kind = plugin.dock.region_kind
	fc = {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'properties': {'name': 'park'},
	                                                 'geometry': {'type': 'Point', 'coordinates': [0, 0]}}]}
	assert kind({'geojson': fc}) == ('layer', (fc, None))
	assert kind({'geojson': json.dumps(fc['features'][0]['geometry']), 'name_field': 'NAME'})[0] == 'layer'
	assert kind({'bbox': [1, 2, 3, 4]}) == ('extent', [1.0, 2.0, 3.0, 4.0])
	# with a name of its own, or several boxes with theirs (issue 476): a layer, whose features have those names
	assert kind({'bbox': [1, 2, 3, 4], 'name': plugin.dock.EXTENT_NAME}) == ('extent', [1.0, 2.0, 3.0, 4.0])
	for region, names in (({'bbox': [1, 2, 3, 4], 'name': 'Coca'}, ['Coca']),
	                      ({'boxes': {'Casa de Campo': [1, 2, 3, 4], 'Coca': [5, 6, 7, 8]}}, ['Casa de Campo', 'Coca'])):
		what, (layer, field) = kind(region)
		assert what == 'layer' and field is None and [f['properties']['name'] for f in layer['features']] == names
		assert layer['features'][0]['geometry']['coordinates'] == [[[1, 2], [3, 2], [3, 4], [1, 4], [1, 2]]]
	assert kind({'boxes': {'Coca': [1, 2]}})[0] is None and 'Coca' in kind({'boxes': {'Coca': [1, 2]}})[1]
	assert kind({'wdpa_id': 555588816}) == kind({'wdpa_id': [555588816]}) == ('wdpa', 555588816)
	assert kind({'wdpa_id': [555523129, '555523190', 555523129]}) == ('wdpa', [555523129, 555523190])  # several: each once
	assert kind({'wdpa_id': []})[0] is None and kind({'wdpa_id': 'Sierra Nevada'})[0] is None
	assert kind({'admin2': 141938}) == ('admin', (2, 141938)) and kind({'country': 'esp'}) == ('country', 'ESP')
	# a municipality of Spain (level 3): its code of the INE, with its zeros, checked in the index of the package
	assert kind({'admin3': '18134'}) == kind({'admin3': [18134]}) == ('admin', (3, '18134'))
	assert kind({'admin3': 4001}) == ('admin', (3, '04001'))
	assert kind({'admin3': '99999'})[0] is None and 'is not one' in kind({'admin3': '99999'})[1]
	assert kind({'ecoregion_at': [-3.3, 37.1]}) == ('ecoregion', [-3.3, 37.1])
	assert kind({'island_at': [-16.6, 28.3]}) == ('island', [-16.6, 28.3])
	# an ocean or sea (the IHO, Marine Regions): its MRGID, from its MRGID or its name, checked in the index of the
	# package; the sea at a point, at the center of the map
	assert kind({'sea': 3324}) == kind({'sea': ['Alboran Sea']}) == kind({'sea': 'alborán sea'}) == ('sea', 3324)
	assert kind({'sea': 'Atlantis'})[0] is None and 'find_seas' in kind({'sea': 'Atlantis'})[1]
	assert kind({'sea': [3324, 3363]}) == (None, 'the panel takes one sea')
	assert kind({'sea_at': [-2.5, 36]}) == ('sea_point', [-2.5, 36.0])
	assert kind({'biome_at': [-3.3, 37.1], 'within': {'bbox': [-4, 36, -3, 38]}}) == \
		('biome', {'at': [-3.3, 37.1], 'within': [-4, 36, -3, 38]})
	# the official perimeters of the fires: the burnt areas of EFFIS by their id, and an activation of Copernicus EMS
	# by its code (with its AOI, product and monitoring), checked without the network
	assert kind({'effis_id': 123456}) == kind({'effis_id': ['123456']}) == ('effis', 123456)
	assert kind({'effis_id': [1, 2]}) == ('effis', [1, 2])
	assert kind({'ems': 'emsr686'}) == ('ems', {'code': 'EMSR686', 'aoi': None, 'product': None, 'monitoring': None})
	assert kind({'ems': 'EMSR686', 'aoi': 2, 'product': 'DEL', 'monitoring': 1}) == \
		('ems', {'code': 'EMSR686', 'aoi': 2, 'product': 'delineation', 'monitoring': 1})
	assert kind({'ems': 'EMS686'})[0] is None and 'Copernicus EMS' in kind({'ems': 'EMS686'})[1]
	assert kind({'effis_id': 'x'})[0] is None and 'find_burnt_areas' in kind({'effis_id': 'x'})[1]
	# a vector file (e2e P5): the layer of the project that reads it, or the file added as a layer
	assert kind({'file': 'zonas.gpkg', 'name_field': 'zona'}) == ('file', ('zonas.gpkg', 'zona', None))
	assert kind({'file': 'zonas.gpkg', 'layer': 'zonas'}) == ('file', ('zonas.gpkg', None, 'zonas'))
	for region, words in (({'country': ['ESP', 'PRT']}, 'one country'), ({'ecoregion_id': 793}, 'no region ecoregion_id'),
	                      ({'point': [0, 0], 'buffer': 100}, 'no region point'), ({'biome_id': 12}, 'no region biome'),
	                      ({'country': 'ESP', 'within': {'bbox': [0, 0, 1, 1]}}, 'within only for the biome'),
	                      ({'geojson': 'nonsense'}, 'not GeoJSON'), ({}, 'not a region'),
	                      ({'wdpa_id': 1, 'country': 'ESP'}, 'not a region')):
		got, reason = kind(region)
		assert got is None and words in reason, (region, reason)


def test_what_the_panel_cannot_apply_is_reported_with_the_reason(plugin):
	dock = plugin.dock
	source = {'monitoreo': '0.0.1', 'analysis': 'time_series', 'parameters': {
		'region': {'country': ['ESP', 'PRT']}, 'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2020-01-01',
		'end': '2020-12-31', 'step': 'weekly', 'metric': 'mean', 'stat': 'p95', 'scale': 30, 'ylim': [0, 1],
		'quality': {'clouds': True, 'scene_clouds': 20, 'cloud_score': 0.5, 'shadows': True},
		'where': [{'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 1500},
		          {'variable': 'NDVI', 'sensor': 'Sentinel-2', 'min': 0.2, 'period': ['2019-01-01', '2019-12-31']},
		          {'variable': 'SLOPE', 'sensor': 'Copernicus', 'max': 20},
		          {'landcover': 'CORINE', 'year': 2018, 'exclude': ['water']},
		          {'landcover': 'WorldCover', 'year': 2021, 'exclude': ['built']}],
		'csv': 'out.csv', 'what': 1}}
	checked = parameters.check(source)
	assert {p['name'] for p in checked['not_applied']} == {'csv', 'what'} and 'note' in checked
	key, fields, reports = dock.panel_fields(checked['analysis'], checked['parameters'])
	why = {r['name']: r['reason'] for r in reports}
	assert key == 'series' and 'region' not in fields and 'one country' in why['region']
	assert 'not in its list in the panel' in why['step'] and 'step' not in fields  # its field keeps its value
	assert 'stat' not in why and fields['stat']['value'] == 'p95'
	assert why['scale'] == 'the panel has no option for it' and why['ylim'] == 'the panel has no option for it'
	assert 'Cloud Score+ 0.6' in why['quality.cloud_score'] and 'no such pixel filter' in why['quality.shadows']
	assert 'quality.scene_clouds' in why and fields['quality']['value']['filters']['cloud_score'] is True
	assert 'two conditions' in why['where[2]'] and 'one land cover mask' in why['where[4]']
	assert why['where[1].period'] == 'the panel takes the period of the analysis, 2020-01-01 to 2020-12-31'
	where = fields['where']['value']
	assert [i for i, _ in where['conditions']] == [0, 1] and where['landcover']['landcover'] == 'CORINE'

	# the options of other analyses: the significance of a trend map, the stats of the bands, the figure, the burn
	_, fields, reports = dock.panel_fields('download_trend', {'region': {'bbox': [0, 0, 1, 1]}, 'variable': 'NDVI',
	                                                          'sensor': 'Landsat', 'alpha': 0.01, 'max_pixels': 1e9})
	why = {r['name']: r['reason'] for r in reports}
	assert 'p < 0.05' in why['alpha'] and 'up to 4,000,000 pixels' in why['max_pixels']
	_, fields, reports = dock.panel_fields('region_stats', {'region': {'country': 'ESP'}, 'variable': 'NDVI',
	                                                        'sensor': 'Landsat', 'stats': ['mean']})
	# without zones: the statistics of the whole region (Bands of unchecked)
	assert reports == [] and fields['zones']['value'] is None and fields['stats']['value'] == ['mean']
	_, fields, reports = dock.panel_fields('map_figure', {'region': {'country': 'ESP'}, 'variable': 'NDVI',
	                                                      'sensor': 'Landsat', 'dpi': 600, 'width': 7.0})
	assert [r['name'] for r in reports] == ['analysis', 'dpi'] and fields['map_kind']['value'] == 'index'
	_, fields, reports = dock.panel_fields('burn_severity', {'region': {'country': 'ESP'}, 'sensor': 'Modis',
	                                                         'season': ['06-01', '09-30'], 'metric': 'mean'})
	why = {r['name']: r['reason'] for r in reports}
	assert why['sensor'] == 'MODIS only with the index RdNBR, not dNBR' and set(why) == {'sensor'}
	assert fields['fire_metric']['value'] == 'mean' and fields['fire_season']['value'] == ['06-01', '09-30']
	_, fields, reports = dock.panel_fields('burn_severity', {'region': {'country': 'ESP'}, 'metric': 'cv'})
	assert [r['name'] for r in reports] == ['metric'] and 'fire_metric' not in fields
	_, fields, reports = dock.panel_fields('burn_severity', {'region': {'country': 'ESP'}, 'sensor': 'Modis',
	                                                         'index': 'RdNBR', 'collection': 'MODIS/061/MOD13Q1'})
	assert 'MODIS Terra or Aqua' in reports[0]['reason'] and 'fire_sensor' not in fields
	_, fields, reports = dock.panel_fields('time_series', {'variable': 'RBR', 'sensor': 'Landsat'})
	assert 'only in the burn severity' in reports[0]['reason'] and 'variable' not in fields
	_, fields, reports = dock.panel_fields('download_rgb', {'collection': 'X/Y', 'band': ['a', 'b'],
	                                                        'band_reducer': 'max', 'sensor': 'Landsat'})
	assert {r['name'] for r in reports} == {'band_reducer', 'sensor'} and fields['map_kind']['value'] == 'rgb'
	assert fields['variable']['value']['bands'] == ['a', 'b'] and fields['variable']['value']['band_reducer'] == ''
	assert parameters.text(reports).startswith('band_reducer ("max"): the panel combines bands with sum or mean')


def test_the_defaults_of_the_parameters_not_given(plugin):
	"""Those not given are the defaults of their function of monitoreo.services (not reported), so that the panel
	computes what the parameters say: no season, no conditions, every pixel filter, no Compare with."""
	_, fields, reports = plugin.dock.panel_fields('download_image', {'region': {'country': 'ESP'}, 'variable': 'NDVI',
	                                                                  'sensor': 'Landsat'})
	assert reports == [] and fields['map_metric'] == {'value': 'median', 'given': False, 'name': 'metric'}
	assert fields['season']['value'] is None and fields['compare']['value'] is None
	# the water: 'auto', off for the variables that measure it (sensors.defaults)
	assert fields['quality'] == {'value': {'filters': dict({f: True for f in sensors.FILTERS}, water='auto', water_mode=True, cloud_score=True, topographic=False, snow_ndsi=False, harmonize=None, landsat7=False),
	                                       'own': False}, 'given': False, 'name': 'quality'}
	_, fields, reports = plugin.dock.panel_fields('download_image', {'variable': 'ELEVATION', 'sensor': 'Copernicus'})
	assert 'quality' not in fields and 'period' not in fields  # a fixed layer
	_, fields, _ = plugin.dock.panel_fields('download_image', {
		'variable': 'ELEVATION', 'sensor': 'Copernicus', 'where': [{'variable': 'NDVI', 'sensor': 'Landsat', 'min': 0.3,
		                                                            'period': ['2020-01-01', '2020-12-31']}]})
	assert fields['period']['value'] == ('2020-01-01', '2020-12-31')  # that of its condition with dates
	_, fields, reports = plugin.dock.panel_fields('area_by_class', {'region': {'country': 'ESP'}, 'variable': 'NDVI',
	                                                                 'sensor': 'Landsat', 'trend': True})
	assert reports == [] and fields['trend_metric']['value'] == 'mean' and fields['area_kind']['value'] == 'trend'
	assert not fields['trend_fdr']['value']
	trend = {'region': {'country': 'ESP'}, 'variable': 'NDVI', 'sensor': 'Landsat', 'trend': True}
	_, fields, reports = plugin.dock.panel_fields('area_by_class', dict(trend, alpha=0.05))
	assert reports == []  # the one of its classes
	_, fields, reports = plugin.dock.panel_fields('area_by_class', dict(trend, fdr=0.2))
	assert reports == [] and fields['trend_fdr']['value'] == 0.2
	_, fields, reports = plugin.dock.panel_fields('area_by_class', dict(trend, alpha=0.01))
	assert [r['name'] for r in reports] == ['alpha']


def test_names_in_any_case_as_check_the_services_and_the_app(plugin, monkeypatch, tmp_path):
	"""The names of the variables, sensors, burn indices, land cover maps and land covers in any case and without
	spaces (catalog.name_key), as parameters.check, the services and the Earth Engine app take them: the parameters
	that Python, R, the command line or the MCP server write keep them as their user gave them."""
	dock = plugin.dock
	aqua = [v for v in services.list_variables(lang='en') if v['variable'] == 'NDVI' and v['sensor'] == 'Modis'][-1]
	for analysis, given, want in (
			('time_series', {'variable': 'ndvi', 'sensor': 'sentinel-2'}, ('NDVI', 'Sentinel-2', None)),
			('time_series', {'variable': 'NDVI', 'sensor': 'MODIS'}, ('NDVI', 'Modis', None)),
			('time_series', {'variable': 'ndvi', 'sensor': 'modis', 'collection': aqua['collection']},
			 ('NDVI', 'Modis', aqua['collection'])),
			('download_image', {'variable': 'elevation', 'sensor': 'copernicus'}, ('ELEVATION', 'Copernicus', None)),
			('download_image', {'variable': 'twi', 'sensor': 'merit hydro'}, ('TWI', 'MERIT Hydro', None))):
		params = dict(given, region={'country': 'ESP'})
		assert parameters.check({'analysis': analysis, 'parameters': params})['not_applied'] == []
		_, fields, reports = dock.panel_fields(analysis, params)
		row = fields['variable']['value']
		assert reports == [] and (row['variable'], row['sensor']) == want[:2], (given, reports)
		assert want[2] in (None, row['collection'])

	# the burn index and its sensor; MODIS without a collection: Terra, as services.burn_severity
	burn = {'region': {'country': 'ESP'}, 'start': '2023-05-15', 'end': '2023-08-14', 'other_start': '2023-09-15',
	        'other_end': '2023-11-30'}
	for given, want in (({'index': 'rbr', 'sensor': 'landsat'}, ('RBR', 'Landsat')),
	                    ({'index': 'DNBR', 'sensor': 'SENTINEL-2'}, ('dNBR', 'Sentinel-2')),
	                    ({'index': 'RdNBR', 'sensor': 'Modis'}, ('RdNBR', 'MODIS/061/MOD09GA')),
	                    ({'index': 'rdnbr', 'sensor': 'MODIS'}, ('RdNBR', 'MODIS/061/MOD09GA')),
	                    ({'index': 'RdNBR', 'sensor': 'modis', 'collection': 'MODIS/061/MYD09GA'},
	                     ('RdNBR', 'MODIS/061/MYD09GA'))):
		params = dict(burn, **given)
		assert parameters.check({'analysis': 'burn_severity', 'parameters': params})['not_applied'] == []
		_, fields, reports = dock.panel_fields('burn_severity', params)
		assert reports == [] and (fields['fire_index']['value'], fields['fire_sensor']['value']) == want, \
			(given, reports)

	# the right axis of a profile, the bands of a fixed layer and the land cover map of the areas
	panel = _panel(plugin, monkeypatch, tmp_path)
	assert panel.put_doy_other({'variable': 'ndsi', 'sensor': 'SENTINEL-2'}, True, 'other_variable') == []
	assert panel.doy_other.currentIndex() == 1
	panel.zone_variable = _Combo([(f"{v['variable']} · {v['sensor']}", v) for v in (_row('SLOPE', 'Copernicus'),
	                                                                                _row('ELEVATION', 'Copernicus'))])
	assert panel.put_zones({'variable': 'elevation', 'sensor': 'copernicus', 'breaks': [1000, 2000]}, True,
	                       'zones') == []
	assert panel.zone_variable.currentIndex() == 1 and panel.zone_breaks.text() == '1000, 2000'
	panel.area_map = _Combo([('ESA WorldCover', 'WorldCover'), ('CORINE Land Cover', 'CORINE')])
	assert panel.put_area_map({'landcover': 'corine land cover', 'year': 2018}, True, 'landcover') == []
	assert panel.area_map.currentData() == 'CORINE'

	# the conditions of «Only the pixels where» and the land cover mask
	monkeypatch.setattr(dock, 'Qt', types.SimpleNamespace(CheckState=types.SimpleNamespace(Checked='checked',
	                                                                                       Unchecked='unchecked')))
	row = {'on': _Check(False), 'keep': _Combo(dock.CLASS_CONDITIONS, 'classes'), 'codes': _Text(), 'min': _Text(),
	       'max': _Text(), 'variable': _Combo([(f"{v['variable']} · {v['sensor']}", v)
	                                           for v in (_row('SLOPE', 'Copernicus'), _row('ELEVATION', 'Copernicus'))])}
	panel.where, panel.where_changed, panel.fill_landcover_years = [row], lambda: None, lambda year=None: None
	panel.landcover_map = _Combo([('ESA WorldCover', 'WorldCover'), ('CORINE Land Cover', 'CORINE')])
	panel.landcover_year = _Combo([('2018', 2018)])
	panel.landcover_classes = _Checkable([(k, k) for k in ('water', 'trees', 311, 312, 313, 324, 'built')])
	panel.landcover_use = _Combo(dock.LANDCOVER_USES)
	rows, cover, reports, _ = dock.where_fields([{'variable': 'elevation', 'sensor': 'copernicus', 'min': 1500},
	                                             {'landcover': 'corine', 'year': 2018, 'exclude': ['Water', ' BUILT ']}])
	assert reports == [] and panel.put_where({'conditions': rows, 'landcover': cover}, True, 'where') == []
	assert row['variable'].currentIndex() == 1 and row['on'].isChecked() and row['min'].text() == '1500'
	assert panel.landcover_box.isChecked() and panel.landcover_map.currentData() == 'CORINE'
	assert panel.landcover_classes.checked == {'water', 'built'}
	reports = panel.put_where({'conditions': [], 'landcover': dict(cover, exclude=['Water', 'forest'])}, True, 'where')
	assert [(r['name'], r['value']) for r in reports] == [('where.exclude', 'forest')]
	assert panel.landcover_classes.checked == {'water'} and not row['on'].isChecked()
	assert panel.landcover_use.currentData() == 'exclude'
	only = {'landcover': 'CORINE', 'year': 2018, 'classes': ['Trees']}  # those to keep
	assert panel.put_where({'conditions': [], 'landcover': only}, True, 'where') == []
	assert panel.landcover_use.currentData() == 'classes' and panel.landcovers_checked() == ['trees']
	for given in ([312], ['312'], 312, [312.0]):  # a class of the map, by its code
		assert panel.put_where({'conditions': [], 'landcover': dict(only, classes=given)}, True, 'where') == []
		assert panel.landcovers_checked() == [312] and panel.landcover_classes.checked == {312}
	reports = panel.put_where({'conditions': [], 'landcover': dict(only, classes=[311, 999])}, True, 'where')
	assert [r['value'] for r in reports] == [999] and 'has no class 999' in reports[0]['reason']
	assert panel.landcovers_checked() == [311]
	assert panel.put_where({'conditions': [], 'landcover': dict(only, classes=[311, 312, 313, 324])}, True, 'where') == []
	assert panel.landcovers_checked() == ['trees']  # all its classes
	reports = panel.put_where({'conditions': [], 'landcover': dict(only, exclude=['water'])}, True, 'where')
	assert [r['name'] for r in reports] == ['where'] and 'not both' in reports[0]['reason']
	assert not panel.landcover_box.isChecked()  # the condition is refused whole, as in the Earth Engine app


def test_cloud_score_also_while_the_variable_greys_it_out(plugin, monkeypatch, tmp_path):
	"""Cloud Score+ or the SCL of the parameters is set even while the variable of the panel greys it out (a variable
	with fixed filters, SCF): the burn severity and the right axis of a profile compute other variables with it."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	panel.variable = _Combo([('SCF · Landsat', _row('SCF', 'Landsat'))])
	panel.cloud_score.enabled = False  # as variable_changed leaves it: greyed out, and checked
	panel.set_filters, panel.chosen_filters = {'clouds', 'water'}, {k: True for k in sensors.FILTERS}
	_, fields, reports = plugin.dock.panel_fields('burn_severity', {'region': REGION,
	                                                                'quality': dict(sensors.QUALITY, cloud_score=None)})
	quality = fields['quality']['value']
	assert reports == [] and quality['filters']['cloud_score'] is False
	assert panel.put_quality(quality, True, 'quality') == []
	assert not panel.cloud_score.isChecked() and panel.quality_args(own=True)['cloud_score'] is None
	assert panel.quality_args(own=True, auto=True)['cloud_score'] is None
	panel.put_quality(dict(quality, filters=dict(quality['filters'], cloud_score=True)), True, 'quality')
	assert panel.quality_args(own=True)['cloud_score'] == sensors.QUALITY['cloud_score']


def test_the_topographic_correction(plugin, monkeypatch, tmp_path):
	"""The check box of the topographic correction: in the parameters only when checked and the variable can have it,
	taken back from them, and reported when the variable of the panel cannot have it (LST of Landsat)."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	assert 'topographic' not in panel.quality_args()
	panel.topographic.setChecked(True)
	assert panel.quality_args()['topographic'] is True
	panel.topographic.enabled = False  # as variable_changed leaves it with the LST: greyed out
	assert 'topographic' not in panel.quality_args()
	assert panel.quality_args(own=True)['topographic'] is True  # the NBR of the burn severity
	_, fields, reports = plugin.dock.panel_fields('map_layer', {'region': REGION, 'variable': 'NDVI',
	                                                            'sensor': 'Landsat', 'start': '2021-01-01',
	                                                            'end': '2021-12-31', 'quality': {'topographic': True}})
	quality = fields['quality']['value']
	assert quality['filters']['topographic'] is True and not [r for r in reports if 'topographic' in r['name']]
	panel.topographic.setChecked(False)
	assert [r['name'] for r in panel.put_quality(quality, True, 'quality')] == ['quality.topographic']
	panel.topographic.enabled = True
	assert panel.put_quality(quality, True, 'quality') == [] and panel.topographic.isChecked()


def test_the_snow_by_its_ndsi(plugin, monkeypatch, tmp_path):
	"""The check box of the snow by its NDSI: in the parameters (0.4) only when checked and the variable can have it
	(Sentinel-2, Landsat), taken back from them (another threshold, reported), and reported when the variable of the
	panel cannot have it (MODIS)."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	assert 'snow_ndsi' not in panel.quality_args()
	panel.snow_ndsi.setChecked(True)
	assert panel.quality_args()['snow_ndsi'] == sensors.SNOW_NDSI_DEFAULT == 0.4
	panel.snow_ndsi.enabled = False  # as variable_changed leaves it with MODIS: greyed out
	assert 'snow_ndsi' not in panel.quality_args()
	assert panel.quality_args(own=True)['snow_ndsi'] == 0.4  # the NBR of the burn severity, of Sentinel-2 or Landsat
	args = {'region': REGION, 'variable': 'LSWI', 'sensor': 'Sentinel-2', 'start': '2021-06-01', 'end': '2021-09-30'}
	_, fields, reports = plugin.dock.panel_fields('map_layer', dict(args, quality={'snow_ndsi': 0.4}))
	quality = fields['quality']['value']
	assert quality['filters']['snow_ndsi'] is True and not [r for r in reports if 'snow_ndsi' in r['name']]
	_, _, reports = plugin.dock.panel_fields('map_layer', dict(args, quality={'snow_ndsi': 0.3}))
	assert [r['name'] for r in reports if 'snow_ndsi' in r['name']] == ['quality.snow_ndsi']
	panel.snow_ndsi.setChecked(False)
	assert [r['name'] for r in panel.put_quality(quality, True, 'quality')] == ['quality.snow_ndsi']
	panel.snow_ndsi.enabled = True
	assert panel.put_quality(quality, True, 'quality') == [] and panel.snow_ndsi.isChecked()
	_, fields, reports = plugin.dock.panel_fields('map_layer', dict(args, quality={'snow_ndsi': '0.4'}))
	assert fields['quality']['value']['filters']['snow_ndsi'] is True and not reports  # as text, as specs takes it
	_, _, reports = plugin.dock.panel_fields('map_layer', dict(args, quality={'snow_ndsi': 2}))
	assert [r['name'] for r in reports] == ['quality.snow_ndsi'] and 'at most 1' in reports[0]['reason']


def test_the_snow_by_its_ndsi_is_greyed_out(plugin, monkeypatch, tmp_path):
	"""Enabled for Sentinel-2 and Landsat with the snow filter checked; greyed out with MODIS, with the variables that
	measure water (their open water has a high NDSI too), with fixed filters or without the snow filter."""
	class Box(_Check):
		tip = ''

		def setEnabled(self, on):
			self.enabled = on

		def setToolTip(self, text):
			self.tip = text

	panel = _panel(plugin, monkeypatch, tmp_path)
	panel.snow_ndsi = Box(True)
	for v, on in ((_row('LSWI', 'Sentinel-2'), True), (_row('NDVI', 'Landsat'), True), (_row('NDVI', 'Modis'), False),
	              (_row('NDWI', 'Sentinel-2'), False), (_row('WAVI', 'Sentinel-2'), False),
	              (dict(_row('SCF', 'Sentinel-2'), fixed_filters=['clouds', 'water']), False)):
		panel.snow_ndsi_enabled(v)
		assert panel.snow_ndsi.enabled is on, v
		assert (panel.snow_ndsi.tip == '') is on
	panel.filters['snow'].setChecked(False)
	panel.snow_ndsi_enabled(_row('LSWI', 'Sentinel-2'))
	assert panel.snow_ndsi.enabled is False


def test_the_topographic_correction_of_the_fires_and_the_profiles(plugin, monkeypatch, tmp_path):
	"""Checked with a variable of Landsat, the box stays checked (greyed out) with another variable: the burn severity
	gets it only with the fires of Landsat, and a profile on two axes only if the variable of the left axis can have it
	(services._other_spec gives it to the right axis only if it can)."""
	d = plugin.dock
	panel = _panel(plugin, monkeypatch, tmp_path)
	panel.topographic.setChecked(True)
	panel.topographic.enabled = False  # the NDVI of Sentinel-2 of the panel: greyed out, and checked
	assert 'topographic' not in panel.burn_call(str(tmp_path))[1]['quality']  # the fire of Sentinel-2
	panel.fire_sensor = _Combo(d.FIRE_SENSORS + d.FIRE_MODIS, 'Landsat')
	assert panel.burn_call(str(tmp_path))[1]['quality']['topographic'] is True
	panel.doy = _Check(True)
	panel.doy_other = _Combo([('EVI (Landsat)', {'variable': 'EVI', 'sensor': 'Landsat'})])
	args = panel.call_of('series')[1]
	assert args.get('other_variable') == 'EVI' and 'topographic' not in args['quality']
	panel.variable = _Combo([('NDVI · Landsat', _row('NDVI', 'Landsat'))])
	panel.topographic.enabled = True
	call = panel.call_of('series')
	assert call, panel.messages
	assert call[1]['quality']['topographic'] is True


def test_the_window_of_a_result_shows_and_saves_its_parameters(plugin, tmp_path):
	results = plugin.results
	p = parameters.make('time_series', {'region': {'geojson': {'type': 'FeatureCollection', 'features': [
		{'type': 'Feature', 'properties': {'name': n}, 'geometry': {'type': 'Point', 'coordinates': [0, 0]}}
		for n in ('park', 'buffer')]}}, 'variable': 'NDVI', 'sensor': 'Landsat', 'csv': 'x.csv'})
	csv, readme = tmp_path / 'series.csv', tmp_path / 'series.README.txt'
	csv.write_text('date,value\n')
	readme.write_text('README')
	res = {'csv': str(csv), 'readme': str(readme), 'call': p}
	assert results.result_parameters(res) is p
	results.save_file(str(csv), str(tmp_path / 'copy.csv'), res)
	assert json.loads((tmp_path / 'copy.parameters.json').read_text()) == p
	assert (tmp_path / 'copy.README.txt').read_text() == 'README'
	results.save_file(str(readme), str(tmp_path / 'other.txt'), res)  # not a file of the result: nothing next to it
	assert not (tmp_path / 'other.parameters.json').exists()
	written = parameters.save('time_series', {'variable': 'NDVI'}, str(tmp_path / 'series.parameters.json'))
	assert results.result_parameters({'parameters': written})['parameters'] == {'variable': 'NDVI'}
	assert results.result_parameters({'parameters': str(tmp_path / 'none.json')}) is None
	assert results.value_text('region', p['parameters']['region']) == 'GeoJSON of 2 features (park, buffer)'
	assert results.value_text('where', ['x' * 300]).endswith('…')
	html = results.parameters_html(p)
	assert '<b>variable</b>: &quot;NDVI&quot;' in html or '<b>variable</b>: "NDVI"' in html
	assert 'Parameters of the analysis</b> time_series' in html and 'the command line, the MCP server' in html
	assert json.loads(results.parameters_text(p)) == p
	source = _read('results.py')
	assert source.count('parameter_buttons(self, row, res)') == 3  # the windows of a series, of the others, animation
	assert "QPushButton(tr('Copy parameters'))" in source and "QPushButton(tr('Save parameters…'))" in source


def test_the_help_explains_the_parameters(plugin):
	help_ = plugin.helptexts.HELP
	text = help_['parameters']
	for words in ('"analysis": "time_series"', 'Python, R, the command line, the MCP server and the Earth Engine app',
	              '<b>Copy parameters</b>', '<b>Save parameters…</b>', '<b>Paste parameters</b>',
	              '<b>Open parameters…</b>', '<b>not applied</b>', 'compute nothing', 'name.parameters.json',
	              'More in the manual'):
		assert words in text, words
	# a region of a layer: the layer chosen (or an earlier one of the parameters) if it gives the same polygons
	assert 'chooses the layer of <b>Region → Layer</b>' in text and 'if it gives the same polygons, or else comes ' \
		'back as a temporary layer' in text
	assert f'{plugin.helptexts.about.MANUAL}/QGIS-plugin#parameters-of-an-analysis' in text
	assert '<b>Copy parameters</b>' in help_['series_list']
	assert "InfoButton(HELP['parameters'])" in _read('dock.py')


def test_the_landsat_options_and_the_minimum_coverage(plugin, monkeypatch, tmp_path):
	"""The check boxes of Landsat 5 and 7 harmonized, of Landsat 7 after 2003 and of the minimum coverage: in the
	parameters only when they are not the default (harmonize: false when unchecked; landsat7: true when checked) and,
	those of Landsat, when the variable can have them; taken back from them, and reported when the variable of the
	panel cannot have them."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	q = panel.quality_args()
	assert panel.harmonize.isChecked() and 'harmonize' not in q and 'landsat7' not in q and panel.coverage_args() == {}
	panel.harmonize.setChecked(False)
	panel.landsat7.setChecked(True)
	assert panel.quality_args()['harmonize'] is False and panel.quality_args()['landsat7'] is True
	panel.harmonize.enabled = panel.landsat7.enabled = False  # as variable_changed leaves them with Sentinel-2
	assert 'harmonize' not in panel.quality_args() and 'landsat7' not in panel.quality_args()
	assert panel.quality_args(own=True)['harmonize'] is False  # the NBR of a fire, whatever the variable selected
	panel.harmonize.setChecked(True)
	args = {'region': REGION, 'variable': 'NDVI', 'sensor': 'Landsat', 'start': '1990-01-01', 'end': '2020-12-31'}
	_, fields, reports = plugin.dock.panel_fields('map_layer', dict(args, quality={'harmonize': True, 'landsat7': True}))
	quality = fields['quality']['value']
	assert quality['filters']['harmonize'] is True and quality['filters']['landsat7'] is True and not reports
	assert sorted(r['name'] for r in panel.put_quality(quality, True, 'quality')) == ['quality.harmonize',
	                                                                                  'quality.landsat7']
	panel.harmonize.enabled = panel.landsat7.enabled = True
	assert panel.put_quality(quality, True, 'quality') == [] and panel.harmonize.isChecked()
	# only the images of Landsat 7 of the gap between Landsat 5 and 8 (quality landsat7 'gap'), and back
	assert not panel.landsat7_gap.isChecked() and panel.quality_args()['landsat7'] is True
	panel.landsat7_gap.setChecked(True)
	assert panel.quality_args()['landsat7'] == 'gap'
	for given in ('gap', 'GAP', ' gap'):
		_, fields, reports = plugin.dock.panel_fields('map_layer', dict(args, quality={'landsat7': given}))
		gap = fields['quality']['value']
		assert gap['filters']['landsat7'] == 'gap' and not reports, given
	panel.landsat7_gap.setChecked(False)
	assert panel.put_quality(gap, True, 'quality') == [] and panel.landsat7.isChecked() and panel.landsat7_gap.isChecked()
	assert panel.put_quality(quality, True, 'quality') == [] and not panel.landsat7_gap.isChecked()
	panel.landsat7_fill.setChecked(True)  # only the steps with few images (issue 485)
	assert panel.quality_args()['landsat7'] == 'fill'
	_, fields, reports = plugin.dock.panel_fields('map_layer', dict(args, quality={'landsat7': 'fill'}))
	assert fields['quality']['value']['filters']['landsat7'] == 'fill' and not reports
	panel.landsat7_fill.setChecked(False)
	assert panel.put_quality(fields['quality']['value'], True, 'quality') == [] and panel.landsat7_fill.isChecked()
	assert not panel.landsat7_gap.isChecked()
	assert panel.put_quality(quality, True, 'quality') == [] and not panel.landsat7_fill.isChecked()
	_, _, reports = plugin.dock.panel_fields('map_layer', dict(args, quality={'landsat7': 'gaps'}))
	assert [r['name'] for r in reports] == ['quality.landsat7']
	assert panel.coverage_args() == panel.coverage_args(common=True) == {}  # the default of each analysis
	panel.common_pixels.setChecked(True)
	assert panel.coverage_args() == {} and panel.coverage_args(common=True) == {'common_pixels': True}
	for given in (0.5, 0.8, 0, None):
		panel.put_min_coverage(given, True, 'min_coverage')
		assert panel.coverage_args() == ({} if given is None else {'min_coverage': given})
		for analysis in ('time_series', 'compare_series', 'trend_table', 'time_series_to_drive', 'anomalies'):
			extra = {'other_start': '2021-01-01', 'other_end': '2021-12-31'} if analysis == 'compare_series' else {}
			_, fields, reports = plugin.dock.panel_fields(analysis, dict(args, min_coverage=given, **extra))
			assert fields['min_coverage']['value'] == given and not [r for r in reports if 'coverage' in r['name']], analysis
	_, fields, reports = plugin.dock.panel_fields('trend_table', dict(args, common_pixels=True))
	assert fields['common_pixels']['value'] is True and not reports
	assert 'common_pixels' not in plugin.dock.panel_fields('time_series', args)[1]
	_, _, reports = plugin.dock.panel_fields('time_series', dict(args, min_coverage=0.3))
	assert [r['name'] for r in reports if 'coverage' in r['name']] == ['min_coverage']
	# not given: the default (checked), without a report for a variable that cannot have it (Sentinel-2)
	_, fields, reports = plugin.dock.panel_fields('map_layer', dict(args, sensor='Sentinel-2', start='2020-01-01',
	                                                                quality={'clouds': False}))
	assert fields['quality']['value']['filters']['harmonize'] is None
	panel.harmonize.setChecked(False)
	panel.harmonize.enabled = False
	assert panel.put_quality(fields['quality']['value'], True, 'quality') == [] and panel.harmonize.isChecked()
	for text in ('no', 'off', 'false'):  # as text too, as variable.specs and the app read it: off
		_, fields, reports = plugin.dock.panel_fields('map_layer', dict(args, quality={'harmonize': text}))
		assert fields['quality']['value']['filters']['harmonize'] is False, text
		assert not [r for r in reports if 'harmonize' in r['name']], (text, reports)


def test_the_right_axis_and_the_temporal_aggregation_offer_only_what_can_be_computed(plugin):
	"""The chart by day of the year takes on its right axis only the variables that can be computed with the metric of
	the images (SCD only with the days with snow, SMOD only with the melt-out day, the SCF only with the mean, no other
	one with those) and not the variable of the left axis; with one value per year (SMOD), the temporal aggregation is
	the whole period or each year (qgis/test_rgb_offline.py checks the lists greyed out in QGIS)."""
	dock = plugin.dock
	ok = dock.right_axis_ok
	ndvi, ndsi = {'variable': 'NDVI', 'sensor': 'Sentinel-2'}, {'variable': 'NDSI', 'sensor': 'Sentinel-2'}
	scd, smod = {'variable': 'SCD', 'sensor': 'Modis', 'metric': 'days'}, {'variable': 'SMOD', 'sensor': 'Modis', 'metric': 'melt'}
	scf = {'variable': 'SCF', 'sensor': 'Modis', 'metric': 'mean'}
	assert ok(ndsi, 'mean', ndvi) and ok(ndsi, 'max', ndvi) and ok(scf, 'mean', ndvi)
	assert not ok(ndvi, 'mean', ndvi)  # the variable of the left axis
	assert not ok(scd, 'mean', ndvi) and not ok(smod, 'mean', ndvi) and not ok(scf, 'max', ndvi)
	assert ok(scd, 'days', {'variable': 'SCD', 'sensor': 'Landsat'}) and not ok(ndsi, 'days', scd)
	assert not ok(ndsi, 'melt', smod)
	assert [t for _, t in dock.TEMPORAL if dock.temporal_ok(t, True)] == ['period', 'annual']
	assert [t for _, t in dock.TEMPORAL if dock.temporal_ok(t, False)] == ['period', 'annual', 'monthly']
	# the notes of the panel in the colours of the palette of the theme, not a fixed grey
	with open(os.path.join(ROOT, 'qgis', 'monitoreo_qgis', 'dock.py'), encoding='utf-8') as f:
		source = f.read()
	assert 'color: #444' not in source and 'color: #666' not in source and 'note_style(self.context)' in source


def test_the_three_states_of_the_water_filter(plugin, monkeypatch, tmp_path):
	"""The list Water of the pixel filters: the default of each analysis (the flags of each image, the permanent water
	in the burn severity), the flags or the permanent water of the JRC Global Surface Water, in the parameters only when
	chosen, and taken back from them for any analysis ('off' or false: the check box water unchecked)."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	assert panel.quality_args()['water'] is True and panel.quality_args(auto=True)['water'] == 'auto'
	panel.water_mode.setCurrentIndex(panel.water_mode.findData('permanent'))
	assert panel.quality_args()['water'] == 'permanent' == panel.quality_args(own=True, auto=True)['water']
	panel.water_mode.setCurrentIndex(panel.water_mode.findData('qa'))
	assert panel.quality_args()['water'] == 'qa' and panel.quality_args(auto=True)['water'] == 'auto'
	panel.water_mode.setCurrentIndex(panel.water_mode.findData('permanent'))
	panel.variable = _Combo([('NDWI · Sentinel-2', _row('NDWI', 'Sentinel-2'))])  # a profile keeps its water
	assert panel.quality_args(own=True, auto=True)['water'] == 'auto'
	panel.filters['water'].setChecked(False)
	assert panel.quality_args()['water'] is False  # unchecked: none, whatever the list says
	panel.filters['water'].setChecked(True)
	args = {'region': REGION, 'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2021-06-01', 'end': '2021-09-30'}
	for value, on, mode in (('qa', True, 'qa'), ('permanent', True, 'permanent'), ('off', False, True),
	                        (False, False, True), (True, True, True)):
		for analysis in ('map_layer', 'time_series'):
			_, fields, reports = plugin.dock.panel_fields(analysis, dict(args, quality={'water': value}))
			q = fields['quality']['value']['filters']
			assert (q['water'], q['water_mode'], reports) == (on, mode, []), (analysis, value)
			assert panel.put_quality(fields['quality']['value'], True, 'quality') == []
			assert panel.filters['water'].isChecked() is on and panel.water_mode.currentData() == mode


def test_the_chart_of_the_recovery_is_drawn_from_its_series(plugin, tmp_path):
	"""The window of the recovery draws its chart in the main thread of QGIS (results.recovery_chart) from the series
	that services.recovery_metrics returns: the affected area and, with a control, the control and their difference;
	None without values of the affected area."""
	pytest.importorskip('matplotlib')
	import datetime as dt
	from monitoreo import recovery
	ev = dt.date(2021, 7, 15)

	def series(name, drop):
		return [{'region': name, 'date': f'{y}-{m:02d}-01',
		         'value': 0.5 + 0.1 * m / 12 - (drop * max(0.0, 1 - ((y - 2021) * 12 + m - 7) / 24)
		                                         if (y, m) >= (2021, 7) else 0)}
		        for y in range(2017, 2025) for m in range(1, 13)]
	rows = series('affected', 0.3) + series('control', 0.0)
	res = {'series': rows, 'step': 'monthly', 'event': str(ev), 'reference_years': 3, 'equilibrium': 0.05,
	       'affected': 'affected', 'control': 'control', 'title': 'Recovery of NDVI'}
	path = plugin.results.recovery_chart(res, str(tmp_path / 'recovery.png'))
	assert path and os.path.getsize(path) > 10000
	m = recovery.of_series(rows[:96], 'monthly', ev)
	assert m['direction'] == 'decrease'
	assert plugin.results.recovery_chart(dict(res, affected='other'), str(tmp_path / 'x.png')) is None


def test_the_change_map_of_the_panel(plugin, monkeypatch, tmp_path, fake):
	"""The group Change map (LandTrendr) sends its filters to services.breaks_map, without those left empty, and takes
	them back; what the service would refuse is refused before Earth Engine."""
	panel = _panel(plugin, monkeypatch, tmp_path)
	panel.start = _Date('2001-01-01')
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'changes')
	assert analysis == 'breaks_map' and (args['metric'], args['direction'], args['sort']) == (
		'median', 'decrease', 'greatest') and not {'min_magnitude', 'max_duration', 'change_years'} & set(args)
	assert fields['change_min']['value'] is None and fields['change_segments']['value'] == 6
	panel.change_min, panel.change_duration = _Text('0,05'), _Spin(3)
	panel.change_first, panel.change_last = _Text('2005'), _Text('2020')
	panel.change_sort, panel.change_recovery = _Combo(plugin.dock.CHANGE_SORTS, 'newest'), _Spin(1.0)
	analysis, args, fields = _same_as_run(plugin, panel, fake, 'changes')
	assert (args['min_magnitude'], args['max_duration'], args['change_years'], args['sort'], args['recovery_threshold']) \
		== (0.05, 3, [2005, 2020], 'newest', 1.0)
	assert [fields[f]['value'] for f in ('change_min', 'change_duration', 'change_years', 'change_sort')] == [
		0.05, 3, [2005, 2020], 'newest']
	for name, bad, says in (('change_last', _Text(''), 'both or neither'), ('change_min', _Text('some'), 'Smallest change'),
	                        ('change_first', _Text('1990'), 'change_years'), ('start', _Date('2020-01-01'), 'at least 6')):
		good = getattr(panel, name)
		if name == 'change_first':
			panel.change_last = _Text('1995')
		setattr(panel, name, bad)
		assert panel.call_of('changes') is None and says in panel.messages.pop()[1], name
		setattr(panel, name, good)
		panel.change_last = _Text('2020')


def test_several_warnings_are_a_line_each(plugin):
	"""The warnings of a result in the message bar, which reads HTML: joined with a space, two of them read as one
	sentence («...give another control the control ring was...»)."""
	text = plugin.dock.warned_text
	assert text('Recovery of NDVI', ['the ring has 13 pixels']) == 'Recovery of NDVI: the ring has 13 pixels'
	assert text('Recovery of NDVI', ['give another control', 'p < 0.05']) == (
		'Recovery of NDVI:<br>• give another control<br>• p &lt; 0.05')


def test_the_anomalies_and_the_recovery_say_the_metric_they_take(plugin, monkeypatch, tmp_path):
	"""Their metric is chosen in the group Time series: each of both groups shows it, and follows it."""
	p = _panel(plugin, monkeypatch, tmp_path)
	p.anomaly_metric, p.recovery_metric = _Text(''), _Text('')
	p.show_series_metric()
	assert p.anomaly_metric.text() == p.recovery_metric.text() == 'Mean (from Time series)'
	p.ts_metric.setCurrentIndex(p.ts_metric.findData('p90'))
	p.show_series_metric()
	assert p.anomaly_metric.text() == p.recovery_metric.text() == 'Percentile 90 (from Time series)'
