"""Publication of the results of MonitorEO in a static web viewer, for the administrators of the site: a catalogue of
reports, each with its texts, maps (read by the browser from Cloud Optimized GeoTIFFs), charts (from the CSVs),
downloads and the call that produced each result.

A site is a folder:

    index.html, report.html, assets/   the viewer (copied from the folder viewer of this package at each publication)
    catalog.json                       the reports, made again from their report.json at each publication
    reports/<id>/report.json           a report in English: texts, region, variables, periods, results, files (see
                                       check_report); report.es.json, the same report in Spanish
    reports/<id>/maps/*.tif            its GeoTIFFs as COG (gdal_translate -of COG), with overviews
    reports/<id>/data/*.csv            its tables
    reports/<id>/files/*               the charts of the tools (PNG) and the other downloads (PDF, figures)
    reports/<id>/thumbnail.png         its image in the catalogue (thumbnail.es.png, that of the report in Spanish)

Serve it with any web server that answers HTTP range requests (GitHub Pages, nginx, Apache) or, on this computer,
with serve(). The viewer only reads files: it has no accounts and no forms, so whoever can write in the site (push to
its GitHub repository, rsync to its server) is who publishes. Publishing needs GDAL (osgeo).

A report is described by a dictionary or a YAML file (read_specs). It is in one language, lang: English (en, the
default) or Spanish (es). The two languages of a report are two specs with the same id: they share the files of
their results (the same data, maps and tables), and each one has its own report.json (reports/<id>/report.json in
English, reports/<id>/report.<lang>.json in another language), its image in the catalogue (thumbnail.png,
thumbnail.<lang>.png) and, if they differ, its own figures and downloads; publishing one language keeps the other one
and its files. The
texts made by this module (default titles, labels of the bands, legends, units, names of the analyses and of the
files, periods, licence) are in the language of the report, and the viewer shows each one in its language, with a
switch between them; the texts of a report are shown as they are written:

    id: 2026-10-sierra-nevada            # lowercase letters, digits and hyphens (default: from the title)
    lang: es                             # en (default) or es
    title: In which part of the year has the greenness changed since 2001, and where?
    summary: Only September has a significant trend of the EVI ...       (the answer in short)
    answer: The mean EVI of the park goes up in 9 of the 12 months ...    (paragraphs separated by a blank line)
    method: ...
    sections: [{title: Compared with REMOTE, text: ...}]
    region: {name: Sierra Nevada, designation: National Park, wdpa_id: 389011, area_km2: 859}
    authors: [OBSNEV - University of Granada]
    published: 2026-10-29                # default: today
    collection: Network of National Parks, October 2026
    tags: [PRESINMED]                    # short labels, e.g. the project: the catalogue filters the reports by them
                                         # (those of a published report: set_tags, monitoreo publish --tags ID TAG...)
    basemap: pnoa                        # base map of its maps: osm (OpenStreetMap, default), pnoa (orthophoto of
                                         # Spain, also under its image in the catalogue) or none
    results:                             # the outputs of the analysis, in the order of the page
      - answer: data/sn_trend.json        # an answer of the MCP server saved with its call: {call: {tool, args}, text}
        title: Trend of each month        # default: made from the call
        caption: ...
      - tool: download_trend              # or the call and the result of a function of monitoreo.services
        args: {region: {wdpa_id: 389011}, variable: EVI, sensor: Modis, start: 2001-01-01, end: 2024-12-31}
        result: {file: trend.tif, min: -0.002, max: 0.002, palette: [...]}
        palette: [8c510a, f2efe6, 01665e] # colours of the main band of a map (default: those of the result)
        basemap: osm                      # the base map of this map (default: that of the report)
        view: [-3.42, 37.03, -3.30, 37.10] # where the map opens, and its image in the catalogue (default: all of it)
        class_labels: [Dry, Intermediate, Wet] # of an area by class: the names of its classes, in order
        breaks: [0.05, 0.10]              # a map in the classes of its values (with class_labels; palette, their colours)
        trend: true                       # an annual series: the Sen line of its own values (Mann-Kendall p in its legend)
        chart: series_two                 # a table of two variables (column variable) over the years, an axis each
        png: fig/trend_es.png             # the PNG of its chart to download (default: that of the tool, in English;
                                          # in a report in another language, none unless given)
        labels: {control: Control}        # the names shown of the regions or zones of its chart (and of this one only)
        uses: [{variable: NDVI, sensor: Landsat}] # a result without its call (e.g. a table made from other results):
                                          # the variables of the catalog it was made from, which the report lists and
                                          # whose references it cites
      - file: ~/MonitorEO/trend_EVI_Modis_annual_2001-01-01_2024-12-31_20261028-233108.tif
                                          # or a file written by the MCP server: its call is read from its log
    downloads: [{path: report.pdf, title: Full report (PDF)}]
    thumbnail: fig/sierra_nevada.png     # default: the first map, or the first chart of a tool
    labels: {pinar_denso: Dense pine forest, control: Control}
                                         # the names that the viewer shows of the regions (series, zones) of its charts,
                                         # as their CSV names them (e.g. those of the regions of the calls), in the
                                         # language of the report; the files keep theirs. A result may have its own
    files: mcp_out                       # folders where to look for the files of the results by their name
    license: CC-BY-4.0                   # of its data and maps: id in LICENSES (default: LICENSE) or {name, url, text}

Its report.json also has the references of its results (monitoreo.references: those of their variables, Earth Engine
datasets and methods, of Google Earth Engine and of MonitorEO), each result with the numbers of its own, and the
credits that the terms of use of the data ask for; the page of the report lists them.

A YAML file may have several reports in `reports:`, with its other keys as the default of each one. Relative paths
are relative to the folder of the file.
"""

import csv
import datetime as dt
import glob
import http.server
import importlib
import json
import math
import os
import re
import shutil
import unicodedata
import warnings

from . import __version__
from . import about as about_
from . import anomalies as anomaly, assets, breaks, catalog, categorical, composite, coverage, figures, fire, maps, references
from . import sensors, timeseries, trends
from . import variable as variables

SCHEMA = 1
VIEWER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'viewer')
DEFAULT_SITE = os.path.expanduser(os.environ.get('MONITOREO_SITE') or '~/MonitorEO/visor')
CALLS_LOG = 'calls.jsonl'  # log of the MCP server in its folder of files: a line {time, tool, args, result} per call
SITE_TITLE = 'Results of MonitorEO-OBSNEV'
NODATA = -9999
THUMBNAIL_WIDTH = 480
MAP_OPACITY = 0.9  # that of the maps of the viewer (map.js)
# the PNOA orthophoto of the Instituto Geográfico Nacional of Spain: its WMS (for the images of the catalogue) and the
# credit it asks for (CC BY 4.0 scne.es)
PNOA_WMS = 'https://www.ign.es/wms-inspire/pnoa-ma'
PNOA_LAYER = 'OI.OrthoimageCoverage'
PNOA_CREDIT = 'PNOA orthophoto CC BY 4.0 scne.es (Instituto Geográfico Nacional, Spain)'
PNOA_CREDIT_ES = 'Ortofoto PNOA CC BY 4.0 scne.es (Instituto Geográfico Nacional, España)'

# licences of the data and maps of a report, by their SPDX id (text: after a colon); LICENSE is that of a report that
# does not give one
LICENSES = {
	'CC-BY-4.0': {'name': 'CC BY 4.0', 'url': 'https://creativecommons.org/licenses/by/4.0/deed.en',
	              'text': 'they can be copied, redistributed and adapted for any purpose, even commercially, provided '
	                      'the source is credited.'},
	'CC-BY-SA-4.0': {'name': 'CC BY-SA 4.0', 'url': 'https://creativecommons.org/licenses/by-sa/4.0/deed.en',
	                 'text': 'they can be copied, redistributed and adapted for any purpose, even commercially, provided '
	                         'the source is credited and adaptations are shared under the same licence.'},
	'CC0-1.0': {'name': 'CC0 1.0', 'url': 'https://creativecommons.org/publicdomain/zero/1.0/deed.en',
	            'text': 'public domain: they can be used for any purpose without conditions.'},
}
LICENSE = 'CC-BY-4.0'
# their texts in Spanish (and the deed of the licence in Spanish)
LICENSES_ES = {
	'CC-BY-4.0': 'se pueden copiar, redistribuir y adaptar para cualquier fin, también comercial, citando la fuente.',
	'CC-BY-SA-4.0': 'se pueden copiar, redistribuir y adaptar para cualquier fin, también comercial, citando la fuente '
	                'y con la misma licencia.',
	'CC0-1.0': 'dominio público: se pueden usar para cualquier fin sin condiciones.',
}

# type of analysis of each tool (region_stats with zones too: gradients; time_series with its seasonal profile by day of
# the year: profile; see _analysis), and its name in the viewer
ANALYSES = {'time_series': 'series', 'trend_table': 'trend', 'download_trend': 'trend', 'compare_series': 'comparison',
            'download_comparison': 'comparison', 'burn_severity': 'burn_severity', 'download_image': 'map',
            'timelapse': 'animation', 'area_by_class': 'areas', 'map_figure': 'map', 'transect': 'gradients', 'class_map': 'map',
            'anomalies': 'anomalies', 'recovery_metrics': 'recovery', 'recovery_map': 'recovery', 'breaks_map': 'map',
            'image_count': 'images', 'region_stats': 'statistics'}
ANALYSIS_NAMES = {'series': 'Time series', 'trend': 'Trend', 'comparison': 'Comparison of periods',
                  'burn_severity': 'Burn severity', 'map': 'Map', 'animation': 'Animation',
                  'areas': 'Area by class', 'gradients': 'Gradients', 'profile': 'Seasonal profile',
                  'anomalies': 'Standardized anomalies', 'recovery': 'Recovery after a disturbance',
                  'images': 'Number of images', 'statistics': 'Statistics of regions'}
ANIMATIONS = ('.gif', '.mp4')  # the files of the animations (services.timelapse)
# the chart of the CSV of each tool (the others, from its columns: burn_severity has the chart of the severity classes
# with the dNBR and the RdNBR, and a table of the statistics of each region with the RBR, without classes)
CHARTS = {'time_series': 'series', 'trend_table': 'trends', 'compare_series': 'comparison', 'area_by_class': 'areas',
          'transect': 'transect', 'anomalies': 'anomalies', 'image_count': 'images'}
CHART_TYPES = ('series', 'trends', 'comparison', 'burn_severity', 'areas', 'transitions', 'transect', 'zones', 'doy',
               'doy_profile', 'series_two', 'anomalies', 'images', 'table')

MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
          'November', 'December']
STEPS = {'daily': 'daily', '16-day': '16-day', 'monthly': 'monthly', 'annual': 'annual'}
PARTS = {'monthly': 'of each month', '16-day': 'of each 16-day period', 'annual': 'of the year'}
BY_STEP = {'monthly': 'by month', '16-day': 'by 16-day period', 'annual': 'by year'}
SENSORS = {'Modis': 'MODIS'}

# bands of the GeoTIFFs of the tools: label and unit ({u}: the unit of the variable)
BANDS = {
	'slope': ("Sen's slope", '{u}/year'),
	'tau': ("Kendall's τ", ''),
	'z': ('Mann-Kendall Z', ''),
	'p_value': ('Mann-Kendall p-value', ''),
	'intercept': ("Value of Sen's line in the first year", '{u}'),
	'n': ('Years with data', 'years'),
	'difference': ('Difference', '{u}'),
	'reference': ('Reference period', '{u}'),
	'other': ('Comparison period', '{u}'),
	'reference_std': ('Standard deviation between the years of the reference period', '{u}'),
	'dnbr': ('dNBR (NBR before − NBR after)', ''),
	'severity': ('Severity (USGS scale)', ''),
	'nbr_before': ('NBR before the fire', ''),
	'nbr_after': ('NBR after the fire', ''),
	'rbr': ('RBR (dNBR / (NBR before + 1.001))', ''),
	'rdnbr': ('RdNBR (dNBR / sqrt(max(|NBR before|, 0.001)))', ''),
	'red': ('Surface reflectance, red (true colour)', ''),
	'green': ('Surface reflectance, green (true colour)', ''),
	'blue': ('Surface reflectance, blue (true colour)', ''),
	# recovery_map (monitoreo.recovery.pixel_metrics): the metrics of the annual series of each pixel
	'reference_median': ('Reference: median of the years before the event', '{u}'),
	'reference_mad': ('Reference: median absolute deviation of the years before the event', '{u}'),
	'S95': ('S95 (Marcos et al. 2023): the value of the year after the event minus the reference median (negative: a '
	        'loss; the same as the impact)', '{u}'),
	'impact': ('Impact: the value of the year after the event minus the reference median (negative: a loss)', '{u}'),
	'impact_pct': ('Impact: the value of the year after the event minus the reference median, in % of it', '%'),
	'impact_mad': ('Impact: the value of the year after the event minus the reference median, in MADs (negative: a '
	               'decrease)', ''),
	'direction': ('Direction of the change the year after the event: -1 decrease, 1 increase', ''),
	'DIT_years': ('Years from the event to the inflection of the trend (DIT)', 'years'),
	'RRT_years': ('Years from the event until it is back in the reference interval: recovery time (RRT; no value: '
	              'not back in it or, with fewer than 3 reference years with data or a MAD of 0, not known)', 'years'),
	'RET_years': ('Years from the event to a new equilibrium (RET)', 'years'),
	'recovered_pct': ('Share of the loss recovered in the last year with data', '%'),
	'n_years': ('Years with a value', ''),
	'n_reference': ('Reference years with a value', ''),
	'beyond_null': ('Impact beyond that of the control pixels without the disturbance (1; 0: within their 2.5-97.5 '
	                'percentiles)', ''),
	# breaks_map (monitoreo.breaks, LandTrendr): the change of each pixel
	'year': ('First year of the change (LandTrendr)', ''),
	'magnitude': ('Magnitude of the change: the fitted value at its end minus at its start (negative: a '
	              'decrease)', '{u}'),
	'duration_years': ('Years that the change lasts (1: abrupt)', 'years'),
	'pre_value': ('Fitted value before the change', '{u}'),
	'rate': ('Rate of the change: its magnitude per year', '{u}/year'),
	'rmse': ('Root mean square error of the fit of LandTrendr', '{u}'),
	'n_segments': ('Segments of the model of LandTrendr', ''),
	'year_latest': ('Latest year in which the change can have started (after the first one in a gap of the images)', ''),
}
TRUE_COLOUR = ('the true colour (download_rgb) cannot be published in the viewer of results yet: leave it out of the '
               'report (its GeoTIFF and README stay on the computer)')
# the band z of a comparison of periods (download_comparison with its reference years): the standardized anomaly, not
# the Z of the trend test of a trend
ANOMALY_Z = {'en': ('Standardized anomaly (z): other minus reference, in standard deviations of the reference years',
                    '1'),
             'es': ('Anomalía estandarizada (z): el otro periodo menos el de referencia, en desviaciones típicas de los '
                    'años de referencia', '1')}
# its band p_value: Student's t of the difference of the means of the years, not the p-value of Mann-Kendall
ANOMALY_P = {'en': ("p-value (two-sided) of the difference of the means of the years: Student's t, n - 1 degrees of "
                    'freedom', '1'),
             'es': ('Valor p (bilateral) de la diferencia de las medias de los años: t de Student, n - 1 grados de '
                    'libertad', '1')}
COMPARISON_BANDS = ('difference', 'reference', 'other', 'reference_std')
# the same bands of a comparison without the trend of the reference (download_comparison with detrend): against the
# prediction of the least-squares line of the reference years, in its residual standard deviation
DETRENDED_BANDS = {
	'en': {'z': ('Standardized anomaly (z) without the trend of the reference: other minus the prediction of the line of '
	             'the reference years, in residual standard deviations', '1'),
	       'p_value': ("p-value (two-sided) of the other period against the prediction of the line of the reference "
	                   "years: Student's t of a prediction, n - 2 degrees of freedom", '1'),
	       'reference': ('Prediction of the line of the reference years for the comparison period', '{u}'),
	       'reference_std': ('Residual standard deviation of the reference years around their line', '{u}')},
	'es': {'z': ('Anomalía estandarizada (z) sin la tendencia de la referencia: el otro periodo menos la predicción de '
	             'la recta de los años de referencia, en desviaciones típicas residuales', '1'),
	       'p_value': ('Valor p (bilateral) del otro periodo frente a la predicción de la recta de los años de '
	                   'referencia: t de Student de una predicción, n - 2 grados de libertad', '1'),
	       'reference': ('Predicción de la recta de los años de referencia para el periodo de comparación', '{u}'),
	       'reference_std': ('Desviación típica residual de los años de referencia alrededor de su recta', '{u}')}}
# the band severity of a GeoTIFF of burn_severity, by its burn index (fire.index_of of its bands)
SEVERITY_BANDS = {'dNBR': BANDS['severity'],
                  'RdNBR': ('Severity class of Miller & Thode 2007 (0 unchanged, 1 low, 2 moderate, 3 high)', '')}
DIVERGING_BANDS = ('slope', 'tau', 'z', 'difference', 'dnbr', 'rbr', 'rdnbr', 'S95', 'impact', 'impact_pct', 'impact_mad')
# with the diverging ramp reversed, as fire.map_style: the burn indices (positive: burned, in red);
# S95, impact, impact_pct and impact_mad of a recovery_map (the year after minus the reference: negative, a loss) keep
# it (red, a decrease)
REVERSED_BANDS = ('dnbr', 'rbr', 'rdnbr')
# the categorical bands: their codes and labels (direction of a recovery_map: a decrease in red, or in blue for a
# temperature: the ends of trends.diverging)
CATEGORY_BANDS = {'direction': [(-1, 'Decrease', 'Descenso'), (1, 'Increase', 'Aumento')]}
# breaks_map: the bands of years (year_latest, the last year in which the change can have started where the images have a
# gap: only in the files that have it), and all the bands without a value where the model (n_segments) has no change
YEAR_BANDS = ('year', 'year_latest')
CHANGE_BANDS = YEAR_BANDS + ('magnitude', 'duration_years', 'pre_value', 'rate')
MAIN_BANDS = ('slope', 'difference', 'severity', 'rbr', 'rdnbr', 'recovered_pct')  # shown first when a GeoTIFF has them

# Languages ----------------------------------------------------------------------------------------------------------
# A report is in one language (its key lang): English (the default) or Spanish. The two versions of a report have the
# same id and share the files of its results; the texts that this module writes (titles, labels, legends, units, names
# of the analyses and of the files, periods) are in the language of the report.
LANGS = ('en', 'es')
MONTHS_ES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre',
             'noviembre', 'diciembre']
STEPS_ES = {'daily': 'diaria', '16-day': 'de 16 días', 'monthly': 'mensual', 'annual': 'anual'}
FRAMES_ES = {'daily': 'diarios', '16-day': 'de 16 días', 'monthly': 'mensuales', 'annual': 'anuales'}
PROFILES_ES = {'daily': 'diario', '16-day': 'de 16 días', 'monthly': 'mensual', 'annual': 'anual'}
PARTS_ES = {'monthly': 'de cada mes', '16-day': 'de cada periodo de 16 días', 'annual': 'del año'}
BY_STEP_ES = {'monthly': 'por mes', '16-day': 'por periodo de 16 días', 'annual': 'por año'}
ANALYSIS_NAMES_ES = {'series': 'Serie temporal', 'trend': 'Tendencia', 'comparison': 'Comparación de periodos',
                     'burn_severity': 'Severidad de incendios', 'map': 'Mapa', 'animation': 'Animación',
                     'areas': 'Superficie por clase', 'gradients': 'Gradientes', 'profile': 'Perfil estacional',
                     'anomalies': 'Anomalías estandarizadas', 'recovery': 'Recuperación tras una perturbación',
                     'images': 'Número de imágenes', 'statistics': 'Estadísticas de regiones'}
STATS_ES = {'mean': 'media', 'median': 'mediana', 'min': 'mínimo', 'max': 'máximo', 'std': 'desviación típica',
            'cv': 'coeficiente de variación', 'sum': 'suma', 'count': 'número'}
