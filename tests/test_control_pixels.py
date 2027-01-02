"""The control ring at the scale of the analysis (its pixels, its gap), the other fires of EFFIS inside it, and the
recovery with a tiny impact or a short reference, without Earth Engine (daily check of 28 December 2026, findings 5 to 7).
The tests marked ee compute the fire of Sierra Bermeja (2021) with MODIS."""
import datetime as dt
import json
import os
import warnings

import numpy as np
import pytest

from monitoreo import assistant, cli, control, coverage, perimeters, recovery, services, timeseries, warnings_es

FIRE = {'effis_id': 55350}
OTHER = {'effis_id': 203085, 'firedate': '2022-06-08', 'area_ha': 5042.0}


def _caught(caught, kind):
	return [str(w.message) for w in caught if issubclass(w.category, kind)]


def _es(text):
	out = warnings_es.spanish(text)
	assert out, text
	return out


# The pixels at the scale of the analysis ---------------------------------------------------------------------------

def test_the_texts_of_few_pixels_and_of_the_gap():
	rows = [{'region': 'affected', 'n_pixels': 400}, {'region': 'control', 'n_pixels': 13},
	        {'region': 'control', 'n_pixels': None}]
	assert control.pixels(rows) == 13 and control.pixels(rows[:1]) == 0
	assert control.pixels_text(control.MIN_PIXELS, 500, 150, 1500) is None
	better = {'gap': 500, 'width': 5000.0, 'pixels': 53}
	few = control.pixels_text(13, 500, 150, 1500, better)
	assert 'has 13 pixels of 500 m (fewer than 30)' in few and 'gap 500 and width 5000 (about 53 pixels)' in few
	assert 'tiene 13 píxeles de 500 m' in _es(few) and 'gap 500 y width 5000 (unos 53 píxeles)' in _es(few)
	none = control.pixels_text(0, 500, 1000, 1500)
	assert 'has no pixel of 500 m with data' in none and 'no ring of up to 20000 m' in none
	assert 'no tiene ningún píxel' in _es(none) and 'hasta 20000 m' in _es(none)
	assert control.gap_warning(500, 500) is None and control.gap_warning(150, 30) is None
	gap = control.gap_warning(150, 500)
	assert 'mix' in gap and 'gap of 500 m or more' in gap and '500 m o más' in _es(gap)


@pytest.fixture
def fake_ring(monkeypatch):
	"""services._ring without Earth Engine: a ring of PIXELS (a list: the first one) pixels of 500 m of the control."""
	got = {'pixels': 13, 'better': {'gap': 500.0, 'width': 5000.0, 'pixels': 53}, 'asked': []}
	monkeypatch.setattr(services, '_ring', lambda region, ring, where=None, period=None: (
		{'geojson': {}}, [], {'gap': control.check(ring)['gap'], 'width': control.check(ring)['width'], 'ha': {}, 'match': {},
		                      'balance': {}, 'fires': [], 'excluded': [], 'strata': {'elevation_step': 100}}))
	monkeypatch.setattr(services.areas, 'region', lambda r: type('FC', (), {'geometry': lambda self: None})())

	def better(region, info, ring, where, period, scale, count):
		got['asked'].append((region, scale))
		return got['better']
	monkeypatch.setattr(services, '_better_ring', better)
	noise = np.random.default_rng(1).normal(0, 0.1, 40)

	def series(spec, regions, step, metric, stat, scale, progress=None, **kw):
		rows = []
		for i, y in enumerate(range(2010, 2026)):
			for k, name in enumerate(('affected', 'control')):
				n = 400 if name == 'affected' else got['pixels']
				rows.append({'region': name, 'date': f'{y}-01-01', 'n_images': 46, 'n_pixels': n, 'coverage': 1,
				             'value': (15 + noise[2 * i + k] - (5 if y == 2022 and not k else 0)) if n else None})
		return rows, float(scale or 500)
	monkeypatch.setattr(timeseries, 'series', series)
	return got


def _run(tool, **kw):
	args = dict(start='2010-01-01', end='2025-12-31', step='annual', metric='mean', ring=True, **kw)
	with warnings.catch_warnings(record=True) as caught:
		warnings.simplefilter('always')
		if tool == 'recovery_metrics':
			args['event'] = '2021-09-08'
		return getattr(services, tool)(FIRE, 'ET', 'Modis', **args), caught


