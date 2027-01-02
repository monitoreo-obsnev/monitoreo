"""Printable report of results of MonitorEO in a single HTML file, to open with the browser and print to PDF.

    report.write(items, title='...', question='...', project='...')   -> path of the HTML file

ITEMS are the results of the tools, in the order of the report: {'tool', 'args', 'result'} with the arguments of the
call and its answer (the dictionary of the MCP server or of monitoreo.services), and optionally 'image' (a PNG file
or its data as a data: URL) when the answer does not name its chart or preview, and 'table': False to leave out its
table of values. By default it has everything: each result with its chart or map, its table of values and how it was
computed, and a section of the data and methods of all of them (methods=False leaves it out). Everything in the report
comes from
them and from the catalog: it has no text written by a language model, nor an interpretation of the results. The
charts, maps and logos are embedded in the file, so it can be moved, sent and opened without connection; long tables
go to an annex at the end. It ends with the references of the results (monitoreo.references: those of their variables,
data and methods, of Google Earth Engine and of MonitorEO), numbered, each result with the numbers of its own, and the
credits that the terms of use of the data ask for. The texts are in English, as those of the viewer of results
(monitoreo.publish), or in Spanish with lang='es' (monitoreo.report_es translates those of the facts and the tables; the
references, the credits and the code stay as they are).
"""

import base64
import datetime as dt
import html
import importlib
import math
import os
import re
import urllib.request

from . import __version__, about, areas, assets, catalog, composite, coverage, fire, maps, perimeters, references, sensors, services, tides
from . import variable as variables
from .publish import MONTHS, PARTS, SENSORS, STEPS, _colours, _var, burn_index, data_unit, _default_title, filtered, \
	fire_variable, is_static, period_text, python_call, season_text, slug, unit_text, used_args
from .publish import catalog_entry as publish_entry

FOLDER = os.path.join(os.path.expanduser(os.environ.get('MONITOREO_OUTPUT') or '~/MonitorEO'), 'informes')
MAX_ROWS = 40  # longer tables go to the annex
MAX_GIF = 10 * 2 ** 20  # an animation (GIF) up to this size goes into the report; a bigger one, as its last frame

TITLES = {'region_stats': 'Statistics of {var}, {period}{season}', 'map_layer': 'Map of {var}, {period}{season}',
          'rgb_map': 'True colour of the images of {var}, {period}{season}',
          'download_rgb': 'True colour of the images of {var}, {period}{season} (GeoTIFF)',
          'trend_map': 'Map of the trend of {var}, {period}{season}',
          'compare_map': 'Map of the difference of {var}: {other} minus {period}{season}',
          'timelapse': 'Animation of {var}, {period}{season}', 'map_figure': 'Figure of the map of {var}, {period}{season}'}

METHODS = {
	'time_series': 'For each time step, the temporal metric of the images of the step on each pixel and, over the '
	               'region, the spatial statistic of those values.',
	'image_count': 'For each time step, the images of the step over the region, and on each pixel the images with a '
	               'valid value after the pixel filters (their count): over the region, the mean of that count on the '
	               'pixels with at least one, and the fraction of the pixels of the region with at least one.',
	'recovery_metrics': 'The time series of the affected area (and of the control, and of their difference), its gaps '
	                    'filled by linear interpolation, decomposed with a robust STL (Cleveland et al. 1990); on the '
	                    'deseasonalized series and its trend, the metrics of Marcos et al. (2023): the reference (median '
	                    '± MAD of the years before the event), S95 or impact (the extreme of the first '
	                    'year, its percentile 5 in a drop and 95 in a rise, minus the median: negative, a decrease), the '
	                    'minimum effect (the mildest one of that year), the times DIT, RRT and RET, the share '
	                    'recovered, the standardized anomalies after the event and the Mann-Kendall test and Sen slope '
	                    'of the yearly means before and after it.',
	'time_series_profile': 'For each time step, the temporal metric of the images of the step on each pixel and, over '
	                       'the region, the spatial statistic of those values; then, for each step of the year (each '
	                       'month, 16-day period or calendar day), the metric between the years of its values in the '
	                       'years of the period (the seasonal profile), drawn at the median day of the year of the step.',
	'region_stats': 'The temporal metric of the images of the period on each pixel and its statistics over the region.',
	'map_layer': 'The temporal metric of the images of the period on each pixel.',
	'trend_table': 'For each part of the year, its value in each year (the spatial statistic of the temporal metric) '
	               "and the trend of those values over the years: Mann-Kendall test (τ, Z and p-value; Trend test "
	               "says if it is corrected for the autocorrelation of the yearly values) and Sen's slope (change per "
	               'year). Between 2 to 4 regions (a place and its control), whether their trends differ: the same test and slope '
	               'of the difference of their values in each year, with the p-values corrected for the number of pairs (Holm 1979).',
	'trend_table_zones': 'For each part of the year, the value of each zone of each feature in each year (the spatial '
	                     'statistic of the temporal metric over the pixels of the zone, the same ones every year) and its '
	                     "trend over the years: Mann-Kendall test (τ, Z and p-value; Trend test says if it is corrected for "
	                     "the autocorrelation of the yearly values) and Sen's slope (change per year). Whether the trend "
	                     'differs between zones: the same test and slope of the difference between each pair of zones in '
	                     'each year, with the p-values corrected for the number of pairs (Holm 1979), without the zones under 1 % of the '
	                     'area or 30 pixels of their map. A significant trend '
	                     'in one zone and not in another is not evidence of a difference (Gelman & Stern 2006).',
	'trend_map': "The trend computed on each pixel: Mann-Kendall test (see Trend test) and Sen's slope (change per "
	             'year).',
	'compare_series': 'For each part of the year, the mean of its values in the years of each period, their standard '
	                  'deviation between those years and the difference between both means (other period minus reference '
	                  'period).',
	'compare_map': 'On each pixel, the temporal metric of the other period minus that of the reference period.',
	'anomalies': 'For each time step, the temporal metric of its images on each pixel and, over the region, the spatial '
	             'statistic of those values; then the standardized anomaly (z) of each step: its value minus the mean of '
	             'the same part of the year in the years of the reference period, divided by their standard deviation; '
	             'and the episodes, consecutive steps with |z| at or above the threshold of the same sign.',
	'download_image': 'The temporal metric of the images of the period on each pixel, in a GeoTIFF (float32, NoData '
	                  '-9999).',
	'rgb_map': 'The true colour of the images of the variable: the temporal metric of their red, green and blue surface '
	           'reflectance on each pixel (median, mean and percentiles band by band; maximum and minimum, the colours '
	           'of the image where the variable is highest or lowest), on the same pixels as the variable, with the '
	           'three bands stretched together between the same minimum and maximum (Colours): by default the lowest '
	           'percentile 2 and the highest percentile 98 of the bands over the region (0 to 0.3 if they are not '
	           'computed); the maps of the dates of a result take the range of its first true colour, so that they '
	           'can be compared.',
	'download_rgb': 'The true colour of the images of the variable: the temporal metric of their red, green and blue '
	                'surface reflectance on each pixel (median, mean and percentiles band by band; maximum and minimum, '
	                'the colours of the image where the variable is highest or lowest), on the same pixels as the '
	                'variable, in a GeoTIFF with the bands red, green and blue (float32 reflectance, NoData -9999).',
	'download_trend': "The trend computed on each pixel (Mann-Kendall test, see Trend test, and Sen's slope, change "
	                  'per year), in a GeoTIFF with a band per result (NoData -9999).',
	'download_comparison': 'On each pixel, the temporal metric of the other period minus that of the reference '
	                       'period, in a GeoTIFF with the bands difference, reference and other (NoData -9999).',
	'download_variables': 'Each variable of the recipe, with its metrics, in a GeoTIFF per variable on aligned grids '
	                      'of the study area and, if the recipe asks for it, of its ecoregions.',
	'burn_severity': 'dNBR: NBR of the period before the fire minus NBR of the period after it, with the severity '
	                 'classes of the USGS (Key and Benson, 2006), with the NBR of the bands B8A and B12 of Sentinel-2 '
	                 '(NIR and SWIR2 of Landsat). Burned area: dNBR ≥ 0.1.',
	'timelapse': 'An animation (a timelapse, as those of geemap): a frame per time step, each the temporal metric of '
	             'the images of the step on each pixel, coloured with the same colour ramp in every frame (Colours) so '
	             'that they can be compared, with its date; the pixels of the region without data in a step are light '
	             'grey.',
	'area_by_class_landcover': 'The true area of each pixel (ee.Image.pixelArea) summed by class of the land cover map '
	                           'over each feature, as the zonal statistics by group of geemap; % of the area with a '
	                           'class (the pixels without data are not counted). Each class of the map with its broad '
	                           'land cover (that of the land cover masks).',
	'transect': 'The line cut in segments of the same length, and the mean of the map of the variable (the temporal '
	            'metric of the images of the period on each pixel) and of the elevation (Copernicus DEM) over the pixels '
	            'that each segment crosses (within half a pixel of it), as the transects of geemap.',
	'map_figure': 'The temporal metric of the images of the period on each pixel, in a figure for reports and papers '
	              '(as the maps of cartoee of geemap): the map of Earth Engine in geographic coordinates with a grid of '
	              'longitudes and latitudes, a scale bar and a north arrow at its mean latitude, its colour ramp with '
	              'its unit and the credits of the data.',
	'region_stats_zones': 'The temporal metric of the images of the period on each pixel and its statistics over each '
	                      'zone of each feature: the classes of the variable of the zones (its map over the same '
	                      'period, or a fixed layer) cut at its breaks, as the zonal statistics by group of geemap.',
	'region_stats_class_zones': 'The temporal metric of the images of the period on each pixel (its value, for a fixed '
	                            'layer) and its statistics over each zone of each feature: each class of the categorical '
	                            'layer of the zones (its polygons rasterized at the pixel of the result, the majority '
	                            'class on bigger pixels), as the zonal statistics by group of geemap.',
	'region_stats_landcover_zones': 'The temporal metric of the images of the period on each pixel (its value, for a '
	                                'fixed layer) and its statistics over each zone of each feature: the pixels of each '
	                                'broad land cover of the land cover map of the zones (on pixels more than twice as '
	                                'big as those of the map, the most frequent one of each pixel, so a pixel may mix '
	                                'several), as the zonal statistics by group of geemap.',
	'region_stats_categorical_zones': 'The class of each pixel of the categorical layer (its code, never interpolated '
	                                  'nor averaged) and the majority class (mode) of its pixels over each zone of each '
	                                  'feature (each class of a categorical layer, or a variable cut at its breaks), as '
	                                  'the zonal statistics by group of geemap.',
	'area_by_class_transitions': 'The pair of classes of each pixel (its class of the land cover map in the first year '
	                             'and in the other) and the true area of each pixel summed by pair over each feature, as '
	                             'the Sankey diagrams of land cover change of geemap; % of the area with a class in both '
	                             'years. Unchanged: the same class in both years. The diagram joins the classes by '
	                             'broad land cover.',
	'area_by_class_breaks': 'The map of the variable (the temporal metric of the images of the period on each pixel) cut '
	                        'at the breaks (a value equal to a break goes to the class above it), and the true area of '
	                        'each pixel summed by class over each feature; % of the area with values.',
	'area_by_class_steps': 'The map of the variable in each step (the temporal metric of the images of each year, season, month or '
	                       '16 days on each pixel) cut at the breaks, the same in every step (a value equal to a break goes to the '
	                       'class above it), and the true area of each pixel summed by class over each feature; % of the area with '
	                       'values in the step. The pixels without data are of no class, so the hectares of a step with many of them '
	                       'are too low: the steps that see less than 0.8 of what the best one sees, or few of its days, and the incomplete ones, are '
	                       'marked and left out of the first, lowest, highest and last ones. By years, with 10 of them or more, the trend of the '
	                       "hectares of each class: Sen's slope and the Mann-Kendall test, and MK-AR1 if each year depends on the one before.",
	'area_by_class_trend': "The trend on each pixel (Mann-Kendall test, see Trend test, and Sen's slope of the yearly "
	                       'values) in three classes: significant decrease (p-value below alpha, or at most the threshold of the false '
	                       'discovery rate, slope below 0), no significant trend, '
	                       'and significant increase; the true area of each pixel summed by class over each feature; % '
	                       'of the area with a trend (2 years or more with data).',
	'static': 'A fixed layer, without dates: its value on each pixel (no period, temporal metric or pixel filters).',
	'categorical': 'A categorical fixed layer, without dates: the class of each pixel (its code), the polygons of the '
	               'dataset rasterized at the pixel of the result (the ECO_ID of the polygon of each pixel, and the '
	               'biome from it with the table of classes) and, on pixels more than twice as big as its nominal pixel, '
	               'the majority class (mode) of its pixels; class codes are never interpolated nor averaged (no period, '
	               'temporal metric or pixel filters).',
	'region_stats_categorical': 'The class of each pixel of a categorical layer (its code) and, over the region, the '
	                            'majority class (mode: the class of most of its pixels), with the number of pixels.',
	'area_by_class_classes': 'The classes of a categorical layer (the polygons of the dataset rasterized at its nominal '
	                         'pixel, without the majority class of bigger pixels) and the true area of each pixel summed '
	                         'by class over each feature, as the zonal statistics by group of geemap; the classes with '
	                         'area in some feature; % of the area with a class. The ecoregions, also by biome.',
	'burn_severity_rbr': 'RBR (Relativized Burn Ratio, Parks et al., 2014): dNBR / (NBR before + 1.001), with the NBR '
	                     'of the bands B8A and B12 of Sentinel-2 (NIR and SWIR2 of Landsat), as Silva-Cardoza et al. '
	                     '(2022), without phenological correction and without the factor 1000 of the articles. A '
	                     'continuous index, without classes.',
	'burn_severity_rdnbr': 'RdNBR (relative dNBR, Miller and Thode, 2007): dNBR / sqrt(|NBR before|), with |NBR before| '
	                       'at least 0.001 (Howe et al., 2022), with the NBR of the bands B8A and B12 of Sentinel-2 (NIR '
	                       'and SWIR2 of Landsat; bands 2 and 7 of the daily surface reflectance of MODIS), on the scale '
	                       'of the dNBR, without the factor 1000 of the article (0.641 here is 641 there), and without '
	                       'its offset (the dNBR of an unburned area outside the fire) unless an offset region gives it '
	                       '(see Offset of the dNBR). Severity classes of the '
	                       'article (its Table 4): ' + '; '.join(fire.class_label(c) for c in fire.legend('RdNBR')) +
	                       f'. Changed area: RdNBR ≥ {fire.RDNBR_BURNED:g} (low to high severity). The classes were '
	                       'calibrated with Landsat TM (30 m) and field plots of 14 fires of the Sierra Nevada of '
	                       'California, mostly in conifer and live oak forests (also pinyon pine and sagebrush), with the '
	                       'composite burn index (CBI) measured in the field one year after the fire: the period '
	                       'after should be about one year after the fire, in the same season as the period before. With '
	                       'MODIS (500 m), mixed pixels make the RdNBR less extreme, and its classes approximate. '
	                       'Unchanged is not unburned: one year after the fire, the area was indistinguishable from '
	                       'before it.',
}

FILTERS = {'clouds': 'clouds', 'water': 'water', 'snow': 'snow', 'aerosols': 'aerosols'}
STATS = {'mean': 'mean', 'median': 'median', 'min': 'minimum', 'max': 'maximum', 'std': 'standard deviation',
         'cv': 'coefficient of variation (%)', 'sum': 'sum', 'count': 'count', 'mode': 'mode',
         'days': 'snow cover days', 'melt': 'snow melt-out day'}

# the table of each tool: its key in the answer (the first one found), and its columns (key, label); in the labels,
# {u} is the unit of the variable and {uy} that unit per year
# where the trend changes within the period (trends.slope_change): only in the tables with a change
TREND_CHANGE = [('change_year', 'Changes about'), ('slope_until', "Sen's slope until then{uy}"), ('p_until', 'p-value until then'),
                ('slope_since', "Sen's slope since then{uy}"), ('p_since', 'p-value since then'), ('step_year', 'Or a step in')]

# the trend with the other metric of each year (trends.metric_columns): only in the tables that have it
TREND_METRIC = [('other_metric', 'Other metric'), ('slope_other', "Sen's slope with it{uy}"), ('p_other', 'p-value with it')]