BANDS_ES = {
	'slope': ('Pendiente de Sen', '{u}/año'),
	'tau': ('τ de Kendall', ''),
	'z': ('Z de Mann-Kendall', ''),
	'p_value': ('Valor p de Mann-Kendall', ''),
	'intercept': ('Valor de la recta de Sen en el primer año', '{u}'),
	'n': ('Años con datos', 'años'),
	'difference': ('Diferencia', '{u}'),
	'reference': ('Periodo de referencia', '{u}'),
	'other': ('Periodo de comparación', '{u}'),
	'reference_std': ('Desviación típica entre los años del periodo de referencia', '{u}'),
	'dnbr': ('dNBR (NBR antes − NBR después)', ''),
	'severity': ('Severidad (escala del USGS)', ''),
	'nbr_before': ('NBR antes del incendio', ''),
	'nbr_after': ('NBR después del incendio', ''),
	'rbr': ('RBR (dNBR / (NBR antes + 1,001))', ''),
	'rdnbr': ('RdNBR (dNBR / sqrt(max(|NBR antes|, 0,001)))', ''),
	'red': ('Reflectividad de la superficie, rojo (color verdadero)', ''),
	'green': ('Reflectividad de la superficie, verde (color verdadero)', ''),
	'blue': ('Reflectividad de la superficie, azul (color verdadero)', ''),
	'reference_median': ('Referencia: mediana de los años anteriores al evento', '{u}'),
	'reference_mad': ('Referencia: desviación absoluta mediana de los años anteriores al evento', '{u}'),
	'S95': ('S95 (Marcos et al. 2023): el valor del año siguiente al evento menos la mediana de referencia (negativo: '
	        'una pérdida; lo mismo que el impacto)', '{u}'),
	'impact': ('Impacto: el valor del año siguiente al evento menos la mediana de referencia (negativo: una pérdida)',
	           '{u}'),
	'impact_pct': ('Impacto: el valor del año siguiente al evento menos la mediana de referencia, en % de ella', '%'),
	'impact_mad': ('Impacto: el valor del año siguiente al evento menos la mediana de referencia, en MAD (negativo: '
	               'un descenso)', ''),
	'direction': ('Sentido del cambio el año siguiente al evento: -1 descenso, 1 aumento', ''),
	'DIT_years': ('Años desde el evento hasta la inflexión de la tendencia (DIT)', 'años'),
	'RRT_years': ('Años desde el evento hasta volver al intervalo de referencia: tiempo de recuperación (RRT; sin '
	              'valor: no ha vuelto o, con menos de 3 años de referencia con datos o una MAD de 0, no se sabe)', 'años'),
	'RET_years': ('Años desde el evento hasta un nuevo equilibrio (RET)', 'años'),
	'recovered_pct': ('Parte de la pérdida recuperada en el último año con datos', '%'),
	'n_years': ('Años con valor', ''),
	'n_reference': ('Años de referencia con valor', ''),
	'beyond_null': ('Impacto fuera del de los píxeles de control sin la perturbación (1; 0: entre sus percentiles '
	                '2,5 y 97,5)', ''),
	'year': ('Primer año del cambio (LandTrendr)', ''),
	'magnitude': ('Magnitud del cambio: el valor ajustado al final menos al principio (negativo: una bajada)',
	              '{u}'),
	'duration_years': ('Años que dura el cambio (1: brusco)', 'años'),
	'pre_value': ('Valor ajustado antes del cambio', '{u}'),
	'rate': ('Ritmo del cambio: su magnitud por año', '{u}/año'),
	'rmse': ('Raíz del error cuadrático medio del ajuste de LandTrendr', '{u}'),
	'n_segments': ('Segmentos del modelo de LandTrendr', ''),
	'year_latest': ('Último año en que pudo empezar el cambio (después del primero en un hueco de las imágenes)', ''),
}
SEVERITY_BANDS_ES = {'dNBR': BANDS_ES['severity'],
                     'RdNBR': ('Clase de severidad de Miller y Thode 2007 (0 sin cambios, 1 baja, 2 moderada, 3 alta)',
                               '')}
# the classes of the burn indices (monitoreo.fire.legend) in Spanish, by their English name
SEVERITY_CLASSES_ES = {'Enhanced regrowth, high': 'Rebrote alto', 'Enhanced regrowth, low': 'Rebrote bajo',
                       'Unburned': 'No quemado', 'Low severity': 'Severidad baja',
                       'Moderate-low severity': 'Severidad moderada-baja',
                       'Moderate-high severity': 'Severidad moderada-alta', 'High severity': 'Severidad alta',
                       'Unchanged': 'Sin cambios', 'Moderate severity': 'Severidad moderada'}
TREND_CLASSES_ES = {-1: 'descenso significativo', 0: 'sin tendencia significativa', 1: 'aumento significativo'}
# the words of the units of the catalog ('[days]', '[mm/day]', '[day of year]'), in Spanish
UNIT_WORDS_ES = [('day of year', 'día del año'), ('days', 'días'), ('day', 'día'), ('months', 'meses'),
                 ('month', 'mes'), ('years', 'años'), ('year', 'año')]
DEFAULT_AUTHORS = {'en': 'OBSNEV - University of Granada', 'es': 'OBSNEV - Universidad de Granada'}


def lang_of(value=None):
	"""The language of a report: 'en' (the default, also for None) or 'es'; ValueError for another one."""
	key = str(value or 'en').strip().lower()
	if key not in LANGS:
		raise ValueError(f"unknown language {value} of a report: one of {', '.join(LANGS)}")
	return key


def report_name(lang='en'):
	"""The name of the report.json of a report in LANG in its folder: report.json (English), report.<lang>.json."""
	return 'report.json' if lang_of(lang) == 'en' else f'report.{lang}.json'


def _es(lang):
	return lang == 'es'


def _numtext(v, lang='en'):
	"""A number of a generated text (a break, a percentile): 0.05, in Spanish 0,05."""
	s = f'{v:g}'
	return s.replace('.', ',') if _es(lang) else s


def _months(lang):
	return MONTHS_ES if _es(lang) else MONTHS


def fire_variable(args):
	"""The variable of the catalog of a call of burn_severity: RBR with index RBR, RdNBR with index RdNBR, else NBR."""
	index = str((args or {}).get('index') or '').lower()
	return {'rbr': 'RBR', 'rdnbr': 'RdNBR'}.get(index, 'NBR')


def burn_index(args):
	"""The burn index of a call of burn_severity: 'dNBR' (the default), 'RBR' or 'RdNBR'."""
	return {'NBR': 'dNBR'}.get(fire_variable(args), fire_variable(args))


def band_text(name, bands=None, lang='en', detrend=False):
	"""(label, unit) of the band NAME of a GeoTIFF of the tools with the bands BANDS (None for an unknown band) in LANG:
	the band severity, that of the burn index of the GeoTIFF (the classes of the USGS or those of Miller & Thode
	2007); the band z, the Z of Mann-Kendall of a trend, or the standardized anomaly of a comparison of periods (and its
	p_value, that of Student's t); with DETREND, those of a comparison without the trend of the reference."""
	if detrend and name in DETRENDED_BANDS['en'] and any(b in COMPARISON_BANDS for b in bands or ()):
		return DETRENDED_BANDS[lang_of(lang)][name]
	table, severity = (BANDS_ES, SEVERITY_BANDS_ES) if _es(lang) else (BANDS, SEVERITY_BANDS)
	if name == 'z' and any(b in COMPARISON_BANDS for b in bands or ()):  # of a comparison: the anomaly
		return ANOMALY_Z[lang_of(lang)]
	if name == 'p_value' and any(b in COMPARISON_BANDS for b in bands or ()):
		return ANOMALY_P[lang_of(lang)]
	if name == 'severity':
		return severity.get(fire.index_of(bands), table['severity'])
	return table.get(name, (None, '{u}'))


# Reading the reports ------------------------------------------------------------------------------------------------

def read_specs(path):
	"""The reports of a YAML (or JSON) file: one, or several in `reports:` with the other keys as the default of each
	one; its dates may have no quotes (start: 2001-01-01). Returns [(spec, folder of the file)]."""
	import yaml
	from .recipe import dates_as_text
	with open(os.path.expanduser(path), encoding='utf-8') as f:
		data = dates_as_text(yaml.safe_load(f))
	base = os.path.dirname(os.path.abspath(os.path.expanduser(path)))
	if not isinstance(data, dict):
		raise ValueError(f'{path}: a report is a dictionary (see monitoreo.publish)')
	if 'reports' in data:
		common = {k: v for k, v in data.items() if k != 'reports'}
		return [(dict(common, **r), base) for r in data['reports']]
	return [(data, base)]


def slug(text):
	"""Lowercase ASCII letters, digits and hyphens of TEXT (an id of a report)."""
	text = unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode()
	return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')[:60]


def _list(x):
	return [] if x is None else list(x) if isinstance(x, (list, tuple)) else [x]


def _path(p, base):
	return os.path.normpath(os.path.join(base, os.path.expanduser(str(p))))


def _find(path, base, folders):
	"""PATH (relative to BASE), or a file of the same name in FOLDERS (the files of a result that were moved)."""
	p = _path(path, base)
	if os.path.isfile(p):
		return p
	for d in folders:
		q = os.path.join(d, os.path.basename(str(path)))
		if os.path.isfile(q):
			return q
	raise FileNotFoundError(f"cannot find {path}" + (f" (nor in {', '.join(folders)})" if folders else ''))


def calls_log(folder=None):
	"""Path of the log of the calls of the MCP server, in FOLDER (default: its folder MONITOREO_OUTPUT)."""
	folder = folder or os.environ.get('MONITOREO_OUTPUT') or '~/MonitorEO'
	return os.path.join(os.path.expanduser(folder), CALLS_LOG)


def log_call(tool, args, result, folder=None):
	"""Append the call of a tool that wrote files ({tool, args, result}) to the log of the MCP server, so that
	publish() finds the call of each file."""
	path = calls_log(folder)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, 'a', encoding='utf-8') as f:
		f.write(json.dumps({'time': dt.datetime.now().isoformat(timespec='seconds'), 'tool': tool, 'args': args,
		                    'result': result}, ensure_ascii=False, default=str) + '\n')


def _logged_call(path, log, same=False):
	"""The last call of the log LOG that wrote a file of the name of PATH (any of its files: also the GIF of an
	animation made as a video, whose file is the MP4), with SAME only this very file, not one of the same name in another
	folder: {tool, args, result}, whose file is PATH; or None."""
	if not log or not os.path.isfile(log):
		return None
	name, here, found = os.path.basename(path), os.path.realpath(path), None
	with open(log, encoding='utf-8') as f:
		for line in f:
			try:
				c = json.loads(line)
			except ValueError:
				continue
			res = c.get('result') or {}
			of = [k for k in ('file', 'gif', 'csv', 'chart') if isinstance(res.get(k), str) and
			      os.path.basename(res[k]) == name and (not same or os.path.realpath(os.path.expanduser(res[k])) == here)]
			if of:
				found = dict(c, result=dict(res, **{k: path for k in of}))
	return found


class NoParametersWarning(UserWarning):
	"""A file of a report whose call is not known: neither in the log of the MCP server nor in a file of parameters next
	to it, so that the report cannot say its variable, its unit nor its data."""


def used_args(tool, args, result=None):
	"""ARGS of a call of TOOL without the step that the older versions saved with an area by class of breaks and did not use
	(theirs is of the whole period, monitoreo.parameters.AREA_STEPS): when its RESULT (its rows, or its CSV) has no dates."""
	if tool != 'area_by_class' or not args or args.get('trend') or not args.get('step'):
		return args
	result = result if isinstance(result, dict) else {}
	rows, path = result.get('rows'), result.get('csv')
	if isinstance(rows, list) and rows and isinstance(rows[0], dict):
		columns = set(rows[0])
	else:
		columns = _columns(os.path.expanduser(path)) if isinstance(path, str) and os.path.isfile(os.path.expanduser(path)) else set()
	return {k: v for k, v in args.items() if k != 'step'} if columns and 'date' not in columns else args


def _saved_call(path):
	"""The call of the file PATH by the parameters that its tool saved next to it (<file>.parameters.json, see
	monitoreo.parameters), as _logged_call: {tool, args, result}, with what of the result the parameters give (unit,
	title of the y axis, data_source, mode, stats), without Earth Engine; or None, with a warning."""
	from . import parameters
	saved = parameters.path_of(path)
	name = os.path.basename(path)
	if not os.path.isfile(saved):
		warnings.warn(NoParametersWarning(
			f'{name}: its call is not in the log of the MCP server and there is no {os.path.basename(saved)} next to it, so the '
			'report does not say its variable, its unit nor its data: copy that file with it, or give its title, tool and '
			'args (or uses, the variables it was made from)'), stacklevel=2)
		return None
	try:
		p = parameters.read(saved)
		if p['analysis'] not in parameters.ANALYSES:
			raise ValueError(f"{p['analysis']!r} is not an analysis of MonitorEO")
	except (OSError, ValueError) as e:
		warnings.warn(NoParametersWarning(f'{name}: {os.path.basename(saved)} is not used: {e}'), stacklevel=2)
		return None
	tool, args = p['analysis'], p['parameters']
	if tool == 'area_by_class' and not args.get('trend') and parameters._before(p.get('monitoreo'), parameters.AREA_STEPS):
		args = {k: v for k, v in args.items() if k != 'step'}  # saved but not used (used_args), also if PATH is its chart
	return {'tool': tool, 'args': args, 'result': _result_of(tool, args, path)}


def _result_of(tool, args, path):
	"""What the parameters of a call of TOOL with ARGS say of its result, the file PATH: its unit, the title of its y
	axis and the data of its values, as the services give them."""
	import inspect
	from . import services
	table = path.lower().endswith('.csv')
	out = {'csv' if table else 'file': path}
	columns = _columns(path) if table else set()
	if tool == 'area_by_class' and {'from_label', 'to_label'} <= columns:
		out['mode'] = 'transitions'
		mixed = _method_warning_of(path)
		if mixed:
			out['warnings'] = [mixed]
	if tool == 'area_by_class' and args.get('trend') and {'class', 'ha'} <= columns:
		chance = _chance_of(path, args)
		if chance:
			out['by_chance'] = chance
	if 'zone_label' in columns and tool != 'trend_table':
		out['stats'] = [s for s in _list(args.get('stats')) or services.REGION_STATS if s in columns]
	if not (args.get('variable') or args.get('collection') or args.get('image')):
		return out  # the severity of a fire, the area of a land cover: they say their own
	own = inspect.signature(getattr(services, tool)).parameters
	given = {k: args.get(k, own[k].default if k in own and own[k].default is not inspect.Parameter.empty else None)
	         for k in inspect.signature(services.make_spec).parameters if k != 'two_periods'}
	stat = args.get('stat') or ('mean' if 'stat' in own else None)
	try:
		with coverage.collect() as notes, warnings.catch_warnings():  # those of its period came with the result
			warnings.simplefilter('ignore')
			spec = services.make_spec(**{k: v for k, v in given.items() if v is not None})
			unit = services._unit(spec, stat)
			if tool == 'download_comparison' and args.get('z'):
				out.update(unit='[unitless]', variable_unit=unit)
			else:
				out['unit'] = unit
			if tool in ('time_series', 'transect') and not is_profile(tool, args):
				out['ylabel'] = services._ylabel(spec, stat)
			_note_more_data(args, given, own)
			out['data_source'] = notes.source()
	except (ValueError, KeyError, TypeError) as e:
		warnings.warn(NoParametersWarning(f'{os.path.basename(path)}: its unit and its data are not said: {e}'), stacklevel=2)
	return out


def _method_warning_of(path):
	"""The warning of the changes of a land cover map (classes.method_warning) from its CSV at PATH, without the change of each
	pair of maps, which is not in it; None for a map without that warning, or a table of other origin."""
	from . import classes, landcover
	with open(path, newline='', encoding='utf-8-sig') as f:
		rows = list(csv.DictReader(f))
	try:
		m = next(m for m in landcover.maps() if m['name'] == rows[0]['map'])
		change = classes.changed([{**r, 'ha': float(r['ha'])} for r in rows])
		return classes.method_warning(m, int(rows[0]['year']), int(rows[0]['other_year']), None, change)
	except (StopIteration, IndexError, KeyError, TypeError, ValueError):
		return None


def _chance_of(path, args):
	"""The hectares expected by chance (monitoreo.classes.by_chance) of the CSV at PATH of the classes of a trend, computed with
	ARGS; None without any hectares."""
	from . import classes
	with open(path, newline='', encoding='utf-8-sig') as f:
		rows = [(int(float(r['class'])), float(r['ha'])) for r in csv.DictReader(f) if r.get('class') and r.get('ha')]
	fdr = float(args['fdr']) if args.get('fdr') else None  # its threshold is not in the CSV
	years = None
	if args.get('start') and args.get('end'):  # those of the period, as the CSV does not tell which have data
		years = int(str(args['end'])[:4]) - int(str(args['start'])[:4]) + 1
	info = classes.by_chance([('', {c: h}) for c, h in rows], float(args.get('alpha') or 0.05), str(args.get('test') or 'mk').lower(),
	                         years, fdr and {'q': fdr})
	return info and dict(info, text=classes.chance_text(info))


def _note_more_data(args, given, own):
	"""Note (coverage.used) the other data of the values of a call with ARGS, besides those of GIVEN (the arguments of
	make_spec: its variable between start and end), as its service does: the other period of a comparison, whose satellites
	may not be those of the reference (Landsat 5; 8 and 9), the reference of the anomalies that begins before the series,
	and the variable of the right axis. OWN: the parameters of its tool."""
	from . import services
	from .variable import pin_where

	def note(**period):
		services.make_spec(**{k: v for k, v in dict(given, **period).items() if v is not None})
	if 'other_start' in own and args.get('other_start') and args.get('other_end'):
		note(start=args['other_start'], end=args['other_end'],  # its conditions, those of the reference period
		     where=pin_where(given.get('where'), given.get('start'), given.get('end')))
	first = args.get('reference') if 'reference' in own else None
	first = anomaly.reference_days(first)[0] if first else None
	if first and given.get('start') and str(first) < str(given['start']):
		note(start=str(first))
	name = args.get('other_variable') if 'other_variable' in own else None
	if name:
		sensor, collection = args.get('other_sensor') or given.get('sensor'), args.get('other_collection')
		services._other_spec(name, sensor, given.get('start'), given.get('end'), args.get('other_metric') or
		                     services.only_metric(name, sensor, collection) or 'mean', given.get('season'),
		                     given.get('quality'), given, collection)


def _answer_result(ans):
	"""The result of the answer ANS of a tool of the MCP server ({call, text}): the first object of its text, given as the
	object itself, as its JSON in a string or as the blocks {type: text, text: JSON} that the MCP clients return. ValueError
	if it has a text without any."""
	texts = _list(ans.get('text'))
	for t in texts:
		if isinstance(t, dict) and t.get('type') == 'text' and isinstance(t.get('text'), str):
			t = t['text']
		if isinstance(t, str):
			try:
				t = json.loads(t)
			except ValueError:  # words, not a result
				continue
		if isinstance(t, dict):
			return t
	if texts:
		raise ValueError(f"the answer of {(ans.get('call') or {}).get('tool') or 'a tool'} has no result in its text, which must hold "
		                 'the JSON object that the tool returned (as an object or as a string)')
	return {}


def _items(spec, base, folders, log):
	"""The results of SPEC as {tool, args, result, title, caption, ...}, with the paths of their files resolved (the MP4
	of an animation that is no longer there is left out: its GIF is the animation)."""
	from . import parameters
	for item in _list(spec.get('results')):
		item = {'file': item} if isinstance(item, str) else dict(item)
		if 'answer' in item:
			ans = item.pop('answer')
			if isinstance(ans, str):
				with open(_find(ans, base, ()), encoding='utf-8') as f:
					ans = json.load(f)
			call = ans.get('call') or {}
			if ans.get('is_error'):
				raise ValueError(f"the answer of {call.get('tool')} is an error: {ans.get('text')}")
			item.setdefault('tool', call.get('tool'))
			item.setdefault('args', call.get('args'))
			if 'result' not in item:
				item['result'] = _answer_result(ans)
		elif 'file' in item and 'result' not in item:
			path = _find(item.pop('file'), base, folders)
			c = _logged_call(path, log, same=True)
			if c is None and os.path.isfile(parameters.path_of(path)) and not item.get('tool'):  # those next to it, first
				c = _saved_call(path)
			c = c or _logged_call(path, log)  # a copy of a file of the log
			known = item.get('tool') or item.get('title') and (item.get('uses') or  # or a photo with its title
			                                                    path.lower().endswith(figures.FORMATS))
			if c is None and not known and not os.path.isfile(parameters.path_of(path)):
				_saved_call(path)  # its warning
			c = c or {}
			item.setdefault('tool', c.get('tool'))
			item.setdefault('args', c.get('args'))
			item['result'] = c.get('result') or {'file' if path.lower().endswith(('.tif', '.tiff') + ANIMATIONS +
			                                                                      figures.FORMATS) else 'csv': path}
		res = dict(item.get('result') or {})
		if isinstance(res.get('gif'), str) and str(res.get('file') or '').lower().endswith('.mp4'):
			try:
				_find(res['file'], base, folders)
			except FileNotFoundError:  # the video deleted or moved: the GIF, without it
				res['file'] = res['gif']
		for k in ('file', 'gif', 'csv', 'chart'):
			if isinstance(res.get(k), str):
				res[k] = _find(res[k], base, folders)
		if item.get('png') is not None:  # the PNG of its chart given by the spec (e.g. one with its texts in Spanish)
			res['chart'] = _find(item.pop('png'), base, folders)
			item['png_given'] = True
		item['result'] = res
		item['tool'], item['args'] = services_call(item.get('tool'), dict(item.get('args') or {}))
		item['args'] = used_args(item['tool'], item['args'], res)
		yield item


# Texts --------------------------------------------------------------------------------------------------------------

