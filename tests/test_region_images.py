"""The images of each region (n_images) when there are several in the same call (issue 590): a place and its control 60 km
away had both the images of the two together. In Python and in gee/core.js, without Earth Engine, and at the end with it."""

import datetime as dt
import json
import os
import shutil
import warnings

import ee
import pytest

from monitoreo import classes, composite, coverage, services, variable
from test_gaps import _app

TODAY = dt.date(2027, 1, 1)


# An Earth Engine of numbers: the dates of the images of each region --------------------------------------------------

class Array:
	def __init__(self, xs):
		self.xs = list(xs)

	def _with(self, f, o):
		return Array(int(f(x, y)) for x, y in zip(self.xs, o.xs if isinstance(o, Array) else [o] * len(self.xs)))

	def gte(self, o):
		return self._with(lambda x, y: x >= y, o)

	def gt(self, o):
		return self._with(lambda x, y: x > y, o)

	def lt(self, o):
		return self._with(lambda x, y: x < y, o)

	def And(self, o):
		return self._with(lambda x, y: x and y, o)

	def reduce(self, reducer, axes):
		return Array([sum(self.xs)])

	def get(self, at):
		return self

	def toInt(self):
		return int(self.xs[0])


def _ms(day):
	return (dt.date.fromisoformat(str(day)[:10]) - dt.date(1970, 1, 1)).days * 86400000


class List(list):
	def cat(self, other):
		return List(self + list(other))


class Images:
	"""The images (first day, day after the last) of a collection."""

	def __init__(self, images):
		self.images = images

	def filterDate(self, a, b):
		return Images([i for i in self.images if _ms(a) <= _ms(i[0]) < _ms(b)])

	def aggregate_array(self, name):
		return [_ms(i[0 if name == 'system:time_start' else 1]) for i in self.images]


class FakeEE:
	List, Array = List, Array

	class Date:
		def __init__(self, day):
			self.day = day

		def millis(self):
			return _ms(self.day)

	class Reducer:
		sum = staticmethod(lambda: 'sum')


IMAGES = {'place': ['1969-07-20', '2017-07-01', '2017-07-31', '2017-08-10', '2018-07-05'], 'control': ['2017-09-30', '2018-07-01'],
          'sea': []}
STEPS = [('1969-01-01', '1971-01-01'), ('2017-07-01', '2017-10-01'), ('2018-07-01', '2018-10-01')]


@pytest.fixture
def numbers(monkeypatch):
	monkeypatch.setattr(variable, 'ee', FakeEE)
	# (the collection of several regions: the images of any of them)
	monkeypatch.setattr(variable, 'collection', lambda spec, region, res: Images(
		sorted((d, None) for r in region.split('+') for d in IMAGES[r])))


def test_the_images_of_a_region_are_its_own(numbers):
	spec = services.make_spec('NDVI', 'Sentinel-2', '2017-07-01', '2018-09-30')
	assert variable.step_sizes(spec, 'place', STEPS) == [1, 3, 1]  # also before 1970, and the last day of a step is in it
	assert variable.step_sizes(spec, 'control', STEPS) == [0, 1, 1]
	assert variable.step_sizes(spec, 'place+control', STEPS) == [1, 4, 2]  # what every region had
	assert variable.step_sizes(spec, 'sea', STEPS) == [0, 0, 0]


def test_the_images_of_several_days_are_in_all_their_steps(monkeypatch):
	"""Those of 8 days of the ET of MODIS: in each step that has some of their days, as composite.sharing."""
	images = [('2019-12-27', '2020-01-01'), ('2020-01-01', '2020-01-09'), ('2020-01-25', '2020-02-02'), ('2020-02-02', '2020-02-10')]
	monkeypatch.setattr(variable, 'ee', FakeEE)
	monkeypatch.setattr(variable, 'collection', lambda spec, region, res: Images(images))
	spec = services.make_spec('ET', 'Modis', '2020-01-01', '2020-02-29', metric='sum')
	assert variable.sum_days(spec) == 8
	assert variable.step_sizes(spec, 'place', [('2020-01-01', '2020-02-01'), ('2020-02-01', '2020-03-01')]) == [2, 2]


# What reads the images of the rows -----------------------------------------------------------------------------------

def _rows(*of):
	return [{'region': r, 'date': d, 'value': v, 'n_images': n, 'coverage': 0 if v is None else 1} for r, d, v, n in of]


