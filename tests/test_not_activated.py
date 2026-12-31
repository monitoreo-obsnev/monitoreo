"""The findings 3, 4 and 19 of the daily check of 30 December 2026: PROJ and GDAL find their data in an environment of
conda that is not activated, a download that fails leaves no temporary file, and the error of a connection without
credentials says that the shared account needs no sign-in."""

import os
import subprocess
import sys

import numpy as np
import pytest

import monitoreo
from monitoreo import areas, grid, services

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src')
CONDA = os.path.isdir(os.path.join(sys.prefix, 'conda-meta'))
DATA = ('PROJ_DATA', 'PROJ_LIB', 'GDAL_DATA')


def _data(prefix, *share):
	for name in ('proj/proj.db', 'gdal/gdalvrt.xsd'):
		path = prefix.joinpath(*share, *name.split('/'))
		path.parent.mkdir(parents=True)
		path.write_text('')
	return str(prefix.joinpath(*share, 'proj')), str(prefix.joinpath(*share, 'gdal'))


@pytest.mark.parametrize('share', [('share',), ('Library', 'share')])  # Linux and macOS, Windows
def test_the_data_of_proj_and_gdal_of_conda(tmp_path, share):
	proj, gdal = _data(tmp_path, *share)
	assert monitoreo._gdal_data({}, str(tmp_path)) == {'PROJ_DATA': proj, 'PROJ_LIB': proj, 'GDAL_DATA': gdal}
	# those of the user, or of the activated environment, are kept
	assert monitoreo._gdal_data({'PROJ_DATA': '/x', 'GDAL_DATA': '/y'}, str(tmp_path)) == {}
	assert monitoreo._gdal_data({'PROJ_LIB': '/x'}, str(tmp_path)) == {'GDAL_DATA': gdal}
	assert monitoreo._gdal_data({}, str(tmp_path / 'none')) == {}


def _run(code, **env):
	"""The output of CODE in another Python, without the variables that conda sets when it is activated."""
	environ = {k: v for k, v in os.environ.items() if k not in DATA}
	run = subprocess.run([sys.executable, '-c', code], env={**environ, 'PYTHONPATH': SRC, **env}, capture_output=True,
	                     text=True)
	assert run.returncode == 0, run.stderr
	return run.stdout.strip()


def test_only_in_an_environment_of_conda(tmp_path):
	"""monitoreo sets them when it is imported, only where the Python is that of an environment of conda: with that of
	the system, a rasterio or a pyproj of pip would read the proj.db of another version of PROJ."""
	proj, _ = _data(tmp_path, 'share')
	code = (f"import os, sys; sys.prefix = sys.base_prefix = {str(tmp_path)!r}; import monitoreo; "
	        "print([os.environ.get(k) for k in ('PROJ_DATA', 'GDAL_DATA')])")
	assert _run(code) == '[None, None]'
	(tmp_path / 'conda-meta').mkdir()
	assert _run(code) == str([proj, str(tmp_path / 'share' / 'gdal')])
	assert _run(code, PROJ_DATA='/mine', GDAL_DATA='/mine too') == "['/mine', '/mine too']"


def test_in_a_venv_made_from_the_python_of_conda(tmp_path):
	"""A venv has no conda-meta: the data are those of its base, if the GDAL that it uses is that of the base. With a GDAL
	of its own, or without any, nothing is set."""
	base, venv, own = tmp_path / 'conda', tmp_path / 'venv', tmp_path / 'venv' / 'own'
	proj, gdal = _data(base, 'share')
	for folder in (base / 'site', own):
		(folder / 'osgeo').mkdir(parents=True)
		(folder / 'osgeo' / '__init__.py').write_text('')
	code = (f"import os, sys; sys.prefix, sys.base_prefix = {str(venv)!r}, {str(base)!r}; sys.path.insert(0, %r); "
	        "import monitoreo; print([os.environ.get(k) for k in ('PROJ_DATA', 'GDAL_DATA')])")
	seen, its_own = code % str(base / 'site'), code % str(own)
	assert _run(seen) == '[None, None]'  # a base that is not of conda
	(base / 'conda-meta').mkdir()
	assert _run(seen) == str([proj, gdal])
	assert _run(its_own) == '[None, None]'
	inner = base / 'envs' / 'venv'  # a venv in a folder of conda
	(inner / 'own' / 'osgeo').mkdir(parents=True)
	(inner / 'own' / 'osgeo' / '__init__.py').write_text('')
	assert _run((code % str(inner / 'own')).replace(repr(str(venv)), repr(str(inner)))) == '[None, None]'
	assert _run((code % str(base / 'site')).replace(repr(str(venv)), repr(str(inner)))) == str([proj, gdal])
	stub = seen.replace('import monitoreo;', "import types; sys.modules['osgeo'] = types.ModuleType('osgeo'); import monitoreo;")
	assert _run(stub) == '[None, None]'
	assert _run(seen, PROJ_DATA='/mine', GDAL_DATA='/mine too') == "['/mine', '/mine too']"


