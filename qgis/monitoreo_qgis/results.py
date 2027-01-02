"""Windows of the results: chart, table and buttons to save the CSV and the chart. The chart of a time series is the
PNG of monitoreo (matplotlib), made in the main thread, or, when QGIS has no matplotlib, one drawn with Qt, as that of
the anomalies; those of the other results are only the PNG (without matplotlib, the window has its table and says why it
has no chart).
Those of a series and of trends add to the map that of its whole period or of each of its dates or parts of the year
(of a series, also the true colour of its images, under it or alone). That of a burn severity has the hectares of
each class of the USGS (dNBR) or of Miller & Thode 2007 (RdNBR, and under them its statistics), with its colour, or the
statistics of the RBR. That of an animation (services.timelapse) plays its GIF, with the date and the images of each
frame. The results of the data of Earth Engine outside the catalog (given by their ID) are those of a
variable, named by their ID and band, with the unit given (if any) and without true colour. Each window says, under
its first line, which data its values come from («Data: ...», data_source: the Earth Engine collections and their
product level, as its chart) and the warnings of its period, in orange (days without images of its data: see
monitoreo.coverage; several of them, in a line that opens their list), and ends with the references of its result (monitoreo.references), with the links of their
DOIs, and the parameters of its analysis (monitoreo.parameters), which Copy parameters and Save parameters… give as
JSON and which are saved next to its CSV, GeoTIFF, GIF or perimeter (<name>.parameters.json)."""

import datetime as dt
import importlib.util
import json
import math
import os
import shutil

from qgis.PyQt.QtCore import QPointF, QRectF, QSize, Qt
from qgis.PyQt.QtGui import QColor, QFont, QFontMetrics, QIcon, QMovie, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from qgis.PyQt.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel,
                                 QPushButton, QScrollArea, QSizePolicy, QSplitter, QTableWidget, QTableWidgetItem, QTabWidget, QTextBrowser,
                                 QToolButton, QVBoxLayout, QWidget)

from .i18n import tr

COLUMNS = [('region', 'Region'), ('date', 'Date'), ('value', 'Value'), ('n_pixels', 'Pixels'), ('n_images', 'Images')]
# the seasonal profile by day of the year of one or two variables (services.time_series with doy and interannual or
# other_variable): a row per region, variable and step of the year, as the table of its report
PROFILE_COLUMNS = [('region', 'Region'), ('variable', 'Variable'), ('label', 'Step of the year'),
                   ('doy', 'Day of the year'), ('value', 'Value'), ('unit', 'Unit'), ('n_years', 'Years')]
PROFILE_COLOURS = ('#1f77b4', '#d62728')  # its left and right axes, as charts.doy_profile_png
MONTH_STARTS = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]  # day of the year of the first of each month
COLORS = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']
YEARS = ['#fde725', '#5ec962', '#21918c', '#3b528b', '#440154']  # the years: from the oldest (light) to the newest
TREND_COLUMNS = [('region', 'Region'), ('label', 'Part of the year'), ('n', 'Years'), ('tau', "Kendall's τ"),
                 ('z', 'Z'), ('p_value', 'p-value'), ('significant', 'Significant'),
                 ('slope', "Sen's slope (per year)"), ('intercept', 'Initial value (Sen)'), ('first_year', 'First year'),
                 ('last_year', 'Last year')]
# a trend by zones: the feature and its zone, and the trend of the difference between each pair of them
TREND_ZONE_COLUMNS = [('feature', 'Region'), ('zone_label', 'Zone'), ('zone_ha', 'Area (ha)')] + TREND_COLUMNS[1:]
DIFFERENCE_COLUMNS = [('region', 'Region'), ('label', 'Part of the year'), ('zone_label', 'Zone'),
                      ('other_zone_label', 'Other zone'), ('n', 'Years'),
                      ('slope', "Sen's slope of zone − other zone (per year)"), ('p_value', 'p-value'),
                      ('p_adjusted', 'p-value corrected (Holm)'), ('significant', 'They differ'),
                      ('p_ar1_adjusted', 'p (MK-AR1, Holm)')]
REGION_DIFFERENCE_COLUMNS = [('region', 'Region'), ('other_region', 'Other region'), ('label', 'Part of the year'), ('n', 'Years'),
                             ('slope', "Sen's slope of region − other region (per year)")] + DIFFERENCE_COLUMNS[6:]
# the columns of some trend tests (monitoreo.trends.TESTS), shown when they have values, and the names of the tests
TEST_COLUMNS = [('n_ratio', 'n/n*'), ('r1', 'r1 (TFPW)'), ('p_ar1', 'p (MK-AR1)'), ('phi', 'φ (MK-AR1)'),
                ('other_metric', 'Other metric'), ('slope_other', "Sen's slope with it"), ('p_other', 'p with it'),
                ('p_change', 'p of a change of slope'), ('change_year', 'Changes about'), ('slope_until', "Sen's slope until then"),
                ('p_until', 'p until then'), ('slope_since', "Sen's slope since then"), ('p_since', 'p since then'),
                ('step_year', 'Or a step in')]
TEST_SHORT = {'mk': 'Mann-Kendall', 'mk-ar1': 'MK-AR1', 'hamed-rao': 'Hamed-Rao', 'tfpw': 'TFPW'}  # monitoreo.trends.TEST_SHORT
COMPARISON_COLUMNS = [('region', 'Region'), ('label', 'Part of the year'), ('reference', 'Reference period'),
                      ('other', 'Other period'), ('difference', 'Difference'),
                      ('std_reference', 'SD between years (reference)'), ('std_other', 'SD between years (other)'),
                      ('n_reference', 'Years of the reference'), ('n_other', 'Years of the other'),
                      ('coverage_reference', 'Coverage (reference)'), ('coverage_other', 'Coverage (other)')]
BURN_COLUMNS = [('region', 'Region'), ('label', 'Class (USGS)'), ('dnbr_min', 'dNBR from'), ('dnbr_max', 'dNBR to'),
                ('ha', 'Hectares'), ('no_data_ha', 'Hectares without data'), ('no_data_percent', '% without data')]
RBR_COLUMNS = [('region', 'Region'), ('mean', 'Mean'), ('median', 'Median'), ('std', 'Standard deviation'),
               ('cv', 'Coefficient of variation (%)'), ('p10', 'Percentile 10'), ('p90', 'Percentile 90'),
               ('min', 'Minimum'), ('max', 'Maximum'), ('ha', 'Hectares with values'),
               ('no_data_ha', 'Hectares without data'), ('no_data_percent', '% without data')]
# the RdNBR: the hectares of the classes of Miller & Thode 2007 and, under them, its statistics (those of the RBR)
RDNBR_COLUMNS = [('region', 'Region'), ('label', 'Class (Miller & Thode 2007)'), ('rdnbr_min', 'RdNBR from'),
                 ('rdnbr_max', 'RdNBR to'), ('ha', 'Hectares'), ('no_data_ha', 'Hectares without data'),
                 ('no_data_percent', '% without data')]
AREA_COLUMNS = [('region', 'Region'), ('date', 'Date'), ('label', 'Class'), ('group_label', 'Biome'), ('from_label', 'From (first year)'),
                ('to_label', 'To (other year)'), ('landcover', 'Land cover'), ('value_from', 'From'),
                ('value_to', 'To'), ('ha', 'Hectares'), ('percent', '% of the area with classes'), ('by_chance_ha', 'Hectares expected by chance'),
                ('coverage', 'Coverage'), ('no_data_ha', 'Hectares without data'), ('n_images', 'Images'),
                ('partial', 'Incomplete step'), ('low_coverage', 'Sees less of the region or days')]
SUMMARY_LINES = 8  # the key figures of the areas through time in their window, at most (the table has every step)
# the zones: the bands of a fixed layer, or the classes of a categorical layer; of a categorical variable, its majority
# class in each zone (mode_label)
ZONE_COLUMNS = [('region', 'Region'), ('zone_label', 'Zone'), ('p25', 'Percentile 25'), ('p50', 'Median'),
                ('p75', 'Percentile 75'), ('mean', 'Mean'), ('mode_label', 'Majority class'), ('n_pixels', 'Pixels')]
# the statistics of the whole region (services.region_stats without zones), of a categorical variable its majority
# class (mode_label)
STATS_COLUMNS = [('region', 'Region'), ('mean', 'Mean'), ('std', 'Standard deviation'),
                 ('cv', 'Coefficient of variation (%)'), ('min', 'Minimum'), ('p5', 'Percentile 5'), ('p50', 'Median'),
                 ('p95', 'Percentile 95'), ('max', 'Maximum'), ('mode', 'Majority class'), ('mode_label', 'Majority class'),
                 ('n_pixels', 'Pixels'), ('coverage', 'Coverage')]
# the standardized anomalies of each step and their episodes (services.anomalies)
ANOMALY_COLUMNS = [('region', 'Region'), ('date', 'Date'), ('value', 'Value'), ('reference_mean', 'Reference mean'),
                   ('reference_std', 'Reference standard deviation'), ('reference_n', 'Reference values'), ('z', 'z'),
                   ('p_value', 'p (predictive t)'), ('in_reference', 'In the reference'),
                   ('coverage', 'Coverage')]
EPISODE_COLUMNS = [('region', 'Region'), ('sign', 'Sign'), ('start', 'Start'), ('end', 'End'), ('steps', 'Steps'),
                   ('peak', 'Peak z'), ('intensity', 'Intensity (sum of z)'), ('mean_z', 'Mean z')]
# the metrics of the recovery after a disturbance (services.recovery_metrics; all of them in its CSV)
RECOVERY_COLUMNS = [('series', 'Series'), ('region', 'Region'), ('direction', 'Direction'),
                    ('n_reference', 'Years of the reference'), ('S95', 'S95'),
                    ('minimum_effect', 'Minimum effect'),
                    ('impact_pct', 'Impact (%)'), ('impact_mad', 'Impact (MAD)'), ('DIT_years', 'DIT (years)'), ('RRT_years', 'RRT (years)'),
                    ('RET_years', 'RET (years)'), ('recovered_pct', 'Recovered (%)')]
# when the changes of a change map started (services.breaks_map, breaks.summary)
CHANGE_COLUMNS = [('years', 'First year of the change'), ('ha', 'Hectares'), ('pixels', 'Pixels'),
                  ('abrupt_ha', 'Abrupt, 3 years at most (ha)'), ('gradual_ha', 'Gradual, more than 3 years (ha)'), ('from_first_ha', 'Start not seen (ha)')]
IMAGE_COLUMNS = [('region', 'Region'), ('date', 'Date'), ('n_images', 'Images'),
                 ('observations', 'Valid observations per pixel with data'),
                 ('observations_all', 'Valid observations per pixel of the region'), ('coverage', 'Coverage'), ('n_pixels', 'Pixels')]
