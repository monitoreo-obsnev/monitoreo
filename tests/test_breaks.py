"""The greatest change of each pixel with LandTrendr (monitoreo.breaks, services.breaks_map): its arguments checked
before Earth Engine, the command line, the references and the units of its bands; and, in Earth Engine (marked ee), a
synthetic series with a known break (its year, magnitude, duration and value before it) and the fire of Lanjarón
(2005)."""

import os

import numpy as np
import pytest

from monitoreo import breaks, cli, publish, readme, references, services


def test_the_arguments_are_checked_before_earth_engine():
	assert breaks.check(None, None, None, 10) == ('decrease', None, 6, 0.25, 0.05)
	assert breaks.check('Increase', '0.1', 3, 6, '1', 0.1) == ('increase', 0.1, 3, 1.0, 0.1)
	for args, words in ((('up', None, 6, 10), "direction: 'decrease'"), (('decrease', -0.1, 6, 10), 'positive number'),
	                    (('decrease', 'x', 6, 10), 'positive number'), (('decrease', None, 0, 10), '1 to 10'),
	                    (('decrease', None, 6, 5), 'at least 6 years'),
	                    (('decrease', None, 6, 10, 0), 'recovery_threshold: a number above 0'),
	                    (('decrease', None, 6, 10, 1.5), 'recovery_threshold: a number above 0'),
	                    (('decrease', None, 6, 10, None, 'x'), 'pval_threshold: a p-value'),
	                    (('decrease', None, 6, 10, None, 0), 'pval_threshold: a p-value')):
		with pytest.raises(ValueError, match=words):
			breaks.check(*args)
	with pytest.raises(ValueError, match='across the new year'):
		services.breaks_map({'wdpa_id': 1}, 'NDVI', 'Landsat', '2000-01-01', '2020-12-31', season=['11-01', '03-31'])
	with pytest.raises(ValueError, match='at least 6 years'):
		services.breaks_map({'wdpa_id': 1}, 'NDVI', 'Landsat', '2016-01-01', '2020-12-31')


def test_the_command_line_takes_a_season(monkeypatch, capsys):
	"""monitoreo breaks-map --season reaches services.breaks_map once (it gave «got multiple values for keyword argument
	'season'» in package 0.3.147 to 0.3.155)."""
	calls = []

	def fake(region, **kw):
		calls.append(kw)
		return {'summary': {'pixels': 0, 'years': {}, 'magnitude_median': None, 'abrupt_share': None, 'modelled': 0,
		                    'no_vertex': 0, 'no_vertex_share': 0}, 'direction': 'decrease', 'title': 't', 'file': 'f.tif',
		        'bands': ['year']}
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	monkeypatch.setattr(services, 'breaks_map', fake)
	try:
		cli.main(['breaks-map', 'NDVI', '--sensor', 'Sentinel-2', '--region', '{"bbox": [-3.5, 36.9, -3.4, 37.0]}',
		          '--start', '2017-01-01', '--end', '2025-12-31', '--season', '03-01', '05-31', '--out', 'x.tif'])
	except SystemExit as e:
		assert not e.code, e.code
	assert len(calls) == 1 and calls[0]['season'] == ['03-01', '05-31']


def test_the_command_line_and_the_documentation(capsys):
	with pytest.raises(SystemExit):
		cli.main(['breaks-map', '--help'])
	text = ' '.join(capsys.readouterr().out.split())
	assert '--min-magnitude' in text and '--direction' in text and '--max-segments' in text and '--season' in text
	assert '--recovery-threshold' in text and '--pval-threshold' in text and 'after its vertex' in text
	ids = [r['id'] for r in references.cite('breaks_map', {'region': {'wdpa_id': 1}, 'variable': 'NDVI',
	                                                        'sensor': 'Landsat', 'start': '2000-01-01',
	                                                        'end': '2020-12-31'})['references']]
	assert {'kennedy2010', 'kennedy2018'} <= set(ids)
	for band in breaks.BANDS:
		assert band in publish.BANDS and band in publish.BANDS_ES
	assert readme.band_udunits('magnitude', '1') == '1' and readme.band_udunits('rate', 'K') == 'K year-1'
	assert readme.band_udunits('duration_years', 'K') == 'year' and readme.band_udunits('year', 'K') == '1'


