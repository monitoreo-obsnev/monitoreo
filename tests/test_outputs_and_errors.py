"""What each output is called and what an error says: two outputs with the same base name keep their README and their
parameters, a profile over the sea has no elevation, a report about a sea has its name, a pipe that closes and an
unknown option do not end in a traceback or in the help of the whole program, and an unknown variable gets the closest
ones, also in Spanish. Without Earth Engine."""

import json
import os
import shutil
import subprocess
import sys

import pytest

from monitoreo import catalog, charts, cli, parameters, publish, readme, seas, services

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src')
ARGS = {'region': {'sea': 3324}, 'variable': 'Chl-a', 'sensor': 'Modis', 'start': '2006-01-01', 'end': '2006-12-31'}


def _output(path, tool='download_image', **args):
	if str(path).endswith('.tif'):
		gdal = pytest.importorskip('osgeo.gdal')
		gdal.GetDriverByName('GTiff').Create(str(path), 2, 2, 1, gdal.GDT_Float32)
	else:
		with open(path, 'wb') as f:
			f.write(b'x')
	res = {'file': str(path), 'name': 'Chl-a', 'unit': 'mg m⁻³', 'min': 0.1, 'max': 5.0, 'palette': ['000000', 'ffffff']}
	res['readme'] = readme.document(tool, dict(ARGS, **args), res)
	return res


def _first(path):
	with open(path, encoding='utf-8') as f:
		return f.readline().strip()


def test_two_outputs_with_the_same_name_keep_their_readme(tmp_path):
	tif = _output(tmp_path / 'bloom2006.tif')
	pdf = _output(tmp_path / 'bloom2006.pdf', 'map_figure', metric='max')
	assert tif['readme'] == str(tmp_path / 'bloom2006.README.txt')  # the first, as always
	assert pdf['readme'] == str(tmp_path / 'bloom2006.pdf.README.txt')
	assert _first(tif['readme']) == 'README of bloom2006.tif' and _first(pdf['readme']) == 'README of bloom2006.pdf'
	assert tif['parameters'] == str(tmp_path / 'bloom2006.parameters.json')
	assert pdf['parameters'] == str(tmp_path / 'bloom2006.pdf.parameters.json')
	with open(pdf['parameters'], encoding='utf-8') as f:
		assert json.load(f)['analysis'] == 'map_figure'
	assert parameters.path_of(str(tmp_path / 'bloom2006.pdf')) == pdf['parameters']
	assert parameters.path_of(str(tmp_path / 'bloom2006.tif')) == tif['parameters']
	# computed again, each keeps the name of its own
	assert _output(tmp_path / 'bloom2006.tif')['readme'] == tif['readme']
	assert _output(tmp_path / 'bloom2006.pdf', 'map_figure')['readme'] == pdf['readme']
	assert sorted(os.listdir(tmp_path)) == ['bloom2006.README.txt', 'bloom2006.parameters.json', 'bloom2006.pdf',
	                                        'bloom2006.pdf.README.txt', 'bloom2006.pdf.parameters.json', 'bloom2006.tif']


def test_a_chart_has_the_parameters_of_its_own_result(tmp_path):
	"""The files of a result share one file of parameters, named as the first of them: those of its chart are not those
	of another result that has the short name."""
	_output(tmp_path / 'bloom.tif')
	(tmp_path / 'bloom.csv').write_text('date,value\n2006-01-01,1\n')
	(tmp_path / 'bloom.png').write_bytes(b'x')
	res = {'csv': str(tmp_path / 'bloom.csv'), 'chart': str(tmp_path / 'bloom.png'), 'file': None, 'rows': []}
	readme.document('time_series', dict(ARGS, step='monthly'), res)
	assert res['parameters'] == str(tmp_path / 'bloom.csv.parameters.json')
	assert parameters.path_of(str(tmp_path / 'bloom.png')) == res['parameters']
	assert parameters.path_of(str(tmp_path / 'bloom.tif')) == str(tmp_path / 'bloom.parameters.json')