SUMMARY_COLUMNS = [('region', 'Region'), ('n_steps', 'Steps'), ('n_images', 'Images'),
                   ('steps_without_data', 'Steps without data'), ('observations_min', 'Minimum observations'),
                   ('observations_median', 'Median observations'), ('coverage_min', 'Minimum coverage')]
TRANSECT_COLUMNS = [('distance_m', 'Distance (m)'), ('value', 'Value'), ('elevation', 'Elevation (m)'),
                    ('lon', 'Longitude'), ('lat', 'Latitude')]
FRAME_COLUMNS = [('frame', 'Frame'), ('label', 'Date'), ('date', 'First day'), ('images', 'Images')]
# with the colour range of each frame (services.timelapse: each frame its own, by default), if the animation has them
FRAME_RANGE_COLUMNS = [('min', 'Colours from'), ('max', 'Colours to')]
# the layers of a map: that of the variable, its true colour (services.download_rgb) or both (the true colour under it)
MAP_KINDS = [('Index', 'index'), ('True colour (RGB)', 'rgb'), ('Both', 'both')]
KINDS_TIP = ('Index: the map of the variable. True colour (RGB): the red, green and blue surface reflectance of the '
             'same images (sensor, dates, pixel filters and metric) and of the same pixels as the index, the three '
             'bands stretched together between their percentiles 2 and 98 (or those of the Colour range of the group Map, '
             'if changed). Both: the true colour, and the index on top of it')


def unit_label(res, per_year=False):
	"""The unit of the values of RES for the text of its window ('[NDVI]', 'mm'; with PER_YEAR, that of a trend):
	'unit not given' for the data of Earth Engine outside the catalog computed without one."""
	unit = res.get('unit') or ''
	if not unit:
		return 'unit not given'
	return f'{unit} per year' if per_year else unit


def ylabel(res):
	"""Title of the y axis of the charts of RES: the axis title of the catalog with the unit (e.g. 'Snow Cover
	Frequency (SCF) [%]'), or the unit (None for the data of Earth Engine outside the catalog without one)."""
	return res.get('ylabel') or res.get('unit') or None


def profile_of(res):
	"""The seasonal profile by day of the year of the time series RES (a list of rows of timeseries.doy_profile), or
	None if it has none (a line per year, or a series by date)."""
	return res.get('profile') if isinstance(res.get('profile'), list) else None


def other_ylabel(res):
	"""Title of the right y axis of the profile RES (that of its other variable, other_variable), or None."""
	names = res.get('variables') or []
	return res.get('other_ylabel') or ((res.get('units') or {}).get(names[1]) if len(names) > 1 else None) or None


def season_of(res):
	"""The season of the annual steps of RES when it crosses the new year (from October to June), whose steps are named
	'2022-23' (monitoreo.composite.season_of), or None: the others are named by their date."""
	from monitoreo import composite
	args = res.get('args') or {}
	return composite.season_of(res.get('step') or args.get('step'), res.get('season') or args.get('season'))


def named_steps(res, rows, columns):
	"""The ROWS and the COLUMNS of a table of RES with the names of its steps ('2022-23', see season_of) instead of their
	dates or of the year in which they start; as they are, without such a season. The CSV keeps the dates."""
	from monitoreo import composite
	season = res.get('season') or (res.get('args') or {}).get('season')
	years = ('first_year', 'last_year', 'change_year', 'step_year') if composite.crosses_year(season) else ()  # of the trends, of any step
	days = ('date', 'start', 'end') if season_of(res) else ()
	if not years and not days:
		return rows, columns
	rows = [{**r, **{k: composite.step_name(r[k], 'annual', season) for k in days if r.get(k)},
	         **{k: composite.year_name(r[k], season) for k in years if r.get(k) is not None}} for r in rows]
	titles = {**({'date': 'Season'} if days else {}), 'first_year': 'First season', 'last_year': 'Last season'}
	return rows, [(k, titles.get(k, title)) for k, title in columns]


def chart_png(res, path):
	"""PNG of the chart of the time series RES made by monitoreo with matplotlib (a line per year over the days of the
	year, or its seasonal profile with a y axis for each variable; the snow cover days with a bar per step, RES['bars']),
	or None without matplotlib (or if it fails): then the dialog draws it with Qt. Call it from the main thread."""
	try:
		from monitoreo import charts
		source = res.get('data_source')  # the line «Data: ...» under the chart
		if profile_of(res) is not None:  # a line per variable, the other on a right axis
			charts.doy_profile_png(res['profile'], path, title=res['title'], ylabel=ylabel(res),
			                       other_ylabel=other_ylabel(res), ylim=res.get('ylim'), other_ylim=res.get('other_ylim'),
			                       source=source)
		elif bool(res['rows']) and 'doy' in res['rows'][0]:  # a line per year over the days of the year
			charts.doy_png(res['rows'], path, title=res['title'], ylabel=ylabel(res), ylim=res.get('ylim'),
			               source=source)
		else:
			charts.time_series_png(res['rows'], path, title=res['title'], ylabel=ylabel(res), source=source,
			                       bars=bool(res.get('bars')), season=season_of(res), step=res.get('step'))
		return path
	except Exception:
		return None


def images_png(res, path):
	"""PNG of the chart of the count of images RES (services.image_count): the valid observations of each step as bars,
	or None without matplotlib (or if it fails). Call it from the main thread."""
	try:
		from monitoreo import charts
		drawn = [dict(r, value=r['observations']) for r in res['rows']]
		charts.time_series_png(drawn, path, title=res['title'], ylabel='Valid observations per pixel with data',
		                       source=res.get('data_source'), bars=True, season=season_of(res), step=res.get('step'))
		return path
	except Exception:
		return None


def series_text(res):
	"""What the window of the time series RES says over its chart: its title, unit, pixel size and number of values; of
	a seasonal profile, those of each variable, the range of its axis, and its steps of the year."""
	profile = profile_of(res)
	if profile is None:
		return f"{res['title']} · {unit_label(res)} · pixels of {res['scale']:g} m · {len(res['rows']):,} values"
	names = res.get('variables') or list(dict.fromkeys(r['variable'] for r in profile))
	units, scales = res.get('units') or {}, res.get('scales') or {}
	parts = [res['title']]
	for k, (name, lim) in enumerate(zip(names, (res.get('ylim'), res.get('other_ylim')))):
		axis = ('left axis: ' if k == 0 else 'right axis: ') if len(names) > 1 else ''
		scale = scales.get(name)
		parts.append(f"{axis}{name}, {units.get(name) or 'unit not given'}"
		             + (f', pixels of {scale:g} m' if isinstance(scale, (int, float)) else '')
		             + (f', y from {lim[0]:g} to {lim[1]:g}' if lim else ''))
	parts.append(f"{res.get('interannual') or 'median'} of {len(res['rows']):,} values of each year in "
	             f"{len(profile):,} steps of the year")
	return ' · '.join(parts)


def trends_png(res, path):
	"""PNG of the yearly values and Sen lines of the trends RES (or None). Call it from the main thread."""
	try:
		from monitoreo import charts
		charts.trends_png(res['yearly'], res['rows'], path, title=res['title'], ylabel=ylabel(res),
		                  source=res.get('data_source'), season=res.get('season'))
		return path
	except Exception:
		return None


def comparison_png(res, step, path):
	"""PNG of the comparison of periods RES by part of the year (or None). Call it from the main thread."""
	try:
		from monitoreo import charts
		labels = {r['part']: (r['key'] if step == '16-day' else r['label'][:3]) for r in res['profile']}
		charts.comparison_png(res['profile'], labels, path, title=res['title'], ylabel=ylabel(res), names=res['names'],
		                      source=res.get('data_source'), rows=res.get('rows'), season=res.get('season'))
		return path
	except Exception:
		return None


def map_row(res, add_map):
	"""Row of the window of the series or trends RES with its maps (res['maps']: that of its whole period and those of
	each of its dates or parts of the year) and the button that adds the chosen one (ADD_MAP(res, map, significant,
	kind)); in a series whose images have a true colour (res['rgb'], see services.has_rgb), also the list Layer: its
	index, its true colour or both (KIND, see MAP_KINDS). None if it has no maps."""
	if add_map is None or not res.get('maps'):
		return None
	trends = res.get('kind') == 'trends'
	row = QHBoxLayout()
	row.addWidget(QLabel(tr('Map of')))
	choice = QComboBox()
	choice.setObjectName('map_choice')
	for m in res['maps']:
		choice.addItem(m['label'])
	row.addWidget(choice, 1)
	significant = QCheckBox(tr('Significant pixels only (p < 0.05)')) if trends else None
	if significant:
		row.addWidget(significant)
	kind = None
	if not trends and res.get('rgb'):
		row.addWidget(QLabel(tr('Layer')))
		kind = QComboBox()
		kind.setObjectName('map_kind')
		for label, value in MAP_KINDS:
			kind.addItem(label, value)
		kind.setToolTip(KINDS_TIP + ', with the same days in the Temporal Controller. With Same colours in every map '
		                'of a series or trends (group Map), the true colour maps of this result are stretched as its '
		                'first one, so that its dates can be compared')
		row.addWidget(kind)
	b = QPushButton(tr('Add to the map'))
	b.setToolTip(("Temporary GeoTIFF with Sen's slope, τ, Z, p-value, intercept and number of years of each pixel"
	              if trends else 'Temporary GeoTIFF with the values of each pixel'
	                             + (' (or, with Layer, its true colour)' if kind else '')
	                             + ', with its dates in the Temporal Controller of QGIS') + ' (queryable with the Identify '
	             'Features tool), in the group of this result, each map with its own colours (the Colour range of the group '
	             + ('Trends' if trends else 'Map') + ': by default its percentiles 1 and 99) or, with Same colours in every '
	             'map of a series or trends (group Map), those of its first map, so that they can be compared')
	b.clicked.connect(lambda: add_map(res, res['maps'][choice.currentIndex()],
	                                  bool(significant and significant.isChecked()),
	                                  kind.currentData() if kind else 'index'))
	row.addWidget(b)
	return row


def _cell(v):
	if v is None:
		return ''
	if isinstance(v, bool):
		return 'yes' if v else 'no'
	return f'{v:.6g}' if isinstance(v, float) else str(v)


def parameters_text(p):
	"""The parameters P of an analysis (see monitoreo.parameters) as the JSON text of their files."""
	return json.dumps(p, ensure_ascii=False, indent=2)


def result_parameters(res):
	"""The parameters of the analysis of the result RES (see monitoreo.parameters): those the panel computed it with
	(res['call']) or else those that monitoreo wrote next to its files (res['parameters'], the path of their JSON);
	None if it has neither."""
	if isinstance(res.get('call'), dict):
		return res['call']
	path = res.get('parameters')
	if isinstance(path, str) and os.path.exists(path):
		from monitoreo import parameters
		try:
			return parameters.read(path)
		except (OSError, ValueError):
			return None
	return None