# the abbreviations of the months in the dates of the texts, as the viewer writes them (common.js, MONTHS)
MONTHS_SHORT = {'en': [m[:3] for m in MONTHS],
                'es': ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sept', 'oct', 'nov', 'dic']}


def _date(d, lang='en'):
	y, m, day = str(d)[:10].split('-')
	return f'{int(day)} {MONTHS_SHORT[lang][int(m) - 1]} {y}'


def period_text(start, end, lang='en'):
	"""'2001-2024', '2023' or '15 May 2023 - 14 Aug 2023' (in Spanish '15 may 2023 - 14 ago 2023')."""
	start, end = str(start)[:10], str(end)[:10]
	if start[5:] == '01-01' and end[5:] == '12-31':
		return start[:4] if start[:4] == end[:4] else f'{start[:4]}-{end[:4]}'
	return f'{_date(start, lang)} - {_date(end, lang)}'


def season_text(season, lang='en'):
	"""' (June to August)' or ' (15 May to 14 August)' of a season ['MM-DD', 'MM-DD'] (in Spanish ' (junio a agosto)',
	' (15 de mayo a 14 de agosto)'); that of a whole month is its name: ' (September)'."""
	if not season:
		return ''
	(m1, d1), (m2, d2) = [map(int, str(s).split('-')) for s in season]
	last = (dt.date(2001 + (m2 == 12), m2 % 12 + 1, 1) - dt.timedelta(days=1)).day
	months = _months(lang)
	whole = d1 == 1 and (d2 == last or (m2 == 2 and d2 >= 28))
	if whole and m1 == m2:
		return f' ({months[m1 - 1]})'
	if _es(lang):
		return f' ({months[m1 - 1]} a {months[m2 - 1]})' if whole else \
			f' ({d1} de {months[m1 - 1]} a {d2} de {months[m2 - 1]})'
	if whole:
		return f' ({months[m1 - 1]} to {months[m2 - 1]})'
	return f' ({d1} {months[m1 - 1]} to {d2} {months[m2 - 1]})'


def comparison_periods(args, lang='en'):
	"""(reference, other, months) of a comparison of two periods (download_comparison ARGS) as the names of its layers
	say them: with a season, by its years ('1984-85 to 1994-95' for a season across the new year, '2017-2019' for
	another) and its months ('October to July'); without one, by their dates ('1 Oct 1984 to 31 Jul 1995', '2017-2019').
	In Spanish with «a» ('1984-85 a 1994-95', 'octubre a julio')."""
	to = ' a ' if _es(lang) else ' to '
	season = args.get('season')

	def years(start, end):
		start, end = str(start)[:10], str(end)[:10]
		if not season:
			return period_text(start, end, lang).replace(' - ', to)
		return composite.years_name((start, end), season, to)  # 1984-85 to 1994-95, across the new year

	ref = years(args['start'], args['end']) if args.get('start') and args.get('end') else ''
	oth = years(args['other_start'], args['other_end']) if args.get('other_start') and args.get('other_end') else ''
	return ref, oth, season_text(season, lang).strip()[1:-1] if season else ''


def _ordinal(p):
	"""'1st', '2nd', '99th' or '2.5th' of a percentile P."""
	x = float(p)
	if not x.is_integer():
		return f'{x:g}th'
	n = int(x)
	return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _var(args):
	"""The variable of a call: 'NDVI (Sentinel-2)', or the ID (as the tools take it: ee.ImageCollection("X") is X),
	band (or the reducer of its bands, see variable.band_text) and terrain of the data of Earth Engine outside the
	catalog ('IDAHO_EPSCOR/TERRACLIMATE pr', 'IDAHO_EPSCOR/TERRACLIMATE sum of aet, def')."""
	if not args.get('variable') and (args.get('collection') or args.get('image')):
		return ' '.join(str(x) for x in (assets.normalize(args.get('collection') or args.get('image')),
		                                 variables.band_text(args), args.get('terrain')) if x)
	v = args.get('variable') or ''
	s = SENSORS.get(args.get('sensor'), args.get('sensor'))
	return f'{v} ({s})' if s else str(v)


def data_unit(args):
	"""The unit in UDUNITS of the data of Earth Engine by their ID of a call with ARGS, as the services compute them
	(see variable.given_unit): 'degree' for the slope or the aspect of an image, 'degC' for '°C', '1' for 'unitless';
	'' if none was given. If it is not a unit (then the call fails), as given."""
	from . import variable
	asset = assets.normalize(args.get('collection') or args.get('image'))
	try:
		return variable.given_unit(args.get('unit'), asset, args.get('terrain') if args.get('image') else None)
	except ValueError:
		return str(args.get('unit') or '').strip()


def is_static(args):
	"""Whether the variable of the call with ARGS is a fixed layer without dates (elevation, slope, or an image of
	Earth Engine given with image=): its results have no period, temporal metric or pixel filters, even if the call
	gives them (QGIS sends its greyed-out dates)."""
	if not args.get('variable') and args.get('image'):
		return True
	return bool((_entry(args.get('variable'), args.get('sensor'), args.get('collection'), args.get('ref')) or {}).get('static'))


def is_profile(tool, args):
	"""Whether a call of TOOL with ARGS is the seasonal profile by day of the year (time_series with doy and interannual
	or other_variable, see report.is_profile): its chart is doy_profile, a line per variable, not a line per year."""
	from .report import is_profile as profile  # report imports this module
	return tool == 'time_series' and profile(args or {})


def _other_args(args):
	"""The arguments of the variable of the right axis of a profile by day of the year (other_variable, a variable of
	the catalog; its sensor, by default that of the first one), as those of a variable."""
	return dict(args, variable=args.get('other_variable'), sensor=args.get('other_sensor') or args.get('sensor'),
	            collection=args.get('other_collection'), ref=None, image=None)


def _zone_name_es(zones):
	"""The zones in words in Spanish (services.zone_name), e.g. «bandas de ELEVATION (Copernicus)»."""
	from . import landcover
	from .services import zone_name
	if landcover.is_landcover(zones):
		return landcover.zones_name(zones, 'es')
	kind = 'clases' if zone_name(zones).endswith(' classes') else 'bandas'
	v = zones.get('variable') or zones.get('index')
	return f"{kind} de {v} ({zones['sensor']})" if zones.get('sensor') else f'{kind} de {v}'


def _stat_es(s):
	"""A statistic or metric between the years in Spanish: 'mediana', 'percentil 90'."""
	s = str(s)
	m = re.fullmatch(r'p(\d+(?:\.\d+)?)', s)
	return f"percentil {m.group(1).replace('.', ',')}" if m else STATS_ES.get(s, s)


# the classes of a variable in each step (area_by_class with breaks and step), in a title: in English and in Spanish
AREA_STEPS = {'annual': ('each year', 'cada año'), 'monthly': ('each month', 'cada mes'), '16-day': ('each 16 days', 'cada 16 días')}


def _title_es(tool, args):
	"""A title in Spanish of the result of a call (as default_title)."""
	var, season = _var(args), season_text(args.get('season'), 'es')
	period = period_text(args['start'], args['end'], 'es') if args.get('start') and args.get('end') else ''
	other = period_text(args['other_start'], args['other_end'], 'es') \
		if args.get('other_start') and args.get('other_end') else ''
	step = args.get('step') or ('annual' if tool in ('trend_table', 'download_trend', 'timelapse') else 'monthly')
	dated = f', {period}{season}' if period and not is_static(args) else ''
	if is_profile(tool, args):
		from .report import _interannual
		names = var + (f" y {_var(_other_args(args))}" if args.get('other_variable') else '')
		return (f'Perfil {PROFILES_ES.get(step, step)} de {names} por día del año' + (f', {period}' if period else '')
		        + season + f': {_stat_es(_interannual(args))} de los años')
	if tool == 'time_series':
		return f'Serie temporal {STEPS_ES.get(step, step)} de {var}, {period}{season}' + (
			', por día del año' if args.get('doy') else '') + (', con la opción de la marea (M2)' if args.get('tide') else '')
	if tool == 'trend_table':
		what = 'Tendencia anual' if step == 'annual' else f'Tendencia {PARTS_ES.get(step, step)}'
		by = f" por {_zone_name_es(args['zones'])}" if isinstance(args.get('zones'), dict) else ''
		return f'{what} de {var}{by}, {period}{season}' + (', con la opción de la marea (M2)' if args.get('tide') else '')
	if tool == 'download_trend':
		part = args.get('part')
		if step == 'annual' or not part:
			what = 'tendencia anual'
		else:
			what = f'tendencia de {MONTHS_ES[int(part) - 1]}' if step == 'monthly' else \
				f'tendencia del periodo de 16 días {part}'
		return f'Mapa de la {what} de {var}, {period}{season}' + significant_text(args, 'es')
	if tool == 'compare_series':
		return f'{var} {BY_STEP_ES.get(step, step)}: {other} comparado con {period}{season}'
	if tool == 'download_comparison':
		return f'Mapa de la diferencia de {var}: {other} menos {period}{season}'
	if tool == 'burn_severity':
		sensor = args.get('sensor') or 'Sentinel-2'
		name = SENSORS.get(sensor, sensor)
		if str(sensor).lower() == 'modis':
			name += ' Aqua' if 'MYD' in str(args.get('collection') or '').upper() else ' Terra'
		return f'Severidad del incendio ({burn_index(args)} de {name}): antes, {period}; después, {other}'
	if tool == 'download_image':
		return f'Mapa de {var}' if is_static(args) or not period else f'Mapa de {var}, {period}{season}'
	if tool == 'download_rgb':
		return f'Color verdadero de las imágenes de {var}, {period}{season}'
	if tool == 'timelapse':
		return f'Animación de {var}, fotogramas {FRAMES_ES.get(step, step)}, {period}{season}'
	if tool in ('recovery_metrics', 'recovery_map'):
		what = 'Recuperación' if tool == 'recovery_metrics' else 'Mapa de la recuperación'
		return f"{what} de {var} tras {args.get('event')}, {period}{season}"
	if tool == 'anomalies':
		return f'Anomalías estandarizadas de {var}, {period}{season}'
	if tool == 'image_count':
		return f'Número de imágenes de {var}, {period}{season}'
	if tool == 'map_figure':
		return f'Figura del mapa de {var}{dated}'
	if tool == 'transect':
		return f'Perfil de {var} a lo largo de una línea{dated}'
	if tool == 'region_stats' and isinstance(args.get('zones'), dict):
		return f"Estadísticas de {var} por {_zone_name_es(args['zones'])}{dated}"
	if tool == 'area_by_class':
		if args.get('landcover'):
			from . import landcover
			try:
				name = landcover.find(args['landcover'])['name']
			except ValueError:
				name = str(args['landcover'])
			if args.get('other_year'):
				return f"Cambios de las clases de {name} de {args.get('year') or 'su último año'} a {args['other_year']}"
			return f"Superficie de cada clase de {name}" + (f" {args['year']}" if args.get('year') else '')
		what, part = var, args.get('part')
		if args.get('trend'):
			step = args.get('step') or 'annual'
			what = f'la tendencia de {var}' if step == 'annual' or not part else \
				f'la tendencia de {MONTHS_ES[int(part) - 1]} de {var}' if step == 'monthly' else \
				f'la tendencia del periodo de 16 días {part} de {var}'
		elif args.get('breaks') is not None and args.get('step') in AREA_STEPS:
			what += f", {AREA_STEPS[args['step']][1]}"
		return f"Superficie de cada clase de {what}{dated}{fdr_text(args, 'es')}"
	return var or 'Resultado'


def significant_text(args, lang='en'):
	"""The pixels that a trend map of the call ARGS has, if only the significant ones (its alpha or its fdr), for its
	title in LANG ('en' or 'es'), e.g. ', significant pixels only (p < 0.05)'; '' with all of them."""
	level = f"{float(args.get('alpha') or args.get('fdr') or 0):g}"
	level = level.replace('.', ',') if _es(lang) else level
	what = f'p < {level}' if args.get('alpha') else f'FDR q = {level}, Benjamini-Hochberg' if args.get('fdr') else ''
	return f", {'solo píxeles significativos' if _es(lang) else 'significant pixels only'} ({what})" if what else ''


def fdr_text(args, lang='en'):
	"""The false discovery rate of the classes of a trend of the call ARGS, for its title: ', FDR q = 0.1'; '' without it."""
	if not args.get('trend') or not args.get('fdr'):
		return ''
	level = f"{float(args['fdr']):g}"
	return f", FDR q = {level.replace('.', ',') if _es(lang) else level}"


def filtered(title, args, lang='en'):
	"""TITLE with the pixels kept by the conditions of the call ARGS (where, exclude_landcover) in a few words, e.g.
	'... (only built-up, CORINE 2018)': two results that differ only in them have different titles."""
	from .report import short_where
	text = short_where(args.get('where'), args.get('exclude_landcover'), 'es' if _es(lang) else 'en')
	return f'{title} ({text})' if text else title


def default_title(tool, args, lang='en'):
	"""A title of the result of a call, in LANG ('en', the default, or 'es'), with its conditions (filtered)."""
	return filtered(_default_title(tool, args, lang), args, lang)


def _default_title(tool, args, lang='en'):
	"""The title of default_title, without the conditions of the call."""
	if tool == 'class_map':  # the map of the classes of area_by_class
		title = _default_title('area_by_class', args, lang)
		return title.replace('Superficie de cada clase de', 'Mapa de las clases de', 1) if _es(lang) else \
			title.replace('Area of each class of', 'Map of the classes of', 1)
	if _es(lang):
		return _title_es(tool, args)
	var, season = _var(args), season_text(args.get('season'))
	period = period_text(args['start'], args['end']) if args.get('start') and args.get('end') else ''
	other = period_text(args['other_start'], args['other_end']) \
		if args.get('other_start') and args.get('other_end') else ''
	step = args.get('step') or ('annual' if tool in ('trend_table', 'download_trend', 'timelapse') else 'monthly')
	if is_profile(tool, args):  # e.g. 'Monthly profile of NDSI (Sentinel-2) and NDVI (Sentinel-2) by day of the year, ...'
		from .report import profile_title
		return profile_title(args)
	if tool == 'time_series':
		return f'{STEPS.get(step, step).capitalize()} time series of {var}, {period}{season}' + (
			', by day of the year' if args.get('doy') else '') + (', with the tide option (M2)' if args.get('tide') else '')
	if tool == 'trend_table':
		what = 'Annual trend' if step == 'annual' else f'Trend {PARTS.get(step, step)}'
		if isinstance(args.get('zones'), dict):
			from .services import zone_name
			return f"{what} of {var} by {zone_name(args['zones'])}, {period}{season}" + (', with the tide option (M2)' if args.get('tide') else '')
		return f'{what} of {var}, {period}{season}' + (', with the tide option (M2)' if args.get('tide') else '')
	if tool == 'download_trend':
		part = args.get('part')
		if step == 'annual' or not part:
			what = 'annual trend'
		else:
			what = f'trend of {MONTHS[int(part) - 1]}' if step == 'monthly' else f'trend of 16-day period {part}'
		return f'Map of the {what} of {var}, {period}{season}' + significant_text(args)
	if tool == 'compare_series':
		return f'{var} {BY_STEP.get(step, step)}: {other} compared with {period}{season}'
	if tool == 'download_comparison':
		return f'Map of the difference of {var}: {other} minus {period}{season}'
	if tool == 'burn_severity':
		sensor = args.get('sensor') or 'Sentinel-2'
		name = SENSORS.get(sensor, sensor)
		if str(sensor).lower() == 'modis':  # the RdNBR of MODIS: Terra (MOD09GA, the default) or Aqua (MYD09GA)
			name += ' Aqua' if 'MYD' in str(args.get('collection') or '').upper() else ' Terra'
		return f'Burn severity ({burn_index(args)} of {name}): before, {period}; after, {other}'
	if tool == 'download_image':
		return f'Map of {var}' if is_static(args) or not period else f'Map of {var}, {period}{season}'
	if tool == 'download_rgb':
		return f'True colour of the images of {var}, {period}{season}'
	if tool == 'timelapse':
		return f'Animation of {var}, {STEPS.get(step, step)} frames, {period}{season}'
	if tool in ('recovery_metrics', 'recovery_map'):
		what = 'Recovery' if tool == 'recovery_metrics' else 'Map of the recovery'
		return f"{what} of {var} after {args.get('event')}, {period}{season}"
	if tool == 'anomalies':
		return f'Standardized anomalies of {var}, {period}{season}'
	if tool == 'image_count':
		return f'Number of images of {var}, {period}{season}'
	if tool == 'map_figure':
		return f'Figure of the map of {var}' + (f', {period}{season}' if period and not is_static(args) else '')
	if tool == 'transect':
		return f'Profile of {var} along a line, {period}{season}' if period and not is_static(args) else \
			f'Profile of {var} along a line'
	if tool == 'region_stats' and isinstance(args.get('zones'), dict):
		from .services import zone_name
		what = f"Statistics of {var} by {zone_name(args['zones'])}"
		return what + (f', {period}{season}' if period and not is_static(args) else '')
	if tool == 'area_by_class':
		if args.get('landcover'):
			from . import landcover
			try:
				name = landcover.find(args['landcover'])['name']
			except ValueError:
				name = str(args['landcover'])
			if args.get('other_year'):
				return f"Changes of the classes of {name} from {args.get('year') or 'its last year'} to {args['other_year']}"
			return f"Area of each class of {name}" + (f" {args['year']}" if args.get('year') else '')
		what, part = var, args.get('part')
		if args.get('trend'):  # the part of the year of its trend, as download_trend (services: 'annual' by default)
			step = args.get('step') or 'annual'
			what = f'the trend of {var}' if step == 'annual' or not part else \
				f'the trend of {MONTHS[int(part) - 1]} of {var}' if step == 'monthly' else \
				f'the trend of 16-day period {part} of {var}'
		elif args.get('breaks') is not None and args.get('step') in AREA_STEPS:
			what += f", {AREA_STEPS[args['step']][0]}"
		return f'Area of each class of {what}' + (f', {period}{season}' if period and not is_static(args) else '') + fdr_text(args)
	return var or 'Result'


def unit_text(unit, per_year=False, lang='en'):
	"""The unit of the catalog ('[ºC]', '[unitless]') as shown: '°C', '' ('°C/year', 'per year' with PER_YEAR); the class
	codes of a categorical layer ('[class]'), none. In Spanish (LANG 'es') its words too: 'días', 'mm/día', '°C/año',
	'por año'."""
	u = str(unit or '').replace('/ year', '').strip().strip('[]').replace('º', '°').strip()
	u = '' if u.lower() in ('unitless', 'none', '1', 'class') else u  # '1': dimensionless in UDUNITS
	if _es(lang):
		for en, es in UNIT_WORDS_ES:
			u = re.sub(rf'\b{en}\b', es, u)
		if per_year:
			return f'{u}/año' if u else 'por año'
		return u
	if per_year:
		return f'{u}/year' if u else 'per year'
	return u


def _py(v):
	"""V as a Python literal."""
	if isinstance(v, bool) or v is None:
		return repr(v)
	if isinstance(v, dict):
		return '{' + ', '.join(f'{_py(k)}: {_py(x)}' for k, x in v.items()) + '}'
	if isinstance(v, (list, tuple)):
		return '[' + ', '.join(_py(x) for x in v) + ']'
	if isinstance(v, str):
		return json.dumps(v, ensure_ascii=False)
	return repr(v)


def services_call(tool, args):
	"""The function of monitoreo.services and its arguments of a call of TOOL with ARGS: map_layer with figure (of the
	MCP server and the assistant) is map_figure, without figure and quick; the video of the tool timelapse of the MCP
	server is the path of an MP4 of services.timelapse."""
	if tool == 'map_layer' and 'figure' in args:
		args = dict(args)
		if args.pop('figure'):
			tool = 'map_figure'
			args.pop('quick', None)
	if tool == 'timelapse' and 'video' in args:
		args = dict(args)
		if args.pop('video'):
			args.setdefault('path', 'animation.mp4')
	return tool, args


def python_call(tool, args):
	"""The call of monitoreo.services (imported as mo) that gives the same result as the tool."""
	tool, args = services_call(tool, args)
	return f"mo.{tool}({', '.join(f'{k}={_py(v)}' for k, v in args.items())})" if tool else None


def parameters_of(tool, args):
	"""The parameters of the call of TOOL with ARGS (monitoreo.parameters.make), or None for a tool that has none."""
	from . import parameters
	try:
		return parameters.make(tool, args)
	except (ValueError, TypeError):
		return None


# Files --------------------------------------------------------------------------------------------------------------

class _Files:
	"""The files of a report in FOLDER, with clean and unique names, and their list for report.json. RESERVED: the
	files of the other languages of the report ({path in the report: the file}), which stay: a file of this language
	with the path of one of them is the same file if it has the same contents, else it gets another path (that of
	its language, e.g. files/figure.es.png), so that each language keeps its own (a figure or an image with texts)."""

	def __init__(self, folder, reserved=None, lang='en'):
		self.folder, self.list, self._done = folder, [], {}
		self.reserved, self.lang = dict(reserved or {}), lang

	def name(self, src, sub, ext=None):
		stem, e = os.path.splitext(os.path.basename(src))
		stem = re.sub(r'_\d{8}-\d{6}(-[0-9a-f]{4})?$', '', stem)  # the stamp of the files of the MCP server
		stem = re.sub(r'[^A-Za-z0-9._-]+', '_', stem).strip('_') or 'file'
		ext = ext or e.lower()
		rel, k = f'{sub}/{stem}{ext}', 1
		while os.path.exists(os.path.join(self.folder, rel)):
			k += 1
			rel = f'{sub}/{stem}-{k}{ext}'
		os.makedirs(os.path.join(self.folder, sub), exist_ok=True)
		return rel

	def settle(self, rel):
		"""The path of the file REL just written in FOLDER: REL, or another one if a file of another language of the
		report has that path and other contents (then it is moved there)."""
		import filecmp
		other = self.reserved.get(rel)
		if other is None or not os.path.isfile(other) or filecmp.cmp(os.path.join(self.folder, rel), other, False):
			return rel
		stem, ext = os.path.splitext(rel)
		new, k = f'{stem}.{self.lang}{ext}', 1
		while os.path.exists(os.path.join(self.folder, new)) or new in self.reserved:
			k += 1
			new = f'{stem}.{self.lang}-{k}{ext}'
		os.replace(os.path.join(self.folder, rel), os.path.join(self.folder, new))
		return new

	def add(self, src, sub, title, kind, convert=None):
		"""Copy SRC (or write it with CONVERT(src, dst)) to SUB/ once; returns its path in the report."""
		key = (os.path.realpath(src), sub)
		if key in self._done:
			return self._done[key]
		rel = self.name(src, sub, '.tif' if convert else None)
		dst = os.path.join(self.folder, rel)
		(convert or shutil.copyfile)(src, dst)
		rel = self.settle(rel)
		self.list.append({'path': rel, 'title': title, 'type': kind, 'bytes': os.path.getsize(os.path.join(self.folder,
		                                                                                                        rel))})
		self._done[key] = rel
		return rel


def _gdal():
	try:
		from osgeo import gdal, osr
	except ImportError as e:
		raise RuntimeError('publishing maps needs GDAL: conda install -c conda-forge gdal') from e
	gdal.UseExceptions()
	return gdal, osr


def to_cog(src, dst):
	"""Write the GeoTIFF SRC as a Cloud Optimized GeoTIFF DST (gdal_translate -of COG), losslessly compressed, with
	overviews of the nearest pixel (their values are values of the map, also in the classes of a band)."""
	gdal, _ = _gdal()
	gdal.Translate(dst, src, format='COG', creationOptions=[
		'COMPRESS=DEFLATE', 'PREDICTOR=YES', 'BLOCKSIZE=256', 'OVERVIEW_RESAMPLING=NEAREST', 'NUM_THREADS=ALL_CPUS'])
	return dst


def _hex(colours):
	return ['#' + str(c).lstrip('#').lower() for c in colours]


def _stats(a, percentiles=maps.STRETCH):
	import numpy as np
	v = a[np.isfinite(a)]
	if not v.size:
		return None
	lo, hi = np.percentile(v, percentiles)  # the range of the colours of a band, as the maps of MonitorEO
	return {'min': float(v.min()), 'max': float(v.max()), 'p_low': float(lo), 'p_high': float(hi), 'mean': float(v.mean()),
	        'count': int(v.size)}


def _continuous(lo, hi, palette, symmetric=False):
	if symmetric:
		m = max(abs(lo or 0), abs(hi or 0)) or 1e-6
		lo, hi = -m, m
	if hi is None or lo is None or hi <= lo:
		lo, hi = (lo or 0) - 0.5, (lo or 0) + 0.5
	return {'type': 'continuous', 'min': float(lo), 'max': float(hi), 'palette': _hex(palette)}


def _ramped(lo, hi, entry, args=None):
	"""The legend of a layer of the variable of the catalog ENTRY from LO to HI with its ramp, on a logarithmic scale
	('log') in a wide range of a variable that has it (maps.is_log); not the spread of its values (ARGS)."""
	from . import services
	legend = _continuous(lo, hi, maps.ramp(entry))
	# the arguments of a tool name the variable, and a spec its index
	if services.spread(dict(args or {}, **({'index': entry['index'], 'sensor': entry['sensor']} if entry else {}))):
		return dict(legend, palette=_hex(maps.ramp(maps.neutral(entry))))
	colours, log = maps.ramp_between(entry, legend['min'], legend['max'])
	return dict(legend, palette=_hex(colours), **({'log': True} if log else {}))


def _severity_legend(index='dNBR', lang='en'):
	"""The legend of the classes of the burn INDEX ('dNBR' or 'RdNBR') in the viewer, in LANG."""
	classes = fire.legend(index if index in fire.CLASSES else 'dNBR')
	if _es(lang):
		classes = [dict(c, label=SEVERITY_CLASSES_ES.get(c['label'], c['label'])) for c in classes]
	return {'type': 'categories', 'classes': classes}


def _entry(variable, sensor, collection=None, ref=None):
	"""The entry of the catalog of a variable and sensor (and its COLLECTION or REF, when several collections have it,
	e.g. the NDWI of MODIS of Terra or of Aqua), or None."""
	if not variable and ref is None:
		return None
	return catalog_entry(variable, sensor, collection, ref)


def catalog_entry(variable, sensor, collection=None, ref=None):
	"""The entry of the catalog of VARIABLE and SENSOR as the services computed it: that of REF, else that of
	COLLECTION (a collection that is not one of the variable: that of the variable alone), else that of catalog.find;
	None if it is not in the catalog."""
	tries = ([(None, None, None, ref)] if ref not in (None, '') else []) + \
		([(variable, sensor, collection, None)] if variable and collection else []) + \
		([(variable, sensor, None, None)] if variable else [])
	for t in tries:
		try:
			return catalog.find(*t)
		except (KeyError, TypeError, ValueError):
			continue
	return None


def _uses(item):
	"""The variables of the catalog that a result ITEM without its call was made from (uses: [{variable, sensor}]), as
	[(variable, sensor)]."""
	out = []
	for u in _list(item.get('uses')):
		u = {'variable': u} if isinstance(u, str) else u
		e = _entry(u.get('variable'), u.get('sensor')) if isinstance(u, dict) else None
		if e is None:
			raise ValueError(f"uses of {item.get('title') or 'a result'}: {u!r} is not a variable (and sensor) of the "
			                 'catalog, as {variable: NDVI, sensor: Landsat}')
		if not u.get('sensor') and sum(v.get('index') == e['index'] for v in catalog.load()['variables']) > 1:
			raise ValueError(f"uses of {item.get('title') or 'a result'}: {e['index']} has several sensors, say which "
			                 f"one: {{variable: {e['index']}, sensor: ...}}")
		out.append((e['index'], e['sensor']))  # as the catalog names them (those of the calls are the same)
	return out


def _vname(entry, lang='en'):
	"""The name of a variable of the catalog in LANG: in English (its name in Spanish if it has none) or in Spanish."""
	if _es(lang):
		return (entry or {}).get('vname') or (entry or {}).get('vname_en')
	return (entry or {}).get('vname_en') or (entry or {}).get('vname')


def _over_es(over):
	"""What the percentiles of a stretch are of (maps.stretch_of: 'the difference over the region', or 'the values of
	each frame over the region' of maps.frame_stretch), in Spanish."""
	each = re.fullmatch(r'the values of each (\S+) over the region', str(over or ''))
	if each:
		what = {'frame': 'fotograma', 'map': 'mapa'}.get(each.group(1), each.group(1))
		return f'los valores de cada {what} sobre la región'
	m = re.fullmatch(r'the (\S+) over the region', str(over or ''))
	if m:
		return {'difference': 'la diferencia', 'z': 'la z'}.get(m.group(1), m.group(1)) + ' sobre la región'
	return 'los valores del mapa sobre la región'


def _over_en(over):
	"""What the percentiles of a stretch are of, as the viewer says it: 'the values in the map', not 'of the file'."""
	over = over or 'the values of the map over the region'
	return {'the values of the file': 'the values in the map', 'the difference in the file': 'the difference',
	        'the slope in the file': 'the slope in the map', 'the z in the file': 'the z in the map'}.get(over, over)


def stretch_text_en(stretch):
	"""How the range of the colours of a map was computed (a STRETCH of maps.stretch_of, or of the services), in the
	English of the viewer: as maps.stretch_text, with the percentiles as ordinals («stretched between the 1st and 99th
	percentiles of the values in the map»); '' for a fixed range, the frames of an animation, or without it (the text
	of the result is shown then)."""
	text = _range_en(stretch)
	return text + maps.LOG_TEXT if text and stretch.get('log') else text


def _range_en(stretch):
	"""The range of stretch_text_en, without its scale."""
	if not isinstance(stretch, dict) or stretch.get('per_frame'):
		return ''
	m, (lo, hi) = stretch.get('method'), (stretch.get('percentiles') or [None, None])
	over = _over_en(stretch.get('over'))
	symmetric = (f'symmetric around 0, up to the larger absolute value of the {_ordinal(lo)} and {_ordinal(hi)} '
	             f'percentiles of {over}' if stretch.get('symmetric') and lo is not None else '')
	if m == 'given':
		return 'range given by the user (vmin and vmax)'
	if m == 'catalog':
		return maps.CATALOG_TEXT[len('the '):]
	if m == 'mixed':
		end = 'minimum' if stretch.get('given') == 'min' else 'maximum'
		if stretch.get('catalog'):
			return f'{end} given by the user, the other end from {maps.CATALOG_TEXT}'
		if symmetric:
			return f'{end} given by the user, the other end {symmetric}'
		if lo is None:
			return ''
		if stretch.get('union'):
			which = f'highest of the {_ordinal(hi)}' if stretch.get('given') == 'min' else f'lowest of the {_ordinal(lo)}'
			return (f"{end} given by the user, the other end the {which} percentiles of the {stretch['union']}s"
			        + maps.SAME.format(stretch['union']))
		other = _ordinal(hi) if stretch.get('given') == 'min' else _ordinal(lo)
		return f'{end} given by the user, the other end the {other} percentile of {over}'
	if m == 'percentiles' and lo is not None and stretch.get('union'):
		return (f"stretched from the lowest of the {_ordinal(lo)} percentiles to the highest of the {_ordinal(hi)} "
		        f"percentiles of the {stretch['union']}s" + maps.SAME.format(stretch['union']))
	if m == 'percentiles' and lo is not None:
		return symmetric or f'stretched between the {_ordinal(lo)} and {_ordinal(hi)} percentiles of {over}'
	return ''


def stretch_text_es(stretch):
	"""How the range of the colours of a map was computed (a STRETCH of maps.stretch_of, or of the services: method
	fixed, catalog, given, mixed or percentiles), in Spanish, as maps.stretch_text; '' without it."""
	text = _range_es(stretch)
	if text and stretch.get('log_frames'):
		return text + f'; los de máximo {maps.LOG_RATIO} o más veces su mínimo{LOG_TEXT_ES}'
	return text + LOG_TEXT_ES if text and stretch.get('log') else text


LOG_TEXT_ES = ', en escala logarítmica'


FRAMES_ES = {'frame': 'fotograma', 'map': 'mapa'}  # what shares its colours in maps.union


def _range_es(stretch):
	"""The range of stretch_text_es, without its scale."""
	if not isinstance(stretch, dict):
		return ''
	m, (lo, hi) = stretch.get('method'), (stretch.get('percentiles') or [None, None])
	over = _over_es(stretch.get('over'))
	same = f', en la región: los mismos colores en todos los {FRAMES_ES[stretch["union"]]}s' if stretch.get('union') else ''
	catalog_ = ('el rango de la variable en el catálogo de MonitorEO (no se calcularon los percentiles del mapa: mapa '
	            'rápido, o Earth Engine no pudo calcularlos)')
	symmetric = (f'simétrico alrededor de 0, hasta el mayor en valor absoluto de los percentiles {_numtext(lo, "es")} y '
	             f'{_numtext(hi, "es")} de {over}' if stretch.get('symmetric') and lo is not None else '')
	if m == 'fixed':
		return 'rango fijo'
	if m == 'given':
		return 'rango dado por el usuario (vmin y vmax)'
	if m == 'catalog':
		return catalog_
	if m == 'mixed':
		end = 'mínimo' if stretch.get('given') == 'min' else 'máximo'
		if stretch.get('catalog'):
			return f'{end} dado por el usuario; el otro extremo, de {catalog_}'
		if symmetric:
			return f'{end} dado por el usuario; el otro extremo, {symmetric}'
		if lo is None:
			return f'{end} dado por el usuario; el otro extremo, el de la rampa del mapa'
		if stretch.get('union'):
			which = f'el mayor de los percentiles {_numtext(hi, "es")}' if stretch.get('given') == 'min' else \
				f'el menor de los percentiles {_numtext(lo, "es")}'
			return f'{end} dado por el usuario; el otro extremo, {which} de los {FRAMES_ES[stretch["union"]]}s{same}'
		other = f'percentil {_numtext(hi, "es")}' if stretch.get('given') == 'min' else f'percentil {_numtext(lo, "es")}'
		return f'{end} dado por el usuario; el otro extremo, el {other} de {over}'
	if m == 'percentiles' and lo is not None and stretch.get('union'):
		return (f'estirado del menor de los percentiles {_numtext(lo, "es")} al mayor de los percentiles '
		        f'{_numtext(hi, "es")} de los {FRAMES_ES[stretch["union"]]}s{same}')
	if m == 'percentiles' and lo is not None:
		return symmetric or f'estirado entre los percentiles {_numtext(lo, "es")} y {_numtext(hi, "es")} de {over}'
	return ''


TREND_MAPS = ('trend_map', 'download_trend')


def _bands(tool, args, result, arrays, palette, unit, lang='en'):
	"""Label, unit, legend and statistics of each band of a map of TOOL, in LANG."""
	es = _es(lang)
	entry = _entry(args.get('variable') or (fire_variable(args) if tool == 'burn_severity' else None),
	               args.get('sensor') or ('Sentinel-2' if tool == 'burn_severity' else None), args.get('collection'),
	               args.get('ref'))
	ramp = maps.ramp(entry)
	change = _change_ramp(entry, args)  # of a temperature, from blue to red
	diverging = palette or result.get('palette') or change
	chosen = result.get('stretch') if isinstance(result.get('stretch'), dict) else {}
	pct = tuple(chosen.get('percentiles') or maps.STRETCH)  # those the user chose for the map, or 1 and 99
	stats = {name: _stats(a, pct) for name, a in arrays.items()}
	ref, oth, months = comparison_periods(args, lang)
	months = f', {months}' if months else ''
	pair =[s for n, s in stats.items() if n in ('reference', 'other', 'nbr_before', 'nbr_after') and s]
	pair_range = (min(s['p_low'] for s in pair), max(s['p_high'] for s in pair)) if pair else (None, None)
	dated = [s for n, s in stats.items() if n in YEAR_BANDS and s]  # the bands of years, with the same colours
	years = (min(s['min'] for s in dated), max(s['max'] for s in dated)) if dated else (None, None)
	out = []
	for name, st in stats.items():
		detrend = bool(args.get('z') and args.get('detrend'))  # the line of the reference years, not their mean
		label, u = band_text(name, list(arrays), lang, detrend)
		if label is None:  # a single band map (download_image): the variable
			label = _vname(entry, lang) or _var(args) or name
		if tool == 'download_comparison' and detrend and name == 'reference':
			label = (f'Predicción de la recta de los años de referencia ({ref}{months}) para {oth}' if es else
			         f'Prediction of the line of the reference years ({ref}{months}) for {oth}')
		elif tool == 'download_comparison' and name in ('reference', 'other', 'difference'):
			label = ({'reference': f'Periodo de referencia ({ref}{months})',
			          'other': f'Periodo de comparación ({oth}{months})',
			          'difference': f'Diferencia ({oth} menos {ref}{months})'} if es else
			         {'reference': f'Reference period ({ref}{months})', 'other': f'Comparison period ({oth}{months})',
			          'difference': f'Difference ({oth} minus {ref}{months})'})[name]
		u = u.replace('{u}/year', unit_text(unit, per_year=True, lang=lang)).replace(
			'{u}/año', unit_text(unit, per_year=True, lang=lang)).replace('{u}', unit_text(unit, lang=lang))
		lo, hi = (st['p_low'], st['p_high']) if st else (None, None)
		main = name in MAIN_BANDS or len(arrays) == 1
		if name == 'severity':
			legend = _severity_legend(fire.index_of(list(arrays)), lang)
		elif name == 'value' and categorical.is_categorical(entry):  # class codes: the colour of each class in the map
			import numpy as np
			a = arrays[name]
			values = sorted({int(v) for v in np.unique(np.round(a[np.isfinite(a)]))})
			legend = {'type': 'categories', 'classes': categorical.legend(entry, values, lang)}
		elif name in CATEGORY_BANDS:
			ends = {-1: '#' + change[1], 1: '#' + change[-2]}  # those of the ramp of the changes of the variable
			legend = {'type': 'categories', 'classes': [{'value': v, 'label': es_label if es else en, 'color': ends[v]}
			                                            for v, en, es_label in CATEGORY_BANDS[name]]}
		elif name == 'p_value':
			legend = _continuous(0.0, 0.1, trends.P_VALUE)
		elif name == 'n':
			legend = _continuous(st['min'] if st else 0, st['max'] if st else 10, trends.YEARS)
		elif name in YEAR_BANDS and st:  # all the years, not their percentiles: from the oldest (light) to the newest (dark)
			first, last = (int(round(y)) for y in years)
			opens = name == 'year' and breaks.open_start(result.get('summary'))  # «≤ 1986»: their start was not seen
			legend = _continuous(first, last, trends.YEARS) if first < last else {
				'type': 'categories', 'classes': [{'value': first, 'label': f"{'≤ ' if opens else ''}{first}",
				                                   'color': '#' + trends.YEARS[-1]}]}
			if opens and first < last:
				legend['open_start'] = True
		elif name in DIVERGING_BANDS:
			# the range of the result as it is (the service made it symmetric, unless the user gave its ends), or that
			# of the band, symmetric around 0
			ranged = main and result.get('min') is not None and result.get('max') is not None
			if ranged:
				lo, hi = result['min'], result['max']
			legend = _continuous(-1.0, 1.0, diverging) if name == 'tau' else \
				_continuous(lo, hi, list(reversed(change)) if name in REVERSED_BANDS and not palette else diverging,
				            not ranged)
		elif name in ('reference', 'other', 'nbr_before', 'nbr_after'):
			legend = _ramped(*pair_range, entry, args)
		elif main and result.get('min') is not None and result.get('max') is not None:
			drawn = palette or result.get('palette')
			legend = _continuous(result['min'], result['max'], drawn) if drawn else _ramped(
				result['min'], result['max'], entry, args)
			if result.get('palette') and not palette and chosen.get('log'):  # its palette is that of maps.log_colours
				legend['log'] = True
		else:
			legend = _continuous(lo, hi, palette) if main and palette else _ramped(lo, hi, entry, args)
		if st is None and legend.get('type') == 'continuous':  # no values: no colours, and why
			only = tool in TREND_MAPS + ('compare_map', 'download_comparison') and (args.get('alpha') or args.get('fdr'))
			legend = {'type': 'categories', 'classes': [{'value': 0, 'color': NOT_SIGNIFICANT, 'label': (
				'Ningún píxel significativo: la capa está vacía' if es else 'No significant pixel: the layer is empty') if only
				else 'Ningún píxel con valor: la capa está vacía' if es else 'No pixel with a value: the layer is empty'}]}
		if legend.get('type') == 'continuous' and name not in ('tau', 'p_value', 'n'):  # how its range was computed
			lo_p, hi_p = _numtext(pct[0], lang), _numtext(pct[1], lang)
			if name in YEAR_BANDS:
				how = 'del primer al último año con un cambio' if es else 'from the first to the last year with a change'
				if legend.get('open_start'):
					how += '; ≤: ese año o antes, no se vio el inicio del cambio' if es else \
						'; ≤: that year or before, the start of the change was not seen'
			elif main and result.get('min') is not None and result.get('max') is not None:  # that of the result
				said = dict(chosen, log=bool(legend.get('log')))  # the scale is that of the colours drawn
				how = stretch_text_es(said) if es else stretch_text_en(said) or chosen.get('text')
			elif es:
				pct_text = f'los percentiles {lo_p} y {hi_p} de los valores de la banda'
				how = (f'estirado entre el percentil {lo_p} más bajo y el percentil {hi_p} más alto de los dos periodos'
				       if name in ('reference', 'other', 'nbr_before', 'nbr_after') else
				       f'simétrico alrededor de 0, hasta el mayor en valor absoluto de {pct_text}'
				       if name in DIVERGING_BANDS else f'estirado entre {pct_text}') + (
				       LOG_TEXT_ES if legend.get('log') else '')
			else:
				lo_o, hi_o = _ordinal(pct[0]), _ordinal(pct[1])
				how = (f"stretched from the lower of the two periods' {lo_o} percentiles to the higher of their {hi_o} "
				       'percentiles' if name in ('reference', 'other', 'nbr_before', 'nbr_after') else
				       f'symmetric around 0, up to the larger absolute value of the {lo_o} and {hi_o} percentiles of '
				       'this layer' if name in DIVERGING_BANDS else
				       f'stretched between the {lo_o} and {hi_o} percentiles of this layer')
				how += maps.LOG_TEXT if legend.get('log') else ''
			if how:
				legend['how'] = how
		out.append({'name': name, 'label': label, 'unit': u, 'legend': legend, 'stats': st})
	return out


def _read_map(path):
	"""(dataset, {band name: array with NaN as NoData}) of a GeoTIFF."""
	import numpy as np
	gdal, _ = _gdal()
	ds = gdal.Open(path)
	arrays = {}
	for i in range(ds.RasterCount):
		b = ds.GetRasterBand(i + 1)
		a = b.ReadAsArray().astype('float64')
		nd = b.GetNoDataValue()
		if nd is not None:
			a[a == nd] = np.nan
		name = b.GetDescription() or ('value' if ds.RasterCount == 1 else f'band{i + 1}')
		arrays[name] = a
	return ds, arrays


def _georef(ds):
	"""CRS (EPSG:code), its PROJ.4 definition, extent, bounds in longitude and latitude, size and resolution."""
	_, osr = _gdal()
	srs = osr.SpatialReference(wkt=ds.GetProjection())
	srs.AutoIdentifyEPSG()
	code = srs.GetAuthorityCode(None)
	gt = ds.GetGeoTransform()
	w, h = ds.RasterXSize, ds.RasterYSize
	xs, ys = [gt[0], gt[0] + gt[1] * w], [gt[3], gt[3] + gt[5] * h]
	extent = [min(xs), min(ys), max(xs), max(ys)]
	wgs = osr.SpatialReference()
	wgs.ImportFromEPSG(4326)
	wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
	srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
	tr = osr.CoordinateTransformation(srs, wgs)
	pts = [tr.TransformPoint(extent[0] + (extent[2] - extent[0]) * i / 4, extent[1] + (extent[3] - extent[1]) * j / 4)
	       for i in range(5) for j in range(5)]
	bounds = [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]
	return {'crs': f'EPSG:{code}' if code else 'EPSG:unknown', 'proj4': srs.ExportToProj4().strip(),
	        'extent': [round(v, 6) for v in extent], 'bounds': [round(v, 6) for v in bounds], 'size': [w, h],
	        'resolution': abs(gt[1])}


def _break_labels_es(breaks, unit=''):
	"""The names of the classes of BREAKS in Spanish (classes.break_classes): 'menos de 0,05', '0,05 a 0,1', '0,1 o
	más', with UNIT."""
	u = f' {unit}' if unit else ''
	n = lambda v: _numtext(v, 'es')  # noqa: E731
	return ([f'menos de {n(breaks[0])}{u}'] + [f'{n(a)} a {n(b)}{u}' for a, b in zip(breaks, breaks[1:])]
	        + [f'{n(breaks[-1])}{u} o más'])


def breaks_legend(breaks, labels=None, colours=None, entry=None, unit='', lang='en'):
	"""The legend of a map drawn in the classes of its values, as area_by_class with BREAKS: {'type': 'breaks',
	'breaks', 'classes': [{label, color}]}, the classes of classes.break_classes (below the first break, ..., the last
	one or more), named by LABELS (class_labels) and with COLOURS (palette: one per class) if given, else with those of
	area_by_class (classes.break_colours of the variable of the catalog ENTRY)."""
	from . import classes
	b = classes.check_breaks(breaks)
	cl = classes.break_classes(b, unit_text(unit))
	auto = _break_labels_es(b, unit_text(unit, lang='es')) if _es(lang) else [c[1] for c in cl]
	names = [str(x).strip() for x in _list(labels)] if labels is not None else auto
	if len(names) != len(cl) or not all(names):
		raise ValueError(f"class_labels of a map in classes: {len(cl)} names, one per class, in order: "
		                 + ', '.join(auto))
	cols = [str(c).lstrip('#').lower() for c in _list(colours)] if colours is not None else []
	if len(cols) != len(cl) or not all(re.fullmatch(r'[0-9a-f]{6}', c) for c in cols):
		cols = classes.break_colours(b, entry)
	return {'type': 'breaks', 'breaks': b, 'classes': [{'label': n, 'color': f'#{c}'} for n, c in zip(names, cols)]}


def _colours(values, legend):
	"""RGBA (uint8, H x W x 4) of the array VALUES (NaN: transparent) with a LEGEND of the viewer."""
	import numpy as np
	rgba = np.zeros(values.shape + (4,), dtype='uint8')
	ok = np.isfinite(values)
	if legend['type'] == 'breaks':  # the class of each value: how many breaks it reaches
		cls = np.searchsorted(np.asarray(legend['breaks'], dtype='float64'), np.where(ok, values, -np.inf), side='right')
		for i, c in enumerate(legend['classes']):
			rgba[ok & (cls == i)] = [int(c['color'][k:k + 2], 16) for k in (1, 3, 5)] + [255]
		return rgba
	if legend['type'] == 'categories':
		for c in legend['classes']:
			sel = ok & (np.round(values) == c['value'])
			rgba[sel] = [int(c['color'][i:i + 2], 16) for i in (1, 3, 5)] + [255]
		return rgba
	pal = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in legend['palette']], dtype='float64')
	t = np.clip((np.where(ok, values, legend['min']) - legend['min']) / (legend['max'] - legend['min']), 0, 1)
	x = t * (len(pal) - 1)
	i = np.minimum(np.floor(x).astype(int), len(pal) - 2) if len(pal) > 1 else np.zeros(x.shape, int)
	f = (x - i)[..., None] if len(pal) > 1 else 0
	col = pal[i] * (1 - f) + pal[np.minimum(i + 1, len(pal) - 1)] * f
	rgba[..., :3] = np.round(col).astype('uint8')
	rgba[..., 3] = np.where(ok, 255, 0)
	return rgba