def test_a_region_without_images_is_not_a_step_without_them():
	"""The place has images in 2020 but no valid pixel, and its control none: the year has images."""
	spec = services.make_spec('NDVI', 'Landsat', '2019-01-01', '2021-12-31')
	steps = [(f'{y}-01-01', f'{y + 1}-01-01') for y in (2019, 2020, 2021)]
	some = _rows(('a', '2019-01-01', 0.5, 9), ('b', '2019-01-01', 0.5, 8), ('a', '2020-01-01', None, 3), ('b', '2020-01-01', None, 0),
	             ('a', '2021-01-01', 0.5, 9), ('b', '2021-01-01', 0.5, 8))
	none = [dict(r, n_images=0) if r['date'] == '2020-01-01' else r for r in some]
	one = [dict(r, value=0.4) if (r['region'], r['date']) == ('a', '2020-01-01') else r for r in some]  # and the control, none

	def said(rows):
		with coverage.collect() as notes, warnings.catch_warnings():
			warnings.simplefilter('ignore')
			coverage.mark_partial(spec, rows, steps, today=TODAY)
		return list(notes.warnings)
	assert said(some) == [] and said(one) == [] and 'no images over the region in 1 step' in said(none)[0]
	if shutil.which('node'):
		got = _app("out = given.rows.map(function (rows) { mo.resetNotes(); var s = mo.spec({ref: given.ref, period: ['2019-01-01', "
		           "'2021-12-31'], metric: 'mean'}); mo.markPartial(s, rows, given.steps, [], false, given.today); return mo.notes().warnings; });",
		           {'ref': variable.entry_of(spec)['ref'], 'rows': [some, one, none], 'steps': steps, 'today': TODAY.isoformat()})
		assert got == [said(some), said(one), said(none)]


def test_why_a_step_is_empty_in_each_region():
	"""The area by class of each step: a region without images and another one whose images have no valid pixel."""
	legend = [(c, label, {}) for c, label, _, _ in classes.break_classes([0])]
	steps = [(f'{y}-07-01', f'{y}-09-01') for y in (2011, 2012)]
	none, some = {0: 0.0, 1: 0.0, classes.NO_DATA: 10.0}, {0: 6.0, 1: 4.0}
	by, images = [[('a', none), ('b', none)], [('a', some), ('b', some)]], [{'2011-07-01': 0, '2012-07-01': 5}, {'2011-07-01': 7, '2012-07-01': 2}]
	rows = classes.step_rows(steps, by, legend, images)
	assert [r['n_images'] for r in rows[::2]] == [0, 5, 7, 2]
	season = ['07-01', '08-31']
	assert classes.empty_text(classes.empty_steps(rows, 'annual', season), 2, season) == [
		'b, 2011: no valid pixel in its images (clouds, the pixel filters or the mask)', 'a, 2011: no images in the season']
	if shutil.which('node'):
		got = _app("var s = {ref: given.ref, season: given.season}; var rows = mo.stepAreaRows(given.steps, given.by, given.legend, given.images);"
		           "out = [rows, mo.emptySteps(rows, given.steps, 'annual', s)];",
		           {'ref': variable.entry_of(services.make_spec('NDVI', 'Sentinel-2', '2018-01-01', '2018-12-31'))['ref'], 'season': season,
		            'steps': steps, 'by': by, 'legend': legend, 'images': images})
		assert [r['n_images'] for r in got[0]] == [r['n_images'] for r in rows]
		assert [(g['regions'], g['names'], g['none']) for g in got[1]] == [(['b'], ['2011'], False), (['a'], ['2011'], True)]


# With Earth Engine ---------------------------------------------------------------------------------------------------

PLACES = {'Santona': [-3.48, 43.42, -3.44, 43.45], 'Urdaibai': [-2.70, 43.36, -2.66, 43.39], 'Baza': [-2.85, 37.35, -2.81, 37.38]}


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
@pytest.mark.parametrize('index, sensor, more', [
	('WAVI', 'Sentinel-2', {}), ('NDVI', 'Landsat', {}), ('SCF', 'Sentinel-2', {}), ('ET', 'Modis', {'metric': 'sum'})])
def test_together_as_each_one_alone(index, sensor, more):
	services.init()

	def images(boxes):
		with warnings.catch_warnings():
			warnings.simplefilter('ignore')
			rows = services.time_series({'boxes': boxes}, index, sensor, '2017-07-01', '2018-09-30', step='annual',
			                            season=['07-01', '09-30'], **more)['rows']
		return {(r['region'], r['date']): r['n_images'] for r in rows}
	together, alone = images(PLACES), {}
	for name, box in PLACES.items():
		alone.update(images({name: box}))
	assert together == alone and len(together) == 6 and all(together.values())