def test_a_model_without_a_vertex_has_no_change():
	"""A pixel whose model is one segment (a straight line over the whole period) keeps only rmse and n_segments; a
	pixel of two segments whose change is kept keeps every band; one that is not kept (the other direction, smaller
	than min_magnitude) keeps only rmse and n_segments; a pixel without a model, nothing."""
	nan = np.nan
	got = {'year': np.array([2010., 2023., 2015., nan]), 'magnitude': np.array([-0.3, -0.3, 0.1, nan]),
	       'duration_years': np.array([12., 1., 2., nan]), 'pre_value': np.array([0.5, 0.48, 0.4, nan]),
	       'rate': np.array([-0.025, -0.3, 0.05, nan]), 'rmse': np.array([0.089, 0.012, 0.02, nan]),
	       'n_segments': np.array([1., 3., 2., nan]), 'kept': np.array([0., 1., 0., nan])}
	out, counts = breaks.split(got)
	assert counts == {'modelled': 3, 'no_vertex': 1}
	assert list(out) == breaks.BANDS
	for b in breaks.CHANGE_BANDS:
		assert np.isnan(out[b][0]) and np.isfinite(out[b][1]) and np.isnan(out[b][2]) and np.isnan(out[b][3])
	assert out['n_segments'][0] == 1 and out['rmse'][0] == pytest.approx(0.089) and np.isnan(out['rmse'][3])
	assert breaks.params(4, 1, 0.1) == dict(breaks.PARAMS, maxSegments=4, recoveryThreshold=1.0, pvalThreshold=0.1)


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
	assert got['year'] == 2006 and got['duration_years'] == 1 and got['kept'] == 1 and got['n_segments'] >= 2
	assert got['magnitude'] == pytest.approx(-0.5, abs=1e-3) and got['pre_value'] == pytest.approx(0.8, abs=1e-3)
	up = breaks.image(yearly, 'increase').reduceRegion(ee.Reducer.first(), point, 30).getInfo()
	assert 2007 <= up['year'] <= 2012 and 0.4 < up['magnitude'] < 0.6  # a fitted segment of the recovery
	assert breaks.image(yearly, 'decrease', 0.6).reduceRegion(ee.Reducer.first(), point, 30).getInfo()['kept'] == 0
	# a fall and a recovery in 2 years (a shrubland after a fire), 9 years: the defaults of Kennedy et al. (2018) may
	# refuse every model with a vertex; recovery_threshold 1 and pval_threshold 0.1 find the fall of 2023
	fast = {y: 0.48 if y < 2023 else (0.15 if y == 2023 else 0.35 if y == 2024 else 0.45) for y in range(2017, 2026)}
	fast = [(y, ee.Image.constant(v + 0.01 * ((y * 7) % 3 - 1))) for y, v in fast.items()]
	relaxed = breaks.image(fast, 'decrease', None, 6, 1, 0.1).reduceRegion(ee.Reducer.first(), point, 30).getInfo()
	assert relaxed['kept'] == 1 and relaxed['year'] == 2023 and relaxed['magnitude'] < -0.25, relaxed
	res = services.breaks_map({'bbox': [-3.50, 36.95, -3.44, 37.00]}, 'NDVI', 'Landsat', '1999-01-01', '2015-12-31',
	                          season=['07-01', '09-15'], resolution=60, min_magnitude=0.1,
	                          path=str(tmp_path / 'breaks.tif'))
	s = res['summary']
	# the year after the vertex where the change starts: 2006, or 2005 where the drought of 2005 had begun the fall
	assert s['pixels'] > 2000 and s['magnitude_median'] < -0.1
	assert (s['years'].get(2005, 0) + s['years'].get(2006, 0)) / s['pixels'] > 0.8, s['years']
	assert os.path.exists(res['file']) and res['bands'] == breaks.BANDS
	assert np.isfinite(s['abrupt_share'])
	assert 0 <= s['no_vertex'] <= s['modelled'] and res['landtrendr']['recoveryThreshold'] == 0.25