NOT_SIGNIFICANT = '#dcdbd6'  # pixels without a significant trend


def _orthophoto(wkt, extent, width, height, timeout=30):
	"""The PNOA orthophoto of the Instituto Geográfico Nacional of Spain (its WMS) on EXTENT (x0, y0, x1, y1) of the CRS
	WKT drawn at WIDTH x HEIGHT pixels: an array of height x width x 3 (uint8), or None if it cannot be had (no network,
	the service down; outside Spain it is white)."""
	import urllib.parse
	import urllib.request
	import numpy as np
	gdal, osr = _gdal()
	x0, y0, x1, y1 = extent
	src = osr.SpatialReference(wkt=wkt)
	web = osr.SpatialReference()
	web.ImportFromEPSG(3857)
	for srs in (src, web):
		srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
	tr = osr.CoordinateTransformation(src, web)
	pts = [tr.TransformPoint(x0 + (x1 - x0) * i / 4, y0 + (y1 - y0) * j / 4)[:2] for i in range(5) for j in range(5)]
	w, s = min(p[0] for p in pts), min(p[1] for p in pts)
	e, n = max(p[0] for p in pts), max(p[1] for p in pts)
	big_w = min(2 * width, 2048)
	big_h = max(1, min(2048, round(big_w * (n - s) / (e - w))))
	query = urllib.parse.urlencode({'SERVICE': 'WMS', 'VERSION': '1.3.0', 'REQUEST': 'GetMap', 'LAYERS': PNOA_LAYER,
	                                'STYLES': '', 'CRS': 'EPSG:3857', 'BBOX': f'{w},{s},{e},{n}', 'WIDTH': big_w,
	                                'HEIGHT': big_h, 'FORMAT': 'image/jpeg'})
	try:
		with urllib.request.urlopen(f'{PNOA_WMS}?{query}', timeout=timeout) as r:  # nosec B310: the WMS of the IGN  # noqa: S310
			if not r.headers.get('Content-Type', '').startswith('image/'):
				return None
			data = r.read()
	except (OSError, ValueError):
		return None
	name = f'/vsimem/pnoa_{id(data)}.jpg'
	gdal.FileFromMemBuffer(name, data)
	try:
		img = gdal.Open(name)
		if img is None or img.RasterCount < 3:
			return None
		mem = gdal.GetDriverByName('MEM').CreateCopy('', img)
		mem.SetGeoTransform([w, (e - w) / big_w, 0, n, 0, -(n - s) / big_h])
		mem.SetProjection(web.ExportToWkt())
		out = gdal.Warp('', mem, format='MEM', dstSRS=wkt, outputBounds=(x0, y0, x1, y1), width=width,
		                height=height, resampleAlg='bilinear')
		return np.dstack([out.GetRasterBand(i).ReadAsArray() for i in (1, 2, 3)]).astype('uint8')
	except RuntimeError:
		return None
	finally:
		gdal.Unlink(name)