@pytest.mark.parametrize('tool', ['time_series', 'recovery_metrics'])
def test_a_ring_of_few_pixels_warns_and_an_empty_one_stops(fake_ring, tool):
	res, caught = _run(tool)
	few, gap = _caught(caught, coverage.ControlPixelsWarning)
	assert '13 pixels of 500 m' in few and 'width 5000' in few and 'smaller than the pixel' in gap
	assert res['ring']['pixels'] == 13 and res['ring']['scale'] == 500
	assert fake_ring['asked'] == [(FIRE, 500.0)]  # the affected area, not both
	fake_ring['pixels'] = 0  # an empty series with exit code 0, until package 0.3.170
	with pytest.raises(ValueError, match='no pixel of 500 m with data.+gap 500 and width 5000'):
		_run(tool)
	fake_ring['pixels'] = 60
	fake_ring['asked'].clear()
	_, caught = _run(tool)
	assert len(_caught(caught, coverage.ControlPixelsWarning)) == 1 and not fake_ring['asked']  # the gap alone


def test_a_scale_of_30_m_is_not_proposed_for_modis(fake_ring):
	_, caught = _run('time_series')
	text, = [t for t in _caught(caught, coverage.ControlBalanceWarning) if 'mixes several' in t]
	assert 'widen the ring' in text and 'give a scale of 30 m' not in text and 'data are of 500 m' in text
	assert 'ensancha el anillo' in _es(text)
	with pytest.warns(coverage.ControlBalanceWarning, match='give a scale of 30 m') as got:  # Landsat at a coarse scale
		services._strata_scale({'strata': {'elevation_step': 100}}, 200, 30.0)
	assert 'da una escala de 30 m' in _es(str(got[0].message))


def test_repeated_pixels_of_modis_are_not_more_pixels(fake_ring):
	"""A scale of 30 m repeats the pixels of 500 m: 3600 of them are 13 of the data, with the same warnings."""
	fake_ring['pixels'] = 3600
	res, caught = _run('time_series', scale=30)
	few, gap = _caught(caught, coverage.ControlPixelsWarning)
	assert '13 pixels of 500 m' in few and 'smaller than the pixel (500 m)' in gap and res['ring']['scale'] == 500
	assert any('mixes several' in t for t in _caught(caught, coverage.ControlBalanceWarning))


def test_without_any_width_that_works_no_other_width_is_advised(fake_ring):
	fake_ring['better'] = None
	_, caught = _run('time_series')
	few, = _caught(caught, coverage.ControlPixelsWarning)
	assert 'no ring of up to 20000 m' in few and not _caught(caught, coverage.ControlBalanceWarning)
	fake_ring['better'] = control.UNKNOWN
	_, caught = _run('time_series')
	few = _caught(caught, coverage.ControlPixelsWarning)[0]
	assert 'could not be looked for' in few and 'no ring of up to' not in few and 'no se pudo buscar' in _es(few)


@pytest.fixture
def rings(monkeypatch):
	"""services._better_ring with the pixels of each width in HAVE (an exception: raised), and the rings that it tries."""
	got = {'have': {2000: services.EmptyRing('empty'), 3000: 0, 4000: 28, 5000: 53, 6000: 187, 8000: 90}, 'tried': [],
	       'ha': 1e6}

	def zones(region, opts):
		got['tried'].append((opts['gap'], opts['width'], opts['exclude']))
		if isinstance(got['have'][opts['width']], Exception):
			raise got['have'][opts['width']]
		return opts, [], {'affected': 1.0, 'control': got['ha']}
	monkeypatch.setattr(services, '_zones', zones)
	monkeypatch.setattr(services, '_matched', lambda region, fc, *a: ([], {}, None, [], []))

	def run(scale=500, width=1500.0):
		got['tried'].clear()
		return services._better_ring(FIRE, {'gap': 150.0, 'width': width, 'excluded': [OTHER]}, {'exclude': 'effis'}, None, None,
		                             scale, lambda fc, where: got['have'][fc['width']])
	got['run'] = run
	return got


