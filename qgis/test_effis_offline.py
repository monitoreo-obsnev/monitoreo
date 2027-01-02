"""Test of the burnt areas of EFFIS in the region of the QGIS plugin without Earth Engine nor the network, with the Python of
QGIS (offscreen, seconds):

    PYTHONNOUSERSITE=1 PYTHONPATH=src <python of QGIS> qgis/test_effis_offline.py

(macOS: /Applications/QGIS-final-4_0_3.app/Contents/MacOS/python, with QGIS_APP for another QGIS). The answers of EFFIS are
faked: it checks the search in the map extent (what it says without any, and the years that could not be searched) and the ID
written by hand: one or several, the map moved to it, a wrong one, one that EFFIS does not have, and one just written when the
computation starts.
"""

import os
import sys
import tempfile
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
APP = os.environ.get('QGIS_APP', '/Applications/QGIS-final-4_0_3.app')
for proj in ('Contents/Resources/proj', 'Contents/Resources/qgis/proj'):
	if os.path.exists(os.path.join(APP, proj, 'proj.db')):
		os.environ.setdefault('PROJ_DATA', os.path.join(APP, proj))
		os.environ.setdefault('PROJ_LIB', os.path.join(APP, proj))
sys.path.insert(0, os.path.join(APP, 'Contents', 'Resources', 'python'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qgis.core import QgsApplication, QgsCoordinateReferenceSystem, QgsRectangle  # noqa: E402
from qgis.gui import QgsMapCanvas, QgsMessageBar  # noqa: E402
from qgis.PyQt.QtWidgets import QMainWindow  # noqa: E402

from qgis_prefix import set_prefix  # noqa: E402

app = QgsApplication([], True)
set_prefix(QgsApplication, APP)
if os.path.isdir(os.path.join(APP, 'Contents', 'PlugIns', 'qgis')):
	QgsApplication.setPluginPath(os.path.join(APP, 'Contents', 'PlugIns', 'qgis'))
app.initQgis()


class Iface:
	def __init__(self):
		self.window = QMainWindow()
		self.canvas = QgsMapCanvas()
		self.bar = QgsMessageBar()

	def mainWindow(self):
		return self.window

	def mapCanvas(self):
		return self.canvas

	def messageBar(self):
		return self.bar

	def addDockWidget(self, area, dock):
		self.window.addDockWidget(area, dock)

	def removeDockWidget(self, dock):
		self.window.removeDockWidget(dock)

	def addToolBarIcon(self, action):
		pass

	def removeToolBarIcon(self, action):
		pass

	def addPluginToWebMenu(self, name, action):
		pass

	def removePluginWebMenu(self, name, action):
		pass


import monitoreo_qgis  # noqa: E402
from monitoreo_qgis import deps  # noqa: E402

deps.setup_path()
from monitoreo import coverage, perimeters, services  # noqa: E402

asked = []
GOMERA = {'effis_id': 8639, 'firedate': '2012-08-04', 'finaldate': None, 'area_ha': 2306.0, 'country': 'ES', 'province': 'La Gomera',
          'commune': 'Alajeró', 'lastupdate': None, 'region': {'effis_id': 8639}}
BOUNDS = {8639: [-17.31, 28.04, -17.19, 28.15], 203085: [-5.25, 36.44, -5.12, 36.55]}


def find_burnt_areas(region=None, country=None, start=None, end=None, min_area_ha=None, limit=50):
	asked.append((region, start, end))
	if start == '1998-01-01':
		coverage._warn('EFFIS only has burnt areas since 2000: the earlier years were not searched', coverage.BurntAreasWarning)
	return [dict(GOMERA)] if start == '2012-01-01' else []


def burnt_areas_of(ids):
	for i in ids:
		if i not in BOUNDS:
			raise ValueError(f'EFFIS has no burnt area {i} (find_burnt_areas finds them)')
	return [dict(GOMERA, effis_id=i, bounds=BOUNDS[i]) for i in ids]


services.init = lambda *args, **kw: 'project'
services.find_burnt_areas = find_burnt_areas
perimeters.burnt_areas_of = burnt_areas_of


iface = Iface()
plugin = monitoreo_qgis.classFactory(iface)
plugin.initGui()
plugin.toggle(True)
dock = plugin.dock
messages = []
_message = dock.message
dock.message = lambda text, lvl='Info', duration=6: (messages.append(f'{lvl}: {text}'), _message(text, lvl, duration))


def wait(timeout=60):
	t0 = time.time()
	app.processEvents()
	while dock.tasks and time.time() - t0 < timeout:
		app.processEvents()
		time.sleep(0.05)
	assert not dock.tasks, 'tasks did not finish'


wait()
dock.region_kind.setCurrentIndex(dock.region_kind.findData('effis'))
assert dock.effis_ids.isVisibleTo(dock.effis_ids.parentWidget()) and dock.effis_row.isVisibleTo(dock.effis_row.parentWidget())
canvas = iface.canvas
canvas.setDestinationCrs(QgsCoordinateReferenceSystem('EPSG:4326'))
canvas.resize(400, 400)
canvas.setExtent(QgsRectangle(-3.62, 36.86, -3.50, 36.93))

# the search in the map extent: none, and what to do then; the years that could not be searched; one of 2012
try:
	dock.region()
	raise SystemExit('a region without a burnt area')
except ValueError as e:
	assert 'or write its ID' in str(e), e
NONE = 'No burnt area of EFFIS in the map extent: move the map, change the year or write its ID'
for year, text in (('2011', f'Info: {NONE}'),
                   ('1998', f'Warning: {NONE}<br>EFFIS only has burnt areas since 2000: the earlier years were not searched'),
                   ('2012', 'Info: 1 burnt area of EFFIS in the map extent')):
	dock.effis_year.setText(year)
	dock.search_effis()
	wait()
	assert messages[-1] == text, messages[-1]
assert dock.region() == {'effis_id': 8639} and asked[-1][1:] == ('2012-01-01', '2012-12-31')
print('search:', dock.effis.currentText())


def write(text):
	"""TEXT in the field of the ID, and Enter."""
	dock.effis_ids.setText(text)
	dock.effis_ids.editingFinished.emit()


# an ID written by hand: chosen at once, then its place and the map there
dock.effis.clear()
write(' 8639 ')
assert dock.effis_ids.text() == '' and dock.region() == {'effis_id': 8639} and dock.effis.currentText() == 'EFFIS 8639'
wait()
assert dock.effis.currentText() == 'EFFIS 8639 · Alajeró, La Gomera, ES · 2012-08-04 · 2,306 ha', dock.effis.currentText()
e = canvas.extent()
assert e.contains(QgsRectangle(*BOUNDS[8639])) and e.width() < 1, e.toString()
assert dock.region_summary() == dock.effis.currentText()
# several: one region
write('203085, 8639, 203085')
wait()
assert dock.region() == {'effis_id': [203085, 8639]} and ' + ' in dock.effis.currentText()
assert canvas.extent().contains(QgsRectangle(-17.31, 28.04, -5.12, 36.55))
# the same ID again: a single entry of the list
n = dock.effis.count()
write('8639')
wait()
assert dock.effis.count() == n and dock.region() == {'effis_id': 8639}
# not a number, and an ID that EFFIS does not have: said, and what was chosen stays
write('Garajonay')
assert messages[-1].startswith('Warning: Burnt area: its ID is a number'), messages[-1]
write('99')
wait()
assert messages[-1].startswith('Warning: Burnt area: EFFIS has no burnt area 99') and dock.effis.count() == n, messages[-1]
assert dock.region() == {'effis_id': 8639}, dock.region()
# written, without Enter, when the computation asks for the region
dock.effis_ids.setText('203085')
assert dock.region() == {'effis_id': 203085}
wait()
print('ID:', dock.effis.currentText())
plugin.unload()
print('OK', flush=True)
os._exit(0)  # QGIS on Linux may crash (exit code 139) while Python takes its windows apart, after the test
