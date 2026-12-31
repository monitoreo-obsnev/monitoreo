"""Where the QGIS of the tests of this folder (test_*.py) is: QGIS looks for its data providers (WMS...), its projections and
its resources in its prefix, and without them a layer of tiles fails and is not of the provider wms."""

import os


def set_prefix(application, app):
	"""Give QgsApplication (APPLICATION, before initQgis) the prefix of QGIS: QGIS_PREFIX_PATH if it is set, that of the
	macOS application APP if it is there and, if not (Linux, conda), none: QGIS finds its own."""
	mac = os.path.join(app, 'Contents', 'MacOS')
	prefix = os.environ.get('QGIS_PREFIX_PATH') or (mac if os.path.isdir(mac) else None)
	if prefix:
		application.setPrefixPath(prefix, True)