def test_the_wider_ring_is_the_narrowest_one_tried_with_enough_pixels(rings):
	"""The pixels do not grow with the width (the strata keep another share of each ring): each one is counted."""
	assert rings['run'](463.3) == {'gap': 500, 'width': 5000.0, 'pixels': 53}
	assert {t[0] for t in rings['tried']} == {500} and all(t[2] == {'effis_id': [203085]} for t in rings['tried'])
	assert max(t[1] for t in rings['tried']) <= 8000  # three at a time: up to the group of the first one
	rings['have'].update({w: 0 for w in control.WIDTHS})
	assert rings['run']() is None


def test_a_width_that_could_not_be_tried_is_not_one_without_pixels(rings, monkeypatch):
	for error in (ConnectionError('x'), TimeoutError('x'), services.ee.EEException('Too many concurrent aggregations')):
		rings['have'].update({w: error for w in control.WIDTHS})  # an error does not end the analysis
		assert rings['run']() == control.UNKNOWN
	rings['have'].update({w: 0 for w in control.WIDTHS})
	assert rings['run'](width=25000.0) == control.UNKNOWN and not rings['tried']  # none to try
	monkeypatch.setattr(services, 'BETTER_SECONDS', -1)
	assert rings['run']() == control.UNKNOWN and not rings['tried']


def test_a_ring_of_less_land_than_30_pixels_is_not_counted(rings):
	rings['have'].update({w: 99 for w in control.WIDTHS})
	rings['ha'] = 30 * 11132 ** 2 / 1e4 - 1
	assert rings['run'](11132) is None


# The other fires ---------------------------------------------------------------------------------------------------

def test_exclude_effis_and_the_text_of_the_fires():
	assert control.check({'exclude': ' EFFIS '})['exclude'] == 'effis' and control.check({'exclude': False})['exclude'] is None
	with pytest.raises(ValueError, match='exclude is a region'):
		control.check({'exclude': '203085'})
	assert control.fires_text([], []) is None
	text = control.fires_text([OTHER], [])
	assert text.startswith('1 other fire of EFFIS of the period inside the control ring: 203085 (2022-06-08, 5,042 ha);')
	assert text.endswith('leave them out with exclude {"effis_id": [203085]}')
	assert _es(text).startswith('1 incendio más de EFFIS del periodo dentro del anillo de control: 203085 (2022-06-08, 5\xa0042 ha)')
	assert _es(text).endswith('exclúyelo con exclude {"effis_id": [203085]}')
	more = control.fires_text([OTHER], [], {'effis_id': 7})  # those already left out go on
	assert more.endswith('exclude {"effis_id": [7, 203085]}') and json.loads(more.rsplit('exclude ', 1)[1])
	assert 'with those of exclude: {"effis_id": [203085]}' in control.fires_text([OTHER], [], {'file': 'x.gpkg'})
	assert '{"effis_id": [203085]}' in _es(control.fires_text([OTHER], [], {'file': 'x.gpkg'}))
	many = control.fires_text([dict(OTHER, effis_id=i) for i in range(1, 13)], [], None, 'of any year')
	assert many.startswith('12 other fires of EFFIS of any year inside') and ' and 2 more;' in many and '11, 12]' in many
	assert 'y 2 más' in _es(many) and 'de cualquier año' in _es(many)
	out = control.fires_text([], [OTHER])
	assert out == '1 other fire of EFFIS of the period left out of the control ring: 203085 (2022-06-08, 5,042 ha)'
	assert 'fuera del anillo de control' in _es(out)