TABLES = {
	'time_series': (('rows',), [('region', 'Region'), ('date', 'Date'), ('value', 'Value{u}'),
	                            ('n_images', 'Images'), ('n_pixels', 'Valid pixels')]),
	'image_count': (('rows',), [('region', 'Region'), ('date', 'Date'), ('n_images', 'Images'),
	                            ('observations', 'Valid observations per pixel with data'),
	                            ('observations_all', 'Valid observations per pixel of the region'), ('coverage', 'Coverage'),
	                            ('n_pixels', 'Valid pixels')]),
	'anomalies': (('rows',), [('region', 'Region'), ('date', 'Date'), ('value', 'Value{u}'),
	                           ('reference_mean', 'Reference mean{u}'), ('reference_std', 'Reference std. dev.'),
	                           ('z', 'z'), ('p_value', 'p')]),
	'anomalies_episodes': (('episodes',), [('region', 'Region'), ('start', 'Start'), ('end', 'End'), ('steps', 'Steps'),
	                                       ('peak', 'Peak (z)'), ('intensity', 'Intensity (sum of z)'),
	                                       ('mean_z', 'Mean z')]),
	'recovery_metrics': (('rows',), [('series', 'Series'), ('region', 'Region'), ('direction', 'Change'),
	                                  ('n_reference', 'Years (reference)'), ('S95', 'S95{u}'), ('minimum_effect', 'Minimum effect{u}'),
	                                  ('impact_pct', 'Impact (%)'),
	                                  ('impact_mad', 'Impact (MAD)'), ('DIT_years', 'DIT (years)'),
	                                  ('RRT_years', 'RRT (years)'), ('RET_years', 'RET (years)'),
	                                  ('recovered_pct', 'Recovered (%)')]),
	# the seasonal profile of time_series with doy and interannual or other_variable (see is_profile)
	'time_series_profile': (('profile',), [('region', 'Region'), ('variable', 'Variable'), ('label', 'Step of the year'),
	                                       ('doy', 'Day of the year'), ('value', 'Value{u}'), ('unit', 'Unit'),
	                                       ('n_years', 'Years')]),
	'trend_table': (('trends', 'rows'), [('region', 'Region'), ('label', 'Part of the year'), ('n', 'Years'),
	                                     ('slope', "Sen's slope{uy}"), ('tau', "Kendall's τ"),
	                                     ('p_value', 'p-value'), ('significant', 'Significant'),
	                                     ('p_ar1', 'p-value (MK-AR1)'), ('phi', 'φ'), *TREND_METRIC, *TREND_CHANGE]),
	# trend_table with zones: the trend of each zone, and of the difference between each pair of them
	'trend_table_zones': (('trends', 'rows'), [('region', 'Region'), ('zone_label', 'Zone'), ('zone_ha', 'Area (ha)'),
	                                           ('label', 'Part of the year'), ('n', 'Years'), ('slope', "Sen's slope{uy}"), ('tau', "Kendall's τ"),
	                                           ('p_value', 'p-value'), ('significant', 'Significant'),
	                                           ('p_ar1', 'p-value (MK-AR1)'), ('phi', 'φ'), *TREND_METRIC, *TREND_CHANGE]),
	'region_differences': (('region_differences',), [('region', 'Region'), ('other_region', 'Other region'),
	                                                 ('label', 'Part of the year'), ('n', 'Years'),
	                                                 ('slope', "Sen's slope of the difference{uy}"), ('p_value', 'p-value'),
	                                                 ('p_adjusted', 'Holm-corrected p-value'),
	                                                 ('significant', 'Significant difference'),
	                                                 ('p_ar1_adjusted', 'Holm-corrected p-value (MK-AR1)')]),
	'zone_differences': (('zone_differences',), [('region', 'Region'), ('label', 'Part of the year'), ('zone_label', 'Zone'),
	                                             ('other_zone_label', 'Other zone'), ('n', 'Years'),
	                                             ('slope', "Sen's slope of the difference{uy}"), ('p_value', 'p-value'),
	                                             ('p_adjusted', 'Holm-corrected p-value'),
	                                             ('significant', 'Significant difference'),
	                                             ('p_ar1_adjusted', 'Holm-corrected p-value (MK-AR1)')]),
	'compare_series': (('comparison', 'profile'), [('region', 'Region'), ('label', 'Part of the year'),
	                                               ('reference', 'Reference period{u}'), ('other', 'Other period{u}'),
	                                               ('difference', 'Difference{u}'),
	                                               ('std_reference', 'Std. dev. between years (reference)'),
	                                               ('std_other', 'Std. dev. between years (other)'),
	                                               ('n_reference', 'Years (reference)'),
	                                               ('n_other', 'Years (other)'),
	                                               ('coverage_reference', 'Coverage (reference)'),
	                                               ('coverage_other', 'Coverage (other)')]),
	'region_stats': (('rows',), [('region', 'Region'), ('mean', 'Mean{u}'), ('median', 'Median'), ('std', 'Std. dev.'),
	                           ('cv', 'CV (%)'), ('min', 'Min.'), ('p5', 'P5'), ('p10', 'P10'), ('p25', 'P25'),
	                           ('p50', 'Median'), ('p75', 'P75'), ('p90', 'P90'), ('p95', 'P95'), ('max', 'Max.'),
	                           ('n_pixels', 'Pixels'), ('coverage', 'Coverage')]),
	'download_variables': (('files',), [('file', 'File'), ('images', 'Images'), ('pixel_filters', 'Discarded pixels')]),
	'area_by_class': (('rows',), [('region', 'Region'), ('date', 'Date'), ('label', 'Class'), ('group_label', 'Biome'),
	                              ('landcover', 'Land cover'),
	                              ('value_from', 'From{u}'), ('value_to', 'To{u}'), ('ha', 'Hectares'),
	                              ('percent', '% of the area with classes'), ('coverage', 'Coverage'),
	                              ('no_data_ha', 'Hectares without data'), ('by_chance_ha', 'Hectares expected by chance')]),
	'transect': (('rows',), [('distance_m', 'Distance (m)'), ('value', 'Value{u}'), ('elevation', 'Elevation (m)'),
	                         ('lon', 'Longitude'), ('lat', 'Latitude')]),
	'area_by_class_transitions': (('rows',), [('region', 'Region'), ('from_label', 'From'), ('to_label', 'To'),
	                                          ('ha', 'Hectares'), ('percent', '% of the area with classes')]),
	'breaks_map': (('starts',), [('years', 'First year of the change'), ('ha', 'Hectares'), ('pixels', 'Pixels'),
	                             ('abrupt_ha', 'Abrupt, 3 years at most (ha)'), ('gradual_ha', 'Gradual, more than 3 years (ha)'),
	                             ('from_first_ha', 'Start not seen (ha)')]),
	'burn_severity': (('classes', 'stats'), [('region', 'Region'), ('label', 'Severity class'), ('dnbr_min', 'dNBR from'),
	                                          ('dnbr_max', 'dNBR to'), ('rdnbr_min', 'RdNBR from'),
	                                          ('rdnbr_max', 'RdNBR to'), ('mean', 'RBR mean'), ('median', 'RBR median'),
	                                          ('std', 'RBR std. dev.'), ('cv', 'RBR CV (%)'),
	                                          ('p10', 'RBR percentile 10'), ('p90', 'RBR percentile 90'),
	                                          ('min', 'RBR minimum'), ('max', 'RBR maximum'), ('ha', 'Hectares'),
	                                          ('no_data_ha', 'Hectares without data'), ('no_data_percent', '% without data')]),
}

CSS = """
:root { --ink: #1d2327; --muted: #5b6770; --line: #d5dbe0; --accent: #2f6b3f; --soft: #f3f6f4; }
* { box-sizing: border-box; }
body { margin: 0; background: #fff; color: var(--ink); font: 15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto,
       sans-serif; }
main { max-width: 860px; margin: 0 auto; padding: 24px 16px 48px; }
header.top { display: flex; align-items: center; gap: 16px; border-bottom: 2px solid var(--accent);
             padding-bottom: 12px; }
header.top img { height: 56px; }
h1 { font-size: 1.6em; line-height: 1.25; margin: 18px 0 6px; }
h2 { font-size: 1.2em; margin: 0 0 8px; color: var(--accent); break-after: avoid; }
h3 { font-size: 1em; margin: 14px 0 6px; break-after: avoid; }
.meta, .note, figcaption { color: var(--muted); font-size: .9em; }
.question { background: var(--soft); border-left: 4px solid var(--accent); padding: 8px 12px; margin: 12px 0; }
section.result { border-top: 1px solid var(--line); padding-top: 18px; margin-top: 22px; }
dl { display: grid; grid-template-columns: max-content 1fr; gap: 2px 14px; margin: 8px 0; font-size: .92em; }
dt { color: var(--muted); }
dd { margin: 0; }
figure { margin: 12px 0; break-inside: avoid; }
figure img { max-width: 100%; border: 1px solid var(--line); }
table { border-collapse: collapse; width: 100%; font-size: .85em; margin: 8px 0; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
th, td { border-bottom: 1px solid var(--line); padding: 3px 6px; text-align: right; }
th { background: var(--soft); }
th:first-child, td:first-child, td.text { text-align: left; }
.legend { display: flex; align-items: center; gap: 8px; font-size: .85em; }
.legend .bar { height: 12px; width: 220px; border: 1px solid var(--line); display: flex; }
.legend .bar i { margin: auto; padding: 0 3px; background: #fff; color: #222; font: 9px/11px sans-serif; }
.legend.classes { flex-wrap: wrap; gap: 4px 14px; }
.legend .class { display: inline-flex; align-items: center; gap: 5px; }
.legend .how { opacity: .75; }
.legend .swatch { width: 14px; height: 14px; border: 1px solid var(--line); flex: none;
                  -webkit-print-color-adjust: exact; print-color-adjust: exact; }
code { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: .8em; word-break: break-all;
       display: block; background: var(--soft); padding: 6px 8px; }
footer { border-top: 2px solid var(--accent); margin-top: 32px; padding-top: 12px; font-size: .85em; }
footer .logos { display: flex; flex-wrap: wrap; gap: 18px; align-items: center; margin-top: 10px; }
footer .logos img { height: 44px; }
ol.references { padding-left: 2.2em; font-size: .88em; }
ol.references li { margin: 3px 0; break-inside: avoid; }
a { color: var(--accent); word-break: break-word; }
.print { position: fixed; right: 16px; bottom: 16px; background: var(--accent); color: #fff; border: 0;
         border-radius: 6px; padding: 10px 14px; font: inherit; cursor: pointer; }
.hint { font-size: .85em; color: var(--muted); background: var(--soft); padding: 8px 12px; border-radius: 6px; }
@page { size: A4; margin: 16mm 14mm 18mm; }
@media print {
  body { font-size: 10pt; }
  main { max-width: none; padding: 0; }
  .noprint { display: none !important; }
  section.result { break-before: auto; }
  .annex { break-before: page; }
}
"""


def _spanish(lang):
	"""The translations of the report (monitoreo.report_es) in the language LANG: None in English."""
	if lang not in ('en', 'es'):
		raise ValueError(f"the language of a report is 'en' (English) or 'es' (Spanish), not {lang!r}")
	if lang == 'en':
		return None
	# by its name: the QGIS plugin has report.py but not this module, which only the assistant asks for
	return importlib.import_module(f'{__package__}.report_es')


def _words(es):
	"""The function that gives the fixed texts of the report in its language: ES is that of _spanish."""
	return es.text if es else lambda text: text


PRINT_HINT = ('To save it as a PDF, with no printer: <b>Print or save as PDF</b> and, as the destination, <b>Save as PDF</b> '
              '(<b>Save to PDF</b> in Firefox; in Safari, the menu <b>PDF</b> at the bottom of the dialog). Turn off '
              '“Headers and footers” in the options of the print dialog.')
# the analyses that leave out the steps that see only part of their region (coverage.seen_in_part)
COVERED = ('anomalies', 'trend_table', 'compare_series', 'recovery_metrics')
NO_INTERPRETATION = ('This report gathers the results of the computations and how they were obtained, without interpreting '
                     'them. Their interpretation is up to technical staff.')
FROM_DATA = ('from the data named below. Each result below repeats how it was computed, with its references (at the end) and '
             'the code to reproduce it in Python.')


def write(items, path=None, title=None, question=None, project=None, names=None, date=None, shared=False,
          methods=True, lang='en'):
	"""Write the report of ITEMS (see the module) to PATH (default: a file in ~/MonitorEO/informes named after the
	title and the time). QUESTION is that of the user, PROJECT the Google Cloud project that computed the results (or
	SHARED: the shared account of MonitorEO), NAMES the names of the protected areas by their WDPA ID and METHODS
	whether it has the section of the data and methods. LANG is the language of its texts, 'en' or 'es' (the title and the
	question stay as given). Returns the path."""
	title = title or _words(_spanish(lang))('MonitorEO report')
	if not path:
		os.makedirs(FOLDER, exist_ok=True)
		path = os.path.join(FOLDER, f'{slug(title)[:60] or "report"}_{dt.datetime.now():%Y%m%d-%H%M%S}.html')
	text = html_report(items, title, question, project, names, date, shared, methods, lang)
	with open(path, 'w', encoding='utf-8') as f:
		f.write(text)
	return path


TITLE_PLACES = 3  # places (and variables) that a short title names; the others are counted


def _title_places(region, names, layers):
	"""The names alone of the places of REGION for a short title («El Ejido», not «El Ejido (Almería), municipality of Spain (IGN)»):
	none of an outline, a point or a code without a name of its own. With within, «Name (the place it is within)», or that
	place if the region has no name. NAMES: those the assistant found; LAYERS: {file: name}."""
	from . import municipalities, seas
	given = areas.given_names(region)
	if given:
		out = [g for g in given if g.lower() not in ('affected', 'control')]  # their part in the recovery, not a place
	elif 'wdpa_id' in region:
		out = [names.get(str(i)) for i in _codes(region['wdpa_id'])]
	elif 'wdpa_name' in region:
		out = _codes(region['wdpa_name'])
	elif 'ecoregion_id' in region:
		out = [areas.ecoregion_name(i) for i in _codes(region['ecoregion_id'])]
	elif 'biome_id' in region:
		out = [areas.biome_name(i) for i in _codes(region['biome_id'])]
	elif 'country' in region:
		out = [names.get(f'country:{str(c).upper()}', str(c).upper()) for c in _codes(region['country'])]
	elif 'admin1' in region or 'admin2' in region:  # «Almería, Andalucía, Spain»
		level = 'admin1' if 'admin1' in region else 'admin2'
		out = [str(names.get(f'{level}:{c}') or '').split(', ')[0] for c in _codes(region[level])]
	elif 'admin3' in region:
		codes = [str(c).strip().zfill(5) for c in _codes(region['admin3'])]
		out = [names.get(f'admin3:{c}') or municipalities.label(c) for c in codes]
	elif 'sea' in region:
		out = [names.get(f'sea:{c}') or seas.name_of(c) for c in _sea_codes(region['sea'])]
	elif region.get('ems') is not None:
		out = [str(region['ems']).upper()]
	elif region.get('effis_id') is not None:
		out = [f'EFFIS {c}' for c in _codes(region['effis_id'])]
	elif region.get('file') is not None:
		path = str(region['file'])
		out = [layers.get(path) or os.path.splitext(os.path.basename(path))[0]]
	else:
		out = []
	out = [x for x in (str(n or '').split(' (')[0].strip() for n in out) if x]
	if isinstance(region.get('within'), dict):
		within = _title_places(region['within'], names, layers)
		out = [f"{x} ({', '.join(within)})" for x in out] if out and within else out or within
	return out


def _title_list(names, lang, more):
	"""NAMES in words, «A, B and C»; of more than TITLE_PLACES, the first ones and how many MORE (its plural)."""
	es, left = lang == 'es', len(names) - TITLE_PLACES
	if left > 0:
		names = [*names[:TITLE_PLACES - 1], f'{left + 1} {more} más' if es else f'{left + 1} more {more}']
	if len(names) < 2:
		return ''.join(names)
	join = 'and' if not es else 'e' if re.match(r'h?[ií](?![aeou])', names[-1], re.I) else 'y'
	return f"{', '.join(names[:-1])} {join} {names[-1]}"


def short_title(items, names=None, lang='en', layers=()):
	"""A short title for the report of ITEMS, from their calls: the variables, the places and the years, «Albedo, El Ejido and
	Tabernas, 1985-2026» (see write). LAYERS: [(file, name)] of the layers of the user."""
	es, layers = lang == 'es', dict(layers)
	variables, places, years = [], [], []
	for item in items:
		args = item.get('args') or {}
		name = args.get('variable') or (fire_variable(args) if item.get('tool') == 'burn_severity' else None)
		if name:
			entry = publish_entry(name, args.get('sensor')) or {}
			full = entry.get('vname') if es else entry.get('vname_en')
			index = entry.get('index') or str(name)
			variables.append(index if not full or len(full) > 30 or '(' in full else
			                 ' '.join([full.split()[0], *(w.lower() if w.istitle() else w for w in full.split()[1:])]))
		elif args.get('landcover'):
			variables.append('Usos del suelo' if es else 'Land cover')
		region = args.get('region') if isinstance(args.get('region'), dict) else args.get('area')
		if isinstance(region, dict):
			places += _title_places(region, names or {}, layers)
		years += [int(str(args[k])[:4]) for k in ('start', 'end', 'other_start', 'other_end', 'year', 'other_year')
		          if re.match(r'\d{4}', str(args.get(k) or ''))]
	variables, places = list(dict.fromkeys(variables)), list(dict.fromkeys(places))
	out = [_title_list(variables, lang, 'variables'), _title_list(places, lang, 'zonas' if es else 'areas'),
	       '' if not years else str(min(years)) if min(years) == max(years) else f'{min(years)}-{max(years)}']
	return ', '.join(x for x in out if x) or _words(_spanish(lang))('MonitorEO report')


