"""The names of the regions of a file, the same in every tool, --region with the path of a file and serve --site (issue
553), without Earth Engine (tests/test_ee.py is the place of what computes)."""

import json
import os

import pytest

from monitoreo import areas, cli, perimeters, services

SQUARE = {'type': 'Polygon', 'coordinates': [[[-17.92, 28.6], [-17.9, 28.6], [-17.9, 28.62], [-17.92, 28.62], [-17.92, 28.6]]]}
SERIES = ['series', 'NDVI', '--sensor', 'Landsat', '--start', '2020-01-01', '--end', '2020-12-31', '--region']


def write(folder, *props):
	path = folder / 'lava.geojson'
	path.write_text(json.dumps({'type': 'FeatureCollection', 'features': [
		{'type': 'Feature', 'properties': p, 'geometry': SQUARE} for p in props]}), encoding='utf-8')
	return str(path)


@pytest.fixture
def names(monkeypatch):
	"""The names of the features of a region, without Earth Engine: {'geojson', 'file', 'url'} of the same file."""
	pytest.importorskip('osgeo')

	class Geometry:
		def __init__(self, *args, **kwargs):
			pass
	monkeypatch.setattr(areas.ee, 'Geometry', Geometry)
	monkeypatch.setattr(areas.ee, 'Feature', lambda geom, props: props['name'])

	def of(path, field=None):
		with open(path, encoding='utf-8') as f:
			gj = f.read()
		return {'geojson': areas._features_from_geojson(gj, field), 'file': areas._features_from_file(path, None, field),
		        'url': [f['name'] for f in perimeters.read(path, None, None, field, name='lava')]}
	return of


@pytest.mark.parametrize('field', ['name', 'NAME', 'Name'])
def test_the_same_polygon_has_the_same_name_in_every_source(tmp_path, names, field):
	path = write(tmp_path, {'code': 7, field: 'Lava 2021'}, {'code': 8, field: 'Control'})
	assert names(path) == dict.fromkeys(('geojson', 'file', 'url'), ['Lava 2021', 'Control'])
	assert names(path, 'code') == dict.fromkeys(('geojson', 'file', 'url'), ['7', '8'])  # the field given comes first


def test_without_a_field_name_or_a_value_the_features_have_their_numbers(tmp_path, names):
	assert names(write(tmp_path, {'code': 'a'}, {'code': 'b'})) == {
		'geojson': ['1', '2'], 'file': ['1', '2'], 'url': ['lava 1', 'lava 2']}
	assert names(write(tmp_path, {'name': 'Lava'}, {'name': None}, {'name': ''})) == {
		'geojson': ['Lava', '2', '3'], 'file': ['Lava', '2', '3'], 'url': ['Lava', 'lava 2', 'lava 3']}
	assert areas.names_field(['NAME', 'name']) == 'name' and areas.names_field(['code', 'Name', 'NAME']) == 'NAME'
	assert areas.names_field(['surname', 'names']) is None and areas.names_field([]) is None


@pytest.fixture
def asked(monkeypatch):
	"""The region that the command line gives to the time series."""
	got = []

	class Stop(Exception):
		pass

	def series(region, *args, **kwargs):
		got.append(region)
		raise Stop
	monkeypatch.setattr(services, 'init', lambda *a, **k: None)
	monkeypatch.setattr(services, 'time_series', series)

	def run(value):
		got.clear()
		with pytest.raises(Stop):
			cli.main(SERIES + [value])
		return got[-1]
	return run


def test_the_region_may_be_the_path_of_a_file(tmp_path, monkeypatch, asked):
	path = write(tmp_path, {'name': 'Lava 2021'})
	assert asked(path) == {'file': path}
	monkeypatch.chdir(tmp_path)
	assert asked('lava.geojson') == {'file': 'lava.geojson'}
	monkeypatch.setenv('HOME', str(tmp_path))
	monkeypatch.setenv('USERPROFILE', str(tmp_path))
	assert asked('~/lava.geojson') == {'file': os.path.expanduser('~/lava.geojson')}
	assert asked('{"file": "lava.geojson", "name_field": "code"}') == {'file': 'lava.geojson', 'name_field': 'code'}


def test_a_file_that_does_not_exist_says_how_to_write_it(tmp_path, monkeypatch):
	monkeypatch.chdir(tmp_path)
	monkeypatch.setattr(services, 'init', lambda *a, **k: pytest.fail('Earth Engine'))
	with pytest.raises(SystemExit) as e:
		cli.main(SERIES + ['lava.geojson'])
	text = str(e.value)
	assert text.startswith('ERROR: --region is not valid JSON (') and 'there is no lava.geojson' in text
	assert '\'{"file": "lava.geojson"}\'' in text
	with pytest.raises(SystemExit) as e:  # a JSON with an error: nothing about files
		cli.main(SERIES + ['{file: lava.geojson}'])
	assert 'path' not in str(e.value)


def test_the_other_options_that_take_a_region_take_a_path_too(tmp_path):
	import argparse
	path = write(tmp_path, {'name': 'Lava 2021'})
	args = argparse.Namespace(**dict.fromkeys(cli.REGION_OPTIONS, path))
	cli._check_json(args)
	assert {json.loads(v)['file'] for v in vars(args).values()} == {path}
	assert set(cli.REGION_OPTIONS) < set(cli.JSON_OPTIONS)
	with pytest.raises(SystemExit):  # not a region
		cli._check_json(argparse.Namespace(where=path))


def test_serve_takes_the_folder_with_site_as_publish(monkeypatch, capsys):
	from monitoreo import publish
	served = []
	monkeypatch.setattr(publish, 'serve', lambda site=None, port=8000: served.append((site, port)))
	for argv in (['serve', 'visor'], ['serve', '--site', 'visor'], ['serve', '--site', 'visor', '--port', '8001'], ['serve']):
		cli.main(argv)
	assert served == [('visor', 8000), ('visor', 8000), ('visor', 8001), (None, 8000)]
	with pytest.raises(SystemExit):
		cli.main(['serve', 'a', '--site', 'b'])
	assert 'once' in capsys.readouterr().err and len(served) == 4