def _window(ds, view):
	"""(column, row, columns, rows) of the pixels of the dataset DS inside VIEW ([west, south, east, north] in degrees),
	or of all of them without a VIEW or if none is inside."""
	whole = (0, 0, ds.RasterXSize, ds.RasterYSize)
	if not view:
		return whole
	_, osr = _gdal()
	geo = osr.SpatialReference()
	geo.ImportFromEPSG(4326)
	dst = osr.SpatialReference(wkt=ds.GetProjection())
	for srs in (geo, dst):
		srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
	tr = osr.CoordinateTransformation(geo, dst)
	w, s, e, n = view
	pts = [tr.TransformPoint(w + (e - w) * i / 4, s + (n - s) * j / 4)[:2] for i in range(5) for j in range(5)]
	gt = ds.GetGeoTransform()
	cols = [(x - gt[0]) / gt[1] for x, _ in pts]
	rows = [(y - gt[3]) / gt[5] for _, y in pts]
	c0, c1 = max(0, int(min(cols))), min(ds.RasterXSize, int(math.ceil(max(cols))))
	r0, r1 = max(0, int(min(rows))), min(ds.RasterYSize, int(math.ceil(max(rows))))
	return (c0, r0, c1 - c0, r1 - r0) if c1 > c0 and r1 > r0 else whole


def _thumbnail_of_map(cog, entry, dst, width=THUMBNAIL_WIDTH):
	"""The image of the catalogue of a map: its main band with the colours of its legend (grey where its trend is not
	significant), of its initial view if it has one (view), over the PNOA orthophoto if it is its base map (basemap
	pnoa; without network, as without it). Returns whether it has the orthophoto."""
	import numpy as np
	gdal, _ = _gdal()
	ds = gdal.Open(cog)
	c0, r0, nc, nr = _window(ds, entry.get('view'))
	h = max(1, round(nr * width / nc))
	names = [b['name'] for b in entry['bands']]

	def read(name):
		b = ds.GetRasterBand(names.index(name) + 1)
		a = b.ReadAsArray(c0, r0, nc, nr, buf_xsize=width, buf_ysize=h,
		                  resample_alg=gdal.GRIORA_NearestNeighbour).astype('float64')
		if b.GetNoDataValue() is not None:
			a[a == b.GetNoDataValue()] = np.nan
		return a

	band = next(b for b in entry['bands'] if b['name'] == entry['band'])
	values = read(band['name'])
	rgba = _colours(values, band['legend'])
	if band['name'] in CHANGE_BANDS and 'n_segments' in names:  # a model without a change: grey, as in the viewer
		rgba[np.isnan(values) & np.isfinite(read('n_segments'))] = [int(NOT_SIGNIFICANT[i:i + 2], 16) for i in (1, 3, 5)] + [255]
	sig = entry.get('significance')
	if sig:
		p = read(sig['band'])
		grey = [int(NOT_SIGNIFICANT[i:i + 2], 16) for i in (1, 3, 5)] + [255]
		rgba[np.isfinite(values) & ~(p < sig['alpha'])] = grey
	gt = ds.GetGeoTransform()
	extent = (gt[0] + c0 * gt[1], gt[3] + (r0 + nr) * gt[5], gt[0] + (c0 + nc) * gt[1], gt[3] + r0 * gt[5])
	ortho = _orthophoto(ds.GetProjection(), extent, width, h) if entry.get('basemap') == 'pnoa' else None
	if ortho is not None:  # the map over the orthophoto, with the opacity of the map of the viewer (MAP_OPACITY)
		a = rgba[..., 3:4].astype('float64') / 255 * MAP_OPACITY
		rgb = ortho * (1 - a) + rgba[..., :3] * a
		rgba = np.dstack([np.clip(np.round(rgb), 0, 255), np.full(rgb.shape[:2], 255)]).astype('uint8')
	_write_png(rgba, dst)
	return ortho is not None


def _write_png(rgba, dst):
	gdal, _ = _gdal()
	h, w = rgba.shape[:2]
	mem = gdal.GetDriverByName('MEM').Create('', w, h, 4, gdal.GDT_Byte)
	for i in range(4):
		mem.GetRasterBand(i + 1).WriteArray(rgba[..., i])
	gdal.GetDriverByName('PNG').CreateCopy(dst, mem)


def _thumbnail_of_image(src, dst, width=THUMBNAIL_WIDTH):
	gdal, _ = _gdal()
	gdal.Translate(dst, src, format='PNG', width=width, height=0, resampleAlg='average')
	for aux in glob.glob(dst + '.aux.xml'):
		os.remove(aux)


# Results ------------------------------------------------------------------------------------------------------------

def _read_csv(path):
	with open(path, newline='', encoding='utf-8') as f:
		return list(csv.DictReader(f))


def _num(x):
	try:
		return float(x)
	except (TypeError, ValueError):
		return None


def _columns(path):
	"""The columns of the header of a CSV file."""
	with open(path, newline='', encoding='utf-8') as f:
		return set(next(csv.reader(f), []))


def _differences_note(res, alpha, lang):
	"""What the trends of the differences between the zones of a result of trend_table with zones, or between its few regions,
	let say at ALPHA in LANG, from the result or from its CSV of them (<csv>_differences.csv, beside its own); None without them."""
	if isinstance(res.get('zone_differences'), list):
		return trends.zones_note(res['zone_differences'], alpha, lang)
	if res.get('region_differences'):
		return trends.regions_note(res, alpha, lang)
	base, ext = os.path.splitext(res.get('csv') or '')
	path = res.get('differences_csv') or f'{base}_differences{ext}'
	if not base or not os.path.isfile(path):
		return None
	regions = 'other_region' in _columns(path)
	if not regions and 'other_zone' not in _columns(path):
		return None
	with open(path, newline='', encoding='utf-8') as f:
		rows = [dict(r, significant=r.get('significant') == 'True', **{k: _num(r.get(k)) for k in ('p_adjusted', 'p_ar1_adjusted')})
		        for r in csv.DictReader(f)]
	return trends.differences_note(rows, alpha, lang, 'regions' if regions else 'zones')


def _chart_type(tool, path):
	cols = _columns(path)
	if set(timeseries.PROFILE_COLUMNS) <= cols:  # a seasonal profile by day of the year, also without its call
		return 'doy_profile'
	if tool in CHARTS:
		return CHARTS[tool]
	return ('zones' if 'zone_label' in cols and 'slope' not in cols else 'series' if {'date', 'value'} <= cols else 'trends' if 'slope' in cols else
	        'comparison' if 'difference' in cols else 'burn_severity' if {'class', 'ha'} <= cols else 'table')


def _area_labels_es(args, path, classes_):
	"""The names in Spanish of the CLASSES_ ([{class, label, colour}]) of the CSV of area_by_class PATH: those of the
	classes of a categorical layer, of the trend, of the breaks of the values and of the broad land covers; the classes
	of a land cover map, with their name in its legend."""
	from . import landcover
	entry = _entry(args.get('variable'), args.get('sensor'), args.get('collection'), args.get('ref'))
	rows = {}
	for r in _read_csv(path):
		rows.setdefault(str(r.get('class')), r)
	breaks = None
	if args.get('breaks') is not None:
		try:
			from .classes import check_breaks
			breaks = check_breaks(args['breaks'])
		except (ValueError, TypeError):
			breaks = None
	auto = _break_labels_es(breaks, unit_text(args.get('unit') or (entry or {}).get('unit'), lang='es')) \
		if breaks else None
	broad = {c['key']: c for c in landcover.classes()}
	out = []
	for c in classes_:
		code, label = c.get('class'), c.get('label')
		if code in broad:  # the broad land covers of the changes between two years (transitions)
			out.append(dict(c, label=landcover.label(code, 'es')))
			continue
		try:
			code = int(float(code))
		except (TypeError, ValueError):
			out.append(dict(c))
			continue
		row = rows.get(str(c.get('class'))) or rows.get(str(code)) or rows.get(f'{code}.0') or {}
		if args.get('landcover'):
			key = row.get('landcover')
			label = landcover.label(key, 'es') if key in broad and label in (key, broad[key].get('en')) else label
		elif auto and 0 <= code < len(auto):
			label = auto[code]
		elif args.get('trend') and code in TREND_CLASSES_ES:
			label = TREND_CLASSES_ES[code]
		elif categorical.is_categorical(entry):
			label = categorical.label(entry, code, 'es')
		out.append(dict(c, label=label))
	return out


# the columns of the CSV of the changes of a land cover (classes.COLUMNS['transitions']) that the viewer draws
TRANSITION_COLUMNS = {'region', 'from_landcover', 'to_landcover', 'ha'}


def transition_classes(lang='en'):
	"""The broad land covers of the changes of a land cover map ([{class, label, colour}], in the order of the menus),
	with their names in LANG and their colours (those of services.area_by_class), for the chart of the viewer."""
	from . import classes, landcover
	return [{'class': c['key'], 'label': landcover.label(c['key'], lang),
	         'colour': classes.LANDCOVER_COLOURS.get(c['key'])} for c in landcover.classes()]


def _change_ramp(entry, args):
	"""The colours of a change of the variable of the call ARGS (ENTRY: that of the catalog, or None), as services.diverging:
	from blue to red for a temperature, from purple to orange for the aerosols, the albedo and the clouds, from blue to
	brown for the chlorophyll of the water."""
	if not entry and coverage.drift_of(args.get('collection'), args.get('band')):
		return trends.DIVERGING_TEMPERATURE
	if not entry and sensors.is_neutral(assets.normalize(args.get('collection')), variables.bands_of(args)):
		return trends.DIVERGING_NEUTRAL
	return trends.diverging((entry or {}).get('index'), args.get('unit'))


def _area_classes(args, path):
	"""The classes of the CSV of area_by_class PATH ([{class, label, colour}], in their order) with the colours of
	services.area_by_class, for a result without them (the answer of the MCP server and its log): those of the broad
	land covers, of the trend, of the colour ramp of the variable (ARGS) for its breaks, or of the classes of a
	categorical layer."""
	from . import classes, services
	first = {}
	for r in _read_csv(path):  # each feature has every class, in their order
		first.setdefault(r['label'], r)
	entry = _entry(args.get('variable'), args.get('sensor'), args.get('collection'), args.get('ref'))
	trend = {c: colour for c, _, colour in classes.trend_classes(_change_ramp(entry, args))}
	cuts = [float(r['value_from']) for r in first.values() if r.get('value_from') not in (None, '')]
	try:  # the ramp of a spread (std, cv) has another range
		spec = services.make_spec(**{k: args[k] for k in ('variable', 'sensor', 'start', 'end', 'metric', 'collection', 'ref',
		                                                  'temporal', 'interannual') if args.get(k)}) if entry else None
		ramp = services.ramp_entry(spec) if spec else entry
	except (ValueError, KeyError, TypeError):
		ramp = entry
	ramp = classes.break_colours(cuts, ramp) if cuts else []  # the data outside the catalog: the default one
	out = []
	for i, r in enumerate(first.values()):
		code = int(float(r['class']))
		colour = categorical.colour(entry, code) if categorical.is_categorical(entry) and not args.get('breaks') else \
			classes.LANDCOVER_COLOURS.get(r['landcover'], '9e9e9e') if 'landcover' in r else \
			ramp[i] if 'value_from' in r and i < len(ramp) else trend.get(code)
		out.append({'class': code, 'label': r['label'], 'colour': colour})
	return out


def _step_of(path):
	"""The step of a table without its call (a CSV with dates): 'annual' if all its dates are the 1st of January,
	'monthly' if all are the 1st of a month, else None."""
	dates = [str(r.get('date') or '')[:10] for r in _read_csv(path)]
	if not dates or not all(re.fullmatch(r'\d{4}-\d{2}-\d{2}', d) for d in dates):
		return None
	return 'annual' if all(d[5:] == '01-01' for d in dates) else 'monthly' if all(d[8:] == '01' for d in dates) else None


def _axis_range(lim):
	"""The range of a y axis as report.json has it: [min, max] of YLIM (two numbers, or a text 'min, max': see
	services.check_ylim), or None (from the data; also if YLIM is not a range)."""
	from .services import check_ylim
	try:
		lim = check_ylim(lim)
	except ValueError:
		return None
	return [float(lim[0]), float(lim[1])] if lim else None


def _profile_axes(args, res, path, unit, lang='en'):
	"""What the viewer draws the seasonal profile by day of the year with (the chart doy_profile, see is_profile): the
	variables of its CSV (variables, as its column variable names them) in the order of the axes, the first one on the
	left and the other one on the right; their names as the titles write them (labels, e.g. 'NDSI (Sentinel-2)'); the
	titles of the y axes with the unit of each one (ylabel, other_ylabel); their ranges (ylim, other_ylim: [min, max],
	or None: from the values of each variable, see services.time_series) and the metric between
	the years (interannual). From the result RES, else (an answer of the MCP server, or a CSV without its call) from the
	call ARGS and the CSV PATH; UNIT: that of the result (of the first variable)."""
	from .report import _profile_ylims  # report imports this module
	rows = _read_csv(path)
	names = [str(n) for n in res.get('variables') or []] or \
		list(dict.fromkeys(r['variable'] for r in rows if r.get('variable')))
	labels = [_var(args)] + ([_var(_other_args(args))] if args.get('other_variable') else [])
	names = names[:2] or labels
	if len(labels) != len(names) or not all(labels):  # a CSV without its call: the names of its variables
		labels = list(names)
	given = res.get('units') or {}
	written = {r.get('variable'): r.get('unit') for r in rows}  # in UDUNITS ('1', 'degC')
	shown = {v: k for k, v in catalog.UDUNITS.items()}
	between = str(res.get('interannual') or args.get('interannual') or (rows[0].get('interannual') if rows else None)
	              or 'median').lower()

	def unit_of(k):
		if names[k] in given:
			return unit_text(given[names[k]], lang=lang)
		if k == 0 and unit:
			return unit_text(unit, lang=lang)
		e = _entry(args.get('other_variable'), args.get('other_sensor') or args.get('sensor'),
		           args.get('other_collection')) if k else None
		if e:
			return unit_text(catalog.unit_of(e.get('unit'), args.get('metric') or 'mean', between,
			                                  args.get('stat') or 'mean'), lang=lang)
		u = str(written.get(names[k]) or '').strip()
		return unit_text(shown.get(u) or catalog.custom_unit(u), lang=lang)

	titles = []
	for k, label in enumerate(labels):
		u = unit_of(k)
		titles.append(f'{label} [{u}]' if u else label)
	ylim, other_ylim = (_axis_range(lim) for lim in _profile_ylims(args, res))
	return {'variables': names, 'labels': labels, 'ylabel': titles[0], 'other_ylabel': titles[1] if len(titles) > 1
	        else None, 'ylim': ylim, 'other_ylim': other_ylim if len(names) > 1 else None, 'interannual': between}


