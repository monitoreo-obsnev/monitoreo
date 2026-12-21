"""The greatest change of each pixel with LandTrendr (monitoreo.breaks, services.breaks_map): its arguments checked
before Earth Engine, the command line, the references and the units of its bands; and, in Earth Engine (marked ee), a
synthetic series with a known break (its year, magnitude, duration and value before it) and the fire of Lanjarón
(2005)."""

import os

import numpy as np
import pytest

from monitoreo import breaks, cli, publish, readme, references, services


def test_the_arguments_are_checked_before_earth_engine():
	assert breaks.check(None, None, None, 10) == ('decrease', None, 6)
	assert breaks.check('Increase', '0.1', 3, 6) == ('increase', 0.1, 3)
	for args, words in ((('up', None, 6, 10), "direction: 'decrease'"), (('decrease', -0.1, 6, 10), 'positive number'),
	                    (('decrease', 'x', 6, 10), 'positive number'), (('decrease', None, 0, 10), '1 to 10'),
	                    (('decrease', None, 6, 5), 'at least 6 years')):
		with pytest.raises(ValueError, match=words):
			breaks.check(*args)
	with pytest.raises(ValueError, match='across the new year'):
		services.breaks_map({'wdpa_id': 1}, 'NDVI', 'Landsat', '2000-01-01', '2020-12-31', season=['11-01', '03-31'])
	with pytest.raises(ValueError, match='at least 6 years'):
		services.breaks_map({'wdpa_id': 1}, 'NDVI', 'Landsat', '2016-01-01', '2020-12-31')


def test_the_command_line_and_the_documentation(capsys):
	with pytest.raises(SystemExit):
		cli.main(['breaks-map', '--help'])
	text = ' '.join(capsys.readouterr().out.split())
	assert '--min-magnitude' in text and '--direction' in text and '--max-segments' in text and '--season' in text
	ids = [r['id'] for r in references.cite('breaks_map', {'region': {'wdpa_id': 1}, 'variable': 'NDVI',
	                                                        'sensor': 'Landsat', 'start': '2000-01-01',
	                                                        'end': '2020-12-31'})['references']]
	assert {'kennedy2010', 'kennedy2018'} <= set(ids)
	for band in breaks.BANDS:
		assert band in publish.BANDS and band in publish.BANDS_ES
	assert readme.band_udunits('magnitude', '1') == '1' and readme.band_udunits('rate', 'K') == 'K year-1'
	assert readme.band_udunits('duration_years', 'K') == 'year' and readme.band_udunits('year', 'K') == '1'


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_a_known_break_and_the_fire_of_lanjaron(tmp_path):
	"""A pixel at 0.8 until 2005 that falls to 0.3 in 2006 and recovers 0.05 a year: the greatest decrease starts in
	2006, of -0.5 in one year from 0.8; as an increase, a segment of the recovery (fitted: not exactly that of the
	values). Then the Landsat NDVI of the summers (to 15
	September, before the fire of 22 September 2005) of 1999 to 2015 around Lanjarón: most changes start in 2005 or 2006."""
	import ee
	services.init()
	values = {y: 0.8 if y <= 2005 else min(0.8, 0.3 + 0.05 * (y - 2006)) for y in range(1999, 2021)}
	yearly = [(y, ee.Image.constant(v)) for y, v in values.items()]
	point = ee.Geometry.Point([-3.5, 37.0])
	got = breaks.image(yearly, 'decrease').reduceRegion(ee.Reducer.first(), point, 30).getInfo()
	assert got['year'] == 2006 and got['duration_years'] == 1
	assert got['magnitude'] == pytest.approx(-0.5, abs=1e-3) and got['pre_value'] == pytest.approx(0.8, abs=1e-3)
	up = breaks.image(yearly, 'increase').reduceRegion(ee.Reducer.first(), point, 30).getInfo()
	assert 2007 <= up['year'] <= 2012 and 0.4 < up['magnitude'] < 0.6  # a fitted segment of the recovery
	assert breaks.image(yearly, 'decrease', 0.6).reduceRegion(ee.Reducer.first(), point, 30).getInfo()['year'] is None
	res = services.breaks_map({'bbox': [-3.50, 36.95, -3.44, 37.00]}, 'NDVI', 'Landsat', '1999-01-01', '2015-12-31',
	                          season=['07-01', '09-15'], resolution=60, min_magnitude=0.1,
	                          path=str(tmp_path / 'breaks.tif'))
	s = res['summary']
	# the year after the vertex where the change starts: 2006, or 2005 where the drought of 2005 had begun the fall
	assert s['pixels'] > 2000 and s['magnitude_median'] < -0.1
	assert (s['years'].get(2005, 0) + s['years'].get(2006, 0)) / s['pixels'] > 0.8, s['years']
	assert os.path.exists(res['file']) and res['bands'] == breaks.BANDS
	assert np.isfinite(s['abrupt_share'])