@pytest.fixture
def ring_of_effis(monkeypatch):
	"""services._ring with the answers of Earth Engine and EFFIS faked: a square ring and the fires that touch it."""
	got = {'found': [dict(OTHER), dict(OTHER, effis_id=55350)], 'zones': [], 'asked': []}
	square = {'type': 'Polygon', 'coordinates': [[[-5.3, 36.4], [-5.1, 36.4], [-5.1, 36.6], [-5.3, 36.6], [-5.3, 36.4]]]}

	def zones(region, opts):
		got['zones'].append(opts['exclude'])
		return None, [{'properties': {'name': n}, 'geometry': square} for n in control.NAMES], {'affected': 1.0, 'control': 2.0}

	def find(*args, notes=None):
		got['asked'].append(args)
		if notes is not None and str(args[3]) < '2016' and got.get('down'):
			notes.append({'since': 2016, 'text': 'x'})
		if isinstance(got['found'], Exception):
			raise got['found']
		return got['found']
	monkeypatch.setattr(services, '_zones', zones)
	monkeypatch.setattr(services, '_matched', lambda *a: ([], {}, None, [], []))
	monkeypatch.setattr(services, '_balance_stats', lambda *a: {})
	monkeypatch.setattr(perimeters, 'find_burnt_areas', find)
	monkeypatch.setattr(services.areas, 'region', lambda region: None)
	return got


def _fires_of(ring, region=FIRE):
	with warnings.catch_warnings(record=True) as caught:
		warnings.simplefilter('always')
		info = services._ring(region, ring, None, ('2016-01-01', '2025-12-31'))[2]
	return info, _caught(caught, coverage.ControlFiresWarning)


def test_the_other_fires_inside_the_ring(ring_of_effis):
	info, texts = _fires_of(True)
	assert info['fires'] == [OTHER] and info['excluded'] == [] and len(texts) == 1 and '203085' in texts[0]
	bounds, geometry, country, start, end = ring_of_effis['asked'][0][:5]
	assert bounds == [-5.3, 36.4, -5.1, 36.6] and geometry['type'] == 'Polygon' and country is None
	assert (start, end) == ('2016-01-01', '2025-12-31') and ring_of_effis['zones'] == [None]
	info, texts = _fires_of({'exclude': {'effis_id': [203085]}})  # already left out
	assert info['fires'] == [] and texts == []
	info, texts = _fires_of(True, {'wdpa_id': 1})  # not a burnt area of EFFIS: EFFIS is not asked
	assert texts == [] and len(ring_of_effis['asked']) == 2


def test_exclude_effis_leaves_them_out_and_says_so(ring_of_effis):
	info, texts = _fires_of({'exclude': 'effis'})
	assert ring_of_effis['zones'] == [None, {'effis_id': [203085]}]
	assert info['excluded'] == [OTHER] and info['fires'] == [] and 'left out of the control ring: 203085' in texts[0]
	with pytest.raises(ValueError, match='needs the affected area as a burnt area of EFFIS'):
		_fires_of({'exclude': 'effis'}, {'wdpa_id': 1})


def test_without_an_answer_of_effis_the_ring_goes_on(ring_of_effis):
	ring_of_effis['found'] = ValueError('cannot download https://maps.effis.emergency.copernicus.eu/effis: timeout')
	info, texts = _fires_of({'exclude': 'effis'})
	assert info['fires'] == info['excluded'] == [] and 'it is not known whether other fires' in texts[0]
	assert 'EFFIS no ha contestado' in _es(texts[0])


def test_without_the_perimeters_of_the_other_fires_the_ring_keeps_them_and_says_so(ring_of_effis, monkeypatch):
	"""The search of EFFIS answers and the server of its perimeters does not: the analysis goes on."""
	def fail(region):
		raise ValueError('cannot download https://api.effis.emergency.copernicus.eu/x: timeout')
	monkeypatch.setattr(services.areas, 'region', fail)
	info, texts = _fires_of({'exclude': 'effis'})
	assert info['fires'] == [OTHER] and info['excluded'] == [] and ring_of_effis['zones'] == [None]
	assert 'were not left out' in texts[0] and 'inside the control ring: 203085' in texts[1]
	assert 'no se han excluido' in _es(texts[0])