# the titles of the files of a result in the list of downloads of a report, by their kind
FILE_TITLES = {'en': {'figure': 'Figure ({kind}): {title}', 'gif': 'Animation (GIF): {title}',
                      'mp4': 'Animation (MP4 video): {title}', 'map': 'Map (GeoTIFF): {title}',
                      'csv': 'Table (CSV): {title}', 'png': 'Chart (PNG): {title}'},
               'es': {'figure': 'Figura ({kind}): {title}', 'gif': 'Animación (GIF): {title}',
                      'mp4': 'Animación (vídeo MP4): {title}', 'map': 'Mapa (GeoTIFF): {title}',
                      'csv': 'Tabla (CSV): {title}', 'png': 'Gráfico (PNG): {title}'}}


def _ylabel_text(text, args, lang='en'):
	"""The title of a y axis written by the services (services._ylabel: the axis of the catalog and the unit, e.g.
	'Snow Cover Frequency (SCF) [%]', or 'Coefficient of variation [%]') in LANG: in Spanish, with the name of the
	variable in Spanish and the words of the unit."""
	if text and str(text).strip() == '[unitless]':  # an index without unit: its name on the axis, not «[unitless]»
		return args.get('variable') or text
	if not _es(lang) or not text:
		return text
	text = str(text)
	entry = _entry(args.get('variable'), args.get('sensor'), args.get('collection'), args.get('ref')) or {}
	if entry.get('axis') and text.startswith(entry['axis']):
		text = (_vname(entry, 'es') or entry['axis']) + text[len(entry['axis']):]
	text = re.sub(r'^Coefficient of variation\b', 'Coeficiente de variación', text)
	m = re.fullmatch(r'(.*?)\s*\[([^\]]*)\]', text)
	if m:  # the words of its unit, in brackets
		u = unit_text(m.group(2), lang='es') or m.group(2)
		text = f'{m.group(1)} [{u}]'.strip()
	return text


class EnglishTextWarning(UserWarning):
	"""An image drawn by a tool (an animation, a figure of a map, the Sankey diagram of the changes of a land cover),
	with its texts in English, in a report in another language."""


def _frame_text(label, lang='en'):
	"""The date of a frame of an animation (animation.label: 2021, May 2021, 2021-05-01 to 2021-05-16) in LANG."""
	if not _es(lang) or not label:
		return label
	label = str(label)
	for en, es in zip(MONTHS, MONTHS_ES):
		label = re.sub(rf'\b{en} (\d{{4}})\b', rf'{es} de \1', label)  # May 2021: mayo de 2021
		label = re.sub(rf'\b{en}\b', es, label)
	return label.replace(' to ', ' a ')


def _results(item, files, n, lang='en'):
	"""The results of report.json of a call (ITEM): a map with its GeoTIFF, a chart with its CSV, or both; their texts
	in LANG."""
	tool, args, res = item.get('tool'), item['args'], item['result']
	if tool == 'download_rgb':  # the viewer colours one band of a GeoTIFF with a ramp, not three as colours
		raise ValueError(TRUE_COLOUR)
	es = _es(lang)
	ft = FILE_TITLES[lang]
	transitions = res.get('mode') == 'transitions'
	# the changes of a land cover with their broad land covers (TRANSITION_COLUMNS in its CSV): the viewer draws them in
	# the language of the report, by region, instead of the Sankey diagram of Python (of the first region, in English);
	# a CSV without them, a table of other origin, keeps the diagram
	drawn_here = transitions and bool(res.get('csv')) and TRANSITION_COLUMNS <= _columns(res['csv'])
	if res.get('chart') and not item.get('png_given') and (drawn_here or lang != 'en' and not transitions):
		# the PNG of the chart that the tool drew has its texts in English: not in a report in another language (the
		# viewer draws the chart from its CSV, in the language of the report), unless the spec gives one (png)
		res = dict(res, chart=None)
	call = {'tool': tool, 'args': args, 'python': python_call(tool, args)} if tool else None
	if call:  # its parameters, which the viewer gives as a file to repeat it (apply_parameters, every tool)
		call['parameters'] = parameters_of(tool, args)
	if lang != 'en' and not item.get('png_given'):
		# the images that the tools draw with their texts in English, which the viewer shows as they are
		drawn = ('the Sankey diagram of its changes' if transitions and res.get('chart') and not drawn_here else
		         'its animation (GIF, MP4)' if res.get('gif') or str(res.get('file') or '').lower().endswith(ANIMATIONS)
		         else 'its figure' if tool == 'map_figure' else None)
		if drawn:
			warnings.warn(EnglishTextWarning(
				f"{item.get('title') or default_title(tool, args, lang)}: {drawn}, drawn by {tool}, has its texts in "
				f'English in a report in {lang}'), stacklevel=2)
	title = item.get('title') or default_title(tool, args, lang)
	unit = res.get('unit') or ''
	if unit.endswith('/ year'):
		unit = unit[:-len('/ year')].strip()
	out = []
	# a figure of a map (map_figure, or the file of a figure without its call): its PNG shown, a PDF or SVG to download
	if str(res.get('file') or '').lower().endswith(figures.FORMATS):
		kind = os.path.splitext(res['file'])[1].lstrip('.').upper()
		path = files.add(res['file'], 'files', ft['figure'].format(kind=kind, title=title), kind)
		return [{'id': f'r{n + 1}', 'kind': 'figure', 'title': title, 'caption': item.get('caption'), 'tool': tool,
		         'image': path if kind == 'PNG' else None, 'file': path, 'call': call, **_provenance(res, lang)}]
	gif = res.get('gif') or (res.get('file') if str(res.get('file') or '').lower().endswith('.gif') else None)
	if gif:  # an animation (services.timelapse): its GIF, and its MP4 to download
		entry = {'id': f'r{n + len(out) + 1}', 'kind': 'animation', 'title': title, 'caption': item.get('caption'),
		         'tool': tool, 'gif': files.add(gif, 'files', ft['gif'].format(title=title), 'GIF'),
		         'frames': [_frame_text(f.get('label'), lang) for f in res.get('frames') or [] if isinstance(f, dict)],
		         'unit': unit_text(unit, lang=lang), 'call': call}
		if str(res.get('file') or '').lower().endswith('.mp4'):
			entry['mp4'] = files.add(res['file'], 'files', ft['mp4'].format(title=title), 'MP4')
		out.append(entry)
	if res.get('file') and str(res['file']).lower().endswith(('.tif', '.tiff')):
		cog = files.add(res['file'], 'maps', ft['map'].format(title=title), 'GeoTIFF', convert=to_cog)
		ds, arrays = _read_map(os.path.join(files.folder, cog))
		if {'red', 'green', 'blue'} <= set(arrays):  # a true colour made by Python, R or the command line
			raise ValueError(TRUE_COLOUR)
		unit = res.get('variable_unit', unit)  # of a comparison in z, whose unit is that of the band z
		bands = _bands(tool, args, res, arrays, item.get('palette'), unit, lang)
		if item.get('breaks') is not None:  # in classes of its values (not its difference), e.g. dry, intermediate, wet
			legend = breaks_legend(item['breaks'], item.get('class_labels'), item.get('palette'),
			                       _entry(args.get('variable'), args.get('sensor'), args.get('collection'), args.get('ref')), unit, lang)
			for b in bands:
				if b['name'] != 'difference' and b['legend'].get('type') == 'continuous':
					b['legend'] = dict(legend)
		names = [b['name'] for b in bands]
		main = item.get('band') or next((b for b in MAIN_BANDS if b in names), names[0])
		sig = None
		if 'p_value' in names and item.get('significance', True) is not False:
			sig = {'band': 'p_value', 'alpha': float(item.get('significance') or args.get('alpha') or 0.05)}
		entry = dict({'id': f'r{n + len(out) + 1}', 'kind': 'map', 'title': title, 'caption': item.get('caption'),
		              'tool': tool, 'cog': cog, 'nodata': NODATA, 'bands': bands, 'band': main,
		              'significance': sig, 'images': res.get('images'), 'call': call}, **_georef(ds))
		out.append(entry)
	if res.get('csv'):
		path = files.add(res['csv'], 'data', ft['csv'].format(title=title), 'CSV')
		chart = item.get('chart') or ('transitions' if res.get('mode') == 'transitions' else
		                              'doy_profile' if is_profile(tool, args) else
		                              'doy' if tool == 'time_series' and args.get('doy') else
		                              _chart_type(tool, res['csv']))
		entry = {'id': f'r{n + len(out) + 1}', 'kind': 'chart', 'chart': chart,
		         'title': item.get('chart_title') or title if out else title, 'caption': item.get('chart_caption') or
		         (item.get('caption') if not out else None), 'tool': tool, 'csv': path, 'png': None,
		         'unit': unit_text(unit, lang=lang), 'step': args.get('step') or (None if tool else _step_of(res['csv'])),
		         'call': call}
		if res.get('ylabel') and res.get('ylabel') != res.get('unit'):  # the title of the y axis (SCF)
			entry['ylabel'] = _ylabel_text(res['ylabel'], args, lang)
		if chart == 'series_two':  # two variables over the years, each with its own axis (a table of two series)
			names = list(dict.fromkeys(r['variable'] for r in _read_csv(res['csv']) if r.get('variable')))
			if len(names) != 2:
				raise ValueError(f'the chart series_two of {title} is of a table with two variables (its column variable), '
				                 f'not {len(names)}')
			entry['variables'] = names
			entry['ylabel'] = _ylabel_text(res.get('ylabel'), args, lang) or names[0]
			entry['other_ylabel'] = _ylabel_text(res.get('other_ylabel'), args, lang) or names[1]
		if chart == 'series' and composite.is_days(args.get('metric')):  # the snow cover days: a bar per step
			entry['bars'] = True
		if chart == 'doy':  # the range of its y axis, if one was given (ylim)
			entry['ylabel'] = _ylabel_text(res.get('ylabel'), args, lang) or unit_text(unit, lang=lang)
			entry['ylim'] = _axis_range(res['ylim'] if 'ylim' in res else args.get('ylim'))
		if chart == 'doy_profile':
			entry.update(_profile_axes(args, res, res['csv'], unit, lang))
		if chart in ('transect', 'zones'):  # the title of the y axis, and the statistics of the zones
			entry['ylabel'] = _ylabel_text(res.get('ylabel'), args, lang) or unit_text(unit, lang=lang)
			if chart == 'zones':
				entry['stats'] = list(res.get('stats') or [])
		if chart == 'anomalies':  # the threshold of its episodes (|z| at or above it)
			entry['threshold'] = float(res.get('threshold') or args.get('threshold') or anomaly.THRESHOLD)
			change = _change_ramp(_entry(args.get('variable'), args.get('sensor'), args.get('collection'),
			                             args.get('ref')), args)
			if change is not trends.DIVERGING:  # a temperature, the aerosols, the albedo, the clouds...: their own colours
				entry['colours'] = [f'#{c}' for c in trends.signs(change)]
		if chart == 'trends':
			entry['slope_unit'] = unit_text(unit, per_year=True, lang=lang)
			entry['alpha'] = float(args.get('alpha') or 0.05)
			entry['test'] = str(args.get('test') or 'mk').lower()  # the trend test (see monitoreo.trends)
			changes = _trend_changes(_read_csv(res['csv']), entry['alpha'], entry['unit'], args.get('season'), lang)
			if changes:  # the trends that change within the period, in words
				entry['changes'] = changes
			note = _differences_note(res, entry['alpha'], lang)
			if note:  # by zones, or of a few regions: what can be said of their differences, under the trend of each one
				entry['zones_note'] = note
		if chart == 'comparison':
			entry['names'] = [period_text(args.get('start'), args.get('end'), lang),
			                  period_text(args.get('other_start'), args.get('other_end'), lang)] \
				if args.get('start') and args.get('other_start') else \
				(['Periodo de referencia', 'Periodo de comparación'] if es else ['Reference period', 'Comparison period'])
			years = [r for r in res.get('rows') or [] if isinstance(r, dict) and 'period' in r and 'year' in r]
			if years and len({r.get('part') for r in years}) == 1:  # a single part: the chart draws each year
				entry['yearly'] = trends.yearly_values(years)
		if chart == 'burn_severity':
			# the classes of its index (those of the USGS, or of Miller & Thode 2007: a CSV with rdnbr_min)
			index = 'RdNBR' if 'rdnbr_min' in _columns(res['csv']) else res.get('index') or burn_index(args)
			entry['classes'] = _severity_legend(index, lang)['classes']
			entry['burned_ha'] = res.get('burned_ha')
			if index in fire.CLASSES:
				entry['index'] = index
				entry['burned_min'] = fire.CLASSES[index]['burned']  # the burned area: the index from this value
			if out:
				entry['title'] = item.get('chart_title') or (
					'Superficie de cada clase de severidad' if es else 'Area of each severity class')
		elif chart == 'areas':  # the colour of each class, as in its chart of Python (from its CSV if the result has none)
			entry['classes'] = [{k: c.get(k) for k in ('class', 'label', 'colour')}
			                    for c in res.get('classes') or _area_classes(args, res['csv'])]
			if es:
				entry['classes'] = _area_labels_es(args, res['csv'], entry['classes'])
			if item.get('class_labels') is not None:  # names that say what each class is ('Dry', not 'below 0.05')
				names = [str(x).strip() for x in _list(item['class_labels'])]
				if len(names) != len(entry['classes']) or not all(names):
					raise ValueError(f"class_labels of {title}: {len(entry['classes'])} names, one per class, in order: "
					                 + ', '.join(str(c['label']) for c in entry['classes']))
				for c, name in zip(entry['classes'], names):
					c['label'] = name
		elif chart == 'transitions' and drawn_here:  # the broad land covers in the language of the report, their colours
			entry['classes'] = transition_classes(lang)
			entry['years'] = [args.get('year'), args.get('other_year')]
		elif chart == 'table' and tool == 'burn_severity' and out:  # the RBR: the statistics of the index in each region
			entry['title'] = item.get('chart_title') or (f'Estadísticas del {burn_index(args)} en cada región' if es
			                                             else f'Statistics of the {burn_index(args)} in each region')
		if res.get('chart'):
			entry['png'] = files.add(res['chart'], 'files', ft['png'].format(title=title), 'PNG')
		out.append(entry)
	elif res.get('chart'):
		files.add(res['chart'], 'files', ft['png'].format(title=title), 'PNG')
	if not out:
		raise ValueError(f'the result of {tool or "a file"} has no GeoTIFF, CSV nor animation to publish: {sorted(res)}')
	return [dict(e, **_provenance(res, lang)) for e in out]


def _provenance(res, lang='en'):
	"""What the viewer says on the card of a result RES besides its values: its warnings (those of its periods, its
	Landsat sensors not harmonized or Landsat 7 after the SLC failure, its pixel filters, the open sea) in LANG, as the
	assistant gives them (one without a translation stays in English), and the data its values come from (data_source)."""
	out = {}
	warns = list(dict.fromkeys(str(w).strip() for w in _list(res.get('warnings')) if str(w or '').strip()))
	if warns and _es(lang):
		spanish = importlib.import_module(f'{__package__}.warnings_es').spanish  # by its name: the QGIS plugin does not have it
		warns = list(dict.fromkeys(spanish(w) or w for w in warns))
	if warns:
		out['warnings'] = warns
	if res.get('data_source'):
		out['data_source'] = str(res['data_source'])
	return out


SAME_SERIES = ('region', 'variable', 'sensor', 'season', 'quality', 'metric', 'stat', 'collection', 'step', 'where',
               'image', 'band', 'band_reducer', 'band_scale', 'band_offset', 'unit')


def _link_trends(results, folder, lang='en'):
	"""Add to each annual series the Sen lines of the trends of the same series over its period or part of it."""
	for s in results:
		call = s.get('call') or {}
		if s.get('chart') != 'series' or (call.get('args') or {}).get('step') != 'annual':
			continue
		a = call['args']
		lines = []
		for t in results:
			b = (t.get('call') or {}).get('args') or {}
			if t.get('chart') != 'trends' or b.get('zones') or any(a.get(k) != b.get(k) for k in SAME_SERIES if k != 'step'):
				continue
			if (b.get('step') or 'annual') != 'annual' or not (a['start'] <= b.get('start', '') <= b.get('end', '') <= a['end']):
				continue
			origin = composite.windows([b['start'], b['end']], b.get('season'))[0][0]
			for r in _read_csv(os.path.join(folder, t['csv'])):
				if _num(r.get('slope')) is None:
					continue
				lines.append({'region': r['region'], 'trend': t['id'], 'start': b['start'], 'end': b['end'],
				              'period': period_text(b['start'], b['end'], lang), 'origin': origin,
				              'from': int(r['first_year']), 'to': int(r['last_year']), 'slope': _num(r['slope']),
				              'intercept': _num(r['intercept']), 'p_value': _num(r['p_value']), 'p_ar1': _num(r.get('p_ar1')),
				              'alpha': float(b.get('alpha') or 0.05),
				              'significant': r.get('significant') == 'True'})
				row = _change_row(r)
				if row:  # and those of its two parts, if it changes
					lines += _change_lines(row, lines[-1], b.get('season'), lang)
		if lines:
			s['sen'] = lines


def _change_row(r):
	"""The columns of the change of the trend of a row R of a CSV (trends.CHANGE_COLUMNS) as numbers, with its first and last years;
	None without a change, or in a table made before it was tested."""
	row = {k: _num(r.get(k)) for k in trends.CHANGE_COLUMNS + ('first_year', 'last_year')}
	if any(row[k] is None for k in row if k != 'step_year'):
		return None
	return dict(row, **{k: int(row[k]) for k in ('change_year', 'first_year', 'last_year')})


def _trend_changes(rows, alpha, unit, season, lang):
	"""[{region, key, text}] of the trends ROWS of a CSV that change within the period, each in a sentence (trends.change_text), with
	its region and part of the year if there are several."""
	def part(label):
		label = label or ''
		if not _es(lang):
			return label
		return MONTHS_ES[MONTHS.index(label)] if label in MONTHS else re.sub(r'^days ', 'días ', label)
	out, several = [], len({r.get('key') for r in rows}) > 1
	for r in rows:
		row = _change_row(r)
		if row:
			label = part(r.get('label')) if several else None
			text = trends.change_text(row, unit, season, alpha, 'es' if _es(lang) else 'en')
			out.append({'region': r.get('region'), 'key': r.get('key'), 'label': label, 'text': text[0].upper() + text[1:] + '.'})
	return out


def _change_lines(row, like, season, lang):
	"""The Sen lines of the two parts of the trend ROW (_change_row) that changes, as the line LIKE of its whole period; their
	p-values are corrected for the autocorrelation already."""
	def name(y):
		return composite.year_name(y, season)
	return [dict(like, part=True, period=f"{name(a)}{(' a ' if _es(lang) else ' to ') if composite.crosses_year(season) else '-'}{name(b)}",
	             origin=row['change_year'], slope=slope, intercept=at, p_value=p, p_ar1=p, significant=p < like.get('alpha', 0.05), **{'from': a, 'to': b})
	        for a, b, slope, at, p in trends.change_lines(row)]