def html_report(items, title, question=None, project=None, names=None, date=None, shared=False, methods=True,
                lang='en'):
	"""The HTML of the report (see write)."""
	es = _spanish(lang)
	t = _words(es)
	date = date or dt.date.today()
	a = services.about(lang)
	logos = [_data_url(p) for p in a['logos']]
	annex = []
	refs, credits, numbers = references.of_items(items, date)
	sections = [_item(item, i + 1, names or {}, annex, numbers[i], es) for i, item in enumerate(items)]
	out = [f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">',
	       '<meta name="viewport" content="width=device-width, initial-scale=1">',
	       f'<title>{_e(title)}</title><style>{CSS}</style></head><body><main>',
	       f'<header class="top"><img src="{logos[0]}" alt="MonitorEO-OBSNEV"><div><b>MonitorEO-OBSNEV</b><br>'
	       f'<span class="meta">{t("Sierra Nevada Global Change Observatory · University of Granada")}</span></div>'
	       '</header>',
	       '<p class="hint noprint">' + t(PRINT_HINT) + '</p>',
	       f'<h1>{_e(title)}</h1>',
	       f'<p class="meta">{es.long_date(date) if es else _long_date(date)} · {len(items)} '
	       + t('result' if len(items) == 1 else 'results')
	       + (f' · {t("computed in Google Earth Engine with the project")} {_e(project)}' if project else
	          f' · {t("computed in Google Earth Engine with the shared account of MonitorEO")}' if shared else '') + '</p>']
	if question:
		out.append(f'<div class="question"><b>{t("Question:")}</b> {_e(question)}</div>')
	out.append(f'<p class="note">{t(NO_INTERPRETATION)}</p>')
	disclaimer = about.DISCLAIMER_TITLE['es' if es else 'en']
	out.append(f'<p class="note disclaimer"><b>{disclaimer}:</b> {_e(a["disclaimer"])} '
	           f'<a href="{_e(a["limitations"])}">{_e(a["limitations"])}</a></p>')
	if methods:
		out.append(methods_section(items, names or {}, project, shared, lang))
	out += sections
	if refs:
		out.append(f'<section class="result"><h2>{t("References")}</h2><ol class="references">' + ''.join(
			f'<li>{_e(r["citation"])}' + (f' <a href="{_e(r["url"])}">{_e(r["url"])}</a>' if r.get('url') else '')
			+ '</li>' for r in refs) + '</ol>'
			+ (f'<p class="note">{"<br>".join(_e(c) for c in credits)}</p>' if credits else '') + '</section>')
	if annex:
		out.append(f'<section class="annex"><h2>{t("Annex: full tables")}</h2>' + ''.join(annex) + '</section>')
	out.append(f'<footer><p><b>{t("How to cite MonitorEO:")}</b> {_e(a["citation"])}</p>'
	           f'<p>{_e(a["acknowledgements"])}</p>'
	           f'<p class="meta">{t("Made with MonitorEO")} {_e(__version__)} · {t("Manual:")} {_e(a["manual"])}</p>'
	           '<div class="logos">' + ''.join(f'<img src="{u}" alt="">' for u in logos) + '</div></footer>')
	out.append(f'<button class="print noprint" onclick="window.print()">{t("Print or save as PDF")}</button>')
	out.append('</main></body></html>')
	return '\n'.join(out)


# what the section of the data and methods gathers of the facts of the results (item_facts), in this order
METHOD_FACTS = ('Variable', 'Variables', 'Sensor', 'Data', 'Data source', 'Pixels of the region',
                'Classes of the land cover map', 'Discarded pixels', 'Landsat 5 and 7 harmonized', 'Landsat 7', 'Topographic correction', 'Pixel size of the computation',
                'Minimum coverage', 'Common pixels', 'Step', 'Temporal metric', 'Temporal aggregation', 'Spatial statistic', 'Method',
                'Trend test', 'Years with data of each pixel', 'Significant if', 'Standardized anomaly', 'Offset of the dNBR', 'Control ring')


def methods_section(items, names=None, project=None, shared=False, lang='en'):
	"""The section of the data and methods of the report: where it was computed and, for each kind of fact of how
	the results were computed (METHOD_FACTS: variables, sensors, data, pixel filters, metrics, methods, tests), its
	different texts, each with the numbers of the results that it applies to. Only facts of the results (item_facts),
	no text of a language model. LANG is the language of its texts, 'en' or 'es'."""
	es = _spanish(lang)
	t = _words(es)
	found = {}  # {label: {text: [numbers of the results]}}, in the order of the results
	for n, item in enumerate(items, 1):
		args, result = item.get('args') or {}, item.get('result')
		facts = item_facts(item['tool'], args, result if isinstance(result, dict) else None, names or {})
		for label, text in facts:
			if label in METHOD_FACTS and text:
				said = es.fact(label, text, args, result, names)[1] if es else str(text)
				numbers = found.setdefault(label, {}).setdefault(said, [])
				if n not in numbers:
					numbers.append(n)
	where = (f' {t("with the project")} {_e(project)}' if project else f' {t("with the shared account of MonitorEO")}'
	         if shared else '')
	out = [f'<section class="result methods"><h2>{t("Data and methods")}</h2>',
	       f'<p>{t("The results were computed with MonitorEO in Google Earth Engine")}{where}, {t(FROM_DATA)}</p>']
	several = len(items) > 1
	rows = []
	for label in METHOD_FACTS:
		for text, numbers in (found.get(label) or {}).items():
			which = (f' ({t("results" if len(numbers) > 1 else "result")} {", ".join(map(str, numbers))})'
			         if several and len(numbers) < len(items) else '')
			rows.append(f'<dt>{_e(es.label(label) if es else label)}</dt><dd>{_e(text)}{which}</dd>')
	if rows:
		out.append('<dl>' + ''.join(rows) + '</dl>')
	out.append('</section>')
	return ''.join(out)


def item_references(tool, args, result=None, date=None):
	"""What to cite with a result: {'references', 'credits'} (see monitoreo.references.of_result)."""
	return references.of_result(tool, args, result, date)


# the same titles in Spanish: those that the page of the assistant and the reports in Spanish show
TITLES_ES = {'region_stats': 'Estadísticas de {var}, {period}{season}', 'map_layer': 'Mapa de {var}, {period}{season}',
             'rgb_map': 'Color verdadero de las imágenes de {var}, {period}{season}',
             'download_rgb': 'Color verdadero de las imágenes de {var}, {period}{season} (GeoTIFF)',
             'trend_map': 'Mapa de la tendencia de {var}, {period}{season}',
             'compare_map': 'Mapa de la diferencia de {var}: {other} menos {period}{season}',
             'timelapse': 'Animación de {var}, {period}{season}',
             'map_figure': 'Figura del mapa de {var}, {period}{season}'}


def item_title_es(tool, args):
	"""The title of item_title in Spanish, for the page of the assistant."""
	return filtered(_item_title(tool, args, lang='es'), args, 'es')


def _told_title(tool, args, lang='en'):
	"""The title of the results without one of their own until they are computed: the anomalies, against their reference,
	and the recovery after an event; None for the other tools."""
	es = lang == 'es'
	if tool not in ('anomalies', 'recovery_metrics', 'recovery_map', 'breaks_map') or not (args.get('start') and args.get('end')):
		return None
	var, season = _var(args), season_text(args.get('season'), lang)
	period = period_text(args['start'], args['end'], lang)
	if tool == 'breaks_map':
		return _breaks_title(args, var, period, season, lang)
	if tool == 'anomalies':
		step, ref = args.get('step') or 'monthly', args.get('reference')
		against = '' if not isinstance(ref, (list, tuple)) or len(ref) != 2 else \
			(', frente a ' if es else ' against ') + period_text(ref[0], ref[1], lang)
		each = {'daily': 'diarias', 'monthly': 'mensuales', 'annual': 'anuales'}.get(step, 'de 16 días')
		return (f'Anomalías estandarizadas (z) {each} de {var}, {period}{season}{against}' if es else
		        f'{STEPS.get(step, step).capitalize()} standardized anomalies (z) of {var}, {period}{season}{against}')
	event = f" {args['event']}" if args.get('event') else ''
	what = ('Mapa de la recuperación' if es else 'Map of the recovery') if tool == 'recovery_map' else \
		'Recuperación' if es else 'Recovery'
	return (f'{what} de {var} tras el evento{event}, {period}{season}' if es else
	        f'{what} of {var} after the event{event}, {period}{season}')


def _breaks_facts(args, result):
	"""The facts of a map of changes of LandTrendr (breaks_map): how it was computed, its filters and when they started."""
	from . import breaks
	sort, direction = args.get('sort') or 'greatest', args.get('direction') or 'decrease'
	filters = []
	if args.get('min_magnitude'):
		filters.append(f"at least {float(args['min_magnitude']):g} in the unit of the variable")
	if args.get('max_duration'):
		filters.append(f"{int(args['max_duration'])} year{'s' if int(args['max_duration']) > 1 else ''} at most")
	if args.get('change_years'):
		a, b = args['change_years']
		filters.append(f'started in {a}' if a == b else f'started from {a} to {b}')
	lt = result.get('landtrendr') or breaks.params(args.get('max_segments') or breaks.MAX_SEGMENTS, args.get(
		'recovery_threshold') or breaks.RECOVERY_THRESHOLD, args.get('pval_threshold') or breaks.PVAL_THRESHOLD)
	facts = [('Method', 'LandTrendr on each pixel: straight segments fitted to the value of each year, joined at '
	                    'vertices; a change is a segment, and starts the year after its vertex'),
	         ('Change of each pixel', f'the {sort} {direction}' + (f": {'; '.join(filters)}" if filters else '')),
	         ('LandTrendr', f"at most {lt['maxSegments']} segments, p-value {lt['pvalThreshold']:g} at most, recovery "
	                        f"threshold {lt['recoveryThreshold']:g}")]
	s = result.get('summary') or {}
	if s.get('starts') is not None:
		facts.append(('With a change', f"{breaks.amount(s, s['pixels'])}, {100 * s['pixels'] / (s.get('modelled') or 1):.0f} % "
		                               'of the pixels with a model'))
		for line in breaks.sentences(s):
			kind, rest = line.split(': ', 1)
			facts.append((kind[0].upper() + kind[1:], rest))
		if s.get('in_a_gap'):
			facts.append(('Year not known', f"{breaks.amount(s, s['in_a_gap'])} changed in a gap of the images: a year such "
			                                'as 2011-2013 is any of them (bands year and year_latest)'))
	return facts


def _breaks_title(args, var, period, season, lang):
	"""The title of a map of changes of LandTrendr before it is computed (as breaks.what, also in Spanish)."""
	from . import breaks
	sort, direction = args.get('sort') or 'greatest', args.get('direction') or 'decrease'
	most, years = args.get('max_duration'), args.get('change_years')
	if lang != 'es':
		return f'{breaks.what(sort, direction, most, years)} of {var} on each pixel (LandTrendr), {period}{season}'
	noun = {'decrease': 'descenso', 'increase': 'aumento'}.get(direction, direction)
	text = {'greatest': f'Mayor {noun}', 'fastest': f'{noun.capitalize()} más rápido',
	        'newest': f'{noun.capitalize()} más reciente'}.get(sort, noun)
	text += f' de {var} en cada píxel (LandTrendr), {period}{season}'
	if most:
		text += f", de {most} año{'s' if int(most) > 1 else ''} como mucho"
	if years:
		text += f", empezado en {years[0] if years[0] == years[-1] else f'{years[0]}-{years[-1]}'}"
	return text


def item_title(tool, args, result=None):
	"""The title in English of the result of a call, with its conditions (publish.filtered)."""
	args = used_args(tool, args, result)
	title = _item_title(tool, args, result)
	if title == tool or (result or {}).get('title') == title:  # that of the services has them
		return title
	return filtered(title, args)


def _item_title(tool, args, result=None, lang='en'):
	"""The title of item_title (or, with LANG 'es', of item_title_es), without the conditions of the call."""
	es = lang == 'es'
	titles = TITLES_ES if es else TITLES
	if tool == 'region_stats' and args.get('zones'):  # by bands of another variable
		return _default_title(tool, args, lang)
	if tool in ('compare_map', 'download_comparison') and args.get('z') and args.get('other_start'):
		v = _var(args) if not args.get('variable') else \
			f"{args.get('variable', '')} ({SENSORS.get(args.get('sensor'), args.get('sensor') or '')})"
		other, ref = period_text(args['other_start'], args['other_end'], lang), period_text(args['start'], args['end'], lang)
		line = '' if not args.get('detrend') else ' sin su tendencia' if es else ' without its trend'
		return ((f'Anomalía estandarizada (z) de {v}: {other} frente a {ref}' if es else
		         f'Standardized anomaly (z) of {v}: {other} against {ref}') + line + season_text(args.get('season'), lang)
		        + (' (GeoTIFF)' if tool == 'download_comparison' else ''))
	if tool in titles:
		v = _var(args) if not args.get('variable') else \
			f"{args.get('variable', '')} ({SENSORS.get(args.get('sensor'), args.get('sensor') or '')})"
		if tool in ('region_stats', 'map_layer', 'map_figure') and (is_static(args) or
		                                                           not (args.get('start') and args.get('end'))):
			return titles[tool].split(',')[0].format(var=v)  # elevation, slope: no period
		other = period_text(args['other_start'], args['other_end'], lang) if args.get('other_start') else ''
		return titles[tool].format(var=v, period=period_text(args['start'], args['end'], lang), other=other,
		                           season=season_text(args.get('season'), lang))
	if tool == 'time_series' and is_profile(args) and not es:
		return profile_title(args)
	if tool in ('time_series', 'trend_table', 'compare_series', 'burn_severity', 'download_image', 'download_trend',
	            'download_comparison', 'area_by_class', 'class_map', 'transect') or (tool == 'region_stats' and args.get('zones')):
		return _default_title(tool, args, lang) + (' (GeoTIFF)' if tool == 'download_image' else '')
	if tool == 'download_variables' and es:
		return f"Variables en GeoTIFF: {args.get('name', '')}" + (' (plan, sin descargar)' if args.get('dry_run') else '')
	if tool == 'download_variables':
		return f"Variables in GeoTIFF: {args.get('name', '')}" + (' (plan, not downloaded)' if args.get('dry_run') else '')
	return (result or {}).get('title') or _told_title(tool, args, lang) or tool


def is_profile(args):
	"""Whether a call of time_series with ARGS is the seasonal profile by day of the year (doy with interannual or
	other_variable: see services.time_series), not a line per year."""
	return bool(args.get('doy') and (args.get('interannual') or args.get('other_variable')))


def _interannual(args, result=None):
	"""The metric between the years of a profile by day of the year (that of its RESULT, or of its call: by default the
	median)."""
	return (result or {}).get('interannual') or args.get('interannual') or 'median'


def _other_args(args):
	"""The arguments of the variable of the right axis of a profile by day of the year (other_variable), as those of a
	variable."""
	return dict(args, variable=args.get('other_variable'), sensor=args.get('other_sensor') or args.get('sensor'),
	            collection=args.get('other_collection'), ref=None, image=None)


def profile_title(args):
	"""The title in English of a seasonal profile by day of the year (see is_profile), e.g. 'Monthly profile of NDSI
	(Sentinel-2) and NDVI (Sentinel-2) by day of the year, 2018-2024: median of the years'."""
	step = args.get('step') or 'monthly'
	names = _var(args) + (f" and {_var(_other_args(args))}" if args.get('other_variable') else '')
	period = period_text(args['start'], args['end']) if args.get('start') and args.get('end') else ''
	return (f'{STEPS.get(step, step).capitalize()} profile of {names} by day of the year'
	        + (f', {period}' if period else '') + season_text(args.get('season'))
	        + f': {_stat(_interannual(args))} of the years')


def _profile_ylims(args, result=None):
	"""The ranges of the left and right y axes of a profile by day of the year: those of its RESULT, else those of its
	call (ylim, other_ylim), or None when not given (each axis from the values of its own variable: see
	services.time_series)."""
	result = result or {}
	out = []
	for key in ('ylim', 'other_ylim'):
		if key in result:
			out.append(result[key])
			continue
		try:
			out.append(services.check_ylim(args.get(key), key) if key == 'ylim' or args.get('other_variable') else None)
		except ValueError:
			out.append(None)
	return out


def _axis_text(lim):
	return f'{_num(lim[0])} to {_num(lim[1])}' if lim else 'from the data'


