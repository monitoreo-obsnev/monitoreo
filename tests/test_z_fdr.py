"""The p-value of Student's t of the maps of the standardized anomaly (trends.student_p) and their false discovery
rate (fdr of compare_map and download_comparison)."""
import os

import pytest

from monitoreo import trends


@pytest.mark.parametrize('t, df, p', [(12.706, 1, 0.05), (4.303, 2, 0.05), (2.776, 4, 0.05), (2.228, 10, 0.05),
                                      (2.042, 30, 0.05), (3.169, 10, 0.01), (0, 5, 1.0)])
def test_the_p_value_of_student(t, df, p):
	"""The two-sided p-value of Student's t of the z maps (Abramowitz & Stegun 26.7.3-4) at the critical values of
	the tables."""
	assert trends.student_p(t, df) == pytest.approx(p, abs=2e-4)
	assert trends.student_p(-t, df) == trends.student_p(t, df)


def test_the_false_discovery_rate_of_a_comparison_only_in_z():
	"""fdr of compare_map and download_comparison: only with z (the p-values of the standardized anomaly), before
	Earth Engine."""
	from monitoreo import services
	assert services._z_fdr(None, False) is None and services._z_fdr(0.1, True) == 0.1
	with pytest.raises(ValueError, match='z true'):
		services._z_fdr(0.1, False)
	with pytest.raises(ValueError, match='between 0 and 1'):
		services._z_fdr(1.5, True)
	with pytest.raises(ValueError, match='z true'):
		services.compare_map({'bbox': [0, 0, 1, 1]}, 'NDVI', 'Modis', '2010-01-01', '2014-12-31', '2020-01-01',
		                     '2020-12-31', fdr=0.1)


def test_the_p_value_image_begins_unmasked():
	"""ee.Image.where does nothing on the masked pixels of its image: the p-value of each number of degrees of freedom
	goes into an unmasked image (not into that of the first one, masked elsewhere), in the package and in the app (the
	map of Sierra Nevada with 10 years of reference had p only where n was 3)."""
	import inspect
	source = inspect.getsource(trends.student_p_image)
	assert 'ee.Image.constant(1).where(df.eq(d), pd)' in source and 'updateMask(df.eq(d))' not in source
	core = open(os.path.join(os.path.dirname(__file__), '..', 'gee', 'core.js'), encoding='utf-8').read()
	body = core[core.index('function studentPImage'):core.index('// STL (stl.py)')]
	assert '(p === null ? ee.Image.constant(1) : p).where(df.eq(d), pd)' in body and 'updateMask(df.eq(d))' not in body


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_z_that_the_fdr_asks_in_picos_de_europa():
	"""The late frost of 2017 in Picos de Europa (MODIS NDVI 250 m, spring against 2003-2016): with 14 years of
	reference and one year, q = 0.1 asks for |z| above 4 (4.6 on 2026-12-21), the map is the core of the change."""
	from monitoreo import services
	services.init()
	r = services.compare_map({'wdpa_id': 71213}, 'NDVI', 'Modis', '2003-01-01', '2016-12-31', '2017-01-01',
	                         '2017-12-31', metric='median', season=['05-09', '06-25'], z=True, fdr=0.1)
	assert r['fdr']['years'] == [14, 1] and r['fdr']['z_star'] > 4 and '|z| >= ' in r['name']
	assert 'season 05-09 to 06-25' in r['name']
