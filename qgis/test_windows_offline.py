"""Test of the room of the tables in the windows of the results of the QGIS plugin, without Earth Engine, with the
Python of QGIS (offscreen, seconds):

    PYTHONNOUSERSITE=1 PYTHONPATH=src <python of QGIS> qgis/test_windows_offline.py

(QGIS_APP for another QGIS than /Applications/QGIS-final-4_0_3.app). The windows of a time series and of the other
results (comparison, recovery, anomalies, change map) show at least 5 rows of their table, or all of them if they have fewer, with
a chart, warnings and references, also in a window as low as it can be; the user shares the height between the chart and
the table with the handle between them, and the chart keeps its proportions. The chart of the recovery is that of its
call: annual (one line), in its season and in the direction given. Without matplotlib, the charts drawn with Qt have dates
that do not overlap, the anomalies have theirs, and the windows of the others say why they have none.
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
from qgis.PyQt.QtWidgets import QLabel, QPushButton, QScrollArea, QSplitter, QTableWidget, QTabWidget, QToolButton  # noqa: E402

from qgis_prefix import set_prefix  # noqa: E402

app = QgsApplication([], True)
set_prefix(QgsApplication, APP)
app.initQgis()

from monitoreo import charts, classes, parameters  # noqa: E402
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
dialog = results.SeriesDialog(series(9, warnings=WARNINGS))  # and with their list open
shown(dialog)
dialog.findChild(QToolButton, 'warnings_button').click()
check(dialog, 'series with its warnings open')
# the warnings closed leave their room to the chart: as wide as without them, but for a line
widths = []
for warned in ([], WARNINGS):
	dialog = results.SeriesDialog(series(9, warnings=warned))
	dialog.resize(900, 700)
	shown(dialog)
	widths.append(dialog.findChild(QLabel, 'chart').pixmap().width())
assert widths[1] > 0.8 * widths[0], widths
check(results.SeriesDialog(series(9, chart=None)), 'series without its PNG')

# a chart of several panels (the area of three classes by year): as wide as the window, scrolling what does not fit, in a
# higher window; that of one panel, whole, as before
steps = [{'region': 'park', 'date': f'{y}-01-01', 'class': k, 'label': label, 'ha': 100.0 * k + y - 2000, 'percent': 10.0,
          'coverage': 1.0} for y in range(2001, 2025) for k, label in ((1, 'below 0.1'), (2, '0.1 to 0.2'), (3, '0.2 or more'))]
tall = os.path.join(folder, 'tall.png')
charts.area_steps_png(steps, {}, tall, 'Area by class')
areas = {'kind': 'areas', 'rows': steps, 'title': 'LSWI Landsat', 'label': 'Area by class', 'unit': '[unitless]', 'scale': 30,
         'references': REFERENCES, 'warnings': WARNINGS, 'chart': tall, 'summary': [
	         {'region': name, 'class': k, 'label': label} for name in ('park', 'buffer') for k, label in enumerate('abc')]}
summary_text, classes.summary_text = classes.summary_text, lambda i: f"{i['region']}, {i['label']}: " + 'the first and last hectares ' * 9
dialog = results.ResultDialog(areas)
check(dialog, 'area by class of three classes by year')
dialog = results.ResultDialog(areas)
dialog.show()
app.processEvents()
chart, place = dialog.findChild(QLabel, 'chart'), dialog.findChild(QScrollArea, 'tall_chart')
drawn = chart.pixmap().width() / chart.pixmap().devicePixelRatio()
assert drawn > 0.9 * min(place.viewport().width(), 940) and drawn > 800, (drawn, place.viewport().width())
assert place.verticalScrollBar().maximum() > 0 or place.viewport().height() >= chart.height()
lines = dialog.findChild(QLabel, 'areas_summary')  # its key figures, of two regions: some lines, and the others by scrolling
assert lines.height() > lines.parent().height() and lines.parent().height() < 6 * lines.fontMetrics().lineSpacing()
assert place.height() >= 220, place.height()
if os.environ.get('TEST_OUT'):
	dialog.grab().save(os.path.join(os.environ['TEST_OUT'], 'areas_window.png'))
one_panel = results.ResultDialog(dict(areas, chart=PNG))
classes.summary_text = summary_text
assert one_panel.findChild(QScrollArea, 'tall_chart') is None and one_panel.height() <= dialog.height()
print(f'area by class of three classes: chart of {drawn:.0f} px wide in a window {dialog.height()} px high')

# the trends of six zones: the test of their differences in a tab beside them, so that the chart can be read (it was 307 px wide in a
# window of 980)
trend = {'feature': 'park', 'zone_ha': 100.0, 'part': 0, 'label': 'year', 'n': 26, 'tau': 0.4, 'z': 3.0, 'p_value': 0.01, 'significant': True,
         'slope': 0.002, 'intercept': 0.5, 'first_year': 2000, 'last_year': 2025}
zoned = {'kind': 'trends', 'rows': [dict(trend, region=f'park: {z}', zone=z, zone_label=f'zone {z}') for z in range(6)], 'title': 'NDVI Landsat',
         'label': 'Trends', 'unit': '[unitless]', 'scale': 30, 'chart': PNG, 'references': REFERENCES, 'warnings': WARNINGS,
         'data_source': 'the data of the values, in a line', 'zones_note': 'The trend differs in 1 of 15 pairs of zones ' * 8, 'zone_differences': [
	         dict(trend, region='park', zone_label='zone 0', other_zone_label=f'zone {z}', p_adjusted=0.5) for z in range(1, 16)]}
check(results.ResultDialog(zoned), 'trends of six zones')
dialog = results.ResultDialog(zoned)
shown(dialog)
drawn = dialog.findChild(QLabel, 'chart').pixmap()
drawn = drawn.width() / drawn.devicePixelRatio()
assert drawn > 450, drawn
tabs = dialog.findChild(QTabWidget, 'tables')
assert [tabs.tabText(i) for i in range(tabs.count())] == ['Trends', 'Differences between the zones'] and tabs.currentIndex() == 0
assert tabs.widget(1).objectName() == 'zone_differences' and tabs.widget(1).rowCount() == 15
assert dialog.findChild(QLabel, 'zones_note').isVisible()  # whether they differ, in sight with both
if os.environ.get('TEST_OUT'):
	dialog.grab().save(os.path.join(os.environ['TEST_OUT'], 'zones_window.png'))
alone = results.ResultDialog(dict(zoned, zone_differences=[]))  # no pair to compare: no tabs
assert alone.findChild(QTabWidget, 'tables') is None and alone.findChild(QTableWidget, 'rows')
print(f'trends of six zones: chart of {drawn:.0f} px wide in a window {dialog.height()} px high')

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

# the window of the recovery: its two panels and the labels of the years in sight, without scrolling, at 1000 x 800
two = os.path.join(folder, 'two.png')
picture = QImage(1500, 1060, QImage.Format.Format_RGB32)  # as that of charts.recovery_png with a control
picture.fill(QColor('#4f81bd'))
picture.save(two)
rows = [dict({k: 0.5 for k, _ in results.RECOVERY_COLUMNS}, series=s, region=s, direction='decrease', n_reference=8)
        for s in ('affected', 'control', 'difference')]
res = dict(common, kind='recovery', rows=rows, title='Recovery of NBR Landsat after 2012-08-04 | ' + 'annual median, ' * 5, chart=two)
check(results.ResultDialog(res), 'recovery')
dialog = results.ResultDialog(res)
dialog.resize(1000, 800)
shown(dialog)
chart = dialog.findChild(QLabel, 'chart')
drawn = chart.pixmap().size() / chart.pixmap().devicePixelRatio()
assert dialog.height() == 800 and dialog.findChild(QScrollArea, 'tall_chart') is None
assert drawn.height() <= chart.height() and abs(drawn.width() / drawn.height() - 1500 / 1060) < 0.02, (drawn, chart.size())
assert chart.visibleRegion().boundingRect().height() == chart.height() and drawn.width() > 600, (drawn, chart.size())
print(f'recovery at 1000 x 800: chart of {drawn.width()} x {drawn.height()} px, whole')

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
assert table.columnCount() == 5 and 'start not seen' not in said, said
# the changes that start at the first year with data of their pixels: their own column, and «≤ 1994» in what it says
found = breaks.summary({k: np.array(v, dtype=float) for k, v in bands.items()}, {'modelled': 5, 'no_vertex': 1}, 9.0,
                       from_first=np.array([1, 0, 0, 0, np.nan]))
dialog = results.ResultDialog(dict(res, rows=found['starts'], summary=found))
table = dialog.findChild(QTableWidget, 'rows')
assert table.horizontalHeaderItem(5).text() == 'Start not seen (ha)' and table.item(0, 5).text() == '9', found['starts']
said = dialog.findChild(QLabel).text()
assert 'most from ≤ 1994 (' in said and 'start not seen: ' in said, said
# the dates of the charts drawn with Qt: a year for each step of an annual series, only those that fit
years = [dt.date(2001 + i, 10, 1) for i in range(26)]
assert results.date_ticks(years)[:2] == [(dt.date(2001, 10, 1), '2001'), (dt.date(2002, 10, 1), '2002')]
assert len(results.date_ticks(years[:3] + years[5:])) == 26  # also the years without a value
months = [dt.date(2020 + i // 12, i % 12 + 1, 1) for i in range(30)]
assert [label for _, label in results.date_ticks(months)][:3] == ['2020-01', '2020-04', '2020-07']
assert [label for _, label in results.date_ticks([dt.date(2015 + i // 12, i % 12 + 1, 1) for i in range(72)])] == \
	[f'{y}-01' for y in range(2015, 2021)]
cut = results.date_ticks([dt.date(2000, 2, 24)] + [dt.date(y, 1, 1) for y in range(2001, 2027)])  # the first year, cut
assert cut[:2] == [(dt.date(2000, 2, 24), '2000'), (dt.date(2001, 1, 1), '2001')] and len(cut) == 27, cut[:3]
cut = results.date_ticks([dt.date(2000, 2, 24)] + [dt.date(y, 10, 1) for y in range(2000, 2026)])  # and its season
assert cut[0] == (dt.date(2000, 10, 1), '2000') and len(cut) == 26, cut[:3]
short = [dt.date(2024, 2, 1), dt.date(2024, 3, 1)]  # without the first day of a quarter
assert [label for _, label in results.date_ticks(short)] == ['2024-02-01', '2024-03-01']
assert [label for _, label in results.date_ticks([dt.date(2020, 12, 1), dt.date(2021, 1, 1)])] == ['2021-01']
assert results.date_ticks(short[:1]) == [(short[0], '2024-02-01')]  # a single step
assert results.fitting([0, 30, 60, 90], [28] * 4) == [0, 2] and results.fitting([0, 40, 80], [28] * 3) == [0, 1, 2]
assert results.fitting([0, 1, 2], [50] * 3) == [0] and results.fitting([], []) == []
written = []  # the x of the labels of the dates that draw_dates writes
plain = results.fitting


def fitting(marks, widths, gap=8):
	kept = plain(marks, widths, gap)
	written.append([(marks[i] - widths[i] / 2, marks[i] + widths[i] / 2) for i in kept])
	return kept


results.fitting = fitting
snow = [{'region': 'park', 'date': f'{d}', 'value': 150 - i, 'n_pixels': 756, 'n_images': 300} for i, d in enumerate(years)]
for bars in (False, True):
	for width in (300, 820, 1600):
		written.clear()
		chart = results.ChartWidget(snow, 'SCD', 'days', bars=bars, source='MODIS')
		chart.resize(width, 320)
		chart.grab()
		labels = written[-1]
		assert len(labels) > 3 and all(a[1] < b[0] for a, b in zip(labels, labels[1:])), (width, labels)
		if os.environ.get('TEST_OUT') and width == 820:
			chart.grab().save(os.path.join(os.environ['TEST_OUT'], f"annual_{'bars' if bars else 'line'}.png"))
print('dates of the charts of Qt:', len(labels), 'of 26 years at 1600 px')

# the anomalies without matplotlib: a panel per region, brown below 0 and green above, and Save chart
zs = [(-1) ** i * (0.3 + i % 5 / 2) for i in range(26)]
rows = [{'region': g, 'date': f'{d}', 'value': 150.0, 'reference_mean': 150.0, 'reference_std': 5.0, 'reference_n': 20,
         'z': None if i == 4 else z, 'coverage': 0.3 if i == 9 else 1.0} for g in ('park', 'buffer')
        for i, (d, z) in enumerate(zip(years, zs))]
res = dict(common, kind='anomalies', rows=rows, episodes=[], threshold=1.5, colours=['8c510a', '01665e'], chart=None,
           title='Anomalies of the snow cover days', data_source='MODIS/061/MOD10A1')
dialog = results.ResultDialog(res)
check(dialog, 'anomalies without matplotlib')
assert isinstance(dialog.chart, results.AnomaliesWidget) and list(dialog.chart.panels) == ['park', 'buffer']
assert len(dialog.chart.panels['park']) == 25 and sum(low for _, _, low in dialog.chart.panels['park']) == 1
assert dialog.findChild(QLabel, 'no_chart') is None
dialog.chart.resize(820, 420)
image = dialog.chart.grab().toImage()
seen = {QColor(image.pixel(x, y)).name() for x in range(0, image.width(), 2) for y in range(image.height())}
assert {'#8c510a', '#01665e'} <= seen, seen
saved = os.path.join(os.environ.get('TEST_OUT') or folder, 'anomalies.png')
results.QFileDialog.getSaveFileName = staticmethod(lambda *a: (saved, ''))
next(b for b in dialog.findChildren(QPushButton) if b.text() == 'Save chart…').click()
assert os.path.getsize(saved) > 1000
for more in ([], [dict(rows[0], z=None)], [dict(rows[1], region=f'r{i}') for i in range(6)]):  # no values, many regions
	chart = results.AnomaliesWidget(more, 1.5)
	chart.resize(300, 220)
	chart.grab()
assert chart.left_out == 2 and len(chart.panels) == 4
with_png = results.ResultDialog(dict(res, chart=PNG))
assert with_png.chart is None and with_png.findChild(QLabel, 'chart') is not None

# the other windows say that their chart needs matplotlib, only if QGIS has not got it
spec = results.importlib.util.find_spec
for there in (False, True):
	results.importlib.util.find_spec = lambda name, *a: (object() if there else None) if name == 'matplotlib' else spec(name, *a)
	dialog = results.ResultDialog(dict(common, kind='comparison', profile=PROFILE, chart=None))
	why = dialog.findChild(QLabel, 'no_chart')
	assert (why is None) == there and (there or 'needs matplotlib' in why.text())
	assert results.without_chart(dict(kind='comparison', chart=PNG)) is None
	assert results.without_chart(dict(kind='trends', chart=None, rows=[])) is None
	assert results.without_chart(dict(kind='stats', chart=None)) is None  # a table, with matplotlib too
	assert results.without_chart(dict(kind='zones', chart=None, rows=[{'mode': 3}])) is None
results.importlib.util.find_spec = spec
# the steps of a season that crosses the new year are its two years in the tables ('2022-23'), and dates in the CSV
snow = dict(common, kind='series', step='annual', season=['10-01', '06-30'])
rows, columns = results.named_steps(snow, [{'date': '2022-10-01', 'value': 132.0}], [('date', 'Date'), ('value', 'Value')])
assert rows[0]['date'] == '2022-23' and columns[0] == ('date', 'Season'), (rows, columns)
rows, columns = results.named_steps(snow, [{'first_year': 2000, 'last_year': 2024}], [('first_year', 'From'), ('last_year', 'To')])
assert (rows[0]['first_year'], rows[0]['last_year']) == ('2000-01', '2024-25'), rows
summer = [{'date': '2022-06-01', 'value': 1.0}]
assert results.named_steps(dict(snow, season=['06-01', '09-15']), summer, [('date', 'Date')]) == (summer, [('date', 'Date')])
winter = ['10-01', '06-30']  # and in the charts drawn with Qt
assert [label for _, label in results.date_ticks(years, season=winter)][:2] == ['2001-02', '2002-03']
assert results.date_ticks(years[:1], season=winter) == [(years[0], '2001-02')]
assert [label for _, label in results.date_ticks([dt.date(2000, 1, 1), dt.date(2000, 10, 1)], season=winter)] == ['1999-00', '2000-01']
dialog = results.ResultDialog(dict(res, step='annual', season=winter))
drawn_with = dialog.chart
assert drawn_with.season == winter
drawn_with.resize(820, 420)
drawn_with.grab()
if os.environ.get('TEST_OUT'):
	drawn_with.grab().save(os.path.join(os.environ['TEST_OUT'], 'anomalies_season.png'))
print('names of the seasons that cross the new year: OK', flush=True)
print('OK', flush=True)
os._exit(0)  # QGIS may crash as it closes