def test_the_fires_before_the_first_year_of_effis_are_said_not_to_be_looked_for(ring_of_effis):
	"""EFFIS has burnt areas since 2000, whatever the service that gives them; since 2016 if that of the earlier ones fails."""
	assert control.EFFIS_SINCE == perimeters.FIRST_YEAR
	assert control.effis_since_text('2000-01-01') is None and control.effis_since_text('2010-01-01', 2016)
	for start, down, since in (('1995-01-01', False, 2000), ('2010-01-01', False, None), ('2010-01-01', True, 2016)):
		ring_of_effis['down'] = down
		with warnings.catch_warnings(record=True) as caught:
			warnings.simplefilter('always')
			services._ring(FIRE, True, None, (start, '2025-12-31'))
		texts = [t for t in _caught(caught, coverage.ControlFiresWarning) if 'only has the burnt areas since' in t]
		assert len(texts) == (1 if since else 0), (start, down)
		assert not since or (f'since {since}' in texts[0] and f'desde {since}' in _es(texts[0]))


def test_the_assistant_leaves_out_the_other_fires_by_itself():
	tools = [{'type': 'function', 'function': {'name': n, 'parameters': {'properties': {'region': {'type': 'object'}, 'ring': {
		'anyOf': [{'type': 'boolean'}, {'type': 'object'}]}}}}} for n in assistant.RINGED]
	for name in assistant.RINGED:
		def ring(value, region=FIRE):
			return assistant.fix_args(name, {'region': region, 'ring': value}, tools).get('ring')
		assert ring(True) == {'exclude': 'effis'} and ring({'width': 6000}) == {'width': 6000, 'exclude': 'effis'}
		assert ring('{"width": 6000}', json.dumps(FIRE)) == {'width': 6000, 'exclude': 'effis'}
		assert ring({'exclude': {'effis_id': 7}}) == {'exclude': {'effis_id': 7}} and ring({'exclude': False}) == {'exclude': False}
		assert ring(True, {'wdpa_id': 1}) is True and not ring(False)
	ring_tool = [{'type': 'function', 'function': {'name': 'control_ring', 'parameters': {'properties': {
		'region': {'type': 'object'}, 'exclude': {'type': 'object'}}}}}]
	assert assistant.fix_args('control_ring', {'region': FIRE}, ring_tool)['exclude'] == 'effis'
	assert 'exclude' not in assistant.fix_args('control_ring', {'region': {'wdpa_id': 1}}, ring_tool)


def test_the_command_line_takes_effis(monkeypatch, capsys):
	got = {}

	def control_ring(region, gap, width, exclude, *a, **k):
		got['exclude'] = exclude
		raise ValueError('enough')
	monkeypatch.setattr(services, 'control_ring', control_ring)
	monkeypatch.setattr(services, 'init', lambda *a, **k: None)
	for text, value in (('effis', 'effis'), ('{"effis_id": [1]}', {'effis_id': [1]})):
		with pytest.raises(SystemExit):
			cli.main(['ring', '--region', json.dumps(FIRE), '--exclude', text, '--out', 'x.gpkg'])
		assert got.pop('exclude') == value
	with pytest.raises(SystemExit, match='--exclude is not valid JSON'):
		cli.main(['ring', '--region', json.dumps(FIRE), '--exclude', 'other', '--out', 'x.gpkg'])
	assert cli._exclude('effis') == 'effis' and cli._exclude(None) is None


# The recovery ------------------------------------------------------------------------------------------------------

def _annual(values, first=2016):
	return [{'date': f'{first + i}-01-01', 'value': v} for i, v in enumerate(values)]


def test_no_share_recovered_from_an_impact_within_1_mad():
	event = dt.date(2021, 9, 8)
	# the reference 2018-2020: median 100, MAD 1; the control falls 0.1 in 2022 and ends 1 above: it had «1100 %»
	m = recovery.of_series(_annual([99, 101, 100, 99, 101, 100, 99.9, 100.5, 101]), 'annual', event)
	assert m['impact'] == pytest.approx(-0.1) and m['recovered_pct'] is None
	assert any('within 1 MAD' in n for n in m['notes'])
	m = recovery.of_series(_annual([99, 101, 100, 99, 101, 100, 50, 60, 75]), 'annual', event)
	assert m['recovered_pct'] == 50.0 and not any('within 1 MAD' in n for n in m['notes'])
	# the same on each pixel (recovery_map)
	stack = np.array([[99, 101, 100, 99, 101, 100, 99.9, 100.5, 101], [99, 101, 100, 99, 101, 100, 50, 60, 75]], float)
	got = recovery.pixel_metrics(stack.T[:, None, :], list(range(2016, 2025)), event)['recovered_pct'][0]
	assert np.isnan(got[0]) and got[1] == 50.0


