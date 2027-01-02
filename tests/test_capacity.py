"""«Earth Engine capacity exceeded»: a request that is too heavy is split after one retry, not repeated whole, and the command line
says it in two lines, without a traceback (Earth Engine faked)."""

import ee
import numpy as np
import pytest

from monitoreo import classes, cli, grid, services, timeseries

BUSY = 'Earth Engine capacity exceeded.'


@pytest.fixture
def slept(monkeypatch):
	out = []
	monkeypatch.setattr(timeseries.time, 'sleep', out.append)
	return out


def _table(monkeypatch, most, calls):
	"""timeseries.table faked: Earth Engine has no capacity for more than MOST steps in a request."""
	def table(spec, regions, step, metric, stat, scale, steps, crs, **more):
		class FC:
			def getInfo(self):
				calls.append(list(steps))
				if len(steps) > most:
					raise ee.EEException(BUSY)
				return {'features': [{'properties': {'region': 'a', 'date': s, 'value': 1.0}} for s in steps]}
		return FC()
	monkeypatch.setattr(timeseries, 'table', table)


def test_a_series_without_capacity_is_split_after_one_retry(monkeypatch, slept):
	calls = []
	_table(monkeypatch, 3, calls)
	steps = list('abcdefghijk')
	rows = timeseries._fetch(None, None, 'annual', 'mean', 'mean', 30, steps, 'EPSG:32630')
	assert [r['date'] for r in rows] == steps  # all of them, in order and once
	assert calls[:3] == [steps, steps, steps[:5]] and set(slept) == {5}


def test_a_moment_of_overload_does_not_split(monkeypatch, slept):
	calls = []

	def table(*a, **k):
		class FC:
			def getInfo(self):
				calls.append(1)
				if len(calls) == 1:
					raise ee.EEException(BUSY)
				return {'features': [{'properties': {'date': s}} for s in a[6]]}
		return FC()
	monkeypatch.setattr(timeseries, 'table', table)
	assert len(timeseries._fetch(None, None, 'annual', 'mean', 'mean', 30, list('abcd'), 'EPSG:32630')) == 4
	assert len(calls) == 2 and slept == [5]


def test_one_step_without_capacity_ends_with_the_error(monkeypatch, slept):
	calls = []
	_table(monkeypatch, 0, calls)
	with pytest.raises(ee.EEException, match='capacity exceeded'):
		timeseries._fetch(None, None, 'annual', 'mean', 'mean', 30, list('abcd'), 'EPSG:32630')
	assert [len(c) for c in calls] == [4, 4, 2, 2, 1, 1, 1, 1] and slept == [5, 5, 5, 10, 20]


def test_the_steps_of_a_request_with_the_topographic_correction():
	of = timeseries.max_steps
	assert of({'quality': {'topographic': True}}, 'annual') == 5
	assert of({'quality': {'topographic': True}}, 'monthly') == 12
	assert of({'quality': {'topographic': False}}, 'annual') == of({}, 'annual') == of(None, 'annual') == timeseries.MAX_STEPS
	assert of({'quality': {'topographic': True}}, 'annual', {'spec': {}}) == timeseries.MAX_STEPS  # the reference goes whole
	assert set(timeseries.TOPOGRAPHIC_STEPS) == set(timeseries.STEPS)


def test_the_data_of_the_warnings_are_asked_without_the_correction():
	spec = {'index': 'NDVI', 'quality': {'topographic': True, 'clouds': True}}
	assert timeseries._uncorrected(spec)['quality'] == {'topographic': False, 'clouds': True}
	assert spec['quality']['topographic'] is True  # the spec of the values is not touched
	plain = {'index': 'NDVI', 'quality': {'clouds': True}}
	assert timeseries._uncorrected(plain) is plain