def test_the_readme_of_a_file_that_is_gone_is_replaced(tmp_path):
	_output(tmp_path / 'a.tif')
	os.remove(tmp_path / 'a.tif')
	assert _output(tmp_path / 'a.pdf', 'map_figure')['readme'] == str(tmp_path / 'a.README.txt')


def _rows(heights):
	return [{'distance_m': 1000.0 * i, 'lon': -4 + i / 100, 'lat': 36.0, 'value': 0.3 + i / 100, 'elevation': z}
	        for i, z in enumerate(heights)]


def test_a_profile_over_the_sea_has_no_elevation(monkeypatch):
	assert charts.flat_at_sea_level(_rows([0, 0, None, 0]))
	assert charts.flat_at_sea_level(_rows([None, None]))  # no data of elevation, far from the coast
	assert not charts.flat_at_sea_level(_rows([0, 0, 3]))
	assert not charts.flat_at_sea_level([]) and not charts.flat_at_sea_level(_rows([12, 12]))  # a plateau has its height
	pytest.importorskip('matplotlib')
	axes = []
	monkeypatch.setattr(charts, '_png', lambda fig, path=None: axes.append(len(fig.axes)))
	charts.transect_png(_rows([0, 0, 0]))
	charts.transect_png(_rows([0, 5, 9]))
	assert axes == [1, 2]


def test_a_report_about_a_sea_has_its_name():
	name = seas.name_of(3324)
	assert name
	items = [{'args': ARGS, 'result': {}}]
	assert publish._region({}, items)['name'] == name
	assert publish._region({'region': {'name': 'My bay'}}, items)['name'] == 'My bay'
	named = [{'args': ARGS, 'result': {'regions': ['The region of the result']}}]
	assert publish._region({}, named)['name'] == 'The region of the result'
	point = [{'args': dict(ARGS, region={'sea_at': [-4, 36.5]}), 'result': {}}]
	assert publish._region({}, point)['name'] == 'Sea at 36.5° N, 4° W'
	assert publish._region({}, point, 'es')['name'] == 'Mar en 36,5° N, 4° O'
	box = [{'args': dict(ARGS, region={'bbox': [-4, 36, -3, 37]}), 'result': {}}]
	assert publish._region({}, box)['name'] == 'Region' and publish._region({}, box, 'es')['name'] == 'Región'


@pytest.mark.skipif(os.name == 'nt', reason='the closed pipes of POSIX')
@pytest.mark.parametrize('command', [['info', 'Chl-a', '--sensor', 'Modis'], ['list'], ['list', '--json']])
def test_a_closed_pipe_is_not_an_error(command):
	"""monitoreo info ... | head: nothing on the standard error, and the exit code that the shells give it."""
	read, write = os.pipe()
	os.close(read)
	run = subprocess.run([sys.executable, '-m', 'monitoreo.cli', *command], stdout=write, stderr=subprocess.PIPE, text=True,
	                     timeout=60, env=dict(os.environ, PYTHONPATH=SRC, PYTHONWARNINGS="ignore::FutureWarning"))
	os.close(write)
	assert run.stderr == '' and run.returncode == cli.CLOSED_PIPE


