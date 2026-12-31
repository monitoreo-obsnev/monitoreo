"""Test of the button «Whole record» and of the search of the list Variable of the QGIS plugin without Earth Engine, with the
Python of QGIS (offscreen, seconds):

    PYTHONNOUSERSITE=1 PYTHONPATH=src <python of QGIS> qgis/test_period_offline.py

(macOS: /Applications/QGIS-final-4_0_3.app/Contents/MacOS/python, with QGIS_APP for another QGIS). It checks the period
that the button puts for each variable of the catalog (monitoreo.coverage.record) and for the data of Earth Engine by
their ID, that choosing a variable does not change it, and that NDMI and NDII find the LSWI.
"""

import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
APP = os.environ.get('QGIS_APP', '/Applications/QGIS-final-4_0_3.app')
for proj in ('Contents/Resources/proj', 'Contents/Resources/qgis/proj'):
	if os.path.exists(os.path.join(APP, proj, 'proj.db')):
		os.environ.setdefault('PROJ_DATA', os.path.join(APP, proj))
		os.environ.setdefault('PROJ_LIB', os.path.join(APP, proj))
sys.path.insert(0, os.path.join(APP, 'Contents', 'Resources', 'python'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qgis.core import QgsApplication, QgsSettings  # noqa: E402
from qgis.gui import QgsMapCanvas, QgsMessageBar  # noqa: E402
from qgis.PyQt.QtCore import QDate, Qt  # noqa: E402
from qgis.PyQt.QtWidgets import QGroupBox, QMainWindow  # noqa: E402

from qgis_prefix import set_prefix  # noqa: E402

app = QgsApplication([], True)
set_prefix(QgsApplication, APP)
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
from monitoreo import catalog, coverage, services  # noqa: E402
from monitoreo_qgis.dock import item_index  # noqa: E402

services.init = lambda *args, **kw: 'project'
iface = Iface()
plugin = monitoreo_qgis.classFactory(iface)
plugin.initGui()
plugin.toggle(True)
dock = plugin.dock
today = QDate.currentDate().toString('yyyy-MM-dd')


def pick(text):
	i = dock.variable.findText(text, Qt.MatchFlag.MatchStartsWith)
	assert i >= 0, text
	dock.variable.setCurrentIndex(i)


def period():
	return dock.start.date().toString('yyyy-MM-dd'), dock.end.date().toString('yyyy-MM-dd')


# «Whole record»: the dates of the catalog of the variable chosen, only when it is pressed
dock.start.setDate(QDate(2020, 1, 1))
dock.end.setDate(QDate(2021, 12, 31))
pick('NDVI · Landsat')
assert period() == ('2020-01-01', '2021-12-31')  # choosing a variable does not change the period
assert dock.whole_record.isEnabled() and '1984-03-16' in dock.whole_record.toolTip() and today in dock.whole_record.toolTip()
dock.whole_record.click()
assert period() == ('1984-03-16', today), period()
pick('NDVI · Sentinel-2')
dock.whole_record.click()
assert period() == ('2017-03-28', today), period()
dock.theme.setCurrentIndex(item_index(dock.theme, None))  # «All the variables»
for i in range(dock.variable.count()):  # every variable: those of coverage.dates, greyed out without them
	dock.variable.setCurrentIndex(i)
	v = dock.variable.currentData()
	d = coverage.record(catalog.find(None, ref=v['ref']))
	assert dock.whole_record.isEnabled() == bool(d), v
	assert dock.whole_record.isEnabled() != bool(v.get('static')), v
	if d:
		dock.whole_record.click()
		assert period() == (d[0], min(d[1] or today, today)), (v, period())
print('whole record of', dock.variable.count(), 'variables: OK')

# the data of Earth Engine by their ID: the dates of their record, or greyed out without one
for asset, first in (('ECMWF/ERA5_LAND/MONTHLY_AGGR', '1950-02-01'), ('ESA/WorldCover/v200', '2021-01-01'),
                     ('users/nobody/unknown', None)):
	entry = {'custom': True, 'asset': asset, 'static': False}
	dock.variable.setItemData(dock.variable.currentIndex(), entry)
	found = dock.record_dates()
	assert (found or [None])[0] == first, (asset, found)
	assert asset != 'ESA/WorldCover/v200' or found[1] == '2021-12-31', found  # its end in the catalog is 2022-01-01
dock.put_whole_record()  # without dates: a message, and the period stays
dock.theme.setCurrentIndex(dock.theme.findData('vegetation'))
dock.theme.setCurrentIndex(item_index(dock.theme, None))

# the search of the list Variable: by any part of the text, also the other names of the LSWI
pick('NDVI · Sentinel-2')
edit = dock.variable.lineEdit()
assert dock.variable.isEditable() and edit.text() == dock.variable.itemText(dock.variable.currentIndex())
count = dock.variable.count()
search = dock.variable.completer()
for text, found in (('ndmi', 'LSWI (= NDMI, NDII) · '), ('NDII', 'LSWI (= NDMI, NDII) · ')):
	search.setCompletionPrefix(text)
	rows = [search.completionModel().index(i, 0).data() for i in range(search.completionCount())]
	assert rows and all(r.startswith(found) for r in rows), rows
	pick('NDVI · Sentinel-2')
	edit.setText(text)
	edit.returnPressed.emit()
	assert dock.variable.currentData()['variable'] == 'LSWI' and edit.text().startswith(found), edit.text()
pick('NDVI · Sentinel-2')
edit.setText('nothing like this')  # not a variable: the one chosen comes back, and the list has no new item
assert dock.variable_summary().startswith('NDVI · Sentinel-2'), dock.variable_summary()
edit.editingFinished.emit()
assert edit.text().startswith('NDVI · Sentinel-2') and dock.variable.currentData()['variable'] == 'NDVI'
edit.setText('nothing like this')
edit.returnPressed.emit()
assert edit.text().startswith('NDVI · Sentinel-2') and dock.variable.count() == count
dock.theme.setCurrentIndex(dock.theme.findData('vegetation'))  # the LSWI is of the water: its theme too
pick('NDVI · Sentinel-2')
edit.setText('ndmi')
edit.returnPressed.emit()
assert dock.variable.currentData()['variable'] == 'LSWI' and dock.theme.currentData() == 'water'
assert edit.text() == dock.variable.itemText(dock.variable.currentIndex())
where = [dock.where[0]['variable'].itemText(i) for i in range(dock.where[0]['variable'].count())]
assert 'LSWI (= NDMI, NDII) · Landsat' in where, where
for theme, text, variable, sensor in (('snow', 'CF', 'CF', None), ('vegetation', 'et', 'ET', None), ('vegetation', 'NDMI Landsat', 'LSWI', 'Landsat'),
                                      ('vegetation', 'normalized difference moisture index', 'LSWI', None), (None, 'ndvi modis', 'NDVI', 'Modis')):
	dock.theme.setCurrentIndex(item_index(dock.theme, theme))
	edit.setText(text)
	edit.returnPressed.emit()
	v = dock.variable.currentData()
	assert v['variable'] == variable and sensor in (None, v['sensor']), (text, v)
print('search of the variables: OK')
plugin.unload()
print('OK', flush=True)
os._exit(0)  # QGIS on Linux may crash (exit code 139) while Python takes its windows apart, after the test
