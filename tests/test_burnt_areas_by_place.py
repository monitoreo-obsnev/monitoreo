"""The search of burnt areas of EFFIS by place before 2016, which its service by place does not have: they are asked by country and
kept if their perimeter touches the region; the years that could not be searched are said, in every tool. Without the network."""
import json
import sys
import warnings

import pytest

from monitoreo import areas, cli, coverage, mcp_server, perimeters, services, warnings_es

GARAJONAY = [-17.32, 28.07, -17.18, 28.17]  # its park, in La Gomera


def box(w, s, e, n):
	return {'type': 'Polygon', 'coordinates': [[[w, s], [e, s], [e, n], [w, n], [w, s]]]}


def record(i, date, ha, shape):
	xs, ys = zip(*shape['coordinates'][0])
	return {'id': i, 'firedate': f'{date}T00:00:00', 'area_ha': ha, 'country': 'ES', 'province': 'La Gomera', 'commune': 'Alajeró',
	        'shape': shape, 'bbox': [min(xs), min(ys), max(xs), max(ys)]}


FIRES = [record(8639, '2012-08-04', 2306, box(-17.3, 28.05, -17.2, 28.12)), record(1, '2012-08-05', 900, box(-17.1, 28.05, -17.0, 28.12)),
         record(2, '2012-07-05', 5000, box(-3.5, 37.0, -3.4, 37.1))]


@pytest.fixture
def effis(monkeypatch):
	"""The two services of EFFIS: the one by country with FIRES by pages of 2, the one by place with one of 2017 and, twice, a fire
	that the other has."""
	got = {'asked': [], 'down': False}

	def answer(url, params=None, days=None):
		got['asked'].append((url, params))
		if url == perimeters.EFFIS_WFS:
			return {'features': [{'properties': {'id': str(i), 'FIREDATE': d, 'AREA_HA': ha, 'COUNTRY': 'ES'}, 'geometry': box(-17.3, 28.1, -17.2, 28.2)}
			                     for i, d, ha in ((7, '2017-07-01', '300'), (8639, '2012-08-04', '2306'))]}
		if got['down']:
			raise ValueError('cannot download it: timeout')
		rest = url[len(perimeters.EFFIS_API):].strip('/')
		if rest:
			return next((f for f in FIRES if str(f['id']) == rest), {})
		first = params.get('offset', 0)
		return {'results': FIRES[first:first + 2], 'next': 'x' if first + 2 < len(FIRES) else None}
	monkeypatch.setattr(perimeters, '_json', answer)
	return got


def _searched(*args, **kw):
	with warnings.catch_warnings(record=True) as caught:
		warnings.simplefilter('always')
		rows = services.find_burnt_areas(*args, **kw)
	texts = [str(w.message) for w in caught if issubclass(w.category, coverage.BurntAreasWarning)]
	for t in texts:
		assert warnings_es.spanish(t), t
	return [r['effis_id'] for r in rows], texts


def test_a_fire_of_2012_is_found_by_its_place(effis):
	"""Garajonay, 2012: an empty list, without a warning, although EFFIS has the fire (ID 8639, 2,306 ha)."""
	assert _searched({'bbox': GARAJONAY}, start='2012-01-01', end='2012-12-31') == ([8639], [])
	urls = {url for url, _ in effis['asked']}
	assert urls == {perimeters.EFFIS_API}  # the service by place has nothing of 2012: not asked
	assert [p['country'] for _, p in effis['asked']] == ['ES', 'ES'] and [p.get('offset') for _, p in effis['asked']] == [None, 2]
	assert effis['asked'][0][1]['firedate__gte'] == '2012-01-01' and effis['asked'][0][1]['firedate__lt'] == '2013-01-01'


def test_a_period_across_2016_asks_both_services_and_gives_each_fire_once(effis):
	assert _searched({'bbox': GARAJONAY}, start='2010-01-01', end='2020-12-31') == ([8639, 7], [])
	assert _searched({'bbox': GARAJONAY}) == ([8639, 7], [])  # no dates: every year, without a warning
	assert all(p['firedate__lt'] == '2016-01-01' for url, p in effis['asked'] if url == perimeters.EFFIS_API)
	effis['asked'].clear()
	_searched({'bbox': GARAJONAY}, start='2016-01-01')
	assert {url for url, _ in effis['asked']} == {perimeters.EFFIS_WFS}


def test_the_years_that_could_not_be_searched_are_said(effis):
	ids, (text,) = _searched({'bbox': GARAJONAY}, start='1995-01-01', end='2012-12-31')
	assert ids == [8639] and text.startswith('EFFIS only has burnt areas since 2000')
	assert _searched(country='ES', start='1995-01-01')[1] == [text]
	effis['down'] = True
	ids, (text,) = _searched({'bbox': GARAJONAY}, start='2010-01-01', end='2020-12-31')
	assert 7 in ids and 'did not answer for the years before 2016' in text and 'only the burnt areas since 2016' in text
	with pytest.raises(ValueError, match='timeout'):  # nothing else to answer: an error, not an empty list
		services.find_burnt_areas({'bbox': GARAJONAY}, start='2012-01-01', end='2012-12-31')