def write_parameters(p, path):
	"""Write the parameters P of an analysis to the JSON file PATH. Returns PATH."""
	with open(path, 'w', encoding='utf-8') as f:
		f.write(parameters_text(p) + '\n')
	return path


def save_file(src, path, res):
	"""Copy the file SRC of the result RES to PATH and, if it is its CSV, its GeoTIFF, its GIF or its perimeter (the
	polygons of the burned area), its README next to it (<name>.README.txt), which explains its columns, bands or
	fields and how to cite it, and the parameters of its analysis (<name>.parameters.json), to repeat it in any tool. If
	they are there for another file of the same name (bloom.pdf, for bloom.tif), with the extension (bloom.tif.README.txt)."""
	from monitoreo.parameters import SUFFIX
	from monitoreo.readme import SUFFIX as README, TITLE, readme_path
	shutil.copyfile(src, path)
	if src not in (res.get('csv'), res.get('file'), res.get('gif'), res.get('perimeter')):
		return
	readme, target = res.get('readme'), readme_path(path)
	if isinstance(readme, str) and os.path.exists(readme):
		with open(readme, encoding='utf-8') as f:  # with the name of the copy, that of the file it explains
			text = f.read().replace(os.path.basename(src), os.path.basename(path))
		first, _, rest = text.partition('\n')  # that of a result with several files names the first of them
		if first.startswith(TITLE):
			text = TITLE + os.path.basename(path) + '\n' + rest
		with open(target, 'w', encoding='utf-8') as f:
			f.write(text)
	p = result_parameters(res)
	if p:
		write_parameters(p, target[:-len(README)] + SUFFIX)


def save_drawn(dialog, chart, name):
	"""Save the CHART of the window DIALOG, drawn with Qt, as a PNG chosen by the user (by default, NAME)."""
	path, _ = QFileDialog.getSaveFileName(dialog, tr('Save'), name, 'PNG (*.png)')
	if path:
		chart.grab().save(path, 'PNG')


def value_text(name, value, limit=240):
	"""The parameter NAME of value VALUE in a line: its JSON; a region of GeoJSON, its features and their names; long
	values cut at LIMIT characters (Copy parameters gives them whole)."""
	fc = value.get('geojson') if name == 'region' and isinstance(value, dict) else None
	if isinstance(fc, dict):
		features = fc.get('features') if fc.get('type') == 'FeatureCollection' else [fc]
		names = [str((f.get('properties') or {}).get('name', '')) for f in features or [] if isinstance(f, dict)]
		shown = ', '.join(n for n in names[:5] if n) + ('…' if len(names) > 5 else '')
		return f"GeoJSON of {len(names)} feature{'' if len(names) == 1 else 's'}" + (f' ({shown})' if shown else '')
	text = json.dumps(value, ensure_ascii=False)
	return text if len(text) <= limit else text[:limit] + '…'


def parameters_html(p):
	"""The parameters P of an analysis (see monitoreo.parameters) as rich text: the analysis and a line per parameter,
	name: value."""
	from .helptexts import esc
	rows = ''.join(f'<li><b>{esc(k)}</b>: {esc(value_text(k, v))}</li>' for k, v in p['parameters'].items())
	return (f"<p><b>Parameters of the analysis</b> {esc(p['analysis'])} (MonitorEO {esc(p.get('monitoreo') or '?')}; "
	        'the same names in Python, R, the command line, the MCP server and the Earth Engine app)</p>'
	        f'<ul>{rows}</ul>')


def data_warnings(res):
	"""The warnings of the period of the result RES (its days without images of its data, see monitoreo.coverage):
	[texts]."""
	found = res.get('warnings') if isinstance(res, dict) else None
	return [str(w) for w in found if w] if isinstance(found, list) else []


WARNINGS_HEIGHT = 150  # pixels, at most, of the open list of the warnings of a result (it scrolls)


def notes_box(res):
	"""The data of the values of the result RES («Data: ...», its data_source) and the warnings of its period, in orange
	(the colours of the theme: see theme), over its chart, or None if it has neither. A single warning is there whole;
	several are a line, «4 warnings», that opens and closes their list, so that they leave their room to the chart."""
	from html import escape
	from . import theme
	warned = data_warnings(res)
	orange = lambda w: f'<span style="color: {theme.warning()};">⚠ {escape(w)}</span>'
	parts = [f'<span style="color: {theme.muted()};">Data: {escape(str(res["data_source"]))}</span>'] \
		if res.get('data_source') else []
	if len(warned) == 1:
		parts.append(orange(warned[0]))
	if not parts and not warned:
		return None
	box = QWidget()
	lay = QVBoxLayout(box)
	lay.setContentsMargins(0, 0, 0, 0)
	lay.setSpacing(2)
	if parts:
		label = QLabel('<br>'.join(parts))
		label.setWordWrap(True)
		label.setTextFormat(Qt.TextFormat.RichText)
		label.setObjectName('data_notes')
		lay.addWidget(label)
	if len(warned) > 1:
		button = QToolButton()
		button.setObjectName('warnings_button')
		button.setText('⚠ ' + tr('%n warnings: click to read them').replace('%n', str(len(warned))))
		button.setCheckable(True)
		button.setAutoRaise(True)
		button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
		button.setArrowType(Qt.ArrowType.RightArrow)
		button.setStyleSheet(f'QToolButton {{ color: {theme.warning()}; font-weight: bold; }}')
		texts = QTextBrowser()
		texts.setObjectName('warnings')
		texts.setHtml(''.join(f'<p style="margin: 0 0 6px 0;">{orange(w)}</p>' for w in warned))
		texts.setFixedHeight(WARNINGS_HEIGHT)
		texts.hide()

		def show(opened):
			button.setArrowType(Qt.ArrowType.DownArrow if opened else Qt.ArrowType.RightArrow)
			texts.setVisible(opened)
		button.toggled.connect(show)
		lay.addWidget(button)
		lay.addWidget(texts)
	box.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)  # the rest of the window, for the chart
	return box


def references_box(res):
	"""A box with the disclaimer of MonitorEO, the references and credits of the result RES (with the links of their
	DOIs) and the parameters of its analysis, or None if it has neither of them."""
	from .helptexts import cite_html, disclaimer_html, esc
	links = [m for m in res.get('manual') or [] if isinstance(m, dict) and m.get('url')]  # what each variable is
	text = ('<p><b>What it is (manual of MonitorEO):</b> ' + ' · '.join(
		f'<a href="{esc(m["url"])}">{esc(m["title"])}</a>' for m in links) + '</p>' if links else '') + \
		cite_html(res.get('references'), res.get('credits') or (), 'References (cite them with this result)')
	p = result_parameters(res)
	if p:
		text += parameters_html(p)
	if not text:
		return None
	box = QTextBrowser()
	box.setObjectName('details')
	box.setOpenExternalLinks(True)
	box.setHtml(f'<p>{disclaimer_html()}</p>' + text)
	box.setMinimumHeight(60)
	box.setMaximumHeight(130)
	return box


ROWS_SHOWN = 5  # the rows of its table that the window of a result shows at least (all of them if it has fewer)


class Picture(QLabel):
	"""The chart of a result (the PNG PATH), as big as its place in the window lets it, up to WIDTH pixels wide as it
	opens, and never deformed."""

	def __init__(self, path, width):
		super().__init__()
		self.picture = QPixmap(path)
		self.wanted = QSize(width, round(width * self.picture.height() / max(self.picture.width(), 1)))
		self.setAlignment(Qt.AlignmentFlag.AlignCenter)
		self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
		self.setObjectName('chart')

	def sizeHint(self):
		return self.wanted

	def minimumSizeHint(self):
		return QSize(240, 150)

	def resizeEvent(self, event):
		super().resizeEvent(event)
		if not self.picture.isNull() and self.width() > 0 and self.height() > 0:
			ratio = self.devicePixelRatioF()
			drawn = self.picture.scaled(self.size() * ratio, Qt.AspectRatioMode.KeepAspectRatio,
			                            Qt.TransformationMode.SmoothTransformation)
			drawn.setDevicePixelRatio(ratio)
			self.setPixmap(drawn)


TALL = 0.55  # the height of a chart over its width from which it has several panels (those of one have 0.45 to 0.5)


class TallPicture(QScrollArea):
	"""The chart PATH of several panels (the area of each class by year), as wide as its place in the window, up to WIDTH pixels,
	so that it is always read: what does not fit in the height is seen by scrolling."""

	def __init__(self, path, width):
		super().__init__()
		self.chart = Picture(path, width)
		self.setWidget(self.chart)
		self.setWidgetResizable(True)
		self.setFrameShape(QFrame.Shape.NoFrame)
		self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
		self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)  # its width does not depend on it: no flicker
		self.setObjectName('tall_chart')

	def sizeHint(self):
		return self.chart.sizeHint()

	def minimumSizeHint(self):
		return QSize(240, 220)  # about a panel in sight

	def resizeEvent(self, event):
		wanted = self.chart.wanted
		width = min(self.viewport().width(), wanted.width())
		self.chart.setMinimumHeight(round(width * wanted.height() / max(wanted.width(), 1)))
		super().resizeEvent(event)


class Lines(QScrollArea):
	"""The LABEL of several lines over a chart, LINES of them in sight at most, and the others by scrolling: the chart keeps its
	room with several regions and classes."""
	LINES = 5

	def __init__(self, label):
		super().__init__()
		self.label = label
		self.setWidget(label)
		self.setWidgetResizable(True)
		self.setFrameShape(QFrame.Shape.NoFrame)
		self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
		self.setFixedHeight(self.most())  # before the window is shown, or it would open higher than the screen

	def most(self):
		return self.LINES * self.label.fontMetrics().lineSpacing() + 4

	def resizeEvent(self, event):
		super().resizeEvent(event)
		width = self.width() - self.verticalScrollBar().sizeHint().width()  # as if it scrolled: its height does not depend on it
		self.setFixedHeight(min(self.most(), max(self.label.heightForWidth(width), self.label.fontMetrics().lineSpacing())))


def chart_of(path, width, whole=False):
	"""The widget of the chart PATH of a result, up to WIDTH pixels wide: a Picture, or a TallPicture if it has several
	panels (not with WHOLE: that of the recovery, whose two panels are read together, over the same years, and the Sankey diagram
	of the changes of a land cover map, a single one)."""
	picture = QPixmap(path)
	return (TallPicture if picture.height() > TALL * picture.width() and not whole else Picture)(path, width)


def rows_height(table, rows=ROWS_SHOWN):
	"""The height with which TABLE shows its header and ROWS of its rows (or all of them, if it has fewer)."""
	n = max(1, min(rows, table.rowCount()))
	shown = sum(table.rowHeight(i) for i in range(n)) if table.rowCount() else table.verticalHeader().defaultSectionSize()
	return (table.horizontalHeader().sizeHint().height() + shown + 2 * table.frameWidth() + 2
	        + table.horizontalScrollBar().sizeHint().height())