def _profile_facts(args, result):
	"""How a seasonal profile by day of the year was computed: the metric between the years of each step of the year, the
	variable of the right axis and the axes of the chart."""
	step = args.get('step') or 'monthly'
	parts = {'monthly': 'each month (1-12)', '16-day': 'each 16-day period from 1 January (or from the first day of the '
	                                                    'season)', 'daily': 'each calendar day'}.get(step, step)
	between = _interannual(args, result)
	facts = []
	if args.get('other_variable'):
		e = _entry(args['other_variable'], args.get('other_sensor') or args.get('sensor'), args.get('other_collection'))
		if e:
			facts.append(('Other variable (right axis)', f"{e.get('name', '')} ({e.get('index', '')}), "
			                                             f"{SENSORS.get(e['sensor'], e['sensor'])}, pixel of "
			                                             f"{e.get('m', '?')} m, collection {e.get('col', '')}; the same "
			                                             'region, period, step, metrics and pixel filters chosen, as '
			                                             'they apply to it (see Discarded pixels)'))
	facts.append(('Between the years', f'{_stat(between)} of the values of {parts} in the years of the period (n_years: '
	                                   'the years with a value)'))
	ylim, other = _profile_ylims(args, result)
	first = _var(args)
	if args.get('other_variable'):
		axes = f'{first} on the left axis ({_axis_text(ylim)}), {_var(_other_args(args))} on the right axis ' \
		       f'({_axis_text(other)})'
	else:
		axes = f'{first} on the y axis ({_axis_text(ylim)})'
	where = {'monthly': 'each month at the median day of the year of its first day in the years',
	         '16-day': 'each 16-day period at the day of its first day in a common year',
	         'daily': 'each calendar day at its day in a leap year'}.get(step, step)
	facts.append(('Chart', f'a line per variable over the days of the year ({where}): {axes}'))
	return facts


# the results whose map has a colour ramp (or a stretch of its true colour): the range of their colours and how it was
# computed (stretch, see maps.stretch_of) in their facts, README and legend
COLOURED = ('map_layer', 'map_figure', 'trend_map', 'compare_map', 'download_image', 'download_comparison',
            'download_trend', 'timelapse', 'rgb_map', 'download_rgb')


def colours_text(tool, result):
	"""The range of the colours of the map of RESULT and how it was computed, e.g. «0.12 to 0.63: stretched between
	the percentiles 1 and 99 of the values of the map over the region»."""
	from .maps import stretch_text
	unit = '' if tool in ('rgb_map', 'download_rgb') else unit_text(result.get('unit'))
	what = 'red, green and blue reflectance from ' if tool in ('rgb_map', 'download_rgb') else ''
	st = result.get('stretch') if isinstance(result.get('stretch'), dict) else None
	per_frame = tool == 'timelapse' and st and st.get('per_frame')
	text = (f"{what}{_num(result['min'])} to {_num(result['max'])}" + (f' {unit}' if unit else '')
	        + (' over all the frames' if per_frame else ''))
	how = (st.get('text') or stretch_text(st)) if st else ''
	if not how and tool == 'timelapse':  # a result of before the stretch of each frame
		how = 'the same in every frame'
	return f'{text}: {how}' if how else text


def _test_of(args):
	from .trends import check_test
	try:
		return check_test(args.get('test'))
	except ValueError:
		return 'mk'


def _test_short(args):
	"""The short name of the trend test of ARGS (Mann-Kendall, MK-AR1, Hamed-Rao, TFPW)."""
	from .trends import TEST_SHORT
	return TEST_SHORT[_test_of(args)]


def _trend_test(args):
	"""The trend test of ARGS, for people: its name and, with a correction, what it corrects."""
	from .trends import TEST_NAMES
	test = _test_of(args)
	return TEST_NAMES[test] + {
		'mk': '', 'mk-ar1': ': its Z divided by the square root of n/n*, of the lag-1 autocorrelation of the yearly values without '
		                    'their trend',
		'hamed-rao': ': the variance of S corrected for the autocorrelation of the ranks of the yearly values '
		                       'without their trend (significant lags)',
		'tfpw': ': on the yearly values without the lag-1 autocorrelation of their values without trend, with the '
		        "trend added back (one year less); Sen's slope of the yearly values"}[test]


def warnings_line(warned, translate=None):
	"""The warnings WARNED ([texts]) of a result in one text: with several, a bullet before each, so that they do not read
	as one sentence. TRANSLATE gives each one in another language, or None if it has no translation."""
	texts = [str(w) for w in warned if w]
	if translate:
		texts = [translate(w) or w for w in texts]
	return texts[0] if len(texts) == 1 else ' '.join(f'• {w}' for w in texts)