def test_recovery_metrics_warns_of_a_short_reference(fake_ring):
	_, caught = _run('recovery_metrics')
	text, = _caught(caught, coverage.RecoveryReferenceWarning)
	assert text.startswith('a reference of 3 years') and '28 %' in text and 'series' in text and 'impact_mad' in text
	assert 'una serie sin ningún cambio' in _es(text) and 'impact_mad' in _es(text)
	assert 'and ring to' not in text and 'y ring para' not in _es(text)  # it has one
	assert 'y ring para' in _es(services._short_reference(3, 'annual')) and 'y placebo' in _es(services._short_reference(3, 'monthly'))
	assert 'placebo' not in services._short_reference(3, 'monthly', placebo=True)
	_, caught = _run('recovery_metrics', reference_years=5)
	assert not _caught(caught, coverage.RecoveryReferenceWarning)
	monthly = services._short_reference(1, 'monthly')
	assert '%' not in monthly and monthly.startswith('a reference of 1 year:')  # the shares are of one value a year
	assert _es(monthly).startswith('una referencia de 1 año:')
	assert 'un píxel sin ningún cambio' in _es(services._short_reference(3))


# In Earth Engine ---------------------------------------------------------------------------------------------------

@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_ring_of_sierra_bermeja_with_modis():
	"""The fire of 2021 with the ET of MODIS: the default ring without the other fires has 13 pixels of 500 m, the ring
	proposed has as many as it says, and one of 1500 m from 1000 m, none."""
	services.init()
	args = dict(variable='ET', sensor='Modis', start='2015-01-01', end='2025-12-31', event='2021-09-08', step='annual')
	with warnings.catch_warnings(record=True) as caught:
		warnings.simplefilter('always')
		res = services.recovery_metrics(FIRE, ring={'exclude': 'effis'}, **args)
	assert 203085 in [f['effis_id'] for f in res['ring']['excluded']] and res['ring']['pixels'] < control.MIN_PIXELS
	text = next(t for t in _caught(caught, coverage.ControlPixelsWarning) if 'give a wider ring' in t)
	gap, width, n = (int(x) for x in __import__('re').search(r'gap (\d+) and width (\d+) \(about (\d+) pixels', text).groups())
	wide = services.recovery_metrics(FIRE, ring={'gap': gap, 'width': width, 'exclude': 'effis'}, **args)
	assert wide['ring']['pixels'] >= control.MIN_PIXELS and abs(wide['ring']['pixels'] - n) < 0.2 * n
	with pytest.raises(ValueError, match='no pixel of 500 m with data'):
		services.recovery_metrics(FIRE, ring={'gap': 1000, 'width': 1500, 'exclude': {'effis_id': 203085}}, **args)


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_map_of_the_recovery_counts_the_pixels_of_its_grid(tmp_path):
	"""The pixels counted before the download are those of the null distribution, and with a few of them there is no
	beyond_null: it was 1 on every pixel, from a single pixel of the control."""
	services.init()
	args = dict(variable='ET', sensor='Modis', start='2016-01-01', end='2025-12-31', event='2021-09-08', metric='sum')
	with warnings.catch_warnings(record=True) as caught:
		warnings.simplefilter('always')
		res = services.recovery_map(FIRE, ring={'exclude': 'effis'}, path=str(tmp_path / 'few.tif'), **args)
	assert res['ring']['pixels'] == res['summary']['null']['pixels'] < control.MIN_PIXELS
	assert res['summary']['beyond_null_share'] is None
	texts = _caught(caught, coverage.ControlPixelsWarning)
	assert any('too few for its distribution' in t for t in texts)
	gap, width = (int(x) for x in __import__('re').search(r'gap (\d+) and width (\d+) ', ' '.join(texts)).groups())
	wide = services.recovery_map(FIRE, ring={'gap': gap, 'width': width, 'exclude': 'effis'}, path=str(tmp_path / 'wide.tif'), **args)
	assert wide['summary']['null']['pixels'] >= control.MIN_PIXELS and wide['summary']['beyond_null_share'] is not None
