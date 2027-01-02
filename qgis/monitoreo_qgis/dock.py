"""MonitorEO panel: region, variable, period and pixel filters, and the buttons of the time series, the map layer (the
map of the variable, the true colour of its images or both) and the exports to Google Drive; in the theme Fire, the
burn severity of a fire. Instead of a variable of the catalog, in the themes Earth Engine data (by its ID) and GEE
Community Catalog: any image or collection of images of Earth Engine given by its ID (read with
services.describe_asset), or a dataset of the GEE Community Catalog chosen by its themes (community_themes,
community_datasets). The work runs in QGIS tasks (QgsTask), so QGIS keeps responding; every computation is a
function of monitoreo.services, the same as in the MCP server and the R package. The button Projects… lists the Google
Cloud projects of the user's account registered in Earth Engine (services.own_projects), to choose one, and the
message bar warns when Earth Engine has put the project in restricted mode (quota_text: it has spent its
noncommercial compute quota, so computations are slow and may fail).
The parameters of each analysis (monitoreo.parameters: the JSON of the function of monitoreo.services and its
arguments, the same in every tool) are copied or saved by the button Parameters beside its button, from the arguments
that its button computes with; Apply parameters pastes or opens them and fills the fields of the panel, without
computing anything, and says what it could not apply."""

import inspect
import json
import os
import re
import tempfile

from qgis.core import (Qgis, QgsApplication, QgsColorRampShader, QgsContrastEnhancement, QgsCoordinateReferenceSystem,
                       QgsCoordinateTransform, QgsDataSourceUri, QgsDateTimeRange, QgsMultiBandColorRenderer,
                       QgsPalettedRasterRenderer, QgsPointXY, QgsProject, QgsRasterLayer, QgsRasterShader,
                       QgsRectangle, QgsSettings, QgsSingleBandPseudoColorRenderer, QgsTask, QgsFillSymbol,
                       QgsVectorLayer)
from qgis.gui import QgsCheckableComboBox, QgsCollapsibleGroupBox, QgsFieldComboBox, QgsMapLayerComboBox
from qgis.PyQt.QtCore import QDate, QDateTime, QEvent, QObject, QPoint, Qt, QTime, QTimer, QUrl
from qgis.PyQt.QtGui import QColor, QDesktopServices, QPalette, QPixmap
from qgis.PyQt.QtWidgets import (QApplication, QCheckBox, QComboBox, QCompleter, QDateEdit, QDockWidget, QDoubleSpinBox,
                                 QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                                 QListWidget, QPushButton, QScrollArea, QInputDialog, QMenu, QSpinBox, QTabWidget, QTextBrowser,
                                 QToolButton, QVBoxLayout, QWhatsThis, QWidget)

from . import deps

deps.setup_path()
from monitoreo import (areas, assets, breaks, catalog, categorical, classes, coverage, fire, landcover, maps,  # noqa: E402
                       municipalities, parameters, perimeters, seas, sensors, services, steps, tides,
                       timeseries, trends)
from monitoreo import control as ring_control  # noqa: E402
from monitoreo import variable as variables  # noqa: E402
from monitoreo.publish import filtered, period_text  # noqa: E402

from .helptexts import HELP, MANUAL, data_help, data_summary, data_use, disclaimer_html, esc, filters_help, variable_help  # noqa: E402
from .results import KINDS_TIP, MAP_KINDS, parameters_text  # noqa: E402
from . import sendlogs, theme  # noqa: E402
from .i18n import lang, tr  # noqa: E402

SETTINGS = 'MonitorEO/'
STEPS = [('Monthly', 'monthly'), ('Annual', 'annual'), ('16 days', '16-day'), ('Daily (days with images)', 'daily')]
# the metrics of the images and the statistics of the region (any of them for any variable; composite.METRICS): the
# standard deviation and the coefficient of variation (100 × standard deviation / mean, in %) measure how much they vary
PERCENTILES = [('Percentile 5', 'p5'), ('Percentile 10', 'p10'), ('Percentile 25', 'p25'), ('Percentile 75', 'p75'),
               ('Percentile 90', 'p90'), ('Percentile 95', 'p95')]
SPREADS = [('Standard deviation', 'std'), ('Coefficient of variation (%)', 'cv')]
METRICS = [('Mean', 'mean'), ('Median', 'median'), ('Minimum', 'min'), ('Maximum', 'max')] + PERCENTILES + SPREADS
# the only metric of a variable that the others do not take (composite.ONLY: the snow cover days, SCD, and the snow
# melt-out day, SMOD): in the lists of the metrics only while that variable is chosen (variable_changed)
# the total of the images: in those lists only for the variables whose sum is a total (catalog.SUMMED: the ET, the
# precipitation and the water balance)
SUM_METRICS = [('Sum', 'sum')]
ONLY_METRICS = [('Days (snow cover)', 'days'), ('Melt-out day (snow)', 'melt')]
# the steps of the variables with one value per year (the snow melt-out day, composite.check_step): only Annual
YEARLY_METRICS = ('melt',)
# the metrics of the images of each period of a fire (services.burn_severity: the median by default)
FIRE_METRICS = [('Median', 'median'), ('Mean', 'mean'), ('Minimum', 'min'), ('Maximum', 'max')] + PERCENTILES
STATS = [('Mean', 'mean'), ('Median', 'median'), ('Minimum', 'min'), ('Maximum', 'max')] + SPREADS + PERCENTILES
DOY_TIP = ('The chart with a line per year (from January to December), to compare the years: the snow seasons, the '
           'greening of each spring... Not with the annual step')
TEMPORAL = [('Whole period', 'period'), ('Each year, then between years', 'annual'),
            ('Each month, then between years', 'monthly')]
# the chart by day of the year: a line per year, or the seasonal profile, a metric between the years of the values of
# each step of the year (services.time_series with doy and interannual; timeseries.over_years)
DOY_INTERANNUAL = [('A line per year', None), ('Mean', 'mean'), ('Median', 'median'), ('Minimum', 'min'),
                   ('Maximum', 'max'), ('Percentile 25', 'p25'), ('Percentile 75', 'p75'),
                   ('Standard deviation', 'std'), ('Coefficient of variation (%)', 'cv')]
TREND_STEPS = [('Year', 'annual'), ('Months', 'monthly'), ('16 days', '16-day')]
TREND_TESTS = [('Mann-Kendall', 'mk'), ('MK-AR1 (dependent years)', 'mk-ar1'),
               ('Hamed-Rao (autocorrelation)', 'hamed-rao'),
               ('TFPW (pre-whitening)', 'tfpw')]  # monitoreo.trends.TESTS
ANIMATION_STEPS = [('Year', 'annual'), ('Month', 'monthly'), ('16 days', '16-day'), ('Day with images', 'daily')]
AREA_KINDS = [('Land cover map', 'landcover'), ('Classes of the variable (breaks)', 'breaks'),
              ('Trend of the variable', 'trend'), ('Classes of a categorical layer (the variable)', 'classes')]
# with the breaks: a table of the whole period, or of each year, month or 16 days (step of services.area_by_class)
AREA_STEPS = [('Whole period', None), ('Each year', 'annual'), ('Each month', 'monthly'), ('Each 16 days', '16-day')]
# a condition of «Only the pixels where» on a categorical layer (ECOREGION, BIOME): its classes to keep or to leave out
CLASS_CONDITIONS = [('is one of the classes', 'classes'), ('is none of the classes', 'exclude')]
# what the land cover mask does with the land covers checked (see monitoreo.landcover)
LANDCOVER_USES = [('Leave out these land covers', 'exclude'), ('Keep only these land covers', 'classes')]
# the biome at the center of the map: its part in the map extent (a whole biome spans continents), the region
# {'biome_at': [lon, lat], 'within': {'bbox': the extent}}
EXTENT_NAME = 'Map extent'  # the name of the region of the map extent
REGIONS = [('Layer (selected features or all)', 'layer'), ('Map extent', 'extent'),
           ('Protected area (WDPA)', 'wdpa'), ('Administrative unit', 'admin'), ('Country', 'country'),
           ('Ecoregion at the center of the map', 'ecoregion'), ('Biome at the center of the map', 'biome'),
           ('Island at the center of the map', 'island'), ('Sea or ocean (IHO)', 'sea'),
           ('Sea at the center of the map', 'sea_point'), ('Burnt area (EFFIS)', 'effis'),
           ('Copernicus EMS activation', 'ems')]
# the products of a rapid mapping activation of Copernicus EMS (monitoreo.perimeters.ems): by default its grading or,
# without one, its last delineation
EMS_PRODUCTS = [('Grading, else the last delineation', None), ('Delineation', 'delineation'), ('Grading', 'grading')]
# the regions of the point at the center of the map: their key in the region, {key: [lon, lat]}
CENTER_KEYS = {'ecoregion': 'ecoregion_at', 'island': 'island_at', 'sea_point': 'sea_at'}
# the levels of the administrative units: 1 and 2, those of FAO GAUL 2025 of any country, searched in Earth Engine; 3,
# the municipalities of Spain of the Instituto Geográfico Nacional (monitoreo.municipalities), found by their name or
# their code of the INE in the index of the package, without Earth Engine
ADMIN_LEVELS = [('Level 1', 1), ('Level 2', 2), ('Level 3 · Municipalities (Spain)', municipalities.LEVEL)]
ADMIN_LEVEL_TIP = ('Level 1: regions, states, provinces...; level 2: provinces, districts, municipalities... (both of '
                   'FAO GAUL 2025, any country); level 3: the municipalities of Spain, of the Instituto Geográfico '
                   'Nacional (by their name or their code of the INE, found without Earth Engine)')
ADMIN_COUNTRY_TIP = 'Country (ISO3 code, e.g. ESP): optional'
ADMIN_SPAIN_TIP = 'Level 3 is the municipalities of Spain: the country is Spain (ESP)'
ADMIN_HINTS = {1: 'name of the unit (e.g. Granada)', 2: 'name of the unit (e.g. Granada)',
               municipalities.LEVEL: 'name or INE code of the municipality (e.g. Monachil)'}
FIRE_SENSORS = [('Sentinel-2 (20 m)', 'Sentinel-2'), ('Landsat (30 m)', 'Landsat')]
# MODIS, only for the burn indices that have it (services.BURN_SENSORS: the RdNBR): the daily surface reflectance of
# Terra or of Aqua (500 m), given to services.burn_severity as the sensor 'Modis' and the collection of each
FIRE_MODIS = [('MODIS Terra (500 m)', 'MODIS/061/MOD09GA'), ('MODIS Aqua (500 m)', 'MODIS/061/MYD09GA')]
FIRE_TIPS = {
	'MODIS/061/MOD09GA': 'Daily surface reflectance of MODIS Terra (MOD09GA, since 2000-02-24), bands 2 and 7, 500 m',
	'MODIS/061/MYD09GA': 'Daily surface reflectance of MODIS Aqua (MYD09GA, since 2002-07-04), bands 2 and 7, 500 m',
	'dNBR': 'NBR before minus NBR after the fire, in the 7 classes of the USGS (Key & Benson 2006)',
	'RBR': 'Relativized Burn Ratio (Parks et al. 2014): a continuous map, without classes',
	'RdNBR': 'Relative dNBR (Miller & Thode 2007): dNBR / sqrt(|NBR before|), in the 4 classes of the article '
	         '(unchanged, low, moderate and high severity); also with MODIS Terra and Aqua',
}
FIRE_INDICES = [('dNBR (USGS classes)', 'dNBR'), ('RBR (continuous, no classes)', 'RBR'),
                ('RdNBR (Miller & Thode 2007 classes)', 'RdNBR')]
# which burned patches the perimeter keeps (services.burn_severity: seed or largest)
FIRE_KEEP = [('every burned patch', 'all'), ('the largest patch', 'largest'), ('the patch nearest to a point', 'seed')]
# the two periods of the burn severity, at first those of the example of the manual: the fire of August 2023 in Teide
# National Park (Tenerife)
FIRE_DATES = {'before_start': '2023-05-15', 'before_end': '2023-08-14', 'after_start': '2023-09-15',
              'after_end': '2023-11-30'}
POLL_MS = 30000
ALPHA = 0.05  # «Significant pixels only»: the pixels with p < ALPHA of the trend test
MAX_VERTICES = 20000
MAP_PIXELS = 4000000  # maps downloaded as GeoTIFF: at most these pixels (16 MB), always those of the data; a bigger
# region is not computed (services.check_pixels: a warning with what to change)
# how to compute with the user's own account instead of the shared one of MonitorEO, after its warnings
OWN_PROJECT = ' In this panel: write your project in "Project" and press "Authenticate…".'
# the data of Earth Engine outside the catalog (monitoreo.assets): images with dates, aggregated in time like the
# variables (collection=), or a fixed image without dates, like the elevation (image=)
USES = [('Images with dates (collection)', 'collection'), ('Fixed image (image)', 'image')]
# their arguments besides collection, which the maps of a result keep (add_result_map)
SOURCE = ('image', 'band', 'band_reducer', 'band_scale', 'band_offset', 'unit', 'terrain')
# how their bands are computed: one, or several combined on each pixel (band_reducer of monitoreo.variable)
REDUCERS = [('One band', ''), ('Sum of the bands', 'sum'), ('Mean of the bands', 'mean')]
NO_FILTERS = ('The data of Earth Engine outside the catalog keep only their own mask: the pixel filters are for the '
              'variables of the catalog')
NO_SNOW_NDSI = ('The snow by its NDSI is for the variables of Sentinel-2 and Landsat of the catalog, with the filter '
                'snow checked (not for MODIS, the data of Earth Engine by their ID, the variables with fixed filters '
                'nor those that measure water: open water has a high NDSI too)')
NO_TOPOGRAPHIC = ('The topographic correction is for the surface reflectance of Landsat (Sentinel-2 comes already '
                  'corrected; not for the land surface temperature, the snow or cloud frequency, MODIS, the climate or '
                  'the fixed layers)')
NO_HARMONIZE = ('The harmonization of Landsat 5 and 7 with Landsat 8 and 9 is for the variables of Landsat computed '
                'from its surface reflectance (not the land surface temperature, the snow or cloud frequency, the NDWI '
                'and the NDSI, which measure water and snow, nor the other sensors)')
NO_LANDSAT7 = 'Landsat 7 after 2003 is for the variables of Landsat of the catalog'
NO_VIEW_ZENITH = ('The view zenith angle is for the daily surface reflectance of MODIS (MODIS/061/MOD09GA and MYD09GA) '
                  'of the catalog: its NDWI, LSWI and cloud frequency (CF)')
# the minimum coverage of the steps of the series (min_coverage); by default, None: 80 % of what the best step sees, left out
# in the anomalies, trends, comparisons and recovery and only a warning in the series (coverage.check_least)
MIN_COVERAGE = [('As each analysis: 80% of the best step', None), ('50% of the region', 0.5), ('80% of the region', 0.8),
                ('Keep every step', 0)]
# the analyses that compare steps, which can compare common pixels (common_pixels)
TIDE = ('time_series', 'trend_table')  # those with the yearly values without the tide (tide)
COMMON_PIXELS = ('anomalies', 'trend_table', 'compare_series', 'recovery_metrics')
READ_HINT = ('Write the ID of an image or a collection of images of Earth Engine (e.g. IDAHO_EPSCOR/TERRACLIMATE) and '
             'press Read: its bands, units, licence and how to cite it')
ZONE_STATS = ['p25', 'p50', 'p75', 'mean']  # the statistics of each band of Gradients (of a categorical layer, mode)
REGION_STATS = list(catalog.REGION_STATS)  # and of the whole region, without bands (services.region_stats)
RECOVERY_STEPS = [('Monthly', 'monthly'), ('16 days', '16-day'), ('Annual', 'annual')]  # recovery.check
# the direction of the change after the event (recovery.DIRECTIONS): by default that of the first year after it
RECOVERY_DIRECTIONS = [('That of the first year', None), ('Decrease', 'decrease'), ('Increase', 'increase')]
# the change map of LandTrendr (services.breaks_map): the direction of the change and, of several, which one (breaks.SORTS)
CHANGE_DIRECTIONS = [('Decrease', 'decrease'), ('Increase', 'increase')]
CHANGE_SORTS = [('The greatest', 'greatest'), ('The fastest', 'fastest'), ('The newest', 'newest')]
# the analyses of the panel: the method that gives its parameters (its function of monitoreo.services and its
# arguments, without its outputs: see monitoreo.parameters), what it is and its button
PANEL = {
	'series': ('series_call', 'the time series (with Compare with, the comparison of the periods)',
	           'Compute the time series'),
	'trend_table': ('trend_table_call', 'the trend table of the region', 'Trend table of the region'),
	'trend_map': ('trend_map_call', 'the trend map', 'Trend map'),
	'map': ('map_call', 'the map (with Compare with, the difference of the periods)', 'Add the layer to the map'),
	'areas': ('areas_call', 'the area by class', 'Compute the areas'),
	'zones': ('zones_call', 'the statistics of the region or of each band', 'Statistics of the region or each band'),
	'transect': ('transect_call', 'the profile along the line', 'Profile along the line'),
	'animation': ('animation_call', 'the animation', 'Make the animation'),
	'export_map': ('export_map_call', 'the export of the map', 'Map (GeoTIFF)'),
	'export_series': ('export_series_call', 'the export of the series', 'Series (CSV)'),
	'burn': ('burn_call', 'the burn severity', 'Compute the severity'),
	'images': ('images_call', 'the count of images and observations', 'Count images and observations'),
	'anomalies': ('anomalies_call', 'the standardized anomalies of the series', 'Compute the anomalies'),
	'recovery': ('recovery_call', 'the recovery after a disturbance', 'Compute the recovery'),
	'changes': ('changes_call', 'the change map (LandTrendr)', 'Change map'),
}
# the analysis of the panel of each analysis of monitoreo.parameters (the tiles of a map and its figure: its map)
GROUPS = {'time_series': 'series', 'compare_series': 'series', 'trend_table': 'trend_table', 'trend_map': 'trend_map',
          'download_trend': 'trend_map', 'map_layer': 'map', 'download_image': 'map', 'map_figure': 'map',
          'rgb_map': 'map', 'download_rgb': 'map', 'compare_map': 'map', 'download_comparison': 'map',
          'area_by_class': 'areas', 'region_stats': 'zones', 'transect': 'transect', 'timelapse': 'animation',
          'export_image': 'export_map', 'time_series_to_drive': 'export_series', 'burn_severity': 'burn',
          'image_count': 'images', 'anomalies': 'anomalies', 'recovery_metrics': 'recovery', 'breaks_map': 'changes'}
# the analyses with Compare with: on for the comparisons of two periods, off for the others
COMPARED = ('time_series', 'compare_series', 'map_layer', 'download_image', 'map_figure', 'rgb_map', 'download_rgb',
            'compare_map', 'download_comparison')
# what is computed: a variable of the catalog, or the data of Earth Engine by their ID
DATA = ('variable', 'sensor', 'collection', 'ref', 'image', 'band', 'band_reducer', 'band_scale', 'band_offset', 'unit',
        'terrain', 'categorical')
# the fields of the panel that the parameters set, in this order (the variable first: it greys out some of the others);
# those of COMBOS are the list of the panel of the same name
# (the pixel filters after the right axis of the chart by day of the year: the view zenith angle is enabled by the
# variable of either axis, so it is applied or reported with those of the parameters, not with those of the panel)
FIELDS = ('variable', 'region', 'line', 'where', 'period', 'compare', 'season', 'step', 'ts_metric', 'stat',
          'min_coverage', 'common_pixels', 'tide', 'doy', 'doy_interannual', 'doy_other', 'ring', 'anomaly_reference', 'anomaly_threshold',
          'recovery_event', 'recovery_step', 'recovery_years', 'recovery_equilibrium', 'recovery_direction',
          'recovery_affected',
          'recovery_control', 'change_metric', 'change_direction', 'change_sort', 'change_min', 'change_duration',
          'change_years', 'change_segments', 'change_recovery', 'change_pval', 'quality', 'trend_step',
          'trend_part', 'trend_metric', 'trend_test', 'trend_deseasonalize', 'trend_zones', 'trend_min_years',
          'trend_alpha', 'trend_fdr', 'trend_colours', 'map_metric', 'map_z', 'map_detrend', 'map_fdr', 'temporal', 'interannual', 'map_kind', 'map_colours', 'resolution', 'zones',
          'stats', 'area_kind', 'area_map', 'area_breaks', 'area_step', 'anim_step', 'anim_metric', 'anim_fps', 'anim_colours',
          'anim_same', 'fire_index', 'fire_sensor', 'fire_metric',
          'fire_before', 'fire_after', 'fire_season', 'fire_perimeter')
COMBOS = ('step', 'ts_metric', 'stat', 'doy_interannual', 'recovery_step', 'recovery_direction', 'change_metric',
          'change_direction', 'change_sort', 'trend_step', 'trend_part', 'trend_metric', 'trend_test',
          'map_metric',
          'temporal', 'interannual', 'area_kind', 'area_step', 'anim_step', 'anim_metric', 'fire_index', 'fire_sensor', 'fire_metric')
REGION_LAYER = 'Region of the parameters'  # the temporary layers of a region or a line of some parameters
LINE_LAYER = 'Line of the parameters'
_MISSING = object()


def level(name):
	"""Qgis message level NAME (Info, Warning, Critical, Success) in QGIS 3 and 4."""
	enum = getattr(Qgis, 'MessageLevel', None)
	return getattr(enum, name) if enum is not None and hasattr(enum, name) else getattr(Qgis, name)


def pseudocolor(layer, vmin, vmax, palette, band=1, years=False, open_start=False):
	"""Colour the band BAND of LAYER (default: the first) with the colours PALETTE (hex) spread from VMIN to VMAX; with
	YEARS, its values are years: the legend has them whole, and with OPEN_START the first one as «≤ 1986»."""
	if vmax <= vmin:
		vmax = vmin + 1e-6
	n = len(palette)
	items = [QgsColorRampShader.ColorRampItem(vmin + (vmax - vmin) * i / max(n - 1, 1), QColor('#' + c.lstrip('#')),
	                                          f'{vmin + (vmax - vmin) * i / max(n - 1, 1):{".0f" if years else ".4g"}}')
	         for i, c in enumerate(palette)]
	if open_start:
		items[0].label = f'≤ {items[0].label}'
	ramp = QgsColorRampShader(vmin, vmax)
	ramp.setColorRampItemList(items)
	shader = QgsRasterShader()
	shader.setRasterShaderFunction(ramp)
	renderer = QgsSingleBandPseudoColorRenderer(layer.dataProvider(), band, shader)
	renderer.setClassificationMin(vmin)
	renderer.setClassificationMax(vmax)
	layer.setRenderer(renderer)


def rgb(layer, lo, hi, bands=(1, 2, 3)):
	"""Show the bands BANDS of LAYER (default: the first three, those of a true colour, red, green and blue) as its
	red, green and blue, the three stretched together from LO to HI (one range for the three, as in the other tools,
	so that the colours keep their balance)."""
	if hi <= lo:
		hi = lo + 1e-6
	provider = layer.dataProvider()
	renderer = QgsMultiBandColorRenderer(provider, *bands)
	for band, set_enhancement in zip(bands, (renderer.setRedContrastEnhancement, renderer.setGreenContrastEnhancement,
	                                         renderer.setBlueContrastEnhancement)):
		enhancement = QgsContrastEnhancement(provider.dataType(band))
		enhancement.setContrastEnhancementAlgorithm(
			QgsContrastEnhancement.ContrastEnhancementAlgorithm.StretchToMinimumMaximum)
		enhancement.setMinimumValue(lo)
		enhancement.setMaximumValue(hi)
		set_enhancement(enhancement)
	layer.setRenderer(renderer)


def rgb_caption(lo, hi, stretch=None):
	"""The legend of a true colour shown from LO to HI (reflectance), as in the other tools, and how it was stretched
	(the text of STRETCH, see monitoreo.maps.stretch_of, if given)."""
	text = stretch.get('text') if isinstance(stretch, dict) else None
	return f'True colour (red, green, blue): reflectance from {lo:.4g} to {hi:.4g}' + (f' ({text})' if text else '')


def paletted(layer, band, classes):
	"""Colour the band BAND of LAYER with a colour for each of its values (a paletted renderer: unique values), from
	CLASSES ([{'value', 'color' ('#rrggbb'), 'label'}]); the legend of the layer shows their labels."""
	items = [QgsPalettedRasterRenderer.Class(c['value'], QColor(c['color']), c['label']) for c in classes]
	layer.setRenderer(QgsPalettedRasterRenderer(layer.dataProvider(), band, items))


def dated(layer, first, last):
	"""Give LAYER the days FIRST to LAST (YYYY-MM-DD) in the Temporal Controller of QGIS."""
	props = layer.temporalProperties()
	props.setMode(Qgis.RasterTemporalMode.FixedTemporalRange)
	begin = QDateTime(QDate.fromString(first, 'yyyy-MM-dd'), QTime(0, 0))
	end = QDateTime(QDate.fromString(last, 'yyyy-MM-dd').addDays(1), QTime(0, 0))
	props.setFixedTemporalRange(QgsDateTimeRange(begin, end, True, False))
	props.setIsActive(True)


CREDITS_HEADING = 'Credits of the data:'  # in the abstract of a layer, before its credits (see figure_layout)
MANUAL_HEADING = 'What it is (manual of MonitorEO):'  # the sections of the wiki of its variables (res['manual'])
REFERENCES_HEADING = 'References (cite them with this layer):'  # before its references (and its credits, earlier)


def references_text(res):
	"""The references and credits of a result (monitoreo.references), for the abstract of its layer: the credits under
	their own heading, CREDITS_HEADING, for the print layouts (figure_layout), after the data of its values («Data:
	...», data_source), as the figures of services.map_figure."""
	refs = [r['text'] for r in res.get('references') or []]
	credits = ([f"Data: {res['data_source']}"] if res.get('data_source') else []) + \
		[c for c in res.get('credits') or [] if c]
	links = [f"{m['title']}: {m['url']}" for m in res.get('manual') or [] if isinstance(m, dict) and m.get('url')]
	return (((f'\n\n{MANUAL_HEADING}\n' + '\n'.join(links)) if links else '') +  # what each variable is
	        ((f'\n\n{REFERENCES_HEADING}\n' + '\n'.join(refs)) if refs else '') +
	        ((f'\n\n{CREDITS_HEADING}\n' + '\n'.join(credits)) if credits else ''))


def layer_credits(text):
	"""The credits of the data in the abstract TEXT of a layer of the plugin (references_text): the lines under
	CREDITS_HEADING until a blank line. A layer of an earlier version of the plugin has them at the end of its
	references, without that heading: of the lines under REFERENCES_HEADING, those that are the credit of a dataset of
	catalog.json (Copernicus Sentinel, USGS Landsat, Copernicus DEM, FAO GAUL...), whatever its years."""
	lines = [line.strip() for line in str(text or '').splitlines()]
	heading = CREDITS_HEADING if CREDITS_HEADING in lines else REFERENCES_HEADING
	if heading not in lines:
		return []
	out = []
	for line in lines[lines.index(heading) + 1:]:
		if not line:
			break
		out.append(line)
	if heading == REFERENCES_HEADING:
		known = [re.compile(re.sub(r'\\\{(year|month_year|data_years)\\\}', '.+', re.escape(d['credit'])))
		         for d in catalog.load()['datasets'].values() if d.get('credit')]
		out = [line for line in out if any(k.fullmatch(line) for k in known)]
	return out


def add_layer(layer, group=None):
	"""Add LAYER to the project, on top of the layer tree or of GROUP."""
	if group is None:
		QgsProject.instance().addMapLayer(layer)
	else:
		QgsProject.instance().addMapLayer(layer, False)
		group.insertLayer(0, layer)


def result_maps(tool, args):
	"""The maps that the window of a result of TOOL ('time_series' or 'trend_table') with ARGS offers: that of its
	whole period (of a trend, the trend of the values of each year) and those of each of its steps (its years, months
	or periods of 16 days; of a trend, its parts of the year), as in the assistant (see monitoreo.steps)."""
	period = period_text(args['start'], args['end'])
	if tool == 'trend_table':
		main = {'key': '', 'label': f'Annual trend ({period})', 'step': 'annual'}
	else:
		main = {'key': '', 'label': f'Whole period ({period})', 'start': args['start'], 'end': args['end']}
	return [main] + steps.map_steps(tool, args)


def quota_text(once=False):
	"""The warning of services.quota_warning (Earth Engine has put the project in restricted mode: it has spent its
	noncommercial compute quota, so computations are slow and may fail), with the shared account of MonitorEO followed
	by how to use the user's own project in this panel; or None. ONCE: only the first time of each restricted mode."""
	text = services.quota_warning(once=once)
	return text + OWN_PROJECT if text and services.shared() else text


def too_many_text(description, e):
	"""The warning of the task DESCRIPTION whose map does not fit on the pixels of the data (services.TooManyPixels
	E): by how much it exceeds the limit and what to change."""
	fit = ', '.join(f"{s['sensor']} ({s['resolution']:g} m)" for s in e.sensors)
	return (f'{description}: not computed. At {e.resolution:g} m, the pixels of the data, the map would have '
	        f'{e.pixels:,} pixels, {e.excess:,}% more than the {e.max_pixels:,} of the maps added to QGIS. Choose '
	        + (f'another sensor ({fit}), ' if fit else '')
	        + f'a region with at most {e.share:g}% of its extent, or Export to Google Drive (no size limit)')


def true_colour(region, opts, path, resolution=None, stretch=None):
	"""The true colour of the images of the map with the arguments OPTS (services.download_rgb: the GeoTIFF PATH with
	the bands red, green and blue, on the grid of pixels of RESOLUTION m, that of the map, so that their pixels match)
	or, if it cannot be downloaded, its Earth Engine tiles (services.rgb_map, stretched from STRETCH[0] to STRETCH[1]
	if given). In a task."""
	try:
		return services.download_rgb(region, path=path, resolution=resolution, **opts)
	except Exception as e:
		out = services.rgb_map(region, **dict(opts, **({'vmin': stretch[0], 'vmax': stretch[1]} if stretch else {})))
		out['error'] = str(e)
		return out


def result_warnings(result):
	"""The warnings of the periods of the answers of the services in RESULT (an answer, a list or tuple of them, or a
	dictionary of them, as that of maps_work): their days without images of their data, or their values of Landsat 5 or
	7 and of Landsat 8 or 9 not harmonized (see monitoreo.coverage), [texts], each once."""
	found = []
	for r in (result if isinstance(result, (list, tuple)) else [result]):
		if not isinstance(r, dict):
			continue
		for d in [r] + [v for v in r.values() if isinstance(v, dict)]:
			for w in d.get('warnings') or [] if isinstance(d.get('warnings'), list) else []:
				if w and w not in found:
					found.append(w)
	return found


def warned_text(description, warned):
	"""The message of the task DESCRIPTION with its warnings WARNED ([texts]) for the message bar, which reads HTML: several,
	a line each, so that they do not read as one sentence."""
	if len(warned) == 1:
		return f'{description}: {esc(warned[0])}'
	return f'{description}:' + ''.join(f'<br>• {esc(w)}' for w in warned)


def show_lines(item, width, most=10):
	"""The height of the text of ITEM, a message of the bar of QGIS (WIDTH pixels wide), for all its lines (at most MOST):
	by default it has only one, and the others are seen with a scroll bar."""
	browser = item.findChild(QTextBrowser)
	if browser is None:  # another version of QGIS: its own height
		return
	line = browser.fontMetrics().lineSpacing()
	text = browser.document().clone()
	text.setTextWidth(max(200, width - 12 * line))  # without the icon and the buttons of the bar
	height = int(min(text.size().height(), most * line)) + line // 2
	browser.setStyleSheet(browser.styleSheet() + f' QTextEdit {{ min-height: {height}px; max-height: {height}px; }}')


def restretch(res, percentiles=None, given=None, over='the values of the file', symmetric=False):
	"""The GeoTIFF of the map RES (an answer of monitoreo.services with its file) with the colour ramp that the panel
	asks for, when its service could not make it: between the PERCENTILES (lo, hi) of the values of its first band, if
	its stretch has others (symmetric around 0 with SYMMETRIC, as the slope of a trend), and from the minimum and
	maximum of GIVEN ((vmin, vmax), None where not given). Updates its min, max and stretch (see maps.stretch_of).
	A logarithmic scale (maps.is_log) stays with the new ends, if they are far enough apart. Without a file, values or with classes (a categorical layer), RES as it is. Returns RES."""
	if not isinstance(res, dict) or not res.get('file') or res.get('classes') is not None or res.get('min') is None:
		return res
	pct, (vmin, vmax) = tuple(percentiles or maps.STRETCH), given or (None, None)
	had = res.get('stretch') if isinstance(res.get('stretch'), dict) else {}
	ends = (res['min'], res['max'])
	if percentiles is None or (vmin is not None and vmax is not None) or tuple(had.get('percentiles') or ()) == pct:
		pass  # stretched so by its service, or from the minimum and maximum given
	elif not had and pct == tuple(maps.STRETCH):  # stretched so by its service (by default), without saying it
		res['stretch'] = maps.stretch_of(over, pct, False, False)
	else:
		lo, hi = services._percentiles(res['file'], *pct)
		if lo is not None:
			if symmetric:
				m = max(abs(lo), abs(hi)) or 1e-6
				lo, hi = -m, m
			res['min'], res['max'] = lo, hi
			res['stretch'] = maps.stretch_of(over, pct, False, False)
	if vmin is not None or vmax is not None:
		res['min'], res['max'] = given_colours(given, res['min'], res['max'])
		res['stretch'] = maps.stretch_of(over, pct, vmin is not None, vmax is not None)
	if had.get('blue_below') is not None and res.get('palette'):  # the blue of the water, below that value with any ends
		res['palette'] = maps.other_ends(res['palette'], ends, (res['min'], res['max']), had['blue_below'])
		res['stretch'] = dict(res['stretch'], blue_below=had['blue_below'])
	if had.get('log') and (res['min'], res['max']) != ends:
		res['palette'], log = maps.ramp_between({'pm': maps.legend_colours(res['palette'], *ends), 'log_ramp': True},
		                                        res['min'], res['max'])
		if log:
			st = res['stretch']
			res['stretch'] = maps.stretch_of(st.get('over'), pct, vmin is not None, vmax is not None, log=True)
	return res


def anomaly_maps(res):
	"""The maps of the result of the anomalies RES (as res['maps'] of the series, for results.map_row): that of each
	episode with one (services.anomalies, episode_maps), the strongest (the greatest intensity) first."""
	out, episodes, given = [], res.get('episodes') or [], res.get('episode_maps') or []
	from .results import EPISODE_COLUMNS, named_steps
	names, _ = named_steps(res, episodes, EPISODE_COLUMNS)  # '2022-23' in an annual season that crosses the new year
	for i in services.anomaly.strongest_first(episodes) if given else []:
		e, m = names[i], given[i]
		if m.get('map'):
			out.append({'label': f"z of the episode {e['start']} to {e['end']} ({e['region']}, peak {e['peak']:+.2f}, "
			                     f"intensity {e['intensity']:+.1f})",
			            'anomaly': m['map'], 'start': m['map']['other_start'], 'end': m['map']['other_end'], 'key': None})
	return out


def maps_work(kind, region, opts, folder, download, tiles, colors=None, stretch=None, percentiles=None):
	"""The layers of a map with the arguments OPTS, in a task: with KIND 'index' or 'both', the map of the variable
	(DOWNLOAD: the GeoTIFF map.tif, or trend.tif, of FOLDER or, if it cannot be downloaded, TILES), stretched between
	the PERCENTILES (lo, hi; by default maps.STRETCH) of its values, and from the minimum and maximum of COLORS
	((vmin, vmax), None where not given) if given (see restretch); with KIND 'rgb' or 'both', the true colour of the
	same images and pixels (rgb.tif, on the grid of the map; see true_colour: with 'both', with its own stretch, that
	of the true colour). Returns {'index', 'rgb'} (those asked for) and, if only the true colour of 'both' failed,
	'rgb_error' instead of 'rgb' (the map is added all the same). First, whether the map fits on the pixels of the
	data (services.check_pixels: if not, TooManyPixels, before computing anything)."""
	services.check_pixels(region, MAP_PIXELS, rgb=kind != 'index', **opts)  # with a true colour: sensors that have it
	out = {}
	if kind != 'rgb':
		trend = download is services.download_trend
		ends = {k: v for k, v in zip(('vmin', 'vmax'), colors or ()) if v is not None}
		taken = {k: v for k, v in ends.items() if takes(download, k)}  # the services compute them with the stretch
		try:
			out['index'] = download(region, path=os.path.join(folder, 'trend.tif' if trend else 'map.tif'),
			                        **dict(opts, **taken))
		except Exception as e:
			extra = {k: v for k, v in zip(('vmin', 'vmax'), colors or ()) if v is not None}
			if percentiles and tuple(percentiles) != tuple(maps.STRETCH) and takes(tiles, 'percentiles'):
				extra['percentiles'] = list(percentiles)
			out['index'] = tiles(region, **dict(opts, **extra))
			out['index']['error'] = str(e)
		else:  # the percentiles, here if its service does not take them (download_trend); the minimum and maximum too
			said = out['index'].get('stretch') if ends and taken == ends else None  # its service took the ends
			restretch(out['index'], None if takes(download, 'percentiles') else percentiles, colors,
			          'the slope of the file (symmetric around 0)' if trend else 'the values of the file', trend)
			if isinstance(said, dict):  # how its service said it stretched them (with the percentiles it used)
				out['index']['stretch'] = said
	if kind != 'index':
		# with Both, the true colour has its own stretch (maps.RGB_STRETCH): the colour range is that of the map
		rgb_opts = {k: v for k, v in opts.items() if kind == 'rgb' or k not in ('percentiles', 'vmin', 'vmax')}
		try:
			out['rgb'] = true_colour(region, rgb_opts, os.path.join(folder, 'rgb.tif'),
			                         (out.get('index') or {}).get('resolution'), stretch)
		except Exception as e:
			if kind == 'rgb':
				raise
			out['rgb_error'] = str(e)
	return out


def figure_layout(canvas, name='MonitorEO figure'):
	"""A print layout (A4 landscape) of the map of CANVAS, added to the project with a free NAME: the map with a grid
	of coordinates, the legend, a scale bar, a north arrow, the title (the name of the top visible layer) and the credits
	of the layers of MonitorEO (from their metadata) with the citation of MonitorEO."""
	from qgis.core import (QgsLayoutItemLabel, QgsLayoutItemLegend, QgsLayoutItemMap, QgsLayoutItemMapGrid,
	                       QgsLayoutItemPicture, QgsLayoutItemScaleBar, QgsLayoutPoint, QgsLayoutSize, QgsPrintLayout)
	from qgis.PyQt.QtCore import QRectF
	from qgis.PyQt.QtGui import QFont
	from monitoreo.figures import decimals
	project = QgsProject.instance()
	manager = project.layoutManager()
	title = name
	k = 1
	while manager.layoutByName(title):
		k += 1
		title = f'{name} {k}'
	layout = QgsPrintLayout(project)
	layout.initializeDefaults()  # A4 landscape, 297 x 210 mm
	layout.setName(title)
	visible = [n.layer() for n in project.layerTreeRoot().findLayers() if n.isVisible() and n.layer() is not None]
	top = visible[0].name() if visible else 'MonitorEO'
	label = QgsLayoutItemLabel(layout)
	label.setText(top)
	font = QFont()
	font.setPointSize(14)
	font.setBold(True)
	label.setFont(font)
	layout.addLayoutItem(label)
	label.attemptMove(QgsLayoutPoint(12, 6))
	label.attemptResize(QgsLayoutSize(273, 10))
	item = QgsLayoutItemMap(layout)
	item.attemptSetSceneRect(QRectF(12, 18, 205, 160))
	item.setCrs(canvas.mapSettings().destinationCrs())
	item.zoomToExtent(canvas.extent())  # the map keeps its 205 x 160 mm, with all the extent of the canvas in it
	layout.addLayoutItem(item)
	grid = item.grid()
	grid.setEnabled(True)
	extent = item.extent()
	step = _nice(max(extent.width(), extent.height()) / 5)
	grid.setIntervalX(step)
	grid.setIntervalY(step)
	grid.setStyle(QgsLayoutItemMapGrid.GridStyle.Cross)
	grid.setAnnotationEnabled(True)
	# the decimals that tell apart the lines of the grid (at least 2 in degrees, as the figures of monitoreo)
	grid.setAnnotationPrecision(decimals(step, 2 if canvas.mapSettings().destinationCrs().isGeographic() else 0))
	legend = QgsLayoutItemLegend(layout)
	legend.setLinkedMap(item)
	legend.setTitle(tr('Legend'))
	layout.addLayoutItem(legend)
	legend.attemptMove(QgsLayoutPoint(222, 18))
	scale = QgsLayoutItemScaleBar(layout)
	scale.setStyle('Single Box')
	scale.setLinkedMap(item)
	scale.applyDefaultSize()
	layout.addLayoutItem(scale)
	scale.attemptMove(QgsLayoutPoint(14, 166))
	north = QgsLayoutItemPicture(layout)
	north.setPicturePath(':/images/north_arrows/layout_default_north_arrow.svg')
	north.setLinkedMap(item)
	layout.addLayoutItem(north)
	north.attemptMove(QgsLayoutPoint(200, 20))
	north.attemptResize(QgsLayoutSize(12, 12))
	credits = []
	for layer in visible:  # the credits of the data that the plugin writes in the metadata of its layers
		credits += layer_credits(layer.serverProperties().abstract() if hasattr(layer, 'serverProperties') else '')
	from monitoreo import about
	note = QgsLayoutItemLabel(layout)
	note.setText('\n'.join(list(dict.fromkeys(credits)) + [f'Computed with MonitorEO in Google Earth Engine. '
	                                                        f'{about.CITATION}']))
	small = QFont()
	small.setPointSize(7)
	note.setFont(small)
	layout.addLayoutItem(note)
	note.attemptMove(QgsLayoutPoint(12, 182))
	note.attemptResize(QgsLayoutSize(273, 22))
	manager.addLayout(layout)
	return layout


def _nice(x):
	"""The number 1, 2 or 5 × 10^k closest below X (the step of a grid)."""
	from monitoreo.figures import nice
	return nice(x)


def data_name(var, sensor=True):
	"""What the arguments VAR compute, for the titles of the tasks: the variable of the catalog with its sensor (with
	SENSOR: NDVI (Sentinel-2)), or the ID and band (or the reducer of its bands: monitoreo.variable.band_text) of the
	data of Earth Engine outside it (IDAHO_EPSCOR/TERRACLIMATE pr, IDAHO_EPSCOR/TERRACLIMATE sum of aet, def), which
	have no variable nor sensor."""
	if var.get('variable'):
		return f"{var['variable']} ({var['sensor']})" if sensor else var['variable']
	return f"{var.get('collection') or var.get('image') or '?'} {variables.band_text(var)}".strip()


def bands_note(records):
	"""What the panel says of the bands checked to combine (RECORDS: theirs in services.describe_asset) when they
	differ: in pixel size (they are combined on those of the first band), or in the unit, scale or offset of their
	records (the Band scale, Band offset and Unit of the panel are those of every band); '' if they do not."""
	notes = []
	sizes = [r.get('resolution_m') for r in records]
	if len(set(sizes)) > 1 and sizes[0]:
		notes.append(f'The bands checked have pixels of different sizes: they are combined on those of the first '
		             f'({sizes[0]:g} m).')
	differ = [what for key, what in (('units', 'units'), ('band_scale', 'scales'), ('band_offset', 'offsets'))
	          if len({str(r.get(key)) for r in records}) > 1]
	if differ:
		notes.append(f"Their records give different {' and '.join(differ)}: the Band scale, Band offset and Unit "
		             'apply to every band, so combine bands of the same quantity.')
	return ' '.join(notes)


def burn_stem(index):
	"""The name of the files of a burn severity of the index INDEX, without extension."""
	return 'burn_severity' + {'RBR': '_rbr', 'RdNBR': '_rdnbr'}.get(index, '')


def collection_label(collection, collections=()):
	"""The short name of the Earth Engine COLLECTION in the list Variable: its last part (MOD13Q1, S2_SR_HARMONIZED),
	or its last two when another of COLLECTIONS ends as it does (MODIS-Aqua/L3SMI and MODIS-Terra/L3SMI: the Chl-a of
	Aqua and of Terra)."""
	parts = str(collection or '').rstrip('/').split('/')
	shared = [c for c in collections if c != collection and str(c).rstrip('/').split('/')[-1] == parts[-1]]
	return '/'.join(parts[-2:]) if shared and len(parts) > 1 else parts[-1]


def burn_label(title, collection=None):
	"""The name of a burn severity of title TITLE in the list of results and of its layer: TITLE, with the product of
	MODIS of COLLECTION after the sensor (Modis MYD09GA), so that Terra and Aqua can be told apart, if it does not say
	it already."""
	short = str(collection or '').split('/')[-1]
	if not short or short in title:
		return title
	return title.replace(' Modis ', f' Modis {short} ', 1)


def number(value):
	"""VALUE (a number, or None) as the text of a field: '' if None."""
	return '' if value is None else format(float(value), '.10g')


def unit_text(res):
	"""The unit of the values of the map RES for its abstract ('[NDVI]', 'mm', 'mm / year' of a trend): '(unit not
	given)' for the data of Earth Engine outside the catalog computed without one (whose trends have ' / year')."""
	unit = str(res.get('unit') or '').strip()
	return '(unit not given)' if not unit or unit.startswith('/') else unit


def effis_item(area):
	"""The entry of the list Burnt area for the burnt area AREA of EFFIS (a row of services.find_burnt_areas): its
	text, with its place, first day and hectares, and its data, its id."""
	place = ', '.join(str(x) for x in (area.get('commune'), area.get('province'), area.get('country'))
	                  if x and x != 'N.A.')
	date = str(area.get('firedate') or '')[:10]
	ha = area.get('area_ha')
	return (f"EFFIS {area['effis_id']}" + (f' · {place}' if place else '') + (f' · {date}' if date else '')
	        + (f' · {float(ha):,.0f} ha' if ha not in (None, '') else '')), int(area['effis_id'])


def sea_item(sea):
	"""The entry of the list Sea for the sea SEA (a row of services.find_seas): its text, with its name, area and
	MRGID (and, for a sea of several sea areas, the Mediterranean Sea, how many: one region), and its data, the
	MRGID."""
	parts = f" · its {len(sea['PARTS'])} sea areas as one" if sea.get('PARTS') else ''
	return f"{sea['NAME']} · {sea['AREA_KM2']:,.0f} km²{parts} (MRGID {sea['MRGID']})", int(sea['MRGID'])


def admin_item(unit, level):
	"""The entry of the list Unit for the administrative unit UNIT (a row of services.find_admin_units) of LEVEL: its
	text, with the full name (DISP_EN) and the code, and its data, (level, code): the GAUL code, an integer, at levels 1
	and 2 (FAO GAUL 2025); the code of the INE, a string of 5 digits, of a municipality of Spain (level 3)."""
	level = int(level)
	if level == municipalities.LEVEL:
		code = str(unit['ADMIN3_CODE']).strip().zfill(5)
		return f"{unit.get('DISP_EN') or unit['NAME']} · INE {code}", (level, code)
	code = int(unit[f'GAUL{level}_CODE'])
	return f"{unit.get('DISP_EN') or unit[f'GAUL{level}_NAME']} (GAUL {code})", (level, code)


def admin_region(units):
	"""The region of the administrative UNITS ([(level, code)], of one level, one or several): {'admin3': code} or {'admin3':
	[codes]}, whose tables and charts have a row or a line of each."""
	codes = [code for _, code in units]
	return {f'admin{units[0][0]}': codes[0] if len(codes) == 1 else codes}


def admin_name(text):
	"""The name of a unit in its entry TEXT of the list Unit (see admin_item), without its code."""
	return re.split(r' · INE | \(GAUL |, level ', text)[0]


def wdpa_region(ids):
	"""The region of the protected areas of IDS, one or several: {'wdpa_id': id} or {'wdpa_id': [ids]}, whose tables and charts
	have a row or a line of each."""
	return {'wdpa_id': ids[0] if len(ids) == 1 else list(ids)}


def wdpa_name(text):
	"""The name of a protected area in its entry TEXT of the list Area (see search_wdpa), without the rest."""
	return re.split(r' · | \(from the parameters', text)[0]


def wdpa_short(text, number):
	"""The protected area NUMBER of the entry TEXT of the list Area in a short line: its name, designation and WDPA ID."""
	parts = text.split(' · ')
	return f"{' · '.join(parts[:2])} (WDPA {number})" if len(parts) > 1 else wdpa_name(text)


def wdpa_summary(added):
	"""The names of the protected areas ADDED ([(text, id)]) in a line, those of the same name (the national and the natural
	park of Sierra Nevada) with their WDPA ID, as in the results (areas.told_apart)."""
	return ', '.join(f['name'] for f in areas.told_apart([{'name': wdpa_name(text), 'id': i} for text, i in added]))


def counted(n, one, many):
	"""N with the noun ONE or, if it is not 1, MANY: '1 municipality of Spain', '3 municipalities of Spain'."""
	return f'{n} {one if n == 1 else many}'


ISLAND_REGION = '«Island at the center of the map»'  # the region of a whole island, as the list Region names it


def found_text(rows, text, one, many, add='', hint=None, island=None):
	"""The message (text, level, seconds) of a search of the name TEXT that found ROWS, areas or units (ONE, MANY), with
	ADD at its end: how many, that they are only the closest names (closest: a typo?), or that there is none; with HINT,
	where the name is (services.level_hint), instead of these two. ISLAND: what to add without HINT, for the name of an
	island (services.island_hint)."""
	island = f'. {island}' if island else ''
	if hint:
		return f'No {one} of this level has "{text}" in its name. {hint}', 'Warning', 12
	if not rows:
		return f'No {one} with "{text}"; try another spelling{island}', 'Warning', 8
	if rows[0].get('closest'):
		near = 'the closest name' if len(rows) == 1 else f'the {len(rows)} closest names'
		return f'No {one} has "{text}" in its name: {near}, check the one chosen{add}{island}', 'Warning', 8
	return f'{counted(len(rows), one, many)} with "{text}"{add}', 'Info', 6 if add else 4


# the list Water of the pixel filters: its default (as each analysis) or one of the states of sensors.water_mode
WATER_MODES = [('As the analysis: flagged in each image (burn severity: permanent water)', True),
               ('Flagged as water in each image (its QA band)', 'qa'),
               ('Permanent water (JRC Global Surface Water)', 'permanent')]


def combo(items, current=None):
	c = QComboBox()
	for label, value in items:
		c.addItem(tr(label), value)  # in the language of the interface (i18n)
	if current is not None:
		c.setCurrentIndex([v for _, v in items].index(current))
	return c


def note_style(label):
	"""LABEL as a note: small and in the muted colour of the palette of the theme (its placeholder text), which reads on
	the light and the dark themes, not a fixed grey."""
	label.setStyleSheet('font-size: 11px;')
	label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
	return label


def right_axis_items(variables):
	"""The items of Right axis from VARIABLES (services.list_variables): those with dates, each with 'several' when
	several collections have its variable and sensor (the NDWI of MODIS of Terra and of Aqua), which then come one per
	collection, first the one of the variable without collection (catalog.find: what parameters without
	other_collection mean); once each collection (the services name the variable by it: of two entries with the same
	collection, the first one, as catalog.find)."""
	groups, seen = {}, set()
	for v in variables:
		if v.get('static') or (v['variable'], v['sensor'], v['collection']) in seen:
			continue
		seen.add((v['variable'], v['sensor'], v['collection']))
		groups.setdefault((v['variable'], v['sensor']), []).append(v)
	out = []
	for (variable, sensor), vs in groups.items():
		try:
			default = catalog.find(variable, sensor)['col']
		except (KeyError, ValueError):
			default = None
		vs = sorted(vs, key=lambda v: v.get('collection') != default)  # stable: the order of the catalog after it
		out += [dict(v, several=len(vs) > 1) for v in vs]
	return out


def _collection_of(v):
	"""The collection of the variable of the catalog V ({'variable', 'sensor', 'collection'}): that given, else that of
	catalog.find (None if it is not in the catalog)."""
	if v.get('collection'):
		return v['collection']
	try:
		return catalog.find(v['variable'], v['sensor'])['col']
	except (KeyError, ValueError, TypeError):
		return None


def right_axis_ok(other, metric, left=None):
	"""Whether the variable OTHER of the catalog (a dict with variable, sensor and, if it has only one, metric) can go on
	the right axis of the chart by day of the year with the metric METRIC of the images of the variable LEFT of the left
	axis: computed as the first one (services._other_spec), so only with its own metric if it has one (the days of SCD,
	the melt-out day of SMOD, the mean of SCF and CF...) and never with the metric of another one (days, melt), and not
	the variable of the left axis itself."""
	if left and (other['variable'], other['sensor']) == (left.get('variable'), left.get('sensor')) and \
			_collection_of(other) == _collection_of(left):
		return False  # the variable of the left axis (not another collection of it: of Terra on one axis, Aqua on the other)
	if services.is_yearly(other['variable'], other['sensor'], other.get('collection')):
		return False  # one image per year has no days of the year (GPP, NPP)
	if metric == 'sum' and not has_sum(other):
		return False
	own = other.get('metric')
	return metric == own if own else metric not in dict(ONLY_METRICS).values() and metric not in YEARLY_METRICS


def has_sum(v):
	"""Whether the lists of the metrics have Sum for the variable V of the panel (a dict with variable): catalog.SUMMED."""
	return bool(v) and catalog.is_summed({'index': v.get('variable'), 'custom': v.get('custom')})


def one_a_year(v):
	"""Whether the variable V of the panel (a dict with variable, sensor, collection and its only metric) has one value per
	year: the snow melt-out day (SMOD), or one image per year (services.is_yearly: the GPP and the NPP)."""
	return v.get('metric') in YEARLY_METRICS or services.is_yearly(v.get('variable'), v.get('sensor'), v.get('collection'))


def temporal_ok(value, yearly):
	"""Whether the temporal aggregation VALUE can be chosen: with one value per year (YEARLY, one_a_year), only the whole period
	or each year."""
	return not yearly or value in ('period', 'annual')


def enable_items(box, ok):
	"""The items of the list BOX whose value OK(value) refuses, greyed out (not chosen); the current one, if refused,
	moved to the first one allowed."""
	model = box.model()
	for i in range(box.count()):
		item = model.item(i) if hasattr(model, 'item') else None
		if item is not None:
			item.setEnabled(bool(ok(box.itemData(i))))
	if not ok(box.currentData()):
		allowed = [i for i in range(box.count()) if ok(box.itemData(i))]
		if allowed:
			box.setCurrentIndex(allowed[0])


def item_enabled(box, i):
	"""Whether the item I of the list BOX can be chosen (not greyed out by enable_items)."""
	model = box.model() if hasattr(box, 'model') else None
	item = model.item(i) if hasattr(model, 'item') else None
	return item is None or item.isEnabled()


def item_index(box, value=None, test=None):
	"""The index of the item of the list BOX whose value is VALUE (or for which TEST(value) is true), or -1."""
	for i in range(box.count()):
		v = box.itemData(i)
		if (test(v) if test else v == value):
			return i
	return -1


# Parameters of an analysis (monitoreo.parameters) ------------------------------------------------------------------

def missing(name, value, reason):
	"""A parameter NAME that was not applied, with its VALUE and the REASON (as parameters.check)."""
	return {'name': name, 'value': value, 'reason': reason}


def exclude_text(value):
	"""What a control ring leaves out (exclude: a region, 'effis' or none) as the panel writes it: '', 'effis', the IDs of
	burnt areas of EFFIS ('203085, 50364') or the region in JSON."""
	if not value or isinstance(value, str):
		return value or ''
	if set(value) == {'effis_id'}:
		ids = value['effis_id']
		return ', '.join(str(i) for i in (ids if isinstance(ids, (list, tuple)) else [ids]))
	return json.dumps(value, ensure_ascii=False)


def exclude_of(text):
	"""The exclude of the control ring (control.check) of the TEXT of the panel (exclude_text); ValueError if it is none of
	them."""
	text = text.strip()
	if not text or text.lower() == ring_control.EFFIS:
		return text.lower() or None
	if re.fullmatch(r'\d+(\s*[,;\s]\s*\d+)*', text):
		return {'effis_id': [int(i) for i in re.findall(r'\d+', text)]}
	try:
		value = json.loads(text)
	except ValueError:
		value = None
	if not isinstance(value, dict):
		raise ValueError('Leave out of the ring: write effis (all the other fires of EFFIS in the ring), the IDs of burnt '
		                 'areas of EFFIS with commas (203085, 50364) or a region in JSON')
	return value


def breaks_text(values):
	"""The breaks of some parameters (a list of numbers, or their text) as the panel writes them: '1500, 2000'."""
	if isinstance(values, (list, tuple)):
		return ', '.join(number(b) for b in values)
	return str(values)


def service_defaults(analysis):
	"""The default of each argument of the function ANALYSIS of monitoreo.services."""
	params = inspect.signature(getattr(services, analysis)).parameters
	return {n: p.default for n, p in params.items() if p.default is not p.empty}


def same_variable(v, data):
	"""Whether V (an item of a list of variables of the panel, from services.list_variables) is the variable of DATA
	({'variable', 'sensor', 'collection'}, the last two optional), their names in any case and without spaces
	(catalog.name_key), as catalog.find, parameters.check, the services and the Earth Engine app take them."""
	key = catalog.name_key
	return bool(v) and bool(v.get('variable')) and key(v['variable']) == key(data.get('variable')) and \
		(data.get('sensor') is None or key(v['sensor']) == key(data['sensor'])) and \
		data.get('collection') in (None, v.get('collection'))


def canonical(value, names):
	"""The name of NAMES that VALUE is, in any case and without spaces (catalog.name_key, as services.burn_severity
	takes its sensor); VALUE if it is none of them."""
	return next((n for n in names if value is not None and catalog.name_key(n) == catalog.name_key(value)), value)


def cover_key(value):
	"""The key of the land cover map VALUE (its key or its name in any case, as landcover.find), or VALUE if it is
	none."""
	try:
		return landcover.find(value)['key']
	except ValueError:
		return value


def variable_row(data):
	"""The entry of the list Variable of the panel (services.list_variables) of the variable of DATA ({'variable',
	'sensor', 'collection', 'ref'}, the last three optional; names as same_variable): that of its ref if given, else
	that of catalog.find (the default collection, e.g. MOD09A1 for the NDWI of MODIS, as the other tools), else the
	first one; None if there is none (RBR and RdNBR, which compare two periods, are only in the burn severity)."""
	rows = [v for v in services.list_variables(lang='en') if not v.get('two_periods') and same_variable(v, data)]
	ref = data.get('ref')
	if ref is None and rows:
		try:
			ref = catalog.find(rows[0]['variable'], rows[0]['sensor'], data.get('collection') or None)['ref']
		except (KeyError, ValueError, TypeError):
			ref = None
	return next((v for v in rows if ref is not None and v.get('ref') == catalog.ref_of(ref)), rows[0] if rows else None)


def feature_collection(geojson):
	"""The GeoJSON GEOJSON (a dictionary or its text: a geometry, a Feature or a FeatureCollection) as a
	FeatureCollection, or None if it is none of them."""
	try:
		g = json.loads(geojson) if isinstance(geojson, str) else geojson
	except ValueError:
		return None
	if not isinstance(g, dict):
		return None
	if g.get('type') == 'FeatureCollection' and isinstance(g.get('features'), list):
		return g
	if g.get('type') == 'Feature':
		return {'type': 'FeatureCollection', 'features': [g]}
	if 'coordinates' in g or g.get('type') == 'GeometryCollection':
		return {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'properties': {}, 'geometry': g}]}
	return None


def line_of(line):
	"""The line LINE of some parameters of transect ([[lon, lat], ...], a GeoJSON LineString, a Feature of one or
	{'geojson': ...}) as [[lon, lat], ...], or None if it is not a line of two points or more."""
	if isinstance(line, dict):
		line = line.get('geojson', line)
		if isinstance(line, str):
			try:
				line = json.loads(line)
			except ValueError:
				return None
		if isinstance(line, dict) and line.get('type') == 'Feature':
			line = line.get('geometry') or {}
		line = line.get('coordinates') if isinstance(line, dict) and line.get('type') == 'LineString' else None
	try:
		points = [[float(x), float(y)] for x, y in line]
	except (TypeError, ValueError):
		return None
	return points if len(points) >= 2 else None


def _point(v):
	"""V as [lon, lat], or None."""
	try:
		lon, lat = (float(x) for x in v)
	except (TypeError, ValueError):
		return None
	return [lon, lat]


def _one(v):
	"""V, or the only item of the list V; None for a list of several."""
	if isinstance(v, (list, tuple)):
		return v[0] if len(v) == 1 else None
	return v


def feature_name(feature, field):
	"""The name of FEATURE of a layer: the value of its field FIELD or, without a field or a value in it, its number."""
	name = feature[field] if field else None
	return str(feature.id()) if name is None or str(name) in ('', 'NULL') else str(name)  # NULL: that of QGIS


def boxes_layer(boxes):
	"""The BOXES of a region ({name: [west, south, east, north]}) as a GeoJSON FeatureCollection of their polygons."""
	return {'type': 'FeatureCollection', 'features': [
		{'type': 'Feature', 'properties': {'name': name}, 'geometry': {'type': 'Polygon', 'coordinates': [
			[[w, s], [e, s], [e, n], [w, n], [w, s]]]}} for name, (w, s, e, n) in boxes.items()]}


def region_kind(region):
	"""The kind of region of the panel (see REGIONS) and its value for the region REGION of some parameters: ('layer',
	(its FeatureCollection, the field of its names); also a box with a name, or several (boxes)), ('extent', bbox), ('wdpa', ID or a list of several), ('admin', (level, code, or a list of several)),
	('country', ISO3), ('sea', MRGID), ('ecoregion', 'island' or 'sea_point', [lon, lat]) or ('biome', {'at': [lon,
	lat], 'within': bbox or None});
	(None, the reason) if the panel has no region like it (see areas.region)."""
	kinds = ('the panel takes a layer (geojson, boxes), a vector file (file), the map extent (bbox), protected areas (wdpa_id), administrative '
	         'units (admin1, admin2, admin3), a country, a sea (sea), the ecoregion, biome, island or sea at the '
	         'center of the map (ecoregion_at, biome_at, island_at, sea_at), a burnt area of EFFIS (effis_id) or an '
	         'activation of Copernicus EMS (ems)')
	keys = [k for k in areas.REGION_KEYS if region.get(k) is not None] if isinstance(region, dict) else []
	if len(keys) != 1:
		return None, f'not a region: {kinds}'
	k, v = keys[0], region[keys[0]]
	within = region.get('within')
	if within is not None and not (k == 'biome_at' and isinstance(within, dict) and set(within) == {'bbox'}):
		return None, 'the panel takes within only for the biome at the center of the map (within the map extent)'
	if k in ('effis_id', 'ems'):  # official perimeters (monitoreo.perimeters), checked without the network
		try:
			perimeters.check(k, region)
		except ValueError as e:
			return None, str(e)
		if k == 'effis_id':
			ids = [int(x) for x in (v if isinstance(v, (list, tuple)) else [v])]
			return 'effis', ids[0] if len(ids) == 1 else ids
		return 'ems', {'code': perimeters.ems_code(v), 'aoi': region.get('aoi'),
		               'product': {'DEL': 'delineation', 'GRA': 'grading'}.get(perimeters.product(region.get('product'))),
		               'monitoring': region.get('monitoring')}
	if k == 'file':  # a vector file: the layer of the project that reads it, or the file added as a layer
		path = v[0] if isinstance(v, (list, tuple)) and len(v) == 1 else v
		return ('file', (str(path), region.get('name_field'), region.get('layer'))) \
			if isinstance(path, str) and path.strip() else \
			(None, 'file is the path of a vector file')
	if k == 'geojson':
		fc = feature_collection(v)
		return ('layer', (fc, region.get('name_field'))) if fc else (None, 'its geojson is not GeoJSON')
	if k == 'boxes' or (k == 'bbox' and region.get('name') not in (None, '', EXTENT_NAME)):  # with their names: a layer
		try:
			return 'layer', (boxes_layer(areas.named_boxes(v if k == 'boxes' else {region['name']: v})), None)
		except ValueError as e:
			return None, str(e)
	if k == 'bbox':
		box = [float(x) for x in v] if isinstance(v, (list, tuple)) and len(v) == 4 else None
		return ('extent', box) if box else (None, 'bbox is [west, south, east, north]')
	if k == 'wdpa_id':
		if isinstance(v, (list, tuple)) and not v:
			return None, 'the list of protected areas is empty'
		try:
			ids = list(dict.fromkeys(int(x) for x in (v if isinstance(v, (list, tuple)) else [v])))
		except (TypeError, ValueError):
			return None, 'wdpa_id is the WDPA ID (a number) of a protected area, or a list of them'
		return 'wdpa', ids[0] if len(ids) == 1 else ids
	if k in ('admin1', 'admin2', 'admin3'):  # one unit or several
		if isinstance(v, (list, tuple)) and not v:
			return None, 'the list of administrative units is empty'
		try:  # of a municipality of Spain, its code of the INE, checked in the index of the package
			codes = areas.municipality_codes(v) if k == 'admin3' else \
				[int(x) for x in (v if isinstance(v, (list, tuple)) else [v])]
		except (TypeError, ValueError) as e:
			return None, str(e)
		codes = list(dict.fromkeys(codes))
		return 'admin', (int(k[-1]), codes[0] if len(codes) == 1 else codes)
	if k == 'country':
		one = _one(v)
		return ('country', str(one).strip().upper()) if one is not None else (None, 'the panel takes one country')
	if k == 'sea':  # an ocean or sea: its MRGID or its name, checked in the index of the package
		one = _one(v)
		if one is None:
			return None, 'the panel takes one sea'
		try:
			return 'sea', seas.codes(one)[0]
		except ValueError as e:
			return None, str(e)
	if k in ('ecoregion_at', 'island_at', 'biome_at', 'sea_at'):
		at = _point(v)
		if at is None:
			return None, f'{k} is a point, [lon, lat]'
		if k == 'biome_at':
			return 'biome', {'at': at, 'within': within['bbox'] if within else None}
		return {'sea_at': 'sea_point'}.get(k, k[:-3]), at
	return None, f'the panel has no region {k}: {kinds}'


def quality_fields(quality, burn=False):
	"""The pixel filters QUALITY of some parameters as the panel takes them ({filter: True, False or 'auto',
	'cloud_score': whether Cloud Score+ is checked}; those not given, as sensors.QUALITY, and the water 'auto' (off for the
	variables that measure it: sensors.defaults); harmonize None when not given,
	as it is on by default) and the reports of those it cannot take (its Cloud Score+ is 0.6, and it has no filter of
	whole scenes)."""
	q, reports = dict(sensors.QUALITY, water='auto'), []
	if quality is not None and not isinstance(quality, dict):
		reports.append(missing('quality', quality, 'the pixel filters are a dictionary, e.g. {"snow": false}'))
		quality = {}
	for k, v in (quality or {}).items():
		if k in sensors.FILTERS and v in (True, False, 'auto'):
			q[k] = v
		elif k == 'water' and str(v).lower() in sensors.WATER_MODES + sensors.OFF:  # its three states
			mode = sensors.water_mode({k: v})
			q[k] = mode != 'off'
			if mode != 'off':
				q['water_mode'] = mode
		elif k == 'cloud_score' and v in (None, sensors.QUALITY['cloud_score']):
			q[k] = v
		elif k == 'cloud_score':
			q[k] = v
			reports.append(missing('quality.cloud_score', v, f"the panel uses Cloud Score+ "
			                       f"{sensors.QUALITY['cloud_score']:g} (checked) or the SCL of Sentinel-2 (unchecked)"))
		elif k == 'scene_clouds' and v is None:
			continue
		elif k == 'landsat7' and isinstance(v, str) and v.strip().lower() in sensors.LANDSAT7_MODES:
			mode = sensors.landsat7_mode({k: v})  # only in the gap, only in the steps with few images, or all after 2003
			q[k] = True if mode == 'all' else mode
		elif k in ('topographic', 'harmonize', 'landsat7') and (v in (True, False, None) or (
				isinstance(v, str) and v.strip().lower() in ('true', 'yes', 'on', '1', 'false', 'no', 'off', '0', ''))):
			q[k] = sensors._yes({k: v}, k)  # also as text, 'no' or 'off', as variable.specs reads them
		elif k == 'view_zenith':  # degrees, or false: off (the daily surface reflectance of MODIS)
			try:
				x = sensors.view_zenith({k: v})
			except ValueError as e:
				reports.append(missing('quality.view_zenith', v, str(e)))
				continue
			if x is not None:
				q[k] = False if x == 'off' else x
		elif k == 'snow_ndsi':
			try:
				x = sensors.snow_ndsi({k: v})
			except ValueError as e:
				reports.append(missing('quality.snow_ndsi', v, str(e)))
				continue
			if x is not None:
				q[k] = x
			if x not in (None, sensors.SNOW_NDSI_DEFAULT):
				reports.append(missing('quality.snow_ndsi', v, f"the panel removes the snow with an NDSI of "
				                       f"{sensors.SNOW_NDSI_DEFAULT:g} or more (checked) or none (unchecked)"))
		else:
			reports.append(missing(f'quality.{k}', v, 'the panel has no such pixel filter (clouds, water, snow and '
			                       'aerosols: true, false or "auto"; cloud_score; topographic, harmonize, landsat7: true '
			                       f'or false, landsat7 also "gap" or "fill"; snow_ndsi: {sensors.SNOW_NDSI_DEFAULT:g} or null; '
			                       'view_zenith: degrees or false)'))
	return dict({f: q[f] for f in sensors.FILTERS}, water_mode=q.get('water_mode', True),
	            cloud_score=q['cloud_score'] is not None,
	            topographic=bool(q.get('topographic')), snow_ndsi=bool(q.get('snow_ndsi')),
	            harmonize=None if 'harmonize' not in q else bool(q['harmonize']),  # None: not given (on by default)
	            landsat7=q['landsat7'] if q.get('landsat7') in ('gap', 'fill') else bool(q.get('landsat7')),
	            **({'view_zenith': q['view_zenith']} if 'view_zenith' in q else {})), reports  # not given: the default


def where_fields(where, period=None):
	"""The conditions WHERE of some parameters as the panel takes them: ([(i, condition)] of its two rows of «Only the
	pixels where», the land cover condition of the group Land cover mask or None, the reports of those it cannot take,
	and the period of the first condition that has one). PERIOD ([first day, last day]): that of the analysis, which
	the panel gives to the conditions on variables with dates."""
	if where is None:
		return [], None, [], None
	items = [where] if isinstance(where, dict) else list(where) if isinstance(where, (list, tuple)) else None
	if items is None:
		return [], None, [missing('where', where, 'a list of conditions')], None
	rows, cover, reports, first = [], None, [], None
	for i, c in enumerate(items):
		name = f'where[{i}]'
		if landcover.is_landcover(c):
			if cover is None:
				cover = dict(c)
			else:
				reports.append(missing(name, c, 'the panel has one land cover mask'))
			continue
		if not isinstance(c, dict) or not c.get('variable'):
			reports.append(missing(name, c, 'the panel takes conditions on the variables of the catalog'))
			continue
		if len(rows) == 2:
			reports.append(missing(name, c, 'the panel has two conditions in «Only the pixels where»'))
			continue
		cond = {k: c[k] for k in ('variable', 'sensor', 'collection', 'min', 'max', 'classes', 'exclude')
		        if c.get(k) is not None}
		for k in sorted(set(c) - set(cond) - {'period'}):
			if c[k] is not None:
				reports.append(missing(f'{name}.{k}', c[k], 'the conditions of the panel have no such option'))
		if c.get('period') is not None:
			got = [str(x)[:10] for x in c['period']]
			want = list(period or first or got)
			if got != want:
				reports.append(missing(f'{name}.period', c['period'], f'the panel takes the period of the analysis, '
				                       f'{want[0]} to {want[1]}'))
			first = first or got
		rows.append((i, cond))
	return rows, cover, reports, first


def panel_fields(analysis, params):
	"""How the panel takes the parameters PARAMS of ANALYSIS (those that parameters.check applies): (its analysis in
	the panel, see PANEL; {field (see FIELDS): {'value', 'given', 'name' (of the parameter)}}; the reports of those
	it has no field for, or whose values its fixed lists do not have). Those not given take the default of their
	function of monitoreo.services, as when it computes them (given False: not reported if their field is greyed
	out). Without widgets: MonitorEODock.apply_parameters sets the fields."""
	if analysis not in GROUPS:  # parameters.NOT_IN_PANELS
		raise ValueError(f'the panel does not compute {analysis}: repeat it with monitoreo run (the command line), the '
		                 'Python or R package or the MCP server')
	key = GROUPS[analysis]
	p, defaults = dict(params), service_defaults(analysis)
	fields, reports, used = {}, [], set()
	burn = analysis == 'burn_severity'

	def field(name, value, given=True, param=None):
		fields[name] = {'value': value, 'given': given, 'name': param or name}

	def trend_fdr(alpha):
		"""The false discovery rate of Benjamini-Hochberg of the group Trends, instead of ALPHA."""
		if p.get('fdr') is None:
			field('trend_fdr', None, False, 'fdr')
			return
		try:
			q = services.trends.check_fdr(p['fdr'], alpha)
			if round(q, 4) != q:  # the box of q has 4 decimals: not another rate than that of the parameters
				raise ValueError('the panel takes q with 4 decimals at most')
			field('trend_fdr', q, True, 'fdr')
		except ValueError as e:
			reports.append(missing('fdr', p['fdr'], str(e)))

	def colours(name):
		"""The Colour range NAME from the parameters percentiles, vmin and vmax (those of the service: the defaults
		without them)."""
		keys = [k for k in ('percentiles', 'vmin', 'vmax') if k in defaults]
		used.update(keys)
		field(name, {k: p.get(k) for k in keys}, any(k in p for k in keys), keys[0] if keys else name)

	def take(name, param=None, choices=None, default=_MISSING):
		"""The field NAME from the parameter PARAM (default: NAME) or its default, if CHOICES ([(label, value)]) has
		it."""
		param = param or name
		used.add(param)
		given = param in p
		value = p[param] if given else defaults.get(param) if default is _MISSING else default
		if param == 'metric' and row and row.get('metric') and value == row['metric']:
			pass  # the only metric of the variable (days of SCD, melt of SMOD), in its lists once it is chosen
		elif choices is not None and value not in [v for _, v in choices]:
			if given:
				reports.append(missing(param, value, f"not in its list in the panel: "
				                       f"{', '.join(str(v) for _, v in choices)}"))
			return
		field(name, value, given, param)

	# what is computed, and where
	row = None
	if not burn:
		used.update(DATA)
		data = {k: p[k] for k in DATA if k in p}
		if data.get('variable'):
			row = variable_row(data)
			extra = [k for k in ('image', 'band', 'band_reducer', 'band_scale', 'band_offset', 'unit', 'terrain',
			                     'categorical') if k in data]
			if row is None:
				reports.append(missing('variable', data['variable'], 'not in the list Variable of the panel (RBR and '
				                       'RdNBR: only in the burn severity)'))
			else:
				field('variable', row)
				first = variable_row({k: v for k, v in data.items() if k != 'ref'})
				if data.get('ref') is not None and first and catalog.ref_of(data['ref']) != first.get('ref'):
					reports.append(missing('ref', data['ref'], f"the panel computes the first {data['variable']} of "
					                       f"{first['sensor']} of the catalog (ref {first.get('ref')})"))
			reports += [missing(k, data[k], 'only for the data of Earth Engine by their ID') for k in extra]
		elif data.get('collection') or data.get('image'):
			use = 'collection' if data.get('collection') else 'image'
			band = data.get('band')
			bands = [str(b) for b in band] if isinstance(band, (list, tuple)) else [str(band)] if band else []
			reducer = data.get('band_reducer') or ''
			if reducer not in [v for _, v in REDUCERS]:
				reports.append(missing('band_reducer', reducer, 'the panel combines bands with sum or mean'))
				reducer = ''
			field('variable', {'custom': True, 'use': use, 'asset': data[use], 'bands': bands, 'band_reducer': reducer,
			                   'band_scale': data.get('band_scale'), 'band_offset': data.get('band_offset'),
			                   'unit': data.get('unit')}, True, use)
			reports += [missing(k, data[k], 'not for the data of Earth Engine by their ID in the panel')
			            for k in ('sensor', 'ref', 'terrain', 'categorical', 'image' if use == 'collection' else '')
			            if k in data]
	if analysis == 'transect':
		used.add('line')
		if 'line' in p:
			line = line_of(p['line'])
			if line:
				field('line', line)
			else:
				reports.append(missing('line', p['line'], 'not a line of two points or more'))
	elif 'region' in p:
		used.add('region')
		kind, value = region_kind(p['region'])
		if kind:
			field('region', (kind, value))
		else:
			reports.append(missing('region', p['region'], value))

	# the periods, the season, the pixel filters and the conditions
	used.update(('start', 'end', 'other_start', 'other_end', 'quality', 'where'))
	if burn:
		for name, a, b in (('fire_before', 'start', 'end'), ('fire_after', 'other_start', 'other_end')):
			if a in p or b in p:
				field(name, (p.get(a), p.get(b)), True, a)
		used.add('season')  # the same season of each year in both periods
		field('fire_season', p.get('season'), 'season' in p)
	else:
		if 'start' in p or 'end' in p:
			field('period', (p.get('start'), p.get('end')), True, 'start')
		if analysis in COMPARED:
			other = (p['other_start'], p['other_end']) if p.get('other_start') and p.get('other_end') else None
			field('compare', other, other is not None, 'other_start')
		used.add('season')
		field('season', p.get('season'), 'season' in p)
	if 'quality' in p or burn or (row and not row.get('static')):
		q, bad = quality_fields(p.get('quality'), burn)
		reports += bad
		field('quality', {'filters': q, 'own': burn}, 'quality' in p)
	period = [str(p['start'])[:10], str(p['end'])[:10]] if p.get('start') and p.get('end') else None
	rows, cover, bad, first = where_fields(p.get('where'), period)
	reports += bad
	if first and not period and not burn:  # a fixed layer with conditions on variables with dates: their period
		field('period', tuple(first), True, 'where')
	field('where', {'conditions': rows, 'landcover': cover}, 'where' in p)

	# the options of the analysis
	if analysis in ('time_series', 'compare_series', 'time_series_to_drive', 'trend_table', 'anomalies',
	                'recovery_metrics'):
		used.add('min_coverage')
		m, bad, choices = p.get('min_coverage'), None, [v for _, v in MIN_COVERAGE]
		try:
			least, default = coverage.check_least(m)
			m = None if default else least or 0
		except ValueError as e:
			m, bad = None, str(e)
		if m not in choices:
			m, bad = None, f"the panel has the coverages {', '.join(f'{v:g}' for v in choices if v is not None)}, or the default"
		if bad:  # the default: not another threshold than those of the panel
			reports.append(missing('min_coverage', p.get('min_coverage'), bad))
		field('min_coverage', m, 'min_coverage' in p)
	if analysis in COMMON_PIXELS:
		used.add('common_pixels')
		field('common_pixels', bool(variables.truthy(p.get('common_pixels'))), 'common_pixels' in p)
	if analysis in TIDE:
		used.add('tide')
		field('tide', p.get('tide'), 'tide' in p)
	metrics = METRICS + (SUM_METRICS if has_sum(row) else [])
	if analysis in ('time_series', 'compare_series', 'time_series_to_drive'):
		take('step', choices=STEPS)
		take('ts_metric', 'metric', metrics)
		take('stat', choices=STATS)
		if analysis == 'time_series':
			used.update(('doy', 'other_variable', 'other_sensor', 'other_collection'))
			field('doy', bool(p.get('doy')), 'doy' in p)
			take('doy_interannual', 'interannual', DOY_INTERANNUAL)
			other = dict({'variable': p['other_variable'], 'sensor': p.get('other_sensor')},
			             **({'collection': p['other_collection']} if p.get('other_collection') else {})) \
				if p.get('other_variable') else None
			field('doy_other', other, other is not None, 'other_variable')
			used.add('ring')
			field('ring', p.get('ring'), 'ring' in p)
		else:  # the comparison and the export to Drive take no ring: unchecked, as these parameters say
			field('ring', None, False)
	elif analysis == 'anomalies':  # with the step, metric and statistic of Time series
		take('step', choices=STEPS)
		take('ts_metric', 'metric', metrics)
		take('stat', choices=STATS)
		used.update(('reference', 'threshold', 'min_years'))
		field('anomaly_reference', p.get('reference'), 'reference' in p, 'reference')
		field('anomaly_threshold', p.get('threshold', defaults.get('threshold')), 'threshold' in p, 'threshold')
		if p.get('min_years') not in (None, defaults.get('min_years')):
			reports.append(missing('min_years', p['min_years'], f"the panel takes {defaults.get('min_years')} years of the "
			                       'reference at least'))
	elif analysis == 'recovery_metrics':  # with the metric and statistic of Time series
		take('recovery_step', 'step', RECOVERY_STEPS)
		take('ts_metric', 'metric', metrics)
		take('stat', choices=STATS)
		used.update(('event', 'reference_years', 'equilibrium', 'ring', 'affected', 'control', 'pairs'))
		field('recovery_event', p.get('event'), 'event' in p, 'event')
		field('recovery_years', p.get('reference_years', defaults.get('reference_years')), 'reference_years' in p,
		      'reference_years')
		field('recovery_equilibrium', p.get('equilibrium', defaults.get('equilibrium')), 'equilibrium' in p,
		      'equilibrium')
		take('recovery_direction', 'direction', RECOVERY_DIRECTIONS)
		field('ring', p.get('ring'), 'ring' in p)
		# a control of its own: two features of the layer of the region (affected and control); several pairs, not
		field('recovery_affected', p.get('affected'), 'affected' in p, 'affected')
		field('recovery_control', p.get('control'), 'control' in p, 'control')
		if p.get('pairs') is not None:
			reports.append(missing('pairs', p['pairs'], 'the panel takes one affected feature and its control (Affected '
			                       'and Control), or the ring (Control ring)'))
	elif analysis == 'breaks_map':  # when each pixel changed (LandTrendr)
		take('change_metric', 'metric', metrics)
		take('change_direction', 'direction', CHANGE_DIRECTIONS)
		take('change_sort', 'sort', CHANGE_SORTS)
		for name, param in (('change_min', 'min_magnitude'), ('change_duration', 'max_duration'),
		                    ('change_years', 'change_years'), ('change_segments', 'max_segments'),
		                    ('change_recovery', 'recovery_threshold'), ('change_pval', 'pval_threshold')):
			take(name, param)
	elif analysis == 'image_count':  # the images and the valid observations of each step (in the group Time series)
		take('step', choices=STEPS)
	elif analysis == 'trend_table':
		take('trend_step', 'step', TREND_STEPS)
		take('trend_metric', 'metric', metrics)
		take('trend_test', 'test', TREND_TESTS)
		take('stat', choices=STATS)
		used.update(('deseasonalize', 'zones'))
		field('trend_deseasonalize', bool(p.get('deseasonalize')), 'deseasonalize' in p, 'deseasonalize')
		zones = p.get('zones')
		if zones is None or (isinstance(zones, dict) and (zones.get('variable') or zones.get('landcover'))):
			field('trend_zones', zones, 'zones' in p, 'zones')
		else:
			reports.append(missing('zones', zones, 'the panel takes the bands of a fixed layer or the classes of a categorical '
			                       'layer or land cover map (Gradients → Bands of)'))
	elif analysis in ('trend_map', 'download_trend'):
		take('trend_step', 'step', TREND_STEPS)
		take('trend_part', 'part')
		take('trend_metric', 'metric', metrics)
		take('trend_test', 'test', TREND_TESTS)
		used.add('deseasonalize')
		field('trend_deseasonalize', bool(p.get('deseasonalize')), 'deseasonalize' in p, 'deseasonalize')
		used.add('min_years')
		field('trend_min_years', p.get('min_years'), 'min_years' in p, 'min_years')
		used.update(('alpha', 'fdr'))
		if p.get('alpha') not in (None, ALPHA):
			reports.append(missing('alpha', p['alpha'], f'the panel shows only the pixels with p < {ALPHA:g} '
			                       '(Significant pixels only) or every pixel'))
		else:
			field('trend_alpha', p.get('alpha') == ALPHA, 'alpha' in p, 'alpha')
		trend_fdr(p.get('alpha'))
		colours('trend_colours')
	elif key in ('map', 'export_map', 'zones', 'transect'):
		take('map_metric', 'metric', metrics)
		take('temporal', choices=TEMPORAL)
		take('interannual', choices=METRICS)
		if key == 'map':
			field('map_kind', 'rgb' if analysis in ('rgb_map', 'download_rgb') else 'index', False, 'analysis')
			colours('map_colours')
			if analysis in ('compare_map', 'download_comparison'):  # the difference in standardized anomalies
				used.update(('z', 'fdr', 'detrend'))
				field('map_z', bool(p.get('z')), 'z' in p, 'z')
				if p.get('detrend') and not p.get('z'):  # against the line of the reference years: only in z
					reports.append(missing('detrend', p['detrend'], 'detrend is for the comparison in standardized '
					                       'anomalies (z true)'))
					field('map_detrend', False, False, 'detrend')
				else:
					field('map_detrend', bool(p.get('detrend')), 'detrend' in p, 'detrend')
				if p.get('fdr') is not None:  # only its significant pixels (Benjamini-Hochberg)
					try:
						q = services._z_fdr(p['fdr'], p.get('z'))
						if round(q, 4) != q:  # the box of q has 4 decimals
							raise ValueError('the panel takes q with 4 decimals at most')
						field('map_fdr', q, True, 'fdr')
					except ValueError as e:
						reports.append(missing('fdr', p['fdr'], str(e)))
				else:
					field('map_fdr', None, False, 'fdr')
			else:  # the map of a period: unchecked, as these parameters say
				field('map_z', False, False, 'z')
				field('map_detrend', False, False, 'detrend')
				field('map_fdr', None, False, 'fdr')
		if analysis == 'map_figure':
			reports.append(missing('analysis', analysis, 'the panel adds the map as a layer (Add the layer to the map), '
			                       'and Figure (print layout)… makes its figure in QGIS'))
		if analysis == 'export_image':
			used.add('resolution')
			field('resolution', p.get('resolution'), 'resolution' in p)
		if analysis == 'region_stats':
			used.update(('zones', 'stats'))
			zones = p.get('zones')
			if isinstance(zones, dict) and (zones.get('variable') or zones.get('landcover')):
				field('zones', zones)
			elif zones is None:  # the statistics of the whole region
				field('zones', None, 'zones' in p)
			else:
				reports.append(missing('zones', zones, 'the panel computes the statistics of the region, or of each band '
				                       'of a fixed layer or class of a categorical layer or land cover map (Gradients → Bands of)'))
			if 'stats' in p:
				field('stats', list(p['stats']) if isinstance(p['stats'], (list, tuple)) else [p['stats']])
	elif analysis == 'area_by_class':
		used.update(('landcover', 'year', 'other_year', 'breaks', 'trend'))
		if p.get('landcover'):
			field('area_kind', 'landcover')
			field('area_map', {k: p.get(k) for k in ('landcover', 'year', 'other_year')}, True, 'landcover')
		elif p.get('breaks') is not None:
			field('area_kind', 'breaks')
			field('area_breaks', breaks_text(p['breaks']), True, 'breaks')
			take('area_step', 'step', AREA_STEPS)
			take('map_metric', 'metric', metrics, 'median' if p.get('metric') is None else _MISSING)
			if p.get('step') is None:  # through time, the metric of each step: no temporal aggregation
				take('temporal', choices=TEMPORAL)
				take('interannual', choices=METRICS)
		elif p.get('trend'):
			field('area_kind', 'trend')
			take('trend_step', 'step', TREND_STEPS)
			take('trend_part', 'part')
			take('trend_metric', 'metric', metrics, 'mean' if p.get('metric') is None else _MISSING)
			take('trend_test', 'test', TREND_TESTS)
			used.update(('min_years', 'alpha', 'fdr'))
			field('trend_min_years', p.get('min_years'), 'min_years' in p, 'min_years')
			other = None if p.get('alpha') in (None, ALPHA) else p['alpha']  # 0.05: the one of its classes, without fdr
			if other is not None:
				reports.append(missing('alpha', other, f'the panel takes the trends as significant with p < {ALPHA:g}'))
			trend_fdr(other)
		else:
			field('area_kind', 'classes')
	elif analysis == 'timelapse':
		take('anim_step', 'step', ANIMATION_STEPS)
		take('anim_metric', 'metric', metrics)
		used.add('fps')
		field('anim_fps', p.get('fps', defaults.get('fps')), 'fps' in p, 'fps')
		colours('anim_colours')
		used.add('same_colours')
		field('anim_same', p.get('same_colours') is not False, 'same_colours' in p, 'same_colours')
	elif burn:  # the index and the sensor in any case, as services.burn_severity takes them
		if p.get('index') is not None:
			p['index'] = {i.lower(): i for i in services.BURN_INDICES}.get(str(p['index']).lower(), p['index'])
		take('fire_index', 'index', FIRE_INDICES)
		take('fire_metric', 'metric', FIRE_METRICS)
		used.update(('sensor', 'collection', 'perimeter', 'burned_min', 'min_ha', 'seed', 'largest', 'offset_region'))
		sensor = p.get('sensor', defaults.get('sensor'))
		modis = sensor is not None and catalog.name_key(sensor) == 'modis'
		# MODIS: Terra without a collection, as services.burn_severity (its collection only switches to Aqua)
		value = (p.get('collection') or FIRE_MODIS[0][1]) if modis else canonical(sensor, [v for _, v in FIRE_SENSORS])
		index = fields['fire_index']['value'] if 'fire_index' in fields else None
		if modis and 'Modis' not in services.BURN_SENSORS.get(index, ('Modis',)):
			reports.append(missing('sensor', p['sensor'], f'MODIS only with the index RdNBR, not {index}'))
		elif value in [v for _, v in FIRE_SENSORS + FIRE_MODIS]:
			field('fire_sensor', value, True, 'sensor')
			if not modis and p.get('collection'):
				reports.append(missing('collection', p['collection'], f'{value} takes no collection in the panel'))
		else:
			reports.append(missing('sensor', p.get('collection') if modis else p.get('sensor'),
			                       'the panel has Sentinel-2, Landsat and MODIS Terra or Aqua (MOD09GA, MYD09GA)'))
		keep = 'largest' if p.get('largest') else 'seed' if p.get('seed') else 'all'
		if p.get('largest') and p.get('seed'):  # as the services: one or the other
			reports.append(missing('seed', p['seed'], 'seed or largest, not both: the panel keeps the largest patch'))
		field('fire_perimeter', {'on': bool(p.get('perimeter')), 'burned_min': p.get('burned_min'),
		                         'min_ha': p.get('min_ha'), 'keep': keep,
		                         **({'seed': p['seed']} if p.get('seed') else {})}, 'perimeter' in p, 'perimeter')
		if p.get('offset_region'):  # a region of the parameters: the panel takes a layer of polygons of the project
			reports.append(missing('offset_region', p['offset_region'], 'choose its polygons, a layer of the project, in '
			                       'Offset region'))

	# what the panel has no option for: fine at its default
	for name, value in p.items():
		default = defaults.get(name, _MISSING)
		if name in used or value == default:
			continue
		reports.append(missing(name, value, f'the panel always uses the pixels of the data, up to {MAP_PIXELS:,} '
		                       'pixels (a bigger region is not computed: Export to Google Drive)' if name == 'max_pixels'
		                       else 'the panel has no option for it' +
		                       ('' if default in (_MISSING, None) else f' (it uses {json.dumps(default)})')))
	return key, fields, reports


class InfoButton(QToolButton):
	"""Small button ⓘ beside an option: a click shows its help (TEXT, or TEXT() if it is a function) in a balloon
	that stays until the next click; its links open in the browser."""

	def __init__(self, text):
		super().__init__()
		self.help_text = text
		icon = QgsApplication.getThemeIcon('/mActionPropertiesWidget.svg')  # a blue ⓘ in QGIS 3 and 4
		if icon.isNull():
			self.setText('ⓘ')
		else:
			self.setIcon(icon)
		self.setAutoRaise(True)
		self.setToolTip(tr('Help'))
		self.clicked.connect(self.show_help)

	def help(self):
		return self.help_text() if callable(self.help_text) else self.help_text

	def show_help(self):
		QWhatsThis.showText(self.mapToGlobal(QPoint(0, self.height())), self.help(), self)

	def event(self, e):
		if e.type() == QEvent.Type.WhatsThisClicked:  # a link of the balloon
			QDesktopServices.openUrl(QUrl(e.href()))
			QWhatsThis.hideText()
			return True
		return super().event(e)


def plugin_released():
	"""The date of the release of the plugin: __released__ of the package monitoreo it carries (ext/, released with
	it, whatever package Python finds first), or of the package in use when it carries none (from the code); None for a
	package older than the date."""
	path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ext', 'monitoreo', '__init__.py')
	try:
		with open(path, encoding='utf-8') as f:
			found = re.search(r"^__released__\s*=\s*['\"]([^'\"]+)", f.read(), re.M)
		if found:
			return found.group(1)
	except OSError:
		pass
	import monitoreo
	return getattr(monitoreo, '__released__', None)


def plugin_version():
	"""The version of the plugin, from its metadata.txt."""
	import configparser
	meta = configparser.ConfigParser()
	meta.read(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'metadata.txt'), encoding='utf-8')
	return meta.get('general', 'version', fallback='?')


def takes(service, name):
	"""Whether the function SERVICE of monitoreo.services has the argument NAME."""
	return name in inspect.signature(service).parameters


def given_colours(given, lo, hi):
	"""The ends of a colour ramp: those of GIVEN ((vmin, vmax), or None) that are not None, otherwise LO and HI (those
	of the map)."""
	vmin, vmax = given or (None, None)
	return (lo if vmin is None else vmin), (hi if vmax is None else vmax)


def stretch_note(res):
	"""How the colour ramp of the map RES was stretched, in words (its stretch: see monitoreo.maps.stretch_of), with
	the range: e.g. «colours from 0.12 to 0.85: stretched between the percentiles 1 and 99 of ...»; '' without a
	range."""
	lo, hi = res.get('min'), res.get('max')
	if lo is None or hi is None:
		return ''
	text = (res.get('stretch') or {}).get('text') if isinstance(res.get('stretch'), dict) else None
	return f'colours from {lo:.4g} to {hi:.4g}' + (f' ({text})' if text else '')


def no_data_note(res):
	"""The sentence of the share of the region without data in the map RES (its no_data), or ''."""
	said = res.get('no_data')
	return (said.get('text') or '') if isinstance(said, dict) else ''


class ColourRange(QWidget):
	"""Colour range of the maps of a group of the panel: the percentiles (low and high, by default maps.STRETCH, 1 and
	99) of the values of each map between which its colour ramp is stretched, and an optional minimum and maximum
	(either of them: the other end from its percentile)."""

	def __init__(self):
		super().__init__()
		row = QHBoxLayout(self)
		row.setContentsMargins(0, 0, 0, 0)
		self.low, self.high = QDoubleSpinBox(), QDoubleSpinBox()
		for box, value, tip in ((self.low, maps.STRETCH[0], 'Low percentile of the values of the map (the first '
		                         'colour of the ramp)'),
		                        (self.high, maps.STRETCH[1], 'High percentile of the values of the map (the last '
		                         'colour of the ramp)')):
			box.setRange(0, 100)
			box.setDecimals(2)  # e.g. 2.5 and 97.5
			box.setPrefix('p')
			box.setValue(value)
			box.setToolTip(tip)
		self.vmin, self.vmax = QLineEdit(), QLineEdit()
		self.vmin.setPlaceholderText(tr('min'))
		self.vmax.setPlaceholderText(tr('max'))
		self.vmin.setToolTip(tr('Minimum of the colour ramp (optional: empty, from the low percentile)'))
		self.vmax.setToolTip(tr('Maximum of the colour ramp (optional: empty, from the high percentile)'))
		for w in (self.low, self.high, self.vmin, self.vmax):
			row.addWidget(w, 1)
		# whether the user chose the percentiles (also 1 and 99): else the true colour takes its own (RGB_STRETCH)
		self.chosen = False
		for box in (self.low, self.high):
			box.valueChanged.connect(lambda _value: setattr(self, 'chosen', True))

	def percentiles(self):
		"""The two percentiles chosen (lo, hi), checked (maps.check_percentiles: ValueError if not lo < hi)."""
		try:
			return maps.check_percentiles([self.low.value(), self.high.value()])
		except ValueError as e:
			raise ValueError(f'Colour range: {e}') from None

	def given(self):
		"""The minimum and the maximum written (None where empty); ValueError if not numbers, or if min >= max."""
		out = []
		for edit, name in ((self.vmin, 'minimum'), (self.vmax, 'maximum')):
			text = edit.text().strip().replace(',', '.')
			try:
				out.append(float(text) if text else None)
			except ValueError:
				raise ValueError(f'Colour range: the {name} must be a number, not {edit.text()!r}') from None
		if None not in out and out[0] >= out[1]:
			raise ValueError(f'Colour range: the minimum ({out[0]:g}) must be lower than the maximum ({out[1]:g})')
		return tuple(out)

	def args(self, service=None):
		"""The arguments of the colour range for the function SERVICE of monitoreo.services (only those it has, all
		without it): percentiles (if not the default ones of SERVICE: maps.STRETCH, or maps.RGB_STRETCH for the true
		colour, which takes 1 and 99 too when the user chose them), vmin and vmax (if given)."""
		pct, (vmin, vmax) = self.percentiles(), self.given()
		rgb = service is not None and service in (services.rgb_map, services.download_rgb)
		chosen = getattr(self, 'chosen', False)
		out = {}
		if (chosen if rgb else tuple(pct) != tuple(maps.STRETCH)):  # the true colour: its own unless chosen
			out['percentiles'] = list(pct)
		if vmin is not None:
			out['vmin'] = vmin
		if vmax is not None:
			out['vmax'] = vmax
		return {k: v for k, v in out.items() if service is None or takes(service, k)}

	def put(self, value):
		"""Set the fields from VALUE ({'percentiles', 'vmin', 'vmax'}, as the parameters of a map; the defaults
		without them)."""
		lo, hi = maps.check_percentiles(value.get('percentiles'))
		self.low.setValue(lo)
		self.high.setValue(hi)
		self.chosen = value.get('percentiles') is not None
		self.vmin.setText(number(value.get('vmin')))
		self.vmax.setText(number(value.get('vmax')))

	def summary(self):
		"""What is chosen, for the title of its folded group: the minimum and maximum written and the percentiles if
		not the default ones; empty with the defaults."""
		parts = [f'{name} {edit.text().strip()}' for edit, name in ((self.vmin, 'min'), (self.vmax, 'max'))
		         if edit.text().strip()]
		if (self.low.value(), self.high.value()) != tuple(maps.STRETCH):
			parts.insert(0, f'p{self.low.value():g}–p{self.high.value():g}')
		return ', '.join(parts)


def sync_folds(widget):
	"""Show the folded groups (QgsCollapsibleGroupBox) visible in WIDGET as they are: one folded or unfolded while
	hidden (in a folded group or another tab, e.g. by applying parameters, or the land cover mask checked) only
	records it, and would look as before when shown."""
	for box in widget.findChildren(QgsCollapsibleGroupBox):
		folded = box.maximumHeight() < 16777215  # how QgsCollapsibleGroupBox folds: its height
		if box.isVisible() and folded != box.isCollapsed():
			scroll = box.scrollOnExpand()
			box.setScrollOnExpand(False)
			collapsed = box.isCollapsed()
			box.setCollapsed(not collapsed)
			box.setCollapsed(collapsed)
			box.setScrollOnExpand(scroll)


class Section(QgsCollapsibleGroupBox):
	"""A group of the panel folded under its title, as the sections of the Earth Engine app (section of
	gee/monitoreo_app.js): only the groups the user opens show their options, and a folded group shows on its title
	what is chosen in it (SUMMARY, a function that gives that text; refresh). Its widgets go in CONTENT (with a layout
	of their own), built even when folded: folding only hides CONTENT, so that what the panel shows or hides in it
	keeps its own state (see MonitorEODock.shown). OPEN: unfolded at first. Its state is not kept between sessions,
	as in the app."""

	def __init__(self, title, open=False, summary=None):
		title = tr(title)  # in the language of the interface (i18n)
		super().__init__(title)
		self.base, self.summary = title, summary
		self.setSaveCollapsedState(False)
		self.setSaveCheckedState(False)
		lay = QVBoxLayout(self)
		lay.setContentsMargins(4, 4, 4, 4)
		self.content = QWidget()
		self.content.setProperty('fold', True)  # hidden by folding, not by the panel (MonitorEODock.shown)
		lay.addWidget(self.content)
		self.setScrollOnExpand(False)
		self.setCollapsed(not open)
		self.collapsedStateChanged.connect(self.refresh)
		self.collapsedStateChanged.connect(lambda collapsed: collapsed or sync_folds(self.content))
		self.refresh()

	def refresh(self, collapsed=None):
		"""The title, with the summary while folded (COLLAPSED: as collapsedStateChanged says, else isCollapsed)."""
		text = ''
		if self.summary is not None and (self.isCollapsed() if collapsed is None else collapsed):
			try:
				text = self.summary() or ''
			except Exception:  # a field not built yet, or not valid: the title alone
				text = ''
		self.setTitle(self.base + (f' · {text}' if text else ''))


class AddedList(QWidget):
	"""The areas or units added to the region, one in each line, with Remove (the one selected: REMOVE is called with its
	number) and Clear (all: CLEAR); hidden without any."""
	ROWS = 5  # the lines in sight at most, then it scrolls

	def __init__(self, remove, clear):
		super().__init__()
		row = QHBoxLayout(self)
		row.setContentsMargins(0, 0, 0, 0)
		self.list = QListWidget()
		self.list.setToolTip(tr('The region: those added, all computed at once'))
		self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)  # a long text ends in …
		row.addWidget(self.list, 1)
		buttons = QVBoxLayout()
		self.remove = QPushButton(tr('Remove'))
		self.remove.setToolTip(tr('Take the one selected out of the region'))
		self.remove.clicked.connect(lambda: self.list.currentRow() >= 0 and remove(self.list.currentRow()))
		buttons.addWidget(self.remove)
		b = QPushButton(tr('Clear'))
		b.setToolTip(tr('Take all of them out: the region is again the one chosen in the list above'))
		b.clicked.connect(lambda: clear())
		buttons.addWidget(b)
		buttons.addStretch()
		row.addLayout(buttons)
		self.list.currentRowChanged.connect(lambda i: self.remove.setEnabled(i >= 0))
		self.put([])

	def put(self, texts, tips=None):
		"""Show TEXTS, those added, each with its tooltip of TIPS (default: itself)."""
		self.list.clear()
		for i, text in enumerate(texts):
			self.list.addItem(text)
			self.list.item(i).setToolTip(tips[i] if tips else text)
		self.list.setCurrentRow(-1)
		self.remove.setEnabled(False)
		if texts:
			line = max(self.list.sizeHintForRow(0), self.list.fontMetrics().height())
			self.list.setFixedHeight(max(2, min(len(texts), self.ROWS)) * line + 2 * self.list.frameWidth() + 4)
		self.setVisible(bool(texts))

	def texts(self):
		return [self.list.item(i).text() for i in range(self.list.count())]


def info(field, text):
	"""FIELD (a widget, or a row of them) with an InfoButton with TEXT at its right, for a row of a QFormLayout."""
	if isinstance(field, QHBoxLayout):
		row = field
	else:
		row = QHBoxLayout()
		row.addWidget(field, 1)
	row.addWidget(InfoButton(text))
	return row


def short_check(text, full):
	"""A check box with the label TEXT and, in its tooltip, the FULL text (both translated already): a label as long as
	the full one would make the panel wider than the side of the window of QGIS."""
	box = QCheckBox(text)
	box.setToolTip(full)
	box.setProperty('full', full)  # where the panel changes its tooltip (why it is greyed out), to put it back
	return box


def variable_name(v):
	"""The variable of the entry V of services.list_variables in the lists of the panel, with its other names: «LSWI
	(= NDMI, NDII)»."""
	return v['variable'] + (f" (= {', '.join(v['other_names'])})" if v.get('other_names') else '')


FAR = 6  # the closeness of an item without the text sought


def closeness(text, item):
	"""How close TEXT, written in a search, is to ITEM of a list («LSWI (= NDMI, NDII) · Landsat · 30 m · LANDSAT»): 0, the
	item itself; 1, its variable or another name of it (ET is the ET, not the CANOPY_HEIGHT); 2, its beginning; 3, a part of
	it; 4, all its words («NDMI Landsat»); 5, another name of its variable in full (catalog.closest); FAR if none."""
	low, sought = item.lower(), text.strip().lower()
	name = low.split(' · ')[0]
	if sought == low:
		return 0
	if sought in re.split(r' \(= |, |\)', name):
		return 1
	if low.startswith(sought):
		return 2
	if sought in low:
		return 3
	if all(w in low for w in sought.split()):
		return 4
	same = catalog._named(text)
	return 5 if same and name.split(' (')[0] == same.lower() else FAR


def searchable(box, elsewhere=None):
	"""The QComboBox BOX with a search: what is written in it opens the list of the items with that text anywhere (their
	other names too: NDMI finds the LSWI), and Enter takes the closest one (see closeness), unless ELSEWHERE(text, its
	closeness) chooses a closer one. Anything else written is not a value: the item chosen comes back when the box loses
	the focus."""
	box.setEditable(True)
	box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
	search = box.completer()
	search.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
	search.setFilterMode(Qt.MatchFlag.MatchContains)
	search.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
	edit = box.lineEdit()

	def back():
		if edit.text() != box.itemText(box.currentIndex()):
			edit.setText(box.itemText(box.currentIndex()))
		edit.setCursorPosition(0)  # the variable, not the end of its collection

	def enter():
		text = edit.text().strip()
		if text and text != box.itemText(box.currentIndex()):
			found = [closeness(text, box.itemText(i)) for i in range(box.count())]
			best = min(found, default=FAR)
			if not (elsewhere and elsewhere(text, best)) and best < FAR:
				box.setCurrentIndex(found.index(best))
		back()
	edit.returnPressed.connect(enter)
	edit.editingFinished.connect(back)
	box.currentIndexChanged.connect(lambda i: edit.setCursorPosition(0))


class WideList(QObject):
	"""The list of a QComboBox as wide as its longest item when it opens, whatever the width of the box (see narrow)."""

	def eventFilter(self, box, event):
		if event.type() in (QEvent.Type.MouseButtonPress, QEvent.Type.KeyPress) and box.count():
			view = box.view()
			view.setMinimumWidth(max(box.width(), view.sizeHintForColumn(0) + 24))
		return False


def narrow(page, wide):
	"""Let PAGE (the widget of a tab) be narrow, beside the map in a small window: the lists take the width there is
	(WIDE, a WideList, opens them whole) and a row whose field does not fit beside its label goes below it."""
	for box in page.findChildren(QComboBox):
		box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
		box.setMinimumContentsLength(5)
		box.setMinimumWidth(box.sizeHint().width())  # Qt keeps the least width of the items it had, in a hint of its own
		box.installEventFilter(wide)
	for form in page.findChildren(QFormLayout):
		form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
		form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)


class MonitorEODock(QDockWidget):

	def __init__(self, iface):
		super().__init__('MonitorEO')
		self.iface = iface
		self.setObjectName('MonitorEODock')
		self.tasks = []          # running QgsTasks (kept so that Python does not delete them)
		self.series = []         # results of the time series of this session
		self.series_dialogs = {}  # their windows, by index in self.series
		self.exports = []        # export tasks of Earth Engine being followed
		self.timer = QTimer(self)
		self.timer.timeout.connect(self.poll_exports)
		self.group_boxes = {}  # the group of each analysis of the panel (see PANEL)
		self.applied = []  # what applying some parameters did besides setting fields (a layer added)
		self.build()

	# Interface --------------------------------------------------------------------------------------------------

	def build(self):
		s = QgsSettings()
		body = QWidget()
		main = QVBoxLayout(body)
		row = QHBoxLayout()
		row.addWidget(self.version_label())
		row.addStretch()
		row.addWidget(self.feedback_button())
		main.addLayout(row)
		row = QHBoxLayout()  # the parameters of an analysis, pasted or opened (each analysis copies its own)
		row.addStretch()
		row.addWidget(self.apply_button())
		row.addWidget(InfoButton(HELP['parameters']))
		main.addLayout(row)
		# what the analyses use (the region, the variable, the period and the pixel filters), above the tabs other
		# than Data, whose groups set it (refresh_titles)
		self.context = QLabel()
		self.context.setWordWrap(True)
		note_style(self.context)
		main.addWidget(self.context)
		# the groups of the panel in tabs, each group folded under its title as the sections of the Earth Engine app
		# (Section): the data (region, variable, pixel filters), then the analyses
		self.tabs = QTabWidget()
		self.tabs.setUsesScrollButtons(True)
		self.pages, self.tab_widgets = {}, {}  # the layout of each tab, and its widget
		main.addWidget(self.tabs, 1)
		data = self.tab('Data')

		box = Section('Google Earth Engine', open=True, summary=lambda: self.project.text().strip() or 'shared account')
		self.project_box = box
		f = QFormLayout(box.content)
		self.project = QLineEdit(s.value(SETTINGS + 'project', os.environ.get('EE_PROJECT', '')))
		self.project.setPlaceholderText(tr('shared account'))  # short: the field is narrow beside its buttons
		self.project.setToolTip(tr('empty: shared account of MonitorEO · or your Google Cloud project'))
		row = QHBoxLayout()
		row.addWidget(self.project)
		b = QPushButton(tr('Connect'))
		b.clicked.connect(self.connect)
		row.addWidget(b)
		b = QPushButton(tr('Authenticate…'))
		b.setToolTip(tr('Sign in with your Google account in the browser (as earthengine authenticate), to compute with '
		             'your project and export to Google Drive'))
		b.clicked.connect(self.authenticate)
		row.addWidget(b)
		self.projects_button = b = QPushButton(tr('Projects…'))
		b.setToolTip(tr('Your Google Cloud projects registered in Earth Engine, to choose one (after Authenticate…)'))
		b.clicked.connect(lambda: self.list_projects())
		row.addWidget(b)
		f.addRow(tr('Project'), info(row, HELP['project']))
		data.addWidget(box)

		box = Section('Region', open=True, summary=self.region_summary)
		self.region_box = box
		f = QFormLayout(box.content)
		self.region_kind = combo(REGIONS)
		self.region_kind.currentIndexChanged.connect(self.region_changed)
		f.addRow(tr('Region'), info(self.region_kind, HELP['region']))
		self.layer = QgsMapLayerComboBox()
		self.layer.setFilters(Qgis.LayerFilter.PolygonLayer)
		self.name_field = QgsFieldComboBox()
		self.name_field.setAllowEmptyFieldName(True)
		self.layer.layerChanged.connect(lambda layer: self.sync_fields())
		# the layer box can pick a new layer by itself without layerChanged (QGIS 4): follow the project too, and stop
		# following it in stop(), or the project would call this panel once deleted (when the plugin is reloaded)
		self.project_signals = [QgsProject.instance().layersAdded, QgsProject.instance().layersRemoved]
		for signal in self.project_signals:
			signal.connect(self.project_layers_changed)
		self.sync_fields()
		self.layer_row = QWidget()
		lf = QFormLayout(self.layer_row)
		lf.setContentsMargins(0, 0, 0, 0)
		lf.addRow(tr('Layer'), info(self.layer, HELP['layer']))
		lf.addRow(tr('Name'), info(self.name_field, HELP['name_field']))
		f.addRow(self.layer_row)
		self.wdpa_row = QWidget()
		wl = QHBoxLayout(self.wdpa_row)
		wl.setContentsMargins(0, 0, 0, 0)
		self.wdpa_text = QLineEdit()
		self.wdpa_text.setPlaceholderText(tr('name of the area (e.g. Sierra Nevada)'))
		self.wdpa_text.returnPressed.connect(self.search_wdpa)
		wl.addWidget(self.wdpa_text)
		self.ramsar = QCheckBox(tr('Ramsar only'))
		self.ramsar.setToolTip(tr('Only the Ramsar sites (Wetlands of International Importance)'))
		wl.addWidget(self.ramsar)
		b = QPushButton(tr('Search'))
		b.clicked.connect(self.search_wdpa)
		wl.addWidget(b)
		wl.addWidget(InfoButton(HELP['wdpa']))
		f.addRow(self.wdpa_row)
		self.wdpa = QComboBox()
		self.wdpa_areas = []  # those added, [(text, ID)]: the region, instead of the one chosen in the list
		self.wdpa_field = QWidget()  # the list, its ⓘ and the areas added, shown only with the region WDPA
		ul = QVBoxLayout(self.wdpa_field)
		ul.setContentsMargins(0, 0, 0, 0)
		row = QHBoxLayout()
		row.addWidget(self.wdpa, 1)
		b = QPushButton(tr('Add'))
		b.setToolTip(tr('Add the area chosen to the region, to compute several at once (a row and a line of each): '
		                'search for the next one and add it too'))
		b.clicked.connect(lambda: self.add_wdpa())
		row.addWidget(b)
		row.addWidget(InfoButton(HELP['wdpa_area']))
		ul.addLayout(row)
		self.wdpa_added = AddedList(lambda i: self.set_wdpa_areas(self.wdpa_areas[:i] + self.wdpa_areas[i + 1:]),
		                            lambda: self.set_wdpa_areas([]))
		ul.addWidget(self.wdpa_added)
		f.addRow(tr('Area'), self.wdpa_field)
		self.wdpa_label = f.labelForField(self.wdpa_field)
		# administrative units: of FAO GAUL 2025 (levels 1 and 2), searched by name, level and country; or the
		# municipalities of Spain (level 3), by name or code of the INE
		self.admin_row = QWidget()
		al = QHBoxLayout(self.admin_row)
		al.setContentsMargins(0, 0, 0, 0)
		self.admin_text = QLineEdit()
		self.admin_text.setPlaceholderText(ADMIN_HINTS[1])
		self.admin_text.returnPressed.connect(self.search_admin)
		al.addWidget(self.admin_text)
		self.admin_level = combo(ADMIN_LEVELS)
		self.admin_level.setToolTip(ADMIN_LEVEL_TIP)
		self.admin_level.currentIndexChanged.connect(lambda i: self.admin_level_changed())
		al.addWidget(self.admin_level)
		self.admin_country = QLineEdit()
		self.admin_country.setPlaceholderText(tr('ISO3'))
		self.admin_country.setToolTip(ADMIN_COUNTRY_TIP)
		self.admin_country.setMaximumWidth(60)
		self.admin_country_typed = ''  # the country written for levels 1 and 2, back when leaving level 3
		al.addWidget(self.admin_country)
		b = QPushButton(tr('Search'))
		b.clicked.connect(self.search_admin)
		al.addWidget(b)
		al.addWidget(InfoButton(HELP['admin']))
		f.addRow(self.admin_row)
		self.admin = QComboBox()
		self.admin_units = []  # those added, [(text, (level, code))]: the region, instead of the one chosen in the list
		self.admin_field = QWidget()
		ul = QVBoxLayout(self.admin_field)
		ul.setContentsMargins(0, 0, 0, 0)
		row = QHBoxLayout()
		row.addWidget(self.admin, 1)
		b = QPushButton(tr('Add'))
		b.setToolTip(tr('Add the unit chosen to the region, to compute several at once (a row and a line of each): '
		                'search for the next one and add it too'))
		b.clicked.connect(lambda: self.add_admin())
		row.addWidget(b)
		ul.addLayout(row)
		self.admin_added = AddedList(lambda i: self.set_admin_units(self.admin_units[:i] + self.admin_units[i + 1:]),
		                             lambda: self.set_admin_units([]))
		ul.addWidget(self.admin_added)
		f.addRow(tr('Unit'), self.admin_field)
		self.admin_label = f.labelForField(self.admin_field)
		# the oceans and seas (the sea areas of the IHO, Marine Regions), searched by name in the index of the package,
		# without Earth Engine
		self.sea_row = QWidget()
		sl = QHBoxLayout(self.sea_row)
		sl.setContentsMargins(0, 0, 0, 0)
		self.sea_text = QLineEdit()
		self.sea_text.setPlaceholderText(tr('name of the sea in English (e.g. Alboran)'))
		self.sea_text.returnPressed.connect(self.search_seas)
		sl.addWidget(self.sea_text)
		b = QPushButton(tr('Search'))
		b.clicked.connect(self.search_seas)
		sl.addWidget(b)
		sl.addWidget(InfoButton(HELP['sea']))
		f.addRow(self.sea_row)
		self.sea = QComboBox()
		f.addRow(tr('Sea'), self.sea)
		self.sea_label = f.labelForField(self.sea)
		# the official perimeters of the fires (monitoreo.perimeters, downloaded without Earth Engine): the burnt areas
		# of EFFIS in the map extent, searched by year and size, and the activations of Copernicus EMS by their code
		self.effis_row = QWidget()
		el = QHBoxLayout(self.effis_row)
		el.setContentsMargins(0, 0, 0, 0)
		self.effis_year = QLineEdit()
		self.effis_year.setPlaceholderText(tr('year of the fire (e.g. 2022), optional'))
		self.effis_year.returnPressed.connect(self.search_effis)
		el.addWidget(self.effis_year)
		self.effis_min = QLineEdit()
		self.effis_min.setPlaceholderText(tr('min. ha'))
		self.effis_min.setToolTip(tr('Only the burnt areas of at least these hectares (optional)'))
		self.effis_min.setMaximumWidth(70)
		self.effis_min.returnPressed.connect(self.search_effis)
		el.addWidget(self.effis_min)
		b = QPushButton(tr('Search'))
		b.setToolTip(tr('The burnt areas of EFFIS that touch the map extent, the largest first'))
		b.clicked.connect(self.search_effis)
		el.addWidget(b)
		el.addWidget(InfoButton(HELP['effis']))
		f.addRow(self.effis_row)
		self.effis_ids = QLineEdit()  # for a fire whose ID is known (e.g. of a report), anywhere
		self.effis_ids.setPlaceholderText(tr('or its ID: 203085 (several: 203085, 50364)'))
		self.effis_ids.setToolTip(tr('The ID of a burnt area of EFFIS, or several with commas (one region): press Enter to choose it and move the '
		                             'map to it'))
		self.effis_ids.editingFinished.connect(self.choose_effis)
		f.addRow(self.effis_ids)
		self.effis = QComboBox()
		f.addRow(tr('Burnt area'), self.effis)
		self.effis_label = f.labelForField(self.effis)
		self.ems_row = QWidget()
		ml = QHBoxLayout(self.ems_row)
		ml.setContentsMargins(0, 0, 0, 0)
		self.ems_code = QLineEdit()
		self.ems_code.setPlaceholderText(tr('code of the activation (e.g. EMSR686)'))
		ml.addWidget(self.ems_code)
		self.ems_aoi = QLineEdit()
		self.ems_aoi.setPlaceholderText(tr('AOI'))
		self.ems_aoi.setToolTip(tr('The number of one of its areas of interest (optional: all of them)'))
		self.ems_aoi.setMaximumWidth(50)
		ml.addWidget(self.ems_aoi)
		self.ems_monitoring = QLineEdit()
		self.ems_monitoring.setPlaceholderText(tr('monitoring'))
		self.ems_monitoring.setToolTip(tr('The number of one of its monitoring products (optional: the last one)'))
		self.ems_monitoring.setMaximumWidth(80)
		ml.addWidget(self.ems_monitoring)
		ml.addWidget(InfoButton(HELP['ems']))
		f.addRow(self.ems_row)
		self.ems_product = combo(EMS_PRODUCTS, None)
		f.addRow(tr('Product'), self.ems_product)
		self.ems_label = f.labelForField(self.ems_product)
		self.country = QLineEdit()
		self.country.setPlaceholderText(tr('ISO3 code of the country (e.g. ESP)'))
		self.country_field = QWidget()
		row = info(self.country, HELP['country'])
		row.setContentsMargins(0, 0, 0, 0)
		self.country_field.setLayout(row)
		f.addRow(tr('Country'), self.country_field)
		self.country_label = f.labelForField(self.country_field)
		data.addWidget(box)

		box = Section('Variable and period', open=True, summary=self.variable_summary)
		self.variable_box = box
		data.addWidget(box)
		f = QFormLayout(box.content)
		# first the theme (catalog.THEMES), then the variables of that theme; after them, as in the Earth Engine app,
		# the themes of the data of Earth Engine outside the catalog (catalog.OTHER_THEMES, with 'data'), which have no
		# variables: any image or collection by its ID, and the GEE Community Catalog
		self.theme = QComboBox()
		themes = services.themes(lang())  # their names in the language of the interface
		for t in themes:
			self.theme.addItem(t['name'], t['key'])
		self.theme.addItem(tr('All the variables'), None)
		self.data_themes = {t['key']: t['data'] for t in themes if t.get('data')}
		f.addRow(tr('Theme'), info(self.theme, HELP['theme']))
		f.addRow(self.data_block(s))
		# the English names of the catalog (vname_en, type_en); RBR and RdNBR, which compare two periods: only the burn
		# severity (Burn severity of a fire, below)
		self.all_variables = [v for v in services.list_variables(lang='en') if not v.get('two_periods')]
		self.catalog_choice = None  # the variable chosen before a theme of other data, chosen again when back
		self.variable = QComboBox()
		searchable(self.variable, self.search_themes)
		self.variable.lineEdit().setPlaceholderText(tr('write to search, e.g. NDMI or Landsat'))
		self.variable_field = QWidget()  # the list and its ⓘ, hidden in the themes of other data
		row = info(self.variable, lambda: variable_help(self.variable.currentData(), self.described()))
		row.setContentsMargins(0, 0, 0, 0)
		self.variable_field.setLayout(row)
		f.addRow(tr('Variable'), self.variable_field)
		self.variable_label = f.labelForField(self.variable_field)
		self.fill_variables('NDVI · Sentinel-2')
		self.theme.currentIndexChanged.connect(lambda i: self.fill_variables())
		self.start = QDateEdit(QDate.fromString(s.value(SETTINGS + 'start', '2020-01-01'), 'yyyy-MM-dd'))
		self.end = QDateEdit(QDate.fromString(s.value(SETTINGS + 'end', '2021-12-31'), 'yyyy-MM-dd'))
		for d in (self.start, self.end):
			d.setCalendarPopup(True)
			d.setDisplayFormat('yyyy-MM-dd')
		row = QHBoxLayout()
		row.addWidget(self.start)
		row.addWidget(QLabel(tr('to')))
		row.addWidget(self.end)
		self.whole_record = QPushButton(tr('Whole record'))
		self.whole_record.clicked.connect(lambda: self.put_whole_record())
		row.addWidget(self.whole_record)
		f.addRow(tr('Period'), info(row, HELP['period']))
		self.compare_on = QCheckBox(tr('other period:'))
		self.compare_on.setToolTip(tr('Compares the reference period (the one above) with this one: the time series gives '
		                           'the mean of each part of the year in the two periods and their difference, and the '
		                           'map, the difference (this period minus the reference period)'))
		self.other_start = QDateEdit(QDate.fromString(s.value(SETTINGS + 'other_start', '2023-01-01'), 'yyyy-MM-dd'))
		self.other_end = QDateEdit(QDate.fromString(s.value(SETTINGS + 'other_end', '2023-12-31'), 'yyyy-MM-dd'))
		row = QHBoxLayout()
		row.addWidget(self.compare_on)
		for i, d in enumerate((self.other_start, self.other_end)):
			d.setCalendarPopup(True)
			d.setDisplayFormat('yyyy-MM-dd')
			d.setEnabled(False)
			self.compare_on.toggled.connect(d.setEnabled)
			if i:
				row.addWidget(QLabel(tr('to')))
			row.addWidget(d)
		f.addRow(tr('Compare with'), info(row, HELP['compare']))
		self.season_on = QCheckBox(tr('only'))
		self.season_start = QLineEdit('06-01')
		self.season_end = QLineEdit('09-30')
		for w in (self.season_start, self.season_end):
			w.setMaximumWidth(60)
			w.setPlaceholderText(tr('MM-DD'))
		row = QHBoxLayout()
		row.addWidget(self.season_on)
		row.addWidget(self.season_start)
		row.addWidget(QLabel(tr('to')))
		row.addWidget(self.season_end)
		row.addWidget(QLabel(tr('of each year')))
		row.addStretch()
		f.addRow(tr('Season'), info(row, HELP['season']))
		box = Section('Pixel filters', summary=self.pixel_summary)
		self.pixels_box = box
		data.addWidget(box)
		pixels = QVBoxLayout(box.content)
		pixels.setContentsMargins(0, 0, 0, 0)
		f = QFormLayout()
		pixels.addLayout(f)
		self.filters = {}
		self.chosen_filters = None  # the filters checked by the user while the variable chosen sets some (set_filters)
		self.set_filters = set()  # the filters set and greyed out by the variable: all if fixed, else what it measures
		row = QHBoxLayout()
		for key, label in (('clouds', 'clouds'), ('water', 'water'), ('snow', 'snow'), ('aerosols', 'aerosols')):
			self.filters[key] = QCheckBox(label)
			self.filters[key].setChecked(True)
			row.addWidget(self.filters[key])
		f.addRow(tr('Remove pixels with'), info(row, lambda: filters_help(self.variable.currentData())))
		# the water: that flagged in each image or the permanent water of the JRC Global Surface Water (sensors.
		# water_mode); the default, as each analysis (the permanent water in the burn severity)
		self.water_mode = combo(WATER_MODES)
		self.filters['water'].toggled.connect(lambda on: self.water_mode.setEnabled(on))
		self.water_mode.currentIndexChanged.connect(lambda _i: self.refresh())
		f.addRow(tr('Water'), info(self.water_mode, HELP['water_mode']))
		self.cloud_score = QCheckBox(tr('Sentinel-2 clouds with Cloud Score+'))  # unchecked, with SCL: in its help ⓘ
		self.cloud_score.setChecked(True)
		f.addRow('', info(self.cloud_score, HELP['cloud_score']))
		self.snow_ndsi = QCheckBox(f'Snow also by its NDSI ≥ {sensors.SNOW_NDSI_DEFAULT:g} (Sentinel-2, Landsat)')
		self.snow_ndsi.setChecked(False)  # off: the snow that the QA band misses, in its help ⓘ
		f.addRow('', info(self.snow_ndsi, HELP['snow_ndsi']))
		self.filters['snow'].toggled.connect(lambda _on: self.snow_ndsi_enabled())  # greyed out without the snow filter
		self.topographic = QCheckBox(tr('Topographic correction (Landsat)'))  # off: SCS+C, in its help ⓘ
		self.topographic.setChecked(False)
		f.addRow('', info(self.topographic, HELP['topographic']))
		self.harmonize = short_check(
			tr('Harmonize Landsat 5 and 7 with Landsat 8 and 9'),
			tr('Harmonize Landsat 5 and 7 with Landsat 8 and 9 (Collection 2)'))
		self.harmonize.setChecked(True)  # on by default where it applies (sensors.OPTIONS), in its help ⓘ
		f.addRow('', info(self.harmonize, HELP['harmonize']))
		self.landsat7 = QCheckBox(tr('Also Landsat 7 after 2003 (with stripes without data)'))
		self.landsat7.setChecked(False)  # off: the images of the failure of its scan line corrector, in its help ⓘ
		f.addRow('', info(self.landsat7, HELP['landsat7']))
		# only its images of the gap between Landsat 5 and Landsat 8 (quality landsat7 'gap', sensors.LANDSAT7)
		self.landsat7_gap = short_check(
			tr('Only in the gap between Landsat 5 and 8'),
			tr('Only in the gap between Landsat 5 and 8 (2011-11-18 to 2013-03-17)'))
		self.landsat7_gap.setChecked(False)
		self.landsat7_gap.setEnabled(False)
		f.addRow('', self.landsat7_gap)
		# or only in the steps that Landsat 5, 8 and 9 see on less than 80 % of the region (quality landsat7 'fill')
		self.landsat7_fill = short_check(
			tr('Only in the steps with few images'),
			tr('Only in the steps that Landsat 5, 8 and 9 see on less than 80% of the region, or on few of their days'))
		self.landsat7_fill.setChecked(False)
		self.landsat7_fill.setEnabled(False)
		for box, other in ((self.landsat7_gap, self.landsat7_fill), (self.landsat7_fill, self.landsat7_gap)):
			self.landsat7.toggled.connect(lambda on, box=box: box.setEnabled(on and self.landsat7.isEnabled()))
			box.toggled.connect(lambda on, other=other: other.setChecked(False) if on else None)  # one or the other
		f.addRow('', self.landsat7_fill)
		# the daily surface reflectance of MODIS: only the pixels seen at a view zenith angle of at most so many degrees
		# (quality view_zenith, sensors.VIEW_ZENITH: by default 40), unchecked for no limit
		self.view_zenith = short_check(
			tr('View zenith angle of at most (degrees)'),
			tr('Only the pixels seen at a view zenith angle of at most (degrees)'))
		self.view_zenith.setChecked(True)
		self.view_zenith_degrees = QDoubleSpinBox()
		self.view_zenith_degrees.setRange(0.01, 90)  # as sensors.view_zenith: more than 0, at most 90
		self.view_zenith_degrees.setDecimals(2)
		self.view_zenith_degrees.setValue(sensors.VIEW_ZENITH_DEFAULT)
		self.view_zenith.toggled.connect(
			lambda on: self.view_zenith_degrees.setEnabled(on and self.view_zenith.isEnabled()))
		zenith = QHBoxLayout()
		zenith.addWidget(self.view_zenith)
		zenith.addWidget(self.view_zenith_degrees)
		zenith.addStretch(1)
		f.addRow('', info(zenith, HELP['view_zenith']))
		self.landcover_group(s, pixels)
		f = QFormLayout()
		pixels.addLayout(f)
		# where: up to two conditions on variables, the only pixels of the region that pass them all; on a categorical
		# layer (ECOREGION, BIOME), its classes to keep or to leave out instead of a min and a max
		self.where = []
		for i, default in enumerate(('ELEVATION · Copernicus', 'SLOPE · Copernicus')):
			on, var, lo, hi, unit = QCheckBox(), QComboBox(), QLineEdit(), QLineEdit(), QLabel('')
			keep, codes, pick = combo(CLASS_CONDITIONS, 'classes'), QLineEdit(), QPushButton(tr('Classes…'))
			codes.setPlaceholderText(tr('codes, e.g. 12, 4'))
			pick.setToolTip(tr('Choose a class of the layer from its list (code and name): its code is added to the codes'))
			for v in services.list_variables(lang='en'):
				if not v.get('two_periods'):
					var.addItem(f"{variable_name(v)} · {v['sensor']}", v)
					var.setItemData(var.count() - 1, f"{v['name']} ({v['unit']}), {v['dates']}",
					                Qt.ItemDataRole.ToolTipRole)
			var.setCurrentIndex(max(0, var.findText(default, Qt.MatchFlag.MatchStartsWith)))
			for w, text in ((lo, 'min'), (hi, 'max')):
				w.setPlaceholderText(text)
				w.setMaximumWidth(70)
			row = QHBoxLayout()
			row.addWidget(on)
			row.addWidget(var, 1)
			f.addRow(tr('Only the pixels where') if i == 0 else tr('and where'), info(row, HELP['where']) if i == 0 else row)
			row = QHBoxLayout()
			between, also = QLabel(tr('between')), QLabel(tr('and'))
			for w in (between, lo, also, hi, unit, keep, codes, pick):
				row.addWidget(w)
			row.addStretch()
			f.addRow('', row)
			condition = {'on': on, 'variable': var, 'min': lo, 'max': hi, 'unit': unit, 'keep': keep, 'codes': codes,
			             'pick': pick, 'labels': (between, also)}
			self.where.append(condition)
			on.toggled.connect(self.where_changed)
			var.currentIndexChanged.connect(self.where_changed)
			pick.clicked.connect(lambda checked=False, c=condition: self.pick_class(c))

		page = self.tab('Series')
		box = Section('Time series', open=True)
		self.series_box = box  # greyed out for the fixed layers without dates (elevation, slope)
		f = QFormLayout(box.content)
		self.step = combo(STEPS, 'monthly')
		self.ts_metric = combo(METRICS, 'mean')
		self.stat = combo(STATS, 'mean')
		f.addRow(tr('Step'), info(self.step, HELP['step']))
		f.addRow(tr('Metric of each step'), info(self.ts_metric, HELP['ts_metric']))
		f.addRow(tr('Statistic of the region'), info(self.stat, HELP['stat']))
		self.min_coverage = combo(MIN_COVERAGE)  # also of the anomalies, trend table, recovery and export
		f.addRow(tr('Minimum coverage'), info(self.min_coverage, HELP['min_coverage']))
		self.common_pixels = short_check(
			tr('Compare common pixels'),
			tr('Anomalies, trend table, comparison of periods and recovery: each pixel minus its own mean of the reference, '
			   'before averaging the region'))
		self.common_pixels.setChecked(False)
		f.addRow('', info(self.common_pixels, HELP['common_pixels']))
		self.tide = short_check(
			tr('Without the tide (yearly mean)'),
			tr('Without the tide: salt marshes and tidal flats, Sentinel-2 or Landsat, the mean of each year'))
		self.tide.setChecked(False)
		f.addRow('', info(self.tide, HELP['tide']))
		# the control ring around the region (services.time_series and recovery_metrics with ring): its series, that of
		# the region and their difference, with the pixels of the ring matched by strata of elevation and aspect
		self.ring_on = short_check(tr('with a gap of'), tr('and its control ring: gap'))
		self.ring_gap, self.ring_width = QDoubleSpinBox(), QDoubleSpinBox()
		for w, value in ((self.ring_gap, ring_control.DEFAULTS['gap']), (self.ring_width, ring_control.DEFAULTS['width'])):
			w.setRange(0 if w is self.ring_gap else 1, 100000)
			w.setDecimals(0)
			w.setSuffix(' m')
			w.setValue(value)
			w.setEnabled(False)
			self.ring_on.toggled.connect(w.setEnabled)
		row = QHBoxLayout()
		row.addWidget(self.ring_on)
		row.addWidget(self.ring_gap)
		row.addWidget(QLabel(tr('width')))
		row.addWidget(self.ring_width)
		row.addStretch()
		f.addRow(tr('Control ring'), info(row, HELP['ring']))
		self.ring_exclude = QLineEdit()  # the other fires (the exclude of the ring)
		self.ring_exclude.setPlaceholderText(tr('other fires: effis, or their IDs (203085, 50364)'))
		self.ring_exclude.setToolTip(tr('Land that is not a control: effis for all the other burnt areas of EFFIS in the ring '
		                                '(with a burnt area of EFFIS as the region), or the IDs that the warning gives'))
		self.ring_exclude.setEnabled(False)
		self.ring_on.toggled.connect(self.ring_exclude.setEnabled)
		f.addRow(tr('Leave out of the ring'), info(self.ring_exclude, HELP['ring_exclude']))
		chart = Section('Chart', summary=self.chart_summary)
		self.chart_box = chart
		f.addRow(chart)
		series_form, f = f, QFormLayout(chart.content)
		self.doy = QCheckBox(tr('a line per year, over the days of the year'))
		self.doy.setToolTip(DOY_TIP)
		f.addRow(tr('Line per year'), info(self.doy, HELP['doy']))
		# the seasonal profile instead of a line per year: a metric between the years of each step of the year, and a
		# second variable of the catalog with dates on a right axis (services.time_series: interannual, other_variable)
		self.doy_interannual = combo(DOY_INTERANNUAL, None)
		self.doy_interannual.setToolTip(tr('A line per year, or a line per variable: this metric of the values of each '
		                                'step of the year (each month, 16-day period or day) in the years of the period'))
		self.doy_other = QComboBox()
		self.doy_other.addItem(tr('None'), None)
		self.doy_other.setToolTip(tr('A second variable on a right axis, computed as the first one (e.g. the NDSI and the '
		                          'NDVI)'))
		for v in right_axis_items(self.all_variables):  # the variables with dates; each collection of MODIS Terra and Aqua
			data = {'variable': v['variable'], 'sensor': v['sensor'], 'collection': v['collection']}
			self.doy_other.addItem(f"{v['variable']} ({v['sensor']}" + (f", {v['collection']})" if v['several'] else ')'),
			                       data)
			self.doy_other.setItemData(self.doy_other.count() - 1, f"{v['name']} ({v['unit']}), {v['dates']}, "
			                           f"{v['collection']}", Qt.ItemDataRole.ToolTipRole)
		f.addRow(tr('Between years'), info(self.doy_interannual, HELP['doy_interannual']))
		f.addRow(tr('Right axis'), info(self.doy_other, HELP['doy_other']))
		self.doy.toggled.connect(self.doy_changed)
		self.step.currentIndexChanged.connect(self.doy_changed)
		self.ts_metric.currentIndexChanged.connect(self.doy_changed)
		# the metric of the series, shown in the groups that take it (Standardized anomalies, Recovery)
		self.anomaly_metric, self.recovery_metric = QLabel(), QLabel()
		for label in (self.anomaly_metric, self.recovery_metric):
			label.setToolTip(tr('Chosen in the group Time series, as the statistic of the region'))
		self.ts_metric.currentTextChanged.connect(self.show_series_metric)
		self.show_series_metric()
		self.doy_interannual.currentIndexChanged.connect(self.doy_interannual_changed)
		self.doy_other.currentIndexChanged.connect(self.doy_other_changed)
		self.doy_changed()
		f = series_form
		b = QPushButton(tr('Compute the time series'))
		b.clicked.connect(self.run_series)
		f.addRow(self.with_parameters(b, 'series'))
		b = QPushButton(tr('Count images and observations'))  # services.image_count, with the step of the series
		b.setToolTip(tr('The images and the valid observations of the variable in each step, after the pixel filters, '
		                'and the fraction of the region with at least one: to choose a period before analysing it or to '
		                'see the steps with few clear images'))
		b.clicked.connect(self.run_images)
		f.addRow(self.with_parameters(b, 'images'))
		self.series_list = QComboBox()  # the series computed in this session, to open them again
		self.series_list.setToolTip(tr('Series computed in this QGIS session'))
		self.show_series_button = QPushButton(tr('Show'))
		self.show_series_button.setToolTip(tr('Open again the chart and the table of the chosen series'))
		self.show_series_button.clicked.connect(self.show_series)
		row = QHBoxLayout()
		row.addWidget(self.series_list, 1)
		row.addWidget(self.show_series_button)
		f.addRow(tr('Series'), info(row, HELP['series_list']))
		self.update_series_list()
		page.addWidget(box)

		box = Section('Standardized anomalies (z)')
		self.group_boxes['anomalies'] = box
		f = QFormLayout(box.content)
		self.anomaly_start, self.anomaly_end = QLineEdit(), QLineEdit()
		for w in (self.anomaly_start, self.anomaly_end):
			w.setPlaceholderText(tr('YYYY-MM-DD'))
			w.setToolTip(tr('A date (YYYY-MM-DD) or a year (empty: the whole period)'))
			# the whole date, in the font of the computer (its height is about the frame and the margins of the field)
			w.setFixedWidth(w.fontMetrics().horizontalAdvance('0000-00-00') + w.fontMetrics().height())
		row = QHBoxLayout()
		row.addWidget(self.anomaly_start)
		row.addWidget(QLabel(tr('to')))
		row.addWidget(self.anomaly_end)
		row.addStretch()
		f.addRow(tr('Reference period'), info(row, HELP['anomaly_reference']))
		self.anomaly_threshold = QDoubleSpinBox()
		self.anomaly_threshold.setRange(0.1, 10)
		self.anomaly_threshold.setDecimals(2)
		self.anomaly_threshold.setSingleStep(0.5)
		self.anomaly_threshold.setValue(services.anomaly.THRESHOLD)
		f.addRow(tr('Threshold |z|'), info(self.anomaly_threshold, HELP['anomaly_threshold']))
		f.addRow(tr('Metric'), self.anomaly_metric)
		b = QPushButton(tr('Compute the anomalies'))
		b.setToolTip(tr('The z of each step of the time series (its step, metric and statistic) against the same part of '
		                'the year in the reference years, and the episodes of steps with |z| at or beyond the threshold'))
		b.clicked.connect(self.run_anomalies)
		f.addRow(self.with_parameters(b, 'anomalies'))
		page.addWidget(box)

		box = Section('Recovery after a disturbance')
		self.group_boxes['recovery'] = box
		f = QFormLayout(box.content)
		self.recovery_event = QLineEdit()
		self.recovery_event.setPlaceholderText(tr('YYYY-MM-DD'))
		self.recovery_event.setMaximumWidth(100)
		f.addRow(tr('Event'), info(self.recovery_event, HELP['recovery_event']))
		self.recovery_step = combo(RECOVERY_STEPS, 'monthly')
		f.addRow(tr('Step'), self.recovery_step)
		self.recovery_years = QSpinBox()
		self.recovery_years.setRange(1, 30)
		self.recovery_years.setValue(services.recovery.REFERENCE_YEARS)
		f.addRow(tr('Years of the reference'), self.recovery_years)
		self.recovery_equilibrium = QDoubleSpinBox()
		self.recovery_equilibrium.setRange(0.001, 0.999)
		self.recovery_equilibrium.setDecimals(3)
		self.recovery_equilibrium.setSingleStep(0.01)
		self.recovery_equilibrium.setValue(services.recovery.EQUILIBRIUM)
		f.addRow(tr('Equilibrium'), self.recovery_equilibrium)
		self.recovery_direction = combo(RECOVERY_DIRECTIONS, None)
		f.addRow(tr('Direction'), info(self.recovery_direction, HELP['recovery_direction']))
		# a control of its own: two features of the layer of the region, by the names of its field (affected, control)
		self.recovery_affected, self.recovery_control = QLineEdit(), QLineEdit()
		self.recovery_affected.setPlaceholderText(tr('name of the affected feature'))
		self.recovery_control.setPlaceholderText(tr('name of the control feature'))
		f.addRow(tr('Affected'), info(self.recovery_affected, HELP['recovery_affected']))
		f.addRow(tr('Control'), self.recovery_control)
		# the control ring of Time series, which the recovery takes too: the same check box, with its distances
		self.recovery_ring = QCheckBox()
		self.recovery_ring.setToolTip(tr('The control ring of Time series, which the recovery takes too: its gap and its width are '
		                                 'chosen there'))
		self.recovery_ring.toggled.connect(self.ring_on.setChecked)
		self.ring_on.toggled.connect(self.recovery_ring.setChecked)
		self.ring_on.toggled.connect(self.update_recovery_ring)
		for w in (self.ring_gap, self.ring_width):
			w.valueChanged.connect(self.update_recovery_ring)
		self.recovery_ring.setChecked(self.ring_on.isChecked())
		self.update_recovery_ring()
		f.addRow(tr('Control ring'), info(self.recovery_ring, HELP['ring']))
		f.addRow(tr('Metric'), self.recovery_metric)
		b = QPushButton(tr('Compute the recovery'))
		b.setToolTip(tr('The metrics of Marcos et al. (2023) of the series of the region (the metric and statistic of '
		                'Time series) after the event: impact, the times to the inflection point, to the reference and to '
		                'the equilibrium; with Control ring, also those of the ring and of the difference'))
		b.clicked.connect(self.run_recovery)
		f.addRow(self.with_parameters(b, 'recovery'))
		page.addWidget(box)

		box = Section('Trends (Mann-Kendall and Sen)')
		self.trends_box = box
		box.setToolTip(tr("Trend of each part of the year over the years of the period: Kendall's τ, Mann-Kendall Z and "
		               "p-value (or corrected for autocorrelation: MK-AR1, Hamed-Rao, TFPW), and Sen's slope (change per "
		               "year). Better with 8 years or more"))
		f = QFormLayout(box.content)
		self.trend_step = combo(TREND_STEPS, 'annual')
		self.trend_part = QComboBox()
		self.trend_step.currentIndexChanged.connect(self.update_trend_parts)
		self.update_trend_parts()
		self.trend_metric = combo(METRICS, 'mean')
		self.trend_test = combo(TREND_TESTS, 'mk')
		self.trend_alpha = QCheckBox(tr('only pixels with a significant trend (p < 0.05)'))
		# or those significant at a false discovery rate of Benjamini-Hochberg over the region (one or the other)
		self.trend_fdr = short_check(
			tr('or significant with FDR q ='),
			tr('or those significant at a false discovery rate q ='))
		self.trend_fdr_q = QDoubleSpinBox()
		self.trend_fdr_q.setRange(0.0001, 0.9999)  # as trends.check_fdr: 0 < q < 1
		self.trend_fdr_q.setDecimals(4)
		self.trend_fdr_q.setSingleStep(0.01)
		self.trend_fdr_q.setValue(0.1)
		self.trend_alpha.toggled.connect(lambda on: on and self.trend_fdr.setChecked(False))
		self.trend_fdr.toggled.connect(lambda on: on and self.trend_alpha.setChecked(False))
		self.trend_fdr.toggled.connect(self.trend_fdr_q.setEnabled)
		self.trend_fdr_q.setEnabled(False)
		f.addRow(tr('Parts of the year'), info(self.trend_step, HELP['trend_step']))
		f.addRow(tr('Metric of each year'), info(self.trend_metric, HELP['trend_metric']))
		f.addRow(tr('Test'), info(self.trend_test, HELP['trend_test']))
		self.trend_deseasonalize = short_check(
			tr('each year from its months'),
			tr('each year from its months (each month weighs the same)'))
		self.trend_step.currentIndexChanged.connect(
			lambda i: self.trend_deseasonalize.setEnabled(self.trend_step.currentData() == 'annual'))
		self.trend_deseasonalize.setEnabled(self.trend_step.currentData() == 'annual')
		f.addRow(tr('Deseasonalize'), info(self.trend_deseasonalize, HELP['trend_deseasonalize']))
		self.trend_zones = short_check(
			tr('by the bands of Gradients'),
			tr('the trend of each band or land cover chosen in Gradients (Bands of), and whether they differ'))
		f.addRow(tr('Table by zones'), info(self.trend_zones, HELP['trend_zones']))
		b = QPushButton(tr('Trend table of the region'))
		b.setToolTip(tr('Trend of each part of the year of the statistic of the region (that of the time series)'))
		b.clicked.connect(self.run_trend_table)
		f.addRow(self.with_parameters(b, 'trend_table'))
		f.addRow(tr('Part of the year of the map'), info(self.trend_part, HELP['trend_part']))
		options = Section('Options of the map', summary=lambda: ', '.join(
			x for x in (tr('significant only') if self.trend_alpha.isChecked() else '',
			            f'FDR q = {self.trend_fdr_q.value():g}' if self.trend_fdr.isChecked() else '',
			            f'n ≥ {self.trend_min_years.value()}' if self.trend_min_years.value() > 1 else '',
			            self.trend_colours.summary()) if x))
		self.trend_options_box = options
		f.addRow(options)
		trend_form, f = f, QFormLayout(options.content)
		f.addRow('', info(self.trend_alpha, HELP['trend_alpha']))
		fdr_row = QHBoxLayout()
		fdr_row.addWidget(self.trend_fdr)
		fdr_row.addWidget(self.trend_fdr_q)
		fdr_row.addStretch(1)
		f.addRow('', info(fdr_row, HELP['trend_fdr']))
		self.trend_min_years = QSpinBox()  # the years with data of each pixel; its lowest value: the default of the service
		self.trend_min_years.setRange(1, 60)
		self.trend_min_years.setSpecialValueText(tr('automatic'))
		f.addRow(tr('Years with data'), info(self.trend_min_years, HELP['trend_min_years']))
		self.trend_colours = ColourRange()
		f.addRow(tr('Colour range'), info(self.trend_colours, HELP['trend_colours']))
		f = trend_form
		b = QPushButton(tr('Trend map'))
		b.setToolTip(tr("Temporary GeoTIFF with Sen's slope, τ, Z, p-value, intercept and number of years of each pixel "
		             '(queryable with the Identify Features tool)'))
		b.clicked.connect(self.run_trend_map)
		f.addRow(self.with_parameters(b, 'trend_map'))
		page.addWidget(box)

		box = Section('Change map (LandTrendr)')
		self.changes_box = self.group_boxes['changes'] = box
		box.setToolTip(tr('When each pixel changed: the first year of its change, how much and in how many years, with '
		                  'straight segments fitted to the value of each year (LandTrendr, Kennedy et al. 2010). Better '
		                  'with 20 years or more'))
		f = QFormLayout(box.content)
		self.change_metric = combo(METRICS, 'median')
		f.addRow(tr('Metric of each year'), info(self.change_metric, HELP['change_metric']))
		self.change_direction = combo(CHANGE_DIRECTIONS, 'decrease')
		f.addRow(tr('Direction'), info(self.change_direction, HELP['change_direction']))
		self.change_min = QLineEdit()  # in the unit of the variable, so without a value of its own
		self.change_min.setPlaceholderText(tr('in the unit of the variable; empty: any'))
		f.addRow(tr('Smallest change'), info(self.change_min, HELP['change_min']))
		self.change_sort = combo(CHANGE_SORTS, 'greatest')
		f.addRow(tr('Of several changes'), info(self.change_sort, HELP['change_sort']))
		self.change_duration = QSpinBox()  # its lowest value: any duration
		self.change_duration.setRange(0, 60)
		self.change_duration.setSpecialValueText(tr('any'))
		f.addRow(tr('Years that it lasts, at most'), info(self.change_duration, HELP['change_duration']))
		self.change_first, self.change_last = QLineEdit(), QLineEdit()
		row = QHBoxLayout()
		for w in (self.change_first, self.change_last):
			w.setMaximumWidth(80)
			row.addWidget(w)
		self.change_first.setPlaceholderText(tr('first year'))
		self.change_last.setPlaceholderText(tr('last year'))
		row.addStretch(1)
		f.addRow(tr('Started from … to'), info(row, HELP['change_years']))
		options = Section('Options of LandTrendr', summary=self.landtrendr_summary)
		f.addRow(options)
		change_form, f = f, QFormLayout(options.content)
		self.change_segments = QSpinBox()
		self.change_segments.setRange(1, 10)  # as breaks.check
		self.change_segments.setValue(breaks.MAX_SEGMENTS)
		f.addRow(tr('Segments at most'), info(self.change_segments, HELP['change_segments']))
		self.change_recovery, self.change_pval = QDoubleSpinBox(), QDoubleSpinBox()
		for w, value in ((self.change_recovery, breaks.RECOVERY_THRESHOLD),
		                 (self.change_pval, breaks.PVAL_THRESHOLD)):
			w.setRange(0.0001, 1)
			w.setDecimals(4)
			w.setSingleStep(0.05)
			w.setValue(value)
		f.addRow(tr('Recovery threshold'), info(self.change_recovery, HELP['change_recovery']))
		f.addRow(tr('p-value at most'), info(self.change_pval, HELP['change_pval']))
		f = change_form
		b = QPushButton(tr('Change map'))
		b.setToolTip(tr('Temporary GeoTIFF with the first year of the change of each pixel, its magnitude, the years that '
		                'it lasts, the value before it and its rate (queryable with the Identify Features tool), and a '
		                'table with the hectares that changed each year'))
		b.clicked.connect(self.run_changes)
		f.addRow(self.with_parameters(b, 'changes'))
		page.addWidget(box)

		page = self.tab('Maps')
		box = Section('Map', open=True)
		self.group_boxes['map'] = box
		f = QFormLayout(box.content)
		self.map_metric = combo(METRICS, 'median')
		self.temporal = combo(TEMPORAL, 'period')
		self.interannual = combo(METRICS, 'mean')
		f.addRow(tr('Metric'), info(self.map_metric, HELP['map_metric']))
		f.addRow(tr('Temporal aggregation'), info(self.temporal, HELP['temporal']))
		f.addRow(tr('Metric between years'), info(self.interannual, HELP['interannual']))
		self.map_kind = combo(MAP_KINDS, 'index')  # the map of the variable, its true colour or both
		f.addRow(tr('Layer'), info(self.map_kind, HELP['map_kind']))
		self.map_z = short_check(
			tr('the difference in z'),
			tr('the difference in standardized anomalies (z), with Compare with'))
		self.map_z.setEnabled(False)
		self.compare_on.toggled.connect(self.map_z.setEnabled)
		f.addRow(tr('Standardized'), info(self.map_z, HELP['map_z']))
		self.map_detrend = short_check(
			tr('against the line of the reference years'),
			tr('against the line of the reference years (their trend taken out)'))
		f.addRow('', info(self.map_detrend, HELP['map_detrend']))
		self.map_fdr = short_check(
			tr('only significant pixels: FDR q ='),
			tr('only the pixels significant at a false discovery rate q ='))
		self.map_fdr_q = QDoubleSpinBox()
		self.map_fdr_q.setRange(0.0001, 0.9999)  # as trends.check_fdr: 0 < q < 1
		self.map_fdr_q.setDecimals(4)
		self.map_fdr_q.setSingleStep(0.01)
		self.map_fdr_q.setValue(0.1)

		def fdr_enabled(*_):
			z = self.map_z.isEnabled() and self.map_z.isChecked()
			self.map_fdr.setEnabled(z)
			self.map_detrend.setEnabled(z)
			self.map_fdr_q.setEnabled(z and self.map_fdr.isChecked())
		for w in (self.map_z, self.map_fdr):
			w.toggled.connect(fdr_enabled)
		self.compare_on.toggled.connect(fdr_enabled)
		fdr_enabled()
		map_fdr_row = QHBoxLayout()
		map_fdr_row.addWidget(self.map_fdr)
		map_fdr_row.addWidget(self.map_fdr_q)
		map_fdr_row.addStretch(1)
		f.addRow('', info(map_fdr_row, HELP['map_fdr']))
		colours = Section('Colours', summary=lambda: self.map_colours.summary())
		self.map_colours_box = colours
		f.addRow(colours)
		map_form, f = f, QFormLayout(colours.content)
		self.map_colours = ColourRange()
		f.addRow(tr('Colour range'), info(self.map_colours, HELP['map_colours']))
		self.map_same = short_check(
			tr('Same colours in every map of a series'),
			tr('Same colours in every map of a series or trends (those of its first map)'))
		self.map_same.setChecked(True)  # so that its dates can be compared, as the frames of an animation
		f.addRow('', info(self.map_same, HELP['map_same']))
		f = map_form
		b = QPushButton(tr('Add the layer to the map'))
		b.setToolTip('Downloads the map as a temporary GeoTIFF, with the values of the variable (queryable with the '
		             'Identify Features tool) or, with Layer, its true colour, always at the resolution of the data, up '
		             f'to {MAP_PIXELS / 1e6:g} million pixels (bigger regions: a warning, before computing anything)')
		b.clicked.connect(self.run_map)
		f.addRow(self.with_parameters(b, 'map'))
		b = QPushButton(tr('Figure (print layout)…'))
		b.setToolTip(tr('A print layout of QGIS with the map as the canvas shows it, its grid, legend, scale bar, north '
		             'arrow, title and the credits and citation of MonitorEO, to export as PDF, PNG or SVG'))
		b.clicked.connect(self.make_layout)
		f.addRow(b)
		page.addWidget(box)
		self.compare_on.toggled.connect(lambda on: self.update_map_kind())

		box = Section('Area by class')
		self.group_boxes['areas'] = box
		f = QFormLayout(box.content)
		self.area_kind = combo(AREA_KINDS, s.value(SETTINGS + 'area_kind', 'landcover'))
		f.addRow(tr('Classes of'), info(self.area_kind, HELP['area_kind']))
		self.area_map = QComboBox()
		for m in landcover.maps():
			self.area_map.addItem(f"{m['name']} · {m['m']} m · {m['coverage']}", m['key'])
		self.area_map.setCurrentIndex(max(0, self.area_map.findData(s.value(SETTINGS + 'area_map', 'WorldCover'))))
		self.area_year = QComboBox()
		self.area_change = QCheckBox(tr('changes to'))  # the changes of the map from its year to another
		self.area_change.setToolTip(tr('The changes of the land cover map from the first year to the second: the hectares '
		                            'of each pair of classes, and a Sankey diagram of the broad land covers'))
		self.area_other_year = QComboBox()
		self.area_other_year.setEnabled(False)
		self.area_change.toggled.connect(self.area_other_year.setEnabled)
		self.area_change.toggled.connect(lambda on: self.area_years_apart())
		row = QHBoxLayout()
		row.addWidget(self.area_map, 1)
		row.addWidget(self.area_year)
		row.addWidget(self.area_change)
		row.addWidget(self.area_other_year)
		self.area_map_row = QWidget()
		self.area_map_row.setLayout(row)
		row.setContentsMargins(0, 0, 0, 0)
		f.addRow(tr('Map and year'), self.area_map_row)
		self.area_map_label = f.labelForField(self.area_map_row)
		self.area_breaks = QLineEdit(s.value(SETTINGS + 'area_breaks', ''))
		self.area_breaks.setPlaceholderText(tr('values separated by commas, e.g. 1500, 2000, 2500; or 0,1; 0,2'))
		f.addRow(tr('Breaks'), self.area_breaks)
		self.area_breaks_label = f.labelForField(self.area_breaks)
		self.area_step = combo(AREA_STEPS, s.value(SETTINGS + 'area_step') or None)
		self.area_step.setToolTip(tr('The hectares of each class over the whole period (the map of the group Map), or in each '
		                          'year, month or 16 days of it (and of the season), with a chart over time'))
		f.addRow(tr('A table of'), self.area_step)
		self.area_step_label = f.labelForField(self.area_step)
		self.fill_area_years()
		self.area_map.currentIndexChanged.connect(lambda i: self.fill_area_years())
		self.area_kind.currentIndexChanged.connect(lambda i: self.area_kind_changed())
		b = QPushButton(tr('Compute the areas'))
		b.setToolTip(tr('Hectares and % of each class over each feature of the region, in a window with its chart and '
		             'table'))
		b.clicked.connect(self.run_areas)
		f.addRow(self.with_parameters(b, 'areas'))
		self.area_kind_changed()
		page.addWidget(box)

		box = Section('Gradients (elevation bands and profiles)')
		self.group_boxes['zones'] = self.group_boxes['transect'] = box
		f = QFormLayout(box.content)
		self.zone_variable = QComboBox()  # the fixed layers: the elevation, the slope, the climate of WorldClim, and the
		for v in self.all_variables:  # categorical layers (ECOREGION, BIOME), whose classes are the zones (no breaks)
			if v.get('static'):
				self.zone_variable.addItem(f"{v['variable']} · {v['sensor']}", v)
		for m in landcover.maps():  # and the land cover maps, of a year: their broad land covers are the zones
			self.zone_variable.addItem(m['name'], {'landcover': m['key']})
		self.zone_variable.setCurrentIndex(max(0, self.zone_variable.findText('ELEVATION', Qt.MatchFlag.MatchStartsWith)))
		self.zone_breaks = QLineEdit(s.value(SETTINGS + 'zone_breaks', '1500, 2000, 2500, 3000'))
		self.zone_breaks.setPlaceholderText(tr('e.g. 1500, 2000, 2500'))
		self.zone_year = QComboBox()  # of the land cover map, in the place of the breaks
		self.zones_on = QCheckBox(tr('by'))  # unchecked: the statistics of the whole region
		self.zones_on.setChecked(True)
		self.zones_on.toggled.connect(lambda on: self.zone_variable_changed())
		self.trend_zones.toggled.connect(lambda on: self.zone_variable_changed())  # the trend table takes them too
		row = QHBoxLayout()
		row.addWidget(self.zones_on)
		row.addWidget(self.zone_variable, 1)
		row.addWidget(self.zone_breaks, 1)
		row.addWidget(self.zone_year, 1)
		f.addRow(tr('Bands of'), info(row, HELP['zones']))
		self.zone_variable.currentIndexChanged.connect(lambda i: self.zone_variable_changed())
		self.zone_variable_changed()
		b = QPushButton(tr('Statistics of the region or each band'))
		b.setToolTip(tr('The percentiles 25, 50 and 75 and the mean of the map of the variable (with the options of the group '
		             'Map) in each band of the elevation (or of another fixed layer), over each feature of the region; '
		             'with Bands of unchecked, the mean, standard deviation, coefficient of variation, minimum, '
		             'percentiles 5, 50 and 95 and maximum of the whole region'))
		b.clicked.connect(self.run_zones)
		f.addRow(self.with_parameters(b, 'zones'))
		self.line_layer = QgsMapLayerComboBox()
		self.line_layer.setFilters(Qgis.LayerFilter.LineLayer)
		self.line_layer.setAllowEmptyLayer(True)
		f.addRow(tr('Line'), info(self.line_layer, HELP['transect']))
		b = QPushButton(tr('Profile along the line'))
		b.setToolTip(tr('The map of the variable (with the options of the group Map) and the elevation along the selected '
		             'line of the layer (or its first one), every 1 % of its length (at least a pixel of the data)'))
		b.clicked.connect(self.run_transect)
		f.addRow(self.with_parameters(b, 'transect'))
		page.addWidget(box)

		box = Section('Animation (timelapse)')
		self.animation_box = box  # greyed out for the fixed layers without dates (elevation, slope)
		f = QFormLayout(box.content)
		self.anim_step = combo(ANIMATION_STEPS, s.value(SETTINGS + 'anim_step', 'annual'))
		self.anim_metric = combo(METRICS, 'median')
		self.anim_fps = QDoubleSpinBox()
		self.anim_fps.setRange(0.5, 30)
		self.anim_fps.setDecimals(1)
		self.anim_fps.setValue(1)
		self.anim_fps.setSuffix(tr(' frames per second'))
		f.addRow(tr('A frame per'), info(self.anim_step, HELP['anim_step']))
		f.addRow(tr('Metric of each frame'), info(self.anim_metric, HELP['anim_metric']))
		f.addRow(tr('Speed'), info(self.anim_fps, HELP['anim_fps']))
		colours = Section('Colours', summary=lambda: self.anim_colours.summary())
		self.anim_colours_box = colours
		f.addRow(colours)
		anim_form, f = f, QFormLayout(colours.content)
		self.anim_colours = ColourRange()
		f.addRow(tr('Colour range'), info(self.anim_colours, HELP['anim_colours']))
		self.anim_same = QCheckBox(tr('Same colours in every frame'))
		self.anim_same.setChecked(True)  # so that the frames can be compared (services.timelapse)
		f.addRow('', info(self.anim_same, HELP['anim_same']))
		f = anim_form
		b = QPushButton(tr('Make the animation'))
		b.setToolTip(tr('A GIF with a frame per step of the period, each with its date, in a window (it takes some '
		             'minutes: Earth Engine makes each frame)'))
		b.clicked.connect(self.run_timelapse)
		f.addRow(self.with_parameters(b, 'animation'))
		page.addWidget(box)

		# the analyses of a theme (catalog.THEMES): unfolded in the themes that have them, and with «All the variables»,
		# folded in the others (show_analyses)
		page = self.tab('Fire')
		box = Section('Burn severity of a fire (dNBR, RBR or RdNBR)', open=True)
		self.fire_box = box
		f = QFormLayout(box.content)
		self.fire_form(s, f)
		page.addWidget(box)

		page = self.tab('Export')
		box = Section('Export to Google Drive', open=True)
		self.group_boxes['export_map'] = self.group_boxes['export_series'] = box
		f = QFormLayout(box.content)
		self.resolution = QDoubleSpinBox()
		self.resolution.setRange(0, 100000)
		self.resolution.setSpecialValueText(tr('that of the data'))
		self.resolution.setSuffix(tr(' m'))
		f.addRow(tr('Resolution'), info(self.resolution, HELP['resolution']))
		self.folder = QLineEdit(s.value(SETTINGS + 'folder', 'MonitorEO'))
		f.addRow(tr('Drive folder'), info(self.folder, HELP['folder']))
		row = QHBoxLayout()
		b = QPushButton(tr('Map (GeoTIFF)'))
		b.clicked.connect(self.run_export_image)
		row.addWidget(b)
		b = QPushButton(tr('Series (CSV)'))
		b.clicked.connect(self.run_export_series)
		self.export_series_button = b
		row.addWidget(b)
		row.addWidget(self.parameters_button('export_map', 'export_series'))  # one button for both: less crowded
		f.addRow(row)
		self.export_status = QLabel('')
		self.export_status.setWordWrap(True)
		f.addRow(self.export_status)
		page.addWidget(box)

		self.fire_theme = None  # whether the theme chosen has the burn severity (show_analyses)
		self.theme.currentIndexChanged.connect(lambda i: self.show_analyses())
		self.show_analyses()
		# the options that do not apply to the variable: the other metrics of the SCF, the filters and the dates of the
		# fixed layers (elevation, slope)
		self.variable.currentIndexChanged.connect(self.variable_changed)
		self.where_changed()  # also variable_changed
		self.tab('About').addWidget(self.about_box())
		for lay in self.pages.values():
			lay.addStretch()
		self.wide_list = WideList(self)
		for scroll in self.tab_widgets.values():
			narrow(scroll.widget(), self.wide_list)

		self.group_boxes.update(series=self.series_box, images=self.series_box, trend_table=self.trends_box, trend_map=self.trends_box,
		                        animation=self.animation_box, burn=self.fire_box)
		self.setWidget(body)
		self.region_changed()
		self.follow_titles()
		self.tabs.currentChanged.connect(lambda i: self.refresh_titles())
		self.tabs.currentChanged.connect(lambda i: sync_folds(self.tabs.widget(i)))
		self.refresh_titles()

	def tab(self, title):
		"""A new tab TITLE of the panel, which scrolls: the layout of its groups."""
		body = QWidget()
		lay = QVBoxLayout(body)
		scroll = QScrollArea()
		scroll.setWidgetResizable(True)
		scroll.setWidget(body)
		scroll.setProperty('fold', True)  # hidden by the tabs, not by the panel (shown)
		self.tabs.addTab(scroll, tr(title))  # its key in pages, tab_widgets: in English
		self.pages[title] = lay
		self.tab_widgets[title] = scroll
		return lay

	def shown(self, widget):
		"""Whether the panel shows WIDGET, as isVisibleTo(self) without the folded groups and the tabs not chosen:
		what the panel hides for the region, the variable or the theme chosen is hidden; what is only folded or in
		another tab is not."""
		w = widget
		while w is not None and w is not self:
			if w.isHidden() and not w.property('fold'):
				return False
			w = w.parentWidget()
		return w is self

	def follow_titles(self):
		"""Refresh the titles of the folded groups and the line above the tabs (refresh_titles) when what they
		summarize changes."""
		refresh = lambda *args: self.refresh_titles()  # noqa: E731
		for box in (self.region_kind, self.wdpa, self.admin, self.sea, self.variable, self.step, self.doy_interannual,
		            self.doy_other):
			box.currentIndexChanged.connect(refresh)
		self.layer.layerChanged.connect(refresh)
		self.name_field.fieldChanged.connect(refresh)
		for edit in (self.project, self.country, self.season_start, self.season_end, self.asset_id):
			edit.textChanged.connect(refresh)
		for d in (self.start, self.end, self.other_start, self.other_end):
			d.dateChanged.connect(refresh)
		checks = [self.compare_on, self.season_on, self.cloud_score, self.snow_ndsi, self.topographic, self.harmonize,
		          self.landsat7, self.landsat7_gap, self.landsat7_fill, self.view_zenith, self.common_pixels, self.tide, self.doy,
		          self.trend_alpha, self.trend_fdr, self.map_z, self.map_detrend, self.map_fdr, self.landcover_box] + list(self.filters.values()) + \
			[c['on'] for c in self.where]
		for c in checks:
			c.toggled.connect(refresh)
		self.trend_fdr_q.valueChanged.connect(refresh)
		self.trend_min_years.valueChanged.connect(refresh)
		for w in (self.change_segments, self.change_recovery, self.change_pval):
			w.valueChanged.connect(refresh)
		self.map_fdr_q.valueChanged.connect(refresh)
		self.view_zenith_degrees.valueChanged.connect(refresh)
		for c in self.where:
			c['variable'].currentIndexChanged.connect(refresh)
		for r in (self.trend_colours, self.map_colours, self.anim_colours):
			for w in (r.low, r.high):
				w.valueChanged.connect(refresh)
			for w in (r.vmin, r.vmax):
				w.textChanged.connect(refresh)

	def refresh_titles(self):
		"""The titles of the folded groups, with what is chosen in them, and above the tabs other than Data what the
		analyses use."""
		if not hasattr(self, 'tabs'):
			return
		for box in self.findChildren(Section):
			box.refresh()
		data = self.tabs.currentWidget() is self.tabs.widget(0)
		parts = [] if data else [self.region_summary(), self.variable_summary(), self.pixel_summary()]
		text = ' · '.join(p for p in parts if p)
		self.context.setText(text)
		self.context.setVisible(bool(text))

	def region_summary(self):
		"""The region chosen, in a few words (the title of the folded group Region and the line above the tabs)."""
		kind = self.region_kind.currentData()
		name = {'layer': lambda: self.layer.currentText(),
		        'wdpa': lambda: wdpa_summary(self.wdpa_areas) or self.wdpa.currentText(),
		        'admin': lambda: ', '.join(admin_name(text) for text, _ in self.admin_units) or self.admin.currentText(), 'sea': lambda: self.sea.currentText(),
		        'country': lambda: self.country.text().strip(), 'effis': lambda: self.effis.currentText(),
		        'ems': lambda: self.ems_code.text().strip().upper()}.get(kind, lambda: '')()
		return name or self.region_kind.currentText() or tr('no region chosen')

	def variable_summary(self):
		"""The variable and its period (or the ID of the data of Earth Engine), in a few words."""
		v = self.variable.currentData() or {}
		name = self.variable.itemText(self.variable.currentIndex()) if self.variable_field.isVisibleTo(self.variable_box.content) or \
			not self.asset_id.text().strip() else self.asset_id.text().strip()
		if v.get('static'):
			return name
		period = f"{self.start.date().toString('yyyy-MM-dd')} to {self.end.date().toString('yyyy-MM-dd')}"
		return ', '.join(x for x in (name, period) if x)

	def pixel_summary(self):
		"""What the pixel filters leave out besides the default filters: the filters unchecked, the land cover mask
		and the conditions where."""
		parts = []
		off = [k for k, c in self.filters.items() if c.isEnabled() and not c.isChecked()]
		if off:
			parts.append('without the filter of ' + ', '.join(off))
		if self.filters['water'].isChecked() and getattr(self, 'water_mode', None) and \
				self.water_mode.currentData() == 'permanent':
			parts.append('permanent water')
		if self.landcover_box.isChecked():
			parts.append('land cover mask')
		for c in self.where:
			if c['on'].isChecked():
				parts.append('where ' + (c['variable'].currentData() or {}).get('variable', ''))
		if self.topographic.isEnabled() and self.topographic.isChecked():
			parts.append('topographic correction')
		if self.harmonize.isEnabled() and not self.harmonize.isChecked():  # on by default: only when off
			parts.append('Landsat 5 and 7 not harmonized')
		if self.landsat7.isEnabled() and self.landsat7.isChecked():
			parts.append('Landsat 7 of 2011-11-18 to 2013-03-17' if self.landsat7_gap.isChecked() else
			             'Landsat 7 in the steps with few images' if self.landsat7_fill.isChecked() else 'Landsat 7 after 2003')
		if self.view_zenith.isEnabled():  # the daily surface reflectance of MODIS: when not the default
			if not self.view_zenith.isChecked():
				parts.append('any view zenith angle')
			elif self.view_zenith_degrees.value() != sensors.VIEW_ZENITH_DEFAULT:
				parts.append(f'view zenith angle up to {self.view_zenith_degrees.value():g}°')
		return ', '.join(parts)

	def chart_summary(self):
		"""The options of the chart of the series that are not the default ones."""
		parts = []
		if self.doy.isChecked() and self.doy.isEnabled():
			parts.append('a line per year')
		if self.doy_interannual.isEnabled() and self.doy_interannual.currentData():
			parts.append(self.doy_interannual.currentText())
		if self.doy_other.isEnabled() and self.doy_other.currentData():
			parts.append('right axis ' + self.doy_other.currentText())
		return ', '.join(parts)

	def fire_form(self, s, f):
		"""The fields of the group «Burn severity of a fire» in its form F (with the settings S)."""
		# first the index, as its sensors depend on it (MODIS only for the RdNBR)
		self.fire_index = combo(FIRE_INDICES, 'dNBR')
		for i, (_, value) in enumerate(FIRE_INDICES):
			self.fire_index.setItemData(i, FIRE_TIPS[value], Qt.ItemDataRole.ToolTipRole)
		f.addRow(tr('Index'), info(self.fire_index, HELP['fire_index']))
		self.fire_sensor = QComboBox()
		self.fill_fire_sensors(s.value(SETTINGS + 'fire_sensor', 'Sentinel-2'))
		self.fire_index.currentIndexChanged.connect(lambda i: self.fill_fire_sensors())
		f.addRow(tr('Sensor'), info(self.fire_sensor, HELP['fire_sensor']))
		self.fire_dates = {}
		for when, label in (('before', 'Before the fire'), ('after', 'After the fire')):
			row = QHBoxLayout()
			for i, key in enumerate((f'{when}_start', f'{when}_end')):
				d = QDateEdit(QDate.fromString(s.value(SETTINGS + 'fire_' + key, FIRE_DATES[key]), 'yyyy-MM-dd'))
				d.setCalendarPopup(True)
				d.setDisplayFormat('yyyy-MM-dd')
				self.fire_dates[key] = d
				if i:
					row.addWidget(QLabel(tr('to')))
				row.addWidget(d)
			f.addRow(label, info(row, HELP['fire_' + when]))
		# the metric of the images of each period, and the season of each year in both (services.burn_severity)
		self.fire_metric = combo(FIRE_METRICS, 'median')
		f.addRow(tr('Metric of the images'), info(self.fire_metric, HELP['fire_metric']))
		self.fire_season_on = QCheckBox(tr('only'))
		self.fire_season_start, self.fire_season_end = QLineEdit('06-01'), QLineEdit('09-30')
		row = QHBoxLayout()
		row.addWidget(self.fire_season_on)
		for i, w in enumerate((self.fire_season_start, self.fire_season_end)):
			w.setMaximumWidth(60)
			w.setPlaceholderText(tr('MM-DD'))
			if i:
				row.addWidget(QLabel(tr('to')))
			row.addWidget(w)
		row.addWidget(QLabel(tr('of each year')))
		row.addStretch()
		f.addRow(tr('Season'), info(row, HELP['fire_season']))
		# the perimeter of the burned area: its polygons, a layer to choose as the region of other analyses
		self.fire_perimeter = QCheckBox(tr('polygons of the burned area'))
		self.fire_perimeter.setChecked(s.value(SETTINGS + 'fire_perimeter', 'true') == 'true')
		f.addRow(tr('Perimeter'), info(self.fire_perimeter, HELP['fire_perimeter']))
		row = QHBoxLayout()
		self.fire_burned_min = QLineEdit()  # empty: the value of the classes of the index (none for the RBR)
		self.fire_burned_min.setToolTip(tr('The index from which a pixel is burned; empty: that of its classes'))
		row.addWidget(self.fire_burned_min, 1)
		row.addWidget(QLabel(tr('smallest')))
		self.fire_min_ha = QDoubleSpinBox()
		self.fire_min_ha.setRange(0, 100000)
		self.fire_min_ha.setDecimals(2)
		self.fire_min_ha.setValue(fire.PERIMETER_MIN_HA)
		self.fire_min_ha.setSuffix(tr(' ha'))
		self.fire_min_ha.setToolTip(tr('Burned patches of less than this are left out, and unburned islands of less than '
		                            'this inside them filled; 0: every pixel'))
		row.addWidget(self.fire_min_ha)
		f.addRow(tr('Burned from'), info(row, HELP['fire_perimeter']))
		row = QHBoxLayout()  # only the fire in a large region: the largest patch, or that nearest to a point
		self.fire_keep = combo(FIRE_KEEP, 'all')
		row.addWidget(self.fire_keep, 1)
		self.fire_seed = QLineEdit()
		self.fire_seed.setPlaceholderText(tr('lon, lat'))
		self.fire_seed.setToolTip(tr('A point in the fire, in degrees (WGS 84): longitude, latitude'))
		row.addWidget(self.fire_seed, 1)
		f.addRow(tr('Keep'), info(row, HELP['fire_keep']))
		self.fire_keep.currentIndexChanged.connect(lambda i: self.perimeter_changed())
		# the offset of the dNBR: the median dNBR of unburned land near the fire (a layer of polygons), subtracted
		self.fire_offset = QgsMapLayerComboBox()
		self.fire_offset.setFilters(Qgis.LayerFilter.PolygonLayer)
		self.fire_offset.setAllowEmptyLayer(True, 'none')
		self.fire_offset.setLayer(None)
		f.addRow(tr('Offset region'), info(self.fire_offset, HELP['fire_offset']))
		self.fire_perimeter.toggled.connect(lambda on: self.perimeter_changed())
		self.fire_index.currentIndexChanged.connect(lambda i: self.perimeter_changed())
		self.perimeter_changed()
		b = QPushButton(tr('Compute the severity'))
		b.setToolTip(tr('Hectares of each class of the USGS (dNBR) or of Miller & Thode 2007 (RdNBR, also its statistics), '
		             'or statistics of the RBR, over each feature of the region, in a window, and a temporary GeoTIFF '
		             'with its colours (queryable with the Identify Features tool)'))
		b.clicked.connect(self.run_burn)
		f.addRow(self.with_parameters(b, 'burn'))


	def data_block(self, s):
		"""The options of the data of Earth Engine outside the catalog, shown in their themes instead of the list
		Variable (with the settings S): the theme and the dataset of the GEE Community Catalog (only in its theme), the
		ID of an image or a collection of images with the button Read (services.describe_asset), its band, how it is
		used (images with dates or a fixed image), the scale, offset and unit of its values, and what its record says.
		Their values reach the list Variable as an entry of it (custom_entry), so that the panel greys out what does
		not apply to them as it does for the variables of the catalog."""
		self.asset_info = None  # what services.describe_asset said of the last ID read
		self.community_records = {}  # the records of the datasets listed, by ID
		self.data_row = QWidget()
		form = QFormLayout(self.data_row)
		form.setContentsMargins(0, 0, 0, 0)
		self.community_row = QWidget()  # the GEE Community Catalog: from the copy of its index (no Earth Engine)
		cf = QFormLayout(self.community_row)
		cf.setContentsMargins(0, 0, 0, 0)
		self.community_theme = QComboBox()
		for t in services.community_themes('en'):
			self.community_theme.addItem(f"{t['name']} ({t['datasets']})", t['theme'])
		self.community_theme.setCurrentIndex(max(0, self.community_theme.findData(
			s.value(SETTINGS + 'community_theme', ''))))
		cf.addRow(tr('Theme of the catalog'), info(self.community_theme, HELP['community_theme']))
		self.community_dataset = QComboBox()
		self.community_dataset.setPlaceholderText(tr('choose the dataset'))  # as the Earth Engine app
		self.community_dataset.activated.connect(self.dataset_chosen)  # only a choice of the user reads it
		cf.addRow(tr('Dataset'), info(self.community_dataset, HELP['community_dataset']))
		self.fill_datasets()
		self.community_theme.currentIndexChanged.connect(lambda i: self.fill_datasets())
		form.addRow(self.community_row)
		self.search_row = QWidget()  # the Earth Engine data catalog: from the copy of its index (no Earth Engine)
		sf = QFormLayout(self.search_row)
		sf.setContentsMargins(0, 0, 0, 0)
		self.catalog_text = QLineEdit()
		self.catalog_text.setPlaceholderText(tr('words in English, e.g. snow cover, soil moisture'))
		self.catalog_text.returnPressed.connect(self.search_catalog)
		row = QHBoxLayout()
		row.addWidget(self.catalog_text, 1)
		b = QPushButton(tr('Search'))
		b.setToolTip(tr('Searches the Earth Engine data catalog (the copy of its index in MonitorEO: without Earth '
		             'Engine): the collections with data in the period, the images (fixed) of any date, over the map '
		             'view when it is the region'))
		b.clicked.connect(lambda checked=False: self.search_catalog())
		row.addWidget(b)
		sf.addRow(tr('Search the catalog'), info(row, HELP['catalog_search']))
		self.catalog_found = QComboBox()
		self.catalog_found.setPlaceholderText(tr('search first'))
		self.catalog_found.activated.connect(self.catalog_chosen)
		sf.addRow(tr('Dataset'), self.catalog_found)
		form.addRow(self.search_row)
		self.asset_id = QLineEdit(s.value(SETTINGS + 'asset', ''))
		self.asset_id.setPlaceholderText(tr('e.g. IDAHO_EPSCOR/TERRACLIMATE or projects/sat-io/open-datasets/FABDEM'))
		self.asset_id.returnPressed.connect(self.read_asset)
		row = QHBoxLayout()
		row.addWidget(self.asset_id, 1)
		b = QPushButton(tr('Read'))
		b.setToolTip(tr('Reads in Earth Engine what this ID is (an image or a collection of images) and its bands; for the '
		             'Earth Engine data catalog, also their units, scale and offset, its licence and how to cite it'))
		b.clicked.connect(lambda checked=False: self.read_asset())
		row.addWidget(b)
		form.addRow(tr('Earth Engine ID'), info(row, lambda: data_help(self.variable.currentData(), self.described())))
		self.asset_band = QComboBox()  # the bands read, or one written
		self.asset_band.setEditable(True)
		self.asset_band.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
		self.asset_band.setEditText(s.value(SETTINGS + 'asset_band', ''))
		self.asset_band.lineEdit().setPlaceholderText(tr('press Read, or write it'))
		self.band_field = QWidget()  # one band (or several written with commas, before Read), hidden with the list
		row = info(self.asset_band, HELP['asset_band'])
		row.setContentsMargins(0, 0, 0, 0)
		self.band_field.setLayout(row)
		form.addRow(tr('Band'), self.band_field)
		self.band_label = form.labelForField(self.band_field)
		# one band, or several combined on each pixel (their sum or mean: band_reducer of monitoreo.variable)
		reducer = s.value(SETTINGS + 'band_reducer', '')
		self.band_reducer = combo(REDUCERS, reducer if reducer in dict(REDUCERS).values() else '')
		form.addRow(tr('Combine bands'), info(self.band_reducer, HELP['band_reducer']))
		self.asset_bands = QgsCheckableComboBox()  # the bands read, checked to be combined
		self.asset_bands.setDefaultText(tr('check two or more bands'))
		self.saved_bands = [b for b in str(s.value(SETTINGS + 'asset_bands', '') or '').split(',') if b]  # until Read
		self.filling_bands = False  # while the bands read are listed
		self.bands_field = QWidget()
		row = info(self.asset_bands, HELP['asset_bands'])
		row.setContentsMargins(0, 0, 0, 0)
		self.bands_field.setLayout(row)
		form.addRow(tr('Bands'), self.bands_field)
		self.bands_label = form.labelForField(self.bands_field)
		self.bands_note = QLabel()  # the bands checked that differ in pixel size, unit, scale or offset
		self.bands_note.setWordWrap(True)
		self.bands_note.setStyleSheet(f'font-size: 11px; color: {theme.warning()};')  # light or dark theme
		form.addRow(self.bands_note)
		use = s.value(SETTINGS + 'asset_use', 'collection')
		self.asset_use = combo(USES, use if use in dict(USES).values() else 'collection')
		form.addRow(tr('Use as'), info(self.asset_use, HELP['asset_use']))
		self.band_scale = QLineEdit(s.value(SETTINGS + 'band_scale', ''))
		self.band_scale.setPlaceholderText(tr('1: the values as stored'))
		form.addRow(tr('Band scale'), info(self.band_scale, HELP['band_scale']))
		self.band_offset = QLineEdit(s.value(SETTINGS + 'band_offset', ''))
		self.band_offset.setPlaceholderText('0')
		form.addRow(tr('Band offset'), info(self.band_offset, HELP['band_offset']))
		self.asset_unit = QLineEdit(s.value(SETTINGS + 'asset_unit', ''))
		self.asset_unit.setPlaceholderText(tr('e.g. mm, degC, kg m-2, mm day-1 or 1 (dimensionless)'))
		form.addRow(tr('Unit (UDUNITS)'), info(self.asset_unit, HELP['asset_unit']))
		self.asset_label = QLabel(READ_HINT)  # title, source, licence and page of the data read
		self.asset_label.setWordWrap(True)
		self.asset_label.setOpenExternalLinks(True)
		note_style(self.asset_label)
		form.addRow(self.asset_label)
		# connected once filled: every change reaches the entry of the list Variable
		self.asset_id.textEdited.connect(lambda text: self.asset_edited())
		self.asset_id.textChanged.connect(lambda text: self.custom_changed())
		self.asset_band.currentIndexChanged.connect(lambda i: self.band_changed())
		self.asset_band.currentTextChanged.connect(lambda text: self.custom_changed())
		self.band_reducer.currentIndexChanged.connect(lambda i: self.reducer_changed())
		# each band checked or unchecked, at once (checkedItemsChanged only comes when its list closes)
		model = self.asset_bands.model()
		checked = getattr(model, 'itemCheckStateChanged', None) or self.asset_bands.checkedItemsChanged
		checked.connect(lambda *args: self.bands_checked())
		self.show_bands()
		self.asset_use.currentIndexChanged.connect(lambda i: self.custom_changed())
		for w in (self.band_scale, self.band_offset, self.asset_unit):
			w.textChanged.connect(lambda text: self.custom_changed())
		return self.data_row

	def sync_fields(self):
		"""The fields of the layer chosen in the list Name, with its field name chosen, if it has one (as the files of the
		other tools: areas.names_field)."""
		layer = self.layer.currentLayer()
		if self.name_field.layer() is not layer:
			self.name_field.setLayer(layer)
			names = [f.name() for f in layer.fields()] if layer is not None else []
			self.name_field.setField(areas.names_field(names) or '')

	def region_changed(self):
		kind = self.region_kind.currentData()
		self.layer_row.setVisible(kind == 'layer')
		for widgets, shown in (((self.wdpa_row, self.wdpa_field, self.wdpa_label), kind == 'wdpa'),
		                       ((self.admin_row, self.admin_field, self.admin_label), kind == 'admin'),
		                       ((self.sea_row, self.sea, self.sea_label), kind == 'sea'),
		                       ((self.effis_row, self.effis_ids, self.effis, self.effis_label), kind == 'effis'),
		                       ((self.ems_row, self.ems_product, self.ems_label), kind == 'ems'),
		                       ((self.country_field, self.country_label), kind == 'country')):
			for w in widgets:
				if w is not None:
					w.setVisible(shown)

	def message(self, text, lvl='Info', duration=6):
		"""TEXT in the message bar; an error (LVL Critical) goes to the log of the plugin too, with the button "Send
		the logs" (sendlogs)."""
		bar = self.iface.messageBar()
		logged, text = text, tr(text)  # shown in the language of the interface (i18n), logged in English
		if lvl != 'Critical':
			if '<br>' not in text:
				bar.pushMessage('MonitorEO', text, level=level(lvl), duration=duration)
				return
			item = bar.createMessage('MonitorEO', text)  # several lines (warned_text), all of them seen
			show_lines(item, bar.width())
			bar.pushWidget(item, level(lvl), duration)
			return
		sendlogs.write({'error': logged})
		from monitoreo import about
		item = bar.createMessage('MonitorEO', text)
		button = QPushButton(about.LOGS[lang()]['button'])
		button.setToolTip(about.LOGS[lang()]['menu'])
		button.clicked.connect(lambda checked=False, t=logged: self.send_logs(t))
		item.layout().addWidget(button)
		bar.pushWidget(item, level(lvl), duration)

	def send_logs(self, error=''):
		"""The window "Send the logs" (sendlogs.LogsDialog), with the error ERROR to start the description with."""
		self.logs_dialog = sendlogs.LogsDialog(self, plugin_version(), self.project.text(), error,
		                                       on_sent=lambda text: self.message(text, 'Success', 10))
		self.logs_dialog.show()

	def version_label(self):
		"""The version of the plugin and the date of its release (that of the package monitoreo it carries, released
		with it), e.g. «MonitorEO 0.3.31 · released 2026-11-13»."""
		import monitoreo
		released = plugin_released()  # without a date (a package older than it): the version alone
		label = QLabel(f'MonitorEO {plugin_version()}' + (f' · released {released}' if released else ''))
		label.setToolTip(f'QGIS plugin {plugin_version()}, with the package monitoreo {monitoreo.__version__}' +
		                 (f', released on {released}' if released else ''))
		note_style(label)
		self.version_text = label.text()
		return label

	def feedback_button(self):
		"""The button to suggest a change or report an error: an issue of GitHub or the anonymous form, filled with
		the plugin and its version (see monitoreo.about.feedback), or "Send the logs" of the plugin (send_logs)."""
		from monitoreo import __version__, about
		texts = about.FEEDBACK[lang()]
		links = about.feedback('qgis', f'{plugin_version()} (monitoreo {__version__})')
		button = QToolButton()
		button.setText(texts['button'])
		button.setToolTip(tr('Opens a new issue of GitHub, or the anonymous form, in the browser'))
		button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
		menu = QMenu(button)
		for key in ('issue', 'form'):
			action = menu.addAction(texts[key])
			action.triggered.connect(lambda checked=False, url=links[key]: QDesktopServices.openUrl(QUrl(url)))
		menu.addSeparator()  # the log of the plugin, with the anonymous form (sendlogs)
		action = menu.addAction(about.LOGS[lang()]['menu'])
		action.triggered.connect(lambda checked=False: self.send_logs())
		button.setMenu(menu)
		self.feedback_links = links
		return button

	def about_box(self):
		"""What MonitorEO-OBSNEV is, who funds it and how to cite it, with the logos of the institutions and projects."""
		from monitoreo import about
		box = QGroupBox(tr('About MonitorEO'))
		lay = QVBoxLayout(box)
		for path in about.about(lang())['logos']:
			logo = QLabel()
			logo.setPixmap(QPixmap(path).scaled(330, 48, Qt.AspectRatioMode.KeepAspectRatio,
			                                    Qt.TransformationMode.SmoothTransformation))
			logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
			lay.addWidget(logo)
		doi = f'https://doi.org/{about.DOI}'
		gee = 'https://doi.org/10.1016/j.rse.2017.06.031'
		for text in (about.DESCRIPTION[lang()], about.ACKNOWLEDGEMENTS[lang()],
		             f"<b>{about.HOW_TO_CITE[lang()]}:</b> " + about.CITATION.replace(doi, f'<a href="{doi}">{doi}</a>'),
		             f"{about.CITE_ALSO[lang()]}: " + about.EARTH_ENGINE.replace(gee, f'<a href="{gee}">{gee}</a>'),
		             disclaimer_html(),
		             f'<a href="{MANUAL}">Manual</a> · <a href="{about.REPOSITORY}">Code</a>'):
			label = QLabel(text)
			label.setWordWrap(True)
			label.setOpenExternalLinks(True)
			note_style(label)
			lay.addWidget(label)
		return box

	def project_layers_changed(self, *args):
		self.sync_fields()

	def stop(self):
		self.timer.stop()
		for signal in self.project_signals:
			try:
				signal.disconnect(self.project_layers_changed)
			except (TypeError, RuntimeError):  # already disconnected
				pass

	# Parameters of the analyses (monitoreo.parameters) ------------------------------------------------------------

	def apply_button(self):
		"""The button that fills the panel with the parameters of an analysis: pasted, or opened from a JSON file."""
		button = QToolButton()
		button.setText(tr('Apply parameters'))
		button.setToolTip(tr('Fill the panel with the parameters of an analysis (JSON), copied or saved here or in Python, '
		                  'R, the command line, the MCP server or the Earth Engine app, without computing it'))
		button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
		menu = QMenu(button)
		menu.addAction(tr('Paste parameters')).triggered.connect(lambda checked=False: self.paste_parameters())
		menu.addAction(tr('Open parameters…')).triggered.connect(lambda checked=False: self.open_parameters())
		button.setMenu(menu)
		self.apply_menu = menu
		return button

	def parameters_button(self, *keys):
		"""The small button Parameters of the analyses KEYS of the panel (see PANEL): Copy parameters and Save
		parameters… of each, from the arguments that its button computes with."""
		button = QToolButton()
		button.setText(tr('Parameters'))
		what = ' and '.join(PANEL[k][1].split(' (')[0] for k in keys)
		button.setToolTip(f'Copy or save the parameters of {what} (JSON), as its button computes it, to repeat it here '
		                  '(Apply parameters) or in Python, R, the command line, the MCP server or the Earth Engine app')
		button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
		menu = QMenu(button)
		for key in keys:
			name = '' if len(keys) == 1 else f" of {PANEL[key][1].split(' (')[0]}"
			menu.addAction(f'Copy parameters{name}').triggered.connect(
				lambda checked=False, k=key: self.copy_parameters(k))
			menu.addAction(f'Save parameters{name}…').triggered.connect(
				lambda checked=False, k=key: self.save_parameters(k))
		button.setMenu(menu)
		button.setObjectName('parameters_' + '_'.join(keys))
		return button

	def with_parameters(self, button, key):
		"""A row with BUTTON, the button of the analysis KEY, and its button Parameters."""
		row = QHBoxLayout()
		row.addWidget(button, 1)
		row.addWidget(self.parameters_button(key))
		return row

	def call_of(self, key, **kw):
		"""The parameters of the analysis KEY of the panel (see PANEL): (its function of monitoreo.services, its
		arguments without its outputs), or None, with a message, if the fields are not valid."""
		try:
			return getattr(self, PANEL[key][0])(**kw)
		except Exception as e:
			self.message(str(e), 'Warning')
			return None

	def copy_parameters(self, key):
		"""Copy the parameters of the analysis KEY of the panel (JSON, see monitoreo.parameters) to the clipboard."""
		call = self.call_of(key)
		if call:
			QApplication.clipboard().setText(parameters_text(parameters.make(*call)))
			self.message(f'Parameters of {PANEL[key][1].split(" (")[0]} ({call[0]}) copied: Apply parameters → Paste '
			             'parameters fills the panel with them, and the other tools of MonitorEO take them', 'Success')

	def save_parameters(self, key):
		"""Save the parameters of the analysis KEY of the panel to a JSON file chosen by the user."""
		call = self.call_of(key)
		if not call:
			return
		path, _ = QFileDialog.getSaveFileName(self, tr('Save parameters'), call[0] + parameters.SUFFIX,
		                                      'Parameters (*.json)')
		if path:
			parameters.save(*call, path)
			self.message(f'Parameters of {call[0]} saved: {path}', 'Success', 10)

	def paste_parameters(self):
		"""Fill the panel with the parameters in the clipboard (see apply_parameters)."""
		text = QApplication.clipboard().text().strip()
		if not text:
			self.message('The clipboard has no parameters: copy those of an analysis first (Parameters → Copy '
			             'parameters, its window, or another tool of MonitorEO)', 'Warning')
			return
		self.apply_parameters(text)

	def open_parameters(self):
		"""Fill the panel with the parameters of a JSON file chosen by the user (see apply_parameters)."""
		path, _ = QFileDialog.getOpenFileName(self, tr('Open parameters'), '', 'Parameters (*.json);;All files (*)')
		if path:
			self.apply_parameters(path)

	def apply_parameters(self, source):
		"""Fill the fields of the panel with the parameters SOURCE (a dictionary, a JSON text or the path of a JSON file:
		see monitoreo.parameters), without computing anything, and bring the group of their analysis into view. A
		message that stays tells what was not applied, with the reason: those that parameters.check leaves out (not
		parameters of the analysis in this version, a variable that is not in the catalog) and those that the panel
		has no field or value for (a region or an option it does not have, a value that its list does not have, an
		option greyed out for the variable). Returns those, or None if SOURCE is not parameters of an analysis."""
		try:
			checked = parameters.check(source)
			key, fields, reports = panel_fields(checked['analysis'], checked['parameters'])
		except Exception as e:  # not JSON, no analysis...
			self.message(f'Parameters not applied: {e}', 'Critical', 15)
			return None
		self.applied = []
		if key == 'burn':  # the parameters give no layer: no Offset region (none is the default of the services)
			self.fire_offset.setLayer(None)
		for name in FIELDS:
			f = fields.get(name)
			if f is None:
				continue
			try:
				if name in COMBOS:
					reports += self.choose(getattr(self, name), f['value'], f['name'], f['given'])
				else:
					reports += getattr(self, 'put_' + name)(f['value'], f['given'], f['name']) or []
			except Exception as e:  # a value the field cannot take
				reports.append(missing(f['name'], f['value'], str(e)))
		if any(r['name'] == 'region' for r in reports):  # not the region that was there before, which is another one
			self.clear_region()
			self.applied.append('the region is now empty, choose one')
		reports = list(checked['not_applied']) + reports
		self.show_group(key)
		what, button = PANEL[key][1].split(' (')[0], PANEL[key][2]
		text = f"Parameters of {checked['analysis']} applied to {what}: press {button} to compute it" + \
			''.join(f'; {x}' for x in self.applied) + (f". {checked['note']}" if checked.get('note') else '')
		if reports:
			self.message(f'{text}. Not applied: {parameters.text(reports)}', 'Warning', 0)
		else:
			self.message(text, 'Success', 10)
		return reports

	def show_group(self, key):
		"""Bring the group of the analysis KEY into view, with its title in colour for some seconds."""
		box = self.group_boxes.get(key)
		if box is None:
			return
		for i in range(self.tabs.count()):  # first its tab: a group folded or unfolded while hidden only records it
			scroll = self.tabs.widget(i)
			if scroll.isAncestorOf(box):
				self.tabs.setCurrentIndex(i)
				box.setCollapsed(False)  # unfolded, as the section of its button in the Earth Engine app
				sync_folds(scroll)
				QTimer.singleShot(0, lambda: scroll.ensureWidgetVisible(box, 0, 0))  # once laid out
		# the colour of its title only (not of the groups in it), added to the style that QGIS gives the folded groups
		# (the room of their arrow) when they are first shown, perhaps after this: only the rule of the colour goes away
		if not box.objectName():
			box.setObjectName(f'monitoreo_{key}')
		rule = f' QGroupBox#{box.objectName()}::title {{ color: {theme.alert()}; }}'
		box.setStyleSheet(box.styleSheet().replace(rule, '') + rule)
		timer = box.findChild(QTimer, 'colour')  # one for each group, started again by a second time
		if timer is None:
			timer = QTimer(box)  # deleted with the group
			timer.setObjectName('colour')
			timer.setSingleShot(True)
			timer.timeout.connect(lambda: box.setStyleSheet(box.styleSheet().replace(rule, '')))
		timer.start(4000)

	def choose(self, box, value, name, given=True):
		"""Choose in the list BOX the item of VALUE (that of the parameter NAME): the reports if it cannot (not in the
		list, or greyed out for the variable, as its tooltip says); not those of a value not GIVEN (a default)."""
		i = item_index(box, value)
		if i < 0:
			listed = ', '.join(str(box.itemData(j)) for j in range(box.count()))
			return [missing(name, value, f'not in its list in the panel: {listed}')] if given else []
		if i != box.currentIndex():
			if not box.isEnabled() or not item_enabled(box, i):  # the list or only this item (SMOD: each month)
				return [missing(name, value, box.toolTip() or 'greyed out in the panel')] if given else []
			box.setCurrentIndex(i)
		return []

	def put_variable(self, value, given, name):
		"""The variable of the catalog VALUE (its entry of services.list_variables) or the data of Earth Engine by
		their ID ({'custom': True, ...}, see panel_fields): its theme and its entry of the list Variable."""
		if value.get('custom'):
			return self.put_data(value)

		def same(v):
			return bool(v) and all(v.get(k) == value.get(k) for k in ('variable', 'sensor', 'collection', 'ref'))

		if item_index(self.variable, test=same) < 0:  # another theme: that of the variable
			theme = (catalog.theme_of(value['variable']) or {}).get('key')
			self.theme.setCurrentIndex(item_index(self.theme, theme))
		i = item_index(self.variable, test=same)
		if i < 0:
			return [missing(name, value['variable'], 'not in the list Variable of the panel')]
		self.variable.setCurrentIndex(i)
		return []

	def put_data(self, value):
		"""The data of Earth Engine by their ID VALUE (see panel_fields): their theme, ID, use, band (or bands
		combined), scale, offset and unit, without reading them (Read lists their bands)."""
		if self.theme.currentData() not in self.data_themes:
			self.theme.setCurrentIndex(item_index(self.theme, next(k for k, d in self.data_themes.items()
			                                                       if d == 'earth_engine')))
		bands, reducer = value['bands'], value['band_reducer']
		self.asset_id.setText(value['asset'])
		self.asset_edited()
		self.asset_info = None
		self.filling_bands = True
		self.asset_bands.clear()  # those of another ID: Read lists its own
		self.filling_bands = False
		self.saved_bands = list(bands) if reducer else []
		self.asset_band.clear()
		self.asset_band.setEditText(', '.join(bands))
		self.first_band = None
		self.band_reducer.setCurrentIndex(item_index(self.band_reducer, reducer))
		self.asset_use.setCurrentIndex(item_index(self.asset_use, value['use']))
		self.band_scale.setText(number(value.get('band_scale')))
		self.band_offset.setText(number(value.get('band_offset')))
		self.asset_unit.setText(value.get('unit') or '')
		self.show_bands()
		self.custom_changed()
		return []

	def put_region(self, value, given, name):
		"""The region of the panel of kind and value VALUE (see region_kind): a layer of the project (the layer chosen,
		if it gives the same polygons, or a temporary one), the map extent (or a temporary layer of its rectangle, if
		the window of the map has another shape) or its center (zoomed to them), the
		protected area or administrative unit by its ID (added to its list, without searching: Search gives its name)
		or the country."""
		kind, v = value
		canvas = self.iface.mapCanvas()
		wgs84 = QgsCoordinateReferenceSystem('EPSG:4326')
		tr = QgsCoordinateTransform(wgs84, canvas.mapSettings().destinationCrs(), QgsProject.instance())
		out = []
		if kind == 'layer':
			out = self.region_layer(*v)
		elif kind == 'file':
			out = self.file_layer(*v)
		elif kind == 'wdpa':
			added = []
			for i in v if isinstance(v, list) else [v]:
				self.add_choice(self.wdpa, i, f'WDPA {i} (from the parameters: Search gives its name)')
				added.append((self.wdpa.currentText(), i))
			self.set_wdpa_areas(added if len(added) > 1 else [])
		elif kind == 'admin':
			self.admin_level.setCurrentIndex(item_index(self.admin_level, v[0]))
			units = []
			for code in v[1] if isinstance(v[1], list) else [v[1]]:
				text = (f'{municipalities.label(code)} · INE {code}' if v[0] == municipalities.LEVEL else  # its name: the index
				        f'GAUL {code}, level {v[0]} (from the parameters: Search gives its name)')
				self.add_choice(self.admin, (v[0], code), text,
				                test=lambda d, code=code: d is not None and tuple(d) == (v[0], code))
				units.append((self.admin.currentText(), (v[0], code)))
			self.set_admin_units(units if len(units) > 1 else [])
		elif kind == 'country':
			self.country.setText(v)
		elif kind == 'sea':  # its name: the index of the package
			self.add_choice(self.sea, v, f'{seas.name_of(v)} (MRGID {v})')
		elif kind == 'effis':  # one burnt area, or several as one entry of the list
			ids = v if isinstance(v, list) else [v]
			self.effis_ids.clear()
			self.add_choice(self.effis, v, f"EFFIS {', '.join(map(str, ids))} (from the parameters: Search lists them)")
		elif kind == 'ems':
			self.ems_code.setText(v['code'])
			self.ems_aoi.setText('' if v['aoi'] is None else str(v['aoi']))
			self.ems_monitoring.setText('' if v['monitoring'] is None else str(v['monitoring']))
			self.ems_product.setCurrentIndex(max(0, self.ems_product.findData(v['product'])))
		elif kind == 'extent':
			canvas.setExtent(tr.transformBoundingBox(QgsRectangle(*v)))
		else:
			if kind == 'biome' and v['within']:
				canvas.setExtent(tr.transformBoundingBox(QgsRectangle(*v['within'])))
			at = v['at'] if kind == 'biome' else v
			canvas.setCenter(tr.transform(QgsPointXY(*at)))
		canvas.refresh()
		self.region_kind.setCurrentIndex(item_index(self.region_kind, kind))
		if kind in ('extent', 'ecoregion', 'island', 'biome', 'sea_point'):  # what the map gives: its shape may change
			got = self.region()
			if kind == 'extent':  # the map keeps the shape of its window: another rectangle is a temporary layer of it
				if any(abs(a - b) > 1e-6 for a, b in zip(v, got['bbox'])):
					out += self.region_layer(boxes_layer({EXTENT_NAME: v}))
					self.region_kind.setCurrentIndex(item_index(self.region_kind, 'layer'))
				pairs = []
			elif kind == 'biome':
				pairs = [('region.biome_at', v['at'], got['biome_at'], 'the panel takes the biome at the center of '
				          'the map, now {}'),
				         ('region.within', v['within'], got['within']['bbox'], 'the panel takes the part of the biome '
				          'in the map extent, now {}')]
			else:
				key = CENTER_KEYS[kind]
				pairs = [(f'region.{key}', v, got[key], 'the panel takes the point at the center of the map, now {}')]
			for key, want, have, reason in pairs:
				if not want or any(abs(a - b) > 1e-6 for a, b in zip(want, have)):
					out.append(missing(key, want, reason.format([round(x, 6) for x in have])))
		return out

	def clear_region(self):
		"""No region chosen, when that of some parameters could not be applied: the analyses ask for one (region), instead of
		computing over the one that the panel had."""
		self.region_kind.setPlaceholderText(tr('choose the region'))
		self.region_kind.setCurrentIndex(-1)

	def add_choice(self, box, value, label, test=None):
		"""Choose VALUE in the list BOX, added to it with LABEL if it has not got it."""
		i = item_index(box, value, test)
		if i < 0:
			box.addItem(label, value)
			i = box.count() - 1
		box.setCurrentIndex(i)

	def region_layer(self, fc, name_field=None):
		"""Choose in Region → Layer the polygons of the FeatureCollection FC of some parameters: the layer chosen, if it
		gives them, or a temporary layer added to the project (REGION_LAYER), with its field of names NAME_FIELD (by
		default name, as the panel writes them)."""
		chosen = self.layer.currentLayer()
		for layer in [chosen] + QgsProject.instance().mapLayersByName(REGION_LAYER):  # one that gives them already
			if not isinstance(layer, QgsVectorLayer):
				continue
			field = self.field_of(layer, fc, name_field or (self.name_field.currentField() if layer is chosen else
			                                                'name'))
			if field is not None:
				self.layer.setLayer(layer)
				self.sync_fields()
				self.name_field.setField(field)
				return []
		layer = self.geojson_layer(fc, REGION_LAYER)
		self.layer.setLayer(layer)
		if self.layer.currentLayer() is not layer:
			QgsProject.instance().removeMapLayer(layer.id())
			return [missing('region', 'geojson', 'its GeoJSON has no polygons')]
		self.sync_fields()
		names = [f.name() for f in layer.fields()]
		field = name_field if name_field in names else 'name' if 'name' in names else ''
		self.name_field.setField(field)
		self.applied.append(f'the region: the temporary layer {REGION_LAYER}')
		return [] if field or not name_field else [missing('region.name_field', name_field, 'not a field of its GeoJSON')]

	def field_of(self, layer, fc, prefer=None):
		"""The field of names of LAYER (PREFER first; '' for the numbers of its features) with which its polygons give
		the FeatureCollection FC of some parameters (layer_region), or None if they give other polygons."""
		try:
			got = self.layer_region(layer, '')['geojson']['features']
		except Exception:  # no features
			return None
		want = fc.get('features') or []
		if [f['geometry'] for f in got] != [f.get('geometry') for f in want]:
			return None
		names = [(f.get('properties') or {}).get('name') for f in want]
		fields = [f.name() for f in layer.fields()]
		if all(n is None for n in names):  # without names: any field
			return prefer if prefer in fields else ''
		feats = [f for f in (list(layer.getSelectedFeatures()) or list(layer.getFeatures())) if f.hasGeometry()]
		for field in dict.fromkeys([prefer] + fields):
			if field in fields and [feature_name(f, field) for f in feats] == [str(n) for n in names]:
				return field
		return '' if [str(f.id()) for f in feats] == [str(n) for n in names] else None

	def file_layer(self, path, name_field=None, sublayer=None):
		"""Choose in Region → Layer the vector file PATH of some parameters: the layer of the project that reads it (the
		same file, whatever its layer name; e.g. one added by hand), or else the file added to the project as a layer;
		with its field of names NAME_FIELD (by default the field name, if it has it); SUBLAYER: the layer of a
		GeoPackage with several."""
		def same(source):
			parts = source.split('|')
			named = {p.split('=', 1)[0]: p.split('=', 1)[1] for p in parts[1:] if '=' in p}
			if sublayer and named.get('layername') != sublayer:
				return False
			try:
				return os.path.samefile(parts[0], path)
			except OSError:
				return False
		if not os.path.isfile(path):
			return [missing('region', {'file': path}, 'no such file on this computer: add it as a layer, or give its '
			                'path here')]
		layer = next((x for x in QgsProject.instance().mapLayers().values()  # not one filtered (subset)
		              if isinstance(x, QgsVectorLayer) and same(x.source()) and not x.subsetString()), None)
		if layer is None:
			layer = QgsVectorLayer(path + (f'|layername={sublayer}' if sublayer else ''),
			                       sublayer or os.path.splitext(os.path.basename(path))[0], 'ogr')
			if not layer.isValid():
				return [missing('region', {'file': path}, 'QGIS cannot read it as a layer')]
			QgsProject.instance().addMapLayer(layer)
			added = True
		else:
			added = False
		self.layer.setLayer(layer)
		if self.layer.currentLayer() is not layer:  # not polygons (the list takes only layers of polygons)
			if added:
				QgsProject.instance().removeMapLayer(layer.id())
			return [missing('region', {'file': path}, 'its layer has no polygons')]
		if added:
			self.applied.append(f'the region: the file {path} added as a layer')
		layer.removeSelection()  # the whole file, as the other tools read it
		self.sync_fields()
		names = [f.name() for f in layer.fields()]
		# without name_field, the field name, as the other tools; without it, they number the features 1, 2... (QGIS: ids)
		field = (name_field if name_field in names else '') if name_field else areas.names_field(names) or ''
		self.name_field.setField(field)
		return [] if field or not name_field else [missing('region.name_field', name_field, 'not a field of the layer')]

	def geojson_layer(self, fc, name):
		"""A layer NAME of the GeoJSON FC (a temporary file), added to the project."""
		path = os.path.join(tempfile.mkdtemp(prefix='monitoreo_'), 'parameters.geojson')
		with open(path, 'w', encoding='utf-8') as f:
			json.dump(fc, f)
		layer = QgsVectorLayer(path, name, 'ogr')
		if not layer.isValid():
			raise ValueError('QGIS could not read its GeoJSON')
		QgsProject.instance().addMapLayer(layer)
		return layer

	def put_line(self, value, given, name):
		"""The line VALUE ([[lon, lat], ...]) of a profile: the layer of lines chosen (or one added before, LINE_LAYER)
		if its line is that one, or else a temporary layer of it added to the project."""
		for layer in [self.line_layer.currentLayer()] + QgsProject.instance().mapLayersByName(LINE_LAYER):
			if not isinstance(layer, QgsVectorLayer):
				continue
			try:
				same = self.layer_line(layer) == value
			except Exception:  # no lines
				same = False
			if same:
				self.line_layer.setLayer(layer)
				return []
		layer = self.geojson_layer({'type': 'FeatureCollection', 'features': [
			{'type': 'Feature', 'properties': {}, 'geometry': {'type': 'LineString', 'coordinates': value}}]}, LINE_LAYER)
		self.line_layer.setLayer(layer)
		if self.line_layer.currentLayer() is not layer:
			QgsProject.instance().removeMapLayer(layer.id())
			return [missing(name, value, 'QGIS could not make a layer of lines of it')]
		self.applied.append(f'the line: the temporary layer {LINE_LAYER}')
		return []

	def put_where(self, value, given, name):
		"""The conditions of «Only the pixels where» and the land cover mask VALUE (see where_fields); the rows and
		the mask without one, unchecked."""
		out = []
		rows = value['conditions']
		for k, c in enumerate(self.where):
			if k >= len(rows):
				c['on'].setChecked(False)
				continue
			i, cond = rows[k]
			j = item_index(c['variable'], test=lambda v: same_variable(v, cond))
			if j < 0:
				out.append(missing(f'where[{i}]', cond, 'its variable is not in the list of the panel'))
				c['on'].setChecked(False)
				continue
			c['variable'].setCurrentIndex(j)
			keep = 'classes' if cond.get('classes') is not None else 'exclude' if cond.get('exclude') is not None \
				else None
			if keep:
				codes = cond[keep]
				c['keep'].setCurrentIndex(item_index(c['keep'], keep))
				c['codes'].setText(', '.join(str(x) for x in (codes if isinstance(codes, (list, tuple)) else [codes])))
			else:
				c['min'].setText(number(cond.get('min')))
				c['max'].setText(number(cond.get('max')))
			c['on'].setChecked(True)
		cover = value['landcover']
		if cover is not None and cover.get('classes') and cover.get('exclude'):  # refused by landcover.check, and here
			out.append(missing('where', cover, 'a land cover condition takes classes or exclude, not both'))
			cover = None
		self.landcover_box.setChecked(cover is not None)
		if cover is not None:
			out += self.choose(self.landcover_map, cover_key(cover.get('landcover')), 'where.landcover')
			self.fill_landcover_years(cover.get('year'))
			if cover.get('year') not in (None, '') and self.landcover_year.currentData() != int(cover['year']):
				out.append(missing('where.year', cover['year'], 'not a year of the land cover map in the panel'))
			use = 'classes' if landcover.keeps(cover) else 'exclude'
			self.landcover_use.setCurrentIndex(item_index(self.landcover_use, use))
			names = cover.get(use)
			names = [] if names is None else [names] if isinstance(names, (str, int, float)) else list(names)
			m, chosen = landcover.find(self.landcover_map.currentData()), []
			for x in names:
				try:
					chosen += landcover.check({'landcover': m['key'], 'exclude': [x]})[2]  # in any case, or a code of the map
				except ValueError as e:
					out.append(missing(f'where.{use}', x, str(e)))
			self.check_landcovers(chosen)
		self.where_changed()
		return out

	def put_period(self, value, given, name):
		"""The period VALUE (first day, last day; None keeps that of the panel)."""
		return self.put_dates((self.start, self.end), value, ('start', 'end') if name == 'start' else (name, name))

	def put_dates(self, edits, days, names):
		"""The days DAYS (YYYY-MM-DD, or None) in the date fields EDITS, of the parameters NAMES."""
		out = []
		for edit, day, name in zip(edits, days, names):
			if day is None:
				continue
			d = QDate.fromString(str(day)[:10], 'yyyy-MM-dd')
			if d.isValid():
				edit.setDate(d)
			else:
				out.append(missing(name, day, 'not a day YYYY-MM-DD'))
		return out

	def put_compare(self, value, given, name):
		"""Compare with: on with the other period VALUE (first day, last day), off with None."""
		if value is None:
			self.compare_on.setChecked(False)
			return []
		if not self.compare_on.isEnabled():
			return [missing(name, value[0], self.compare_on.toolTip() or 'Compare with is greyed out for the variable')]
		out = self.put_dates((self.other_start, self.other_end), value, ('other_start', 'other_end'))
		self.compare_on.setChecked(True)
		return out

	def put_season(self, value, given, name, fire=False):
		"""The season VALUE ([MM-DD, MM-DD], or None: every day of the year); FIRE: that of the burn severity."""
		on, start, end = (self.fire_season_on, self.fire_season_start, self.fire_season_end) if fire else \
			(self.season_on, self.season_start, self.season_end)
		if value is None:
			on.setChecked(False)
			return []
		days = [str(x) for x in value] if isinstance(value, (list, tuple)) else []
		if len(days) != 2 or not all(re.fullmatch(r'\d\d-\d\d', x) for x in days):
			return [missing(name, value, 'the panel takes a season of two days MM-DD, e.g. ["06-01", "09-30"]')]
		start.setText(days[0])
		end.setText(days[1])
		on.setChecked(True)
		return []

	def put_fire_season(self, value, given, name):
		"""The season of each year of both periods of the burn severity (see put_season)."""
		return self.put_season(value, given, name, fire=True)

	def put_quality(self, value, given, name):
		"""The pixel filters VALUE (see quality_fields): the check boxes and, of those that the variable greys out, the
		choice of the user (that of the burn severity, OWN), reported if the variable cannot take it (the filter of
		what it measures)."""
		q, own = value['filters'], value['own']
		fixed = (self.variable.currentData() or {}).get('fixed_filters') is not None  # whatever the parameters say
		out = []
		for k, w in self.filters.items():
			on = bool(q[k])
			if k in self.set_filters:
				if self.chosen_filters is not None:
					self.chosen_filters[k] = on
				if given and not own and not fixed and q[k] != 'auto' and w.isChecked() != on:
					out.append(missing(f'quality.{k}', q[k], w.toolTip()))
			else:
				w.setChecked(on)
		# also greyed out: the burn severity and the right axis of a profile compute other variables with it
		self.water_mode.setCurrentIndex(max(0, self.water_mode.findData(q.get('water_mode', True))))
		self.cloud_score.setChecked(q['cloud_score'])
		self.topographic.setChecked(bool(q.get('topographic')))
		self.snow_ndsi.setChecked(bool(q.get('snow_ndsi')))
		if given and q.get('snow_ndsi') and not own and not self.snow_ndsi.isEnabled():
			out.append(missing('quality.snow_ndsi', sensors.SNOW_NDSI_DEFAULT, NO_SNOW_NDSI))
		if given and q.get('topographic') and not own and not self.topographic.isEnabled():
			out.append(missing('quality.topographic', True, NO_TOPOGRAPHIC))
		for k, box, why in (('harmonize', self.harmonize, NO_HARMONIZE), ('landsat7', self.landsat7, NO_LANDSAT7)):
			box.setChecked(bool(sensors.OPTIONS[k] if q.get(k) is None else q.get(k)))  # not given: the default
			if given and q.get(k) and not own and not box.isEnabled():
				out.append(missing(f'quality.{k}', q.get(k), why))
		self.landsat7_gap.setChecked(q.get('landsat7') == 'gap')  # only in the gap between Landsat 5 and 8
		self.landsat7_fill.setChecked(q.get('landsat7') == 'fill')  # or only in the steps with few images
		zenith = q.get('view_zenith')  # None: the default (40), False: no limit, or degrees
		self.view_zenith.setChecked(zenith is not False)
		self.view_zenith_degrees.setValue(sensors.VIEW_ZENITH_DEFAULT if zenith in (None, False) else zenith)
		self.view_zenith_degrees.setEnabled(self.view_zenith.isChecked() and self.view_zenith.isEnabled())
		if given and zenith not in (None, False) and not own and not self.view_zenith.isEnabled():  # false: as the package
			out.append(missing('quality.view_zenith', zenith, NO_VIEW_ZENITH))
		return out

	def put_min_coverage(self, value, given, name):
		self.min_coverage.setCurrentIndex([v for _, v in MIN_COVERAGE].index(value))
		return []

	def put_common_pixels(self, value, given, name):
		self.common_pixels.setChecked(bool(value))
		return []

	def put_tide(self, value, given, name):
		self.tide.setChecked(bool(tides.check(value)))
		return []

	def put_doy(self, value, given, name):
		if value and not self.doy.isEnabled():  # the annual step: one value per year has no days of the year
			return [missing(name, value, self.doy.toolTip())] if given else []
		self.doy.setChecked(bool(value))
		return []

	def put_doy_other(self, value, given, name):
		"""The variable on the right axis VALUE ({'variable', 'sensor', 'collection'}, or None; without collection, that
		of catalog.find, the first item of it)."""
		i = 0 if value is None else item_index(self.doy_other, test=lambda v: same_variable(v, value))
		if i < 0:
			return [missing(name, value['variable'], 'not a variable with dates of the panel (Right axis)')]
		if i != self.doy_other.currentIndex() and not self.doy_other.isEnabled():
			return [missing(name, value['variable'], 'only with Chart checked')] if given else []
		if not item_enabled(self.doy_other, i):  # not with the metric of the images, or the variable itself
			return [missing(name, value['variable'], f'not with the metric {self.ts_metric.currentData()} of the images '
			                'nor as the variable of the left axis (greyed out in Right axis)')] if given else []
		self.doy_other.setCurrentIndex(i)
		return []

	def put_trend_alpha(self, value, given, name):
		self.trend_alpha.setChecked(bool(value))
		return []

	def put_trend_fdr(self, value, given, name):
		self.trend_fdr.setChecked(bool(value))
		if value:
			self.trend_fdr_q.setValue(float(value))
		return []

	def put_map_kind(self, value, given, name):
		"""The layer of the map: the true colour (value 'rgb') or the index (the true colour under it, Both, stays)."""
		if value == 'index' and self.map_kind.currentData() == 'both':
			return []
		return self.choose(self.map_kind, value, name, value == 'rgb')

	def put_resolution(self, value, given, name):
		self.resolution.setValue(float(value or 0))
		return []

	def put_zones(self, value, given, name):
		"""The bands of a fixed layer or the classes of a categorical layer VALUE ({'variable', 'sensor', 'breaks'});
		none: the statistics of the whole region (Bands of unchecked)."""
		self.zones_on.setChecked(value is not None)
		return [] if value is None else self.put_bands(value, name)

	def put_trend_zones(self, value, given, name):
		"""The zones VALUE of the trend table: those of Bands of, in Gradients (none: the trend of each feature)."""
		self.trend_zones.setChecked(value is not None)
		return [] if value is None else self.put_bands(value, name)

	def put_bands(self, value, name):
		"""The zones VALUE in Bands of (see put_zones and put_trend_zones)."""
		if value.get('landcover'):
			key = cover_key(value['landcover'])
			i = item_index(self.zone_variable, test=lambda v: bool(v) and v.get('landcover') == key)
			if i < 0:
				return [missing(name, value, 'the panel has no such land cover map')]
			self.zone_variable.setCurrentIndex(i)
			year = value.get('year') or landcover.default_year(landcover.find(key))
			return self.choose(self.zone_year, int(year), f'{name}.year') + [
				missing(f'{name}.{k}', value[k], 'the panel has no such option') for k in value
				if k not in ('landcover', 'year') and value[k] not in (None, '', [])]
		which = {k: value.get(k) for k in ('variable', 'sensor')}  # the other keys: reported below
		i = item_index(self.zone_variable, test=lambda v: same_variable(v, which))
		if i < 0:
			return [missing(name, value, 'the panel takes the bands of a fixed layer or the classes of a categorical '
			                'layer (Bands of)')]
		self.zone_variable.setCurrentIndex(i)
		out = [missing(f'{name}.{k}', value[k], 'the panel has no such option') for k in value
		       if k not in ('variable', 'sensor', 'breaks')]
		if value.get('breaks') is not None:
			if self.zone_breaks.isEnabled():
				self.zone_breaks.setText(breaks_text(value['breaks']))
			else:
				out.append(missing(f'{name}.breaks', value['breaks'], self.zone_breaks.toolTip()))
		return out

	def put_ring(self, value, given, name):
		"""The control ring of the series or the recovery VALUE (True or {gap, width, exclude}; none: unchecked)."""
		if not value:
			self.ring_on.setChecked(False)
			return []
		ring = ring_control.check(value)
		out = [missing(f'{name}.within', ring['within'], 'the panel computes the ring without within')] if ring['within'] else []
		usual = ring_control.check(True)  # what the panel computes: the strata of elevation and aspect, without match
		out += [missing(f'{name}.{k}', ring[k], 'the panel matches the pixels of the ring by strata of elevation and '
		                'aspect') for k in ('match', 'strata') if ring[k] != usual[k]]
		self.ring_on.setChecked(True)
		self.ring_gap.setValue(float(ring['gap']))
		self.ring_width.setValue(float(ring['width']))
		self.ring_exclude.setText(exclude_text(ring['exclude']))
		return out

	def put_anomaly_reference(self, value, given, name):
		"""The reference period of the anomalies VALUE ([first, last day]; none: the whole period)."""
		if value is None:
			self.anomaly_start.setText('')
			self.anomaly_end.setText('')
			return []
		if not isinstance(value, (list, tuple)) or len(value) != 2:
			return [missing(name, value, 'the reference period is [first day, last day] (YYYY-MM-DD)')]
		self.anomaly_start.setText(str(value[0])[:10])
		self.anomaly_end.setText(str(value[1])[:10])
		return []

	def put_anomaly_threshold(self, value, given, name):
		return self.put_number(self.anomaly_threshold, value, name)

	def put_recovery_event(self, value, given, name):
		self.recovery_event.setText('' if value is None else str(value)[:10])
		return []

	def put_recovery_affected(self, value, given, name):
		self.recovery_affected.setText('' if value is None else str(value))
		return []

	def put_recovery_control(self, value, given, name):
		self.recovery_control.setText('' if value is None else str(value))
		return []

	def put_recovery_years(self, value, given, name):
		return self.put_number(self.recovery_years, value, name)

	def put_recovery_equilibrium(self, value, given, name):
		return self.put_number(self.recovery_equilibrium, value, name)

	@staticmethod
	def put_number(box, value, name):
		"""The number VALUE in the spin box BOX, or the report of why not (out of its range, or more decimals than
		it shows): the box would change it silently."""
		try:
			v = float(value)
		except (TypeError, ValueError):
			return [missing(name, value, 'not a number')]
		decimals = box.decimals() if hasattr(box, 'decimals') else 0
		if not box.minimum() <= v <= box.maximum() or round(v, decimals) != v:
			return [missing(name, value, f'the panel takes {box.minimum():g} to {box.maximum():g}'
			                + (f' with {decimals} decimals at most' if decimals else ', whole numbers'))]
		box.setValue(v if decimals else int(v))
		return []

	def put_change_min(self, value, given, name):
		self.change_min.setText('' if value is None else f'{float(value):.10g}')
		return []

	def put_change_duration(self, value, given, name):
		"""The most years that the change lasts (None: any, the lowest value of the box)."""
		if value is None:
			self.change_duration.setValue(self.change_duration.minimum())
			return []
		if float(value) < 1:
			return [missing(name, value, 'a change lasts 1 year or more')]
		return self.put_number(self.change_duration, value, name)

	def put_change_years(self, value, given, name):
		"""The first and the last year when the change can start (None: any of the period)."""
		if value is not None and (not isinstance(value, (list, tuple)) or len(value) != 2):
			return [missing(name, value, 'the years are [first, last]')]
		first, last = value or ('', '')
		self.change_first.setText(str(first))
		self.change_last.setText(str(last))
		return []

	def put_change_segments(self, value, given, name):
		return self.put_number(self.change_segments, value, name)

	def put_change_recovery(self, value, given, name):
		return self.put_number(self.change_recovery, value, name)

	def put_change_pval(self, value, given, name):
		return self.put_number(self.change_pval, value, name)

	def put_trend_deseasonalize(self, value, given, name):
		"""Each year from its months: only with the annual step."""
		if value and self.trend_step.currentData() != 'annual':
			return [missing(name, value, "deseasonalize is for step 'annual' (the year from its months)")]
		self.trend_deseasonalize.setChecked(bool(value))
		return []

	def put_trend_min_years(self, value, given, name):
		"""The years with data that each pixel of the map needs (None: the default of the service)."""
		if value is None:
			self.trend_min_years.setValue(self.trend_min_years.minimum())
			return []
		if value == 1:  # the value of the box for the default
			return [missing(name, value, 'a trend needs 2 years or more')]
		return self.put_number(self.trend_min_years, value, name)

	def put_map_z(self, value, given, name):
		self.map_z.setChecked(bool(value))
		return []

	def put_map_detrend(self, value, given, name):
		self.map_detrend.setChecked(bool(value))
		return []

	def put_map_fdr(self, value, given, name):
		self.map_fdr.setChecked(bool(value))
		if value:
			self.map_fdr_q.setValue(float(value))
		return []

	def put_stats(self, value, given, name):
		"""The statistics of each band, or of the whole region: those of the panel (ZONE_STATS or REGION_STATS; the
		mode, of a categorical layer)."""
		whole = not self.zones_on.isChecked()
		want = ['mode'] if (self.variable.currentData() or {}).get('categorical') else \
			REGION_STATS if whole else ZONE_STATS
		where = 'over the whole region (Bands of unchecked)' if whole else 'in each band'
		return [] if list(value) == want else [missing(name, value, f"the panel computes {', '.join(want)} {where}")]

	def put_area_map(self, value, given, name):
		"""The land cover map of Area by class VALUE ({'landcover', 'year', 'other_year'}): its year (by default its
		last one) and the year of its changes, if any."""
		out = self.choose(self.area_map, cover_key(value['landcover']), 'landcover')
		if out:
			return out
		self.area_change.setChecked(value.get('other_year') is not None)
		year = value.get('year') or landcover.default_year(landcover.find(value['landcover']))
		out += self.choose(self.area_year, int(year), 'year')
		if value.get('other_year') is not None:
			out += self.choose(self.area_other_year, int(value['other_year']), 'other_year')
		return out

	def put_area_breaks(self, value, given, name):
		self.area_breaks.setText(value)
		return []

	def put_trend_colours(self, value, given, name):
		self.trend_colours.put(value)
		return []

	def put_map_colours(self, value, given, name):
		self.map_colours.put(value)
		return []

	def put_anim_colours(self, value, given, name):
		self.anim_colours.put(value)
		return []

	def put_anim_same(self, value, given, name):
		self.anim_same.setChecked(bool(value))
		return []

	def put_anim_fps(self, value, given, name):
		v = float(value)
		if not self.anim_fps.minimum() <= v <= self.anim_fps.maximum():
			return [missing(name, value, f'the panel takes from {self.anim_fps.minimum():g} to '
			                f'{self.anim_fps.maximum():g} frames per second')]
		self.anim_fps.setValue(v)
		return []

	def put_fire_before(self, value, given, name):
		return self.put_dates((self.fire_dates['before_start'], self.fire_dates['before_end']), value, ('start', 'end'))

	def put_fire_after(self, value, given, name):
		return self.put_dates((self.fire_dates['after_start'], self.fire_dates['after_end']), value,
		                      ('other_start', 'other_end'))

	def put_fire_perimeter(self, value, given, name):
		"""The perimeter of the burned area: on or off and, on, the value from which a pixel is burned and the smallest
		patch (by default, those of monitoreo.fire)."""
		self.fire_perimeter.setChecked(value['on'])
		if value['on']:
			self.fire_burned_min.setText(number(value.get('burned_min')))
			self.fire_min_ha.setValue(fire.PERIMETER_MIN_HA if value.get('min_ha') is None else float(value['min_ha']))
			keep = value.get('keep') or 'all'
			self.fire_keep.setCurrentIndex(max(0, [v for _, v in FIRE_KEEP].index(keep)))
			seed = value.get('seed')
			self.fire_seed.setText(', '.join(repr(float(v)) for v in seed) if seed else '')
		return []

	# Arguments --------------------------------------------------------------------------------------------------

	def save_settings(self):
		s = QgsSettings()
		s.setValue(SETTINGS + 'project', self.project.text().strip())
		s.setValue(SETTINGS + 'start', self.start.date().toString('yyyy-MM-dd'))
		s.setValue(SETTINGS + 'end', self.end.date().toString('yyyy-MM-dd'))
		s.setValue(SETTINGS + 'other_start', self.other_start.date().toString('yyyy-MM-dd'))
		s.setValue(SETTINGS + 'other_end', self.other_end.date().toString('yyyy-MM-dd'))
		s.setValue(SETTINGS + 'folder', self.folder.text().strip())
		s.setValue(SETTINGS + 'anim_step', self.anim_step.currentData())
		s.setValue(SETTINGS + 'area_kind', self.area_kind.currentData())
		s.setValue(SETTINGS + 'area_map', self.area_map.currentData())
		s.setValue(SETTINGS + 'area_breaks', self.area_breaks.text().strip())
		s.setValue(SETTINGS + 'area_step', self.area_step.currentData() or '')
		s.setValue(SETTINGS + 'zone_breaks', self.zone_breaks.text().strip())
		s.setValue(SETTINGS + 'fire_sensor', self.fire_sensor.currentData())
		s.setValue(SETTINGS + 'fire_perimeter', 'true' if self.fire_perimeter.isChecked() else 'false')
		for key, d in self.fire_dates.items():
			s.setValue(SETTINGS + 'fire_' + key, d.date().toString('yyyy-MM-dd'))
		# the data of Earth Engine outside the catalog: the last ID, band, use, scale, offset and unit, as written
		s.setValue(SETTINGS + 'asset', self.asset_id.text().strip())
		s.setValue(SETTINGS + 'asset_band', self.asset_band.currentText().strip())
		s.setValue(SETTINGS + 'band_reducer', self.band_reducer.currentData())  # and the bands checked to combine
		s.setValue(SETTINGS + 'asset_bands', ','.join(self.checked_bands() if self.asset_bands.count() else
		                                              self.saved_bands))
		s.setValue(SETTINGS + 'asset_use', self.asset_use.currentData())
		for key, w in (('band_scale', self.band_scale), ('band_offset', self.band_offset), ('asset_unit', self.asset_unit)):
			s.setValue(SETTINGS + key, w.text().strip())
		s.setValue(SETTINGS + 'community_theme', self.community_theme.currentData() or '')
		# the land cover mask: on or off, its map, year, and the land covers left out and kept
		s.setValue(SETTINGS + 'landcover_on', 'true' if self.landcover_box.isChecked() else 'false')
		s.setValue(SETTINGS + 'landcover_map', self.landcover_map.currentData())
		s.setValue(SETTINGS + 'landcover_year', str(self.landcover_year.currentData() or ''))
		s.setValue(SETTINGS + 'landcover_use', self.landcover_use.currentData())
		self.landcover_chosen[self.landcover_use.currentData()] = self.landcovers_checked()
		for use, keys in self.landcover_chosen.items():
			s.setValue(SETTINGS + 'landcover_' + use, ','.join(map(str, keys)))

	def region(self):
		"""Region of the services from the widgets (read in the main thread)."""
		kind = self.region_kind.currentData()
		if kind is None:  # see clear_region
			raise ValueError(tr('choose the region: that of the parameters was not applied'))
		wgs84 = QgsCoordinateReferenceSystem('EPSG:4326')
		if kind in ('extent', 'ecoregion', 'biome', 'island', 'sea_point'):
			canvas = self.iface.mapCanvas()
			to_wgs84 = QgsCoordinateTransform(canvas.mapSettings().destinationCrs(), wgs84, QgsProject.instance())
			r = to_wgs84.transformBoundingBox(canvas.extent())
			extent = {'bbox': [r.xMinimum(), r.yMinimum(), r.xMaximum(), r.yMaximum()]}
			if kind == 'extent':
				return dict(extent, name=EXTENT_NAME)  # its name in the tables and the charts
			c = to_wgs84.transform(canvas.extent().center())
			if kind == 'biome':  # its part in the map extent: a whole biome spans continents
				return {'biome_at': [c.x(), c.y()], 'within': extent}
			return {CENTER_KEYS[kind]: [c.x(), c.y()]}
		if kind == 'wdpa':
			if self.wdpa_areas:
				return wdpa_region([i for _, i in self.wdpa_areas])
			if self.wdpa.currentData() is None:
				raise ValueError('search for a protected area and choose it in the list')
			return wdpa_region([self.wdpa.currentData()])
		if kind == 'admin':
			if self.admin_units:
				return admin_region([unit for _, unit in self.admin_units])
			if self.admin.currentData() is None:
				raise ValueError('search for an administrative unit and choose it in the list')
			return admin_region([self.admin.currentData()])
		if kind == 'sea':
			if self.sea.currentData() is None:
				raise ValueError('search for a sea and choose it in the list')
			return {'sea': self.sea.currentData()}
		if kind == 'country':
			code = self.country.text().strip().upper()
			if len(code) != 3:
				raise ValueError('write the ISO3 code of the country (e.g. ESP)')
			return {'country': code}
		if kind == 'effis':
			self.choose_effis()  # an ID just written, without Enter
			if self.effis.currentData() is None:
				raise ValueError('search for a burnt area of EFFIS and choose it in the list, or write its ID')
			return {'effis_id': self.effis.currentData()}
		if kind == 'ems':
			region = {'ems': self.ems_code.text().strip().upper()}
			for key, w in (('aoi', self.ems_aoi), ('monitoring', self.ems_monitoring)):
				if w.text().strip():
					region[key] = w.text().strip()
			if self.ems_product.currentData():
				region['product'] = self.ems_product.currentData()
			perimeters.check('ems', region)  # the code and the numbers, without the network
			return dict(region, **{k: int(region[k]) for k in ('aoi', 'monitoring') if k in region})
		layer = self.layer.currentLayer()
		if layer is None:
			raise ValueError('choose a layer of polygons')
		self.sync_fields()
		return self.layer_region(layer, self.name_field.currentField())

	def layer_region(self, layer, field):
		"""The region of the polygons of LAYER (its selected features, or all), named by its field FIELD (or their
		number), in WGS 84: {'geojson': FeatureCollection}."""
		wgs84 = QgsCoordinateReferenceSystem('EPSG:4326')
		feats = list(layer.getSelectedFeatures()) or list(layer.getFeatures())
		if not feats:
			raise ValueError(f'the layer {layer.name()} has no features')
		tr = QgsCoordinateTransform(layer.crs(), wgs84, QgsProject.instance())
		vertices = sum(f.geometry().constGet().nCoordinates() for f in feats if f.hasGeometry())
		tol = 0.0001 * max(1.0, vertices / MAX_VERTICES)  # degrees: simplify only big geometries
		out = []
		for f in feats:
			if not f.hasGeometry():
				continue
			g = f.geometry()
			g.transform(tr)
			if vertices > MAX_VERTICES:
				g = g.simplify(tol)
			out.append({'type': 'Feature', 'properties': {'name': feature_name(f, field)},
			            'geometry': json.loads(g.asJson())})
		return {'geojson': {'type': 'FeatureCollection', 'features': out}}

	def variable_args(self):
		v = self.variable.currentData()
		where = self.where_args()
		if v.get('custom'):  # data of Earth Engine by its ID: no variable, sensor nor pixel filters (their own mask)
			args = self.data_args()
			if 'collection' in args:  # images with dates; a fixed image has none (greyed out, as the elevation)
				args.update(start=self.start.date().toString('yyyy-MM-dd'), end=self.end.date().toString('yyyy-MM-dd'))
				if self.season_on.isChecked():
					args['season'] = [self.season_start.text().strip(), self.season_end.text().strip()]
			if where:  # conditions on variables of the catalog
				args['where'] = where
			return args
		if v.get('static'):  # elevation, slope: without dates, pixel filters or season (greyed out), nor in the README
			return dict({'variable': v['variable'], 'sensor': v['sensor'], 'collection': v['collection']},
			            **({'where': where} if where else {}))
		args = {'variable': v['variable'], 'sensor': v['sensor'], 'collection': v['collection'],
		        'start': self.start.date().toString('yyyy-MM-dd'), 'end': self.end.date().toString('yyyy-MM-dd'),
		        'quality': self.quality_args()}
		if self.season_on.isChecked():
			args['season'] = [self.season_start.text().strip(), self.season_end.text().strip()]
		if where:
			args['where'] = where
		return args

	def data_args(self):
		"""The data of Earth Engine of the panel as the services take them instead of variable and sensor:
		{'collection' or 'image': its ID, 'band'} (or the list of the bands checked, with 'band_reducer') and the
		'band_scale', 'band_offset' and 'unit' written (see monitoreo.assets)."""
		asset = self.asset_text()
		if not asset:
			raise ValueError('Earth Engine data: write the ID of an image or a collection of images (or choose a '
			                 'dataset) and press Read')
		reducer = self.band_reducer.currentData()
		bands = self.chosen_bands()
		if not bands:
			raise ValueError(f'Earth Engine data: choose or write the band of {asset} (Read lists them)')
		if reducer and len(bands) < 2:
			raise ValueError(f'Earth Engine data: check two or more bands of {asset} to combine them (or choose One '
			                 'band in Combine bands)')
		if not reducer and len(bands) > 1:
			raise ValueError(f"Earth Engine data: to combine the bands {', '.join(bands)} of {asset}, choose Sum or "
			                 'Mean of the bands in Combine bands; or write one band')
		read = self.described()
		names = [b.get('band') for b in (read or {}).get('bands') or []]
		for band in bands:
			if read and band not in names:
				raise ValueError(f"Earth Engine data: {asset} has no band {band}: choose one of {', '.join(names)}")
		args = {self.asset_use.currentData(): asset, 'band': bands if reducer else bands[0]}
		if reducer:
			args['band_reducer'] = reducer
		for key, w in (('band_scale', self.band_scale), ('band_offset', self.band_offset)):
			text = w.text().strip().replace(',', '.')
			if text:
				try:
					args[key] = float(text)
				except ValueError:
					raise ValueError(f"Earth Engine data: the {key.replace('_', ' ')} of {asset} is not a number: "
					                 f'{text}') from None
		unit = self.asset_unit.text().strip()
		if unit:
			args['unit'] = unit
		return args

	def asset_text(self):
		"""The ID written, as the services take it (monitoreo.assets.normalize: also ee.ImageCollection('...'))."""
		return assets.normalize(self.asset_id.text())

	def described(self):
		"""What services.describe_asset said of the ID written, or None if it has not been read."""
		read = self.asset_info
		return read if read and read.get('asset') == self.asset_text() else None

	def custom_entry(self):
		"""The data of Earth Engine of the panel as an entry of the list Variable, so that the panel treats them as a
		variable: an image is a fixed layer without dates (static: no series, trends, comparisons nor exports of
		series), they have no pixel filters (fixed_filters: none) nor true colour (rgb), and they have no variable nor
		sensor of the catalog (custom); several bands combined, with their list (bands) and band_reducer."""
		asset, band, use = self.asset_text(), self.asset_band.currentText().strip(), self.asset_use.currentData()
		reducer = self.band_reducer.currentData() or None
		bands = self.chosen_bands() if reducer else ([band] if band else [])
		what = variables.band_text({'band': bands, 'band_reducer': reducer})  # 'pr', or 'sum of aet, def'
		return {'custom': True, 'asset': asset, 'band': band, 'bands': bands, 'band_reducer': reducer, 'use': use,
		        'static': use == 'image', 'fixed_filters': [], 'rgb': False,
		        'name': f'{asset} {what}'.strip() or 'Earth Engine data',
		        'band_scale': self.band_scale.text().strip(), 'band_offset': self.band_offset.text().strip(),
		        'unit': self.asset_unit.text().strip()}

	def custom_changed(self):
		"""The data of Earth Engine changed: their entry of the list Variable, and what applies to them."""
		if not hasattr(self, 'where'):  # not built yet
			return
		if (self.variable.currentData() or {}).get('custom'):
			self.variable.setItemData(0, self.custom_entry())
			self.variable_changed()

	def show_data(self):
		"""The options of the data of Earth Engine in their themes (those of the GEE Community Catalog only in its
		own), instead of the list Variable."""
		data = self.data_themes.get(self.theme.currentData())
		self.data_row.setVisible(data is not None)
		self.community_row.setVisible(data == 'community')
		self.search_row.setVisible(data == 'earth_engine')
		for w in (self.variable_field, self.variable_label):
			if w is not None:
				w.setVisible(data is None)

	def read_asset(self, asset=None):
		"""Read in Earth Engine what the ID ASSET (default: the one written) is, with services.describe_asset in a
		task with the project of the panel (metadata, without computing), and fill its bands, its use, the scale,
		offset and unit of its band and what its record says."""
		asset = assets.normalize(asset or self.asset_id.text())
		if not asset:
			self.message(READ_HINT, 'Warning')
			return

		def work():
			try:
				return services.describe_asset(asset)
			except Exception as e:  # an unknown ID, one without access, a table...: also said under the options
				return {'asset': asset, 'error': str(e)}

		self.run_task(f'Read {asset} in Earth Engine', work, self.asset_read)

	def asset_read(self, d):
		"""Show what services.describe_asset said (D): its bands (the one of its arguments chosen, or the one written
		if it has it), how it is used (only as a fixed image if it is an image), the scale, offset and unit of the band
		and its title, source, licence and page; or why it could not be read. Nothing if another ID was written
		meanwhile (its own Read applies)."""
		if d['asset'] != self.asset_text():
			return
		if d.get('error'):
			self.asset_label.setText(f"<b>{esc(d['asset'])}</b>: it could not be read: {esc(d['error'])}")
			self.message(f"Read {d['asset']} in Earth Engine: {d['error']}", 'Critical', 15)
			return
		self.asset_info = d
		typed = self.asset_band.currentText().strip()
		# the bands checked to combine (those of the settings, or written with commas, before the first Read)
		checked = self.checked_bands() if self.asset_bands.count() else \
			(self.saved_bands or variables.bands_of({'band': typed}))
		if self.asset_id.text() != d['asset']:
			self.asset_id.setText(d['asset'])
		bands = d.get('bands') or []
		names = [b['band'] for b in bands]
		self.filling_bands = True
		self.asset_bands.clear()
		for b in bands:
			self.asset_bands.addItemWithCheckState(
				f"{b['band']}" + (f" · {b['resolution_m']:g} m" if b.get('resolution_m') else ''),
				Qt.CheckState.Checked if b['band'] in checked else Qt.CheckState.Unchecked, b['band'])
		self.filling_bands = False
		self.saved_bands = []
		self.asset_band.blockSignals(True)
		self.asset_band.clear()
		for b in bands:
			self.asset_band.addItem(b['band'], b)
			tip = ' · '.join(str(x) for x in (b.get('description'), b.get('units'), b.get('resolution_m') and
			                                  f"{b['resolution_m']:g} m", b.get('data_type')) if x)
			self.asset_band.setItemData(self.asset_band.count() - 1, tip, Qt.ItemDataRole.ToolTipRole)
		chosen = typed if typed in names else (d.get('arguments') or {}).get('band')
		self.asset_band.setCurrentIndex(names.index(chosen) if chosen in names else (0 if names else -1))
		self.asset_band.blockSignals(False)
		image = d.get('type') == 'image'
		self.asset_use.setCurrentIndex(max(0, self.asset_use.findData(d.get('use') or 'collection')))
		self.asset_use.setEnabled(not image)  # an image has no dates: never a collection
		self.asset_use.setToolTip(tr('An image has no dates: only a fixed image (maps and their statistics)') if image
		                          else tr('As its record suggests; a collection of tiles (e.g. a DEM) is a fixed image'))
		self.first_band = None  # the scale, offset and unit of the band chosen, as its record says
		self.band_changed()
		self.show_bands()
		self.asset_label.setText(data_summary(d))
		self.custom_changed()
		self.message(f"{d['asset']}: {data_use(d)} ({len(names)} band{'' if len(names) == 1 else 's'})", 'Success', 10)

	def asset_edited(self):
		"""A new ID written by hand or chosen in the GEE Community Catalog: what was read of the former one no longer
		applies until it is read."""
		self.asset_use.setEnabled(True)
		self.asset_use.setToolTip('')
		self.asset_label.setText(READ_HINT)

	def checked_bands(self):
		"""The bands checked in the list Bands, in the order of the data (jan to dec)."""
		return [self.asset_bands.itemData(i) for i in range(self.asset_bands.count())
		        if self.asset_bands.itemCheckState(i) == Qt.CheckState.Checked]

	def chosen_bands(self):
		"""The bands of the panel: those checked in Bands to combine them (Sum or Mean of the bands) once read, or else
		those written in Band (one, or several separated by commas)."""
		if self.band_reducer.currentData() and self.asset_bands.count():
			return self.checked_bands()
		if self.band_reducer.currentData() and self.saved_bands:  # those saved, until Read lists the bands again
			return list(self.saved_bands)
		return variables.bands_of({'band': self.asset_band.currentText()})

	def show_bands(self):
		"""The checkable list Bands when the bands read are combined (Sum or Mean of the bands); Band otherwise (one
		band, or several written with commas before Read)."""
		listed = bool(self.band_reducer.currentData()) and self.asset_bands.count() > 0
		for w in (self.bands_field, self.bands_label):
			w.setVisible(listed)
		for w in (self.band_field, self.band_label):
			w.setVisible(not listed)
		self.bands_note.setVisible(listed and bool(self.bands_note.text()))

	def bands_checked(self):
		"""A band checked or unchecked in Bands (not while they are listed): its scale, offset and unit, the note and
		the entry of the list Variable."""
		if not self.filling_bands:
			self.band_changed()
			self.custom_changed()

	def reducer_changed(self):
		"""One band, or several combined: the band chosen is the first one checked if none was."""
		if self.band_reducer.currentData() and self.asset_bands.count() and not self.checked_bands():
			i = self.asset_bands.findData(self.asset_band.currentText().strip())
			if i >= 0:
				self.asset_bands.setItemCheckState(i, Qt.CheckState.Checked)  # also band_changed
		self.band_changed()
		self.show_bands()
		self.custom_changed()

	def band_changed(self):
		"""The scale, offset and unit of the band chosen (of the first one checked, to combine several), as the record
		of its data says (services.describe_asset), when it changes; if it gives its unit but not in UDUNITS, the field
		says it. With several, a note if they differ in pixel size, unit, scale or offset."""
		b = self.asset_band.currentData()
		if self.band_reducer.currentData() and self.asset_bands.count():
			records = {r['band']: r for r in (self.described() or {}).get('bands') or []}
			chosen = [records[x] for x in self.checked_bands() if x in records]
			self.bands_note.setText(bands_note(chosen))
			self.show_bands()
			b = chosen[0] if chosen else None
		if not isinstance(b, dict) or b.get('band') == getattr(self, 'first_band', None):  # written, or the same
			return
		self.first_band = b.get('band')
		self.band_scale.setText(number(b.get('band_scale')))
		self.band_offset.setText(number(b.get('band_offset')))
		self.asset_unit.setText(b.get('unit') or '')
		self.asset_unit.setPlaceholderText(f"its record says {b['units']}: write it in UDUNITS" if b.get('units') and
		                                   not b.get('unit') else tr('e.g. mm, degC, kg m-2, mm day-1 or 1 (dimensionless)'))

	def fill_datasets(self):
		"""The datasets of the theme of the GEE Community Catalog chosen (services.community_datasets, from the copy of
		its index in MonitorEO: no Earth Engine), none of them chosen."""
		self.community_records = {}
		self.community_dataset.clear()
		for d in services.community_datasets(theme=self.community_theme.currentData()):
			self.community_records[d['id']] = d
			kind = 'collection' if d['type'] == 'image_collection' else 'image'
			self.community_dataset.addItem(f"{d['title']} ({kind})", d['id'])
			licence = d.get('license_text') if d.get('license') == 'custom' else d.get('license')
			self.community_dataset.setItemData(self.community_dataset.count() - 1,
			                                   '\n'.join(x for x in (d['id'], d.get('provider'), licence and
			                                                         f'Licence: {licence}') if x),
			                                   Qt.ItemDataRole.ToolTipRole)
		self.community_dataset.setCurrentIndex(-1)

	def search_catalog(self):
		"""The datasets of the Earth Engine data catalog with the words written (services.find_datasets): the
		collections of images with data in the period and the images (fixed) whatever their dates, over the region of
		the map view when it is the region (within the world: a view zoomed out goes beyond it), in the list Dataset."""
		bbox = None
		if self.region_kind.currentData() == 'extent':
			canvas = self.iface.mapCanvas()
			tr = QgsCoordinateTransform(canvas.mapSettings().destinationCrs(), QgsCoordinateReferenceSystem('EPSG:4326'),
			                            QgsProject.instance())
			r = tr.transformBoundingBox(canvas.extent())
			w, s, e, n = max(r.xMinimum(), -180), max(r.yMinimum(), -90), min(r.xMaximum(), 180), min(r.yMaximum(), 90)
			bbox = [w, s, e, n] if w < e and s < n else None  # a view outside the world: all of it
		try:
			found = services.find_datasets(self.catalog_text.text(), self.start.date().toString('yyyy-MM-dd'),
			                               self.end.date().toString('yyyy-MM-dd'), bbox, limit=50)
		except ValueError as e:
			self.message(str(e), 'Warning')
			return
		self.catalog_records = {d['id']: d for d in found}
		self.catalog_found.clear()
		for d in found:
			kind = 'collection' if d['type'] == 'image_collection' else 'image'
			years = f"{(d.get('start') or '?')[:4]}-{(d.get('end') or 'now')[:4]}"
			self.catalog_found.addItem(f"{d['title']} ({kind}, {years})", d['id'])
			self.catalog_found.setItemData(self.catalog_found.count() - 1, d['id'], Qt.ItemDataRole.ToolTipRole)
		self.catalog_found.setPlaceholderText(f'{counted(len(found), "dataset", "datasets")}: choose one' if found else
		                                      tr('none: try other words in English'))
		self.catalog_found.setCurrentIndex(-1)

	def catalog_chosen(self, i):
		"""A dataset of the Earth Engine data catalog chosen: its ID, then read in Earth Engine (its bands)."""
		asset = self.catalog_found.itemData(i)
		if not asset:
			return
		self.asset_id.setText(asset)
		self.asset_edited()
		self.read_asset(asset)

	def dataset_chosen(self, i):
		"""A dataset of the GEE Community Catalog chosen: its ID and what its record says, then read in Earth Engine
		(its bands)."""
		asset = self.community_dataset.itemData(i)
		if not asset:
			return
		rec = self.community_records.get(asset) or {}
		self.asset_id.setText(asset)
		self.asset_edited()
		self.asset_label.setText(data_summary({
			'asset': asset, 'title': rec.get('title'), 'source': 'GEE Community Catalog', 'provider': rec.get('provider'),
			'licence': rec.get('license_text') if rec.get('license') == 'custom' else rec.get('license'),
			'page': rec.get('docs'), 'type': rec.get('type')}, read=False))
		self.read_asset(asset)

	def zenith_enabled(self, v=None):
		"""The view zenith angle (the daily surface reflectance of MODIS), enabled when the variable is one of them or, in a
		seasonal profile, the variable of its right axis (services.time_series gives it to the axis that can have it)."""
		v = v if v is not None else (self.variable.currentData() or {})
		self.zenith_left = bool(v.get('view_zenith')) and not v.get('custom')  # the daily surface reflectance of MODIS
		self.zenith_right = False
		other = self.doy_other.currentData() if hasattr(self, 'doy_other') else None
		if other and self.doy_other.isEnabled() and self.doy.isChecked():
			try:
				e = catalog.find(other['variable'], other['sensor'], other.get('collection') or None)
				self.zenith_right = sensors.no_view_zenith(e) is None
			except (KeyError, ValueError, TypeError):
				pass
		on = self.zenith_left or self.zenith_right
		self.view_zenith.setEnabled(on)
		self.view_zenith.setToolTip(self.view_zenith.property('full') if self.zenith_left else
		                            tr('Only for the variable of the right axis') if on else NO_VIEW_ZENITH)
		self.view_zenith_degrees.setEnabled(on and self.view_zenith.isChecked())

	def quality_args(self, own=False, auto=False, right=False):
		"""The pixel filters checked in the panel (clouds, with Cloud Score+ or the SCL of Sentinel-2). OWN: those the
		user chose, also while the variable selected greys some out (all of them the fixed filters of the elevation, the
		slope and the cloud or snow cover frequency; that of what it measures the NDSI, the NDWI...), for the analyses
		that compute other variables (the burn severity, the NBR). AUTO: 'auto' instead of True, so that each variable
		computed with them leaves out the filter of what it measures (sensors.filters), as those of a profile on two
		axes. RIGHT: also the view zenith angle when only the variable of the right axis of a seasonal profile can have
		it (zenith_enabled)."""
		quality = self.own_filters() if own else {k: w.isChecked() for k, w in self.filters.items()}
		mode = self.water_mode.currentData()  # the water chosen: as the analysis (True), 'qa' or 'permanent'
		if auto:
			quality = {k: 'auto' if on else False for k, on in quality.items()}
		# 'auto' (the axes of a profile) keeps the flags of QA, and the water of a variable that measures it
		measures = (self.variable.currentData() or {}).get('variable') in sensors.MEASURES['water']
		if quality['water'] and mode is not True and not (auto and (mode == 'qa' or measures)):
			quality['water'] = mode
		quality['cloud_score'] = 0.6 if self.cloud_score.isChecked() else None
		if self.topographic.isChecked() and (own or self.topographic.isEnabled()):  # SCS+C, only when asked
			quality['topographic'] = True
		if self.snow_ndsi.isChecked() and (own or self.snow_ndsi.isEnabled()):  # the snow by its NDSI, when asked
			quality['snow_ndsi'] = sensors.SNOW_NDSI_DEFAULT
		# Landsat 5 and 7 as 8 and 9: on by default in the services (sensors.OPTIONS), so false only when unchecked
		if not self.harmonize.isChecked() and (own or self.harmonize.isEnabled()):
			quality['harmonize'] = False
		if self.landsat7.isChecked() and (own or self.landsat7.isEnabled()):  # Landsat 7 after 2003: when asked
			quality['landsat7'] = 'gap' if self.landsat7_gap.isChecked() else \
				'fill' if self.landsat7_fill.isChecked() else True  # only in the gap, only in the steps with few images, or all
		zenith = getattr(self, 'zenith_left', self.view_zenith.isEnabled()) or (right and getattr(self, 'zenith_right', False))
		if zenith and self.view_zenith.isEnabled():  # the daily surface reflectance of MODIS: when not the default (40)
			if not self.view_zenith.isChecked():
				quality['view_zenith'] = False
			elif self.view_zenith_degrees.value() != sensors.VIEW_ZENITH_DEFAULT:
				quality['view_zenith'] = self.view_zenith_degrees.value()
		return quality

	def coverage_args(self, common=False):
		"""{'min_coverage': the smallest coverage chosen} when it is not the default (the series, their comparison, the
		anomalies, the trend table, the recovery and the export of the series), and {'common_pixels': True} when its check
		box is checked and the analysis compares steps (COMMON)."""
		least = MIN_COVERAGE[self.min_coverage.currentIndex()][1]
		return dict({} if least is None else {'min_coverage': least},
		            **({'common_pixels': True} if common and self.common_pixels.isChecked() else {}))

	def tide_args(self):
		"""{'tide': 'm2'} with Without the tide checked (the time series and the trend table), else {}."""
		return {'tide': tides.TIDES[0]} if self.tide.isChecked() else {}

	def snow_ndsi_enabled(self, v=None):
		"""The check box of the snow by its NDSI, enabled for the variables of the catalog of Sentinel-2 and Landsat with
		the snow filter checked, not for those with fixed filters nor those that measure water (sensors.snow_ndsi_of)."""
		v = v if v is not None else (self.variable.currentData() or {})
		on = (v.get('fixed_filters') is None and not v.get('custom') and v.get('sensor') in sensors.SNOW_NDSI
		      and v.get('variable') not in sensors.MEASURES['water'] and self.filters['snow'].isChecked())
		self.snow_ndsi.setEnabled(on)
		self.snow_ndsi.setToolTip('' if on else NO_SNOW_NDSI)

	def own_filters(self):
		"""The pixel filters chosen by the user: those checked in the panel and, of those that the variable chosen sets
		and greys out (set_filters), those checked before choosing it."""
		return {k: self.chosen_filters[k] if k in self.set_filters else w.isChecked() for k, w in self.filters.items()}

	def variable_index(self, current):
		"""The item of the list Variable of CURRENT: an entry of services.list_variables (the same ref and collection),
		or the start of the text of an item (the default, 'NDVI · Sentinel-2'); -1 if not there."""
		if isinstance(current, dict):
			return item_index(self.variable, test=lambda v: bool(v) and v.get('ref') == current.get('ref') and
			                  v.get('collection') == current.get('collection'))
		return self.variable.findText(current or '', Qt.MatchFlag.MatchStartsWith)

	def variable_text(self, v):
		"""The entry V of services.list_variables in the list Variable: «LSWI (= NDMI, NDII) · Landsat · 30 m · LANDSAT»."""
		return (f"{variable_name(v)} · {v['sensor']} · {v['resolution_m']} m · "
		        f"{collection_label(v['collection'], {x['collection'] for x in self.all_variables})}")

	def search_themes(self, text, best):
		"""TEXT written in the list Variable: the theme and the variable of the catalog closest to it, if it is closer than
		BEST, the closeness of those of the theme chosen (the LSWI is of the water, and NDMI may be sought in the
		vegetation). True if there is one."""
		found = [closeness(text, self.variable_text(v)) for v in self.all_variables]
		if min(found, default=FAR) >= best:
			return False
		v = self.all_variables[found.index(min(found))]
		i = item_index(self.theme, (catalog.theme_of(v['variable']) or {}).get('key'))
		if i < 0:
			return False
		self.theme.setCurrentIndex(i)
		self.variable.setCurrentIndex(max(0, self.variable_index(v)))
		return True

	def fill_variables(self, choose=None):
		"""The variables of the theme chosen (all of them with «All the variables»), keeping the one chosen if it is
		there; else CHOOSE (the start of its text) or the first one. In the themes of the data of Earth Engine outside
		the catalog, only the entry of those data (custom_entry), with their options instead of the list."""
		key = self.theme.currentData()
		was = self.variable.currentData() or {}
		# the one chosen, by its ref and collection (not the start of its text: the Chl-a of Aqua and of Terra), or CHOOSE
		current = (self.catalog_choice if was.get('custom') else was) or choose
		self.variable.blockSignals(True)
		self.variable.clear()
		if key in self.data_themes:
			self.catalog_choice = current  # chosen again back in a theme of the catalog
			self.variable.addItem(tr('Earth Engine data (by its ID)'), self.custom_entry())
			self.variable.blockSignals(False)
			self.show_data()
			if hasattr(self, 'where'):  # built: the options of the data
				self.variable_changed()
			return
		for v in self.all_variables:
			if key is not None and (catalog.theme_of(v['variable']) or {}).get('key') != key:
				continue
			self.variable.addItem(self.variable_text(v), v)
			self.variable.setItemData(self.variable.count() - 1, f"{v['name']} ({v['unit']}), {v['dates']}",
			                          Qt.ItemDataRole.ToolTipRole)
		self.variable.setCurrentIndex(max(0, self.variable_index(current)))
		self.variable.blockSignals(False)
		self.show_data()
		if hasattr(self, 'where'):  # built: the options of the variable chosen
			self.variable_changed()

	def record_dates(self):
		"""(first, last day) of the images of the variable chosen, YYYY-MM-DD, after the catalog (monitoreo.coverage: the
		copy of the Earth Engine data catalog): until today if they go on; None for a fixed layer without dates and for
		data whose dates are not known."""
		v = self.variable.currentData() or {}
		if v.get('static'):
			return None
		if v.get('custom'):
			found = coverage.record_of_asset(assets.normalize(v.get('asset') or ''))
		elif v.get('ref') is not None:
			found = coverage.record(catalog.find(None, ref=v['ref']))
		else:
			return None
		if not found:
			return None
		today = QDate.currentDate().toString('yyyy-MM-dd')
		return found[0], min(found[1] or today, today)

	def put_whole_record(self):
		"""The button «Whole record»: the period, from the first to the last image of the variable chosen."""
		found = self.record_dates()
		if not found:
			self.message('The dates of the images are not known, or it is a fixed layer without dates', 'Warning')
			return
		self.start.setDate(QDate.fromString(found[0], 'yyyy-MM-dd'))
		self.end.setDate(QDate.fromString(found[1], 'yyyy-MM-dd'))

	def whole_record_enabled(self):
		"""The button «Whole record», with the dates of the variable chosen in its tooltip; greyed out without them."""
		found = self.record_dates()
		self.whole_record.setEnabled(bool(found))
		self.whole_record.setToolTip(tr('The period, from the first to the last image of the variable: {start} to {end}').format(
			start=found[0], end=found[1]) if found else
			tr('The dates of the images are not known, or it is a fixed layer without dates'))

	def landcover_group(self, s, main):
		"""The land cover mask (monitoreo.landcover), before the variable: a group that unfolds when checked, with the
		land cover map, its year and the broad land covers, each with the classes of the map in it, to leave out of every
		result, or the only ones to keep (a condition of where)."""
		box = QgsCollapsibleGroupBox('Land cover mask')
		box.setCheckable(True)
		box.setChecked(str(s.value(SETTINGS + 'landcover_on', 'false')).lower() == 'true')
		box.setCollapsed(not box.isChecked())
		box.toggled.connect(lambda on: box.setCollapsed(not on))
		self.landcover_box = box
		f = QFormLayout(box)
		self.landcover_map = QComboBox()
		for m in landcover.maps():
			self.landcover_map.addItem(f"{m['name']} · {m['m']} m · {m['coverage']}", m['key'])
		self.landcover_map.setCurrentIndex(max(0, self.landcover_map.findData(s.value(SETTINGS + 'landcover_map',
		                                                                              'WorldCover'))))
		f.addRow(tr('Map'), info(self.landcover_map, HELP['landcover_map']))
		self.landcover_year = QComboBox()
		f.addRow(tr('Year'), self.landcover_year)
		self.landcover_classes = QgsCheckableComboBox()
		self.landcover_classes.setDefaultText(tr('choose the land covers'))
		self.landcover_use = combo(LANDCOVER_USES)
		self.landcover_use.setCurrentIndex(max(0, self.landcover_use.findData(s.value(SETTINGS + 'landcover_use', 'exclude'))))
		# the land covers checked to leave out and to keep, apart: those left out are not to be kept when the use changes
		self.landcover_chosen = {use: [int(k) if k.isdigit() else k  # a class of the map (its code), or a broad land cover
		                               for k in str(s.value(SETTINGS + 'landcover_' + use, default) or '').split(',') if k]
		                         for use, default in (('exclude', 'water,built'), ('classes', ''))}
		self.landcover_shown = self.landcover_use.currentData()
		self.landcover_checked = set()  # the items checked, as they were (see landcover_toggled)
		self.landcover_syncing = False
		self.fill_landcover_classes()
		# of the model: checkedItemsChanged of the box is only of the clicks
		self.landcover_classes.model().itemCheckStateChanged.connect(lambda *index: self.landcover_toggled())
		self.landcover_use.currentIndexChanged.connect(self.landcover_use_changed)
		f.addRow(tr('Pixels'), self.landcover_use)
		f.addRow(tr('Land covers'), info(self.landcover_classes, self.landcover_help))
		self.fill_landcover_years(s.value(SETTINGS + 'landcover_year', ''))
		self.landcover_map.currentIndexChanged.connect(self.landcover_map_changed)
		main.addWidget(box)

	def landcover_use_changed(self, i=None):
		"""The land covers checked for the use chosen (to leave out or to keep), keeping those of the other one."""
		use = self.landcover_use.currentData()
		self.landcover_chosen[self.landcover_shown] = self.landcovers_checked()
		self.landcover_shown = use
		self.check_landcovers(self.landcover_chosen[use])

	def landcover_map_changed(self, i=None):
		"""Another land cover map: its years and its classes. The codes checked were classes of the map before (10 is
		another class in another map), so only the broad land covers stay."""
		self.landcover_chosen[self.landcover_shown] = self.landcover_items()  # still those of the map before
		self.landcover_chosen = {use: [k for k in chosen if isinstance(k, str)] for use, chosen in self.landcover_chosen.items()}
		self.fill_landcover_classes()
		self.fill_landcover_years()

	def fill_landcover_classes(self):
		"""The list «Land covers»: the broad land covers and, under each one with several classes of the map chosen, those
		classes (the codes of the map, e.g. 324 Transitional woodland-shrub), with those chosen checked."""
		m, box = landcover.find(self.landcover_map.currentData()), self.landcover_classes
		self.landcover_syncing = True
		box.clear()
		for c in landcover.classes():
			codes = landcover.codes(m, [c['key']])
			box.addItemWithCheckState(c[lang()], Qt.CheckState.Unchecked, c['key'])
			box.setItemData(box.count() - 1, c['help'], Qt.ItemDataRole.ToolTipRole)
			for code in codes if len(codes) > 1 else ():
				box.addItemWithCheckState(f"  {code} {m['names'][str(code)]}", Qt.CheckState.Unchecked, code)
		self.landcover_syncing = False
		self.check_landcovers(self.landcover_chosen[self.landcover_shown])

	def check_landcovers(self, chosen):
		"""Check in the list the land covers CHOSEN (broad ones, with all their classes, and codes of the map)."""
		m, box = landcover.find(self.landcover_map.currentData()), self.landcover_classes
		inside = set(landcover.codes(m, chosen))
		self.landcover_syncing = True
		for j in range(box.count()):
			k = box.itemData(j)
			codes = {k} if isinstance(k, int) else set(landcover.codes(m, [k]))
			on = k in chosen or bool(codes) and codes <= inside  # a broad land cover with all its classes checked is checked
			box.setItemCheckState(j, Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
		self.landcover_syncing = False
		self.landcover_checked = set(self.landcover_items())

	def landcover_toggled(self):
		"""An item of the list checked or unchecked: a broad land cover, with all its classes; a class unchecked leaves
		its broad land cover with the others."""
		if self.landcover_syncing:
			return
		m = landcover.find(self.landcover_map.currentData())
		now, was = set(self.landcover_items()), self.landcover_checked
		for k in now ^ was:
			key = m['classes'][str(k)] if isinstance(k, int) else k
			if isinstance(k, str):  # its classes as it
				codes = set(landcover.codes(m, [k]))
				now = now | codes if k in now else now - codes
			elif k not in now:
				now = now - {key}
		self.check_landcovers(now)

	def landcover_items(self):
		"""The items checked in the list: keys, and codes as numbers (checkedItemsData gives texts)."""
		box = self.landcover_classes
		return [box.itemData(j) for j in range(box.count()) if box.itemCheckState(j) == Qt.CheckState.Checked]

	def landcovers_checked(self):
		"""The land covers checked in the list: the broad ones, and the codes of the classes of the others."""
		m = landcover.find(self.landcover_map.currentData())
		checked = self.landcover_items()
		return [k for k in checked if isinstance(k, str) or m['classes'][str(k)] not in checked]

	def fill_landcover_years(self, year=None):
		"""The years of the land cover map chosen, keeping YEAR (or the year chosen) if the map has it; otherwise its
		last one (for Dynamic World, the last whole year)."""
		m = landcover.find(self.landcover_map.currentData())
		year = str(year or self.landcover_year.currentData() or '')
		self.landcover_year.blockSignals(True)
		self.landcover_year.clear()
		for y in reversed(landcover.years(m)):
			self.landcover_year.addItem(str(y), y)
		i = self.landcover_year.findData(int(year)) if year.isdigit() else -1
		self.landcover_year.setCurrentIndex(i if i >= 0 else self.landcover_year.findData(landcover.default_year(m)))
		self.landcover_year.blockSignals(False)

	def landcover_help(self):
		"""The help of «Land covers»: the classes of the map chosen that are each broad land cover."""
		m = landcover.find(self.landcover_map.currentData())
		rows = []
		for c in landcover.classes():
			codes = sorted((code for code, k in m['classes'].items() if k == c['key']), key=int)
			names = ', '.join(f"{code} {m['names'][code]}" for code in codes) or 'none'
			rows.append(f"<li><b>{esc(c[lang()])}</b>: {esc(names)}</li>")
		return HELP['landcover'] + f"<p>The classes of {esc(m['name'])} in each:</p><ul>{''.join(rows)}</ul>"

	def landcover_args(self):
		"""The land cover condition of where of the group «Land cover mask» (see monitoreo.landcover), or None if it is
		off."""
		if not self.landcover_box.isChecked():
			return None
		keys = self.landcovers_checked()
		if not keys:
			raise ValueError('Land cover mask: check the land covers to leave out or to keep (or uncheck the mask)')
		return {'landcover': self.landcover_map.currentData(), 'year': self.landcover_year.currentData(),
		        self.landcover_use.currentData(): keys}

	def where_args(self, period=None):
		"""The checked conditions of «Only the pixels where» (see monitoreo.variable.where_specs), or None. Those of
		variables with dates are the mean over the period of the panel (or PERIOD: the first and the last day), fixed
		in each condition, so that the maps of each step of a series, and the other period of a comparison, keep the
		same pixels."""
		out = []
		for c in self.where:
			if not c['on'].isChecked():
				continue
			v = c['variable'].currentData()
			if v.get('categorical'):  # its classes to keep or to leave out (checked here, without Earth Engine)
				entry = catalog.find(v['variable'], v['sensor'])
				if not c['codes'].text().strip():
					raise ValueError(f"Only the pixels where: give the codes of the classes of {v['variable']} (Classes…)")
				codes = categorical.check(entry, c['codes'].text(), c['keep'].currentData())
				out.append({'variable': v['variable'], 'sensor': v['sensor'], c['keep'].currentData(): codes})
				continue
			limits = {}
			for key in ('min', 'max'):
				text = c[key].text().strip().replace(',', '.')
				if text:
					try:
						limits[key] = float(text)
					except ValueError:
						raise ValueError(f"Only the pixels where: the {key} of {v['variable']} is not a number: {text}")
			if not limits:
				raise ValueError(f"Only the pixels where: give a min, a max or both for {v['variable']}")
			cond = {'variable': v['variable'], 'sensor': v['sensor'], 'collection': v['collection'], **limits}
			if not v.get('static'):
				cond['period'] = list(period or (self.start.date().toString('yyyy-MM-dd'),
				                                 self.end.date().toString('yyyy-MM-dd')))
			out.append(cond)
		lc = self.landcover_args()  # the land covers left out or kept: a map of a year, not the period
		if lc:
			out.append(lc)
		return out or None

	def where_changed(self):
		"""The unit of each condition of «Only the pixels where», and the period on when a condition needs it (a
		variable with dates filtering a fixed layer)."""
		for c in self.where:
			v = c['variable'].currentData() or {}
			klass = bool(v.get('categorical'))  # class codes: the classes to keep or to leave out, not min and max
			c['unit'].setText('' if klass else v.get('unit') or '')
			for key in ('variable', 'min', 'max', 'keep', 'codes', 'pick'):
				c[key].setEnabled(c['on'].isChecked())
			for w in (c['min'], c['max']) + c['labels']:
				w.setVisible(not klass)
			for key in ('keep', 'codes', 'pick'):
				c[key].setVisible(klass)
		self.variable_changed()

	def pick_class(self, c):
		"""The list of the classes of the categorical layer of the condition C of «Only the pixels where» (code and name),
		to add the code of the class chosen to its codes."""
		v = c['variable'].currentData() or {}
		if not v.get('categorical'):
			return
		items = [f"{x['code']} {x['name']}" for x in services.list_classes(v['variable'], v['sensor'])]
		item, ok = QInputDialog.getItem(self, f"Classes of {v['variable']}", tr('Class (code and name):'), items, 0, False)
		if ok and item:
			given = [x.strip() for x in c['codes'].text().replace(';', ',').split(',') if x.strip()]
			code = item.split(' ', 1)[0]
			if code not in given:
				c['codes'].setText(', '.join(given + [code]))

	# Tasks ------------------------------------------------------------------------------------------------------

	def run_task(self, description, work, done, ee=True):
		"""Run WORK() in a QGIS task and DONE(result) in the main thread; errors go to the message bar. The log of the
		plugin (sendlogs) has the task, its end and, if it failed, its traceback. Without EE, WORK does not use Earth
		Engine (a download from the web): it is not started."""
		self.save_settings()
		project = self.project.text().strip() or None

		def run(task):
			if not ee:
				return (work(),)
			# a tool of MonitorEO, for its broker (a monitoreo older than the plugin, found first, has no set_app)
			getattr(services, 'set_app', lambda name: None)('qgis')
			services.init(project, shared=not project, warn=False)  # an empty field: the shared account of MonitorEO
			return (work(),)

		def finished(exception, result=(None,)):
			# QGIS passes no result at all when it is empty (a search that finds nothing): inside a tuple, it never is
			result, = result
			self.tasks = [t for t in self.tasks if t is not task]
			if isinstance(exception, services.TooManyPixels):  # nothing computed: until the user closes it
				sendlogs.write({'task': description, 'end': 'too many pixels'})
				self.message(too_many_text(description, exception), 'Warning', 0)
				return
			if exception is not None:
				sendlogs.write_failure(description, exception)
				# why it failed, perhaps (not for the errors of its arguments): Earth Engine in restricted mode
				quota = None if isinstance(exception, (ValueError, KeyError, TypeError)) else quota_text()
				self.message(f'{description}: {exception}' + (f' {quota}' if quota else ''), 'Critical', 15)
				return
			try:
				done(result)
			except Exception as e:
				sendlogs.write_failure(f'{description} (showing its result)', e)
				self.message(f'{description}: {e}', 'Critical', 15)
			else:
				sendlogs.write({'task': description, 'end': 'done'})
			warned = result_warnings(result)
			if warned:  # days without images, Landsat not harmonized...: the window of the result shows them too
				self.message(warned_text(description, warned), 'Warning', 30)
			quota = quota_text(once=True)
			if quota:  # Earth Engine has put the project in restricted mode: once each time
				self.message(quota, 'Warning', 60)

		task = QgsTask.fromFunction(description, run, on_finished=finished)
		self.tasks.append(task)
		QgsApplication.taskManager().addTask(task)
		sendlogs.write({'task': description, 'account': 'own project' if project else 'shared'})
		self.message(f'{description}…', 'Info', 3)
		return task

	def connect(self):
		self.run_task('Connect to Earth Engine', lambda: (services.project(), services.shared()),
		              lambda r: self.message(f'Connected to Earth Engine with the shared account of MonitorEO '
		                                     f'(project {r[0]})' if r[1] else
		                                     f'Connected to Earth Engine with your account (project {r[0]})', 'Success'))

	def list_projects(self, signed_in=False):
		"""The Google Cloud projects of the account of Authenticate… registered in Earth Engine
		(services.own_projects), in a menu under the button Projects…: the one chosen goes to the field Project.
		SIGNED_IN: right after signing in (then nothing is said when none is found)."""
		known = [self.project.text().strip()] if self.project.text().strip() else []

		def finished(exception, result=None):
			self.tasks = [t for t in self.tasks if t is not task]
			if exception is not None:
				self.message(f'Your projects: {exception}', 'Warning', 15)
				return
			found = result['projects']
			if not found:
				if not signed_in:
					self.message('No project of your Google account registered in Earth Engine was found (Google does '
					             'not let MonitorEO list them all): write yours in Project, or register one at '
					             + result['register'], 'Warning', 30)
				return
			menu = QMenu(self.projects_button)
			for p in found:
				label = p['project'] + (f" ({p['name']})" if p['name'] and p['name'] != p['project'] else '')
				action = menu.addAction(label + (' · commercial' if p['registration'] == 'commercial' else ''))
				action.triggered.connect(lambda checked=False, project=p['project']: self.project.setText(project))
			menu.addSeparator()
			action = menu.addAction(tr('Shared account of MonitorEO (empty project)'))
			action.triggered.connect(lambda checked=False: self.project.setText(''))
			menu.exec(self.projects_button.mapToGlobal(self.projects_button.rect().bottomLeft()))

		task = QgsTask.fromFunction('Your projects of Earth Engine', lambda t: services.own_projects(known),
		                            on_finished=finished)
		self.tasks.append(task)
		QgsApplication.taskManager().addTask(task)

	def authenticate(self):
		def work():
			import ee
			ee.Authenticate(auth_mode='localhost', force=True)
			return True

		def finished(exception, result=None):
			self.tasks = [t for t in self.tasks if t is not task]
			if exception is not None:
				self.message(f'Authentication: {exception}', 'Critical', 10)
				return
			self.message('Authenticated with Earth Engine: choose your project', 'Success', 10)
			self.list_projects(signed_in=True)

		task = QgsTask.fromFunction('Authenticate with Earth Engine', lambda t: work(), on_finished=finished)
		self.tasks.append(task)
		QgsApplication.taskManager().addTask(task)
		self.message('Sign in with your Google account in the browser', 'Info', 10)

	def search_wdpa(self):
		text = self.wdpa_text.text().strip()
		if not text:
			return

		def done(parks):
			self.wdpa.clear()
			for p in parks:
				self.wdpa.addItem(f"{p['NAME']} · {p.get('DESIG', '')} · {p.get('COUNTRY') or p.get('ISO3', '')} · {p.get('REP_AREA', 0):,.0f} km² "
				                  f"(WDPA {p['SITE_ID']})" + (  # areas.is_coarse_outline
				                  ' · ' + tr('only {} vertices, maybe an approximate outline').format(p['VERTICES']) if p.get('COARSE_OUTLINE') else ''),
				                  int(p['SITE_ID']))
			what = ('Ramsar site', 'Ramsar sites') if more else ('protected area', 'protected areas')
			add = ': Add puts the one chosen with those of the region' if self.wdpa_areas and parks else ''
			self.message(*found_text(parks, text, *what, add))

		more = {'designation': 'ramsar'} if self.ramsar.isChecked() else {}
		self.run_task('Search protected areas', lambda: services.find_protected_areas(text, 30, **more), done)

	def add_wdpa(self):
		"""Add the protected area chosen in the list Area to those of the region."""
		area = self.wdpa.currentData()
		if area is None:
			self.message('Search for a protected area and choose it in the list, then add it', 'Warning')
			return
		if any(i == area for _, i in self.wdpa_areas):
			self.message('That area is already in the region', 'Info', 4)
			return
		self.set_wdpa_areas(self.wdpa_areas + [(self.wdpa.currentText(), area)])

	def set_wdpa_areas(self, added):
		"""The protected areas ADDED to the region ([(text, ID)]; [] for the one chosen in the list), under the list."""
		self.wdpa_areas = list(added)
		self.wdpa_added.put([wdpa_short(text, i) for text, i in self.wdpa_areas], [text for text, _ in self.wdpa_areas])
		self.refresh_titles()

	def admin_level_changed(self):
		"""Level 3, the municipalities of Spain: the country is Spain (ESP), greyed out, and the text a name or a code
		of the INE; back at levels 1 and 2 (FAO GAUL 2025, any country), the country written before."""
		spain = self.admin_level.currentData() == municipalities.LEVEL
		if spain == self.admin_country.isEnabled():  # from FAO GAUL to the municipalities of Spain, or back
			if spain:
				self.admin_country_typed = self.admin_country.text()
			self.admin_country.setText(municipalities.COUNTRY if spain else self.admin_country_typed)
		self.admin_country.setEnabled(not spain)
		self.admin_country.setToolTip(ADMIN_SPAIN_TIP if spain else ADMIN_COUNTRY_TIP)
		self.admin_text.setPlaceholderText(ADMIN_HINTS[self.admin_level.currentData()])

	def search_admin(self):
		"""The administrative units of the level chosen with the text in their name, in the list Unit: those of FAO
		GAUL 2025 (levels 1 and 2, in the country if given) in a task, since they are searched in Earth Engine; the
		municipalities of Spain (level 3; also by their code of the INE) at once, from the index of the package,
		without Earth Engine."""
		text, level = self.admin_text.text().strip(), self.admin_level.currentData()
		country = self.admin_country.text().strip().upper() or None
		if not text:
			return
		spain = level == municipalities.LEVEL

		def done(units):
			self.admin.clear()
			for u in units:
				self.admin.addItem(*admin_item(u, level))
			what = ('municipality of Spain', 'municipalities of Spain') if spain else \
				('administrative unit', 'administrative units')
			add = ''
			if self.admin_units:  # the region stays that of the units added, all of one level
				add = ': Add puts the one chosen with those of the region' if self.admin_units[0][1][0] == level else \
					': the region is still that of the units added, of another level; press Clear to change it'
			self.message(*found_text(units, text, *what, add if units else '',
			                         services.level_hint(units, text, level, country, ISLAND_REGION),
			                         services.island_hint(units, text, ISLAND_REGION)))

		if spain:  # no Earth Engine: no task, and the country is Spain
			try:
				done(services.find_admin_units(text, level, None, 30))
			except Exception as e:  # to the message bar, as the errors of run_task
				self.message(f'Search municipalities: {e}', 'Critical', 15)
			return
		self.run_task('Search administrative units', lambda: services.find_admin_units(text, level, country, 30), done)

	def add_admin(self):
		"""Add the unit chosen in the list Unit to those of the region (all of one level: a region has one key)."""
		unit = self.admin.currentData()
		if unit is None:
			self.message('Search for an administrative unit and choose it in the list, then add it', 'Warning')
			return
		unit = tuple(unit)
		if any(tuple(u) == unit for _, u in self.admin_units):
			self.message('That unit is already in the region', 'Info', 4)
			return
		if self.admin_units and self.admin_units[0][1][0] != unit[0]:
			self.message('The units of a region are all of the same level: clear those added to begin with another level',
			             'Warning')
			return
		self.set_admin_units(self.admin_units + [(self.admin.currentText(), unit)])

	def set_admin_units(self, units):
		"""The administrative UNITS added to the region ([(text, (level, code))]; [] for the one chosen in the list), with
		their names under the list."""
		self.admin_units = list(units)
		self.admin_added.put([admin_name(text) for text, _ in self.admin_units])
		self.refresh_titles()

	def choose_effis(self):
		"""Choose the burnt area of EFFIS of the ID written (or those of several, as one region), at once; then its place, first
		day and hectares come from EFFIS, without Earth Engine, and the map moves to it. An ID that EFFIS does not have
		leaves the list, and the one chosen before it comes back."""
		text = self.effis_ids.text().strip()
		if not text:
			return
		if not re.fullmatch(r'\d+(?:[\s,;]+\d+)*[\s,;]*', text):
			self.effis_ids.clear()
			self.message(f'Burnt area: its ID is a number, or several with commas (203085, 50364), not "{text}"', 'Warning')
			return
		ids = list(dict.fromkeys(int(i) for i in re.findall(r'\d+', text)))
		value = ids[0] if len(ids) == 1 else ids
		self.effis_ids.clear()  # taken: it is the one chosen in the list
		before = self.effis.currentData()
		self.add_choice(self.effis, value, f"EFFIS {', '.join(map(str, ids))}")

		def find():
			try:
				return perimeters.burnt_areas_of(ids)
			except ValueError as e:  # no such burnt area, or EFFIS does not answer
				return str(e)

		def done(found):
			i = item_index(self.effis, value)
			if isinstance(found, str):
				if i >= 0:
					chosen = i == self.effis.currentIndex()
					self.effis.removeItem(i)
					if chosen:  # the one before it, or none: never another one of the list
						self.effis.setCurrentIndex(item_index(self.effis, before) if before is not None and before != value else -1)
				self.message(f'Burnt area: {found}', 'Warning', 10)
				return
			if i >= 0:
				self.effis.setItemText(i, ' + '.join(effis_item(a)[0] for a in found))
			boxes = [a['bounds'] for a in found if a.get('bounds')]
			if boxes and i == self.effis.currentIndex():
				self.zoom_to(QgsRectangle(min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes),
				                          max(b[3] for b in boxes)), QgsCoordinateReferenceSystem('EPSG:4326'))

		self.run_task('Burnt area of EFFIS', find, done, ee=False)

	def search_effis(self):
		"""The burnt areas of EFFIS that touch the map extent (that began in the year written, of at least the
		hectares written), the largest first, in the list Burnt area: from the services of EFFIS, without Earth
		Engine."""
		year, least = self.effis_year.text().strip(), self.effis_min.text().strip().replace(',', '.')
		if year and not re.match(r'^(19|20)\d\d$', year):
			self.message(f'Burnt area: the year is a number, e.g. 2022, not "{year}"', 'Warning')
			return
		try:
			least = float(least) if least else None
		except ValueError:
			self.message(f'Burnt area: the minimum hectares are a number, not "{least}"', 'Warning')
			return
		canvas = self.iface.mapCanvas()
		wgs84 = QgsCoordinateReferenceSystem('EPSG:4326')
		r = QgsCoordinateTransform(canvas.mapSettings().destinationCrs(), wgs84,
		                           QgsProject.instance()).transformBoundingBox(canvas.extent())
		bbox = [r.xMinimum(), r.yMinimum(), r.xMaximum(), r.yMaximum()]
		dates = (f'{year}-01-01', f'{year}-12-31') if year else (None, None)

		def done(result):
			found, notes = result
			self.effis.clear()
			for a in found:
				self.effis.addItem(*effis_item(a))
			text = f'{counted(len(found), "burnt area", "burnt areas")} of EFFIS in the map extent' if found else \
				'No burnt area of EFFIS in the map extent: move the map, change the year or write its ID'
			if notes:  # the years that could not be searched
				self.message('<br>'.join([tr(text)] + [esc(n) for n in notes]), 'Warning', 15)
			else:
				self.message(text, 'Info', 4)

		self.run_task('Search burnt areas (EFFIS)', lambda: coverage.noted(
			services.find_burnt_areas, {'bbox': bbox}, start=dates[0], end=dates[1], min_area_ha=least, limit=50), done, ee=False)

	def search_seas(self):
		"""The oceans and seas with the text in their name (in English, any case and accents; or an MRGID), in the list
		Sea, at once: from the index of the package, without Earth Engine."""
		text = self.sea_text.text().strip()
		if not text:
			return
		self.sea.clear()
		found = services.find_seas(text, 30)
		for s in found:
			self.sea.addItem(*sea_item(s))
		self.message(f'{counted(len(found), "sea", "seas")} with "{text}"' if found else
		             f'No sea with "{text}": write its English name (e.g. Alboran, Biscay, Mediterranean)', 'Info', 4)

	def other_period(self):
		"""(first day, last day) of the period to compare with the reference one, or None."""
		if not self.compare_on.isChecked() or (self.variable.currentData() or {}).get('static'):
			return None
		return self.other_start.date().toString('yyyy-MM-dd'), self.other_end.date().toString('yyyy-MM-dd')

	def add_result(self, res):
		"""Keep a result (series, trends, comparison or burn severity) in the list of the session and open its
		window."""
		self.series.append(res)
		self.update_series_list()
		self.series_list.setCurrentIndex(self.series_list.count() - 1)
		self.show_series()

	def series_call(self):
		"""The time series of the panel ('time_series', its arguments) or, with Compare with, the comparison of its
		periods ('compare_series'); ValueError if the fields are not valid."""
		region, var = self.region(), self.variable_args()
		step, metric, stat = self.step.currentData(), self.ts_metric.currentData(), self.stat.currentData()
		other = self.other_period()
		if other and self.ring_on.isChecked():
			raise ValueError('The control ring is for the time series of the region, not the comparison of two periods: '
			                 'uncheck Compare with or Control ring')
		if other:
			if self.tide.isChecked():
				raise ValueError('Without the tide is for the time series of the whole period, not the comparison of two periods: '
				                 'uncheck one of them')
			if step not in trends.STEPS:
				raise ValueError('To compare periods, choose the step Monthly, 16 days or Annual')
			return 'compare_series', dict(region=region, **var, other_start=other[0], other_end=other[1], step=step,
			                              metric=metric, stat=stat, **self.coverage_args(common=True))
		doy = self.doy.isChecked() and step != 'annual'  # a line per year: not with a value per year
		if doy and self.ring_on.isChecked():
			raise ValueError('The control ring is for the series by date, not the chart by day of the year: uncheck '
			                 'Line per year or Control ring')
		profile = self.doy_args(var) if doy else {}
		if profile.get('other_variable'):
			# each axis with the filters the user chose, not the greyed out ones of the variable of the left axis (all of
			# them with the SCF, the CF and the data by ID, which ignore them; that of what it measures with the NDSI...),
			# as 'auto': each variable leaves out the filter of what it measures, e.g. the snow of the NDSI, not the NDVI
			quality = self.quality_args(own=True, auto=True, right=True)
			if not (self.variable.currentData() or {}).get('topographic'):  # greyed out: not for the left axis
				quality.pop('topographic', None)  # (the right axis gets it only if it can, services._other_spec)
			if not self.snow_ndsi.isEnabled():  # the snow by its NDSI, likewise
				quality.pop('snow_ndsi', None)
			if not self.landsat7.isEnabled():  # Landsat 7 after 2003, likewise (services._other_spec)
				quality.pop('landsat7', None)
			# harmonize is only there as false (unchecked): kept, as services._other_spec passes it on to the right axis
			var = dict(var, quality=quality)
		return 'time_series', dict(region=region, **var, step=step, metric=metric, stat=stat, doy=doy, **profile,
		                           **self.coverage_args(), **self.ring_args(), **self.tide_args())

	def control_args(self, region):
		"""{'affected', 'control'}: the names of two features of the layer of REGION (Region → Layer, by its field of
		names) given in Affected and Control, a control of its own instead of the ring (services.recovery_metrics);
		{} without them; ValueError if only one is given, with Control ring, or if the layer has no such feature."""
		names = {k: w.text().strip() for k, w in (('affected', self.recovery_affected),
		                                         ('control', self.recovery_control))}
		if not any(names.values()):
			return {}
		if not all(names.values()):
			raise ValueError('Give both names, Affected and Control (two features of the layer of the region), or '
			                 'neither')
		if self.ring_on.isChecked():
			raise ValueError('The control is the ring (Control ring) or a feature of the layer (Affected and Control), '
			                 'not both: uncheck Control ring or empty Affected and Control')
		features = (region.get('geojson') or {}).get('features') if isinstance(region, dict) else None
		if features is None:
			raise ValueError('Affected and Control are the names of two features of a layer: choose Region → Layer')
		if not self.name_field.currentField():
			raise ValueError('Affected and Control are names of the field of names of the layer: choose that field in '
			                 'Region → Layer')
		have = [str((f.get('properties') or {}).get('name')) for f in features]
		for k, v in names.items():
			if v not in have:
				raise ValueError(f'{v} is not a feature of the region (its field of names gives: {", ".join(have)}; '
				                 'with features selected in the layer, select both or none)')
		return names

	def update_recovery_ring(self, *_):
		"""The control ring of Time series as the group of the recovery says it: «on, 150 m + 1500 m» (gap + width) or «off»."""
		self.recovery_ring.setText(f"{tr('on')}, {self.ring_gap.value():.0f} m + {self.ring_width.value():.0f} m"
		                           if self.ring_on.isChecked() else tr('off'))

	def ring_args(self):
		"""{'ring': {gap, width}} (in metres; with exclude, if there is something to leave out) when Control ring is checked, else {}."""
		if not self.ring_on.isChecked():
			return {}
		ring = {'gap': self.ring_gap.value(), 'width': self.ring_width.value()}
		exclude = exclude_of(self.ring_exclude.text())
		if exclude:
			ring['exclude'] = exclude
		ring_control.check(ring)  # before Earth Engine
		return {'ring': ring}

	def anomalies_call(self):
		"""The standardized anomalies of the time series of the panel ('anomalies', its arguments: the step, metric and
		statistic of Time series, the reference period, empty for the whole one, and the threshold); ValueError if the
		fields are not valid."""
		region, var = self.region(), self.variable_args()
		ref = [self.anomaly_start.text().strip(), self.anomaly_end.text().strip()]
		if any(ref) and not all(ref):
			raise ValueError('Give both days of the reference period (YYYY-MM-DD, or two years), or neither for the '
			                 'whole period')
		args = dict(region=region, **var, step=self.step.currentData(), metric=self.ts_metric.currentData(),
		            stat=self.stat.currentData(), reference=ref if all(ref) else None,
		            threshold=round(self.anomaly_threshold.value(), 2), **self.coverage_args(common=True))
		ref = services.anomaly.check(args['step'], args.get('start'), args.get('end'), args['reference'],
		                             args['threshold'])[1]
		if args['reference']:  # two years are their days
			args['reference'] = [day.isoformat() for day in ref]
		return 'anomalies', args

	def recovery_call(self):
		"""The recovery after a disturbance ('recovery_metrics', its arguments: the event, step, years of the reference
		and equilibrium of its group, the metric and statistic of Time series and, with Control ring, the ring of the
		region as the control); ValueError if the fields are not valid."""
		region, var = self.region(), self.variable_args()
		args = dict(region=region, **var, event=self.recovery_event.text().strip(),
		            step=self.recovery_step.currentData(), metric=self.ts_metric.currentData(),
		            stat=self.stat.currentData(), reference_years=self.recovery_years.value(),
		            equilibrium=round(self.recovery_equilibrium.value(), 3), **self.coverage_args(common=True), **self.ring_args(),
		            **self.control_args(region))
		if self.recovery_direction.currentData():  # by default, that of the first year after the event
			args['direction'] = self.recovery_direction.currentData()
		season = args.get('season')
		if args['step'] == 'annual':  # that of the snow melt-out day, when none is given
			season = services.season_used(args.get('variable'), args.get('sensor'), season)
		services.recovery.check(args['step'], args['event'], args.get('start'), args.get('end'),
		                        args['reference_years'], args['equilibrium'], season)
		return 'recovery_metrics', args

	def run_anomalies(self):
		"""The standardized anomalies (services.anomalies, see anomalies_call), in a window with their chart, table and
		episodes."""
		call = self.call_of('anomalies')
		if not call:
			return
		analysis, args = call
		tmp = tempfile.mkdtemp(prefix='monitoreo_')

		def work():
			return services.anomalies(csv=os.path.join(tmp, 'anomalies.csv'), **args)

		def done(res):
			from monitoreo import charts
			from .results import season_of
			if not any(r['z'] is not None for r in res['rows']):
				self.message('No step has a z: the reference needs at least 3 years with a value of each part of the '
				             'year', 'Warning')
				return
			path = os.path.join(tmp, 'anomalies.png')
			try:  # in the main thread (matplotlib)
				charts.anomalies_png(res['rows'], res['threshold'], path, res['title'], source=res.get('data_source'),
				                     colours=res['colours'], season=season_of(res), step=res.get('step'))
				res['chart'] = path
			except ImportError:
				res['chart'] = None
			res.update(kind='anomalies', label=f"Anomalies: {res['title']}", call=parameters.make(analysis, args),
			           args=args, maps=anomaly_maps(res))
			self.add_result(res)

		self.run_task(f"Standardized anomalies of {data_name(args)}", work, done)

	def run_recovery(self):
		"""The recovery after a disturbance (services.recovery_metrics, see recovery_call), in a window with its chart
		and the table of its metrics."""
		call = self.call_of('recovery')
		if not call:
			return
		analysis, args = call
		tmp = tempfile.mkdtemp(prefix='monitoreo_')

		def work():
			return services.recovery_metrics(csv=os.path.join(tmp, 'recovery.csv'), **args)

		def done(res):
			from .results import recovery_chart
			res.update(kind='recovery', label=f"Recovery: {res['title']}", call=parameters.make(analysis, args))
			res['chart'] = recovery_chart(res, os.path.join(tmp, 'recovery.png'))  # in the main thread, with its season
			self.add_result(res)

		self.run_task(f"Recovery of {data_name(args)}", work, done)

	def images_call(self):
		"""The count of the images and the valid observations of each step of the panel ('image_count', its arguments:
		the variable, the region and the step of Time series); ValueError if the fields are not valid."""
		return 'image_count', dict(region=self.region(), **self.variable_args(), step=self.step.currentData())

	def run_images(self):
		call = self.call_of('images')
		if not call:
			return
		analysis, args = call
		tmp = tempfile.mkdtemp(prefix='monitoreo_')

		def work():
			return services.image_count(csv=os.path.join(tmp, 'image_count.csv'), **args)

		def done(res):
			from .results import images_png
			if not res['rows']:
				self.message('The count has no steps', 'Warning')
				return
			res['chart'] = images_png(res, os.path.join(tmp, 'image_count.png'))  # in the main thread (matplotlib)
			res['label'] = f"{res['title']} · {', '.join(res['regions'])}"
			res['kind'] = 'images'
			res['call'] = parameters.make(analysis, args)
			res['args'] = dict(args)
			self.add_result(res)

		self.run_task(f"Images and observations of {data_name(args)}", work, done)

	def run_series(self):
		call = self.call_of('series')
		if not call:
			return
		analysis, args = call
		tmp = tempfile.mkdtemp(prefix='monitoreo_')
		if analysis == 'compare_series':
			return self.run_comparison(args, tmp)
		# what its maps keep (add_result_map): the arguments of the variable, the region, the step and the metric
		var = {k: v for k, v in args.items() if k not in ('stat', 'doy', 'interannual', 'other_variable', 'other_sensor',
		                                                    'other_collection')}
		name = data_name(var) + (f" and {args['other_variable']} ({args['other_sensor']})"
		                         if args.get('other_variable') else '')

		def work():
			return services.time_series(csv=os.path.join(tmp, 'series.csv'), **args)

		def done(res):
			from .results import SeriesDialog, chart_png
			if not res['rows']:
				self.message('The series has no values', 'Warning')
				return
			# the chart is drawn here, in the main thread: matplotlib in the thread of a task can crash QGIS (the
			# OpenBLAS of numpy overflows the small stack of those threads on macOS)
			res['chart'] = chart_png(res, os.path.join(tmp, 'series.png'))
			res['label'] = f"{res['title']} · {', '.join(res['regions'])}"
			res['kind'] = 'series'
			res['call'] = parameters.make(analysis, args)
			res['args'] = dict(var)
			res['maps'] = result_maps('time_series', res['args'])
			# whether its maps can also be the true colour of their images (the list Layer of its window): never for
			# the data of Earth Engine outside the catalog
			res['rgb'] = False
			if var.get('variable'):
				res['rgb'] = services.has_rgb(var['variable'], var['sensor'], var['collection'])
			self.add_result(res)

		self.run_task(f"Time series of {name}", work, done)

	def doy_args(self, var):
		"""The options of the chart by day of the year of the time series of VAR: {} for a line per year, or those of the
		seasonal profile (interannual, and other_variable and other_sensor for a variable on the right axis);
		ValueError if the right axis has the variable of the left one."""
		between, other = self.doy_interannual.currentData(), self.doy_other.currentData()
		args = {'interannual': between} if between else {}
		if other:
			if not right_axis_ok(dict(other, metric=None), None, var):
				raise ValueError(f"Right axis: {other['variable']} ({other['sensor']}) is already the variable of the "
				                 'left axis: choose another one, or None')
			args.update(other_variable=other['variable'], other_sensor=other['sensor'])
			if other.get('collection') and other['collection'] != catalog.find(other['variable'], other['sensor'])['col']:
				args['other_collection'] = other['collection']  # another than that of the variable without collection
		return args

	def doy_changed(self):
		"""Line per year: greyed out with the annual step (one value per year has no days of the year), and Between years
		and Right axis only with it; in Right axis, greyed out the variables that cannot be computed with the metric of
		the images (right_axis_ok: SCD and SMOD only with theirs, no other one with theirs) and the variable itself."""
		if not hasattr(self, 'doy_other'):  # not built yet
			return
		annual = self.step.currentData() == 'annual'
		self.doy.setEnabled(not annual)
		self.doy.setToolTip(tr('Not with the annual step: one value per year has no days of the year') if annual else
		                    DOY_TIP)
		on = self.doy.isChecked() and not annual
		for w in (self.doy_interannual, self.doy_other):
			w.setEnabled(on)
		left, metric = self.variable.currentData() or {}, self.ts_metric.currentData()
		enable_items(self.doy_other, lambda o: o is None or right_axis_ok(
			dict(o, metric=catalog.find(o['variable'], o['sensor'], o.get('collection')).get('metric')), metric, left))
		self.zenith_enabled()  # the view zenith angle of a daily NDWI or LSWI of MODIS on the right axis

	def show_series_metric(self, *_):
		"""The metric of the group Time series in the groups that compute with it (the anomalies and the recovery)."""
		text = tr('{metric} (from Time series)').format(metric=self.ts_metric.currentText())
		for label in (self.anomaly_metric, self.recovery_metric):
			label.setText(text)

	def doy_interannual_changed(self):
		"""A line per year: no variable on the right axis (a line per variable needs a metric between the years)."""
		if self.doy_interannual.currentData() is None and self.doy_other.currentData():
			self.doy_other.setCurrentIndex(0)

	def doy_other_changed(self):
		"""A variable on the right axis: a line per variable, with the median between the years if it was a line per year
		(as services.time_series)."""
		if self.doy_other.currentData() and self.doy_interannual.currentData() is None:
			self.doy_interannual.setCurrentIndex(self.doy_interannual.findData('median'))
		self.zenith_enabled()

	def run_comparison(self, args, tmp):
		"""The comparison of the periods of the time series with the arguments ARGS (see series_call)."""

		def work():
			return services.compare_series(csv=os.path.join(tmp, 'comparison.csv'), **args)

		def done(res):
			from .results import comparison_png
			if not any(r['reference'] is not None or r['other'] is not None for r in res['profile']):
				self.message('The comparison has no values', 'Warning')
				return
			res['chart'] = comparison_png(res, args['step'], os.path.join(tmp, 'comparison.png'))  # in the main thread
			res['label'] = f"Comparison: {res['title']}"
			res['kind'] = 'comparison'
			res['call'] = parameters.make('compare_series', args)
			self.add_result(res)

		self.run_task(f"Comparison of periods of {data_name(args)}", work, done)

	def variable_changed(self):
		"""The metrics of the images, fixed at the only metric of the variable if it has one, and its pixel filters,
		greyed out and checked those always on if they are fixed (the snow cover frequency: the mean, the % of the clear
		observations with snow, without clouds and water), and unchecked and greyed out that of what the variable
		measures (sensors.MEASURES: snow with the NDSI, water with the NDWI, the Chl-a, the NDCI and the WAVI, aerosols
		with the ARSL and the NDWI of Landsat). The filters chosen before come back with another variable.
		The fixed layers without dates (elevation, slope): only maps, so the period, the metrics, the filters, the time
		series and the trends greyed out. The data of Earth Engine outside the catalog (custom_entry): no pixel filters
		and, a fixed image, as those layers. The list Layer of the map, with the true colour only if it has one
		(update_map_kind)."""
		v = self.variable.currentData() or {}
		only = v.get('metric')
		static = bool(v.get('static'))
		for w, default in ((self.ts_metric, 'mean'), (self.trend_metric, 'mean'), (self.map_metric, 'median'),
		                   (self.anim_metric, 'median'), (self.change_metric, 'median')):
			for label, m in ONLY_METRICS + SUM_METRICS:  # offered only to the variable whose only metric it is, or with a total
				i = w.findData(m)
				offered = has_sum(v) if m == 'sum' else only == m
				if offered and i < 0:
					w.addItem(tr('Sum') if m == 'sum' else label, m)
				elif not offered and i >= 0:
					if w.currentIndex() == i:  # back to that of the panel: Qt would choose the one above it in the list
						w.setCurrentIndex(w.findData(default))
					w.removeItem(i)
			if only:
				w.setCurrentIndex(max(0, w.findData(only)))
			w.setEnabled(not only and not static)
			w.setToolTip(f"{v['variable']} only takes the {only}" if only else '')
		yearly = one_a_year(v)  # one value per year: the steps and the temporal aggregation, Annual (or period)
		for w, value in ((self.step, 'annual'), (self.trend_step, 'annual'), (self.anim_step, 'annual'),
		                 (self.recovery_step, 'annual')):
			if yearly:
				w.setCurrentIndex(max(0, w.findData(value)))
			w.setEnabled(not yearly)
			w.setToolTip(f"{v['variable']} has one value per year: the step is Annual" if yearly else '')
		# the temporal aggregation: each month greyed out (one value per year), not only moved to the whole period
		enable_items(self.temporal, lambda t: temporal_ok(t, yearly))
		self.temporal.setToolTip(f"{v['variable']} has one value per year: the whole period or each year" if yearly else '')
		# the table of the areas: the whole period of a fixed layer, or that or each year of one with one value per year
		enable_items(self.area_step, lambda t: t is None or not static and temporal_ok(t, yearly))
		for w in (self.compare_on, self.season_on, self.season_start, self.season_end,
		          self.temporal, self.interannual, self.series_box, self.trends_box, self.changes_box,
		          self.animation_box,
		          self.export_series_button):
			w.setEnabled(not static)
		dated = any(c['on'].isChecked() and not (c['variable'].currentData() or {}).get('static')
		            for c in getattr(self, 'where', []))  # the period of a condition with dates
		for w in (self.start, self.end):
			w.setEnabled(not static or dated)
		self.whole_record_enabled()
		for w in (self.other_start, self.other_end):
			w.setEnabled(not static and self.compare_on.isChecked())
		fixed = v.get('fixed_filters')
		self.cloud_score.setEnabled(fixed is None)
		self.cloud_score.setToolTip(NO_FILTERS if v.get('custom') else '')
		self.snow_ndsi_enabled(v)
		self.topographic.setEnabled(bool(v.get('topographic')))  # the surface reflectance of Landsat
		self.topographic.setToolTip('' if v.get('topographic') else NO_TOPOGRAPHIC)
		self.harmonize.setEnabled(bool(v.get('harmonize')))  # Landsat 5 and 7 as 8 and 9: its surface reflectance
		self.harmonize.setToolTip(self.harmonize.property('full') if v.get('harmonize') else NO_HARMONIZE)
		seven = v.get('sensor') == 'Landsat' and not v.get('custom')
		self.landsat7.setEnabled(seven)
		self.landsat7.setToolTip('' if seven else NO_LANDSAT7)
		for box in (self.landsat7_gap, self.landsat7_fill):
			box.setEnabled(seven and self.landsat7.isChecked())
		self.zenith_enabled(v)
		measured = set() if fixed is not None else \
			{f for f in sensors.FILTERS if sensors.measures(f, dict(v, index=v.get('variable')))}
		own = self.own_filters()
		self.set_filters = set(self.filters) if fixed is not None else measured
		self.chosen_filters = own if self.set_filters else None
		for k, w in self.filters.items():
			w.setChecked(k in fixed if fixed is not None else k not in measured and own[k])
			w.setEnabled(k not in self.set_filters)
			w.setToolTip('' if k not in self.set_filters else NO_FILTERS if v.get('custom') else
			             f"Fixed filters of {v['variable']}: they cannot be changed" if fixed is not None else
			             f"Off with {v['variable']}: removing the pixels with {k} would remove what it measures")
		self.update_map_kind()
		self.doy_changed()

	def update_map_kind(self):
		"""The list Layer of the group Map (the map of the variable, its true colour or both): only for the variables
		whose images have a true colour (services.has_rgb), not for the fixed layers, the data of Earth Engine outside
		the catalog nor the difference of «Compare with»; else it is the map of the variable, and its tooltip says
		why."""
		if not hasattr(self, 'map_kind'):  # not built yet
			return
		v = self.variable.currentData() or {}
		if v.get('custom'):
			why = (f"{v.get('name')}: the data of Earth Engine outside the catalog have no true colour (only the "
			       'variables of Sentinel-2 and Landsat and the cloud frequency of MODIS)')
		elif v.get('static'):
			why = f"{v['variable']} is a fixed layer, without dates: it has no images, nor true colour"
		elif not v.get('rgb'):
			why = (f"{v.get('variable')} of {v.get('sensor')} has no true colour: only the variables of Sentinel-2 and "
			       'Landsat and the cloud frequency of MODIS (MOD09GA, MYD09GA) have images with red, green and blue '
			       'bands')
		elif self.compare_on.isChecked():
			why = 'No true colour with Compare with: the map is the difference between two periods'
		else:
			why = None
		if why:
			self.map_kind.setCurrentIndex(self.map_kind.findData('index'))
		self.map_kind.setEnabled(why is None)
		self.map_kind.setToolTip(why or KINDS_TIP + ', with the same pixels')

	def update_trend_parts(self):
		step = self.trend_step.currentData()
		self.trend_part.clear()
		for p in trends.parts(step):
			self.trend_part.addItem('the year' if step == 'annual' else trends.part_label(step, p), p)
		self.trend_part.setEnabled(step != 'annual')

	def trend_table_call(self):
		"""The trend table of the region ('trend_table', its arguments: the statistic of the region is that of the time
		series); ValueError if the fields are not valid."""
		region, var = self.region(), self.variable_args()
		return 'trend_table', dict(region=region, **var, step=self.trend_step.currentData(),
		                           metric=self.trend_metric.currentData(), test=self.trend_test.currentData(),
		                           stat=self.stat.currentData(), **self.coverage_args(common=True), **self.deseasonalize_args(), **self.tide_args(),
		                           **({'zones': self.zones_args()} if self.trend_zones.isChecked() else {}))

	def deseasonalize_args(self):
		"""{'deseasonalize': True} for the annual step with Deseasonalize checked (each year from its months), else {}."""
		on = self.trend_deseasonalize.isChecked() and self.trend_step.currentData() == 'annual'
		return {'deseasonalize': True} if on else {}

	def min_years_args(self):
		"""{'min_years': n} with the years of the options of the map, else {} (the default of the service)."""
		n = self.trend_min_years.value()
		return {'min_years': n} if n > self.trend_min_years.minimum() else {}

	def run_trend_table(self):
		call = self.call_of('trend_table')
		if not call:
			return
		analysis, args = call
		tmp = tempfile.mkdtemp(prefix='monitoreo_')
		var = {k: v for k, v in args.items() if k not in ('stat', 'zones')}  # what its maps keep (add_result_map)

		def work():
			return services.trend_table(csv=os.path.join(tmp, 'trends.csv'), **args)

		def done(res):
			from .results import trends_png
			if not any(r['slope'] is not None for r in res['rows']):
				self.message('There are not enough years to compute trends (2 or more are needed)', 'Warning')
				return
			res['chart'] = trends_png(res, os.path.join(tmp, 'trends.png'))  # in the main thread
			res['label'] = f"Trends: {res['title']}"
			res['kind'] = 'trends'
			res['call'] = parameters.make(analysis, args)
			res['args'] = dict(var)
			res['maps'] = result_maps('trend_table', res['args'])
			self.add_result(res)

		self.run_task(f"Trends of {data_name(var)}", work, done)

	def trend_map_call(self):
		"""The trend map ('download_trend', its arguments; its tiles, trend_map, if it cannot be downloaded), with those
		of the Colour range that it takes (the others: see run_trend_map); ValueError if the fields are not valid."""
		region, var, step = self.region(), self.variable_args(), self.trend_step.currentData()
		return 'download_trend', dict(region=region, **var, step=step,
		                              part=self.trend_part.currentData() if step != 'annual' else None,  # as areas_call
		                              metric=self.trend_metric.currentData(),
		                              alpha=ALPHA if self.trend_alpha.isChecked() else None,
		                              fdr=self.trend_fdr_q.value() if self.trend_fdr.isChecked() else None,
		                              test=self.trend_test.currentData(), **self.deseasonalize_args(), **self.min_years_args(),
		                              **self.trend_colours.args(services.download_trend))

	def run_trend_map(self):
		call = self.call_of('trend_map')
		if not call:
			return
		args = call[1]
		region = args['region']
		opts = {k: v for k, v in args.items() if k != 'region'}
		folder = tempfile.mkdtemp(prefix='monitoreo_')
		# the Colour range: the slope stretched symmetric around 0 up to the largest of its percentiles (by default 1
		# and 99), or from the minimum and maximum given (those that the service does not take, here: see maps_work)
		pct, given = self.trend_colours.percentiles(), self.trend_colours.given()

		def work():
			# on the pixels of the data, or a warning; if the GeoTIFF cannot be downloaded, the tiles of trend_map
			return maps_work('index', region, opts, folder, services.download_trend, services.trend_map, given, None,
			                 pct)

		self.run_task(f"Trend map of {data_name(args)}", work, self.add_maps)

	def landtrendr_summary(self):
		"""What the title of Options of LandTrendr says when it is folded: those changed from their defaults."""
		given = ((self.change_segments, breaks.MAX_SEGMENTS, '{:g} segments'),
		         (self.change_recovery, breaks.RECOVERY_THRESHOLD, 'recovery {:g}'),
		         (self.change_pval, breaks.PVAL_THRESHOLD, 'p ≤ {:g}'))
		return ', '.join(text.format(w.value()) for w, default, text in given if round(w.value(), 4) != default)

	def changes_call(self):
		"""The change map of LandTrendr ('breaks_map', its arguments: the filters left empty, not given); ValueError if
		the fields are not valid."""
		var = self.variable_args()
		args = dict(region=self.region(), **var, metric=self.change_metric.currentData(),
		            direction=self.change_direction.currentData(), sort=self.change_sort.currentData(),
		            max_segments=self.change_segments.value(), recovery_threshold=round(self.change_recovery.value(), 4),
		            pval_threshold=round(self.change_pval.value(), 4))
		low = self.change_min.text().strip().replace(',', '.')
		if low:
			try:
				args['min_magnitude'] = float(low)
			except ValueError:
				raise ValueError(f'Smallest change: a positive number in the unit of the variable, not {low}') from None
		if self.change_duration.value():
			args['max_duration'] = self.change_duration.value()
		years = [self.change_first.text().strip(), self.change_last.text().strip()]
		if any(years):
			if not all(y.isdigit() for y in years):
				raise ValueError('Started from … to: the first and the last year (YYYY), both or neither')
			args['change_years'] = [int(y) for y in years]
		# the checks of services.breaks_map that need no Earth Engine, before its task
		first, last = int(var['start'][:4]), int(var['end'][:4])
		breaks.check(args['direction'], args.get('min_magnitude'), args['max_segments'], last - first + 1,
		                      args['recovery_threshold'], args['pval_threshold'])
		breaks.check_filters(args['sort'], args.get('max_duration'), args.get('change_years'), first, last)
		return 'breaks_map', args

	def run_changes(self):
		"""The change map of LandTrendr (services.breaks_map, see changes_call): its GeoTIFF, coloured by the first year
		of the change, and the window with the hectares that changed each year."""
		call = self.call_of('changes')
		if not call:
			return
		analysis, args = call
		folder = tempfile.mkdtemp(prefix='monitoreo_')

		def work():
			return services.breaks_map(path=os.path.join(folder, 'changes.tif'), **args)

		def done(res):
			res.update(kind='changes', label=f"Changes: {res['title']}", call=parameters.make(analysis, args),
			           args=args, rows=res['summary']['starts'])
			if not res['summary']['pixels']:
				self.message(f"{res['title']}: no pixel has such a change (of {res['summary']['modelled']:,} pixels with a "
				             'model)', 'Warning', 15)
				return
			self.add_changes_layer(res)
			self.add_result(res)

		self.run_task(f'Change map of {data_name(args)}', work, done)

	def add_changes_layer(self, res):
		"""Add the GeoTIFF of the change map RES coloured by its band year (report.map_style, as the assistant)."""
		from monitoreo import report
		style = report.map_style('breaks_map', res['args'], res)
		layer = QgsRasterLayer(res['file'], res['title'])
		if not layer.isValid():
			raise RuntimeError(f"QGIS could not open {res['file']}")
		pseudocolor(layer, style['min'], style['max'], style['palette'], band=style['band'], years=True,
		            open_start=style.get('open_start', False))
		layer.setAbstract(f"MonitorEO: {res['title']}, pixels of {res['resolution']:g} m, bands {', '.join(res['bands'])}. "
		                  f"Colours: {style['stretch']['text']}. Temporary GeoTIFF: {res['file']}" + references_text(res))
		add_layer(layer)
		self.zoom_to(layer.extent(), layer.crs())
		self.message(f"Layer added: {res['title']}, pixels of {res['resolution']:g} m, coloured by the first year of the "
		             'change. Query its bands with the Identify Features tool', 'Success', 10)

	def fill_area_years(self):
		"""The years of the land cover map of Area by class, its last one chosen (for Dynamic World, the last whole
		year)."""
		m = landcover.find(self.area_map.currentData())
		for box in (self.area_year, self.area_other_year):
			box.clear()
			for y in reversed(landcover.years(m)):
				box.addItem(str(y), y)
			box.setCurrentIndex(max(0, box.findData(landcover.default_year(m))))
		self.area_years_apart()

	def area_years_apart(self):
		"""With «changes to», two different years: the first one, the year before the other (its last one)."""
		if self.area_change.isChecked() and self.area_year.currentData() == self.area_other_year.currentData() and \
				self.area_year.count() > 1:
			self.area_year.setCurrentIndex(min(self.area_year.currentIndex() + 1, self.area_year.count() - 1))

	def zone_variable_changed(self):
		"""The breaks of the bands of a fixed layer, greyed out for a categorical layer (ECOREGION, BIOME): its classes
		are the zones; for a land cover map, its year instead."""
		data = self.zone_variable.currentData() or {}
		klass = bool(data.get('categorical'))
		on = self.zones_on.isChecked() or self.trend_zones.isChecked()  # neither: the whole region
		self.zone_variable.setEnabled(on)
		cover = data.get('landcover')
		self.zone_breaks.setVisible(not cover)
		self.zone_year.setVisible(bool(cover))
		self.zone_year.setEnabled(on)
		if cover and self.zone_year.property('landcover') != cover:  # another map: its years, the last one chosen
			m = landcover.find(cover)
			self.zone_year.setProperty('landcover', cover)
			self.zone_year.clear()
			for y in reversed(landcover.years(m)):
				self.zone_year.addItem(str(y), y)
			self.zone_year.setCurrentIndex(self.zone_year.findData(landcover.default_year(m)))
		self.zone_breaks.setEnabled(on and not klass)
		self.zone_breaks.setToolTip(tr('The classes of the layer are the zones: no breaks') if klass else
		                            '' if on else tr('Bands of unchecked: the statistics of the whole region'))

	def area_kind_changed(self):
		"""The map and year for the classes of a land cover map, the breaks for the classes of the variable; neither
		for its trend (that of the group Trends: its parts of the year and its metric) nor for the classes of a
		categorical layer (its own)."""
		kind = self.area_kind.currentData()
		for w in (self.area_map_row, self.area_map_label):
			w.setVisible(kind == 'landcover')
		for w in (self.area_breaks, self.area_breaks_label, self.area_step, self.area_step_label):
			w.setVisible(kind == 'breaks')

	def areas_call(self):
		"""The area by class ('area_by_class', its arguments): of a land cover map of a year (refused with the land
		cover mask or «Only the pixels where», as services), of the variable cut at the breaks (over the whole period or in each
		of its steps), of its trend (with the
		options of the group Trends) or of the classes of a categorical layer; ValueError if the fields are not
		valid."""
		kind = self.area_kind.currentData()
		if kind == 'landcover':
			if self.landcover_box.isChecked() or any(c['on'].isChecked() for c in self.where):  # as services
				raise ValueError('The land cover mask and «Only the pixels where» are for the classes of a variable '
				                 '(breaks, trend), not for those of a land cover map: uncheck them')
			opts = {'region': self.region(), 'landcover': self.area_map.currentData(),
			        'year': self.area_year.currentData()}
			if self.area_change.isChecked():  # its changes to another year: the pairs of classes and a Sankey diagram
				opts['other_year'] = self.area_other_year.currentData()
			return 'area_by_class', opts
		region, var = self.region(), self.variable_args()
		if kind == 'classes':  # a categorical layer (ECOREGION, BIOME): its own classes
			if not (self.variable.currentData() or {}).get('categorical'):
				raise ValueError('The classes of a categorical layer: choose ECOREGION or BIOME (theme Ecosystems) as the '
				                 'variable')
			opts = dict(var)
		elif kind == 'breaks':  # the map of the variable, as the group Map (a fixed layer has no metric); its numbers
			opts = dict(var, breaks=classes.check_breaks(self.area_breaks.text()))
			if self.area_step.currentData():  # the classes of each step: the metric of its images, without aggregation
				opts.update(metric=self.map_metric.currentData(), step=self.area_step.currentData())
			elif not (self.variable.currentData() or {}).get('static'):
				opts.update(metric=self.map_metric.currentData(), temporal=self.temporal.currentData(),
				            interannual=self.interannual.currentData())
		else:
			opts = dict(var, trend=True, step=self.trend_step.currentData(), metric=self.trend_metric.currentData(),
			            test=self.trend_test.currentData(), part=self.trend_part.currentData() if self.trend_step.currentData() != 'annual' else None,
			            fdr=self.trend_fdr_q.value() if self.trend_fdr.isChecked() else None, **self.min_years_args())
		return 'area_by_class', dict(region=region, **opts)

	def run_areas(self):
		"""Hectares and % of each class over each feature of the region (services.area_by_class, see areas_call), in a
		window with its chart and table."""
		call = self.call_of('areas')
		if not call:
			return
		analysis, args = call
		if args.get('landcover'):
			what = f"{self.area_map.currentText().split(' · ')[0]} {args['year']}" + (
				f" to {args['other_year']}" if args.get('other_year') else '')
		else:
			what = data_name(args)
		tmp = tempfile.mkdtemp(prefix='monitoreo_')

		def work():
			return services.area_by_class(csv=os.path.join(tmp, 'areas.csv'), **args)

		def done(res):
			from monitoreo import charts
			path = os.path.join(tmp, 'areas.png')
			colours = {c['label']: c['colour'] for c in res['classes']}
			try:  # in the main thread; without matplotlib, the table only
				if res['mode'] == 'transitions':  # the Sankey diagram of the first feature, named if there are several
					first = res['rows'][0]['region'] if res['rows'] else None
					charts.sankey_png([(r['from_label'], r['to_label'], r['ha']) for r in res['by_landcover']
					                   if r['region'] == first], colours, path,
					                  res['title'] + (f' ({first})' if len(res['changed_ha']) > 1 else ''),
					                  (str(res['year']), str(res['other_year'])), source=res.get('data_source'),
					                  note=classes.chart_note(res.get('by_pair'), first))
				elif any('date' in r for r in res['rows']):  # through time: the hectares of each class in each step
					charts.area_steps_png(res['rows'], colours, path, res['title'], source=res.get('data_source'),
					                      step=res.get('step'), season=res.get('season'))
				else:
					charts.areas_png(res['rows'], colours, path, res['title'], source=res.get('data_source'))
				res['chart'] = path
			except ImportError:
				res['chart'] = None
			res.update(kind='areas', label=filtered(f"Area by class: {what}", args),
			           call=parameters.make(analysis, args))
			self.add_result(res)

		self.run_task(f"Area by class of {what}", work, done)

	def make_layout(self):
		"""A print layout of the map of the canvas for a report or a paper (as the figures of services.map_figure), opened
		in the layout designer: the map with a grid of coordinates, the legend of its layers, a scale bar, a north arrow,
		the title (the top layer) and the credits of the data of its layers and the citation of MonitorEO."""
		layout = figure_layout(self.iface.mapCanvas())
		self.iface.openLayoutDesigner(layout)
		self.message(f'Print layout «{layout.name()}»: export it as PDF, PNG or SVG from its window', 'Info', 8)

	def map_options(self, var):
		"""VAR with the metric, temporal aggregation and metric between years of the group Map (none for a fixed
		layer)."""
		if (self.variable.currentData() or {}).get('static'):
			return dict(var)
		return dict(var, metric=self.map_metric.currentData(), temporal=self.temporal.currentData(),
		            interannual=self.interannual.currentData())

	def zones_args(self):
		"""The zones of Bands of (Gradients), as the services take them; ValueError if its breaks are not valid."""
		z = self.zone_variable.currentData() or {}
		if z.get('landcover'):
			return {'landcover': z['landcover'], 'year': self.zone_year.currentData()}
		zones = {'variable': z.get('variable'), 'sensor': z.get('sensor')}
		if not z.get('categorical'):  # the bands of a fixed layer; those of a categorical layer are its classes
			zones['breaks'] = classes.check_breaks(self.zone_breaks.text())  # numbers, as every tool writes them
		return zones

	def zones_call(self):
		"""The statistics of the map of the variable in each band of a fixed layer or class of a categorical layer
		('region_stats' with zones, its arguments); ValueError if the fields are not valid."""
		region, var = self.region(), self.variable_args()
		klass = bool((self.variable.currentData() or {}).get('categorical'))
		if not self.zones_on.isChecked():  # the statistics of the whole region (services.region_stats without zones)
			return 'region_stats', dict(region=region, **self.map_options(var),
			                            stats=['mode'] if klass else list(REGION_STATS))
		zones = self.zones_args()
		klass = bool((self.variable.currentData() or {}).get('categorical'))
		stats = ['mode'] if klass else list(ZONE_STATS)  # class codes: the majority class of each zone
		return 'region_stats', dict(region=region, **self.map_options(var), stats=stats, zones=zones)

	def run_zones(self):
		"""The statistics of each band (services.region_stats with zones, see zones_call), in a window with its table
		(and chart, with matplotlib)."""
		call = self.call_of('zones')
		if not call:
			return
		analysis, args = call
		stats, zones = args['stats'], args.get('zones')
		klass = stats == ['mode']
		tmp = tempfile.mkdtemp(prefix='monitoreo_')
		if zones is None:  # the statistics of the whole region: a table
			def whole():
				return services.region_stats(csv=os.path.join(tmp, 'region_stats.csv'), **args)

			def shown(res):
				res.update(kind='stats', chart=None, label=filtered(f'Statistics of {data_name(args)}', args),
				           call=parameters.make(analysis, args))
				self.add_result(res)

			return self.run_task(f'Statistics of {data_name(args)}', whole, shown)

		def work():
			return services.region_stats(csv=os.path.join(tmp, 'zones.csv'), **args)

		def done(res):
			from monitoreo import charts
			path = os.path.join(tmp, 'zones.png')
			try:  # in the main thread; without matplotlib, the table only (no chart of class codes)
				if klass or not res['rows']:
					raise ImportError
				charts.zones_png(res['rows'], stats, path, res['title'], res.get('ylabel'), services.zone_name(zones),
				                 source=res.get('data_source'))
				res['chart'] = path
			except ImportError:
				res['chart'] = None
			what = zones.get('variable') or f"the land covers of {landcover.map_of(zones)[0]['key']}"
			res.update(kind='zones', label=filtered(f'Bands of {what}: {data_name(args)}', args),
			           call=parameters.make(analysis, args))
			self.add_result(res)

		self.run_task(f"Statistics by band of {data_name(args)}", work, done)

	def line_points(self):
		"""[[lon, lat], ...] of the selected line of the layer of Line (or its first one), in WGS 84, or ValueError."""
		layer = self.line_layer.currentLayer()
		if layer is None:
			raise ValueError('choose a layer of lines in Line (add one, or draw a line in a new temporary layer)')
		return self.layer_line(layer)

	def layer_line(self, layer):
		"""[[lon, lat], ...] of the selected line of LAYER (or its first one), in WGS 84, or ValueError."""
		feats = list(layer.getSelectedFeatures()) or list(layer.getFeatures())
		if not feats:
			raise ValueError(f'the layer {layer.name()} has no lines')
		tr = QgsCoordinateTransform(layer.crs(), QgsCoordinateReferenceSystem('EPSG:4326'), QgsProject.instance())
		geom = feats[0].geometry()
		geom.transform(tr)
		parts = geom.asMultiPolyline() if geom.isMultipart() else [geom.asPolyline()]
		points = [[p.x(), p.y()] for p in (parts[0] if parts else [])]
		if len(points) < 2:
			raise ValueError(f'the first line of {layer.name()} has fewer than two points')
		return points

	def transect_call(self):
		"""The profile of the map of the variable along the line of the layer of Line ('transect', its arguments);
		ValueError if the fields are not valid."""
		line = self.line_points()
		var = self.variable_args()
		return 'transect', dict(line=line, **self.map_options(var))

	def run_transect(self):
		"""The profile of the map of the variable along a line (services.transect, see transect_call), with the
		elevation, in a window with its table (and chart, with matplotlib)."""
		call = self.call_of('transect')
		if not call:
			return
		analysis, args = call
		tmp = tempfile.mkdtemp(prefix='monitoreo_')

		def work():
			return services.transect(csv=os.path.join(tmp, 'profile.csv'), **args)

		def done(res):
			from monitoreo import charts
			path = os.path.join(tmp, 'profile.png')
			try:  # in the main thread; without matplotlib, the table only
				charts.transect_png(res['rows'], path, res['title'], res.get('ylabel'), source=res.get('data_source'))
				res['chart'] = path
			except ImportError:
				res['chart'] = None
			res.update(kind='transect', label=filtered(f"Profile of {data_name(args)}", args),
			           call=parameters.make(analysis, args))
			self.add_result(res)

		self.run_task(f"Profile of {data_name(args)}", work, done)

	def animation_call(self):
		"""The animation of the variable over the region ('timelapse', its arguments: with the Colour range, each frame
		stretched between its own percentiles, by default 1 and 99, or from the minimum and maximum given, and with Same
		colours in every frame, one colour range for all of them); ValueError if the fields are not valid."""
		region, var = self.region(), self.variable_args()
		return 'timelapse', dict(region=region, **var, step=self.anim_step.currentData(),
		                         metric=self.anim_metric.currentData(), fps=self.anim_fps.value(),
		                         **self.anim_colours.args(services.timelapse),
		                         **({} if self.anim_same.isChecked() else {'same_colours': False}))

	def run_timelapse(self):
		"""Animation of the variable over the region (services.timelapse, see animation_call): a GIF with a frame per
		step, in its window and in the list of the results of the session."""
		call = self.call_of('animation')
		if not call:
			return
		analysis, args = call
		path = os.path.join(tempfile.mkdtemp(prefix='monitoreo_'), 'animation.gif')

		def work():
			return services.timelapse(path=path, **args)

		def done(res):
			res.update(kind='animation', label=filtered(f"Animation of {data_name(args)} ({args['step']})", args),
			           call=parameters.make(analysis, args))
			self.add_result(res)

		self.run_task(f"Animation of {data_name(args)}", work, done)

	def update_series_list(self):
		self.series_list.clear()
		for i, res in enumerate(self.series):
			self.series_list.addItem(f"{i + 1}. {res['label']}", i)
		self.series_list.setEnabled(bool(self.series))
		self.show_series_button.setEnabled(bool(self.series))

	def show_series(self):
		"""Open the window of the chosen series, trends, comparison or burn severity (or bring it to the front if it
		is open)."""
		from .results import AnimationDialog, ResultDialog, SeriesDialog
		i = self.series_list.currentData()
		if i is None:
			return
		dlg = self.series_dialogs.get(i)
		if dlg is None:
			res = self.series[i]
			kind = res.get('kind', 'series')
			cls = SeriesDialog if kind == 'series' else AnimationDialog if kind == 'animation' else ResultDialog
			dlg = self.series_dialogs[i] = cls(res, self.iface.mainWindow(), self.add_result_map)
		dlg.show()
		dlg.raise_()
		dlg.activateWindow()

	def map_kind_chosen(self):
		"""The layers of the map of the group Map: the map of the variable ('index'), its true colour ('rgb') or both
		(never of a fixed layer or a difference: see update_map_kind)."""
		static = (self.variable.currentData() or {}).get('static')
		return 'index' if static or self.other_period() or not self.map_kind.isEnabled() else \
			self.map_kind.currentData()

	def map_call(self):
		"""The map of the group Map ('download_image', its arguments; its tiles, map_layer, if it cannot be
		downloaded): with Compare with, the difference between the periods ('download_comparison'); its true colour
		alone, 'download_rgb' (with Both, the true colour has the arguments of the map). ValueError if the fields are
		not valid."""
		region, var = self.region(), self.variable_args()
		other = self.other_period()
		opts = self.map_options(var)  # no temporal metric for the fixed layers
		if other:
			opts.update(other_start=other[0], other_end=other[1])
			if self.map_z.isChecked():  # the difference in standardized anomalies (services.compare_map with z)
				opts['z'] = True
				if self.map_detrend.isChecked():  # against the line of the reference years
					opts['detrend'] = True
				if self.map_fdr.isChecked():  # only its significant pixels (Benjamini-Hochberg)
					opts['fdr'] = self.map_fdr_q.value()
		analysis = 'download_comparison' if other else 'download_rgb' if self.map_kind_chosen() == 'rgb' else \
			'download_image'
		if not (self.variable.currentData() or {}).get('categorical'):  # a categorical layer: the colours of its classes
			opts.update(self.map_colours.args(getattr(services, analysis)))  # those that its service takes
		return analysis, dict(region=region, **opts)

	def run_map(self):
		call = self.call_of('map')
		if not call:
			return
		analysis, args = call
		region = args['region']
		opts = {k: v for k, v in args.items() if k != 'region'}  # maps_work checks the pixels first (check_pixels)
		folder = tempfile.mkdtemp(prefix='monitoreo_')
		other = analysis == 'download_comparison'
		download, tiles = ((services.download_comparison, services.compare_map) if other else
		                   (services.download_image, services.map_layer))
		kind = self.map_kind_chosen()
		title = {'index': 'Map', 'rgb': 'True colour', 'both': 'Map and true colour'}[kind]
		# the colour range of the group Map (those of its parts that the service does not take, here); with True colour
		# alone, its minimum and maximum are those of the reflectance
		pct, given = self.map_colours.percentiles(), self.map_colours.given()
		stretch = given if kind == 'rgb' and None not in given else None

		def work():
			"""The map as a GeoTIFF with the values (with OTHER, the difference between the periods, and both) and/or
			its true colour; if they cannot be downloaded, Earth Engine tiles (colours only)."""
			return maps_work(kind, region, opts, folder, download, tiles, given, stretch, pct)

		self.run_task(f"{title} of {data_name(opts)}", work,
		              lambda r: self.add_maps(r, kept={'rgb_stretch': stretch} if stretch else None))

	def add_maps(self, r, name=None, rgb_name=None, group=None, zoom=True, period=None, kept=None):
		"""Add the layers of R (see maps_work): first its true colour, then the map of the variable on top of it, both
		with PERIOD in the Temporal Controller, and zoom to the first one (with ZOOM). NAME and RGB_NAME: their names
		(by default, those of the results). KEPT (the result of a series with Same colours in every map of a series):
		the colours of its first map ('colors') and the stretch of its first true colour ('rgb_stretch'), kept there
		for its next maps, so that they can be compared; without it, each map with its own colour range (that of the
		group Map: by default its percentiles 1 and 99)."""
		kept = {} if kept is None else kept
		if r.get('rgb_error'):  # only the true colour failed: the map is added all the same
			self.message(f"True colour of {name or r['index']['name']}: {r['rgb_error']} (only the map was added)",
			             'Warning', 15)
		c = r.get('rgb')
		if c is not None:
			if 'rgb_stretch' not in kept and c.get('min') is not None:
				kept['rgb_stretch'] = (c['min'], c['max'])
			if 'url' in c:
				self.add_tile_layer(c, rgb_name, group, zoom=zoom, period=period)
			else:
				self.add_rgb_layer(c, rgb_name, group, kept.get('rgb_stretch'), zoom=zoom, period=period)
			zoom = False
		i = r.get('index')
		if i is not None:
			if 'colors' not in kept and i.get('min') is not None:
				kept['colors'] = (i['min'], i['max'])
				kept['ramp'] = (i.get('palette'), bool((i.get('stretch') or {}).get('log')))
			elif i.get('min') is not None and i.get('classes') is None:  # those of the first map, to compare them
				i['min'], i['max'] = kept['colors']
				i['stretch'] = {'method': 'first', 'text': 'the colour range of the first map of the series, so that '
				                'its maps can be compared'}
				if kept.get('ramp') and i.get('palette'):  # with its scale: its palette is made for its range (maps.is_log)
					i['palette'], log = kept['ramp']
					if log:
						i['stretch'].update(log=True, text=i['stretch']['text'] + maps.LOG_TEXT)
			if 'url' in i:
				self.add_tile_layer(i, name, group, zoom=zoom, period=period)
			else:
				self.add_map_layer(i, name, group, kept.get('colors'), zoom=zoom, period=period)

	def add_map_layer(self, res, name=None, group=None, colors=None, zoom=True, period=None):
		"""Add the GeoTIFF of a map with the colour ramp of MonitorEO (from its min to its max: by default its
		percentiles 1 and 99, maps.STRETCH; or COLORS: (min, max)) and zoom to it; with GROUP, in that group of the
		layer tree, and with PERIOD (first and last day), with those days in the Temporal Controller. Its abstract and
		the message say the colour range and how it was stretched (stretch_note)."""
		name = name or res['name']
		layer = QgsRasterLayer(res['file'], name)
		if not layer.isValid():
			raise RuntimeError(f"QGIS could not open {res['file']}")
		if res.get('classes') is not None:  # a categorical layer: a colour per class, with its code and name
			if res['classes']:
				paletted(layer, 1, res['classes'])
			else:
				self.message(f"{name}: no class in the region", 'Warning', 10)
		elif res['min'] is None:
			self.message(f"{name}: " + ('no significant pixel, the map is empty' if res.get('none_significant') else
			                            'no values in the region (no images, or all filtered out)'), 'Warning', 10)
		else:
			pseudocolor(layer, *given_colours(colors, res['min'], res['max']), res['palette'])
		bands = ', '.join(res.get('bands') or [])
		note, empty = stretch_note(res) if res.get('classes') is None else '', no_data_note(res)
		# (the data of Earth Engine outside the catalog may have no unit: none was given)
		layer.setAbstract(f"MonitorEO: {res['name']} {unit_text(res)}, pixels of {res['resolution']:g} m"
		                  + (f", {res['images']:,} images" if res.get('images') is not None else '')
		                  + (f", bands {bands}" if bands else '') + (f". Colour ramp: {note}" if note else '')
		                  + (f'. {empty[:-1]}' if empty else '') + f". Temporary GeoTIFF: {res['file']}" + references_text(res))
		if period:
			dated(layer, *period)
		add_layer(layer, group)
		if zoom:
			self.zoom_to(layer.extent(), layer.crs())
		self.message(f"Layer added: {name}, pixels of {res['resolution']:g} m" + (f", {note}" if note else '')
		             + (f'. {empty[:-1]}' if empty else '') + '. Query the values with the Identify Features tool', 'Success', 10)

	def add_rgb_layer(self, res, name=None, group=None, stretch=None, zoom=True, period=None):
		"""Add the GeoTIFF of a true colour (services.download_rgb: the bands red, green and blue, reflectance) with the
		three bands stretched together between its percentiles 2 and 98 (maps.RGB_STRETCH, or those of the colour range
		of the group Map) or STRETCH ((min, max), None where not given: that of the first true colour of a series, so
		that its dates can be compared, or the minimum and maximum of the colour range) and zoom to it; with GROUP and
		PERIOD, as add_map_layer."""
		name = name or res['name']
		layer = QgsRasterLayer(res['file'], name)
		if not layer.isValid():
			raise RuntimeError(f"QGIS could not open {res['file']}")
		lo, hi = given_colours(stretch, res['min'], res['max'])
		if res['min'] is None:
			self.message(f"{name}: no values in the region (no images, or all filtered out)", 'Warning', 10)
		if lo is not None and hi is not None:
			rgb(layer, lo, hi)
		caption = rgb_caption(lo, hi, None if stretch else res.get('stretch')) if lo is not None and hi is not None \
			else 'True colour (red, green, blue)'
		layer.setAbstract(f"MonitorEO: {res['name']} {res['unit']}, pixels of {res['resolution']:g} m"
		                  + (f", {res['images']:,} images" if res.get('images') is not None else '')
		                  + f", bands {', '.join(res.get('bands') or ['red', 'green', 'blue'])}. {caption}. "
		                  f"Temporary GeoTIFF: {res['file']}" + references_text(res))
		if period:
			dated(layer, *period)
		add_layer(layer, group)
		if zoom:
			self.zoom_to(layer.extent(), layer.crs())
		self.message(f"Layer added: {name}, pixels of {res['resolution']:g} m. {caption}. Query the reflectance with "
		             'the Identify Features tool', 'Success', 10)

	def zoom_to(self, rect, crs):
		canvas = self.iface.mapCanvas()
		tr = QgsCoordinateTransform(crs, canvas.mapSettings().destinationCrs(), QgsProject.instance())
		r = tr.transformBoundingBox(rect)
		r.scale(1.05)
		canvas.setExtent(r)
		canvas.refresh()

	def add_tile_layer(self, res, name=None, group=None, zoom=True, period=None):
		"""Add the Earth Engine tiles RES of a map (with its colour ramp) or of a true colour (services.rgb_map: without
		palette, the bands red, green and blue), when its GeoTIFF could not be downloaded; with GROUP and PERIOD, as
		add_map_layer."""
		name = name or res['name']
		uri = QgsDataSourceUri()
		uri.setParam('type', 'xyz')
		uri.setParam('url', res['url'])
		uri.setParam('zmin', '0')
		uri.setParam('zmax', '20')
		layer = QgsRasterLayer(bytes(uri.encodedUri()).decode(), name, 'wms')
		if not layer.isValid():
			raise RuntimeError('QGIS could not open the tiles of Earth Engine')
		# the unit of a map of values (see unit_text); that of a true colour, as it comes
		unit = unit_text(res) if res.get('palette') else str(res.get('unit') or '')
		if res.get('classes') is not None:  # a categorical layer: its classes in the region, with their colours
			unit = ''
			colours = f"{len(res['classes'])} classes: " + '; '.join(f"{c['label']} {c['color']}" for c in res['classes'])
			shown = f"{len(res['classes'])} classes"
		elif res.get('none_significant'):
			colours = shown = 'no significant pixel'
		elif res.get('palette'):
			text = res['stretch'].get('text') if isinstance(res.get('stretch'), dict) else None
			colours = (f"Color ramp from {res['min']:.4g} to {res['max']:.4g}" + (f" ({text})" if text else '')
			           + f": {', '.join('#' + c for c in res['palette'])}")
			shown = f"from {res['min']:.4g} to {res['max']:.4g} {unit}"
		else:  # a true colour
			colours = shown = rgb_caption(res['min'], res['max'], res.get('stretch'))
		empty = no_data_note(res)
		layer.setAbstract(f"MonitorEO: {res['name']} {unit}".rstrip() + f". {colours}. " + (f'{empty} ' if empty else '')
		                  + 'Earth Engine tiles, valid for a few hours.' + references_text(res))
		if period:
			dated(layer, *period)
		add_layer(layer, group)
		if zoom:
			self.zoom_to(QgsRectangle(*res['bounds']), QgsCoordinateReferenceSystem('EPSG:4326'))
		self.message(f"Tile layer added: {name} ({shown}; no queryable values: the GeoTIFF could not be downloaded: "
		             f"{res.get('error')})" + (f'. {empty}' if empty else ''), 'Warning', 15)

	def result_group(self, res):
		"""The group of the layer tree with the maps of the result RES (made the first time, on top)."""
		root = QgsProject.instance().layerTreeRoot()
		return root.findGroup(res['label']) or root.insertGroup(0, res['label'])

	def add_result_map(self, res, entry, significant=False, kind='index'):
		"""Add the map ENTRY (one of res['maps']: its whole period or one of its steps) of the series or trends RES,
		as a GeoTIFF in the group of the result, with its own colours (the Colour range of the group Map, or of the
		group Trends for trends: its percentiles 1 and 99 by default) or, with Same colours in every map of a series or
		trends (checked by default), those of the first map of the result, so that its maps can be compared; the dates of a series, with
		their days in the Temporal Controller of QGIS. Trends with SIGNIFICANT: only the pixels with p < ALPHA. A series
		with KIND 'rgb' or 'both': the true colour of the same images and pixels (services.download_rgb, with the same
		arguments and on the same grid), stretched as the first true colour of the result with Same colours, alone or
		under the map, with the same days. If a GeoTIFF cannot be downloaded, Earth Engine tiles."""
		a = res['args']
		region = a['region']
		# the same pixels as the series: its filters, season and conditions (those with dates, over its whole period);
		# of the data of Earth Engine outside the catalog, their ID, band, scale, offset and unit (SOURCE)
		var = {k: a[k] for k in ('variable', 'sensor', 'collection', 'quality', 'season', 'where') + SOURCE if k in a}
		folder = tempfile.mkdtemp(prefix='monitoreo_')
		if res['kind'] == 'trends':
			kind = 'index'
			opts = dict(var, start=a['start'], end=a['end'], step=entry.get('step') or a['step'], part=entry.get('part'),
			            metric=a['metric'], alpha=ALPHA if significant else None, test=a.get('test') or 'mk')
			download, tiles = services.download_trend, services.trend_map
		elif res['kind'] == 'anomalies':  # an episode: its standardized anomaly on each pixel (compare_map, z)
			kind = 'index'
			opts = dict({k: v for k, v in var.items() if k != 'season'}, **entry['anomaly'])
			download, tiles = services.download_comparison, services.compare_map
		else:
			opts = dict(var, start=entry['start'], end=entry['end'], metric=a['metric'])
			download, tiles = services.download_image, services.map_layer
		try:
			colours = self.trend_colours if res['kind'] == 'trends' else self.map_colours
			pct, given = colours.percentiles(), colours.given()
		except ValueError as e:
			self.message(str(e), 'Warning')
			return
		same = self.map_same.isChecked()
		if tuple(pct) != tuple(maps.STRETCH):  # the services of series and trends take them
			opts['percentiles'] = list(pct)
		if kind == 'rgb' and not same and given != (None, None):  # the true colour alone: its reflectance
			opts.update({k: v for k, v in zip(('vmin', 'vmax'), given) if v is not None})
		# with Same colours, (min, max) of the first map and of the first true colour of the result
		colors = (res.get('colors') if same else None) or (given if given != (None, None) else None)
		stretch = res.get('rgb_stretch') if same else None
		label = f"{res['title'].split(' | ')[0]} · {entry['label']}"
		name = label + (' (p < 0.05)' if significant else '')
		period = (entry['start'], entry['end']) if res['kind'] == 'series' and entry['key'] else None
		title = {'index': f'Map of {name}', 'rgb': f'True colour of {label}', 'both': f'Map and true colour of {label}'}

		def work():
			return maps_work(kind, region, opts, folder, download, tiles, colors, stretch, pct)

		def done(r):
			first = not res.get('zoomed')  # zoom to the first map of the result
			res['zoomed'] = True
			self.add_maps(r, name, f'{label} · true colour', self.result_group(res), first, period, res if same else None)

		self.run_task(title[kind], work, done)

	def export_map_call(self):
		"""The export of the map to Google Drive ('export_image', its arguments: the options of the group Map, none for
		the fixed layers, and the resolution; the Drive folder is its output); ValueError if the fields are not
		valid."""
		region, var = self.region(), self.variable_args()
		return 'export_image', dict(region=region, **self.map_options(var), resolution=self.resolution.value() or None)

	def run_export_image(self):
		call = self.call_of('export_map')
		if not call:
			return
		args = call[1]
		folder = self.folder.text().strip() or 'MonitorEO'
		self.run_task(f"Export the map of {data_name(args, sensor=False)}",
		              lambda: services.export_image(folder=folder, **args), self.follow_export)

	def export_series_call(self):
		"""The export of the time series to Google Drive ('time_series_to_drive', its arguments: the options of the
		group Time series; the Drive folder is its output); ValueError if the fields are not valid."""
		region, var = self.region(), self.variable_args()
		if self.tide.isChecked():
			raise ValueError('Without the tide is not for the export to Google Drive: uncheck it, or compute the time series here')
		return 'time_series_to_drive', dict(region=region, **var, step=self.step.currentData(),
		                                    metric=self.ts_metric.currentData(), stat=self.stat.currentData(),
		                                    **self.coverage_args())

	def run_export_series(self):
		call = self.call_of('export_series')
		if not call:
			return
		args = call[1]
		folder = self.folder.text().strip() or 'MonitorEO'
		self.run_task(f"Export the series of {data_name(args, sensor=False)}",
		              lambda: services.time_series_to_drive(folder=folder, **args), self.follow_export)

	# Burn severity ----------------------------------------------------------------------------------------------

	def theme_has(self, name):
		"""Whether the theme chosen has the analysis NAME of its own (e.g. burn_severity, of the fires), as themeHas of
		the Earth Engine app: with «All the variables», every analysis."""
		key = self.theme.currentData()
		return key is None or any(t['key'] == key and name in t['analyses'] for t in services.themes('en'))

	def show_analyses(self):
		"""The groups of the analyses of a theme (the burn severity of the fires): always there, unfolded in that theme
		(and with «All the variables») and folded in the others, as the section Fire of the Earth Engine app."""
		on = self.theme_has('burn_severity')
		if on != self.fire_theme:  # only when the theme changes: a fold of the user stays while it does not
			self.fire_theme = on
			self.fire_box.setCollapsed(not on)

	def fill_fire_sensors(self, choose=None):
		"""The sensors of the burn index chosen (services.BURN_SENSORS): Sentinel-2 and Landsat, and MODIS Terra and
		Aqua only for the RdNBR. Keeps the sensor chosen (at first, CHOOSE) if the index has it; going back to the dNBR
		or the RBR with MODIS chosen chooses Landsat (as the Earth Engine app: a big region), never MODIS; else,
		Sentinel-2."""
		index = self.fire_index.currentData()
		current = self.fire_sensor.currentData() if self.fire_sensor.count() else choose
		items = FIRE_SENSORS + (FIRE_MODIS if 'Modis' in services.BURN_SENSORS.get(index, ()) else [])
		values = [v for _, v in items]
		if current not in values:
			current = 'Landsat' if current in [v for _, v in FIRE_MODIS] else 'Sentinel-2'
		self.fire_sensor.blockSignals(True)
		self.fire_sensor.clear()
		for i, (label, value) in enumerate(items):
			self.fire_sensor.addItem(label, value)
			if value in FIRE_TIPS:
				self.fire_sensor.setItemData(i, FIRE_TIPS[value], Qt.ItemDataRole.ToolTipRole)
		self.fire_sensor.setCurrentIndex(values.index(current))
		self.fire_sensor.blockSignals(False)

	def perimeter_changed(self):
		"""The options of the perimeter of the burned area, only with it: the index from which a pixel is burned,
		whose hint is the value of the classes of the index chosen (the RBR has none: it has to be written), and the
		smallest patch and island."""
		on = self.fire_perimeter.isChecked()
		self.fire_burned_min.setEnabled(on)
		self.fire_min_ha.setEnabled(on)
		self.fire_keep.setEnabled(on)
		self.fire_seed.setEnabled(on and self.fire_keep.currentData() == 'seed')
		index = self.fire_index.currentData()
		self.fire_burned_min.setPlaceholderText(f"{index} {fire.CLASSES[index]['burned']:g}" if index in fire.CLASSES
		                                        else tr('write the RBR, e.g. 0.1'))

	def perimeter_args(self, index, stem):
		"""The arguments of the perimeter of the burned area of services.burn_severity (perimeter, burned_min,
		min_ha), {} without it; ValueError if the value from which a pixel is burned is not a number, or is missing
		with the RBR."""
		if not self.fire_perimeter.isChecked():
			return {}
		text = self.fire_burned_min.text().strip().replace(',', '.')
		try:
			low = float(text) if text else None
		except ValueError:
			raise ValueError(f'Burned from: write a number (the {index} from which a pixel is burned), or nothing for '
			                 'that of its classes') from None
		if low is None and index not in fire.CLASSES:
			raise ValueError(f'The {index} has no classes: write in Burned from the {index} from which a pixel is '
			                 'burned (e.g. 0.1), or uncheck Perimeter')
		keep = self.fire_keep.currentData()
		chosen = {'largest': True} if keep == 'largest' else {}
		if keep == 'seed':  # lon and lat, separated by a comma, a semicolon or spaces
			point = [v for v in re.split(r'[,;\s]+', self.fire_seed.text().strip()) if v]
			try:
				seed = fire.check_keep(point)
				if seed is None:
					raise ValueError('no point')
			except ValueError as e:
				raise ValueError(f'Keep the patch nearest to a point: write it as lon, lat in degrees, e.g. -3.49, '
				                 f'36.98 ({e})') from None
			chosen = {'seed': seed}
		return {'perimeter': stem + '_perimeter.gpkg', 'burned_min': low, 'min_ha': self.fire_min_ha.value(), **chosen}

	def offset_args(self):
		"""The offset region of services.burn_severity (offset_region: the polygons of the layer of Offset region),
		{} without one."""
		layer = self.fire_offset.currentLayer()
		return {'offset_region': self.layer_region(layer, None)} if layer is not None else {}

	def fire_source(self):
		"""The sensor and the collection of the burn severity (services.burn_severity): MODIS is the sensor 'Modis'
		with the collection of Terra (MOD09GA) or Aqua (MYD09GA); Sentinel-2 and Landsat go without a collection."""
		value = self.fire_sensor.currentData()
		if value in [v for _, v in FIRE_MODIS]:
			return 'Modis', value
		return value, None

	def fire_periods(self):
		"""The periods before and after the fire ([first day, last day] each), checked."""
		day = lambda key: self.fire_dates[key].date().toString('yyyy-MM-dd')  # noqa: E731
		before, after = [day('before_start'), day('before_end')], [day('after_start'), day('after_end')]
		if before[0] > before[1] or after[0] > after[1]:
			raise ValueError('Burn severity: each period has to end after it starts')
		if before[1] >= after[0]:
			raise ValueError('Burn severity: the period before the fire has to end before the period after it starts')
		return before, after

	def burn_call(self, folder=''):
		"""The burn severity of a fire over the region ('burn_severity', its arguments), with the pixel filters and the
		conditions of «Only the pixels where» of the panel (over the period before the fire) and, with Perimeter, the
		polygons of the burned area (a GeoPackage in FOLDER: its name, in the parameters); ValueError if the fields
		are not valid."""
		region = self.region()
		before, after = self.fire_periods()
		where = self.where_args(before)
		quality = self.quality_args(own=True)  # the NBR, whatever the variable selected
		(sensor, collection), index = self.fire_source(), self.fire_index.currentData()
		if sensor != 'Landsat':  # the topographic correction: only for Landsat (Sentinel-2 comes already corrected)
			quality.pop('topographic', None)
		if sensor not in sensors.SNOW_NDSI:  # the snow by its NDSI: not for MODIS
			quality.pop('snow_ndsi', None)
		quality.pop('view_zenith', None)  # that of the variable of the panel: the RdNBR of MODIS takes the default (40°)
		if sensor != 'Landsat':  # Landsat 5 and 7 as 8 and 9, Landsat 7 after 2003: only Landsat
			quality.pop('harmonize', None)
			quality.pop('landsat7', None)
		stem = os.path.join(folder, burn_stem(index))
		more = {'collection': collection} if collection else {}  # MODIS (RdNBR): Terra or Aqua
		outline = self.perimeter_args(index, stem)  # the polygons of the burned area
		if self.fire_metric.currentData() != 'median':  # the median: the default of services.burn_severity
			more['metric'] = self.fire_metric.currentData()
		if self.fire_season_on.isChecked():  # the same season of each year in both periods
			more['season'] = [self.fire_season_start.text().strip(), self.fire_season_end.text().strip()]
		return 'burn_severity', dict(region=region, sensor=sensor, start=before[0], end=before[1], other_start=after[0],
		                             other_end=after[1], quality=quality, index=index, where=where, **more, **outline,
		                             **self.offset_args())

	def run_burn(self):
		"""Burn severity of a fire over the region (services.burn_severity, see burn_call): the window of its table
		(hectares of each class of the USGS and burned area, statistics of the RBR, or hectares of each class of Miller
		& Thode 2007, changed area and statistics of the RdNBR) and its GeoTIFF, in colours."""
		folder = tempfile.mkdtemp(prefix='monitoreo_')
		call = self.call_of('burn', folder=folder)
		if not call:
			return
		analysis, args = call
		index, collection = args['index'], args.get('collection')
		stem = os.path.join(folder, burn_stem(index))
		source = self.fire_sensor.currentText().split(' (')[0]  # Sentinel-2, Landsat, MODIS Terra or MODIS Aqua

		def work():
			# on the pixels of the data, or a warning (the other sensors it proposes: those of this burn index)
			services.check_pixels(args['region'], MAP_PIXELS, {'dNBR': 'NBR'}.get(index, index), args['sensor'],
			                      start=args['start'], end=args['end'], two_periods=True,
			                      sensors=services.BURN_SENSORS[index], **({'collection': collection} if collection else {}))
			return services.burn_severity(path=stem + '.tif', csv=stem + '.csv', **args)

		def done(res):
			if not any((r.get('ha') or 0) > 0 for r in res.get('classes') or res.get('stats') or []):
				self.message(f"{res['title'].split(' | ')[0]}: no values in the region (no images in a period, or all "
				             'filtered out)', 'Warning', 15)
				return
			res['label'] = burn_label(res['title'], collection)
			res['kind'] = 'burn'
			res['call'] = parameters.make(analysis, args)
			res['args'] = {k: args[k] for k in ('region', 'sensor', 'start', 'end', 'other_start', 'other_end', 'index',
			                                    'collection') if k in args}
			self.add_burn_layer(res)
			if res.get('perimeter'):
				self.add_perimeter_layer(res)
			self.add_result(res)

		self.run_task(f'Burn severity ({index}, {source})', work, done)

	def add_burn_layer(self, res):
		"""Add the GeoTIFF of the burn severity RES coloured as in the other tools (fire.map_style, as the assistant):
		the classes of its band severity, with their names and values in the legend (those of the USGS for the dNBR,
		those of Miller & Thode 2007 for the RdNBR), or the RBR from red (burned) to green (regrowth)."""
		name = res.get('label') or res['title']
		layer = QgsRasterLayer(res['file'], name)
		if not layer.isValid():
			raise RuntimeError(f"QGIS could not open {res['file']}")
		style = fire.map_style(res.get('bands'))
		if style and style.get('classes'):
			paletted(layer, style['band'], [dict(c, label=fire.class_label(c)) for c in style['classes']])
		elif style:
			pseudocolor(layer, style['min'], style['max'], style['palette'], band=style['band'])
		layer.setAbstract(f"MonitorEO: {name}, pixels of {res['resolution']:g} m, bands {', '.join(res['bands'])}. "
		                  f"Temporary GeoTIFF: {res['file']}" + references_text(res))
		add_layer(layer)
		self.zoom_to(layer.extent(), layer.crs())
		self.message(f"Layer added: {name}, pixels of {res['resolution']:g} m. Query the values with the Identify "
		             'Features tool', 'Success', 10)

	def add_perimeter_layer(self, res):
		"""Add the perimeter of the burned area of the burn severity RES (its GeoPackage) over its GeoTIFF: its
		polygons, outlined in black without fill, to choose in Region → Layer for the analyses inside it."""
		ha = res.get('perimeter_ha') or {}
		if not any(ha.values()):
			self.message(f"No burned area for the perimeter ({res['index']} ≥ {res['burned_min']:g}, patches of at "
			             f"least {res['min_ha']:g} ha)", 'Warning', 10)
			return
		name = f"{res.get('label') or res['title']} · perimeter"
		layer = QgsVectorLayer(f"{res['perimeter']}|layername=perimeter", name, 'ogr')
		if not layer.isValid():
			raise RuntimeError(f"QGIS could not open {res['perimeter']}")
		layer.renderer().setSymbol(QgsFillSymbol.createSimple({'color': '0,0,0,0', 'outline_color': '0,0,0,255',
		                                                       'outline_width': '0.6'}))
		layer.setAbstract(f"MonitorEO: perimeter of the burned area of {name}: {res['index']} ≥ {res['burned_min']:g}, "
		                  f"without the patches nor the unburned islands of less than {res['min_ha']:g} ha. "
		                  f"Temporary GeoPackage: {res['perimeter']}" + references_text(res))
		add_layer(layer)
		total = sum(ha.values())
		self.message(f'Layer added: {name}, {total:,.1f} ha. Choose it in Region → Layer to analyse inside it',
		             'Success', 10)

	# Exports ----------------------------------------------------------------------------------------------------

	def follow_export(self, res):
		res['state'] = 'PENDING'
		self.exports.append(res)
		self.show_exports()
		self.message(f"Exporting {res['file']} to Google Drive/{res['folder']}", 'Info')
		if not self.timer.isActive():
			self.timer.start(POLL_MS)

	def show_exports(self):
		self.export_status.setText('\n'.join(f"{e['file']}: {e['state'].lower()}" for e in self.exports[-6:]))

	def poll_exports(self):
		running = [e for e in self.exports if e['state'] not in ('SUCCEEDED', 'FAILED', 'CANCELLED', 'UNKNOWN')]
		if not running:
			self.timer.stop()
			return

		def work():
			return [(e, services.task_status(e['operation'])) for e in running]

		def done(states):
			for e, st in states:
				if st['state'] != e['state']:
					e['state'] = st['state']
					if st['state'] == 'SUCCEEDED':
						self.exported(e)
					elif st['state'] in ('FAILED', 'CANCELLED', 'UNKNOWN'):
						self.message(f"{e['file']}: {st['state'].lower()} {st['error'] or ''}", 'Critical', 15)
			self.show_exports()

		task = QgsTask.fromFunction('MonitorEO: state of the exports', lambda t: work(),
		                            on_finished=lambda exc, r=None: done(r) if exc is None else None)
		self.tasks.append(task)
		QgsApplication.taskManager().addTask(task)

	def exported(self, e):
		"""Open an exported GeoTIFF from Google Drive for desktop, if it is on this computer."""
		roots = services.local_drive_folders()
		files = []
		for root in roots:
			files += services.find_exported(os.path.join(root, e['folder']), e['file'])
		tifs = [f for f in files if f.lower().endswith('.tif')]
		if not tifs:
			self.message(f"{e['file']} is in Google Drive/{e['folder']}", 'Success', 10)
			return
		path = tifs[0]
		if len(tifs) > 1:
			from osgeo import gdal
			path = os.path.join(tempfile.mkdtemp(prefix='monitoreo_'), os.path.splitext(e['file'])[0] + '.vrt')
			gdal.BuildVRT(path, tifs)
		layer = QgsRasterLayer(path, os.path.splitext(e['file'])[0])
		if layer.isValid():
			QgsProject.instance().addMapLayer(layer)
			self.message(f"{e['file']} added from Google Drive ({path})", 'Success', 10)