def item_facts(tool, args, result=None, names=None):
	"""How a result was computed: [(label, text)] in English."""
	result = result if isinstance(result, dict) else {}
	tool = 'area_by_class' if tool == 'class_map' else tool  # the map of its classes: the same pixels and classes
	args = used_args(tool, args, result)
	if tool == 'download_variables':
		return _recipe_facts(args, result, names)
	facts = [('Region', region_text(args.get('region'), names or {}))] if tool != 'transect' else []
	if args.get('where'):
		facts.append(('Pixels of the region', 'only where ' + where_text(args['where'])))
		covers = landcover_classes_text(args['where'])
		if covers:  # which classes of the map they are, e.g. that the trees of CORINE have its class 324
			facts.append(('Classes of the land cover map', covers))
	# with its collection or ref, in every tool: the NDWI of MODIS of Terra or of Aqua, the RdNBR of MODIS of either
	entry = _entry(args.get('variable') or (fire_variable(args) if tool == 'burn_severity' else None), args.get('sensor') or
	               ('Sentinel-2' if tool == 'burn_severity' else None), args.get('collection'), args.get('ref'))
	if entry:
		facts.append(('Variable', f"{entry.get('name', '')} ({entry.get('index', '')})"))
		facts.append(('Sensor', f"{SENSORS.get(entry['sensor'], entry['sensor'])}, pixel of {entry.get('m', '?')} m, "
		                        f"collection {entry.get('col', '')}"))
	custom = not entry and not args.get('variable') and (args.get('collection') or args.get('image'))
	if custom:  # data of Earth Engine outside the catalog, as given (the ID as the tools take it)
		custom = assets.normalize(custom)
		several = len(variables.bands_of(args)) > 1  # combined on each pixel: 'the sum of the bands aet and def'
		data = (f"Earth Engine {'image' if args.get('image') else 'image collection'} {custom}, "
		        f"{variables.band_words(args)}{' on each pixel' if several else ''}")
		if args.get('image') and args.get('terrain'):
			data += f", its {args['terrain']}"
		if args.get('band_scale') is not None or args.get('band_offset') is not None:
			data += f"; values × {_num(args.get('band_scale', 1))} + {_num(args.get('band_offset', 0))}"
			if several:
				data += f" (each band, before the {args.get('band_reducer') or '?'})"
		if args.get('image') and variables.truthy(args.get('categorical')):  # class codes, without a unit
			data += f"; {variables.CATEGORICAL_TEXT}"
		else:
			given = data_unit(args)  # as the services computed it: 'unitless' is 1, a terrain is in degrees
			unit = unit_text(catalog.custom_unit(given))
			data += f"; unit {unit}" if unit else ('; dimensionless' if given == '1' else '; unit not given')
		facts.append(('Data', data))
	if result.get('data_source'):  # the Earth Engine collections of its values, with their product level
		facts.append(('Data source', str(result['data_source'])))
	# elevation, slope, an image of Earth Engine: no period, temporal metric or pixel filters
	static = bool(entry and entry.get('static')) or bool(custom and args.get('image'))
	if args.get('start') and args.get('end') and not static:
		label = 'Before the fire' if tool == 'burn_severity' else \
			'Reference period' if args.get('other_start') else 'Period'
		facts.append((label, period_text(args['start'], args['end']) + season_text(args.get('season'))))
	if args.get('other_start') and args.get('other_end'):
		label = 'After the fire' if tool == 'burn_severity' else 'Other period'
		facts.append((label, period_text(args['other_start'], args['other_end']) + season_text(args.get('season'))))
	warned = result.get('warnings') if isinstance(result.get('warnings'), list) else []
	if any(warned):  # days of the period without images of its data (monitoreo.coverage)
		facts.append(('Warnings', warnings_line(warned)))
	if tool in ('time_series', 'trend_table', 'compare_series', 'trend_map', 'download_trend', 'timelapse',
	            'image_count', 'recovery_metrics', 'anomalies') or (tool == 'area_by_class' and (
			args.get('trend') or args.get('breaks') is not None and args.get('step'))):
		step = args.get('step') or ('annual' if 'trend' in tool or tool in ('timelapse', 'area_by_class', 'image_count')
		                            else 'monthly')
		facts.append(('Step', STEPS.get(step, step)))
	if tool in ('trend_map', 'download_trend') and args.get('part') or (
			tool == 'area_by_class' and args.get('trend') and args.get('part') and args.get('step') in ('monthly', '16-day')):
		part = int(args['part'])
		facts.append(('Part of the year', MONTHS[part - 1] if args.get('step') == 'monthly' else f'16-day period {part}'))
	metric = args.get('metric') or ('median' if tool in ('region_stats', 'map_layer', 'compare_map', 'burn_severity',
	                                                      'recovery_map', 'breaks_map',
	                                                      'download_image', 'download_comparison', 'rgb_map',
	                                                      'download_rgb', 'timelapse', 'transect', 'map_figure') or
	                                (tool == 'area_by_class' and not args.get('trend')) else 'mean')
	if tool == 'area_by_class' and args.get('landcover'):  # a land cover map: no variable, period nor metric
		static = True
		facts += _landcover_facts(args)
	if not static and tool != 'image_count':  # it counts the images: no metric
		facts.append(('Temporal metric', _stat(metric)))
	if args.get('temporal') in PARTS and not static:  # the metric of each year, month or 16 days, then between years
		each = {'annual': 'year', 'monthly': 'month', '16-day': '16-day period'}[args['temporal']]
		facts.append(('Temporal aggregation', f"{_stat(metric)} of each {each} and, between the years, "
		                                       f"{_stat(args.get('interannual') or 'mean')} (interannual value)"))
	if tool in ('time_series', 'trend_table', 'compare_series', 'recovery_metrics', 'anomalies'):
		facts.append(('Spatial statistic', f"{_stat(args['stat'])} of the pixels" if args.get('stat') else
		              'mean of the pixels (the default; median, percentiles... with stat)'))
	ring = args.get('ring') if tool in ('time_series', 'recovery_metrics') else True if tool == 'control_ring' else None
	if ring:
		r = (result or {}).get('ring') if tool != 'control_ring' else result
		r = r if isinstance(r, dict) else {}
		def first(key, default):  # the first one given, 0 included
			for v in ((ring.get(key) if isinstance(ring, dict) else None), args.get(key), r.get(key)):
				if v is not None:
					return v
			return default
		gap, width = first('gap', 150), first('width', 1500)
		matched = '; '.join(f'{k} {v[0]:g} to {v[1]:g}' for k, v in (r.get('match') or {}).items())
		facts.append(('Control ring', f'from {float(gap):g} to {float(gap) + float(width):g} m of the affected area'
		                              + (f'; its pixels and those of the affected area with {matched} (percentiles 5 and '
		                                 '95 in the affected area)' if matched else '')
		                              + (f"; {r['pixels']} pixels of {r['scale']:g} m" if r.get('pixels') and r.get('scale') else '')
		                              + (f"; without {len(r['excluded'])} other fire{'s' if len(r['excluded']) > 1 else ''} of "
		                                 f"EFFIS ({', '.join(str(f['effis_id']) for f in r['excluded'])})" if r.get('excluded') else '')))
	if tool == 'recovery_map':
		facts.append(('Event', str(args.get('event'))))
		facts.append(('Method', 'on each pixel, the annual series (the temporal metric of each year, within the season), '
		                        'its missing years filled by linear interpolation, and the metrics of Marcos et al. (2023) '
		                        'of an annual series: the reference (median ± MAD of the '
		                        f"{args.get('reference_years') or 3} years before the event), the impact of the year after "
		                        'it, the trend as a running median of 3 years, DIT, RRT, RET and the share recovered'))
		summary = (result or {}).get('summary') or {}
		if summary.get('pixels'):
			facts.append(('Pixels', f"{summary['pixels']:,} with metrics; recovered (an RRT) "
			                        + ('not known' if summary.get('recovered_share') is None else
			                           f"{100 * summary['recovered_share']:.0f} %")))
	if tool == 'breaks_map':
		facts += _breaks_facts(args, result or {})
	if tool == 'anomalies':
		ref = (result or {}).get('reference') or args.get('reference') or [args.get('start'), args.get('end')]
		began = str((result or {}).get('start') or ref[0])  # the first day of the series: START if the reference adds no step
		facts.append(('Reference', f"{period_text(ref[0], ref[1])}: mean and standard deviation of each part of the "
		                           f"year in its years (at least {args.get('min_years') or 3})"
		                          + (f"; the series starts with it, on {ref[0]}" if args.get('start') and
		                             str(ref[0]) < str(args['start']) and began == str(ref[0]) else '')))
		facts.append(('Episodes', f"consecutive steps with |z| ≥ {float(args.get('threshold') or 1.5):g} of the same "
		                          'sign'))
	if tool in ('compare_map', 'download_comparison') and args.get('z') and args.get('detrend'):
		facts.append(('Standardized anomaly', 'z = (the temporal metric of each year of the other period, their mean, '
		                                      'minus the prediction for its mean year of the least-squares line of '
		                                      'those of the years of the reference period) / the residual standard '
		                                      'deviation around that line (n - 2 degrees of freedom); the trend of '
		                                      'the reference taken out, and extrapolated to the other period'))
	elif tool in ('compare_map', 'download_comparison') and args.get('z'):
		facts.append(('Standardized anomaly', 'z = (the temporal metric of each year of the other period, their mean, '
		                                      'minus the mean of those of the years of the reference period) / their '
		                                      'standard deviation between years (sample); no value where it is 0'))
	if tool == 'recovery_metrics':
		facts.append(('Event', str(args.get('event'))))
		if args.get('pairs'):
			pairs = [p if isinstance(p, (list, tuple)) else (p.get('affected'), p.get('control')) for p in args['pairs']]
			facts.append(('Areas', f"{len(pairs)} pairs, affected and control (and their difference): "
			                       + '; '.join(f'{a} and {c}' for a, c in pairs)))
		else:
			facts.append(('Areas', f"affected {args.get('affected') or (result or {}).get('affected')}" + (
				f", control {args.get('control')} (and their difference)" if args.get('control') else '')))
		facts.append(('Reference', f"median ± MAD of the deseasonalized series in the {args.get('reference_years') or 3} "
		                           'years before the event'))
		facts.append(('Equilibrium', f"yearly medians that change less than {float(args.get('equilibrium') or 0.05):.0%} "
		                             '(less than 1 MAD in the difference)'))
		facts.append(('Direction', f"{args['direction']}, given" if args.get('direction') else
		              'that of the median of the first year after the event'))
	if tool == 'time_series' and is_profile(args):
		facts += _profile_facts(args, result)
	elif tool == 'time_series' and args.get('doy'):
		facts.append(('Chart', 'a line per year over the days of the year (that of the first day of each step)'))
	elif tool == 'time_series' and str(metric).strip().lower() == 'days':  # composite.DAYS: the snow cover days
		facts.append(('Chart', 'a bar per step' + (' (each day with images: the share of its clear pixels with snow, '
		                                           '0 to 1 day)' if args.get('step') == 'daily' else '')))
	if custom and not static:
		facts.append(('Discarded pixels', 'none (the data keep only their own mask: the pixel filters of MonitorEO are '
		                                  'for the variables of its catalog)'))
	if entry and not static and entry.get('hours'):  # the night of ECOSTRESS (sensors.solar_hours)
		h = entry['hours']
		facts.append(('Images', f'only those taken between {h[0]:g} h and {h[1]:g} h of local solar time (the hour of the '
		                        'image plus the longitude of the centre of its tile / 15)'))
	if entry and not static:
		quality = args.get('quality') if isinstance(args.get('quality'), dict) else None
		facts.append(('Discarded pixels', _discarded(entry, fire.burn_quality(quality) if tool == 'burn_severity'
		                                             else quality)))
	if entry and not static and sensors.topographic(args.get('quality') if isinstance(args.get('quality'), dict)
	                                                else None):
		facts.append(('Topographic correction', variables.TOPOGRAPHIC_TEXT))
	q_args = args.get('quality') if isinstance(args.get('quality'), dict) else None
	if entry and not static and sensors.harmonize_args(q_args) and not sensors.no_harmonize(entry):  # by default too
		facts.append(('Landsat 5 and 7 harmonized', variables.HARMONIZE_TEXT))
	if entry and not static and sensors.landsat7(q_args) and entry.get('sensor') == 'Landsat':
		facts.append(('Landsat 7', variables.landsat7_text(q_args, entry)))
	if args.get('min_coverage'):
		facts.append(('Minimum coverage', f"steps without value where the valid pixels are less than "
		                                  f"{float(args['min_coverage']):g} of the pixels of the region"))
	elif tool in COVERED and not static:  # the default of the analyses that compare steps (coverage.check_least)
		facts.append(('Minimum coverage', 'every step kept, whatever the part of the region that it sees'
		              if coverage.check_least(args.get('min_coverage'))[0] is None else
		              f'steps left out where the valid pixels are less than {coverage.MIN_COVERAGE:g} of those of the best '
		              'step of the region'))
	if tool in COVERED and variables.truthy(args.get('common_pixels')):
		facts.append(('Common pixels', 'each pixel minus its own mean of the reference (of all the years, in the trends) before '
		                               'averaging the region, plus the mean of the region'))
	other = _entry(args.get('other_variable'), args.get('other_sensor') or args.get('sensor'),
	               args.get('other_collection')) \
		if tool == 'time_series' and is_profile(args) and not static else None
	if other:  # the same filters chosen, as they apply to the variable of the right axis (also after data by ID)
		facts.append(('Discarded pixels (right axis)', _discarded(other, args.get('quality'))))
	if result.get('scale'):
		facts.append(('Pixel size of the computation', f"{_num(result['scale'])} m"))
	test = _trend_test(args) if tool in ('trend_table', 'trend_map', 'download_trend') or \
		(tool == 'area_by_class' and args.get('trend')) else None
	if args.get('deseasonalize') and tool in ('trend_table', 'trend_map', 'download_trend'):
		facts.append(('Temporal aggregation', 'each year from its monthly anomalies (each month against its mean over '
		                                      'the years), every month weighing the same'))
	if args.get('tide') and tool in ('time_series', 'trend_table'):
		found = (result or {}).get('tide') or []
		done = sum(1 for i in found if i.get('applied'))
		facts.append(('Tide', 'the cycle of 14.77 days of the main lunar tide (M2), fitted to the daily values with the year and the season, '
		                      f'taken out of the yearly values in {done} of the {len(found)} regions; from the images that see at least '
		                      f'{tides.COVERAGE:g} of what the best one sees, {tides.MIN_IMAGES} a year at least'))
	if test:
		facts.append(('Trend test', test))
	few = result.get('few_years') if isinstance(result, dict) and test else None
	if few:  # the pixels that a map of a trend leaves out (trends.few_years)
		out = '' if few.get('left_out') is None else f"; {_num(few['left_out'])} of the {_num(few['m'])} pixels with data" + (
			' under random points of the region' if few.get('sampled') else '') + ' have fewer and are left out'
		facts.append(('Years with data of each pixel', f"at least {few['min_years']}{out}"))
	if tool == 'trend_table':
		facts.append(('Significant if', f"p < {_num(args.get('alpha') or 0.05)}"))
	if tool in ('trend_map', 'download_trend') and args.get('alpha'):
		none = result.get('none_significant') if isinstance(result, dict) else None
		facts.append(('Pixels', f"only those with a significant trend ({_test_short(args)}, "
		                        f"p < {_num(args['alpha'])}{_no_pixel(none) if none else ''})"))
	if tool in ('trend_map', 'download_trend') and args.get('fdr'):  # Benjamini-Hochberg over the pixels of the region
		got = (result or {}).get('fdr') if isinstance(result, dict) else None
		threshold = f", p ≤ {got['p_star']:.3g} ({_num(got['significant'])} of {_num(got['m'])} pixels)" \
			if got and got.get('p_star') else _no_pixel(got) if got and got.get('m') else ''
		facts.append(('Pixels', f"only those with a significant trend ({_test_short(args)}) at the false discovery "
		                        f"rate q = {_num(args['fdr'])} of Benjamini-Hochberg{threshold}"))
	if tool in ('compare_map', 'download_comparison') and args.get('fdr') and args.get('z'):
		got = (result or {}).get('fdr') if isinstance(result, dict) else None
		threshold = f", p ≤ {got['p_star']:.3g} ({_num(got['significant'])} of {_num(got['m'])} pixels)" \
			if got and got.get('p_star') else _no_pixel(got) if got and got.get('m') else ''
		facts.append(('Pixels', f"only those whose other period differs from the years of the reference (Student's t) "
		                        f"at the false discovery rate q = {_num(args['fdr'])} of Benjamini-Hochberg{threshold}"))
	if tool == 'burn_severity' and result.get('burned_ha'):
		burned = result['burned_ha']
		# the RdNBR: the area of the classes low to high is changed, not burned (unchanged is not unburned)
		label = f'Changed area (RdNBR ≥ {fire.RDNBR_BURNED:g})' if fire_variable(args) == 'RdNBR' else 'Burned area'
		facts.append((label, '; '.join(f'{k}: {_num(v)} ha' for k, v in burned.items()) if len(burned) > 1
		              else f'{_num(next(iter(burned.values())))} ha'))
	if tool == 'burn_severity' and fire.no_data_of(result):  # also 0: then those hectares are of the whole region
		none = {k: f"{_num(ha)} ha ({_num(round(percent, 1))} %)" for k, (ha, percent, _) in fire.no_data_of(result).items()}
		facts.append(('Hectares without data', '; '.join(f'{k}: {v}' for k, v in none.items()) if len(none) > 1 else next(iter(none.values()))))
	if tool == 'burn_severity' and result.get('offset') is not None:
		facts.append(('Offset of the dNBR', f"{_num(result['offset'])}, the median dNBR of the offset region "
		                                    f"({region_text(args.get('offset_region'), names or {})}), subtracted from "
		                                    'the dNBR before its classes and indices (Miller & Thode 2007; Parks et '
		                                    'al. 2014)'))
	if tool == 'burn_severity' and isinstance(result.get('perimeter_ha'), dict):
		facts.append(('Perimeter of the burned area', perimeter_text(burn_index(args), result)
		              + (f"; only {result['perimeter_kept']}" if result.get('perimeter_kept') else '')))
	if tool == 'burn_severity' and fire_variable(args) == 'RdNBR' and isinstance(result.get('stats'), list):
		stats = [r for r in result['stats'] if isinstance(r, dict) and r.get('median') is not None]
		text = [f"{_num(r['median'])} ({_num(r.get('p10'))} to {_num(r.get('p90'))})" for r in stats]
		if stats:
			facts.append(('RdNBR, median (percentiles 10 to 90)', text[0] if len(stats) == 1 else '; '.join(
				f"{r.get('region')}: {t}" for r, t in zip(stats, text))))
	grid = result.get('grid')
	if isinstance(grid, dict) and grid.get('width'):
		native = result.get('native_resolution')
		res = result.get('resolution') or grid.get('resolution')
		facts.append(('GeoTIFF', f"{_num(grid['width'])} × {_num(grid['height'])} pixels of {_num(res)} m"
		                         + (f' (the data, of {_num(native)} m)' if native and native != res else '')
		                         + f", in {grid.get('crs', '')}"))
	if result.get('bands'):
		facts.append(('Bands', ', '.join(map(str, result['bands']))))
	if result.get('images'):
		facts.append(('Images', _num(result['images'])))
	if tool in COLOURED and result.get('min') is not None and result.get('max') is not None:
		facts.append(('Colours', colours_text(tool, result)))
	if isinstance(result.get('no_data'), dict) and result['no_data'].get('text'):  # the pixels that the map does not paint
		facts.append(('Pixels without data', result['no_data']['text']))
	categorical = bool(entry and entry.get('categorical'))  # class codes (describe_variable says so)
	if categorical and tool in ('map_layer', 'download_image', 'map_figure') and _map_classes(result):
		shown = [c['label'] for c in result['classes']]
		facts.append(('Classes', f"{_num(len(shown))} in the map: " + '; '.join(shown[:12])
		                         + (f'; and {_num(len(shown) - 12)} more' if len(shown) > 12 else '')))
	if categorical and tool == 'region_stats':
		facts.append(('Statistic', 'the majority class (mode) of the pixels of each feature'
		                           + (' and zone' if args.get('zones') else '')))
	if tool in ('region_stats', 'trend_table') and isinstance(args.get('zones'), dict):
		from .services import zone_name
		z = args['zones']
		zentry = _entry(z.get('variable') or z.get('index'), z.get('sensor'))
		if z.get('landcover'):  # the broad land covers of a land cover map
			from . import landcover
			kept = [z['classes']] if isinstance(z.get('classes'), str) else z.get('classes')
			facts.append(('Zones', zone_name(z) + (f" (only {', '.join(landcover.label(k).lower() for k in kept)})" if kept else
			                                       ': each broad land cover a zone, those with pixels in each feature')))
		elif zentry and zentry.get('categorical'):  # the classes of a categorical layer
			kept = classes_of(z.get('classes')) if not isinstance(z.get('classes'), (int, float)) else [z['classes']]
			facts.append(('Zones', f"{zone_name(z)}: each class a zone" + (
				f" (only {', '.join(f'{c:g}' for c in kept)})" if kept else ', those with pixels in each feature')))
		else:
			facts.append(('Zones', f"{zone_name(z)}, cut at {', '.join(f'{b:g}' for b in classes_of(z.get('breaks')))}"
			                       + (f" ({z.get('metric') or 'mean'} of {period_text(*z['period'])})" if z.get('period')
			                          else '')))
	if tool == 'transect' and result.get('rows') and not any('elevation' in r for r in result['rows']):
		facts.append(('Elevation', '0 m in the whole line (the sea): left out of the table and the chart'))
	if tool == 'transect' and result.get('length_m'):
		from .services import transect_line
		try:  # the points of the line, whatever its form (a list of points, its JSON text, a GeoJSON LineString)
			points = f", {_num(len(transect_line(args.get('line'))))} points"
		except ValueError:
			points = ''
		facts.append(('Line', f"{_num(result['length_m'] / 1000)} km{points}; segments of {_num(result.get('spacing'))} m"))
	if tool == 'area_by_class' and args.get('breaks'):
		from .classes import check_breaks  # the breaks as given: a list, or a text from the command line or QGIS
		unit = unit_text(result.get('unit'))
		facts.append(('Classes', 'cut at ' + ', '.join(f'{b:g}' for b in check_breaks(args['breaks']))
		                         + (f' {unit}' if unit else '') + ' (a value equal to a break goes to the class above it)'))
	if tool == 'area_by_class' and args.get('trend'):
		facts.append(('Classes', f"significant decrease, no significant trend and significant increase "
		                         f"({_test_short(args)}, " + (
			f"at the false discovery rate q = {_num(args['fdr'])} of Benjamini-Hochberg)" if args.get('fdr') else
			f"p < {_num(args.get('alpha') or 0.05)})")))
		chance = result.get('by_chance')
		if isinstance(chance, dict) and chance.get('text'):  # classes.by_chance: of the hectares, how many chance alone gives
			facts.append(('Expected to be false' if args.get('fdr') else 'Expected by chance', chance['text']))
	if tool == 'timelapse' and result.get('n_frames'):
		empty = sum(1 for f in result.get('frames') or [] if not f.get('images'))
		facts.append(('Frames', f"{_num(result['n_frames'])}, {_num(result.get('fps') or 1)} per second"
		                        + (f'; {_num(empty)} without images (grey)' if empty else '')))
	if tool in METHODS:
		index = fire_variable(args) if tool == 'burn_severity' else None  # RBR and RdNBR: their own method
		zones = args.get('zones') if tool == 'region_stats' and isinstance(args.get('zones'), dict) else None
		class_zones = bool(zones and (_entry(zones.get('variable') or zones.get('index'), zones.get('sensor')) or
		                              {}).get('categorical'))  # zones by class, not cut at breaks
		method = METHODS[f'burn_severity_{index.lower()}' if index in ('RBR', 'RdNBR') else
		                 'region_stats_landcover_zones' if zones and zones.get('landcover') else
		                 'region_stats_class_zones' if class_zones else
		                 'region_stats_zones' if tool == 'region_stats' and args.get('zones') else
		                 'trend_table_zones' if tool == 'trend_table' and args.get('zones') else
		                 'time_series_profile' if tool == 'time_series' and is_profile(args) else tool]
		if tool == 'burn_severity' and index in ('NBR', 'RdNBR') and (args.get('sensor') or 'Sentinel-2') == 'Sentinel-2':
			# its values changed with the NBR of B8A (catalog.NBR_S2_CHANGE): not those of Landsat and MODIS
			method += ' ' + catalog.NBR_S2_CHANGE.format(index='dNBR' if index == 'NBR' else index,
			                                             classes='the USGS' if index == 'NBR' else 'Miller and Thode 2007')
		if categorical:
			method = METHODS['region_stats_categorical'] if tool == 'region_stats' and not args.get('zones') else \
				METHODS['region_stats_categorical_zones'] if tool == 'region_stats' else METHODS['categorical']
		facts.append(('Method', method if categorical else METHODS['static'] if static and not args.get('zones')
		              else method))
	elif tool == 'area_by_class':
		kind = ('transitions' if args.get('other_year') else 'landcover') if args.get('landcover') else \
			'trend' if args.get('trend') else 'classes' if categorical and args.get('breaks') is None else \
			'steps' if args.get('step') else 'breaks'
		if kind == 'transitions' and isinstance(result.get('changed_ha'), dict):
			for region, ha in result['changed_ha'].items():
				label = 'Changed' + (f' ({region})' if len(result['changed_ha']) > 1 else '')
				facts.append((label, f"{_num(ha)} ha; unchanged {_num((result.get('unchanged_ha') or {}).get(region))} ha"))
				pairs = [r for r in result.get('by_pair') or [] if r.get('region') == region]
				if len(pairs) > 1:  # of CORINE: in which pair of consecutive maps the change is
					facts.append((label.replace('Changed', 'Changed between consecutive maps', 1), '; '.join(
						f"{r['year']}-{r['other_year']}: {_num(r['ha'])} ha" for r in pairs)))
		facts.append(('Method', METHODS[f'area_by_class_{kind}']))
	return facts


def classes_of(breaks):
	"""The breaks of a call (a list, or a text with commas), as numbers; those that are not, left out."""
	if isinstance(breaks, str):
		breaks = breaks.replace(';', ',').split(',')
	out = []
	for b in breaks or []:
		try:
			out.append(float(b))
		except (TypeError, ValueError):
			pass
	return out


def _landcover_facts(args):
	"""The facts of the land cover map of a call of area_by_class: its name, year, pixel and dataset."""
	from . import landcover
	try:
		m, year, _ = landcover.check({'landcover': args['landcover'], 'year': args.get('year'),
		                              'exclude': [landcover.classes()[0]['key']]})
	except (ValueError, KeyError):
		return [('Land cover map', f"{args.get('landcover')} {args.get('year') or ''}".strip())]
	out = []
	if args.get('other_year'):
		try:
			_, other, _ = landcover.check({'landcover': args['landcover'], 'year': args['other_year'],
			                               'exclude': [landcover.classes()[0]['key']]})
			out.append(('Compared with', f"{m['name']} {other}, {landcover.dataset(m, other)}"))
		except ValueError:
			out.append(('Compared with', str(args['other_year'])))
	first = ('Land cover map', f"{m['name']} {year}, pixel of {_num(m['m'])} m, {landcover.dataset(m, year)}")
	crosswalk = f" ({m['crosswalk']})" if m.get('crosswalk') else ''
	return [first] + out + [('Classes', f'those of the map, each with its broad land cover{crosswalk}')]


def perimeter_text(index, result):
	"""How the perimeter of the burned area of a result of burn_severity was drawn, and its hectares: «polygons of the
	pixels with dNBR ≥ 0.1, without the patches of less than 1 ha and with the unburned islands of less than 1 ha
	filled: 7166.7 ha in 26 patches»."""
	ha, patches = result.get('perimeter_ha') or {}, result.get('perimeter_patches') or {}
	low, small = result.get('burned_min'), result.get('min_ha')
	how = f'polygons of the pixels with {index} ≥ {_num(low)}' if low is not None else 'polygons of the burned pixels'
	if small:
		how += f', without the patches of less than {_num(small)} ha and with the unburned islands of less than ' \
		       f'{_num(small)} ha filled'
	each = [f"{_num(v)} ha in {_num(patches.get(k, 0))} patches" for k, v in ha.items()]
	if not each:
		return how
	return how + ': ' + (each[0] if len(each) == 1 else '; '.join(f'{k}: {e}' for k, e in zip(ha, each)))