@pytest.mark.parametrize('command, unknown, said', [
	('image', ['--pixel', '100'], '--scale instead of --pixel'),
	('image', ['--sensr', 'Modis'], '--sensor instead of --sensr'),
	('transect', ['--pixel=100'], '--scale instead of --pixel'),
	('image', ['--regoin', '1', '--sensr', 'Modis'], '--region instead of --regoin, --sensor instead of --sensr'),
])
def test_an_unknown_option_says_where_the_help_of_its_command_is(command, unknown, said, capsys):
	line = ['--line', '[[-4, 36], [-3, 36]]'] if command == 'transect' else ['--region', '389011']
	with pytest.raises(SystemExit) as error:
		cli.main([command, 'NDVI', '--sensor', 'Modis', '--start', '2020-01-01', '--end', '2020-12-31', *line, *unknown])
	unknown = [u for u in unknown if u.startswith('--')]
	err = capsys.readouterr().err
	assert error.value.code == 2 and err.startswith(f'monitoreo {command}: error: ')
	assert err.endswith(f'\nsee monitoreo {command} --help\n') and 'usage' not in err
	assert f'unrecognized arguments: {" ".join(unknown)} (perhaps {said}?)' in err


def test_no_misleading_option_is_suggested(capsys):
	for argv in (['figure', 'NDVI', '--scale', '100'], ['count', 'NDVI', '--stat', 'mean'], ['list', '--palette', 'x']):
		with pytest.raises(SystemExit):
			cli.main(argv)
		assert 'perhaps' not in capsys.readouterr().err, argv


def test_a_mistyped_option_is_said_before_the_missing_ones(capsys):
	with pytest.raises(SystemExit):
		cli.main(['image', 'NDVI', '--regoin', '389011'])
	assert '--regoin (perhaps --region instead of --regoin?)' in capsys.readouterr().err


@pytest.mark.parametrize('name, first', [
	('Clorofila', 'Chl-a'), ('clorofila a', 'Chl-a'), ('Chlorophyll', 'Chl-a'), ('clorofla', 'Chl-a'), ('Chla', 'Chl-a'),
	('NVDI', 'NDVI'), ('precipitación', 'PRECIP'), ('evapotranspiration', None),
])
def test_the_closest_variables_to_an_unknown_one(name, first):
	near = catalog.closest(name)
	assert near and len(near) <= 5
	if first:
		assert near[0].startswith(first + ' (')
	with pytest.raises(KeyError) as error:
		catalog.find(name)
	assert f'{name} is not in the catalog of MonitorEO. The closest ones: {near[0]}' in error.value.args[0]


def test_an_unknown_variable_without_any_close():
	assert catalog.closest('qwxz') == [] and catalog.closest('') == [] and catalog.closest(None) == []
	with pytest.raises(KeyError, match='qwxz with sensor Modis is not in the catalog of MonitorEO. See the list of variables'):
		catalog.find('qwxz', 'Modis')
	with pytest.raises(KeyError, match=r'NDVI with sensor Sentinel-9 is not .* Options: NDVI \(Landsat\)'):
		catalog.find('NDVI', 'Sentinel-9')


def test_info_of_an_unknown_variable_has_no_traceback():
	with pytest.raises(SystemExit) as error:
		cli.main(['info', 'Clorofila'])
	assert str(error.value).startswith('ERROR: Clorofila is not in the catalog of MonitorEO. The closest ones: Chl-a (')


@pytest.mark.parametrize('name', ['NDMI', 'ndmi', 'NDII', 'NDMI Landsat', 'NDMI (Landsat)', 'ndmi_landsat', 'NDMI index',
                                  'Normalized Difference Moisture Index', 'normalised difference infrared index',
                                  'índice de humedad de diferencia normalizada', 'Indice infrarrojo de diferencia normalizada'])
def test_another_name_of_a_variable_leads_to_it(name, capsys):
	"""The NDMI (Wilson & Sader 2002) and the NDII (Hardisky et al. 1983) are the formula of the LSWI: not the NDWI, which
	measures the open water, however similar its letters."""
	near = catalog.closest(name)
	assert len(near) == 1 and near[0].startswith('LSWI (Landsat, Sentinel-2, Modis)')
	with pytest.raises(KeyError) as error:
		catalog.find(name, 'Landsat')
	text = error.value.args[0]
	assert f'{name} with sensor Landsat is not in the catalog' in text and 'It is the LSWI of the catalog, the same formula' in text
	assert 'NDWI' not in text and 'NDSI' not in text
	with pytest.raises(SystemExit) as error:
		cli.main(['info', name])
	assert 'It is the LSWI of the catalog' in str(error.value)
	assert {r['variable'] for r in services.list_variables(text=name)} == {'LSWI'}