def panes(chart, table, others=None):
	"""The CHART of a result over its TABLE, with a handle between them to share the height as the user wants; the
	table keeps at least ROWS_SHOWN rows in sight. CHART None: only the table. OTHERS: {the title of a tab: a second table}, the
	TABLE under the first title, without a table, so that both share the room of one and the chart can be read."""
	table.setObjectName('rows')
	table.setMinimumHeight(rows_height(table))
	below = table
	if others:
		below = QTabWidget()
		below.setObjectName('tables')
		below.setDocumentMode(True)
		for title, other in others.items():
			below.addTab(other or table, title)
	split = QSplitter(Qt.Orientation.Vertical)
	split.setObjectName('panes')
	split.setChildrenCollapsible(False)
	for widget in (chart, below):
		if widget is not None:
			split.addWidget(widget)
	if chart is not None:
		split.setStretchFactor(0, 1)
		split.setStretchFactor(1, 1 if table.rowCount() > ROWS_SHOWN and not others else 0)
		split.setSizes([max(chart.sizeHint().height(), 320), rows_height(table) + (below.tabBar().sizeHint().height() if others else 0)])
	return split


def open_size(dialog, width, height):
	"""Open DIALOG with WIDTH x HEIGHT pixels, or as high as the screen lets it."""
	screen = dialog.screen() or QApplication.primaryScreen()
	room = screen.availableGeometry().height() - 60 if screen else height  # the title bar of the window
	dialog.resize(width, max(480, min(height, room)))


def parameter_buttons(dialog, row, res):
	"""Add to the ROW of buttons of the window DIALOG of the result RES the buttons Copy parameters and Save
	parameters… of its analysis, if it has them."""
	p = result_parameters(res)
	if not p:
		return
	b = QPushButton(tr('Copy parameters'))
	b.setToolTip(tr('Copy the parameters of this analysis (JSON) to repeat it in the panel (Apply parameters) or in '
	             'Python, R, the command line, the MCP server or the Earth Engine app'))
	b.clicked.connect(lambda checked=False: QApplication.clipboard().setText(parameters_text(p)))
	row.addWidget(b)
	b = QPushButton(tr('Save parameters…'))
	b.setToolTip(tr('Save the parameters of this analysis as a JSON file'))
	b.clicked.connect(lambda checked=False: save_parameters(dialog, res, p))
	row.addWidget(b)


def save_parameters(dialog, res, p):
	"""Save the parameters P of the result RES to a JSON file chosen by the user (by default, beside the name of its
	files)."""
	src = next((res[k] for k in ('csv', 'file', 'gif') if isinstance(res.get(k), str)), None)
	name = os.path.splitext(os.path.basename(src))[0] if src else p['analysis']
	path, _ = QFileDialog.getSaveFileName(dialog, tr('Save parameters'), name + '.parameters.json', 'Parameters (*.json)')
	if path:
		write_parameters(p, path)


def burn_text(res):
	"""What the window of the burn severity RES says over its table: the burned area of each region (dNBR), how the
	RBR is computed, or how the RdNBR is computed and the changed area of each region (RdNBR)."""
	return _burn_text(res) + _no_data_text(res) + perimeter_text(res)


def _no_data_text(res):
	"""The hectares without data of each region of the burn severity RES: in no class nor in the burned area."""
	from monitoreo import fire
	lines = [x for x in fire.no_data_lines(res) if x[1] != '0 ha']
	return ' · without data: ' + ', '.join(f'{region}: {text}' if len(fire.no_data_of(res)) > 1 else text for region, text in lines) if lines else ''


def perimeter_text(res):
	"""The perimeter of the burned area of the burn severity RES, if it has one: its hectares in each region."""
	ha = res.get('perimeter_ha')
	if not res.get('perimeter') or not isinstance(ha, dict):
		return ''
	areas = ', '.join(f'{region}: {v:,.1f} ha' for region, v in ha.items()) if len(ha) > 1 else \
		f'{next(iter(ha.values())):,.1f} ha' if ha else '0 ha'
	kept = f", {res['perimeter_kept']}" if res.get('perimeter_kept') else ''  # seed or largest
	return (f" · perimeter of the burned area ({res.get('index') or 'dNBR'} ≥ {res.get('burned_min', 0):g}, without "
	        f"patches nor islands of less than {res.get('min_ha', 0):g} ha{kept}): {areas}")


def _burn_text(res):
	return _offset_text(res) + _index_text(res)


def _offset_text(res):
	"""The offset of the dNBR of the burn severity RES (its Offset region), if it has one."""
	offset = res.get('offset')
	return f' · dNBR offset (median of the offset region, subtracted): {offset:.4g}' if offset is not None else ''


def _index_text(res):
	from monitoreo import fire
	if res.get('index') == 'RBR':
		return (' · RBR = dNBR / (NBR before + 1.001), without phenological correction and without the factor 1000; '
		        'from red (burned) to green (regrowth)')
	burned = res.get('burned_ha') or {}
	areas = ', '.join(f'{region}: {ha:,.1f} ha' for region, ha in burned.items()) if len(burned) > 1 else \
		f'{next(iter(burned.values())):,.1f} ha' if burned else ''
	if res.get('index') == 'RdNBR':
		return (' · RdNBR = dNBR / sqrt(|NBR before|), |NBR before| at least 0.001, '
		        + ('' if res.get('offset') is not None else 'without the offset and ') +
		        'without the factor 1000 of Miller & Thode 2007; classes of their Table 4'
		        + (f' · changed area (RdNBR ≥ {fire.RDNBR_BURNED:g}): {areas}' if areas else ''))
	return f' · burned area (dNBR ≥ {fire.BURNED:g}): {areas}' if areas else ''


def table_of(rows, columns, colours=None):
	"""A table of the rows ROWS of a result with the COLUMNS [(key, title)] and, in those of a burn severity with
	classes, the colour of its class (COLOURS: {class: '#rrggbb'}) beside the label of each row."""
	colours = colours or {}
	table = QTableWidget(len(rows), len(columns))
	table.setHorizontalHeaderLabels([c[1] for c in columns])
	for i, r in enumerate(rows):
		for j, (key, _) in enumerate(columns):
			item = QTableWidgetItem(_cell(r.get(key)))
			if key == 'label' and r.get('class') in colours:
				item.setIcon(swatch(colours[r['class']]))
			table.setItem(i, j, item)
	table.resizeColumnsToContents()
	return table


def swatch(color):
	"""A small square of COLOR (#rrggbb), the icon of a class in a table."""
	pixmap = QPixmap(12, 12)
	pixmap.fill(QColor(color))
	return QIcon(pixmap)


def recovery_chart(res, path):
	"""The chart of the recovery RES (services.recovery_metrics, without its chart: drawn here, in the main thread of
	QGIS) at PATH, from the rows of its series: the metrics of the affected area and, with a control, of the control and
	of their difference (as services.recovery_metrics); None without matplotlib or without values."""
	from monitoreo import charts, composite, recovery
	try:
		of = {}
		for r in res.get('series') or []:
			of.setdefault(str(r['region']), []).append(r)
		step, ev = res['step'], res['event']
		years, eq = res['reference_years'], res['equilibrium']
		affected, control = res['affected'], res.get('control')
		given = dict(season=((res.get('call') or {}).get('parameters') or {}).get('season'), direction=res.get('direction'))
		if affected not in of:
			return None
		event = dt.date.fromisoformat(str(ev)[:10])
		a = recovery.of_series(of[affected], step, event, years, eq, **given)
		c = d = None
		if control and control in of:
			c = recovery.of_series(recovery.common(of[affected], of[control], step), step, event, years, eq, **given)
			d = recovery.of_series(recovery.difference(of[affected], of[control], step), step, event, years, eq,
			                       relative=False, **given)
		charts.recovery_png(a, d, event, path, res['title'], None, (affected, control or ''), c,
		                    source=res.get('data_source'), annual=step == 'annual',
		                    season=composite.season_of(step, given['season']))
		return path
	except (ImportError, ValueError):
		return None


def changes_text(res):
	"""What the window of the change map RES (services.breaks_map) says over its table: the area that changed, the abrupt
	and the gradual changes with their main years, and the pixels without a vertex and those of a gap."""
	from monitoreo import breaks
	s = res['summary']
	native = res.get('native_resolution') or res['resolution']
	text = [f"{res['title']} · pixels of {res['resolution']:g} m"
	        + (f' (those of the data, of {native:g} m, are too many in this region)' if res['resolution'] > native else ''),
	        f"with a change: {breaks.amount(s, s['pixels'])}, {100 * s['pixels'] / (s['modelled'] or 1):.0f} % of the pixels "
	        'with a model'] + breaks.sentences(s)
	if s.get('no_vertex'):
		text.append(f"no change in {breaks.amount(s, s['no_vertex'])} without a vertex (a straight line)")
	if s.get('in_a_gap'):
		text.append('a year such as 2011-2013: the images have a gap, and the change started in any of them')
	return ' · '.join(text)