def test_the_area_by_class_of_many_steps_is_split(monkeypatch, slept):
	asked = []

	class Image:
		def __init__(self, bands=()):
			self.bands = list(bands)

		def __getattr__(self, name):
			return lambda *a, **k: self

		def rename(self, name):
			return Image([name])

		def reduceRegions(self, **k):
			bands = self.bands

			class FC:
				def getInfo(self):
					asked.append(len(bands))
					if len(bands) > 4:
						raise ee.EEException(BUSY)
					return {'features': [{'properties': {'name': 'a', **{b: float(b[1:b.index('c')]) for b in bands}}}]}
			return FC()

	class FakeImage:
		pixelArea = staticmethod(lambda: Image())
		cat = staticmethod(lambda bands: Image([b.bands[0] for b in bands]))

		def __new__(cls, x):
			return x
	monkeypatch.setattr(classes.ee, 'Image', FakeImage)
	monkeypatch.setattr(classes.ee, 'Reducer', type('R', (), {'sum': staticmethod(lambda: None)}))
	out = classes.hectares_steps([Image() for _ in range(5)], [1], None, 30, 'EPSG:32630')
	assert [o[0][1][1] for o in out] == [0, 1, 2, 3, 4]  # the hectares of each step in its place
	assert asked == [10, 10, 4, 6, 6, 2, 4]  # two bands a step: each request that fails, twice


def test_a_tile_without_capacity_is_split_after_one_retry(monkeypatch, slept):
	sizes = []

	def pixels(asked):
		size = asked['grid']['dimensions']
		sizes.append(size['width'])
		if size['width'] > 128:
			raise ee.EEException(BUSY)
		out = np.zeros((size['height'], size['width']), dtype=[('value', 'f4')])
		out['value'] = asked['grid']['affineTransform']['translateX']
		return out
	monkeypatch.setattr(ee.data, 'computePixels', pixels)
	out = grid._compute(None, grid.Grid('EPSG:32630', 1, 0, 256, 256, 256), (0, 0, 256, 256))
	assert sizes == [256, 256, 128, 128, 128, 128] and out[0, 0, 0] == 0 and out[0, 255, 255] == 128


@pytest.mark.parametrize('message, options, second', [
	(BUSY, ['--topographic-correction'], 'the same without --topographic-correction, or a shorter period (--start, --end)'),
	(BUSY, [], 'ask for less: a shorter period (--start, --end)'),
	('User memory limit exceeded.', [], 'ask for less: a shorter period (--start, --end)'),
	('Quota exceeded for the month.', [], 'try again later, or with your own Earth Engine project (--project'),
	("Band pattern 'sur_refl_500m' did not match.", [], 'see monitoreo trend --help')])
def test_the_command_line_says_an_error_of_earth_engine_in_two_lines(monkeypatch, message, options, second):
	def fails(*a, **k):
		raise ee.EEException(message)
	monkeypatch.setattr(services, 'init', lambda *a, **k: None)
	monkeypatch.setattr(services, 'trend_table', fails)
	with pytest.raises(SystemExit) as e:
		cli.main(['trend', 'NDVI', '--sensor', 'Landsat', '--region', '{"wdpa_id": 151315}', '--start', '1985-01-01', '--end',
		          '2025-12-31', '--step', 'annual', *options])
	lines = str(e.value).split('\n')
	assert len(lines) == 2 and lines[0].startswith('ERROR: ') and message.rstrip('.') in lines[0] and second in lines[1]
	assert ('--topographic-correction' in lines[1]) == bool(options)
	assert ('try again' in lines[1]) == ('capacity' in message or 'Quota' in message)


def test_an_error_of_the_code_keeps_its_traceback(monkeypatch):
	def fails(*a, **k):
		raise TypeError('a bug')
	monkeypatch.setattr(services, 'init', lambda *a, **k: None)
	monkeypatch.setattr(services, 'trend_table', fails)
	with pytest.raises(TypeError):
		cli.main(['trend', 'NDVI', '--sensor', 'Landsat', '--region', '{"wdpa_id": 151315}', '--start', '1985-01-01', '--end',
		          '2025-12-31', '--step', 'annual'])


def test_breaks_map_says_an_increase(monkeypatch, capsys):
	"""«pixels with an increase», and «a decrease»."""
	for direction, text in (('increase', 'with an increase'), ('decrease', 'with a decrease')):
		monkeypatch.setattr(services, 'init', lambda *a, **k: None)
		monkeypatch.setattr(services, 'breaks_map', lambda *a, **k: {
			'direction': direction, 'title': 't', 'file': 'f.tif', 'bands': ['year'],
			'summary': {'pixels': 0, 'modelled': 10, 'years': {}}})
		cli.main(['breaks-map', 'NDVI', '--sensor', 'Landsat', '--region', '{"wdpa_id": 151315}', '--start', '1985-01-01',
		          '--end', '2025-12-31', '--direction', direction, '--out', 'f.tif'])
		assert text in capsys.readouterr().out