@pytest.mark.parametrize('name', ['NDWI', 'moisture', 'Landsat', 'index', 'normalized difference vegetation index', 'soil moisture', ''])
def test_what_is_not_another_name(name):
	assert catalog._named(name) is None


def test_the_search_by_the_name_in_full():
	assert {r['variable'] for r in services.list_variables(text='Normalized Difference Moisture Index')} == {'LSWI'}
	assert {r['variable'] for r in services.list_variables(text='NDMI Landsat')} == {'LSWI'}


@pytest.mark.parametrize('index, sensor, last', [('SPEI3', 'SPEIbase', '2024-12-31'), ('GPP', 'Modis', '2025-12-31'),
                                                 ('PRECIP', 'TerraClimate', '2024-12-31'), ('NDVI', 'Landsat', None)])
def test_the_last_day_of_the_whole_record(index, sensor, last, monkeypatch):
	from monitoreo import coverage
	entry = next(e for e in catalog.variables() if e['index'] == index and e['sensor'] == sensor and
	             (index != 'GPP' or e['col'] == 'MODIS/061/MOD17A3HGF'))
	ends = {'CSIC/SPEI/2_11': '2025-01-01', 'MODIS/061/MOD17A3HGF': '2025-01-01', 'IDAHO_EPSCOR/TERRACLIMATE': '2024-12-01'}
	records = {k: dict(v, end=ends.get(k, v.get('end'))) for k, v in coverage._records().items()}
	monkeypatch.setattr(coverage, '_records', lambda: records)
	assert coverage.record(entry)[1] == last
	assert coverage.record(next(e for e in catalog.variables() if e.get('static'))) is None


def test_the_other_names_are_those_of_the_formula():
	"""Every other name has its variable, is none of the catalog, and the LSWI is the normalized difference of the near
	infrared and SWIR1 in its three sensors."""
	index = {e['index'] for e in catalog.variables()}
	assert set(catalog.OTHER_NAMES.values()) <= index and not set(catalog.OTHER_NAMES) & index
	assert catalog.other_names('lswi') == ['NDMI', 'NDII'] and catalog.other_names('NDWI') == []
	assert {(e['sensor'], e['f']) for e in catalog.variables() if e['index'] == 'LSWI'} == {
		('Landsat', '(SR_B5 - SR_B6) / (SR_B5 + SR_B6)'), ('Sentinel-2', '(B8 - B11)/(B8+B11)'),
		('Modis', '(sur_refl_b02 - sur_refl_b06) / (sur_refl_b02 + sur_refl_b06)')}
	rows = services.list_variables()
	assert {r['variable'] for r in rows if 'other_names' in r} == {'LSWI'}


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_other_names_in_the_app():
	gee = os.path.join(os.path.dirname(__file__), '..', 'gee')
	script = """
	var fs = require('fs'), vm = require('vm'), path = require('path');
	global.ee = {};
	['catalog.js', 'core.js'].forEach(function (f) {
		vm.runInThisContext(fs.readFileSync(path.join(process.argv[1], f), 'utf8'), {filename: f});
	});
	var mo = global.MonitorEO, error;
	try { mo.findEntry('ndmi', 'Landsat'); } catch (e) { error = e.message; }
	console.log(JSON.stringify({error: error, lswi: mo.otherNames('LSWI'), ndwi: mo.otherNames('NDWI')}));
	"""
	run = subprocess.run(['node', '-e', script, gee], capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['lswi'] == catalog.other_names('LSWI') and out['ndwi'] == []
	assert 'It is the LSWI of the catalog, the same formula with another name' in out['error']