def _own_trend(entry, folder, alpha=0.05, lang='en'):
	"""The Sen lines of an annual series ENTRY from its own values (the option trend of a result, e.g. of a table made
	from several results, which has no trend_table of the same call), as those of _link_trends: Mann-Kendall and Sen's
	slope of each region with MIN_YEARS years or more, and those of its two parts if the trend changes within the period, which
	the entry says in words (changes)."""
	by, season = {}, ((entry.get('call') or {}).get('args') or {}).get('season')
	for r in _read_csv(os.path.join(folder, entry['csv'])):
		v = _num(r.get('value'))
		if v is not None:
			by.setdefault(r.get('region') or '', []).append((int(str(r['date'])[:4]), v))
	lines, changes = [], []
	for region, pts in by.items():
		pts.sort()
		years, values = [p[0] for p in pts], [p[1] for p in pts]
		if len(pts) < trends.MIN_YEARS:
			continue
		_, tau, _, p = trends.mann_kendall(years, values)
		slope, intercept = trends.sen(years, values)
		start, end = f'{years[0]}-01-01', f'{years[-1]}-12-31'
		lines.append({'region': region, 'trend': None, 'start': start, 'end': end, 'period': period_text(start, end, lang),
		              'origin': years[0], 'from': years[0], 'to': years[-1], 'slope': slope, 'intercept': intercept,
		              'p_value': p, 'p_ar1': trends.ar1_test(years, values, slope)['p_value'], 'alpha': alpha,
		              'significant': p < alpha})
		row = {'first_year': years[0], 'last_year': years[-1], **trends.change_columns(years, values, alpha)}
		text = trends.change_text(row, entry.get('unit'), season, alpha, 'es' if _es(lang) else 'en')
		if text:
			lines += _change_lines(row, lines[-1], season, lang)
			changes.append({'region': region, 'key': None, 'label': None, 'text': text[0].upper() + text[1:] + '.'})
	if changes:
		entry['changes'] = changes
	return lines


def _place_names(region, lang='en'):
	"""The names of the seas, the ecoregions, the biomes or the municipalities of Spain of the REGION of a call, those
	that the tables of the package have (without Earth Engine; those of the biomes in LANG): [] for any other region."""
	from . import areas, municipalities, seas
	if not isinstance(region, dict):
		return []
	try:
		if region.get('sea') is not None:
			return [n for n in map(seas.name_of, seas.codes(region['sea'])) if n]
		if region.get('sea_at') is not None:  # which one it is, Earth Engine knows
			lon, lat = (float(v) for v in region['sea_at'])
			west = 'O' if _es(lang) else 'W'
			return [f"{'Mar en' if _es(lang) else 'Sea at'} {_numtext(abs(lat), lang)}° {'N' if lat >= 0 else 'S'}, "
			        f"{_numtext(abs(lon), lang)}° {'E' if lon >= 0 else west}"]
		for key, name_of in (('ecoregion_id', areas.ecoregion_name), ('biome_id', lambda c: areas.biome_name(c, lang)),
		                     ('admin3', municipalities.label)):
			if region.get(key) is not None:
				return [n for n in map(name_of, _list(region[key])) if n]
	except (ValueError, TypeError):  # not one of the tables
		pass
	return []


def _region(spec, items, lang='en'):
	region = spec.get('region') or {}
	region = {'name': region} if isinstance(region, str) else dict(region)
	if not region.get('wdpa_id'):
		for it in items:
			w = (it['args'].get('region') or {}).get('wdpa_id') if isinstance(it['args'].get('region'), dict) else None
			if w:
				region['wdpa_id'] = w[0] if isinstance(w, list) and len(w) == 1 else w
				break
	if not region.get('name'):
		names, named, others = [], [], []  # the regions whose name the results say, and the others, each once
		for it in items:
			given = it['args'].get('region')
			found = it['result'].get('regions') or _table_names(it)
			names += found
			(named if found else others).append(given)
		for given in others:
			if given not in named:
				named.append(given)
				names += _place_names(given, lang) or (_area_names(given.get('wdpa_id'), lang) if isinstance(given, dict) else [])
		names = names or _area_names(region.get('wdpa_id'), lang)
		region['name'] = ', '.join(dict.fromkeys(names)) or ('Región' if _es(lang) else 'Region')
	return region


def _table_names(item):
	"""The names of the region of ITEM in the column region of its CSV, for the regions whose features have a name of their
	own (protected areas, administrative units, countries): [] for the others, whose features may be only numbers, and for the
	table of a recovery, whose regions are the affected one, its control and their difference (column series)."""
	region, path = item['args'].get('region'), item['result'].get('csv')
	if not isinstance(region, dict) or not any(region.get(k) for k in ('wdpa_id', 'wdpa_name', 'admin1', 'admin2', 'country')) or \
			not path or not os.path.exists(path) or 'series' in _columns(path):
		return []
	return list(dict.fromkeys(r['region'] for r in _read_csv(path) if r.get('region')))


def _area_names(ids, lang='en'):
	"""The names of the protected areas of IDS (a WDPA ID or a list) for a report with maps alone, which do not say them:
	from Earth Engine if it is connected, else «Protected area WDPA» and the number."""
	if not ids:
		return []
	from . import areas
	try:
		names = areas.wdpa_names(ids)
	except Exception:  # publishing does not need Earth Engine
		names = []
	return names or [f"{'Espacio protegido' if _es(lang) else 'Protected area'} WDPA {i}" for i in _list(ids)]


def _variables(items, lang='en'):
	"""The variables of the results ITEMS (also that of the right axis of a profile by day of the year), their names in
	LANG."""
	out = {}

	def add(var, sensor):
		e = _entry(var, sensor) or {}
		out.setdefault((var, sensor), {'variable': var, 'sensor': SENSORS.get(sensor, sensor), 'name': _vname(e, lang),
		                               'unit': unit_text(e.get('unit'), lang=lang)})

	for it in items:
		a = it['args']
		var = a.get('variable') or (fire_variable(a) if it.get('tool') == 'burn_severity' else None)
		if not var and (a.get('collection') or a.get('image')):  # data of Earth Engine outside the catalog
			what = ('Imagen de Earth Engine' if a.get('image') else 'Colección de imágenes de Earth Engine') \
				if _es(lang) else 'Earth Engine image' if a.get('image') else 'Earth Engine image collection'
			out.setdefault((_var(a), None), {'variable': _var(a), 'sensor': '', 'name': what,
			                                 'unit': unit_text(catalog.custom_unit(data_unit(a)), lang=lang)})
		elif var:
			add(var, a.get('sensor') or ('Sentinel-2' if it.get('tool') == 'burn_severity' else None))
		if is_profile(it.get('tool'), a) and a.get('other_variable'):
			o = _other_args(a)
			add(o['variable'], o['sensor'])
		for var, sensor in _uses(it):  # those that a result without its call was made from
			add(var, sensor)
	return list(out.values())


def _analysis(item):
	"""The type of analysis of a result ITEM of a report (see ANALYSES)."""
	if item.get('tool') == 'region_stats' and isinstance((item.get('args') or {}).get('zones'), dict):
		return 'gradients'  # the statistics of each elevation band, as the profiles along a line
	if is_profile(item.get('tool'), item.get('args')):
		return 'profile'  # the seasonal profile by day of the year of one or two variables
	return ANALYSES.get(item.get('tool'), 'map')


def _periods(items):
	out = []
	for it in items:
		a = it['args']
		for k0, k1 in (('start', 'end'), ('other_start', 'other_end')):
			if a.get(k0) and a.get(k1):
				p = [str(a[k0])[:10], str(a[k1])[:10]]
				if p not in out:
					out.append(p)
	return sorted(out)


def _paragraphs(text):
	return str(text).strip() if text else None


def license_of(value=None, lang='en'):
	"""The licence {id, name, url, text} of a report: an id of LICENSES or its name (e.g. 'CC BY 4.0'), a dictionary
	{name, url, text} or None (LICENSE); its text and the page of its deed in LANG."""
	if isinstance(value, dict):
		return {k: str(value[k]) for k in ('id', 'name', 'url', 'text') if value.get(k)}
	key = str(value or LICENSE).strip().upper()
	for lid, lic in LICENSES.items():
		if key in (lid, lic['name'].upper(), lid.replace('-', ' ')):
			if _es(lang):
				return {'id': lid, 'name': lic['name'], 'url': lic['url'].replace('/deed.en', '/deed.es'),
				        'text': LICENSES_ES[lid]}
			return {'id': lid, **lic}
	raise ValueError(f'unknown licence {value}: one of {", ".join(LICENSES)} or {{name, url, text}}')


BASEMAPS = ('osm', 'pnoa', 'none')  # the base maps of the maps of the viewer (map.js): OpenStreetMap, PNOA, none
TAG = re.compile(r'[^\x00-\x1f<>]{1,40}')  # a tag: a short label of one line


def basemap_of(value=None):
	"""The base map of a map of a report: one of BASEMAPS ('osm', the default; 'pnoa', the orthophoto of the Instituto
	Geográfico Nacional of Spain; 'none'), or ValueError."""
	key = str(value or 'osm').strip().lower()
	if key not in BASEMAPS:
		raise ValueError(f"unknown basemap {value}: one of {', '.join(BASEMAPS)}")
	return key


def view_of(value=None):
	"""The initial view of a map of a report, [west, south, east, north] in degrees (e.g. a part of the area where
	its small patches are seen), or None (the whole map); ValueError if it is not a box."""
	if value is None:
		return None
	try:
		w, s, e, n = [float(v) for v in value]
	except (TypeError, ValueError):
		raise ValueError(f'a view is [west, south, east, north] in degrees: {value}') from None
	if not (-180 <= w < e <= 180 and -90 <= s < n <= 90):
		raise ValueError(f'a view is [west, south, east, north] in degrees: {value}')
	return [w, s, e, n]


def labels_of(value=None):
	"""The names shown of the regions or zones of the charts of a report ({name in its CSV: name shown}, e.g.
	{'pinar_denso': 'Dense pine forest'}); ValueError if it is not a dictionary of short texts without < or >."""
	if value is None:
		return {}
	if not isinstance(value, dict):
		raise ValueError(f'labels is a dictionary {{name in the data: name shown}}: {value!r}')
	out = {}
	for k, v in value.items():
		k, v = str(k).strip(), str(v).strip()
		if not k or not re.fullmatch(r'[^\x00-\x1f<>]{1,120}', v):
			raise ValueError(f'labels: a name shown is a short text, up to 120 characters, without < or >: {k!r}: {v!r}')
		out[k] = v
	return out


def tags_of(value=None):
	"""The tags of a report (a text or a list of texts, e.g. the project, PRESINMED), without repetitions; ValueError
	for a tag that is empty, longer than 40 characters or with < or >."""
	out = []
	for t in _list(value):
		t = str(t).strip()
		if not TAG.fullmatch(t):
			raise ValueError(f'a tag is a short text, up to 40 characters, without < or >: {t!r}')
		if t not in out:
			out.append(t)
	return out


def _manual_es(link):
	"""A section of the wiki of a variable (wiki.variable_section) in Spanish: its heading and its page in Spanish."""
	from . import wiki
	headings = {en: es for es, en in wiki.HEADINGS.values()}
	variable = 'Datos de Earth Engine por su ID' if link.get('variable') == 'Earth Engine data by its ID' else \
		link.get('variable')
	return dict(link, variable=variable, title=headings.get(link.get('title'), link.get('title')),
	            url=link.get('url_es') or link.get('url'))


def build(spec, rid, base, folders, log, folder, reserved=None):
	"""Write the files of the report SPEC to FOLDER and return its report.json, with its texts in the language of SPEC
	(lang). RESERVED: the files of its other languages (see _Files)."""
	lang = lang_of(spec.get('lang'))
	es = _es(lang)
	files = _Files(folder, reserved, lang)
	items = list(_items(spec, base, folders, log))
	published = str(spec.get('published') or dt.date.today().isoformat())[:10]
	# the variables that results without their call were made from (uses) are cited as those of a call
	uses = [[{'tool': None, 'args': {'variable': v, 'sensor': s}, 'result': {}} for v, s in _uses(it)] for it in items]
	refs, credits, numbers = references.of_items(items + [u for us in uses for u in us],
	                                             dt.date.fromisoformat(published))
	k, own_numbers = len(items), []
	for i, us in enumerate(uses):
		own_numbers.append(sorted(set(numbers[i]).union(*numbers[k:k + len(us)])))
		k += len(us)
	numbers = own_numbers
	results = []
	own = []  # the series with trend: true
	from .report import manual_links
	report_labels = labels_of(spec.get('labels'))
	for it, nums in zip(items, numbers):
		labels = dict(report_labels, **labels_of(it.get('labels')))  # those of the result over those of the report
		links = manual_links(it.get('args'), it.get('result'))  # what each variable is: its section of the wiki
		if es:
			links = [_manual_es(link) for link in links]
		basemap = basemap_of(it.get('basemap') or spec.get('basemap'))
		view = view_of(it.get('view') or spec.get('view'))
		for r in _results(it, files, len(results), lang):
			if it.get('trend') and r.get('chart') == 'series':
				own.append(r)
			if r['kind'] == 'map':
				r['basemap'] = basemap
				if view:
					r['view'] = view
			r['references'] = nums  # numbers (from 1) of its references in those of the report
			if labels and r['kind'] == 'chart':
				r['region_labels'] = labels  # (labels of a profile by day of the year are the names of its variables)
			if links:
				r['manual'] = [{k: link.get(k) for k in ('variable', 'title', 'url', 'url_es')} for link in links]
			results.append(r)
	_link_trends(results, folder, lang)
	for r in own:  # trend: true, the Sen line of its own values (if the report has no trend of the same series)
		if r.get('step') != 'annual':
			raise ValueError(f"trend of {r['title']}: the Sen line of its own values is for an annual series")
		r['sen'] = r.get('sen') or _own_trend(r, folder, lang=lang)
	for d in _list(spec.get('downloads')):
		d = {'path': d} if isinstance(d, str) else dict(d)
		src = _find(d['path'], base, folders)
		files.add(src, 'files', d.get('title') or os.path.basename(src), os.path.splitext(src)[1].lstrip('.').upper())
	# its image in the catalogue: thumbnail.png in English, thumbnail.<lang>.png in another language (its image may have
	# texts in its language)
	thumbnail = 'thumbnail.png' if lang == 'en' else f'thumbnail.{lang}.png'
	dst = os.path.join(folder, thumbnail)
	maps_ = [r for r in results if r['kind'] == 'map']
	pngs = [r['png'] for r in results if r.get('png')]
	gifs = [r['gif'] for r in results if r.get('gif')] + [r['image'] for r in results if r.get('kind') == 'figure' and
	                                                       r.get('image')]
	if spec.get('thumbnail'):
		_thumbnail_of_image(_find(spec['thumbnail'], base, folders), dst)
	elif maps_:
		_thumbnail_of_map(os.path.join(folder, maps_[0]['cog']), maps_[0], dst)
	elif pngs or gifs:  # a chart, or the first frame of an animation
		_thumbnail_of_image(os.path.join(folder, (pngs or gifs)[0]), dst)
	else:
		thumbnail = None
	if thumbnail:
		thumbnail = files.settle(thumbnail)
	pnoa = PNOA_CREDIT_ES if es else PNOA_CREDIT
	if any(m.get('basemap') == 'pnoa' for m in maps_) and pnoa not in credits:
		credits = list(credits) + [pnoa]  # the orthophoto under its maps, and under its image of the catalogue
	region = _region(spec, items, lang)
	if maps_:
		bs = [r['bounds'] for r in maps_]
		region['bounds'] = [min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)]
	periods = _periods(items)
	analyses = list(dict.fromkeys(_analysis(it) for it in items))
	sections = [{'title': str(s['title']), 'text': _paragraphs(s.get('text'))} for s in _list(spec.get('sections'))]
	return {
		'schema': SCHEMA, 'id': rid, 'lang': lang, 'title': str(spec['title']).strip(),
		'question': _paragraphs(spec.get('question')), 'summary': _paragraphs(spec.get('summary')) or '',
		'answer': _paragraphs(spec.get('answer')), 'method': _paragraphs(spec.get('method')), 'sections': sections,
		'region': region, 'variables': _variables(items, lang),
		'analyses': [{'id': a, 'name': (ANALYSIS_NAMES_ES if es else ANALYSIS_NAMES).get(a, a)} for a in analyses],
		'periods': periods, 'years': [int(min(p[0] for p in periods)[:4]), int(max(p[1] for p in periods)[:4])]
		if periods else None,
		'published': published,
		'authors': [str(a) for a in _list(spec.get('authors'))] or [DEFAULT_AUTHORS[lang]],
		'collection': spec.get('collection'), 'keywords': [str(k) for k in _list(spec.get('keywords'))],
		'tags': tags_of(spec.get('tags')),
		'license': license_of(spec.get('license'), lang), 'thumbnail': thumbnail, 'results': results, 'files': files.list,
		'software': {'monitoreo': __version__},
		'references': [{k: r.get(k) for k in ('citation', 'doi', 'url')} for r in refs], 'credits': credits,
	}


# Site ---------------------------------------------------------------------------------------------------------------

def site_folder(site=None):
	return os.path.abspath(os.path.expanduser(site or DEFAULT_SITE))


def _write_json(obj, path):
	tmp = path + '.tmp'
	with open(tmp, 'w', encoding='utf-8') as f:
		json.dump(obj, f, ensure_ascii=False, indent=1, allow_nan=False)
		f.write('\n')
	os.replace(tmp, path)


REPORT_FILE = re.compile(r'report(?:\.([a-z]{2}))?\.json')  # report.json (English) or report.<lang>.json


def report_files(folder):
	"""{lang: path} of the report.json of each language in the FOLDER of a report (see report_name)."""
	out = {}
	for path in glob.glob(os.path.join(folder, 'report*.json')):
		m = REPORT_FILE.fullmatch(os.path.basename(path))
		if m and (m.group(1) or 'en') in LANGS and (m.group(1) != 'en'):
			out[m.group(1) or 'en'] = path
	return out


def _used(report):
	"""The paths of the files of a report.json in its folder: its files and its thumbnail."""
	return [f.get('path') for f in report.get('files') or [] if _rel_ok(f.get('path'))] + (
		[report['thumbnail']] if _rel_ok(report.get('thumbnail')) else [])


def _read_report(path):
	with open(path, encoding='utf-8') as f:
		return json.load(f)


def publish(spec, site=None, base=None, log=None):
	"""Publish the report SPEC (a dictionary, see the docstring of the module) in the folder SITE (default:
	MONITOREO_SITE or ~/MonitorEO/visor), with the paths of SPEC relative to BASE (default: the current folder) and the
	calls of its files read from the log LOG of the MCP server (default: that of MONITOREO_OUTPUT). Writes
	SITE/reports/<id>/ (replacing the report of the same id and language, lang of SPEC: report.json in English,
	report.<lang>.json in another one; the reports of its other languages and their files stay), the viewer and
	SITE/catalog.json. Returns report.json."""
	site = site_folder(site)
	base = os.path.abspath(os.path.expanduser(base or os.getcwd()))
	if not spec.get('title'):
		raise ValueError('a report needs a title')
	lang = lang_of(spec.get('lang'))
	if not spec.get('id') and spec.get('lang'):
		warnings.warn(f"the report in {lang} {spec['title']!r} has no id: its id comes from its title, so its other "
		              'language (another title) is another report; give both languages the same id', stacklevel=2)
	rid = str(spec.get('id') or slug(f"{spec.get('published') or dt.date.today()}-{spec['title']}"))
	if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}', rid):
		raise ValueError(f'the id of a report has lowercase letters, digits and hyphens: {rid}')
	license_of(spec.get('license'))
	tags_of(spec.get('tags'))
	for it in [spec] + [it for it in _list(spec.get('results')) if isinstance(it, dict)]:
		basemap_of(it.get('basemap'))  # before writing anything
		view_of(it.get('view'))
		labels_of(it.get('labels'))
		if it is not spec:
			_uses(it)
	folders = [_path(p, base) for p in _list(spec.get('files'))]
	reports = os.path.join(site, 'reports')
	final = os.path.join(reports, rid)
	others = {k: p for k, p in report_files(final).items() if k != lang}  # the other languages of the report
	old = os.path.join(final, report_name(lang))
	if 'tags' not in spec:  # published again without tags: it keeps those it had (set_tags), or those of another language
		for path in [old] + list(others.values()):
			if os.path.isfile(path):
				spec = dict(spec, tags=_read_report(path).get('tags') or [])
				break
	reserved = {}  # the files of the other languages, which stay
	for path in others.values():
		for rel in _used(_read_report(path)):
			if os.path.isfile(os.path.join(final, rel)):
				reserved[rel] = os.path.join(final, rel)
	os.makedirs(reports, exist_ok=True)
	tmp = os.path.join(reports, f'.{rid}.tmp')
	shutil.rmtree(tmp, ignore_errors=True)
	os.makedirs(tmp)
	spec = dict(spec, lang=lang)
	try:
		report = build(spec, rid, base, folders, log if log is not None else calls_log(), tmp, reserved)
		problems = check_report(report, tmp)
		if problems:
			raise ValueError(f'report {rid}: ' + '; '.join(problems))
		_write_json(report, os.path.join(tmp, report_name(lang)))
		for rel, src in reserved.items():  # those of the other languages that this one does not have (the same: shared)
			dst = os.path.join(tmp, rel)
			if not os.path.exists(dst):
				os.makedirs(os.path.dirname(dst), exist_ok=True)
				shutil.copyfile(src, dst)
		for path in others.values():
			shutil.copyfile(path, os.path.join(tmp, os.path.basename(path)))
		shutil.rmtree(final, ignore_errors=True)
		os.rename(tmp, final)
	except BaseException:
		shutil.rmtree(tmp, ignore_errors=True)
		raise
	install_viewer(site)
	update_catalog(site)
	return report


def _rid_ok(rid):
	return bool(re.fullmatch(r'[a-z0-9][a-z0-9-]*', str(rid)))