class ResultDialog(QDialog):
	"""Window of the trends, of the comparison of periods or of the burn severity: chart (PNG), table and buttons to
	save them."""

	def __init__(self, res, parent=None, add_map=None):
		super().__init__(parent)
		self.res = res
		kind = res.get('kind')
		trends = kind == 'trends'
		changes = kind == 'areas' and res.get('mode') == 'transitions'  # of a land cover map between two years
		if kind == 'burn':
			index = res.get('index')
			rbr = index == 'RBR'
			rows, columns = (res['stats'], RBR_COLUMNS) if rbr else \
				(res['classes'], RDNBR_COLUMNS if index == 'RdNBR' else BURN_COLUMNS)
		elif kind == 'areas':  # the columns of its kind of classes (a land cover map, breaks or a trend)
			rows = res['rows']
			columns = [c for c in AREA_COLUMNS if any(c[0] in r for r in rows)]
			if changes:  # the pairs of classes that changed first, then those of the same class in both years
				rows = sorted(rows, key=lambda r: r['from_label'] == r['to_label'])
		elif kind == 'images':  # the images and the valid observations of each step (services.image_count)
			rows, columns = res['rows'], IMAGE_COLUMNS
		elif kind == 'stats':  # the statistics of the whole region
			rows = res['rows']
			columns = [c for c in STATS_COLUMNS if any(c[0] in r for r in rows)]
			if any(c[0] == 'mode_label' for c in columns):  # the majority class by its name, else by its value
				columns = [c for c in columns if c[0] != 'mode']
		elif kind == 'anomalies':
			rows, columns = res['rows'], ANOMALY_COLUMNS
		elif kind == 'recovery':
			rows, columns = res['rows'], RECOVERY_COLUMNS
		elif kind == 'changes':  # the hectares that changed each year (services.breaks_map)
			rows = res['rows']
			columns = [c for c in CHANGE_COLUMNS if c[0] != 'from_first_ha' or any(c[0] in r for r in rows)]
		elif kind in ('zones', 'transect'):  # the bands of the elevation, or a profile along a line
			rows = res['rows']
			columns = [c for c in (ZONE_COLUMNS if kind == 'zones' else TRANSECT_COLUMNS) if any(c[0] in r for r in rows)]
		else:
			rows = res['rows'] if trends else res['profile']
			columns = (TREND_ZONE_COLUMNS if res.get('zone_differences') is not None else TREND_COLUMNS) + [
				c for c in TEST_COLUMNS if any(r.get(c[0]) is not None for r in res['rows'])] \
				if trends else COMPARISON_COLUMNS
		self.setWindowTitle(f"MonitorEO: {res['label']}")
		chart, self.chart = chart_of(res['chart'], 940, kind == 'recovery' or changes) if res.get('chart') else None, None
		# a trend by zones, or of a few regions: the test of the difference between each pair of them
		compared = next((x for x in (('zone_differences', 'zones_note', DIFFERENCE_COLUMNS, tr('Differences between the zones')),
		                             ('region_differences', 'regions_note', REGION_DIFFERENCE_COLUMNS, tr('Differences between the regions')))
		                 if trends and res.get(x[0]) is not None), None)
		# with a chart of several panels, as much higher as it is than that of one (as far as the screen lets it)
		open_size(self, 980, (1000 if changes and chart is not None else 860) + (max(0, chart.sizeHint().height() - 460) if isinstance(chart, TallPicture) else 120 if compared else 0))
		lay = QVBoxLayout(self)
		if kind == 'burn':
			text = f"{res['title']} · pixels of {res['scale']:g} m" + burn_text(res)
		elif kind in ('zones', 'transect'):
			text = f"{res['title']} · {unit_label(res)} · pixels of {res['scale']:g} m" + (
				f" · segments of {res['spacing']:.4g} m"
				+ (', elevation in m' if any('elevation' in r for r in rows) else '') if kind == 'transect' else '')
			empty = res.get('empty_zones') or []  # the land covers or classes that the mask or the filters leave without pixels
			if empty:
				several = len({r['region'] for r in rows + empty}) > 1
				text += ' · without pixels (the mask, the conditions or the filters leave none): ' + ', '.join(
					(f"{r['region']}: " if several else '') + r['zone_label'] for r in empty)
		elif kind == 'stats':
			text = f"{res['title']} · {unit_label(res)} · pixels of {res['scale']:g} m · cv: 100 × std / mean"
		elif kind == 'anomalies':
			text = (f"{res['title']} · pixels of {res['scale']:g} m · z: the value minus the mean of the same part of "
			        'the year in the reference years, divided by their standard deviation')
		elif kind == 'recovery':
			text = (f"{res['title']} · {unit_label(res)} · pixels of {res['scale']:g} m · Marcos et al. (2023): "
			        'DIT, the years to the inflection point; RRT, to the reference interval; RET, to the equilibrium')
		elif kind == 'changes':
			text = changes_text(res)
		elif kind == 'images':
			text = (f"{res['title']} · pixels of {res['scale']:g} m · observations: the mean, over the pixels of the "
			        'region with data, of their valid observations in the step; of the region: over all its pixels, 0 in those '
			        'without any; coverage: the fraction of the pixels of '
			        'the region with at least one')
		elif kind == 'areas':
			text = f"{res['title']} · pixels of {res['scale']:g} m · % of the area with classes"
			for region, ha in (res.get('changed_ha') or {}).items():  # the changes of a land cover map
				text += f" · {region}: changed {ha:,.1f} ha, unchanged {res['unchanged_ha'][region]:,.1f} ha"
		else:
			text = (f"{res['title']} · {unit_label(res, trends)} · pixels of {res['scale']:g} m"
			        + (f" · significant: p < 0.05 ({TEST_SHORT.get((res.get('args') or {}).get('test') or 'mk')})"
			           if trends else
			           ' · difference = other period - reference'))
		info = QLabel(text)
		info.setWordWrap(True)
		lay.addWidget(info)
		if changes and len({r['year'] for r in res.get('by_pair') or []}) > 1:  # of CORINE: in which pair of maps the change is
			names = list(dict.fromkeys(r['region'] for r in res['by_pair']))
			pairs = QLabel('\n'.join([tr('Hectares that differ between each two consecutive maps') + ': '
			                          + (f'{name}: ' if len(names) > 1 else '') + '; '.join(
				f"{r['year']}-{r['other_year']}, {r['ha']:,.1f}" for r in res['by_pair'] if r['region'] == name)
			                          for name in names[:SUMMARY_LINES]] + (
				[f'… {len(names) - SUMMARY_LINES} more'] if len(names) > SUMMARY_LINES else [])))
			pairs.setObjectName('areas_pairs')
			pairs.setWordWrap(True)
			pairs.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
			lay.addWidget(pairs)
		if kind == 'areas' and res.get('by_chance'):  # of a trend: the hectares that chance alone would give (classes.by_chance)
			chance = QLabel(res['by_chance']['text'])
			chance.setObjectName('areas_chance')
			chance.setWordWrap(True)
			chance.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
			lay.addWidget(chance)
		if kind == 'areas' and res.get('summary'):  # through time: the first, lowest, highest and last step of each class
			from monitoreo import classes
			key = QLabel('\n'.join([classes.summary_text(i) for i in res['summary'][:SUMMARY_LINES]] + (
				[f"… {len(res['summary']) - SUMMARY_LINES} more"] if len(res['summary']) > SUMMARY_LINES else [])))
			key.setObjectName('areas_summary')
			key.setWordWrap(True)
			key.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
			lay.addWidget(Lines(key))
		if kind == 'areas' and res.get('empty_steps'):  # why some rows are empty
			from monitoreo import classes
			empty = QLabel('\n'.join(classes.empty_text(res['empty_steps'], len({r['region'] for r in res['rows']}), res.get('season'),
			                                            'the pixel filter «Also Landsat 7 after 2003», only in the steps with few images,')))
			empty.setObjectName('areas_empty')
			empty.setWordWrap(True)
			lay.addWidget(empty)
		notes = notes_box(res)
		if notes:
			lay.addWidget(notes)
		if kind == 'anomalies' and chart is None:  # without matplotlib, drawn with Qt
			chart = self.chart = AnomaliesWidget(rows, res['threshold'], res['title'], res.get('data_source') or '',
			                                     res.get('colours') or ('8c510a', '01665e'), season=season_of(res))
		why = without_chart(res)
		if why:
			missing = QLabel(why)
			missing.setObjectName('no_chart')
			missing.setWordWrap(True)
			lay.addWidget(missing)
		colours = {}
		if kind == 'areas':  # the colour of each class, as in its chart
			colours = {c['class']: f"#{c['colour']}" for c in res.get('classes') or [] if c.get('colour')}
		if kind == 'burn' and not rbr:  # the colour of each class, as in its layer (USGS or Miller & Thode 2007)
			from monitoreo import fire
			colours = {c['value']: c['color'] for c in fire.legend('RdNBR' if index == 'RdNBR' else 'dNBR')}
		if kind == 'images' and res.get('summary'):  # a row per feature: its steps without data, observations, coverage
			summary = table_of(res['summary'], SUMMARY_COLUMNS)
			summary.setObjectName('images_summary')
			summary.setMaximumHeight(min(160, summary.horizontalHeader().sizeHint().height() + 2 * summary.frameWidth()
			                             + 2 + summary.verticalHeader().defaultSectionSize() * len(res['summary'])))
			lay.addWidget(summary)
		tabs = None
		if compared and res[compared[0]]:  # in a tab beside that of the trends: one under the other left the chart without room
			differences = table_of(res[compared[0]], compared[2])
			differences.setObjectName(compared[0])
			tabs = {tr('Trends'): None, compared[3]: differences}
		lay.addWidget(panes(chart, table_of(*named_steps(res, rows, columns), colours), tabs), 1)
		if kind == 'anomalies' and res.get('episodes'):  # under the steps, the episodes
			lay.addWidget(QLabel(tr('Episodes: runs of consecutive steps with |z| at or beyond the threshold')))
			episodes = table_of(*named_steps(res, res['episodes'], EPISODE_COLUMNS))
			episodes.setObjectName('episodes')
			episodes.setMaximumHeight(min(160, rows_height(episodes, episodes.rowCount())))
			lay.addWidget(episodes)
		if res.get('tide_note'):  # the tide taken out of the yearly values
			note = QLabel(res['tide_note'])
			note.setObjectName('tide_note')
			note.setWordWrap(True)
			lay.addWidget(note)
		if compared:
			note = QLabel(res[compared[1]])  # under the trend of each zone, or of each of a few regions, whether they differ
			note.setObjectName(compared[1])
			note.setWordWrap(True)
			lay.addWidget(note)
		if kind == 'burn' and index == 'RdNBR' and res.get('stats'):  # and under them, its statistics, as the RBR
			lay.addWidget(QLabel(tr('RdNBR over each feature of the region')))
			stats = table_of(res['stats'], RBR_COLUMNS)
			stats.setObjectName('rdnbr_stats')
			stats.setMaximumHeight(min(200, stats.horizontalHeader().sizeHint().height() + 2 * stats.frameWidth() + 2
			                           + stats.verticalHeader().defaultSectionSize() * len(res['stats'])))
			lay.addWidget(stats)
		maps = map_row(res, add_map)
		if maps:
			lay.addLayout(maps)
		refs = references_box(res)
		if refs:
			if (kind == 'recovery' or compared or changes) and chart is not None:  # the room, for its chart, seen whole
				refs.setMaximumHeight(refs.minimumHeight())
			lay.addWidget(refs)
		row = QHBoxLayout()
		row.addStretch()
		for text, path, filt in (('Save CSV…', res.get('csv'), 'CSV (*.csv)'),
		                         ('Save episodes…', res.get('episodes_csv'), 'CSV (*.csv)'),
		                         ('Save differences…', res.get('differences_csv'), 'CSV (*.csv)'),
		                         ('Save chart…', res.get('chart'), 'PNG (*.png)'),
		                         ('Save GeoTIFF…', res.get('file'), 'GeoTIFF (*.tif)'),
		                         ('Save perimeter…', res.get('perimeter'), 'GeoPackage (*.gpkg)')):
			if path:
				b = QPushButton(text)
				b.clicked.connect(lambda checked=False, p=path, f=filt: self.save(p, f))
				row.addWidget(b)
		if self.chart is not None:  # drawn with Qt
			b = QPushButton(tr('Save chart…'))
			b.clicked.connect(lambda checked=False: save_drawn(self, self.chart, 'anomalies.png'))
			row.addWidget(b)
		parameter_buttons(self, row, res)
		b = QPushButton(tr('Close'))
		b.clicked.connect(self.close)
		row.addWidget(b)
		lay.addLayout(row)

	def save(self, src, filt):
		path, _ = QFileDialog.getSaveFileName(self, tr('Save'), src.replace('\\', '/').rsplit('/', 1)[-1], filt)
		if path:
			save_file(src, path, self.res)