def _recipe_facts(args, result, names):
	"""How the variables of a recipe (download_variables) were downloaded."""
	recipe = args.get('recipe') or {}
	facts = [('Study area', region_text(args.get('area'), names or {}))]
	variables = []
	for v in recipe.get('variables') or []:
		metric = v.get('metric') or 'median'
		metrics = ', '.join(_stat(m) for m in (metric if isinstance(metric, list) else [metric]))
		asset = None if v.get('index') else v.get('collection') or v.get('image')
		# the data of Earth Engine as the other results name them: the ID as the tools take it, band and terrain
		keys = ('collection', 'image', 'band', 'band_reducer', 'terrain')
		what = v.get('index') or (_var({k: v.get(k) for k in keys}) if asset else v.get('name')) or '?'
		fixed = bool(v.get('image') and not v.get('index'))  # a fixed image: no metric
		variables.append(f"{what}{' (' + v['sensor'] + ')' if v.get('sensor') else ''}" +
		                 (' (fixed image)' if fixed else f': {metrics}'))
	if variables:
		facts.append(('Variables', '; '.join(variables)))
	period = recipe.get('period')
	if isinstance(period, list) and len(period) == 2:
		facts.append(('Period', period_text(*period) + season_text(recipe.get('season'))))
	for name, g in (result.get('grids') or {}).items():
		label = {'study': 'Grid of the study area', 'ecoregion': 'Grid of the ecoregions'}.get(name, name)
		facts.append((label, f"{_num(g.get('width'))} × {_num(g.get('height'))} pixels of {_num(g.get('resolution'))} m"
		                     f", {_num(g.get('mb_per_variable'))} MB per variable"))
	if args.get('dry_run'):
		facts.append(('Download', 'only the plan: nothing has been downloaded'))
	elif result:
		facts.append(('Download', 'complete' if result.get('done') else
		              f"pending: {len(result.get('pending') or [])} exports to Google Drive running"))
		if result.get('folders'):
			facts.append(('Folders', '; '.join(map(str, result['folders'].values() if isinstance(result['folders'], dict)
			                                        else result['folders']))))
	facts.append(('Method', METHODS['download_variables']))
	return facts


def named_season(result, args=None):
	"""The season whose name, '2022-23', the steps of RESULT (or of its ARGS) have (composite.season_of), or None: those of
	other steps, or in a season inside a year, have their date."""
	for given in (result, args):
		if isinstance(given, dict) and given.get('step') and given.get('season'):
			return composite.season_of(given['step'], given['season'])
	return None


def item_table(tool, result, args=None):
	"""The table of a result: (columns, rows) with the values already formatted, or None."""
	if tool == 'area_by_class' and isinstance(result, dict) and result.get('mode') == 'transitions':
		tool = 'area_by_class_transitions'  # the pairs of classes of two years
	if tool == 'time_series' and isinstance(result, dict) and isinstance(result.get('profile'), list):
		return _profile_table(result)
	if tool not in TABLES:
		return None
	if tool == 'trend_table' and isinstance(result, dict) and result.get('zone_differences') is not None:
		tool = 'trend_table_zones'  # the feature and its zone, each in its column
		found = next((result[k] for k in TABLES[tool][0] if result.get(k)), None) or []
		result = dict(result, trends=[dict(r, region=r.get('feature')) for r in found])
	if tool == 'breaks_map' and isinstance(result, dict):  # the years when the changes started, of its summary
		result = result.get('summary') if isinstance(result.get('summary'), dict) else {}
	keys, cols = TABLES[tool]
	rows = result if isinstance(result, list) else next((result.get(k) for k in keys if isinstance(result, dict) and
	                                                     result.get(k)), None)
	if not isinstance(rows, list) or not rows:
		return None
	unit = unit_text(result.get('unit') if isinstance(result, dict) else (_entry(
		(args or {}).get('variable'), (args or {}).get('sensor')) or {}).get('unit'))
	u, uy = (f' ({unit})' if unit else ''), f" ({unit_text(unit, per_year=True)})"
	if tool == 'region_stats' and isinstance(result, dict) and result.get('stats'):  # those asked for, in their order
		known = dict(cols, mode_label='Majority class')  # a categorical layer: the code and name of the class
		named = any('mode_label' in r for r in rows)
		cols = [('region', 'Region'), ('zone_label', 'Zone')] + [
			('mode_label' if s == 'mode' and named else s, known.get('mode_label' if s == 'mode' and named else s)
			 or _stat_label(s)) for s in result['stats']] + [('n_pixels', 'Pixels'), ('coverage', 'Coverage')]
	if len({str(r.get('region')) for r in rows}) <= 1 and tool != 'region_differences':
		cols = [c for c in cols if c[0] != 'region']
	cols = [c for c in cols if any(c[0] in r for r in rows)]
	if all(r.get('p_other') is None for r in rows):
		cols = [c for c in cols if c not in TREND_METRIC]
	if all(r.get('change_year') is None for r in rows):
		cols = [c for c in cols if c not in TREND_CHANGE]
	elif composite.crosses_year(result.get('season') or (args or {}).get('season')):  # «2000-01»
		rows = [{**r, 'change_year': composite.year_name(r['change_year'], result.get('season') or (args or {}).get('season'))}
		        if r.get('change_year') is not None else r for r in rows]
	season = named_season(result, args) if tool in (
		'time_series', 'image_count', 'anomalies', 'anomalies_episodes', 'area_by_class') else None
	if season:  # «2022-23», not the day it starts
		cols = [(k, 'Season' if k == 'date' else label) for k, label in cols]
		rows = [{**r, **{k: composite.step_name(r[k], 'annual', season) for k in ('date', 'start', 'end') if r.get(k)}} for r in rows]
	labels = [label.format(u=u, uy=uy) for _, label in cols]
	body = [[r.get(k) if k in ('region', 'years', 'label', 'change_year', 'date', 'start', 'end', 'file', 'group_label', 'mode_label', 'zone_label',
	                           'other_zone_label', 'other_region') else
	         ', '.join(FILTERS.get(x, x) for x in r[k]) if isinstance(r.get(k), list) else _num(r.get(k))
	         for k, _ in cols] for r in rows]
	return labels, body


def episodes_table(result, args=None):
	"""The episodes of a result of anomalies (of ARGS), the latest first: (caption, columns, rows), with no rows if there is none;
	None if RESULT does not have its episodes."""
	episodes = result.get('episodes') if isinstance(result, dict) else None
	if not isinstance(episodes, list):
		return None
	at = f"|z| ≥ {_num(result['threshold'])}" if result.get('threshold') else 'the threshold'
	if not episodes:
		return f'No episode: no step with {at}', [], []
	episodes = latest_first(episodes, 'start')
	labels, rows = item_table('anomalies_episodes', {**{k: result.get(k) for k in ('step', 'season')}, 'episodes': episodes}, args)
	if labels[0] != 'Region' and len(result.get('summary') or {}) > 1:  # of several regions, the only one with episodes
		labels, rows = ['Region'] + labels, [[e.get('region')] + r for e, r in zip(episodes, rows)]
	return f'Episodes (consecutive steps with {at} of the same sign), the latest first', labels, rows


def differences_table(result):
	"""The trends of the differences between the zones of a result of trend_table with zones: (caption, columns, rows),
	with no rows if there is no pair of zones; or between its regions, if they are a few (region_differences); None without them."""
	if isinstance(result, dict) and result.get('region_differences'):
		return (result.get('regions_note') or 'The trend of the difference between the regions', *item_table('region_differences', result))
	found = result.get('zone_differences') if isinstance(result, dict) else None
	if not isinstance(found, list):
		return None
	table = item_table('zone_differences', result)
	return (result.get('zones_note') or 'The trend of the difference between the zones', *(table or ([], [])))


def latest_first(rows, key='date'):
	"""ROWS from the latest date (their KEY) to the first one; those of the same date in their order (their regions)."""
	return sorted(rows, key=lambda r: str(r.get(key) or ''), reverse=True)


def _profile_table(result):
	"""The table of a seasonal profile by day of the year (the result of time_series with its profile): its unit in the
	title of the values with one variable, in a column with two."""
	keys, cols = TABLES['time_series_profile']
	rows = result.get('profile') or []
	if not rows:
		return None
	units = result.get('units') or {}
	names = list(dict.fromkeys(r.get('variable') for r in rows))
	one = len(names) <= 1
	unit = unit_text(units.get(names[0]) if names and names[0] in units else result.get('unit')) if one else ''
	cols = [c for c in cols if not (c[0] == 'region' and len({str(r.get('region')) for r in rows}) <= 1)
	        and not (c[0] in ('variable', 'unit') and one)]
	labels = [label.format(u=f' ({unit})' if unit else '') for _, label in cols]
	body = [[r.get(k) if k in ('region', 'variable', 'label') else
	         unit_text(units.get(r.get('variable'))) or 'dimensionless' if k == 'unit' else _num(r.get(k))
	         for k, _ in cols] for r in rows]
	return labels, body


def where_text(where):
	"""The conditions WHERE of the pixels of a study area in English, e.g. «ELEVATION (Copernicus) ≥ 1500 m and PRECIP
	(TerraClimate, sum of each year, mean between the years) ≤ 600 mm/month»; a land cover condition, as «the land
	cover is not water or built-up (CORINE Land Cover 2018)» (see monitoreo.landcover); a condition on a categorical
	layer, as «BIOME (RESOLVE) is 12 Mediterranean Forests, Woodlands & Scrub» (see monitoreo.categorical)."""
	from . import categorical, control, landcover
	parts = []
	for c in [where] if isinstance(where, dict) else where or []:
		if not isinstance(c, dict):
			continue
		if landcover.is_landcover(c):
			parts.append(landcover.text(c))
			continue
		if control.is_strata(c):  # the strata of a control ring
			parts.append(control.strata_text(c))
			continue
		if c.get('classes') is not None or c.get('exclude') is not None or \
				categorical.is_categorical(_entry(c.get('variable'), c.get('sensor'))):  # e.g. «BIOME (RESOLVE) is 12 ...»
			parts.append(categorical.text(c))
			continue
		e = _entry(c.get('variable'), c.get('sensor')) or {}
		# the unit of the values compared: % for a coefficient of variation, of the images or between the years (a
		# fixed layer has no images: no metric)
		between = c.get('interannual') if not e.get('static') and (c.get('temporal') or 'period') != 'period' else None
		metric = None if e.get('static') else c.get('metric') or e.get('metric') or 'mean'
		unit = unit_text(catalog.unit_of(e.get('unit'), metric, between))
		how = [SENSORS.get(e.get('sensor'), e.get('sensor') or c.get('sensor') or '')]
		if not e.get('static'):
			temporal = c.get('temporal') or 'period'
			metric = _stat(c.get('metric') or e.get('metric') or 'mean')
			if temporal in PARTS:
				each = {'annual': 'year', 'monthly': 'month', '16-day': '16-day period'}[temporal]
				how.append(f"{metric} of each {each}, {_stat(c.get('interannual') or 'mean')} between the years")
			else:
				how.append(f'{metric} of the period')
			if c.get('period'):
				how.append(f"{c['period'][0]} / {c['period'][1]}")
		name = f"{c.get('variable')} ({', '.join(h for h in how if h)})"
		limits = [f"≥ {_num(c['min'])}" if c.get('min') is not None else '',
		          f"≤ {_num(c['max'])}" if c.get('max') is not None else '']
		# an angle across the north (ASPECT from 315 to 45): from min to 360 or from 0 to max
		join = ' or ' if e.get('circular') and None not in (c.get('min'), c.get('max')) and \
			float(c['min']) > float(c['max']) else ' and '
		parts.append(f"{name} {join.join(x for x in limits if x)}" + (f' {unit}' if unit else ''))
	return '; '.join(parts)


def landcover_classes_text(where):
	"""The classes of the map that the land cover conditions of WHERE keep or leave out (landcover.classes_text), with
	their codes and names; '' without any."""
	from . import landcover
	found = [landcover.classes_text(c) for c in ([where] if isinstance(where, dict) else where or [])
	         if landcover.is_landcover(c)]
	return ' | '.join(x for x in found if x)


def short_where(where, exclude_landcover=None, lang='en'):
	"""The conditions WHERE of the pixels of a study area (and the classes of ESA WorldCover left out,
	EXCLUDE_LANDCOVER) in a few words, for the titles: «only built-up, CORINE 2018; ELEVATION 540 to 760 m» (see
	where_text for the whole of them); '' without conditions. The two ends of a variable given apart are one range."""
	from . import categorical, control, landcover
	es = lang == 'es'
	number = number_es if es else str  # in Spanish, 2,400 m would be 2.4 m
	parts, ranges = [], {}
	for c in [where] if isinstance(where, dict) else where or []:
		if not isinstance(c, dict):
			continue
		if landcover.is_landcover(c):
			parts.append(landcover.in_spanish(landcover.short(c, lang)) if es else landcover.short(c, lang))
			continue
		if control.is_strata(c):
			parts.append('estratos del anillo de control' if es else 'strata of the control ring')
			continue
		e = _entry(c.get('variable'), c.get('sensor'), c.get('collection')) or {}
		if c.get('classes') is not None or c.get('exclude') is not None or categorical.is_categorical(e):
			codes = _codes(c.get('classes') if c.get('classes') is not None else c.get('exclude'))
			no = '' if c.get('classes') is not None else 'no ' if es else 'not '
			parts.append(f"{c.get('variable')} {no}{', '.join(map(str, codes))}")
			continue
		same = str(sorted((k, str(v)) for k, v in c.items() if k not in ('min', 'max')))
		old = ranges.get(same)
		if old and not any(c.get(k) is not None and old.get(k) is not None for k in ('min', 'max')):
			old.update({k: c[k] for k in ('min', 'max') if c.get(k) is not None})
			continue
		ranges[same] = dict(c)
		parts.append(same)
	out = []
	for part in parts:
		c = ranges.get(part)
		if not c:
			out.append(part)
			continue
		e = _entry(c.get('variable'), c.get('sensor'), c.get('collection')) or {}
		between = c.get('interannual') if not e.get('static') and (c.get('temporal') or 'period') != 'period' else None
		metric = None if e.get('static') else c.get('metric') or e.get('metric') or 'mean'
		unit = unit_text(catalog.unit_of(e.get('unit'), metric, between), lang=lang)
		how = [] if metric in (None, 'mean', e.get('metric')) else [str(metric)]
		how += [f"{c['period'][0]} / {c['period'][1]}"] if c.get('period') and not e.get('static') else []
		name = f"{c.get('variable')}" + (f" ({', '.join(how)})" if how else '')
		lo, hi = (v if v is None else number(_num(v)) for v in (c.get('min'), c.get('max')))
		limits = f"{lo} {'a' if es else 'to'} {hi}" if None not in (lo, hi) else f'≥ {lo}' if lo is not None else f'≤ {hi}'
		out.append(f'{name} {limits}' + (f' {unit}' if unit else ''))
	if exclude_landcover:
		out.append(f"{'sin' if es else 'without'} ESA WorldCover {', '.join(map(str, _codes(exclude_landcover)))}")
	return '; '.join(out)


def region_text(region, names=None):
	"""A region of the tools (see monitoreo.areas) in English; with within, followed by « within » and its region."""
	names = names or {}
	if not isinstance(region, dict):
		return str(region)
	text = _region_text(region, names)
	if isinstance(region.get('within'), dict):
		text += ' within ' + region_text(region['within'], names)
	return text


def _codes(value):
	return value if isinstance(value, (list, tuple)) else [value]


def _municipality_text(code, names):
	"""A municipality of Spain (the region admin3, of the IGN) by its code of the INE: named as the assistant found it,
	or as the index of the package has it ('Monachil (Granada), municipality of Spain (IGN)')."""
	from . import municipalities
	name = names.get(f'admin3:{code}') or municipalities.label(code)
	return f'{name}, municipality of Spain (IGN)' if name else f'Municipality {code} of Spain (IGN)'


def _sea_codes(value):
	"""The MRGIDs of the seas of the region sea (their MRGIDs or names), or the values as they are if one is not in the
	index of the package."""
	from . import seas
	try:
		return seas.codes(value)
	except ValueError:
		return _codes(value)


def _sea_text(code, names):
	"""A sea area of the IHO (the region sea, of Marine Regions) by its MRGID: named as the assistant found it, or as
	the index of the package has it ('Alboran Sea (IHO sea area, Marine Regions)')."""
	from . import seas
	name = names.get(f'sea:{code}') or seas.name_of(code)
	return f'{name} (IHO sea area, Marine Regions)' if name else f'Sea {code} (IHO sea area, Marine Regions)'


def _named_text(region, text):
	"""TEXT, the outline of a box or a point, after the name of its REGION, if it has one: «Casa de Campo: rectangle of
	longitude...»."""
	name = region.get('name')
	return f'{str(name).strip()}: {text[0].lower()}{text[1:]}' if name not in (None, '') else text


def _box_text(box):
	w, s, e, n = (_coord(x) for x in box)
	return f'Rectangle of longitude {w} to {e} and latitude {s} to {n}'


