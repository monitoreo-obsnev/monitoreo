"""The attribution of the public tables of Earth Engine that MonitorEO derives from the data of others (the seas of
Marine Regions, monitoreo.seas; the municipalities of the IGN, monitoreo.municipalities): their source, citation,
licence and the modifications made to them, so that whoever exports a table from Earth Engine, without MonitorEO,
keeps them, as their licences ask (CC BY 4.0, section 3(a): the creator, the licence and its URI, and whether the
material was modified).

They go in two places, because an export of Earth Engine keeps the properties of the features but not those of the
asset: in every feature (feature_properties) and in the properties of the asset, with a description (asset_properties).
upload of each module writes them; attribute adds them to a table that is already there, without its harvest."""

LICENSE = 'CC-BY-4.0'  # the SPDX identifier of the licence of both sources
LICENSE_URL = 'https://creativecommons.org/licenses/by/4.0/'
MODIFIED = 'modified by MonitorEO'  # what the property modifications of a feature begins with
PROPERTIES = ('source', 'citation', 'license', 'license_url', 'modifications')  # of every feature (and doi if any)


def feature_properties(source, citation, modifications, doi=None):
	"""The properties of attribution of every feature of a table: SOURCE (the URL of the original data), CITATION,
	the licence (LICENSE, LICENSE_URL), the MODIFICATIONS (a sentence: an export keeps only the properties of the
	features) and the DOI of the data, if any."""
	props = {'source': source, 'citation': citation, 'license': LICENSE, 'license_url': LICENSE_URL,
	         'modifications': f'{MODIFIED}: {modifications}'}
	if doi:
		props['doi'] = f'https://doi.org/{doi}'
	return props


def asset_properties(title, provider, description, features):
	"""The properties of the asset of a table: its TITLE, the PROVIDER of the data, a DESCRIPTION (Markdown, as the
	Code Editor shows it) and those of its FEATURES (feature_properties)."""
	return dict(features, title=title, provider=provider, description=description)


def set_metadata(ee, asset, properties):
	"""Replace the properties of the ASSET of Earth Engine with PROPERTIES, and make it public (every account can read
	it)."""
	ee.data.updateAsset(asset, {'properties': properties}, ['properties'])
	ee.data.setAssetAcl(asset, {'all_users_can_read': True})


def attributed(ee, asset):
	"""Whether the features of the table ASSET carry the properties of attribution (its first feature has license)."""
	first = ee.FeatureCollection(asset).first()
	return first.propertyNames().contains('license').getInfo()


def attribute(asset, features, properties, progress=print, pause=10):
	"""Add the properties of attribution FEATURES to every feature of the table ASSET of Earth Engine, and PROPERTIES
	to the asset, public, without its harvest: the table is exported with them to ASSET_attributed, then ASSET is
	replaced with it (the old one renamed to ASSET_old, the new one to ASSET, and then the old one deleted: for a few
	seconds there is no table, and none is lost if a step fails). An attribute that stopped goes on: a table left as
	ASSET_attributed or ASSET_old without ASSET is renamed back. A table whose features carry them already only gets
	the properties of the asset. Uses the credentials given to ee.Initialize before (those of the owner of the
	project). Returns the state of the export, or None if it was not needed."""
	import time

	import ee
	new, old = f'{asset}_attributed', f'{asset}_old'

	def exists(path):
		try:
			ee.data.getAsset(path)
			return True
		except ee.EEException:
			return False

	if not exists(asset):  # an attribute that stopped between the renames
		ee.data.renameAsset(new if exists(new) else old, asset)
	state = None
	if not attributed(ee, asset):
		if exists(new):
			ee.data.deleteAsset(new)  # of an attribute that stopped before its export ended
		fc = ee.FeatureCollection(asset).map(lambda f: f.set(features))
		task = ee.batch.Export.table.toAsset(fc, asset.rsplit('/', 1)[1] + '_attributed', new)
		task.start()
		if progress:
			progress(f'export of {new} started')
		while (state := ee.data.getTaskStatus(task.id)[0])['state'] in ('READY', 'RUNNING'):
			time.sleep(pause)
		if state['state'] != 'COMPLETED':
			raise RuntimeError(f"{state.get('description')}: {state.get('state')} {state.get('error_message', '')}")
		if exists(old):
			ee.data.deleteAsset(old)
		ee.data.renameAsset(asset, old)
		ee.data.renameAsset(new, asset)
		ee.data.deleteAsset(old)
		if progress:
			progress(f'{asset} replaced')
	elif exists(old):
		ee.data.deleteAsset(old)  # of an attribute that stopped before deleting it
	set_metadata(ee, asset, properties)
	return state