class AnimationDialog(QDialog):
	"""Window of an animation (services.timelapse): its GIF playing, the date and the images of each frame, and buttons to
	save it."""

	def __init__(self, res, parent=None, add_map=None):
		super().__init__(parent)
		self.res = res
		self.setWindowTitle(f"MonitorEO: {res['label']}")
		self.resize(760, 900)
		lay = QVBoxLayout(self)
		empty = sum(1 for f in res.get('frames') or [] if not f.get('images'))
		stretch = res.get('stretch') if isinstance(res.get('stretch'), dict) else {}
		info = QLabel(f"{res['name']} · {res['n_frames']} frames, {res['fps']:g} per second · colours from "
		              f"{res['min']:.4g} to {res['max']:.4g} {unit_label(res)}".rstrip()
		              + (f" ({stretch['text']})" if stretch.get('text') else '')
		              + (f' · {empty} frames without images (grey)' if empty else ''))
		info.setWordWrap(True)
		lay.addWidget(info)
		notes = notes_box(res)
		if notes:
			lay.addWidget(notes)
		self.picture = QLabel()
		self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
		self.movie = QMovie(res['gif'])
		self.movie.setCacheMode(QMovie.CacheMode.CacheAll)
		self.picture.setMovie(self.movie)
		lay.addWidget(self.picture, 3)
		self.movie.start()
		rows = [dict(f, frame=i) for i, f in enumerate(res.get('frames') or [], 1)]
		ranged = any(f.get('min') is not None for f in rows)  # the colour range of each frame (not in older results)
		lay.addWidget(table_of(rows, FRAME_COLUMNS + (FRAME_RANGE_COLUMNS if ranged else [])), 1)
		refs = references_box(res)
		if refs:
			lay.addWidget(refs)
		row = QHBoxLayout()
		row.addStretch()
		for text, path, filt in (('Save GIF…', res.get('gif'), 'GIF (*.gif)'),
		                         ('Save video…', res['file'] if str(res.get('file')).lower().endswith('.mp4') else None,
		                          'MP4 (*.mp4)')):
			if path:
				b = QPushButton(text)
				b.clicked.connect(lambda checked=False, p=path, f=filt: self.save(p, f))
				row.addWidget(b)
		parameter_buttons(self, row, res)
		b = QPushButton(tr('Close'))
		b.clicked.connect(self.close)
		row.addWidget(b)
		lay.addLayout(row)

	def save(self, src, filt):
		path, _ = QFileDialog.getSaveFileName(self, tr('Save'), src.replace('\\', '/').rsplit('/', 1)[-1], filt)
		if path:
			save_file(src, path, self.res)


def nice_ticks(lo, hi, n=5):
	if hi <= lo:
		return [lo]
	step = 10 ** math.floor(math.log10((hi - lo) / n))
	for m in (1, 2, 2.5, 5, 10):
		if (hi - lo) / (m * step) <= n:
			step *= m
			break
	first = math.ceil(lo / step) * step
	return [first + i * step for i in range(int((hi - first) / step) + 1)]


def year_colour(k, n):
	"""Colour of the year K of N, from the oldest (light) to the newest (dark), as charts.doy_png (viridis reversed)."""
	x = (0.15 + 0.85 * k / max(n - 1, 1)) * (len(YEARS) - 1)
	i = min(int(x), len(YEARS) - 2)
	a, b, w = QColor(YEARS[i]), QColor(YEARS[i + 1]), x - i
	return QColor(round(a.red() + (b.red() - a.red()) * w), round(a.green() + (b.green() - a.green()) * w),
	              round(a.blue() + (b.blue() - a.blue()) * w))


def value_range(values, lim=None):
	"""(min, max) of a y axis: LIM if given, else that of VALUES with a margin of 5 % (None without values)."""
	if lim:
		return float(lim[0]), float(lim[1])
	if not values:
		return None
	v0, v1 = min(values), max(values)
	pad = (v1 - v0) * 0.05 or abs(v0) * 0.05 or 1
	return v0 - pad, v1 + pad


def date_ticks(dates, months=False, season=None):
	"""The marks of the axis of the DATES (dt.date, sorted) of a chart: [(date, label)]. Of an annual series (a date in
	each year, always the same day, but the first if the period cuts its year: 2000-02-24 of MODIS), one at the date of
	each year, with the year alone; of the others, the first day of each year or, up to 3 years, of each quarter, with
	its month (or, if none is between the dates, the first and the last date); with MONTHS (a line per year over the days
	of one year), that of each month. Those whose label does not fit are left out by draw_dates. SEASON: that of an
	annual series that crosses the new year (season_of), whose steps are marked each at its date and named by it, '2022-23'."""
	if season:
		from monitoreo import composite
		return [(d, composite.step_name(d, 'annual', season)) for d in dates]
	first, last = dates[0], dates[-1]
	years = range(first.year, last.year + 1)
	whole = dates if len(dates) < 3 else dates[1:]  # without the first, that may be cut
	days = {(d.month, d.day) for d in whole}
	if not months and len(dates) > 1 and len(days) == 1 and (2, 29) not in days and (whole[0] - first).days < 366 * 2:
		marks = [d for d in (dt.date(y, *next(iter(days))) for y in years) if d >= first]
		if marks[0].year > first.year:
			marks.insert(0, first)
		return [(d, str(d.year)) for d in marks]
	parts = range(1, 13) if months else (1,) if len(years) > 3 else (1, 4, 7, 10)
	marks = [dt.date(y, m, 1) for y in years for m in parts]
	inside = [(d, d.strftime('%b' if months else '%Y-%m')) for d in marks if first <= d <= last]
	return inside or [(d, d.strftime('%d %b') if months else str(d)) for d in sorted({first, last})]


def fitting(marks, widths, gap=8):
	"""Which of the MARKS (their x, in pixels) of an axis have room for their labels, of WIDTHS pixels, centred on them
	with GAP pixels between two of them: one of every n, the least n with which none touches the next (their indices)."""
	for n in range(1, len(marks) + 1):
		kept = range(0, len(marks), n)
		if all(marks[b] - marks[a] >= (widths[a] + widths[b]) / 2 + gap for a, b in zip(kept, kept[1:])):
			return list(kept)
	return []


def draw_dates(p, plot, ticks, x_of, room, labels=True):
	"""Draw with the painter P, under PLOT, the TICKS (date_ticks) that fit, each with its line of the grid at X_OF(date);
	ROOM: the width of the chart, which no label leaves. Without LABELS, only the lines."""
	metrics = p.fontMetrics()
	xs, widths = [x_of(d) for d, _ in ticks], [metrics.horizontalAdvance(label) for _, label in ticks]
	for i in fitting(xs, widths):
		p.setPen(QPen(QColor('#dddddd')))
		p.drawLine(QPointF(xs[i], plot.top()), QPointF(xs[i], plot.bottom()))
		if not labels:
			continue
		p.setPen(QColor('black'))
		left = max(0, min(xs[i] - widths[i] / 2, room - widths[i]))
		p.drawText(QRectF(left - 1, plot.bottom() + 4, widths[i] + 2, 16), Qt.AlignmentFlag.AlignHCenter, ticks[i][1])


def draw_source(p, source, width, height):
	"""Draw with the painter P, at the bottom left of a chart of WIDTH x HEIGHT pixels, the line «Data: SOURCE» in small
	grey letters (cut with … if it is longer than the chart)."""
	if not source:
		return
	p.save()
	font = QFont(p.font())
	font.setPointSizeF(max(6.0, font.pointSizeF() * 0.8))
	p.setFont(font)
	p.setPen(QColor('#555555'))
	text = QFontMetrics(font).elidedText(f'Data: {source}', Qt.TextElideMode.ElideRight, width - 12)
	p.drawText(QRectF(6, height - 16, width - 12, 14), Qt.AlignmentFlag.AlignLeft, text)
	p.restore()


