"""Test of the Spanish interface of the QGIS plugin (monitoreo_qgis/i18n.py) without Earth Engine, with the Python of
QGIS (offscreen, seconds):

    PYTHONNOUSERSITE=1 PYTHONPATH=src <python of QGIS> qgis/test_spanish_offline.py

(macOS: /Applications/QGIS-final-4_0_3.app/Contents/MacOS/python, with QGIS_APP for another QGIS). With a Spanish
locale of QGIS, the plugin loads its translation (i18n/monitoreo_es.qm, built by qgis/translate.py): its tabs, groups,
buttons, checkboxes and lists in Spanish, with the same values for the services; the options of the false discovery
rate of the trend map (one threshold of the p-values or the other); the translator removed when the plugin is
unloaded; and English with another language. qgis/test_plugin.py computes with Earth Engine.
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

from qgis.core import QgsApplication  # noqa: E402
from qgis.gui import QgsMapCanvas, QgsMessageBar  # noqa: E402
from qgis.PyQt.QtWidgets import QCheckBox, QGroupBox, QLabel, QMainWindow, QPushButton  # noqa: E402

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
from monitoreo_qgis import deps, i18n  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import translate  # noqa: E402

i18n_sources, spanish = set(translate.texts()), translate.read_ts()
deps.setup_path()
from monitoreo import services  # noqa: E402

services.init = lambda *args, **kw: 'project'
print('language of this QGIS:', repr(i18n.qgis_language()))

# Spanish: the plugin as QGIS starts it with a Spanish locale (classFactory installs the translator)
i18n.qgis_language = lambda: 'es'
iface = Iface()
plugin = monitoreo_qgis.classFactory(iface)
assert i18n.lang() == 'es' and i18n.tr('Trend map') == 'Mapa de tendencia'
plugin.initGui()
assert plugin.action.toolTip() == 'MonitorEO: series temporales y mapas de Google Earth Engine'
plugin.toggle(True)
dock = plugin.dock
tabs = [dock.tabs.tabText(i) for i in range(dock.tabs.count())]
assert tabs[:3] == ['Datos', 'Series', 'Mapas'] and 'Incendio' in tabs and 'Acerca de' in tabs, tabs
titles = {b.title() for b in dock.findChildren(QGroupBox)}
assert {'Variable y periodo', 'Filtros de píxeles', 'Tendencias (Mann-Kendall y Sen)', 'Opciones del mapa'} <= titles, titles
buttons = {b.text() for b in dock.findChildren(QPushButton)}
assert {'Calcular la serie temporal', 'Mapa de tendencia', 'Tabla de tendencias de la región'} <= buttons, buttons
checks = {b.text() for b in dock.findChildren(QCheckBox)}
assert 'o los significativos con FDR q =' in checks, checks


def widths(dock):
	"""{tab: the least width of its page (pixels)}: over WIDTH, the panel scrolls sideways beside the map."""
	return {dock.tabs.tabText(i): dock.tabs.widget(i).widget().minimumSizeHint().width() for i in range(dock.tabs.count())}


# the panel follows the font: 450 pixels with that of macOS, some more with a wider one (456 with the DejaVu Sans of Linux)
WIDTH = max(450, round(1.7 * dock.fontMetrics().horizontalAdvance('The quick brown fox jumps over the lazy dog')))
assert max(widths(dock).values()) <= WIDTH, widths(dock)


def whole(field, text='2000-10-01'):
	"""Whether TEXT is read whole in the QLineEdit FIELD, in a panel of WIDTH pixels."""
	from qgis.PyQt.QtWidgets import QStyle, QStyleOptionFrame
	option = QStyleOptionFrame()
	field.initStyleOption(option)
	inside = field.style().subElementRect(QStyle.SubElement.SE_LineEditContents, option, field).width()
	return inside - 4 >= field.fontMetrics().horizontalAdvance(text)  # 2 pixels of margin at each side


def dates_whole(dock):
	from qgis.PyQt.QtWidgets import QApplication
	dock.resize(WIDTH, 900)
	QApplication.processEvents()
	return [whole(w) for w in (dock.anomaly_start, dock.anomaly_end)]


assert dates_whole(dock) == [True, True], (dock.anomaly_start.width(), dock.anomaly_end.width())
assert 'tasa de falsos descubrimientos' in dock.trend_fdr.toolTip()  # the whole text of a short label
dock.tabs.setCurrentIndex(0)  # the empty Project field says that the shared account computes, in a panel of WIDTH pixels too
dock.resize(WIDTH, 900)
app.processEvents()
assert dock.project.placeholderText() == 'cuenta compartida' and whole(dock.project, dock.project.placeholderText()), dock.project.width()
print('least widths of the tabs:', widths(dock))
# the lists in Spanish, with the same values: the arguments of the services do not change
steps = [(dock.step.itemText(i), dock.step.itemData(i)) for i in range(dock.step.count())]
assert steps == [('Mensual', 'monthly'), ('Anual', 'annual'), ('16 días', '16-day'),
                 ('Diario (días con imágenes)', 'daily')], steps
themes = [dock.theme.itemText(i) for i in range(dock.theme.count())]
assert themes[0] == services.themes('es')[0]['name'] and 'Todas las variables' in themes, themes
messages = []
dock.message = lambda text, lvl='Info', duration=6: messages.append(text)
dock.region = lambda: {'bbox': [-3.62, 36.86, -3.5, 36.93]}  # a region without a layer
call = dock.call_of('trend_map')
assert call, messages
analysis, args = call
assert analysis == 'download_trend' and args['step'] in ('annual', 'monthly', '16-day'), args

# the false discovery rate: one threshold of the p-values or the other, its q only with it
dock.trend_alpha.setChecked(True)
assert not dock.trend_fdr.isChecked() and not dock.trend_fdr_q.isEnabled()
dock.trend_fdr.setChecked(True)
assert not dock.trend_alpha.isChecked() and dock.trend_fdr_q.isEnabled()
dock.trend_fdr_q.setValue(0.05)
analysis, args = dock.call_of('trend_map')
assert (args['alpha'], args['fdr']) == (None, 0.05), args
assert 'FDR q = 0.05' in dock.trend_options_box.title() or 'FDR q = 0.05' in dock.trend_options_box.summary(), \
	dock.trend_options_box.title()
dock.trend_fdr.setChecked(False)

# no text of the plugin with a translation is shown in English
english = sorted(t for t in {w.text() for w in dock.findChildren(QLabel)} | buttons | checks
                 if t in i18n_sources and t == i18n.tr(t) != spanish[t][0])  # not those that are the same
assert not english, english

plugin.unload()
assert i18n.lang() == 'en' and i18n.tr('Trend map') == 'Trend map'  # the translator out with the plugin

# English: with another language of QGIS, the texts of the code
i18n.qgis_language = lambda: 'fr'
plugin = monitoreo_qgis.classFactory(iface)
plugin.initGui()
plugin.toggle(True)
assert i18n.lang() == 'en' and plugin.dock.tabs.tabText(0) == 'Data'
assert max(widths(plugin.dock).values()) <= WIDTH, widths(plugin.dock)
print('least widths of the tabs:', widths(plugin.dock))
plugin.unload()
print('OK', flush=True)
os._exit(0)  # QGIS on Linux may crash (exit code 139) while Python takes its windows apart, after the test