@pytest.mark.skipif(not CONDA, reason='needs the GDAL of an environment of conda')
def test_gdal_writes_a_geotiff_in_a_venv_of_conda(tmp_path):
	"""The same error in a venv made with --system-site-packages from the Python of conda."""
	pytest.importorskip('osgeo')
	subprocess.run([sys.executable, '-m', 'venv', '--system-site-packages', '--without-pip', str(tmp_path / 'venv')],
	               check=True)
	python = tmp_path / 'venv' / ('Scripts' if os.name == 'nt' else 'bin') / ('python.exe' if os.name == 'nt' else 'python')
	environ = {k: v for k, v in os.environ.items() if k not in DATA}
	run = subprocess.run([str(python), '-c', "import monitoreo; from monitoreo import areas; "
	                      "print(areas.srs_of('EPSG:25830').GetName())"], env={**environ, 'PYTHONPATH': SRC},
	                     capture_output=True, text=True)
	assert run.stdout.strip() == 'ETRS89 / UTM zone 30N', run.stderr


@pytest.mark.skipif(not CONDA, reason='needs the GDAL of an environment of conda')
def test_gdal_writes_a_geotiff_without_activating_conda(tmp_path):
	"""The CRS of a GeoTIFF failed with «PROJ: proj_create_from_database: Open of .../share/proj failed»."""
	pytest.importorskip('osgeo')
	assert _run("import monitoreo; from monitoreo import areas; print(areas.srs_of('EPSG:25830').GetName())") == \
	       'ETRS89 / UTM zone 30N'


BOX = grid.Grid('EPSG:25830', 100, 440000, 4470000, 4, 3)


@pytest.fixture
def no_ee(monkeypatch):
	"""grid.download without Earth Engine: its image is not computed."""
	pytest.importorskip('osgeo')

	class Image:
		def __init__(self, *args):
			pass
		select = toFloat = unmask = clipToCollection = lambda self, *args: self
	monkeypatch.setattr(grid.ee, 'Image', Image)
	monkeypatch.setattr(grid, '_compute', lambda img, g, tile, retries=4: np.ones((1, tile[3], tile[2]), np.float32))


def _fails(*args, **kwargs):
	raise RuntimeError('PROJ: proj_create_from_database')


@pytest.mark.parametrize('where', ['projection', 'tile'])
def test_a_failed_download_leaves_no_file(no_ee, monkeypatch, tmp_path, where):
	path = tmp_path / 'px.tif'
	path.write_text('the file that was there')
	monkeypatch.setattr(*((areas, 'srs_of') if where == 'projection' else (grid, '_compute')), _fails)
	with pytest.raises(RuntimeError, match='proj_create'):
		grid.download(None, BOX, str(path))
	assert os.listdir(tmp_path) == ['px.tif'] and path.read_text() == 'the file that was there'


def test_a_download_in_a_folder_that_is_not_there(no_ee, tmp_path):
	with pytest.raises(RuntimeError, match='No such file'):  # the error of GDAL, not another of the cleaning
		grid.download(None, BOX, str(tmp_path / 'none' / 'px.tif'))


def test_a_download_that_ends(no_ee, tmp_path):
	from osgeo import gdal
	grid.download(None, BOX, str(tmp_path / 'px.tif'), bands=['one'], metadata={'a': 1})
	assert [f for f in os.listdir(tmp_path) if '.part' in f] == []
	ds = gdal.Open(str(tmp_path / 'px.tif'))
	assert ds.GetRasterBand(1).GetDescription() == 'one' and ds.GetMetadataItem('a') == '1'
	assert ds.ReadAsArray().tolist() == [[1.0] * 4] * 3 and ds.GetGeoTransform() == BOX.geotransform


