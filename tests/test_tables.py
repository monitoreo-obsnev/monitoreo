"""The attribution of the public tables of Earth Engine (monitoreo.tables): the source, citation, licence and
modifications of the seas of Marine Regions and of the municipalities of the IGN, in every feature (an export of Earth
Engine keeps them) and in the asset, as CC BY 4.0 asks (section 3(a)). Without Earth Engine: a fake ee."""
import sys
import types

import pytest

from monitoreo import municipalities, seas, tables


def test_the_seas_carry_the_citation_marine_regions_asks_for():
	a = seas.attribution()
	assert a['citation'] == ('Flanders Marine Institute (2024). The intersect of the Exclusive Economic Zones and IHO '
	                         'sea areas, version 5. Available online at https://www.marineregions.org/. '
	                         'https://doi.org/10.14284/699')
	assert a['license'] == 'CC-BY-4.0' and a['license_url'] == 'https://creativecommons.org/licenses/by/4.0/'
	assert a['doi'] == 'https://doi.org/10.14284/699' and a['source'] == 'https://www.marineregions.org/'
	assert a['modifications'].startswith('modified by MonitorEO: ')
	for what in ('dissolved by IHO sea area', f'{seas.TOLERANCE} degrees', f'{seas.LARGE_TOLERANCE} degrees',
	             f'{seas.LARGE_KM2} km2', f'{seas.DIGITS} decimals', 'EPSG:4326'):
		assert what in a['modifications']


@pytest.mark.parametrize('module', [seas, municipalities])
def test_the_asset_has_the_attribution_and_a_description(module):
	m = module.metadata()
	assert {**m, **module.attribution()} == m  # the properties of every feature, also in the asset
	for what in (module.CITATION, tables.LICENSE_URL, module.MODIFICATIONS, module.SOURCE, 'MonitorEO'):
		assert what in m['description']
	assert m['title'] and m['provider']
	assert all(isinstance(v, str) for v in m.values())  # the properties of an asset: text


def test_the_disclaimer_of_marine_regions():
	assert 'no legal value' in seas.metadata()['disclaimer'] and 'navigational' in seas.metadata()['description']


def test_the_municipalities_credit_the_ign():
	a = municipalities.attribution()
	assert 'CC BY 4.0 ign.es' in a['citation'] and 'doi' not in a
	assert f'{municipalities.TOLERANCE} degrees' in a['modifications'] and 'shared lands' in a['modifications']


def fake_ee(monkeypatch, attributed, status=('RUNNING', 'COMPLETED'), assets=None):
	log, states = [], list(status)
	assets = set(assets or ())

	class EEException(Exception):
		pass

	class Collection:
		def __init__(self, path):
			self.path = path

		def first(self):
			return types.SimpleNamespace(propertyNames=lambda: types.SimpleNamespace(
				contains=lambda name: types.SimpleNamespace(getInfo=lambda: attributed and name == 'license')))

		def map(self, f):
			log.append(('map', self.path, f(types.SimpleNamespace(set=lambda props: props))))
			return self

	def get_asset(path):
		if path not in assets:
			raise EEException(path)
		return {'name': path}

	def rename(a, b):
		assets.discard(a)
		assets.add(b)
		log.append(('rename', a, b))

	class Task:
		id = 't'

		def __init__(self, path):
			self.path = path

		def start(self):
			log.append(('export',))
			assets.add(self.path)

	ee = types.SimpleNamespace(
		EEException=EEException, FeatureCollection=Collection,
		data=types.SimpleNamespace(
			getAsset=get_asset, deleteAsset=lambda path: (assets.discard(path), log.append(('delete', path))),
			renameAsset=rename,
			getTaskStatus=lambda i: [{'state': states.pop(0) if len(states) > 1 else states[0], 'description': i}],
			updateAsset=lambda path, a, mask: log.append(('metadata', path, a['properties'], mask)),
			setAssetAcl=lambda path, acl: log.append(('acl', path, acl))),
		batch=types.SimpleNamespace(Export=types.SimpleNamespace(table=types.SimpleNamespace(
			toAsset=lambda fc, description, path: log.append(('to', description, path)) or Task(path)))))
	monkeypatch.setitem(sys.modules, 'ee', ee)
	return log


def test_attribute_adds_the_attribution_to_a_table_that_is_there(monkeypatch):
	asset = 'projects/p/assets/monitoreo/seas_iho'
	log = fake_ee(monkeypatch, attributed=False, assets={asset})
	said = []
	state = seas.attribute(asset, progress=said.append, pause=0)
	assert state['state'] == 'COMPLETED'
	assert log == [('map', asset, seas.attribution()), ('to', 'seas_iho_attributed', asset + '_attributed'), ('export',),
	               ('rename', asset, asset + '_old'), ('rename', asset + '_attributed', asset), ('delete', asset + '_old'),
	               ('metadata', asset, seas.metadata(), ['properties']), ('acl', asset, {'all_users_can_read': True})]
	assert said == [f'export of {asset}_attributed started', f'{asset} replaced']


def test_attribute_of_a_table_with_them_sets_only_the_asset(monkeypatch):
	asset = municipalities.ASSET
	log = fake_ee(monkeypatch, attributed=True, assets={asset})
	assert municipalities.attribute(asset, progress=None, pause=0) is None
	assert log == [('metadata', asset, municipalities.metadata(), ['properties']),
	               ('acl', asset, {'all_users_can_read': True})]


def test_attribute_that_fails_keeps_the_table(monkeypatch):
	log = fake_ee(monkeypatch, attributed=False, status=('FAILED',), assets={'projects/p/assets/t'})
	with pytest.raises(RuntimeError):
		seas.attribute('projects/p/assets/t', progress=None, pause=0)
	assert not [x for x in log if x[0] in ('delete', 'rename', 'metadata')]


@pytest.mark.parametrize('left', ['_attributed', '_old'])
def test_attribute_that_stopped_between_the_renames_goes_on(monkeypatch, left):
	"""A table left as ASSET_attributed (with the attribution) or ASSET_old, without ASSET, is renamed back."""
	asset = 'projects/p/assets/t'
	log = fake_ee(monkeypatch, attributed=True, assets={asset + left})
	assert seas.attribute(asset, progress=None, pause=0) is None
	assert log[0] == ('rename', asset + left, asset) and log[1][0] == 'metadata'


@pytest.mark.parametrize('module', [seas, municipalities])
def test_the_command_line_attribute(module, monkeypatch):
	called = []
	monkeypatch.setitem(sys.modules, 'ee', types.SimpleNamespace(Initialize=lambda c, project: called.append((c, project))))
	monkeypatch.setattr(module, 'attribute', lambda asset: called.append(asset) or 'done')
	module.main(['attribute', '--project', 'p', '--asset', 'projects/p/assets/x'])
	# without --account, the credentials saved by earthengine authenticate (None ignored them: «missing required
	# authentication credential»)
	assert called == [('persistent', 'p'), 'projects/p/assets/x']
