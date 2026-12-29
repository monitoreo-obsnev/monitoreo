"""The trend on each pixel with deseasonalize (trends._deseasonalized_images): the value of each year of each pixel as
trends.deseasonalized_years computes it for a region, without Earth Engine (a fake ee of NumPy arrays, NaN where
masked), and its refusals before Earth Engine in every tool."""
import math
import warnings

import numpy as np
import pytest

from monitoreo import composite, trends


class Image:
	"""An image of a band as Earth Engine handles it: NaN where it is masked."""

	def __init__(self, a):
		self.a = np.asarray(a, dtype=float)

	def _other(self, o):
		return o.a if isinstance(o, Image) else o

	def rename(self, *_):
		return self

	def toDouble(self):
		return self

	def subtract(self, o):
		return Image(self.a - self._other(o))

	def add(self, o):
		return Image(self.a + self._other(o))

	def divide(self, o):
		return Image(self.a / self._other(o))

	def ceil(self):
		return Image(np.ceil(self.a))

	def gte(self, o):
		out = (self.a >= self._other(o)).astype(float)
		return Image(np.where(np.isnan(self.a), np.nan, out))

	def updateMask(self, m):
		return Image(np.where(np.isnan(m.a) | (m.a == 0), np.nan, self.a))


class ImageCollection:
	def __init__(self, images):
		self.images = images

	@classmethod
	def fromImages(cls, images):
		return cls(list(images))

	def _stack(self):
		return np.stack([i.a for i in self.images])

	def mean(self):
		with warnings.catch_warnings():  # a pixel without any value: NaN, masked
			warnings.simplefilter('ignore', RuntimeWarning)
			return Image(np.nanmean(self._stack(), axis=0))

	def count(self):
		return Image(np.sum(~np.isnan(self._stack()), axis=0).astype(float))


class FakeEE:
	ImageCollection = ImageCollection


def _months(years, rng, gaps):
	"""{(year, month): array of 3 pixels}: a seasonal cycle, a trend and noise, NaN in a share GAPS of them, and the
	third pixel without any value in some months."""
	out = {}
	for y in years:
		for m in range(1, 13):
			v = 0.4 + 0.2 * math.sin(2 * math.pi * m / 12) + 0.01 * (y - years[0]) + rng.normal(0, 0.02, 3)
			v[rng.random(3) < gaps] = np.nan
			if m in (1, 2, 12):  # the snow: no value in winter on the third pixel
				v[2] = np.nan
			out[(y, m)] = v
	return out


def _fake(monkeypatch, values):
	monkeypatch.setattr(trends, 'ee', FakeEE)
	monkeypatch.setattr(trends.variables, 'collection', lambda spec, region, res: 'col')
	monkeypatch.setattr(trends.coverage, 'least_of_map', lambda spec, a, b: None)  # data without a calendar
	monkeypatch.setattr(composite, 'reduce_span',
	                    lambda col, metric, a, b: Image(values[(int(a[:4]), int(a[5:7]))]))


@pytest.mark.parametrize('seed', range(4))
def test_each_pixel_as_the_years_of_a_region(seed, monkeypatch):
	rng = np.random.default_rng(seed)
	years = list(range(2010, 2018))
	values = _months(years, rng, gaps=0.3)
	_fake(monkeypatch, values)
	spec = {'period': ('2010-01-01', '2017-12-31'), 'season': None}
	got = dict(trends._deseasonalized_images(spec, None, 30, 'mean'))
	assert sorted(got) == years
	for px in range(3):
		monthly = [{'region': 'r', 'part': m, 'year': y, 'value': float(v[px])} for (y, m), v in values.items()
		           if not np.isnan(v[px])]
		want = {r['year']: r['value'] for r in trends.deseasonalized_years(monthly)}
		for y in years:
			value = got[y].a[px]
			if y in want:
				assert value == pytest.approx(want[y], abs=1e-12), (px, y)
			else:
				assert np.isnan(value), (px, y)


def test_a_year_without_half_its_months_has_no_value(monkeypatch):
	years = [2010, 2011, 2012]
	values = {(y, m): np.array([1.0 + m / 100]) for y in years for m in range(1, 13)}
	for m in range(1, 8):  # 2011: 5 months of 12, fewer than 6
		values[(2011, m)] = np.array([np.nan])
	_fake(monkeypatch, values)
	got = dict(trends._deseasonalized_images({'period': ('2010-01-01', '2012-12-31'), 'season': None}, None, 30,
	                                         'mean'))
	assert np.isnan(got[2011].a[0]) and got[2010].a[0] == pytest.approx(1.065)


def test_only_annual(monkeypatch):
	from monitoreo import services
	with pytest.raises(ValueError, match="deseasonalize is for step 'annual'"):
		trends.check_deseasonalize(True, 'monthly')
	trends.check_deseasonalize(False, 'monthly')
	monkeypatch.setattr(services, 'make_spec', lambda *a, **k: pytest.fail('before the data'))
	for call in (lambda: services.trend_map({'wdpa_id': 1}, 'NDVI', 'Modis', '2001-01-01', '2020-12-31', 'monthly', 1,
	                                        deseasonalize=True),
	             lambda: services.download_trend({'wdpa_id': 1}, 'NDVI', 'Modis', '2001-01-01', '2020-12-31', 'monthly',
	                                             1, deseasonalize=True)):
		with pytest.raises(ValueError, match="deseasonalize is for step 'annual'"):
			call()


def test_the_melt_out_day_is_refused(monkeypatch):
	_fake(monkeypatch, {})
	with pytest.raises(ValueError):
		trends._deseasonalized_images({'period': ('2010-01-01', '2012-12-31'), 'season': None}, None, 30, 'melt')


def test_the_tools_pass_it(capsys):
	"""The MCP server, the command line and the R package give deseasonalize to the maps of the trend."""
	import inspect
	from pathlib import Path
	from monitoreo import cli, mcp_server
	for name in ('trend_map', 'download_trend'):
		assert 'deseasonalize' in inspect.signature(getattr(mcp_server, name)).parameters
	with pytest.raises(SystemExit):
		cli.main(['trend-map', '--help'])
	assert '--deseasonalize' in capsys.readouterr().out
	r = (Path(__file__).parents[1] / 'r' / 'monitoreo' / 'R' / 'monitoreo.R').read_text(encoding='utf-8')
	for name in ('mo_trend_map', 'mo_download_trend'):
		body = r[r.index(f'{name} <- function'):]
		body = body[:body.index('\n}\n')]
		assert 'deseasonalize = FALSE' in body and 'deseasonalize = deseasonalize' in body
