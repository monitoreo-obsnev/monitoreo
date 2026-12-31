"""Test of the room of the tables in the windows of the results of the QGIS plugin, without Earth Engine, with the
Python of QGIS (offscreen, seconds):

    PYTHONNOUSERSITE=1 PYTHONPATH=src <python of QGIS> qgis/test_windows_offline.py

(QGIS_APP for another QGIS than /Applications/QGIS-final-4_0_3.app). The windows of a time series and of the other
results (comparison, recovery, anomalies, change map) show at least 5 rows of their table, or all of them if they have fewer, with
a chart, warnings and references, also in a window as low as it can be; the user shares the height between the chart and
the table with the handle between them, and the chart keeps its proportions. The chart of the recovery is that of its
call: annual (one line), in its season and in the direction given.
"""

import datetime as dt
import os
import sys
import tempfile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
APP = os.environ.get('QGIS_APP', '/Applications/QGIS-final-4_0_3.app')
for proj in ('Contents/Resources/proj', 'Contents/Resources/qgis/proj'):
	if os.path.exists(os.path.join(APP, proj, 'proj.db')):
		os.environ.setdefault('PROJ_DATA', os.path.join(APP, proj))
		os.environ.setdefault('PROJ_LIB', os.path.join(APP, proj))
sys.path.insert(0, os.path.join(APP, 'Contents', 'Resources', 'python'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qgis.core import QgsApplication  # noqa: E402
from qgis.PyQt.QtGui import QColor, QImage  # noqa: E402
from qgis.PyQt.QtWidgets import QLabel, QSplitter, QTableWidget  # noqa: E402

app = QgsApplication([], True)
QgsApplication.setPrefixPath(os.path.join(APP, 'Contents', 'MacOS'), True)
app.initQgis()

from monitoreo import charts, parameters  # noqa: E402
from monitoreo_qgis import results  # noqa: E402

folder = tempfile.mkdtemp()
PNG = os.path.join(folder, 'chart.png')
picture = QImage(1500, 675, QImage.Format.Format_RGB32)  # as those of charts.py
picture.fill(QColor('#4f81bd'))
picture.save(PNG)
WARNINGS = ['a warning of the data that needs more than a line of the window to be read ' * 3] * 3
REFERENCES = [{'citation': f'Author, A. ({2000 + i}). The title of a reference. The Journal, {i}, 1-10.'} for i in range(12)]


def shown(dialog):
	"""The rows of the table of DIALOG in sight, and its table."""
	table = dialog.findChild(QTableWidget, 'rows')
	dialog.show()
	app.processEvents()
	return table.viewport().height() / table.rowHeight(0), table


def check(dialog, name):
	least = None
	for height in (dialog.height(), 10):  # as it opens, and as low as it can be
		dialog.resize(dialog.width(), height)
		rows, table = shown(dialog)
		least = min(rows, least or rows)
		assert rows >= min(results.ROWS_SHOWN, table.rowCount()) - 0.01, (name, height, rows, table.rowCount())
	print(f'{name}: {least:.1f} of {table.rowCount()} rows in sight, {dialog.height()} px')


def series(n, **more):
	rows = [{'region': 'Casa de Campo', 'date': f'{2017 + i}-06-01', 'value': 0.4 + i / 100, 'n_pixels': 2000,
	         'n_images': 40, 'coverage': 1.0} for i in range(n)]
	call = parameters.make('time_series', {'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2017-01-01',
	                                       'end': '2025-12-31', 'step': 'annual'})
	return dict({'rows': rows, 'chart': PNG, 'title': 'NDVI Sentinel-2', 'unit': '[unitless]', 'scale': 60, 'ylabel': 'NDVI',
	             'dataset': 'COPERNICUS/S2_SR_HARMONIZED', 'references': REFERENCES, 'credits': [], 'call': call,
	             'step': 'annual', 'maps': [], 'csv': None, 'label': 'NDVI'}, **more)


for n in (9, 2):
	check(results.SeriesDialog(series(n)), f'series of {n} years')
check(results.SeriesDialog(series(9, warnings=WARNINGS)), 'series with warnings')
check(results.SeriesDialog(series(9, chart=None)), 'series without its PNG')

# the chart gives up its height to the table when the user moves the handle, and is never deformed
dialog = results.SeriesDialog(series(30))
before, _ = shown(dialog)
split = dialog.findChild(QSplitter, 'panes')
split.setSizes([150, 2000])
after, _ = shown(dialog)
chart = dialog.findChild(QLabel, 'chart').pixmap()
assert after > before and abs(chart.width() / chart.height() - 1500 / 675) < 0.02, (before, after, chart.size())
print(f'handle: from {before:.1f} to {after:.1f} rows')

PROFILE = [{'region': f'park {i}', 'part': 0, 'key': 'year', 'label': 'year', 'reference': 0.44, 'other': 0.38,
            'difference': -0.06, 'std_reference': 0.02, 'std_other': None, 'n_reference': 4, 'n_other': 1}
           for i in range(8)]
common = {'chart': PNG, 'title': 'NDVI Sentinel-2', 'unit': '[unitless]', 'scale': 60, 'references': REFERENCES,
          'credits': [], 'dataset': 'COPERNICUS/S2_SR_HARMONIZED', 'warnings': WARNINGS, 'label': 'NDVI', 'csv': None}
dialog = results.ResultDialog(dict(common, kind='comparison', profile=PROFILE))
check(dialog, 'comparison')
table = dialog.findChild(QTableWidget, 'rows')
heads = [table.horizontalHeaderItem(i).text() for i in range(table.columnCount())]
assert 'SD between years (reference)' in heads and 'SD between years (other)' in heads, heads
column = heads.index('SD between years (reference)')
assert table.item(0, column).text() == '0.02' and table.item(0, column + 1).text() == '', heads

# the chart of the recovery takes the step, the season and the direction of its result
drawn = []
charts.recovery_png = lambda affected, difference, event, *a, **k: drawn.append((affected, k)) or b''
values = [0.42, 0.47, 0.44, 0.45, 0.36, 0.36, 0.38, 0.40, 0.39]
rows = [{'region': 'Casa de Campo', 'date': f'{2017 + i}-06-01', 'value': v} for i, v in enumerate(values)]
for direction in (None, 'increase'):
	res = dict(common, kind='recovery', series=rows, affected='Casa de Campo', direction=direction, step='annual', event='2021-01-08', reference_years=4, equilibrium=0.05,
	           call={'parameters': {'season': ['06-01', '09-15']}})
	results.recovery_chart(res, os.path.join(folder, 'recovery.png'))
assert [k['annual'] for _, k in drawn] == [True, True], drawn
assert [m['direction'] for m, _ in drawn] == ['decrease', 'increase'], [m['direction'] for m, _ in drawn]
assert all(isinstance(d, dt.date) for d in drawn[0][0]['_series']['dates'])

# the window of a change map (LandTrendr): the hectares of each year, a gap as 2011-2013, and what its summary says
from monitoreo import breaks  # noqa: E402
import numpy as np  # noqa: E402
bands = {'year': [1994, 2011, 2011, 2016, np.nan], 'year_latest': [1994, 2013, 2013, 2016, np.nan],
         'duration_years': [12, 3, 5, 1, np.nan], 'magnitude': [-.1, -.2, -.2, -.3, np.nan]}
found = breaks.summary({k: np.array(v, dtype=float) for k, v in bands.items()}, {'modelled': 5, 'no_vertex': 1}, 9.0)
res = dict(common, kind='changes', title='Greatest decrease of LSWI', resolution=300.0, native_resolution=30.0,
           rows=found['starts'], summary=found, chart=None)
dialog = results.ResultDialog(res)
check(dialog, 'change map')
table = dialog.findChild(QTableWidget, 'rows')
assert [table.item(i, 0).text() for i in range(3)] == ['1994', '2011-2013', '2016'], table.item(1, 0).text()
assert [table.item(1, j).text() for j in range(1, 5)] == ['18', '2', '18', '0'], found['starts']
said = dialog.findChild(QLabel).text()
for text in ('those of the data, of 30 m, are too many', 'with a change: 36 ha', 'abrupt (3 years at most): 27 ha',
             'gradual (more than 3 years)', 'without a vertex', 'any of them'):
	assert text in said, (text, said)
# the steps of a season that crosses the new year are its two years in the tables ('2022-23'), and dates in the CSV
snow = dict(common, kind='series', step='annual', season=['10-01', '06-30'])
rows, columns = results.named_steps(snow, [{'date': '2022-10-01', 'value': 132.0}], [('date', 'Date'), ('value', 'Value')])
assert rows[0]['date'] == '2022-23' and columns[0] == ('date', 'Season'), (rows, columns)
rows, columns = results.named_steps(snow, [{'first_year': 2000, 'last_year': 2024}], [('first_year', 'From'), ('last_year', 'To')])
assert (rows[0]['first_year'], rows[0]['last_year']) == ('2000-01', '2024-25'), rows
plain = [{'date': '2022-06-01', 'value': 1.0}]
assert results.named_steps(dict(snow, season=['06-01', '09-15']), plain, [('date', 'Date')]) == (plain, [('date', 'Date')])
print('names of the seasons that cross the new year: OK', flush=True)
print('OK', flush=True)
os._exit(0)  # QGIS may crash as it closes