def test_the_command_line_and_the_mcp_server_say_them(effis, capsys, monkeypatch):
	monkeypatch.setattr(services, 'init', lambda *a, **k: pytest.fail('a bbox needs no Earth Engine'))
	got = json.loads(mcp_server.find_burnt_areas(region={'bbox': GARAJONAY}, start='1995-01-01', end='2012-12-31'))
	assert [r['effis_id'] for r in got['burnt_areas']] == [8639] and 'since 2000' in got['warnings'][0]
	assert 'warnings' not in json.loads(mcp_server.find_burnt_areas(region={'bbox': GARAJONAY}, start='2012-01-01', end='2012-12-31'))
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')  # the command line connects for every command
	cli.main(['burnt', '--region', json.dumps({'bbox': GARAJONAY}), '--start', '1995-01-01', '--end', '2012-12-31'])
	out = capsys.readouterr()
	assert '8639' in out.out and 'since 2000' in out.err


def test_the_countries_of_a_box():
	assert perimeters.early_countries(GARAJONAY) == ['ES']
	assert perimeters.early_countries([-16.99, 32.6, -16.9, 32.8]) == ['PT']  # Madeira
	assert perimeters.early_countries([-7.5, 41.7, -7.3, 42.0]) == ['ES', 'PT']  # across the border
	assert perimeters.early_countries([-75, -10, -60, 0]) == []  # the Amazon
	assert set(perimeters.EARLY_BOXES) <= set(perimeters.EFFIS_COUNTRIES.values())
	assert all(w < e and s < n for boxes in perimeters.EARLY_BOXES.values() for w, s, e, n in boxes)


@pytest.mark.parametrize('shape, touches', [
	(box(0.2, 0.2, 0.4, 0.4), True), (box(-1, -1, 2, 2), True), (box(0.5, -1, 0.6, 2), True),  # inside, around, across
	(box(1.1, 0, 2, 1), False), (box(-1, -1, -0.1, 2), False),
	({'type': 'Polygon', 'coordinates': [[[0.9, 1.2], [1.2, 0.9], [1.2, 1.2], [0.9, 1.2]]]}, False),  # their boxes touch, they do not
	({'type': 'Polygon', 'coordinates': box(-2, -2, 3, 3)['coordinates'] + box(-1, -1, 2, 2)['coordinates']}, False),  # in its hole
	({'type': 'MultiPolygon', 'coordinates': [box(5, 5, 6, 6)['coordinates'], box(0.5, 0.5, 6, 6)['coordinates']]}, True)])
def test_whether_a_perimeter_touches_the_box(shape, touches):
	"""Without GDAL, and the same answer as GDAL gives."""
	assert perimeters._in_box(shape, (0, 0, 1, 1)) is touches
	ogr = pytest.importorskip('osgeo.ogr')
	ogr.UseExceptions()
	a, b = (ogr.CreateGeometryFromJson(json.dumps(g)) for g in (shape, box(0, 0, 1, 1)))
	assert a.Intersects(b) is touches


def test_the_burnt_areas_of_their_ids(effis, monkeypatch):
	"""What the QGIS plugin shows of an ID written by hand: without GDAL nor Earth Engine."""
	monkeypatch.setitem(sys.modules, 'osgeo', None)
	row, = perimeters.burnt_areas_of(8639)
	assert (row['effis_id'], row['area_ha'], row['firedate'], row['bounds']) == (8639, 2306, '2012-08-04', [-17.3, 28.05, -17.2, 28.12])
	with pytest.raises(ValueError, match='EFFIS has no burnt area 99'):
		perimeters.burnt_areas_of([8639, 99])


# a missing GDAL: what needs it, before downloading or computing anything

def test_the_perimeter_of_effis_says_what_needs_gdal(monkeypatch):
	"""It said «Reading a vector file (a region {"file": ...})», and the user gave no file."""
	monkeypatch.setitem(sys.modules, 'osgeo', None)
	monkeypatch.setattr(perimeters, '_json', lambda *a, **k: pytest.fail('downloaded before the check'))
	monkeypatch.setattr(perimeters, '_memo', {})
	for key, value in (('effis_id', 8639), ('ems', 'EMSR375'), ('url', 'https://example.org/x.geojson')):
		with pytest.raises(ValueError) as e:
			perimeters.features(key, {key: value})
		text = str(e.value)
		assert f'(a region {{"{key}": ...}}) needs GDAL' in text and 'conda install -c conda-forge gdal' in text
		assert '"file"' not in text and 'a protected area' in text
	assert set(perimeters.NEEDS_GDAL) == set(perimeters.KEYS)


def test_the_search_in_a_region_says_it_before_earth_engine(monkeypatch):
	"""monitoreo burnt --region of a protected area failed after 37 s."""
	monkeypatch.setitem(sys.modules, 'osgeo', None)
	monkeypatch.setattr(services, 'init', lambda *a, **k: pytest.fail('connected to Earth Engine'))
	monkeypatch.setattr(perimeters, '_json', lambda *a, **k: pytest.fail('asked EFFIS'))
	monkeypatch.setattr(cli, 'CHECK_BEFORE_EARTH_ENGINE', True)
	with pytest.raises(SystemExit) as e:
		cli.main(['burnt', '--region', '{"wdpa_id": 897}', '--start', '2012-01-01', '--end', '2012-12-31'])
	text = str(e.value.code)
	assert text.startswith('ERROR: Finding the burnt areas that touch a region') and 'give the region as a bbox or a country' in text
	assert '"file"' not in text
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	with pytest.raises(Exception, match='Finding the burnt areas that touch a region'):
		mcp_server.find_burnt_areas(region={'wdpa_id': 897}, start='2012-01-01')


def test_a_file_still_says_that_it_is_a_file(monkeypatch, tmp_path):
	monkeypatch.setitem(sys.modules, 'osgeo', None)
	(tmp_path / 'x.gpkg').write_bytes(b'')
	with pytest.raises(Exception, match=r'a region \{"file": ...\}'):
		areas.region({'file': str(tmp_path / 'x.gpkg')})