def _region_text(region, names):
	if 'wdpa_id' in region:
		ids = region['wdpa_id'] if isinstance(region['wdpa_id'], list) else [region['wdpa_id']]
		return '; '.join(f'{names[str(i)]} (WDPA {i})' if str(i) in names else f'Protected area WDPA {i}'
		                 for i in ids)
	if 'wdpa_name' in region:
		return f"Protected area “{region['wdpa_name']}”"
	if 'ecoregion_id' in region:
		return '; '.join(f'{areas.ecoregion_name(i)} (ecoregion {i} of RESOLVE Ecoregions 2017)'
		                 if areas.ecoregion_name(i) else f'Ecoregion {i} of RESOLVE Ecoregions 2017'
		                 for i in _codes(region['ecoregion_id']))
	if 'ecoregion_at' in region:
		lon, lat = region['ecoregion_at']
		return f'Ecoregion of the point {_coord(lat)}, {_coord(lon)} (lat., lon.)'
	if 'biome_id' in region:
		return '; '.join(f'{areas.biome_name(c)} (biome {c} of RESOLVE Ecoregions 2017)'
		                 if areas.biome_name(c) else f'Biome {c} of RESOLVE Ecoregions 2017'
		                 for c in _codes(region['biome_id']))
	if 'biome_at' in region:
		lon, lat = region['biome_at']
		return f'Biome of the point {_coord(lat)}, {_coord(lon)} (lat., lon.)'
	if 'country' in region:
		codes = region['country'] if isinstance(region['country'], list) else [region['country']]
		return '; '.join(f"{names.get(f'country:{str(c).upper()}', str(c).upper())} (country, FAO GAUL 2025)"
		                 for c in codes)
	for level in (1, 2):
		if f'admin{level}' in region:
			codes = region[f'admin{level}'] if isinstance(region[f'admin{level}'], list) else [region[f'admin{level}']]
			return '; '.join(f"{names[f'admin{level}:{c}']} (administrative unit, FAO GAUL 2025)"
			                 if f'admin{level}:{c}' in names else
			                 f'Administrative unit {c} of level {level} (FAO GAUL 2025)' for c in codes)
	if 'admin3' in region:
		return '; '.join(_municipality_text(str(c).strip().zfill(5), names) for c in _codes(region['admin3']))
	if 'island_at' in region:
		lon, lat = region['island_at']
		return f'Island at the point {_coord(lat)}, {_coord(lon)} (lat., lon.)'
	if 'sea' in region:
		return '; '.join(_sea_text(c, names) for c in _sea_codes(region['sea']))
	if 'sea_at' in region:
		lon, lat = region['sea_at']
		return f'Sea at the point {_coord(lat)}, {_coord(lon)} (lat., lon.; IHO sea areas, Marine Regions)'
	if 'basin_id' in region or 'basin_at' in region:
		up = ', with every basin upstream' if region.get('upstream') else ''
		if 'basin_at' in region:
			lon, lat = region['basin_at']
			return (f"Watershed of level {areas.basin_level(region.get('level'))} of HydroBASINS at the point {_coord(lat)}, {_coord(lon)} "
			        f'(lat., lon.){up}')
		return '; '.join(f'Watershed {c} of HydroBASINS{up}' for c in areas.basin_ids(region['basin_id']))
	if 'bbox' in region:
		return _named_text(region, _box_text(region['bbox']))
	if region.get('boxes') is not None:
		return '; '.join(_named_text({'name': name}, _box_text(box)) for name, box in region['boxes'].items())
	if 'point' in region:
		lon, lat = region['point']
		where = f"{lat:.5f}, {lon:.5f}"
		if not region.get('buffer'):
			return _named_text(region, f'Pixel at {where} (lat., lon.)')
		return _named_text(region, f"Circle of {_num(region['buffer'])} m radius at {where} (lat., lon.)")
	if any(region.get(k) is not None for k in perimeters.KEYS):  # official perimeters (EMS, EFFIS, WFS, the web)
		return perimeters.text(region)
	if 'file' in region:
		return names.get(str(region['file'])) or f"File {os.path.basename(str(region['file']))}"
	if 'geojson' in region:
		g = region['geojson']
		n = len(g.get('features', [])) if isinstance(g, dict) and g.get('type') == 'FeatureCollection' else 1
		return f'GeoJSON geometry ({n} feature{"s" if n != 1 else ""})'
	return str(region)


def _item(item, n, names, annex, refs=(), es=None):
	"""The section of the result N of the report, in Spanish with ES (monitoreo.report_es)."""
	t = _words(es)
	tool, args, result = item['tool'], item.get('args') or {}, item.get('result')
	title = item.get('title') or item_title(tool, args, result if isinstance(result, dict) else None)
	if es:
		title = es.title(item, title)
	out = [f'<section class="result"><h2>{n}. {_e(title)}</h2><dl>']
	facts = item_facts(tool, args, result, names) + view_facts(item)
	if refs:
		facts.append(('References', ', '.join(f'[{i}]' for i in refs) + ' (at the end)'))
	if es:
		facts = [es.fact(k, v, args, result, names) for k, v in facts]
	out += [f'<dt>{_e(k)}</dt><dd>{_e(v)}</dd>' for k, v in facts]
	out.append('</dl>')
	image = es and item.get('image_es') or item.get('image') or (result.get('chart') or result.get('thumbnail') if isinstance(result, dict) else None)
	gif = result.get('gif') if tool == 'timelapse' and isinstance(result, dict) else None
	if isinstance(gif, str) and os.path.isfile(gif) and os.path.getsize(gif) <= MAX_GIF:
		image = gif  # the animation itself, not its last frame (that of the card of the MCP server)
	if image:
		src = image if str(image).startswith('data:') else _data_url(image) if os.path.exists(image) else None
		if src:
			out.append(f'<figure><img src="{src}" alt="{_e(title)}">')
			style = map_style(tool, args, result)
			if style:
				out.append(_class_legend(style['classes'], es) if style.get('classes') else _legend(
					{**result, **({'palette': None} if style.get('text') and result.get('min') is None else {}), **style},
					es))
			if isinstance(item.get('under'), dict):  # a view of the map over the true colour of its images
				out.append(_legend({**item['under'], **map_style('rgb_map', args, item['under'])}, es))
			out.append('</figure>')
	out += [_class_figure(m, es) for m in item.get('class_maps') or []]  # where the hectares are: to check them
	table = item_table(tool, result, args) if item.get('table', True) else None
	episodes = episodes_table(result, args) if tool == 'anomalies' and item.get('table', True) else None
	if es:
		table = es.table(table)
		episodes = episodes and (es.episodes(episodes[0]), *es.table(episodes[1:]))
	if episodes:  # before the steps: what was unusual
		caption, labels, rows = episodes
		if len(rows) <= MAX_ROWS:
			out.append(f'<p class="note">{_e(caption)}.</p>' + (_table(labels, rows) if rows else ''))
		else:
			out.append(f'<p class="note">{t("Table of {} episodes: in the annex (table {}, episodes).").format(len(rows), n)}</p>')
			annex.append(f'<h3>{t("Table {}, episodes.").format(n)} {_e(title)}</h3>' + _table(labels, rows))
	if table:
		labels, rows = table
		if len(rows) <= MAX_ROWS:
			out.append(_table(labels, rows))
		else:
			part = f" ({t(result['rows_note'])})" if tool == 'anomalies' and result.get('rows_note') else ''
			out.append(f'<p class="note">{t("Table of {} rows: in the annex (table {}).").format(len(rows), n)}{_e(part)}</p>')
			annex.append(f'<h3>{t("Table {}.").format(n)} {_e(title)}</h3>' + _table(labels, rows))
	if tool == 'trend_table' and isinstance(result, dict) and result.get('regional') and (
			not result.get('region_differences') or not item.get('table', True)):  # of several regions: whether they differ
		from .trends import regions_note
		note = regions_note(result, float(args.get('alpha') or 0.05), 'es' if es else 'en')
		out.append(f'<p class="note">{_e(note)}</p>' if note else '')
	if isinstance(result, dict) and result.get('tide_note'):  # the tide taken out of the yearly values
		out.append(f'<p class="note">{_e(tides.note(result.get("tide"), "es" if es else "en") or result["tide_note"])}</p>')
	differences = differences_table(result) if tool == 'trend_table' and item.get('table', True) else None
	if differences:  # whether the trend differs between the zones: under the trend of each one
		caption, labels, rows = differences
		if es:
			from .trends import regions_note, zones_note
			alpha = float(args.get('alpha') or 0.05)
			caption = regions_note(result, alpha, 'es') if result.get('region_differences') else zones_note(result['zone_differences'], alpha, 'es')
			labels, rows = es.table((labels, rows))
		note = f'<p class="note">{_e(caption)}</p>'
		if len(rows) <= MAX_ROWS:
			out.append(note + (_table(labels, rows) if rows else ''))
		else:
			out.append(note + f'<p class="note">{t("Table of {} differences: in the annex (table {}, differences).").format(len(rows), n)}</p>')
			annex.append(f'<h3>{t("Table {}, differences.").format(n)} {_e(title)}</h3>' + _table(labels, rows))
	files = [result.get(k) for k in ('csv', 'differences_csv', 'file') if isinstance(result, dict) and result.get(k)]
	if files:
		# their names: the folder may have the name of the user, and the report goes to others
		names_of = [re.split(r'[\\/]', str(f))[-1] for f in files]
		out.append(f'<p class="note">{t("Files:")} ' + ' · '.join(_e(f) for f in names_of) + '</p>')
	links = manual_links(args, result)
	if links:  # what each variable is: its section of the manual (the wiki)
		out.append(f'<p class="note">{t("What it is (manual of MonitorEO):")} ' + ' · '.join(
			f'<a href="{_e((es and link.get("url_es")) or link["url"])}">{_e(es.heading(link["title"]) if es else link["title"])}</a>' for link in links) + '</p>')
	call = python_call(tool, args)
	if call:
		out.append(f'<h3>{t("To reproduce it in Python")}</h3><code>import monitoreo.services as mo<br>{_e(call)}</code>')
	out.append('</section>')
	return ''.join(out)


def _class_figure(m, es=None):
	"""The figure of the map M of the classes of an area by class ({'image', 'title', 'title_es', 'classes'}): what it is and
	its legend, with the breaks."""
	title = (es and m.get('title_es')) or m['title']
	return (f'<figure class="classes"><figcaption>{_e(title)}</figcaption><img src="{m["image"]}" alt="{_e(title)}">'
	        f'{_class_legend(m["classes"], es)}</figure>')


def manual_links(args, result=None):
	"""The sections of the manual (the wiki) that explain the variables of a result: its manual or, for a result
	without it, those of its arguments ARGS (see monitoreo.wiki.variable_links)."""
	from . import wiki
	links = result.get('manual') if isinstance(result, dict) else None
	return [link for link in links or wiki.variable_links(args) if isinstance(link, dict) and link.get('url')]


# the base maps of the interactive map of the assistant, to draw its views (map_view): tiles {z}/{x}/{y}, or WMS
BASEMAPS = {
	'osm': {'name': 'OpenStreetMap', 'tiles': 'https://tile.openstreetmap.org/{z}/{x}/{y}.png', 'max': 19,
	        'credit': '© OpenStreetMap contributors'},
	'eox': {'name': 'Sentinel-2 cloudless 2023 by EOX (s2maps.eu, modified Copernicus Sentinel data)', 'max': 15,
	        'tiles': 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2023_3857/default/g/{z}/{y}/{x}.jpg',
	        'credit': 'Sentinel-2 cloudless 2023, EOX (Copernicus)'},
	'pnoa': {'name': 'PNOA orthophoto (IGN)', 'max': 20, 'credit': 'PNOA © Instituto Geográfico Nacional',
	         'wms': 'https://www.ign.es/wms-inspire/pnoa-ma?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&STYLES=&'
	                'LAYERS=OI.OrthoimageCoverage&CRS=EPSG:3857&WIDTH=256&HEIGHT=256&FORMAT=image/jpeg&BBOX={bbox}'},
}
TILE = 256
WEB_MERCATOR = 20037508.342789244