def remove(rid, site=None, lang=None):
	"""Remove the report RID from SITE and from its catalogue: all its languages, or only LANG (with the files that no
	other language of it uses)."""
	site = site_folder(site)
	folder = os.path.join(site, 'reports', str(rid))
	if not _rid_ok(rid) or not os.path.isdir(folder):
		raise ValueError(f'there is no report {rid} in {site}')
	if lang is None:
		shutil.rmtree(folder)
		return update_catalog(site)
	lang = lang_of(lang)
	langs = report_files(folder)
	if lang not in langs:
		raise ValueError(f'there is no report {rid} in {lang} in {site}')
	path = langs.pop(lang)
	if not langs:
		shutil.rmtree(folder)
		return update_catalog(site)
	used = {rel for p in langs.values() for rel in _used(_read_report(p))}  # read before deleting anything
	os.remove(path)
	for p in glob.glob(os.path.join(folder, '**', '*'), recursive=True):
		rel = os.path.relpath(p, folder).replace(os.sep, '/')
		if os.path.isfile(p) and rel not in used and not REPORT_FILE.fullmatch(rel):
			os.remove(p)
	for d in sorted(glob.glob(os.path.join(folder, '**', ''), recursive=True), key=len, reverse=True):
		if os.path.normpath(d) != os.path.normpath(folder) and not os.listdir(d):  # the folders left empty
			os.rmdir(d)
	return update_catalog(site)


def set_tags(rid, tags, site=None):
	"""Give the report RID of SITE the TAGS (a text or a list of texts; none removes them), in the report.json of each of
	its languages and in the catalogue, without publishing it again: e.g. those published before the tags, whose YAML
	is elsewhere. A report published again keeps them if its YAML has no tags. Returns its tags."""
	site = site_folder(site)
	folder = os.path.join(site, 'reports', str(rid))
	langs = report_files(folder) if _rid_ok(rid) and os.path.isdir(folder) else {}
	if not langs:
		raise ValueError(f'there is no report {rid} in {site}')
	tags = tags_of(tags)
	for path in langs.values():
		report = _read_report(path)
		report['tags'] = tags
		_write_json(report, path)
	update_catalog(site)
	return tags


def install_viewer(site=None):
	"""Copy the viewer (index.html, report.html, assets/ and the logos of monitoreo.about) to SITE."""
	site = site_folder(site)
	for src in glob.glob(os.path.join(VIEWER, '**', '*'), recursive=True):
		if os.path.isfile(src):
			dst = os.path.join(site, os.path.relpath(src, VIEWER))
			os.makedirs(os.path.dirname(dst), exist_ok=True)
			shutil.copyfile(src, dst)
	logos = os.path.join(site, 'assets', 'logos')
	os.makedirs(logos, exist_ok=True)
	for p in about_.LOGOS:
		shutil.copyfile(p, os.path.join(logos, os.path.basename(p)))
	open(os.path.join(site, '.nojekyll'), 'w').close()  # GitHub Pages: serve the files as they are
	return site


CATALOG_KEYS = ('id', 'lang', 'title', 'question', 'summary', 'region', 'variables', 'analyses', 'periods', 'years',
                'published', 'authors', 'collection', 'keywords', 'tags', 'license')


SITE_TITLES = {'en': SITE_TITLE, 'es': 'Resultados de MonitorEO-OBSNEV'}


def update_catalog(site=None):
	"""Make SITE/catalog.json again from the report.json of each language of the reports of SITE/reports (an entry for
	each id and language, with its lang and its path), the newest first. Returns the catalogue."""
	site = site_folder(site)
	entries = []
	for folder_ in sorted(glob.glob(os.path.join(site, 'reports', '*'))):
		for lang, path in sorted(report_files(folder_).items()):
			r = _read_report(path)
			folder = f"reports/{r['id']}"
			e = {k: r.get(k) for k in CATALOG_KEYS}
			e['lang'] = lang
			# the names of the analyses of this version, in the language of the report (those of a report published
			# before the languages may be in Spanish)
			names = ANALYSIS_NAMES_ES if _es(lang) else ANALYSIS_NAMES
			e['analyses'] = [dict(a, name=names.get(a.get('id'), a.get('name'))) for a in r.get('analyses') or []]
			e.update(path=f'{folder}/{os.path.basename(path)}',
			         thumbnail=f"{folder}/{r['thumbnail']}" if r.get('thumbnail') else None,
			         maps=sum(x['kind'] == 'map' for x in r['results']),
			         charts=sum(x['kind'] == 'chart' for x in r['results']))
			entries.append(e)
	entries.sort(key=lambda e: (slug(e['region'].get('name') or ''), e['title'], e['lang']))
	entries.sort(key=lambda e: e['published'], reverse=True)
	abouts = {}
	for lang in LANGS:
		a = about_.about(lang)
		a['logos'] = [f'assets/logos/{os.path.basename(p)}' for p in a['logos']]
		# suggest a change or report an error: a new issue of GitHub or the anonymous form, filled with the viewer
		a['feedback'] = dict(about_.FEEDBACK.get(lang, about_.FEEDBACK['en']), links=about_.feedback('viewer', __version__))
		abouts[lang] = a
	# about, license, title and analyses: those in English, as before the languages; *_by_lang: those of each language
	cat = {'schema': SCHEMA, 'title': SITE_TITLE, 'updated': dt.datetime.now().isoformat(timespec='seconds'),
	       'software': {'monitoreo': __version__}, 'about': abouts['en'], 'license': license_of(),
	       'analyses': ANALYSIS_NAMES, 'languages': list(LANGS), 'title_by_lang': SITE_TITLES,
	       'about_by_lang': abouts, 'license_by_lang': {lang: license_of(None, lang) for lang in LANGS},
	       'analyses_by_lang': {'en': ANALYSIS_NAMES, 'es': ANALYSIS_NAMES_ES}, 'reports': entries}
	os.makedirs(site, exist_ok=True)
	_write_json(cat, os.path.join(site, 'catalog.json'))
	return cat


# Checks -------------------------------------------------------------------------------------------------------------

def _date_ok(s):
	try:
		dt.date.fromisoformat(str(s))
		return True
	except ValueError:
		return False


def _rel_ok(p):
	return isinstance(p, str) and p and not os.path.isabs(p) and '..' not in p.split('/') and '\\' not in p


def _legend_problems(legend, where):
	if not isinstance(legend, dict):
		return [f'{where}: no legend']
	if legend.get('type') == 'continuous':
		ok = all(isinstance(legend.get(k), (int, float)) and math.isfinite(legend[k]) for k in ('min', 'max'))
		out = [] if ok and legend['min'] < legend['max'] else [f'{where}: min < max']
		pal = legend.get('palette')
		if not isinstance(pal, list) or len(pal) < 2 or not all(re.fullmatch(r'#[0-9a-f]{6}', str(c)) for c in pal):
			out.append(f'{where}: palette of 2 or more colours #rrggbb')
		return out
	if legend.get('type') == 'categories':
		cl = legend.get('classes')
		if not isinstance(cl, list) or not cl or not all(
				isinstance(c.get('value'), (int, float)) and c.get('label')
				and re.fullmatch(r'#[0-9a-f]{6}', str(c.get('color'))) for c in cl):
			return [f'{where}: classes with value, label and colour #rrggbb']
		return []
	if legend.get('type') == 'breaks':
		b, cl = legend.get('breaks'), legend.get('classes')
		ok = isinstance(b, list) and b and all(isinstance(x, (int, float)) for x in b) and b == sorted(set(b))
		if not ok or not isinstance(cl, list) or len(cl) != len(b) + 1 or not all(
				c.get('label') and re.fullmatch(r'#[0-9a-f]{6}', str(c.get('color'))) for c in cl):
			return [f'{where}: increasing breaks, and a class with label and colour #rrggbb more than breaks']
		return []
	return [f"{where}: unknown legend type {legend.get('type')}"]


def _axes_problems(r, where):
	"""Problems of the y axes of a chart by day of the year R: each range (ylim, other_ylim) is [min, max] or None; a
	profile (doy_profile) has one or two variables (the names of its CSV), each with its name and its axis title, and
	the range of the right axis only with two."""
	def is_range(lim):
		if not (isinstance(lim, list) and len(lim) == 2) or not all(
				isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in lim):
			return False
		return lim[0] < lim[1]

	p = [f'{where}: {k} is [min, max] of the y axis, or null' for k in ('ylim', 'other_ylim')
	     if r.get(k) is not None and not is_range(r[k])]
	if r.get('chart') == 'series_two':
		names = r.get('variables')
		if not (isinstance(names, list) and len(names) == 2 and all(isinstance(n, str) and n for n in names)):
			p.append(f'{where}: variables is a list of two names')
		return p
	if r.get('chart') != 'doy_profile':
		return p
	names = r.get('variables')
	if not (isinstance(names, list) and 1 <= len(names) <= 2 and all(isinstance(n, str) and n for n in names)):
		return p + [f'{where}: variables is a list of one or two names']
	labels = r.get('labels')
	if not (isinstance(labels, list) and len(labels) == len(names) and all(isinstance(x, str) and x for x in labels)):
		p.append(f'{where}: labels has a name for each variable')
	for k, key in enumerate(('ylabel', 'other_ylabel')):
		if k < len(names) and not (isinstance(r.get(key), str) and r[key]):
			p.append(f'{where}: {key} is the title of the axis of {names[k]}')
	if len(names) < 2 and (r.get('other_ylabel') is not None or r.get('other_ylim') is not None):
		p.append(f'{where}: other_ylabel and other_ylim are those of a second variable')
	return p


def _license_problems(lic, where):
	ok = isinstance(lic, dict) and lic.get('name') and re.fullmatch(r'https://\S+', str(lic.get('url', '')))
	return [] if ok else [f'{where} has a name and an https url']


def check_report(report, folder=None):
	"""Problems (texts) of a report.json, and of its files in FOLDER if given; [] if it is right."""
	p = []
	if report.get('schema') != SCHEMA:
		p.append(f'schema is not {SCHEMA}')
	if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}', str(report.get('id', ''))):
		p.append('id of lowercase letters, digits and hyphens')
	if report.get('lang') is not None and report['lang'] not in LANGS:  # none in the reports before the languages: en
		p.append(f"lang is one of {', '.join(LANGS)}")
	for k in ('title', 'summary'):
		if not isinstance(report.get(k), str) or (k == 'title' and not report[k].strip()):
			p.append(f'{k} is a text')
	if not _date_ok(report.get('published')):
		p.append('published is a date YYYY-MM-DD')
	if not isinstance(report.get('authors'), list) or not report['authors']:
		p.append('authors is a list')
	p += _license_problems(report.get('license'), 'license')
	region = report.get('region')
	if not isinstance(region, dict) or not region.get('name'):
		p.append('region has a name')
	elif region.get('bounds') is not None:
		w, s, e, n = region['bounds']
		if not (-180 <= w < e <= 180 and -90 <= s < n <= 90):
			p.append('region.bounds are [west, south, east, north] in degrees')
	tags = report.get('tags')  # none in the reports published before the tags
	if tags is not None and (not isinstance(tags, list) or not all(isinstance(t, str) and TAG.fullmatch(t) for t in tags)):
		p.append('tags is a list of short texts, without < or >')
	lists = [f'{k} is a list' for k in ('variables', 'analyses', 'periods', 'results', 'files', 'sections', 'keywords')
	         if not isinstance(report.get(k), list)]
	if lists:  # the rest cannot be checked
		return p + lists
	if any(not v.get('variable') for v in report['variables']):
		p.append('every variable has a name')
	if any(not a.get('id') or not a.get('name') for a in report['analyses']):
		p.append('every analysis has an id and a name')
	for per in report['periods']:
		if not (isinstance(per, list) and len(per) == 2 and all(_date_ok(d) for d in per) and per[0] <= per[1]):
			p.append(f'period {per} is [first day, last day]')
	if report['periods'] and report.get('years') != [int(min(x[0] for x in report['periods'])[:4]),
	                                                 int(max(x[1] for x in report['periods'])[:4])]:
		p.append('years are those of the periods')
	if not report['results']:
		p.append('a report has results')
	ids = [r.get('id') for r in report['results']]
	if len(set(ids)) != len(ids):
		p.append('the ids of the results are different')
	paths = [f.get('path') for f in report['files']]
	for r in report['results']:
		where = f"result {r.get('id')}"
		if not r.get('title'):
			p.append(f'{where}: no title')
		call = r.get('call')
		if call is not None and (not call.get('tool') or not isinstance(call.get('args'), dict)):
			p.append(f'{where}: the call has a tool and its args')
		warns = r.get('warnings')
		if warns is not None and (not isinstance(warns, list) or not all(isinstance(w, str) and w for w in warns)):
			p.append(f'{where}: warnings is a list of texts (those of its data, see _provenance)')
		if r.get('data_source') is not None and not isinstance(r['data_source'], str):
			p.append(f'{where}: data_source is a text (the Earth Engine data of its values)')
		if r.get('kind') == 'map':
			if r.get('basemap') is not None and r['basemap'] not in BASEMAPS:  # none before the base maps
				p.append(f"{where}: its basemap is one of {', '.join(BASEMAPS)}")
			if r.get('view') is not None:
				try:
					view_of(r['view'])
				except ValueError:
					p.append(f'{where}: its view is [west, south, east, north] in degrees')
			missing = [f'{where}: no {k}' for k in ('cog', 'crs', 'proj4', 'bounds', 'extent', 'size', 'bands', 'band')
			           if not r.get(k)]
			if missing:
				p += missing
				continue
			if r['cog'] not in paths:
				p.append(f'{where}: its COG is not in files')
			names = [b.get('name') for b in r['bands']]
			if r['band'] not in names:
				p.append(f'{where}: band {r["band"]} is not one of {names}')
			for b in r['bands']:
				if not b.get('label') or 'unit' not in b:
					p.append(f"{where}: band {b.get('name')} has a label and a unit")
				p += _legend_problems(b.get('legend'), f"{where}, band {b.get('name')}")
			sig = r.get('significance')
			if sig and (sig.get('band') not in names or not 0 < sig.get('alpha', 0) < 1):
				p.append(f'{where}: significance is {{band, alpha}}')
			w, s, e, n = r['bounds']
			if not (-180 <= w < e <= 180 and -90 <= s < n <= 90):
				p.append(f'{where}: bounds are [west, south, east, north] in degrees')
		elif r.get('kind') == 'figure':
			if r.get('file') not in paths or (r.get('image') and r['image'] not in paths):
				p.append(f'{where}: its figure is not in files')
		elif r.get('kind') == 'animation':
			if r.get('gif') not in paths:
				p.append(f'{where}: its GIF is not in files')
			if r.get('mp4') and r['mp4'] not in paths:
				p.append(f'{where}: its MP4 is not in files')
		elif r.get('kind') == 'chart':
			try:
				labels_of(r.get('region_labels'))
			except ValueError:
				p.append(f'{where}: region_labels is a dictionary of short texts')
			if r.get('chart') not in CHART_TYPES:
				p.append(f"{where}: chart is one of {', '.join(CHART_TYPES)}")
			if r.get('csv') not in paths:
				p.append(f'{where}: its CSV is not in files')
			if r.get('png') and r['png'] not in paths:
				p.append(f'{where}: its PNG is not in files')
			if r.get('chart') in ('doy', 'doy_profile'):
				p += _axes_problems(r, where)
		else:
			p.append(f'{where}: kind is map, chart, animation or figure')
	for f in report['files']:
		if not _rel_ok(f.get('path')) or not f.get('title') or not isinstance(f.get('bytes'), int):
			p.append(f"file {f.get('path')}: a relative path, a title and its bytes")
		elif folder and not os.path.isfile(os.path.join(folder, f['path'])):
			p.append(f"file {f['path']} does not exist")
	if report.get('thumbnail') is not None:
		if not _rel_ok(report['thumbnail']):
			p.append('thumbnail is a relative path')
		elif folder and not os.path.isfile(os.path.join(folder, report['thumbnail'])):
			p.append(f"thumbnail {report['thumbnail']} does not exist")
	return p


def check_catalog(cat, site=None):
	"""Problems (texts) of a catalog.json, and of its reports in SITE if given; [] if it is right."""
	p = []
	if cat.get('schema') != SCHEMA:
		p.append(f'schema is not {SCHEMA}')
	if not isinstance(cat.get('about'), dict) or not cat['about'].get('acknowledgements'):
		p.append('about has the description and the acknowledgements')
	p += _license_problems(cat.get('license'), 'license')
	if not isinstance(cat.get('reports'), list):
		return p + ['reports is a list']
	keys = [(r.get('id'), r.get('lang') or 'en') for r in cat['reports']]
	if len(set(keys)) != len(keys):
		p.append('the reports are different: one entry for each id and language')
	dates = [r.get('published') or '' for r in cat['reports']]
	if dates != sorted(dates, reverse=True):
		p.append('the reports are sorted from the newest')
	for r in cat['reports']:
		where = f"report {r.get('id')}"
		for k in ('title', 'summary', 'region', 'published', 'variables', 'analyses', 'license', 'path'):
			if r.get(k) is None:
				p.append(f'{where}: no {k}')
		lang = r.get('lang') or 'en'  # none in the catalogues before the languages: English
		if lang not in LANGS:
			p.append(f"{where}: lang is one of {', '.join(LANGS)}")
			continue
		where = f"report {r.get('id')} ({lang})"
		if r.get('path') != f"reports/{r.get('id')}/{report_name(lang)}":
			p.append(f"{where}: path is reports/<id>/{report_name(lang)}")
		elif site:
			path = os.path.join(site, r['path'])
			if not os.path.isfile(path):
				p.append(f'{where}: {r["path"]} does not exist')
				continue
			with open(path, encoding='utf-8') as f:
				rep = json.load(f)
			if rep.get('id') != r['id'] or rep.get('title') != r['title'] or (rep.get('lang') or 'en') != lang:
				p.append(f'{where}: it is not that of {r["path"]}')
			p += [f'{where}: {x}' for x in check_report(rep, os.path.dirname(path))]
		if r.get('thumbnail') and site and not os.path.isfile(os.path.join(site, r['thumbnail'])):
			p.append(f"{where}: {r['thumbnail']} does not exist")
	if site:
		for logo in cat.get('about', {}).get('logos', []):
			if not os.path.isfile(os.path.join(site, logo)):
				p.append(f'logo {logo} does not exist')
		for page in ('index.html', 'report.html'):
			if not os.path.isfile(os.path.join(site, page)):
				p.append(f'{page} does not exist')
	return p


def check_site(site=None):
	"""Problems (texts) of the catalogue and the reports of SITE; [] if it is right."""
	site = site_folder(site)
	path = os.path.join(site, 'catalog.json')
	if not os.path.isfile(path):
		return [f'{path} does not exist']
	with open(path, encoding='utf-8') as f:
		cat = json.load(f)
	p = check_catalog(cat, site)
	listed = {(r.get('id'), r.get('lang') or 'en') for r in cat.get('reports') or []}
	for folder in glob.glob(os.path.join(site, 'reports', '*')):
		rid = os.path.basename(folder)
		for lang in report_files(folder):
			if (rid, lang) not in listed:
				p.append(f'report {rid} ({lang}) is not in the catalogue (publish again or update_catalog)')
	return p


# Local server -------------------------------------------------------------------------------------------------------

class _Handler(http.server.SimpleHTTPRequestHandler):
	"""Static files with HTTP range requests (the browser reads the COGs by parts), as GitHub Pages or nginx."""

	extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map, **{
		'.tif': 'image/tiff', '.json': 'application/json', '.js': 'text/javascript', '.csv': 'text/csv'})
	_range = None

	def end_headers(self):
		self.send_header('Accept-Ranges', 'bytes')
		self.send_header('Cache-Control', 'no-cache')
		super().end_headers()

	def send_head(self):
		self._range = None
		path = self.translate_path(self.path)
		m = re.fullmatch(r'bytes=(\d*)-(\d*)', (self.headers.get('Range') or '').strip())
		if not m or not os.path.isfile(path) or m.group(0) == 'bytes=-':
			return super().send_head()
		size = os.path.getsize(path)
		if m.group(1):
			start, end = int(m.group(1)), min(int(m.group(2) or size - 1), size - 1)
		else:
			start, end = max(0, size - int(m.group(2))), size - 1
		if start >= size or start > end:
			self.send_response(416)
			self.send_header('Content-Range', f'bytes */{size}')
			self.end_headers()
			return None
		f = open(path, 'rb')
		f.seek(start)
		self._range = end - start + 1
		self.send_response(206)
		self.send_header('Content-Type', self.guess_type(path))
		self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
		self.send_header('Content-Length', str(self._range))
		self.end_headers()
		return f

	def copyfile(self, source, outputfile):
		if self._range is None:
			return super().copyfile(source, outputfile)
		left = self._range
		while left > 0:
			chunk = source.read(min(65536, left))
			if not chunk:
				break
			outputfile.write(chunk)
			left -= len(chunk)

	def log_message(self, fmt, *args):
		pass


def serve(site=None, port=8000, host='127.0.0.1'):
	"""Serve SITE at http://HOST:PORT/ (with range requests, as the web servers of the published site) until Ctrl+C."""
	import functools
	site = site_folder(site)
	httpd = http.server.ThreadingHTTPServer((host, port), functools.partial(_Handler, directory=site))
	print(f'Viewer of {site} at http://{host}:{port}/ (Ctrl+C to stop)', flush=True)
	try:
		httpd.serve_forever()
	except KeyboardInterrupt:
		pass
	finally:
		httpd.server_close()