class ChartWidget(QWidget):
	"""Line chart of the rows (a line per region), drawn with QPainter; with the day of the year in the rows (doy), a line
	per year (and region) over the days of one year, from the oldest year (light) to the newest (dark, thicker), a dash
	for each region. With a seasonal profile (PROFILE: the rows of timeseries.doy_profile of services.time_series with
	doy and interannual or other_variable), a line per variable over the days of the year (1 to 366): the first on the
	left axis (blue, UNIT, YLIM) and the other, if any, on a right axis (red, OTHER_UNIT, OTHER_YLIM), each axis in the
	colour of its line, with a line at 0 where an axis has it, and a dash for each region, as charts.doy_profile_png.
	YLIM, OTHER_YLIM: (min, max) of each y axis (default: from the values). SOURCE: the data of the values (data_source),
	written under the chart as «Data: SOURCE», as charts.source_line. With BARS (the snow cover days: services.time_series
	gives bars), a bar per step from 0 instead of the lines, those of the regions side by side, as
	charts.time_series_png. The points of the rows with data on a part of the region (timeseries.hollow) are hollow, and
	those of the steps with only a part of their days (timeseries.partial), hollow diamonds or hollow bars, which a line
	under the title says. SEASON: as date_ticks."""

	def __init__(self, rows, title='', unit='', parent=None, profile=None, other_unit='', ylim=None, other_ylim=None,
	             source='', bars=False, season=None):
		super().__init__(parent)
		self.season = season
		self.title, self.unit, self.other_unit = title, unit, other_unit or ''
		self.source = source or ''
		self.bars = bool(bars) and not profile and not (bool(rows) and 'doy' in rows[0])
		self.ylims = [tuple(ylim) if ylim else None, tuple(other_ylim) if other_ylim else None]
		self.profile = isinstance(profile, list)
		self.doy = self.profile or (bool(rows) and 'doy' in rows[0])
		self.names = []  # of a profile, its variables: that of the left axis, and that of the right one
		self.years = sorted({r['year'] for r in rows}) if self.doy and not self.profile else []
		self.keys = {}  # with doy, the region and the year of each line; of a profile, the region and the axis
		self.series = {}
		self.low = {}  # {line: the x of its hollow points}
		self.cut = {}  # {line: the x of the steps with only a part of their days}
		if self.profile:  # x: the day of the year of each step of the year
			self.names = list(dict.fromkeys(r['variable'] for r in profile))[:2]
			regions = list(dict.fromkeys(r['region'] for r in profile))
			for r in profile:
				if r['variable'] not in self.names:
					continue
				key = f"{r['region']} · {r['variable']}" if len(regions) > 1 else str(r['variable'])
				self.keys[key] = (regions.index(r['region']), self.names.index(r['variable']))
				self.series.setdefault(key, []).append((int(r['doy']), r.get('value')))
			rows = []
		from monitoreo import timeseries
		regions = list(dict.fromkeys(r['region'] for r in rows))
		for r in rows:
			d = dt.date.fromisoformat(r['date'])
			if self.doy:  # every year on the days of 2000 (a leap year: 366 days)
				key = f"{r['region']} {d.year}" if len(regions) > 1 else str(d.year)
				self.keys[key] = (regions.index(r['region']), r['year'])
				d = dt.date(2000, 1, 1) + dt.timedelta(days=r['doy'] - 1)
			else:
				key = r['region']
			self.series.setdefault(key, []).append((d, r.get('value')))
			if not self.bars and timeseries.hollow(r):
				self.low.setdefault(key, set()).add(d)
			if timeseries.partial(r):
				self.cut.setdefault(key, set()).add(d)
		for v in self.series.values():
			v.sort(key=lambda point: point[0])
		self.setMinimumHeight(220)

	def pen(self, i, name):
		"""Pen of the line I (NAME): a colour of COLORS or, with doy, that of its year (the newest thicker) and a dash for
		each region; of a profile, the colour of its axis (PROFILE_COLOURS) and a dash for each region."""
		if not self.doy:
			return QPen(QColor(COLORS[i % len(COLORS)]), 1.8)
		if self.profile:
			region, axis = self.keys[name]
			pen = QPen(QColor(PROFILE_COLOURS[axis]), 1.8)
		else:
			region, year = self.keys[name]
			k = self.years.index(year)
			pen = QPen(year_colour(k, len(self.years)), 2.2 if k == len(self.years) - 1 else 1.0)
		pen.setStyle((Qt.PenStyle.SolidLine, Qt.PenStyle.DashLine, Qt.PenStyle.DotLine,
		              Qt.PenStyle.DashDotLine)[region % 4])
		return pen

	def axis_range(self, axis):
		"""(min, max) of the y axis AXIS (0 left, 1 right) of a profile, or None if its variable has no values."""
		values = [v for key, s in self.series.items() if self.keys[key][1] == axis for _, v in s if v is not None]
		return value_range(values, self.ylims[axis])

	def paintEvent(self, event):
		p = QPainter(self)
		p.setRenderHint(QPainter.RenderHint.Antialiasing)
		p.fillRect(self.rect(), QColor('white'))
		draw_source(p, self.source, self.width(), self.height())
		pts = [(d, v) for s in self.series.values() for d, v in s if v is not None]
		if not pts:
			p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, 'No values')
			return
		if self.profile:
			self.paint_profile(p)
			return
		d0, d1 = min(d for d, _ in pts), max(d for d, _ in pts)
		v0, v1 = value_range([v for _, v in pts], self.ylims[0])
		width = 0  # of the bars, in days
		from monitoreo import charts
		if self.bars:  # from 0, and half a bar more at each end so that the first and the last are whole
			width = charts.bar_width([d for s in self.series.values() for d, _ in s])
			v0, v1 = min(v0, 0), max(v1, 0)
		days = max((d1 - d0).days + width, 1)
		marks = ([f'○ {charts.HOLLOW_LABEL}'] if self.low else []) + \
			([f"{'□' if self.bars else '◇'} {charts.PARTIAL_LABEL}"] if self.cut else [])
		left, right, top, bottom = 70, 20, 30 + 14 * len(marks), 45  # room for a line for each mark
		plot = QRectF(left, top, self.width() - left - right, self.height() - top - bottom)

		def xy(d, v, shift=0.0):  # SHIFT: days after D (the bars)
			return QPointF(plot.left() + plot.width() * ((d - d0).days + width / 2 + shift) / days,
			               plot.bottom() - plot.height() * (v - v0) / (v1 - v0))

		grid = QPen(QColor('#dddddd'))
		p.setPen(QColor('black'))
		p.drawText(QRectF(0, 4, self.width(), 22), Qt.AlignmentFlag.AlignHCenter, self.title)
		if marks:
			p.setPen(QColor('#555555'))
			p.drawText(QRectF(left, 28, plot.width() - 4, 14 * len(marks)), Qt.AlignmentFlag.AlignRight, '\n'.join(marks))
			p.setPen(QColor('black'))
		for t in nice_ticks(v0, v1):
			y = xy(d0, t).y()
			p.setPen(grid)
			p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
			p.setPen(QColor('black'))
			p.drawText(QRectF(0, y - 8, left - 6, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f'{t:.4g}')
		draw_dates(p, plot, date_ticks(sorted({d for d, _ in pts}), self.doy, self.season), lambda d: xy(d, v0).x(), self.width())
		p.setPen(QColor('black'))
		p.drawRect(plot)
		if self.unit:
			p.save()
			p.translate(14, plot.center().y())
			p.rotate(-90)
			p.drawText(QRectF(-100, -8, 200, 16), Qt.AlignmentFlag.AlignCenter, self.unit)
			p.restore()
		n = len(self.series)
		for i, (name, s) in enumerate(self.series.items()):
			pen = self.pen(i, name)
			p.setPen(pen)
			if self.bars:  # each bar at its date, those of the regions side by side around it
				mid, half = width / n * (i - (n - 1) / 2), width / n / 2
				self.draw_bars(p, pen.color(), plot, [(xy(d, 0, mid - half), xy(d, v, mid + half))
				                                      for d, v in s if v is not None],
				               [d in self.cut.get(name, ()) for d, v in s if v is not None])
			else:
				self.draw_line(p, pen, plot, [(xy(d, v) if v is not None else None) for d, v in s],
				               [d in self.low.get(name, ()) for d, _ in s], [d in self.cut.get(name, ()) for d, _ in s])
			if len(self.series) > 1:
				p.drawText(QPointF(plot.left() + 8, plot.top() + 16 + 15 * i), name)

	def draw_bars(self, p, colour, plot, corners, cut=()):
		"""Draw a bar filled with COLOUR between each pair of opposite CORNERS (QPointF: the bottom left at 0 and the top
		right at its value), inside PLOT: hollow, those of CUT (a list of booleans, one for each bar)."""
		p.save()
		p.setClipRect(plot)
		for (a, b), hollow in zip(corners, cut or [False] * len(corners)):
			p.setPen(QPen(colour, 1.2) if hollow else Qt.PenStyle.NoPen)
			p.setBrush(QColor('white') if hollow else colour)
			p.drawRect(QRectF(a, b).normalized())
		p.restore()

	def draw_line(self, p, pen, plot, points, low=(), cut=()):
		"""Draw the line of POINTS (QPointF, or None for a gap) with PEN and a dot on each point, inside PLOT: hollow,
		over the line, those of LOW and, as diamonds, those of CUT (lists of booleans, one for each point)."""
		p.save()
		p.setClipRect(plot)
		p.setPen(pen)
		path, drawing = QPainterPath(), False
		for pt in points:
			if pt is None:
				drawing = False
				continue
			path.lineTo(pt) if drawing else path.moveTo(pt)
			drawing = True
			p.setBrush(pen.color())
			p.drawEllipse(pt, 2.5, 2.5)
		p.setBrush(Qt.BrushStyle.NoBrush)
		p.drawPath(path)
		if any(low) or any(cut):  # over the line
			p.setPen(QPen(pen.color(), 1.2))
			p.setBrush(QColor('white'))
			around = plot.adjusted(-1, -1, 1, 1)
			p.setClipRect(plot.adjusted(-7, -7, 7, 7))  # the last step, on the edge, is drawn whole
			for pt, hollow, part in zip(points, low, cut or [False] * len(points)):
				if pt is None or not around.contains(pt):
					continue
				if part:
					p.drawPolygon(QPolygonF([pt + QPointF(*d) for d in ((0, -5), (5, 0), (0, 5), (-5, 0))]))
				elif hollow:
					p.drawEllipse(pt, 3, 3)
		p.restore()

	def paint_profile(self, p):
		"""The seasonal profile: x from day 1 to 366 with the first day of each month, the left y axis (that of the first
		variable) with its grid and, with two variables, the right one, each in the colour of its line."""
		two = len(self.names) > 1
		ranges = [self.axis_range(k) for k in range(len(self.names))]
		left, right, top, bottom = 70, 70 if two else 20, 30, 45
		plot = QRectF(left, top, self.width() - left - right, self.height() - top - bottom)
		black, grid = QColor('black'), QPen(QColor('#dddddd'))

		def x_of(doy):
			return plot.left() + plot.width() * (doy - 1) / 365

		def y_of(v, axis):
			v0, v1 = ranges[axis]
			return plot.bottom() - plot.height() * (v - v0) / (v1 - v0)

		p.setPen(black)
		p.drawText(QRectF(0, 4, self.width(), 22), Qt.AlignmentFlag.AlignHCenter, self.title)
		draw_dates(p, plot, list(zip(MONTH_STARTS, ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct',
		                                            'Nov', 'Dec'))), x_of, self.width())
		for axis, rng in enumerate(ranges):
			if rng is None:  # a variable without values: no axis
				continue
			colour = QColor(PROFILE_COLOURS[axis]) if two else black
			for t in nice_ticks(*rng):
				y = y_of(t, axis)
				if axis == 0:
					p.setPen(grid)
					p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
					box, align = QRectF(0, y - 8, left - 6, 16), Qt.AlignmentFlag.AlignRight
				else:
					p.setPen(colour)
					p.drawLine(QPointF(plot.right(), y), QPointF(plot.right() + 4, y))
					box, align = QRectF(plot.right() + 6, y - 8, right - 6, 16), Qt.AlignmentFlag.AlignLeft
				p.setPen(colour)
				p.drawText(box, align | Qt.AlignmentFlag.AlignVCenter, f'{t:.4g}')
			# the line at 0 where the axis has it (that of the right axis, dotted, if it is not at the same height)
			if rng[0] < 0 < rng[1] and (axis == 0 or ranges[0] is None or y_of(0, 1) != y_of(0, 0)):
				zero = QPen(QColor('#888888') if axis == 0 else colour, 0.8)
				zero.setStyle(Qt.PenStyle.SolidLine if axis == 0 else Qt.PenStyle.DotLine)
				p.setPen(zero)
				p.drawLine(QPointF(plot.left(), y_of(0, axis)), QPointF(plot.right(), y_of(0, axis)))
			unit = (self.unit, self.other_unit)[axis]
			if unit:
				p.save()
				p.setPen(colour)
				p.translate(14 if axis == 0 else self.width() - 14, plot.center().y())
				p.rotate(-90)  # both read from the bottom up, as in charts.doy_profile_png
				p.drawText(QRectF(-150, -8, 300, 16), Qt.AlignmentFlag.AlignCenter, unit)
				p.restore()
		p.setPen(black)
		p.drawRect(plot)
		lines = []
		for i, (name, s) in enumerate(self.series.items()):
			axis = self.keys[name][1]
			if ranges[axis] is not None:
				pen = self.pen(i, name)
				points = [QPointF(x_of(d), y_of(v, axis)) if v is not None else None for d, v in s]
				self.draw_line(p, pen, plot, points)
				lines.append((name, pen.color(), points))
		self.draw_legend(p, plot, lines)

	def draw_legend(self, p, plot, lines):
		"""The legend of LINES ([(name, colour, points)]): each name in the colour of its line, on a white box in the
		corner of PLOT that its lines cross the least (as the legend of matplotlib with loc='best')."""
		metrics = p.fontMetrics()
		width = max(metrics.horizontalAdvance(name) for name, _, _ in lines) + 12
		height = 15 * len(lines) + 8
		corners = [QRectF(x, y, width, height) for y in (plot.top() + 4, plot.bottom() - 4 - height)
		           for x in (plot.left() + 4, plot.right() - 4 - width)]
		samples = []  # the points of the lines, and 10 between each two of them
		for _, _, points in lines:
			for a, b in zip(points, points[1:]):
				if a is not None and b is not None:
					samples += [a + (b - a) * (k / 10) for k in range(10)]
			samples += [pt for pt in points[-1:] if pt is not None]
		box = min(corners, key=lambda r: sum(1 for pt in samples if r.contains(pt)))  # the first one, if tied
		p.save()
		p.setPen(QColor('#cccccc'))
		p.setBrush(QColor(255, 255, 255, 220))
		p.drawRect(box)
		for i, (name, colour, _) in enumerate(lines):
			p.setPen(colour)
			p.drawText(QPointF(box.left() + 6, box.top() + 4 + metrics.ascent() + 15 * i), name)
		p.restore()