def test_a_failed_breaks_map_leaves_no_file(no_ee, monkeypatch, tmp_path):
	"""breaks_map downloads to a temporary file of its own: breaks.tif.part.tif.part.tif stayed."""
	from monitoreo import breaks, coverage, timeseries, variable

	class Regions:
		def geometry(self):
			return None
	monkeypatch.setattr(areas, 'region', lambda region: Regions())
	monkeypatch.setattr(services, '_fit_grid', lambda *args: (BOX, 100))
	monkeypatch.setattr(services, '_left_out', lambda *args: set())
	monkeypatch.setattr(services, '_gaps', lambda *args: set())
	monkeypatch.setattr(timeseries, 'bins', lambda *args: [(f'{y}-01-01', f'{y + 1}-01-01') for y in range(1990, 2021)])
	monkeypatch.setattr(coverage, 'filtered_warning', lambda *args: None)
	monkeypatch.setattr(breaks, 'image', lambda *args: grid.ee.Image())
	for name in ('collection', 'unfiltered', 'step_image'):
		monkeypatch.setattr(variable, name, lambda *args: None)
	monkeypatch.setattr(areas, 'srs_of', _fails)
	with pytest.raises(RuntimeError, match='proj_create'):
		services.breaks_map({'wdpa_id': 1}, 'NDVI', 'Landsat', '1990-01-01', '2020-12-31',
		                    path=str(tmp_path / 'breaks.tif'))
	assert os.listdir(tmp_path) == []


NO_CREDENTIALS = ('Please authorize access to your Earth Engine account by running\n\nearthengine authenticate\n\nin '
                  'your command line, or ee.Authenticate() in Python, and then retry.')
FREE = 'The shared account of MonitorEO needs no sign-in: '


def _error(monkeypatch, project=None, app=None, **env):
	def no_credentials(**kwargs):
		raise services.ee.EEException(NO_CREDENTIALS)
	monkeypatch.setattr(services.ee, 'Initialize', no_credentials)
	monkeypatch.setattr(services, '_project', None)
	monkeypatch.setattr(services, '_shared', False)
	for k in ('EE_PROJECT', 'GOOGLE_CLOUD_PROJECT'):
		monkeypatch.delenv(k, raising=False)
	for k, v in env.items():
		monkeypatch.setenv(k, v)
	monkeypatch.setattr(services, '_app', app)
	with pytest.raises(RuntimeError) as e:
		services.init(project)
	text = str(e.value)
	assert '..' not in text and '\n' not in text and 'and then retry. Run `earthengine authenticate` once' in text
	return text


def test_the_error_without_credentials_offers_the_shared_account(monkeypatch):
	text = _error(monkeypatch, app='cli', EE_PROJECT='ee-ugr-default-project')
	assert 'with the project ee-ugr-default-project: ' in text
	assert text.endswith(FREE + 'to compute with it, unset the variable EE_PROJECT')
	assert _error(monkeypatch, 'mine', 'cli').endswith('to compute with it, give no project')
	assert _error(monkeypatch, 'mine', 'cli', EE_PROJECT='p', GOOGLE_CLOUD_PROJECT='q').endswith(
		'give no project and unset the variables EE_PROJECT and GOOGLE_CLOUD_PROJECT')
	# the project of the settings of the assistant reaches its MCP server as EE_PROJECT: the user did not set it
	assert _error(monkeypatch, app='assistant', EE_PROJECT='p').endswith('leave the project empty in Settings')
	# the package alone, as in NO_PROJECT, with the terms of use of the shared account
	text = _error(monkeypatch, 'mine')
	assert FREE + 'as a user of MonitorEO, init(shared=True)' in text and text.endswith(services.TERMS)


def test_the_errors_of_the_shared_account_have_one_full_stop(monkeypatch):
	def fails():
		raise OSError('no internet.')
	monkeypatch.setattr(services, '_shared_token', fails)
	monkeypatch.setattr(services, '_shared', False)
	with pytest.raises(RuntimeError, match=r'no internet\. Try again later or use your own account'):
		services.init(shared=True)
