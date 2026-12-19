"""The watersheds of HydroBASINS (HydroSHEDS) as regions (basin_id, basin_at, upstream), the basins upstream of one,
their names, references and help in the tools, and areas.save_region and basins_in, without Earth Engine (a fake ee
where it is asked); test_basins_ee computes them in Earth Engine."""

import os

import pytest

from monitoreo import areas, references, report

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _NoEarthEngine:
	def __getattr__(self, name):
		pytest.fail(f'Earth Engine was asked for {name} before the region was checked')


def test_the_keys_and_the_dataset():
	assert areas.REGION_KEYS[-2:] == ('basin_id', 'basin_at')
	assert areas.HYBAS.format(level=8) == 'WWF/HydroSHEDS/v1/Basins/hybas_8'


@pytest.mark.parametrize('region, message', [
	({'basin_id': 123}, 'is not a HYBAS_ID of HydroBASINS (ten digits'),
	({'basin_id': '2130703400'}, 'is not a HYBAS_ID'),  # level 13
	({'basin_id': [2080703400, 2060692720]}, 'give HYBAS_IDs of one level'),
	({'basin_id': []}, 'give at least one HYBAS_ID'),
	({'basin_at': [-3.6, 37.1]}, 'give the level of HydroBASINS, 1 (coarse) to 12 (detailed), not None'),
	({'basin_at': [-3.6, 37.1], 'level': 13}, 'not 13'),
	({'basin_at': [-3.6, 37.1], 'level': '8.5'}, "not '8.5'"),
	({'basin_at': [-3.6], 'level': 8}, 'basin_at is a point'),
	({'basin_at': [-3.6, 37.1], 'level': True}, 'not True'),
	({'basin_id': 2080703400, 'level': 8}, 'give level only with basin_at'),
	({'basin_id': 2080703400, 'upstream': 'false'}, "upstream is true or false, not 'false'"),
])
def test_wrong_basins_are_refused_before_earth_engine(monkeypatch, region, message):
	monkeypatch.setattr(areas, 'ee', _NoEarthEngine())
	with pytest.raises(ValueError) as error:
		areas.region(region)
	assert message in str(error.value)


def test_the_ids_and_their_level():
	assert areas.basin_ids(2080703400) == [2080703400]
	assert areas.basin_ids(['2080703400', 2080703510.0]) == [2080703400, 2080703510]  # R sends whole floats
	assert areas.id_level(2080703400) == 8 and areas.id_level(2120704430) == 12
	assert areas.basin_level(8) == areas.basin_level('8') == areas.basin_level(8.0) == 8  # 8.0 from R or JSON


def test_the_basins_upstream():
	# 1 <- 2 <- 3, 2 <- 4; 5 elsewhere: upstream of 2 are 2, 3 and 4
	rows = [{'HYBAS_ID': 1, 'NEXT_DOWN': 0}, {'HYBAS_ID': 2, 'NEXT_DOWN': 1}, {'HYBAS_ID': 3, 'NEXT_DOWN': 2},
	        {'HYBAS_ID': 4, 'NEXT_DOWN': 2}, {'HYBAS_ID': 5, 'NEXT_DOWN': 0}]
	up = areas.upstream_ids(rows, [2, 1, 5])
	assert sorted(up[2]) == [2, 3, 4] and sorted(up[1]) == [1, 2, 3, 4] and up[5] == [5]


def cited_credits():
	return references.cite('time_series', {'region': {'basin_id': 2080703400}})['credits']


def test_their_names_and_references():
	assert report.region_text({'basin_id': 2080703400}) == 'Watershed 2080703400 of HydroBASINS'
	assert report.region_text({'basin_id': 2080703400.0}) == 'Watershed 2080703400 of HydroBASINS'  # from R
	assert any('World Wildlife Fund' in c for c in cited_credits())
	assert report.region_text({'basin_at': [-3.6, 37.1], 'level': 8, 'upstream': True}) == (
		'Watershed of level 8 of HydroBASINS at the point 37.1, -3.6 (lat., lon.), with every basin upstream')
	cited = references.cite('time_series', {'region': {'basin_at': [-3.6, 37.1], 'level': 8}})
	dois = [r.get('doi') for r in cited['references']]
	assert '10.1002/hyp.9740' in dois and '10.1029/2008EO100001' in dois
	assert any('HydroSHEDS' in c for c in cited['credits'])


def test_the_tools_document_them():
	def src(name):  # read, not imported: the MCP server needs the package mcp
		return open(os.path.join(ROOT, 'src', 'monitoreo', name), encoding='utf-8').read()

	assert '\'{"basin_at": [-3.6, 37.1], "level": 8}\'' in src('cli.py')
	assert '{"basin_at": [lon, lat], "level": 1 to 12}' in src('mcp_server.py')
	assert '{{"basin_at": [lon, lat], "level": 8}}' in src('assistant.py')
	r = open(os.path.join(ROOT, 'r', 'monitoreo', 'R', 'monitoreo.R'), encoding='utf-8').read()
	assert 'mo_basin <- function' in r and 'export(mo_basin)' in open(
		os.path.join(ROOT, 'r', 'monitoreo', 'NAMESPACE'), encoding='utf-8').read()