def map_view(bounds, zoom, overlay, base='osm', opacity=0.85, marker=None, max_pixels=4096 ** 2):
	"""A PNG (data: URL) of a view of the interactive map: the tiles of the base map BASE (see BASEMAPS) and, over
	them with OPACITY, those of OVERLAY (the template {z}/{x}/{y} of the tiles of Earth Engine; or a list of them,
	drawn in its order, e.g. the true colour of the images under the map of the variable, with OPACITY a number for all
	or a list, one each), over BOUNDS [w, s, e, n] at ZOOM, with MARKER ([lon, lat]) circled and the credits of the
	base map."""
	import io
	from concurrent.futures import ThreadPoolExecutor
	from PIL import Image, ImageDraw, ImageFont
	w, s, e, n = bounds
	zoom = int(zoom)
	(x0, y0), (x1, y1) = _pixel(w, n, zoom), _pixel(e, s, zoom)
	width, height = int(round(x1 - x0)), int(round(y1 - y0))
	if width <= 0 or height <= 0 or width * height > max_pixels:
		raise ValueError('the view of the map is too big: zoom in')
	tiles = [(tx, ty) for tx in range(int(x0 // TILE), int((x1 - 1) // TILE) + 1)
	         for ty in range(int(y0 // TILE), int((y1 - 1) // TILE) + 1)]
	b = BASEMAPS.get(base) or BASEMAPS['osm']
	overlays = [overlay] if isinstance(overlay, str) else list(overlay)
	opacities = list(opacity) if isinstance(opacity, (list, tuple)) else [opacity] * len(overlays)

	def get(url):
		if not str(url).startswith('https://'):  # the base maps and the tiles of Earth Engine are https
			return None
		try:
			req = urllib.request.Request(url, headers={'User-Agent': f'MonitorEO/{__version__} '
			                                                        '(+https://github.com/monitoreo-obsnev/monitoreo)'})
			# only https (checked above): the warning of Bandit about file:/ and other schemes does not apply
			with urllib.request.urlopen(req, timeout=30) as r:  # nosec B310
				return Image.open(io.BytesIO(r.read())).convert('RGBA')
		except Exception:  # a missing tile leaves its place empty
			return None

	def urls(tx, ty):
		z = min(zoom, b['max'])  # beyond the zoom of the base map: its tile of a lower zoom, cut and enlarged
		k = 2 ** (zoom - z)
		if 'wms' in b:
			size = 2 * WEB_MERCATOR / 2 ** zoom
			bbox = f'{-WEB_MERCATOR + tx * size},{WEB_MERCATOR - (ty + 1) * size},{-WEB_MERCATOR + (tx + 1) * size},' \
			       f'{WEB_MERCATOR - ty * size}'
			base_url = b['wms'].format(bbox=bbox)
		else:
			base_url = b['tiles'].format(z=z, x=tx // k, y=ty // k)
		return base_url, [o.format(z=zoom, x=tx, y=ty) for o in overlays], k, (tx % k, ty % k)

	with ThreadPoolExecutor(8) as pool:
		got = list(pool.map(lambda t: (t, urls(*t)), tiles))
		images = list(pool.map(lambda g: (get(g[1][0]), [get(u) for u in g[1][1]]), got))
	canvas = Image.new('RGBA', (width, height), (240, 240, 240, 255))
	for ((tx, ty), (_, _, k, (dx, dy))), (base_tile, overs) in zip(got, images):
		at = (int(tx * TILE - x0), int(ty * TILE - y0))
		if base_tile is not None:
			if k > 1:
				part = TILE // k
				base_tile = base_tile.crop((dx * part, dy * part, (dx + 1) * part, (dy + 1) * part)).resize((TILE, TILE))
			canvas.paste(base_tile, at)
		for over, share in zip(overs, opacities):  # the first one at the bottom
			if over is None:
				continue
			alpha = over.getchannel('A').point(lambda v, share=share: int(v * share))
			over.putalpha(alpha)
			layer = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
			layer.paste(over, at)
			canvas = Image.alpha_composite(canvas, layer)
	draw = ImageDraw.Draw(canvas)
	if marker:
		mx, my = _pixel(marker[0], marker[1], zoom)
		mx, my = mx - x0, my - y0
		draw.ellipse((mx - 8, my - 8, mx + 8, my + 8), outline=(255, 138, 0, 255), width=3)
	credit = f"{b['credit']} · MonitorEO, Google Earth Engine"
	for size in (13, 11, 9):  # the credits fit in the width of the view
		try:
			font = ImageFont.load_default(size=size)
		except TypeError:  # Pillow before 10.1
			font = ImageFont.load_default()
		tw, th = draw.textbbox((0, 0), credit, font=font)[2:]
		if tw <= width - 10:
			break
	else:
		credit = b['credit']
		tw, th = draw.textbbox((0, 0), credit, font=font)[2:]
	draw.rectangle((width - tw - 10, height - th - 8, width, height), fill=(255, 255, 255, 210))
	draw.text((width - tw - 5, height - th - 5), credit, fill=(40, 40, 40, 255), font=font)
	buf = io.BytesIO()
	canvas.convert('RGB').save(buf, 'PNG', optimize=True)
	return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()


def _pixel(lon, lat, zoom):
	"""The pixel of the world at ZOOM (Web Mercator, tiles of 256) of a point."""
	n = TILE * 2 ** zoom
	lat = max(min(lat, 85.0511), -85.0511)
	return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


NONE_SIGNIFICANT = 'No significant pixel'  # the legend of a map with only its significant pixels that has none
NO_CHANGE = 'No pixel has such a change'  # the legend of a map of breaks_map without any
FIRST_YEAR = 'first year of the change of each pixel (band year); without colour, no change'
FIRST_YEAR_OPEN = FIRST_YEAR + '; ≤: that year or before, the start of the change was not seen'  # breaks.open_start
RECOVERED_PALETTE = ['d7191c', 'fdae61', 'ffffbf', 'a6d96a', '1a9641']  # 0 to 100 % of the loss recovered


def _no_pixel(info):
	"""«, no significant pixel» of the facts of a map without any (INFO: its none_significant or its fdr), with the
	smallest false discovery rate that keeps pixels."""
	return ', no significant pixel' + (f"; the smallest q that keeps pixels is {info['min_q']:.3g}"
	                                   if info.get('min_q') else '')


def map_style(tool, args, result):
	"""How the map of the GeoTIFF of a result is drawn, as in the other tools of MonitorEO: {'band' (its number),
	'classes' ([{'value', 'label', 'color', 'dnbr_min', 'dnbr_max'}], or rdnbr_min and rdnbr_max)} for the burn severity,
	its band severity with the colours of the classes of the USGS (dNBR) or of Miller & Thode 2007 (RdNBR, see
	fire.map_style), and {'band': 1, 'classes'} for a categorical layer (its classes in the map, see
	monitoreo.categorical.legend); {'band', 'min', 'max', 'palette'} for the RBR (its band rbr, with the
	reversed diverging ramp of the Earth Engine app) and the other results with colours (their first band); the map of
	the recovery (recovery_map), its band recovered_pct from 0 to 100 % with 'unit' and 'stretch'; that of the changes of
	LandTrendr (breaks_map), its band year, with 'years' true: its values are written without a comma, and with 'open_start' true the
	first one as «≤ 1986» (breaks.open_start); {'band'
	([1, 2, 3]: red, green and blue), 'min', 'max', 'text' (its legend)} for the true colour of the images (rgb_map,
	download_rgb: the three bands stretched together from min to max, without a palette); {'text'} for a map without
	any significant pixel, or without values; None for those without them."""
	from .sensors import RGB_BANDS
	if not isinstance(result, dict):
		return None
	if tool == 'burn_severity':  # as in the QGIS plugin: fire.map_style
		return fire.map_style(result.get('bands'))
	bands = result.get('bands') if isinstance(result.get('bands'), list) else []
	if tool == 'recovery_map' and 'recovered_pct' in bands:  # the share of the loss recovered, not its first band
		return {'band': bands.index('recovered_pct') + 1, 'min': 0, 'max': 100, 'palette': RECOVERED_PALETTE,
		        'unit': '%', 'stretch': {'text': 'share of the loss recovered on each pixel (band recovered_pct)'}}
	if tool == 'breaks_map' and 'year' in bands:  # the first year of the change of each pixel, the oldest the lightest
		from .trends import YEARS
		years = sorted(int(y) for y in (result.get('summary') or {}).get('years') or {})
		if not years:
			return {'text': NO_CHANGE}
		low, high = years[0], years[-1]
		from . import breaks
		style = {'band': bands.index('year') + 1, 'min': low, 'max': high if high > low else low + 1, 'palette': YEARS,
		         'unit': '', 'years': True, 'stretch': {'text': FIRST_YEAR}}
		if breaks.open_start(result.get('summary')):  # «≤ 1986»: the start of those changes was not seen
			style.update(open_start=True, stretch={'text': FIRST_YEAR_OPEN})
		return style
	if _map_classes(result):  # a categorical layer: the colour of each class, as the burn severity
		return {'band': 1, 'classes': result['classes']}
	if result.get('none_significant'):  # a trend or a z with only its significant pixels, of which it has none
		return {'text': NONE_SIGNIFICANT}
	if result.get('palette') and result.get('min') is None:  # a GeoTIFF without values
		return {'text': 'No valid pixel'}
	if result.get('palette'):
		return {'band': 1, **{k: result.get(k) for k in ('min', 'max', 'palette')}}
	if tool in ('rgb_map', 'download_rgb') or result.get('bands') == RGB_BANDS:
		return {'band': [1, 2, 3], 'min': result.get('min'), 'max': result.get('max'),
		        'text': f"True colour (red, green, blue): reflectance from {_num(result.get('min'))} to "
		                f"{_num(result.get('max'))}"}
	return None


def _map_classes(result):
	"""Whether the result of a map has the legend of its classes (a categorical layer: classes [{'value', 'label',
	'color'}]; not the classes of area_by_class, of its chart)."""
	cs = result.get('classes') if isinstance(result, dict) else None
	return isinstance(cs, list) and bool(cs) and all(isinstance(c, dict) and 'value' in c and 'color' in c for c in cs)


def class_label(c):
	"""The label of a class in a legend: of the burn severity, with the values of its index: «Low severity (dNBR 0.1 to
	0.27)», «Low severity (RdNBR 0.069 to 0.316)», as in the QGIS plugin (fire.class_label); of a categorical layer, its
	code and name, «12 Mediterranean Forests, Woodlands & Scrub»."""
	return fire.class_label(c)


def tif_preview(path, palette=None, vmin=None, vmax=None, width=900, band=1, classes=None):
	"""A PNG (data: URL) of the band BAND (default: the first) of a GeoTIFF with the colours PALETTE from VMIN to VMAX
	(default: its percentiles 1 and 99, maps.STRETCH) or, with CLASSES ([{'value', 'color' ('#rrggbb')}]), with the colour of each
	class; with three bands BAND ([red, green, blue], e.g. [1, 2, 3]: the true colour of download_rgb), their colours,
	the three stretched together from VMIN to VMAX (default: the lowest of their percentiles 2 and the highest of their
	percentiles 98, as maps.RGB_STRETCH), transparent where one has no data; at most WIDTH pixels wide; None without
	GDAL or matplotlib, or if it cannot read it."""
	try:
		import io
		import numpy as np
		from matplotlib import colors
		from matplotlib import pyplot as plt
		from osgeo import gdal
		from .maps import RGB_STRETCH, STRETCH
		gdal.UseExceptions()
		ds = gdal.Open(path)
		step = max(1, int(math.ceil(ds.RasterXSize / width)))

		def read(number):
			b = ds.GetRasterBand(number)
			a = b.ReadAsArray(buf_xsize=ds.RasterXSize // step or 1, buf_ysize=ds.RasterYSize // step or 1)
			nodata = b.GetNoDataValue()
			return np.ma.masked_invalid(np.ma.masked_equal(a, nodata) if nodata is not None else a)

		buf = io.BytesIO()
		if isinstance(band, (list, tuple)):  # the true colour: red, green and blue, with one stretch for the three
			rgb = [read(number) for number in band]
			empty = np.logical_or.reduce([np.ma.getmaskarray(a) for a in rgb])
			if empty.all():
				return None
			if vmin is None or vmax is None:
				lows, highs = zip(*(np.percentile(a.data[~empty], RGB_STRETCH) for a in rgb))
				vmin, vmax = min(lows) if vmin is None else vmin, max(highs) if vmax is None else vmax
			span = float(vmax) - float(vmin) or 1e-6
			out = np.zeros(empty.shape + (4,))
			for i, a in enumerate(rgb):
				out[..., i] = np.clip((a.filled(float(vmin)) - float(vmin)) / span, 0, 1)
			out[..., 3] = ~empty
			plt.imsave(buf, out, format='png')
			return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
		a = read(band)
		if a.count() == 0:
			return None
		if classes:  # the colour of each class (nearest pixel), transparent outside them
			rgba = _colours(a.astype('float64').filled(np.nan), {'type': 'categories', 'classes': classes})
			plt.imsave(buf, rgba, format='png')
			return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
		lo, hi = (vmin, vmax) if vmin is not None and vmax is not None else np.percentile(a.compressed(), STRETCH)
		cmap = colors.LinearSegmentedColormap.from_list('p', ['#' + c.lstrip('#') for c in palette or
		                                                      ['440154', '21918c', 'fde725']])
		cmap.set_bad(alpha=0)
		plt.imsave(buf, a, cmap=cmap, vmin=lo, vmax=hi, format='png')
		return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
	except Exception:  # a preview never breaks a result
		return None


def view_facts(item):
	"""The facts of a view of the interactive map (an item with 'view': bounds and base map)."""
	view = item.get('view')
	if not view:
		return []
	w, s, e, n = view['bounds']
	return [('Map view', f'longitude {_coord(w)} to {_coord(e)}, latitude {_coord(s)} to {_coord(n)}'),
	        ('Base map', (BASEMAPS.get(view.get('base')) or BASEMAPS['osm'])['name'])]


def _legend(result, es=None):
	"""The legend of a map: a bar from min to max with its palette or, without a palette (the true colour of the
	images, see map_style), its text; in Spanish with ES (monitoreo.report_es)."""
	if not result.get('palette'):
		text = result.get('text') and (es.legend(result['text']) if es else result['text'])
		return f'<figcaption class="legend">{_e(text)}{_how(result, es)}</figcaption>' if text else ''
	middle = bar_middle(result)
	unit = unit_text(result.get('unit'))
	low, high, middle = _num(result.get('min')), _num(result.get('max')), _num(middle) if middle else ''
	if result.get('years'):  # 1986, not 1,986
		low, high = ('≤ ' if result.get('open_start') else '') + f"{result['min']:.0f}", f"{result['max']:.0f}"
	elif es:
		unit, low, high, middle = es.unit(unit or ''), es.number(low), es.number(high), es.number(middle)
	high += f' {_e(unit)}' if unit else ''
	if frames_log(result):  # the bar of each frame is in the frame: one for all of them would not be true
		return f'<figcaption class="legend"><span>{low} – {high}</span>{_how(result, es)}</figcaption>'
	colours = ', '.join(f'#{c.lstrip("#")}' for c in bar_colours(result))
	return (f'<figcaption class="legend"><span>{low}</span>'
	        f'<span class="bar" style="background: linear-gradient(to right, {colours})">'
	        f'{f"<i>{middle}</i>" if middle else ""}</span><span>{high}</span>{_how(result, es)}</figcaption>')


def _log(result):
	"""Whether the colours of the map RESULT are on a logarithmic scale (its stretch, see maps.is_log)."""
	st = result.get('stretch')
	return isinstance(st, dict) and bool(st.get('log')) and (result.get('min') or 0) > 0


def frames_log(result):
	"""Whether RESULT is an animation whose frames have each its own range, some on a logarithmic scale
	(maps.frame_stretch): no single bar has their colours."""
	st = result.get('stretch')
	return isinstance(st, dict) and bool(st.get('log_frames'))


def bar_colours(result):
	"""The colours of the bar of the legend of the map RESULT, evenly spaced: its palette, or with a logarithmic scale
	those of its values on a logarithmic axis (maps.legend_colours)."""
	return maps.legend_colours(result['palette'], result['min'], result['max']) if _log(result) else result['palette']


def bar_middle(result):
	"""The value in the middle of the bar of a map with a logarithmic scale (the geometric mean of its ends), which tells
	it from a linear one; None with a linear scale."""
	return math.sqrt(result['min'] * result['max']) if _log(result) else None


def _how(result, es=None):
	"""How the colours of the legend of RESULT were stretched (see maps.stretch_of), after its bar."""
	st = result.get('stretch') if isinstance(result.get('stretch'), dict) else None
	text = st and st.get('text')
	return f'<span class="how">({_e(es.stretch(st) if es else text)})</span>' if text else ''


def _class_legend(classes, es=None):
	items = ''.join(f'<span class="class"><span class="swatch" style="background: {_e(c["color"])}"></span>'
	                f'{_e(es.class_label(class_label(c)) if es else class_label(c))}</span>' for c in classes)
	return f'<figcaption class="legend classes">{items}</figcaption>'


def _table(labels, rows):
	head = ''.join(f'<th>{_e(x)}</th>' for x in labels)
	body = ''.join('<tr>' + ''.join(f'<td{" class=text" if isinstance(v, str) and not _numeric(v) else ""}>'
	                                f'{_e(v)}</td>' for v in r) + '</tr>' for r in rows)
	return f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def _discarded(entry, quality):
	"""The pixels discarded by the filters of the variable of the catalog ENTRY (see _entry) with QUALITY, as the
	services apply them (sensors.filters: 'auto' resolved for each variable, the fixed filters of the SCF and the CF
	whatever the quality, none for a band its sensor has not): their names, or 'none'."""
	e = catalog.find(None, ref=entry['ref'])
	q = quality if isinstance(quality, dict) else None
	on = sensors.filters(e, q)
	names = [FILTERS[k] for k, v in on.items() if v and k in FILTERS]
	ndsi = sensors.snow_ndsi_of(e, q)
	if ndsi is not None:  # the snow also by its NDSI
		names.append(f'snow by its NDSI (green, SWIR1) of {ndsi:g} or more')
	zenith = sensors.view_zenith_of(e, q)
	if zenith is not None:  # the daily surface reflectance of MODIS: the pixels seen far from the nadir
		names.append(f'view zenith angle over {zenith:g}°')
	if sensors.reads_saturated(e):
		names.append('saturated pixels (QA_RADSAT)')
	if sensors.permanent_water_of(e, q):  # the permanent water instead of the flags of each image
		w = sensors.PERMANENT_WATER
		names = [f"permanent water (JRC Global Surface Water, water in at least {w['min']} % of the observations)"
		         if n == FILTERS['water'] else n for n in names]
	text = ', '.join(names) if names else 'none'
	if sensors.measures('water', e) and not on['water'] and sensors.fixed_filters(e) is None:  # off by default: said
		text += f" (not the water, which {e['index']} measures)"
	if e.get('water_only'):
		text += '; the land (an NDWI of 0 or less) has no data'
	return text


def _entry(variable, sensor, collection=None, ref=None):
	"""The description of a variable of the catalog (services.describe_variable: with its name and pixel filters), of
	its REF or COLLECTION when given (a collection that is not one of the variable, data of Earth Engine by their ID:
	that of the variable alone, as publish.catalog_entry), or None."""
	e = publish_entry(variable, sensor, collection, ref)
	return services.describe_variable(None, ref=e['ref']) if e else None


def _stat_label(s):
	"""The label of the column of the statistic S of region_stats that TABLES does not have, e.g. P99, Mode."""
	m = re.fullmatch(r'p(\d+(?:\.\d+)?)', str(s))
	return f'P{m.group(1)}' if m else _stat(s).capitalize()


def _stat(s):
	s = str(s)
	m = re.fullmatch(r'p(\d+(?:\.\d+)?)', s)
	return f'percentile {m.group(1)}' if m else STATS.get(s, s)


def _num(v, digits=4):
	"""A number as written in English: 1,234 (thousands), 0.1234."""
	if v is None or v == '' or (isinstance(v, float) and math.isnan(v)):
		return '–'
	if isinstance(v, bool):
		return 'yes' if v else 'no'
	if isinstance(v, int) or (isinstance(v, float) and abs(v) >= 1000):
		return f'{v:,.0f}'
	if isinstance(v, float):
		return '0' if v == 0 else f'{v:.{digits}g}'
	return str(v)


def number_es(text):
	"""A number of _num (1,234 or 0.1234) as written in Spanish: 1234 with a thin space from 10 000 on, 0,1234."""
	whole, point, decimals = text.replace(',', '').partition('.')
	digits = whole.lstrip('+-−')
	if len(digits) > 4 and digits.isdigit():
		whole = whole[:len(whole) - len(digits)] + f'{int(digits):,}'.replace(',', '\u202f')
	return whole + (',' + decimals if point else '')


def _coord(v):
	"""A longitude or a latitude in degrees to 5 decimals (about 1 m), without the zeros at its end: 40.405, -3."""
	return f'{round(float(v), 5) + 0:.5f}'.rstrip('0').rstrip('.')


def _numeric(s):
	return bool(re.fullmatch(r'[-−]?[\d,\u202f]+(\.\d+)?(e[-+]?\d+)?|–|yes|no|sí', s))


def _long_date(d):
	return f'{d.day} {MONTHS[d.month - 1]} {d.year}'


def _data_url(path):
	ext = os.path.splitext(path)[1].lower().lstrip('.')
	mime = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'svg': 'image/svg+xml'}.get(ext, f'image/{ext}')
	with open(path, 'rb') as f:
		return f'data:{mime};base64,{base64.b64encode(f.read()).decode()}'


def _e(x):
	return html.escape(_no_home(str(x)), quote=True)


def _no_home(text):
	"""TEXT with ~ instead of the home folder of the user (the path of a layer in the call that reproduces a result, the
	folder of a download): the report is given to others, and that folder has the name of the user."""
	home = os.path.expanduser('~')
	if len(home) > 3:
		for h in sorted({home, home.replace('\\', '/'), home.replace('\\', '\\\\')}, key=len, reverse=True):
			text = re.sub(r'(?<![\w.\-/\\~:])' + re.escape(h) + r'(?=[\\/]|$)', '~', text)
	return text