class AnomaliesWidget(QWidget):
	"""The chart of the standardized anomalies ROWS ([{region, date, z}], services.anomalies) drawn with QPainter, when QGIS
	has no matplotlib, as charts.anomalies_png: the z of each step as a bar from 0 of COLOURS ('rrggbb': those below 0
	and those above), a panel per region (at most PANELS) on the same dates, with dashed lines at ± THRESHOLD; hollow,
	the bars of the steps with data on a part of the region. SOURCE: the line «Data: ...» under it. SEASON: as date_ticks."""

	PANELS = 4

	def __init__(self, rows, threshold, title='', source='', colours=('8c510a', '01665e'), parent=None, season=None):
		super().__init__(parent)
		self.season = season
		from monitoreo import timeseries
		self.title, self.source, self.threshold = title, source or '', abs(threshold)
		self.colours = [QColor(f'#{c}') for c in colours]
		names = list(dict.fromkeys(r['region'] for r in rows))
		self.left_out = max(0, len(names) - self.PANELS)
		self.panels = {name: [(dt.date.fromisoformat(r['date']), r['z'], timeseries.hollow(r)) for r in rows
		                      if r['region'] == name and r['z'] is not None] for name in names[:self.PANELS]}
		self.setMinimumHeight(max(220, 80 + 90 * len(self.panels)))

	def paintEvent(self, event):
		from monitoreo import charts
		p = QPainter(self)
		p.setRenderHint(QPainter.RenderHint.Antialiasing)
		p.fillRect(self.rect(), QColor('white'))
		draw_source(p, self.source, self.width(), self.height())
		p.setPen(QColor('black'))
		dates = sorted({d for bars in self.panels.values() for d, _, _ in bars})
		if not dates:
			p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, 'No values')
			return
		title = p.fontMetrics().elidedText(self.title, Qt.TextElideMode.ElideRight, self.width() - 12)
		p.drawText(QRectF(0, 4, self.width(), 18), Qt.AlignmentFlag.AlignHCenter, title)
		notes = [f'□ {charts.HOLLOW_LABEL}'] if any(low for bars in self.panels.values() for _, _, low in bars) else []
		if self.left_out:
			notes.append(f'the first {self.PANELS} regions; {self.left_out} more in the table')
		if notes:
			p.setPen(QColor('#555555'))
			p.drawText(QRectF(0, 22, self.width() - 24, 14), Qt.AlignmentFlag.AlignRight, ' · '.join(notes))
		top, bottom, left, right = 40 if notes else 26, 40, 50, 20
		each = (self.height() - top - bottom) / len(self.panels)
		ticks = date_ticks(dates, season=self.season)
		for i, (name, bars) in enumerate(self.panels.items()):
			plot = QRectF(left, top + i * each + 18, self.width() - left - right, each - 24)
			width = charts.bar_width([d for d, _, _ in bars]) if bars else 1
			widest = max(charts.bar_width([d for d, _, _ in b]) for b in self.panels.values() if b)
			days = (dates[-1] - dates[0]).days + widest
			zs = [z for _, z, _ in bars]
			v0, v1 = value_range([*zs, 0, self.threshold, -self.threshold])

			def x_of(d, shift=0.0):
				return plot.left() + plot.width() * ((d - dates[0]).days + widest / 2 + shift) / days

			def y_of(v):
				return plot.bottom() - plot.height() * (v - v0) / (v1 - v0)

			p.setPen(QColor('black'))
			name = p.fontMetrics().elidedText(str(name), Qt.TextElideMode.ElideMiddle, int(plot.width()))
			p.drawText(QRectF(plot.left(), plot.top() - 17, plot.width(), 16), Qt.AlignmentFlag.AlignLeft, name)
			for t in nice_ticks(v0, v1, max(2, min(5, int(plot.height() / 22)))):
				p.setPen(QColor('#dddddd'))
				p.drawLine(QPointF(plot.left(), y_of(t)), QPointF(plot.right(), y_of(t)))
				p.setPen(QColor('black'))
				p.drawText(QRectF(0, y_of(t) - 8, left - 6, 16),
				           Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f'{t:.4g}')
			draw_dates(p, plot, ticks, x_of, self.width(), i == len(self.panels) - 1)  # the dates, under the last panel
			for d, z, low in bars:
				colour = self.colours[0 if z < 0 else 1]
				p.setPen(QPen(colour, 1.2) if low else Qt.PenStyle.NoPen)
				p.setBrush(QColor('white') if low else colour)
				p.drawRect(QRectF(QPointF(x_of(d, -width / 2), y_of(0)), QPointF(x_of(d, width / 2), y_of(z))).normalized())
			p.setBrush(Qt.BrushStyle.NoBrush)
			for v, colour, style in ((self.threshold, '#999999', Qt.PenStyle.DashLine),
			                         (-self.threshold, '#999999', Qt.PenStyle.DashLine), (0, '#333333', Qt.PenStyle.SolidLine)):
				pen = QPen(QColor(colour), 1)
				pen.setStyle(style)
				p.setPen(pen)
				p.drawLine(QPointF(plot.left(), y_of(v)), QPointF(plot.right(), y_of(v)))
			p.setPen(QColor('black'))
			p.drawRect(plot)
			p.save()
			p.translate(10, plot.center().y())
			p.rotate(-90)
			p.drawText(QRectF(-20, -8, 40, 16), Qt.AlignmentFlag.AlignCenter, 'z')
			p.restore()


CHARTED = ('trends', 'comparison', 'recovery', 'images', 'areas', 'zones', 'transect')  # drawn by matplotlib only


def without_chart(res):
	"""Why the window of the result RES has no chart, when it is because QGIS has no matplotlib, or None."""
	if res.get('chart') or res.get('kind') not in CHARTED or importlib.util.find_spec('matplotlib') is not None:
		return None
	if not res.get('rows', True):  # nothing to draw
		return None
	if res['kind'] == 'zones' and any(r.get('mode') is not None for r in res['rows']):  # class codes: never a chart
		return None
	return tr('The chart of this result needs matplotlib, which this QGIS does not have. Its values are in the table.')


class SeriesDialog(QDialog):

	def __init__(self, res, parent=None, add_map=None):
		super().__init__(parent)
		self.res = res
		self.setWindowTitle(f"MonitorEO: {res['title']}")
		open_size(self, 900, 840)
		lay = QVBoxLayout(self)
		info = QLabel(series_text(res))
		info.setWordWrap(True)
		lay.addWidget(info)
		notes = notes_box(res)
		if notes:
			lay.addWidget(notes)
		profile = profile_of(res)  # the seasonal profile by day of the year, a y axis for each variable
		self.chart = None
		if res.get('chart'):
			chart = chart_of(res['chart'], 860)
		else:
			self.chart = ChartWidget(res['rows'], res['title'], ylabel(res) or '', profile=profile,
			                         other_unit=other_ylabel(res) or '', ylim=res.get('ylim'),
			                         other_ylim=res.get('other_ylim'), source=res.get('data_source') or '',
			                         bars=res.get('bars'), season=season_of(res))
			chart = self.chart
		if profile is not None:  # the table of the profile (what the chart and the CSV have), with the unit of each row
			units = res.get('units') or {}
			table = table_of([dict(r, unit=units.get(r['variable']) or 'unit not given') for r in profile],
			                 PROFILE_COLUMNS)
		else:
			# with the minimum coverage (min_coverage), also the coverage of each step
			columns = COLUMNS + ([('coverage', 'Coverage')] if any('coverage' in r for r in res['rows']) else [])
			if any(r.get('partial') for r in res['rows']):  # 1 in the steps with only a part of their days
				columns = columns + [('partial', 'Incomplete step')]
			if any(r.get('low_coverage') for r in res['rows']):  # 1 in those that the warning names
				columns = columns + [('low_coverage', 'Sees less of the region or days')]
			rows, columns = named_steps(res, res['rows'], columns)
			table = QTableWidget(len(rows), len(columns))
			table.setHorizontalHeaderLabels([c[1] for c in columns])
			for i, r in enumerate(rows):
				for j, (key, _) in enumerate(columns):
					v = r.get(key)
					table.setItem(i, j, QTableWidgetItem('' if v is None else
					                                     (f'{v:.6g}' if isinstance(v, float) else str(v))))
			table.resizeColumnsToContents()
		lay.addWidget(panes(chart, table), 1)
		maps = map_row(res, add_map)
		if maps:
			lay.addLayout(maps)
		refs = references_box(res)
		if refs:
			lay.addWidget(refs)
		row = QHBoxLayout()
		row.addStretch()
		if res.get('csv'):
			b = QPushButton(tr('Save CSV…'))
			b.clicked.connect(lambda: self.save(res['csv'], 'CSV (*.csv)'))
			row.addWidget(b)
		b = QPushButton(tr('Save chart…'))
		b.clicked.connect(self.save_chart)
		row.addWidget(b)
		parameter_buttons(self, row, res)
		b = QPushButton(tr('Close'))
		b.clicked.connect(self.close)
		row.addWidget(b)
		lay.addLayout(row)

	def save(self, src, filt):
		path, _ = QFileDialog.getSaveFileName(self, tr('Save'), src.replace('\\', '/').rsplit('/', 1)[-1], filt)
		if path:
			save_file(src, path, self.res)

	def save_chart(self):
		if self.res.get('chart'):
			self.save(self.res['chart'], 'PNG (*.png)')
			return
		save_drawn(self, self.chart, 'series.png')