def test_save_region_writes_names_ids_and_hybas_ids(monkeypatch, tmp_path):
	pytest.importorskip('osgeo')
	square = {'type': 'Polygon', 'coordinates': [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]}

	class FC:
		def map(self, f):
			return self

		def getInfo(self):
			return {'features': [{'geometry': square, 'properties': {'name': 'HydroBASINS 9120000010',
			                                                          'hybas_id': 9120000010}},
			                     {'geometry': square, 'properties': {'name': 'HydroBASINS 9120000020',
			                                                          'hybas_id': 9120000020}}]}

	monkeypatch.setattr(areas, 'region', lambda spec: FC())
	path = areas.save_region({'basin_id': [9120000010, 9120000020]}, str(tmp_path / 'b.gpkg'), max_error=10)
	from osgeo import ogr
	ds = ogr.Open(path)
	lyr = ds.GetLayer(0)
	rows = [(f['name'], f['id'], f['hybas_id']) for f in lyr]
	assert rows == [('HydroBASINS 9120000010', 1, 9120000010), ('HydroBASINS 9120000020', 2, 9120000020)]
	assert lyr.GetSpatialRef().GetAuthorityCode(None) == '4326'


def test_save_region_refuses_a_region_without_area(monkeypatch, tmp_path):
	pytest.importorskip('osgeo')

	class FC:
		def map(self, f):
			return self

		def getInfo(self):
			return {'features': [{'geometry': {'type': 'Point', 'coordinates': [0, 0]}, 'properties': {'name': 'p'}}]}

	monkeypatch.setattr(areas, 'region', lambda spec: FC())
	with pytest.raises(ValueError, match='has no area'):
		areas.save_region({'point': [0, 0]}, str(tmp_path / 'p.gpkg'), max_error=10)


def test_the_whole_credit_of_hydrosheds():
	"""The License Agreement of HydroSHEDS asks for its whole statement, as save_region redistributes the polygons."""
	credit = [c for c in cited_credits() if 'HydroSHEDS' in c][0]
	for part in ('© World Wildlife Fund, Inc. (2006-2013)', 'WWF has not evaluated the data as altered and incorporated '
	             'within MonitorEO', 'Commonwealth of Australia (2007)', 'http://www.hydrosheds.org'):
		assert part in credit


def test_the_level_from_r_is_an_integer_in_the_text():
	assert report.region_text({'basin_at': [-3.6, 37.1], 'level': 8.0}).startswith('Watershed of level 8 of')


def test_the_help_says_the_outlet_is_that_of_the_basin():
	def src(name):
		return open(os.path.join(ROOT, 'src', 'monitoreo', name), encoding='utf-8').read()

	for name in ('cli.py', 'mcp_server.py', 'assistant.py', 'areas.py'):
		assert 'not the point' in src(name), name
	r = open(os.path.join(ROOT, 'r', 'monitoreo', 'R', 'monitoreo.R'), encoding='utf-8').read()
	assert 'not the point' in r


def test_the_tolerance_grows_with_the_region():
	assert areas.region_max_error(0) == 10
	assert areas.region_max_error(400e6) == 10
	assert 100 < areas.region_max_error(77000e6) < 200
	assert areas.region_max_error(None) == 10


class _FC:
	def __init__(self, feats, error=None):
		self.feats, self.error = feats, error

	def map(self, f):
		return self

	def getInfo(self):
		if self.error:
			raise self.error
		return {'features': self.feats}


_SQUARE = {'type': 'Polygon', 'coordinates': [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]}


def test_save_region_names_the_id_field_and_warns_of_coastal_basins(monkeypatch, tmp_path):
	pytest.importorskip('osgeo')
	feats = [{'geometry': _SQUARE, 'properties': {'name': 'HydroBASINS 9120000010', 'hybas_id': 9120000010,
	                                              'coast': 1, 'endo': 0}},
	         {'geometry': _SQUARE, 'properties': {'name': 'HydroBASINS 9120000020', 'hybas_id': 9120000020,
	                                              'coast': 0, 'endo': 2}}]
	monkeypatch.setattr(areas, 'region', lambda spec: _FC(feats))
	with pytest.warns(UserWarning) as got:
		path = areas.save_region({'basin_id': [9120000010, 9120000020]}, str(tmp_path / 'w.gpkg'), max_error=10,
		                         id_field='ws_id')
	texts = [str(w.message) for w in got]
	assert any('COAST basin' in t and '9120000010' in t for t in texts)
	assert any('endorheic' in t and '9120000020' in t for t in texts)
	from osgeo import ogr
	ds = ogr.Open(path)
	lyr = ds.GetLayer(0)
	assert [f['ws_id'] for f in lyr] == [1, 2]
	with pytest.raises(ValueError, match='id_field'):
		areas.save_region({'basin_id': 9120000010}, str(tmp_path / 'x.gpkg'), max_error=10, id_field='name')


def test_save_region_explains_a_region_too_large_for_earth_engine(monkeypatch, tmp_path):
	error = areas.ee.EEException('Collection query aborted after accumulating over 5000 elements; too large')
	monkeypatch.setattr(areas, 'region', lambda spec: _FC([], error))
	with pytest.raises(ValueError, match='larger max_error, a smaller region'):
		areas.save_region({'basin_id': 9120000010}, str(tmp_path / 'x.gpkg'), max_error=10)


def test_a_side_basin_beside_a_river():
	"""At level 12 a point on the Guadalquivir at Sevilla falls in a side basin of 224 km² beside one of 47,000 km²."""
	assert areas.side_basin(224.3, 47000)
	assert not areas.side_basin(50968.4, 50968.4)
	assert not areas.side_basin(500, 4000)
