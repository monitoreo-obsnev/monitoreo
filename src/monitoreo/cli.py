"""Command line of MonitorEO:

    monitoreo list [--sensor S] [--text T]           variables of the catalog
    monitoreo info VARIABLE [--sensor S]             everything about a variable
    monitoreo classes VARIABLE [--sensor S] [--text T] [--limit N] [--lang es]
                                                     the classes of a categorical layer (ECOREGION, BIOME of sensor
                                                     RESOLVE): code, name, colour and biome (without Earth Engine)
    monitoreo parks TEXT [--ramsar]                  protected areas of WDPA with TEXT in their name
    monitoreo units TEXT [--level 1|2|3] [--country ISO3]   administrative units of FAO GAUL 2025 by name; level 3:
                                                     the municipalities of Spain, of the IGN (without Earth Engine)
    monitoreo recipes [NAME]                         the recipes of the case studies (the skills of the MCP server)
    monitoreo seas TEXT                              oceans and seas (the sea areas of the IHO, Marine Regions) by
                                                     name, with their MRGID (without Earth Engine)
    monitoreo series VARIABLE --sensor S --region JSON --start D --end D [--step monthly] [--csv F] [--png F] [--doy]
    monitoreo series VARIABLE ... --doy [--interannual median] [--other-variable V [--other-sensor S]] [--ylim -1 1]
                     [--other-metric M] [--other-ylim -1 1]
                                                     the seasonal profile by day of the year: the metric between the
                                                     years of the values of each step of the year (each month, 16 days
                                                     or day), of one variable or of two on two y axes (e.g. NDSI and
                                                     NDVI)
    monitoreo recovery VARIABLE --sensor S --region JSON --start D --end D --event D
                       [--affected A --control C | --ring | --pairs JSON] [--direction decrease|increase]
                                                     severity and recovery after a disturbance (Marcos et al. 2023)
    monitoreo recovery-map VARIABLE --sensor S --region JSON --start D --end D --event D [--season MM-DD MM-DD]
                                                     the recovery on each pixel: a GeoTIFF of the metrics
                                                     (or --collection ID --band B instead of VARIABLE and --sensor)
    monitoreo breaks-map VARIABLE --sensor S --region JSON --start D --end D [--season MM-DD MM-DD] [--min-magnitude X]
                         [--sort fastest] [--max-duration 3] [--change-years 2012 2020]
                                                     the greatest change of each pixel (LandTrendr): its year,
                                                     magnitude and duration
    monitoreo ring --region JSON --out F.gpkg [--gap 150] [--width 1500] [--exclude JSON] [--within JSON]
                                                     the control ring of an affected area, matched by strata of elevation and aspect
    monitoreo accuracy-sample MAP.tif [--points N] [--out F.gpkg] [--seed 0]
                                                     a stratified random sample of a map of classes to label with
                                                     their true class (without Earth Engine)
    monitoreo adjusted-area MAP.tif SAMPLE.gpkg      the accuracy of the map and the area of each class adjusted by
                                                     its errors, with 95 % intervals (Olofsson et al. 2014)
    monitoreo calibrate-severity PLOTS.gpkg --index-field F [--cbi-field CBI] [--index dNBR] [--index-map F.tif]
                                                     the thresholds of the severity classes of a burn index from field
                                                     plots of CBI or GeoCBI, and the sensitivity of the areas to them
    monitoreo count VARIABLE --sensor S --region JSON --start D --end D [--step annual] [--csv F] [--png F]
                                                     the images and valid observations of each step, after the
                                                     pixel filters: to choose a period before analysing it
    monitoreo image VARIABLE --sensor S --region JSON --start D --end D [--out F.tif] [--rgb F.tif] [--metric median]
                    [--resolution M]                 GeoTIFF of the map of a variable aggregated in time (--out), of the
                                                     true colour of the same images (--rgb: bands red, green and blue)
                                                     or both, on the same grid
    monitoreo stats VARIABLE --sensor S --region JSON [--start D --end D] [--metric median] [--stats mean,cv,p90]
                                                     statistics of the map of a variable over each feature of the
                                                     region: mean, median, min, max, std, cv (coefficient of
                                                     variation, %) and percentiles; also the fixed layers; of a
                                                     categorical layer (ECOREGION, BIOME), the majority class (mode)
    monitoreo trend VARIABLE --sensor S --region JSON --start D --end D [--step annual|monthly|16-day]
                    [--test mk|mk-ar1|hamed-rao|tfpw] [--deseasonalize] [--no-check-metric]
                    [--tide m2] [--zones JSON] [--csv F]
                                                     seasonal trends (Mann-Kendall and Sen) of each part of the year;
                                                     with --zones (as stats), of each elevation band or land cover, and
                                                     whether they differ (the trend of their yearly difference)
    monitoreo anomalies VARIABLE --sensor S --region JSON --start D --end D [--reference D D] [--threshold Z]
                                                     standardized anomalies (z) and their episodes
    monitoreo compare VARIABLE --sensor S --region JSON --start D --end D --other-start D --other-end D [--step]
                                                     a reference period against another, by part of the year (also as
                                                     --reference D D --other D D, two dates or two years, here and in
                                                     compare-map)
    monitoreo trend-map VARIABLE --sensor S --region JSON --start D --end D [--step annual|monthly|16-day] [--part N]
                        [--test mk|mk-ar1|hamed-rao|tfpw] [--deseasonalize] [--alpha A | --fdr Q] [--min-years N] [--out F.tif]
                                                     GeoTIFF of the trend on each pixel: slope, tau, z, p_value,
                                                     intercept and n (only the significant pixels: p < A, or the
                                                     false discovery rate Q of Benjamini-Hochberg)
    monitoreo compare-map VARIABLE --sensor S --region JSON --start D --end D --other-start D --other-end D
                          [--z [--detrend] [--fdr Q]] [--out F.tif]
                                                     GeoTIFF of the difference of two periods on each pixel (with
                                                     --z, the standardized anomaly and its p-value; --detrend:
                                                     against the line of the reference years; --fdr: only
                                                     the pixels significant at the false discovery rate Q)
    The commands that take dates take --season MM-DD MM-DD too: only those days of each year, e.g. 06-01 09-30
    The commands of a variable (and burn) take the pixel filters: --no-clouds, --no-snow, --no-aerosols and
    --water qa|permanent|off (the water flagged in each image, the permanent water of the JRC Global Surface Water,
    or none; burn: permanent by default)
    monitoreo areas --region JSON --landcover MAP [--year Y] [--other-year Y2] [--csv F] [--png F]
    monitoreo areas VARIABLE --sensor S --region JSON [--start D --end D] --breaks 0.2,0.4,0.6 | --trend
                    [--step annual|monthly|16-day] [--season MM-DD MM-DD] [--alpha A | --fdr Q]
    monitoreo areas ECOREGION --sensor RESOLVE --region JSON
                                                     hectares and % of each class of a land cover map, of the map of a
                                                     variable cut at some values (with --step, in each year, month or
                                                     16 days), of the trend on each pixel (with the
                                                     hectares that chance alone would give), or of the
                                                     classes of a categorical layer (ECOREGION, BIOME)
    monitoreo stats VARIABLE ... --zones '{"variable": "ELEVATION", "sensor": "Copernicus", "breaks": [1500, 2000]}'
                                                     the statistics of each band of another variable (elevation), or
                                                     of each class of a categorical layer: --zones '{"variable":
                                                     "BIOME", "sensor": "RESOLVE"}'
    monitoreo transect VARIABLE --sensor S --line '[[lon, lat], ...]' [--start D --end D] [--scale M] [--csv F]
                       [--png F]
                                                     profile of a variable along a line, with the elevation
    monitoreo figure VARIABLE --sensor S --region JSON [--start D --end D] --out F.png|F.pdf|F.svg [--dpi 300]
                                                     figure of the map for a report or a paper: grid, scale bar,
                                                     north arrow, colour ramp and credits
    monitoreo timelapse VARIABLE --sensor S --region JSON --start D --end D --out F.gif|F.mp4
                        [--step annual|monthly|16-day|daily] [--metric median] [--fps 1]
                                                     animation of a variable: a frame per step with its date
    monitoreo series --collection ID --band B [--band-scale F] [--band-offset F] [--unit U] --region JSON ...
                                                     the same with any collection of images of Earth Engine by its ID,
                                                     instead of VARIABLE and --sensor (also image, stats, trend and
                                                     compare); image and stats also take --image ID (a fixed image,
                                                     without dates) and
                                                     --terrain slope|aspect (in degrees: its unit is then degree)
                                                     or --categorical (class codes: the majority class)
    monitoreo series --collection ID --band B1,B2 --band-reducer sum|mean ...
                                                     several bands combined on each pixel: their sum or their mean
    monitoreo datasets [TEXT] [--start D] [--end D] [--bbox W S E N] [--kind image|image_collection] [--limit N]
                                                     search the Earth Engine data catalog by words (in English), dates
                                                     and area (without Earth Engine)
    monitoreo asset ID                              what an image or collection of Earth Engine is (type, bands,
                                                     units, scale, dates, how to cite it), to give it with --collection
                                                     or --image and --band
    monitoreo community [--theme T] [--text T] [--kind image|image_collection] [--limit N] [--lang es]
                                                     the themes of the GEE Community Catalog or, with --theme, --text
                                                     or --kind, its images and collections of images (ID, type, title)
    monitoreo burn --sensor S --region JSON --start D --end D --other-start D --other-end D [--season MM-DD MM-DD]
                   [--index dNBR|RBR|RdNBR] [--collection ID] [--csv F] [--out F.tif]
                   [--perimeter F.gpkg [--burned-min X] [--min-ha HA]]
                                                     burn severity of a fire: hectares of the classes of the USGS
                                                     (dNBR) or of Miller & Thode 2007 (RdNBR, also with Modis), or
                                                     statistics of the RBR, before (start to end) and after
                                                     (other-start to other-end) the fire; with --perimeter, the
                                                     polygons of the burned area, to use as a region
    monitoreo download RECIPE --area FILE|JSON --out FOLDER [--dry-run]   GeoTIFFs of a recipe of variables
    monitoreo publish REPORT.yaml [...] [--site S]   publish reports in the static viewer of results (administrators)
    monitoreo publish [--remove ID [--lang L]] [--check] [--site S]   remove a report (or one language of it),
                                                     or check the site; with nothing else, update its viewer (after
                                                     updating monitoreo) and its catalogue
    monitoreo publish --tags ID [TAG ...] [--site S]   the tags of a published report, without publishing it again
    monitoreo serve [SITE | --site S] [--port 8000]  the viewer of results on this computer
    monitoreo [--project P] projects                 the Google Cloud projects of your Google account (of
                                                     `earthengine authenticate`) registered in Earth Engine, for
                                                     --project (P: one more to check)
    monitoreo about [--lang es]                      what MonitorEO-OBSNEV is, who funds it and how to cite it
    monitoreo mcp [--no-update]                      server MCP (stdio) for language models, at the last version
                                                     of GitHub (installed when it starts, if needed)
    monitoreo assistant [--port 8765] [--browser] [--no-update]   AI assistant in a window of its own (or
                                                     the browser), with the language model of MonitorEO, GLM (Z.ai) or
                                                     one of Ollama and the MCP server, at the last version of GitHub

The region is a JSON dictionary, or the path of a vector file (--region zones.gpkg, the same as '{"file": "zones.gpkg"}';
its features are named by their field name, or by another one with "name_field"),
e.g. '{"wdpa_id": 555513}', '{"admin2": 141938}', '{"country": "ESP"}',
'{"island_at": [2.9, 39.6]}', '{"sea": "Alboran Sea"}' or '{"sea": 3324}' (a sea area of the IHO, by its name or its
MRGID: monitoreo seas finds them), '{"sea_at": [-2.5, 36]}' (the sea at a point), '{"biome_at": [-3.3, 37.1]}' (the
biome of RESOLVE Ecoregions 2017 at a point; by its code, 1 to 14 or 99, '{"biome_id": 12}': monitoreo classes BIOME
lists them), '{"basin_id": 2080703400, "upstream": true}' or '{"basin_at": [-3.6, 37.1], "level": 8}' (a watershed of
HydroBASINS, with every basin upstream of it with "upstream": true; its outlet is that of the basin, not the point:
for the watershed of a gauge use level 12; borders of a DEM of about 450 m), '{"bbox": [-3.77, 40.405, -3.72, 40.435], "name": "Casa de Campo"}' (a box, its name optional), '{"boxes": {"Casa de Campo":
[-3.77, 40.405, -3.72, 40.435], "Coca": [-4.55, 41.2, -4.5, 41.24]}}' (several boxes, each with its name) or an official perimeter, downloaded once: '{"ems": "EMSR375"}' (the
observed event of an activation of Copernicus EMS), '{"effis_id": 17545}' (a burnt area of EFFIS: monitoreo burnt
finds them), '{"wfs": URL, "layer": "BDG:ardida_2022"}' (a layer of a WFS) or '{"url": URL}' (a vector file on the
web); any region takes "within", another region, to keep only its part
inside it, e.g. the Mediterranean biome in Spain: '{"biome_id": 12, "within": {"country": "ESP"}}' (a whole biome spans
continents: give it within a region, or MODIS or the climate at an annual step). The large areas (more than 100,000
km²: a country, a biome, most seas) are computed by default on pixels of 1 to 10 km. The Earth Engine
project is --project, the variable EE_PROJECT or (download) project: of the recipe, with the Google account of
`earthengine authenticate`; without one, it computes with the shared account of MonitorEO, where each user has research
EECUs for each month, only for research. The commands that compute warn when Earth Engine has put the project in
restricted mode (it has spent its noncommercial compute quota: computations are slow and may fail with too many
requests; with the shared account, use your own project), and when
the period begins before the first image of the data or ends (or even begins) after the last one of
data that ended in the copy of the Earth Engine data catalog, which Earth Engine may have extended since (a period that
ends before the first image, falls between Landsat 5 and Landsat 8 (without --landsat7) or begins after today is an
error that says their dates); their charts say where the values come from, in a line «Data: ...» (the Earth Engine collection and its
product level). The recipe of download is a YAML
file with the variables, their metrics and the pixel sizes of the study area and of its ecoregions (see
monitoreo.recipe). The report of publish is a YAML file with its texts and the results of an analysis (see
monitoreo.publish); the site is --site, the variable MONITOREO_SITE or ~/MonitorEO/visor.

The commands that print tables take --json: their tables as JSON on the standard output, {"rows": [...]} (and the
other tables of the command by name: episodes of anomalies, classes and stats of burn, maps and classes of landcover),
with the values unrounded (NaN as null), and the rest of what they say on the standard error, e.g.
monitoreo series NDVI --sensor Sentinel-2 --region '{"wdpa_id": 555513}' --start 2020-01-01 --end 2020-12-31 --json
| jq '.rows[].value'. The commands that write files (image, trend-map, compare-map, figure, recovery-map, breaks-map, ring) take
it too: {"files": [...]}, each file with its README, parameters, warnings and references. The errors of the arguments (a region, a date, a metric, a statistic, a variable or a sensor
that is not in the catalog...) stop the command before it connects to Earth Engine.
"""

import argparse
import contextlib
import difflib
import functools
import inspect
import json
import os
import re
import shlex
import subprocess
import sys
import threading
import warnings

from . import __released__, __version__


WHERE_HELP = ('only the pixels of the region whose variables pass these conditions, a JSON list, e.g. '
              '\'[{"variable": "ELEVATION", "sensor": "Copernicus", "min": 1500}]\' (each its variable aggregated '
              'over the period, between min and max), or without some land covers of a land cover map of a year, e.g. '
              '\'[{"landcover": "CORINE", "year": 2018, "exclude": ["water", "built"]}]\' (or only '
              'some, with "classes": ["trees"], or class codes of the map, [312]; monitoreo landcover lists the maps and the land covers), or only some classes of a categorical layer (classes), or without them '
              '(exclude), e.g. \'[{"variable": "BIOME", "sensor": "RESOLVE", "classes": [12]}]\' (monitoreo classes '
              'BIOME lists them; see the wiki, Concepts)')


def _landcover(args, services):
	"""monitoreo landcover: the land cover maps and the broad land covers of the masks; with --map, the classes of that
	map in each broad land cover."""
	from . import landcover
	d = services.landcover_maps(args.lang)
	if args.map:
		try:
			key = landcover.find(args.map)['key']
		except ValueError as e:
			sys.exit(f'ERROR: {e}')
		m = next(x for x in d['maps'] if x['key'] == key)
		print(f"{m['name']} ({m['resolution_m']} m, {m['coverage']}; years {m['years']}, by default "
		      f"{m['default_year']}): {m['how']}")
		for c in d['classes']:
			print(f"  {c['key']:<10} {c['name']}: {'; '.join(m['classes'][c['key']]) or '-'}")
		print(f"\n{d['caution']}")
		return
	_table([{'key': m['key'], 'map': m['name'], 'resolution_m': m['resolution_m'], 'coverage': m['coverage'],
	         'years': m['years'], 'default_year': m['default_year']} for m in d['maps']],
	       ['key', 'map', 'resolution_m', 'coverage', 'years', 'default_year'], 'maps')
	print()
	_table(d['classes'], ['key', 'name', 'help'], 'classes')
	print(f"\n{d['rule']} E.g. --where '[{{\"landcover\": \"CORINE\", \"year\": 2018, \"exclude\": "
	      f"[\"water\", \"built\"]}}]' (or, to keep only some, \"classes\": [\"trees\"], or codes of the map, \"classes\": [312]); monitoreo landcover --map CORINE lists the classes of a map.\n{d['caution']}")


def _where(args):
	return json.loads(args.where) if getattr(args, 'where', None) else None


# the collections of the RdNBR of MODIS (monitoreo burn --index RdNBR --sensor Modis --collection; catalog entries 146,
# Terra, the default, and 147, Aqua)
BURN_COLLECTIONS = ('MODIS/061/MOD09GA', 'MODIS/061/MYD09GA')


PERCENTILES_HELP = ('the two percentiles of the values of the map over the region between which its colour ramp is '
                    'stretched (default: 1 99)')
SENSOR_HELP = ('the sensor of VARIABLE, e.g. Sentinel-2 (monitoreo list gives those of each variable); not needed if it '
               'has only one, or with --collection')
# the metrics of the images and the statistics of the region, for any variable (composite.METRICS)
ONLY_METRIC_HELP = 'or the only metric of a variable that has one: mean of SCF and CF, days of SCD, melt of SMOD'
STEP_HELP = 'default monthly (annual for SMOD, GPP and NPP: one value per year)'
METRIC_HELP = ('how the images are summarized on each pixel: mean, median, min, max, std (standard deviation), cv '
               '(coefficient of variation: 100 x std / mean, in %%), sum, count, mode or pN (percentile N, e.g. p90); '
               'some variables have one metric of their own: days (SCD), melt (SMOD, by years), mean (SCF, CF) and '
               'min (BURNDATE)')
STAT_HELP = ('how the pixels of each feature of the region are summarized: mean, median, min, max, std (standard '
             'deviation), cv (coefficient of variation, in %%) or pN (percentile N, e.g. p90)')
TEMPORAL_HELP = ('how the images of the period are aggregated into the map: period (--metric over all the images, the default), or '
                 'annual, monthly or 16-day (--metric in each year, month or 16 days, then --interannual between the years)')
AREAS_TEMPORAL_HELP = (TEMPORAL_HELP.replace('into the map', 'into one map before the classes')
                       + '; for a table per year use --step annual')
INTERANNUAL_HELP = ('with --temporal annual, monthly or 16-day: how the years are summarized, any metric (e.g. cv: how '
                    'much the values change from year to year, in %%)')
# the options of the data of Earth Engine given by its ID, instead of VARIABLE and --sensor (see monitoreo asset)
SOURCE_OPTIONS = {'image': '--image', 'band': '--band', 'band_reducer': '--band-reducer', 'band_scale': '--band-scale',
                  'band_offset': '--band-offset', 'unit': '--unit', 'terrain': '--terrain',
                  'categorical': '--categorical'}
TREND_TESTS = ('mk', 'mk-ar1', 'hamed-rao', 'tfpw')  # monitoreo.trends.TESTS (without importing Earth Engine for the help)
TIDE_HELP = ('m2 takes the tide out of the yearly values (Sentinel-2 and Landsat, --step annual, --metric mean): the cycle of '
             '14.77 days that it has in images of the same hour, fitted to the daily values of all the years (at least 30 '
             'images). Where the images do not show it, the values stay as they are, and a warning says why')
DESEASONALIZE_HELP = ('with --step annual: each year from its monthly anomalies, every month weighing the same (not the '
                      'mean of its images, which weighs more the months with more clear images)')
MIN_YEARS_HELP = ('the pixels with data in fewer than N years are left out of the map (default: 8, or half of the years of '
                  'the period if they are fewer than 16, at least 3): the slope of few years is mostly noise')
TEST_HELP = ('the trend test: mk (Mann-Kendall, the default), mk-ar1 (corrected for years that depend on the one '
             'before), hamed-rao (its variance corrected with every significant lag, Hamed & Rao 1998) or tfpw (trend-free '
             'pre-whitening, Yue et al. 2002); the last two find more false trends than mk with the few years of the satellites')


SEASON_HELP = ('only these days of each year, e.g. 06-01 09-30 (the summer) or 12-01 02-28 (a winter, across the '
               'new year); not for the fixed layers nor --landcover, which have no dates')


def _season_option(p):
	"""Add to the subcommand P the option --season: the same for every command that takes dates."""
	p.add_argument('--season', nargs=2, metavar=('MM-DD', 'MM-DD'), help=SEASON_HELP)


def _source_options(p, image=False):
	"""Add to the subcommand P the options of the data of Earth Engine given by its ID (IMAGE: also --image and
	--terrain, for the commands that compute a fixed layer)."""
	p.add_argument('--collection', metavar='ID',
	               help='instead of VARIABLE and --sensor: the ID of a collection of images of Earth Engine with dates, '
	                    'aggregated in time like a variable (e.g. IDAHO_EPSCOR/TERRACLIMATE; monitoreo asset ID '
	                    'describes it); with VARIABLE, one of the collections of that variable in the catalog, which says the sensor')
	if image:
		p.add_argument('--image', metavar='ID',
		               help='instead of VARIABLE and --sensor: the ID of an image of Earth Engine, or of a collection of '
		                    'tiles (their mosaic), e.g. WORLDCLIM/V1/BIO: a fixed layer, without dates')
	p.add_argument('--band', help='the band of --collection' + (' or --image' if image else '') +
	                              ' (one, or several separated by commas with --band-reducer, e.g. aet,def; monitoreo '
	                              'asset ID lists them)')
	p.add_argument('--band-reducer', choices=('sum', 'mean'),
	               help='how several --band are combined into one value on each pixel where all of them have data: '
	                    'their sum (e.g. 12 monthly bands into the annual total) or their mean (e.g. the depth bands '
	                    'of a soil), on the pixels of the first band')
	p.add_argument('--band-scale', type=float, metavar='F',
	               help='factor of the stored values of the band (e.g. 0.1; of each band, before they are combined)')
	p.add_argument('--band-offset', type=float, metavar='F',
	               help='what is added to the values of the band after --band-scale')
	p.add_argument('--unit', help="unit of the values (after --band-scale and --band-offset) in UDUNITS, e.g. mm, degC, "
	                              "'kg m-2', 'mm day-1' or 1 (dimensionless); with several bands, that of every band "
	                              '(their sum is not turned from a rate into a total: 12 monthly bands in mm sum to '
	                              'mm)' + ('; with --terrain, none or degree' if image else ''))
	if image:
		p.add_argument('--terrain', choices=('slope', 'aspect'),
		               help='the slope or the aspect of the band of --image (e.g. of a DEM; one band), in degrees (its '
		                    'unit is then degree: give no --unit, or degree, not that of the band)')
		p.add_argument('--categorical', action='store_true', default=None,
		               help='the band of --image has class codes (a land cover map, e.g. --image ESA/WorldCover/v200 '
		                    '--band Map): never interpolated nor averaged, the majority class on bigger pixels; '
		                    'without --band-scale, --band-offset, --unit nor --terrain; stats gives its mode')
	_topographic_option(p)


TOPOGRAPHIC_HELP = ('correct the surface reflectance of Landsat for the relief before the formula (SCS+C, Soenen et '
                    'al. 2005): for mountains, to compare slopes facing and away from the sun or dates with a low sun; '
                    'not for Sentinel-2 (already corrected), flat land, water, snow, LST, SCF, SCD, SMOD, CF, MODIS or the '
                    'climate. It costs more in Earth Engine (a regression per image)')


SNOW_NDSI_HELP = ('with the snow filter, also remove the pixels of each image whose NDSI (green, SWIR1; Hall et al. '
                  '1995) is this number or more, e.g. 0.4: the patches of snow that the QA band misses (Sentinel-2 and '
                  'Landsat; not for the NDSI, SCF, SCD and SMOD, which measure snow, and not applied to the NDWI, Chl-a, NDCI and '
                  'WAVI, as open water has a high NDSI too)')


HARMONIZE_HELP = ('the surface reflectance of Landsat 5 and 7 as that of Landsat 8 and 9 (functions fitted by MonitorEO on '
                  'Landsat Collection 2), so that a '
                  'long series has no step in 2013: on by default for the Landsat variables computed from reflectances '
                  '(not LST, SCF, SCD, SMOD, CF, nor the NDWI and NDSI, which measure water and snow); --no-harmonize '
                  'turns it off. A result with values of Landsat 5 or 7 and of Landsat 8 or 9 not harmonized (turned off, or a '
                  'variable that cannot have it) gives a warning')
LANDSAT7_HELP = ('use Landsat 7 also after 2003-05-31, with the stripes without data of the failure of its scan line '
                 'corrector: more images from 2003 to 2024, and images between Landsat 5 and Landsat 8 (2012-05-05 to '
                 '2013-03-18)')
LANDSAT7_GAP_HELP = ('use Landsat 7 after 2003-05-31 only in the gap between Landsat 5 and Landsat 8, its images of '
                     '2011-11-18 to 2013-03-17 (quality landsat7 "gap")')
LANDSAT7_FILL_HELP = ('use Landsat 7 after 2003-05-31 only in the steps that Landsat 5, 8 and 9 see on less than 80 %% of '
                      'the region, or on few of their days (quality landsat7 "fill"), e.g. the summers of 2008 or 2012; for the LST, until 2019')
VIEW_ZENITH_HELP = ('the daily surface reflectance of MODIS (the NDWI and LSWI with --collection MODIS/061/MOD09GA or '
                    'MYD09GA, the RdNBR and the cloud frequency CF of MODIS): keep only the pixels seen at this view '
                    'zenith angle (degrees, band SensorZenith) or less; default 40; off: no limit')
MIN_COVERAGE_HELP = ('leave without value the steps whose valid pixels (after the pixel filters) are less than this '
                     'fraction of the pixels of the region, e.g. 0.5; the CSV gets their coverage')
MIN_COVERAGE_SERIES_HELP = MIN_COVERAGE_HELP + (' (default: none is left out, and a warning names those that see less '
                                                'than 80 %% of what the best step sees; 0: no warning of the coverage)')
MIN_COVERAGE_LEFT_HELP = MIN_COVERAGE_HELP + (' (default: those that see less than 80 %% of what the best step sees are '
                                              'left out, with a warning; 0 keeps them all)')
COMMON_PIXELS_HELP = ('compare common pixels: subtract from each pixel its own mean of the reference (in trend, of all the '
                      'years) before averaging the region, so that a step that sees only part of it is compared with that '
                      'same part (--stat mean; not daily)')


EXCLUDE_HELP = ('a region left out of the ring: other fires or disturbances, e.g. \'{"effis_id": [203085]}\'; or effis, with '
                'a burnt area of EFFIS as the region: every other one of the period inside the ring')


def _ring_options(p, name='--ring', help=None):
	"""The options of the control ring (monitoreo.control) of the parser P (HELP: that of the option NAME)."""
	p.add_argument(name, action='store_true',
	               help=help or 'the region is the affected area: also the series of a control ring around it (its '
	                            'pixels matched by strata of elevation and aspect) and of their difference')
	p.add_argument('--ring-gap', type=float, metavar='M', help='metres between the affected area and the ring (150)')
	p.add_argument('--ring-width', type=float, metavar='M', help='width of the ring in metres (1500)')
	p.add_argument('--ring-exclude', metavar='JSON', help=EXCLUDE_HELP)
	p.add_argument('--ring-within', metavar='JSON', help='a region the ring stays inside, e.g. the protected area')
	p.add_argument('--ring-match', nargs='*', metavar='VARIABLE',
	               help='fixed layers whose percentiles 5 to 95 in the affected area also keep the pixels, ELEVATION and '
	                    'SLOPE (none by default; ELEVATION with --ring-no-strata)')
	p.add_argument('--ring-strata', nargs=2, type=float, metavar=('METRES', 'SECTORS'),
	               help='the strata that match the pixels of the ring to those of the affected area: bands of elevation '
	                    'of METRES and SECTORS of aspect (0, 4 or 8; default 100 8)')
	p.add_argument('--ring-no-strata', action='store_true',
	               help='no strata: the pixels of the ring only within the percentiles 5 to 95 of the elevation of the '
	                    'affected area (the method until v0.3.146)')


def _ring(args):
	"""The option ring of the services from the options of _ring_options: None without --ring."""
	if not getattr(args, 'ring', False):
		given = [o for o in ('ring_gap', 'ring_width', 'ring_exclude', 'ring_within', 'ring_match', 'ring_strata')
		         if getattr(args, o, None) is not None] + (['ring_no_strata'] if getattr(args, 'ring_no_strata', False)
		                                                   else [])
		if given:
			sys.exit(f"ERROR: {', '.join('--' + g.replace('_', '-') for g in given)}: only with --ring")
		return None
	out = {'gap': args.ring_gap, 'width': args.ring_width,
	       'exclude': _exclude(args.ring_exclude),
	       'within': json.loads(args.ring_within) if args.ring_within else None,
	       'match': args.ring_match, 'strata': _strata(args.ring_strata, args.ring_no_strata)}
	return {k: v for k, v in out.items() if v is not None} or True


def _exclude(text):
	"""The option exclude of the control ring from its TEXT: effis, the JSON of a region, or None without it."""
	if not text:
		return None
	return 'effis' if text.strip().lower() == 'effis' else json.loads(text)


def _strata(given, off):
	"""The option strata of the control ring from --strata METRES SECTORS and --no-strata (GIVEN, OFF)."""
	if off and given:
		sys.exit('ERROR: give the strata or no strata, not both')
	if off:
		return False
	return {'elevation_step': given[0], 'aspect_classes': int(given[1])} if given else None


FILTER_HELP = {  # the pixel filters that can be turned off (sensors.FILTERS): all of them on by default
	'clouds': 'keep the pixels flagged as clouds and cloud shadows (the clouds filter, on by default, removes them)',
	'water': 'keep the pixels flagged as water (the water filter removes them). It is on by default, but already off for the '
	         'variables that measure water, its quality or its vegetation (NDWI, Chl-a, NDCI, WAVI)',
	'snow': 'keep the pixels flagged as snow and ice (the snow filter, on by default, removes them): for the NDSI, which '
	        'measures snow',
	'aerosols': 'keep the pixels flagged with high aerosol content (the aerosols filter, on by default, removes them; '
	            'Landsat 8 and 9, and the NDVI, EVI and LAI of MODIS)'}


WATER_HELP = ('the water filter: qa, the pixels flagged as water by the QA band of each image (the default, but in '
              'burn, permanent, and for the variables that measure water, off); permanent, those of the permanent water of the JRC Global Surface Water (Pekel et al. '
              '2016), as the flags of each image take dark surfaces, such as the ash of a fire, for water; off, none '
              '(as --no-water)')


def _filter_options(p):
	for f, text in FILTER_HELP.items():  # the pixel filters, as quality {filter: false} of the other tools
		p.add_argument(f'--no-{f}', dest=f'no_{f}', action='store_true', help=text)
	p.add_argument('--water', choices=('qa', 'permanent', 'off'), help=WATER_HELP)  # sensors.WATER_MODES


def _topographic_option(p):
	_filter_options(p)
	p.add_argument('--topographic-correction', action='store_true', help=TOPOGRAPHIC_HELP)
	p.add_argument('--snow-ndsi', type=float, metavar='NDSI', help=SNOW_NDSI_HELP)
	p.add_argument('--harmonize', action=argparse.BooleanOptionalAction, default=None, help=HARMONIZE_HELP)
	p.add_argument('--view-zenith', type=_view_zenith, metavar='DEGREES', help=VIEW_ZENITH_HELP)
	seven = p.add_mutually_exclusive_group()
	seven.add_argument('--landsat7', action='store_const', const=True, default=False, help=LANDSAT7_HELP)
	seven.add_argument('--landsat7-gap', dest='landsat7', action='store_const', const='gap', help=LANDSAT7_GAP_HELP)
	seven.add_argument('--landsat7-fill', dest='landsat7', action='store_const', const='fill', help=LANDSAT7_FILL_HELP)


# the themes of the data of Earth Engine outside the catalog (catalog.OTHER_THEMES), with the commands and options of
# the command line
OTHER_THEMES = {
	'earth_engine': 'any image or collection of images of Earth Engine by its ID: monitoreo asset ID describes it (its '
	                'bands, units and dates); then compute it with --collection (or --image, in monitoreo image) and '
	                '--band (several with --band-reducer)',
	'community': 'the datasets of the GEE Community Catalog by its own themes: monitoreo community lists its themes '
	             'and, with --theme or --text, their datasets; monitoreo asset ID describes one; then compute it with '
	             '--collection (or --image, in monitoreo image) and --band (several with --band-reducer)'}


def _other_theme(theme):
	"""The theme of catalog.OTHER_THEMES named THEME (its key, or its name in English or Spanish, as services read
	them), or None."""
	from . import catalog
	low = str(theme or '').strip().lower()
	return next((t for t in catalog.OTHER_THEMES if low and low in (t['key'], t['en'].lower(), t['es'].lower())), None)


def _error(e, args):
	"""The message of the error E of the services for a command that computes ARGS.source: when the data given with
	--collection have to be given as an image (the services say «give it as an image»: an image, or a collection of
	tiles without dates), with the option of the command line that does it."""
	text = f'ERROR: {e}'
	source = getattr(args, 'source', None) or {}  # (not every command has data: monitoreo ring)
	asset = None if 'variable' in source else source.get('collection')
	if asset and 'give it as an image' in str(e):
		reducer = source.get('band_reducer')
		text += (f'; in the command line, --image {asset} instead of --collection' if hasattr(args, 'image') else
		         f"; in the command line, monitoreo image --image {asset} --band {source.get('band')}"
		         f"{f' --band-reducer {reducer}' if reducer else ''} (a GeoTIFF)")
	return text


def _step_of_a_map(args, parser):
	"""The --step of compare-map as its --temporal (that of compare: compare gives a row per part of the year; a map has
	one value on each pixel): annual, the values of each year; for another one, an error that says what to give."""
	if args.step != 'annual':
		parser.error(f'--step {args.step}: compare gives a row for each part of the year, and compare-map makes one map. '
		             f'For the mean of its {"months" if args.step == "monthly" else "16-day periods"}, --temporal {args.step}; for '
		             'one part of the year, --season MM-DD MM-DD (e.g. 07-01 07-31, July); for annual totals, --step '
		             'annual --metric sum')
	if args.temporal not in ('period', 'annual'):
		parser.error(f'--step annual and --temporal {args.temporal} are two aggregations: give only one')
	args.temporal = 'period' if args.z else 'annual'  # the z is already of the values of each year


def _same_options(args, parser, skip):
	"""The options of ARGS that a command of PARSER takes too, as they are written after it in a shell: those given (not
	their defaults), without those of SKIP (their names in ARGS)."""
	out = []
	for action in parser._actions:
		value = getattr(args, action.dest, None)
		if action.dest in skip or value is None or value == action.default:
			continue
		if not action.option_strings:  # VARIABLE
			out.append(str(value))
		elif isinstance(action, argparse.BooleanOptionalAction):  # --harmonize, --no-harmonize
			out.append(action.option_strings[0 if value else -1])
		elif action.nargs == 0:  # a flag; those of one name (--landsat7, --landsat7-gap, --landsat7-fill) differ in their value
			if value == action.const:
				out.append(action.option_strings[0])
		else:
			out += [action.option_strings[0], *(str(v) for v in (value if isinstance(value, (list, tuple)) else [value]))]
	return shlex.join(out)


def _source(args, parser):
	"""The data that a command computes, as the keywords of services: VARIABLE and --sensor (a variable of the catalog;
	--collection, one of its collections), or --collection or --image and --band (any data of Earth Engine by its ID;
	several bands, separated by commas, with --band-reducer), with --band-scale, --band-offset, --unit and, for an image
	of one band, --terrain. Else the error of PARSER, before Earth Engine (those of the bands in the words of the
	services: variable.check_bands)."""
	given = {k: getattr(args, k, None) for k in SOURCE_OPTIONS}
	given = {k: v for k, v in given.items() if v is not None and v != ''}
	image = 'image' in given
	ids = '--collection or --image' if hasattr(args, 'image') else '--collection'  # --image: the commands image, stats
	if args.variable:
		if '/' in args.variable:  # an ID of Earth Engine given as a variable of the catalog (none has '/'), sensor or not
			parser.error(f'{args.variable} is not a variable of the catalog (monitoreo list): give an ID of Earth Engine '
			             f'with {ids} and --band, instead of VARIABLE (monitoreo asset ID says which)')
		from . import catalog
		args.sensor = args.sensor or catalog.only_sensor(args.variable, args.collection)  # its only one, or that of
		# --collection (CF of MODIS/061/MYD09GA: Modis): the title names it
		if not args.sensor:
			parser.error(f'give the sensor of {args.variable} (--sensor): '
			             + catalog.sensors_text(args.variable, 'monitoreo list', args.collection))
		if given:
			parser.error(f"{', '.join(SOURCE_OPTIONS[k] for k in given)}: only for the data of Earth Engine given by "
			             f'its ID ({ids} instead of VARIABLE and --sensor)')
		return dict({k: v for k, v in (('variable', args.variable), ('sensor', args.sensor),
		                               ('collection', args.collection)) if v}, **_topographic(args))
	if args.sensor:
		parser.error('--sensor is for the variables of the catalog (with VARIABLE): the data of Earth Engine given by its '
		             f'ID take {ids}, and --band')
	asset = args.collection or given.get('image')
	if not asset:
		parser.error(f'give VARIABLE and --sensor (a variable of the catalog: monitoreo list), or {ids} and --band (any '
		             'data of Earth Engine by its ID: monitoreo asset ID)')
	if args.collection and image:
		parser.error('give --collection (images with dates) or --image (a fixed image), not both')
	if 'band' not in given:
		parser.error(f'give --band: the band of {asset} (one, or several separated by commas with --band-reducer; '
		             f'monitoreo asset {asset} lists them)')
	from . import variable
	try:  # several bands without --band-reducer, --band-reducer with one band, a band twice, --terrain with several
		variable.check_bands(dict(given), asset)
	except ValueError as e:
		parser.error(str(e))
	if 'terrain' in given and not image:
		parser.error('--terrain is for --image (a fixed layer, e.g. a DEM), not for --collection')
	if given.get('categorical') and not image:
		parser.error('--categorical is for --image (a fixed map of classes, e.g. ESA/WorldCover/v200), not for '
		             '--collection')
	if getattr(args, 'topographic_correction', False):
		parser.error('--topographic-correction is for the surface reflectance of Landsat of the catalog (VARIABLE and '
		             '--sensor Landsat), not for the data of Earth Engine given by its ID')
	if getattr(args, 'snow_ndsi', None) is not None:
		parser.error('--snow-ndsi is for the variables of Sentinel-2 and Landsat of the catalog, not for the data of '
		             'Earth Engine given by its ID')
	off = ['--no-' + f for f in FILTER_HELP if getattr(args, f'no_{f}', False)]
	if off:
		parser.error(f"{', '.join(off)}: the pixel filters are for the variables of the catalog, not for the data of "
		             'Earth Engine given by its ID')
	for o in ('harmonize', 'landsat7'):
		if getattr(args, o, False):
			parser.error(f'--{o} is for the variables of Landsat of the catalog, not for the data of Earth Engine given '
			             'by its ID')
	if getattr(args, 'view_zenith', None) is not None:
		parser.error('--view-zenith is for the daily surface reflectance of MODIS of the catalog, not for the data of Earth '
		             'Engine given by its ID')
	return dict(given, **({'collection': args.collection} if args.collection else {}))


def _topographic(args):
	"""The quality of the pixel filters turned off (--no-clouds, --no-water, --no-snow, --no-aerosols), of the
	topographic correction, of the snow by its NDSI and of Landsat 5 and 7, if asked (--topographic-correction, --snow-ndsi, --harmonize or --no-harmonize, --landsat7). Without --harmonize nor
	--no-harmonize, no harmonize: on by default where it applies (sensors.OPTIONS)."""
	q = {f: False for f in FILTER_HELP if getattr(args, f'no_{f}', False)}  # --no-snow: quality {'snow': False}
	water = getattr(args, 'water', None)
	if water:  # --water qa|permanent|off (sensors.water_quality)
		if getattr(args, 'no_water', False) and water != 'off':
			raise SystemExit(f'ERROR: --no-water and --water {water}: give one of them')
		from . import sensors
		q.update(sensors.water_quality(water))
	if getattr(args, 'topographic_correction', False):
		q['topographic'] = True
	if getattr(args, 'snow_ndsi', None) is not None:
		q['snow_ndsi'] = args.snow_ndsi
	if getattr(args, 'harmonize', None) is not None:
		q['harmonize'] = bool(args.harmonize)
	if getattr(args, 'landsat7', False):
		q['landsat7'] = args.landsat7  # True, 'gap' or 'fill' (sensors.landsat7_mode)
	if getattr(args, 'view_zenith', None) is not None:
		q['view_zenith'] = args.view_zenith  # degrees, or False (off): the daily surface reflectance of MODIS
	return {'quality': q} if q else {}


def _view_zenith(text):
	"""The value of --view-zenith: a number of degrees, or False for off (sensors.view_zenith)."""
	from . import sensors
	try:
		v = sensors.view_zenith({'view_zenith': text})
	except ValueError as e:
		raise argparse.ArgumentTypeError(str(e).replace('quality view_zenith: ', '')) from None
	return False if v == 'off' else v


# --json: the tables of a command as JSON on the standard output (_table keeps them; _emit_json writes them at the
# end), and the rest of what it says on the standard error
JSON_TABLES = None


def _table(rows, cols, name='rows'):
	"""Print the ROWS with the columns COLS; with --json, keep them (with those columns, their values as computed) as
	the table NAME of the JSON that the command writes at the end."""
	if JSON_TABLES is not None:
		key, k = name, 2
		while key in JSON_TABLES:  # (a command with two tables of the same kind: rows, rows_2)
			key, k = f'{name}_{k}', k + 1
		JSON_TABLES[key] = [{c: _plain(r.get(c)) for c in cols} for r in rows]
		return
	widths = {c: max(len(c), *(len(str(r.get(c, ''))) for r in rows)) if rows else len(c) for c in cols}
	print('  '.join(c.ljust(widths[c]) for c in cols))
	for r in rows:
		print('  '.join(str(r.get(c, '')).ljust(widths[c]) for c in cols))


def _plain(v):
	"""V as JSON takes it: NaN and infinities as null, dates as text."""
	import math
	if hasattr(v, 'item') and not isinstance(v, (list, tuple, dict, str)) and getattr(v, 'ndim', 0) == 0:
		v = v.item()  # a number of NumPy: that of Python
	if isinstance(v, float) and not math.isfinite(v):
		return None
	if isinstance(v, (list, tuple)):
		return [_plain(x) for x in v]
	if isinstance(v, dict):
		return {k: _plain(x) for k, x in v.items()}
	return v if v is None or isinstance(v, (str, int, float, bool)) else str(v)


# the commands that print tables: they take --json
JSON_COMMANDS = ('list', 'classes', 'parks', 'units', 'seas', 'burnt', 'datasets', 'community', 'landcover',
                 'projects', 'series', 'recovery', 'anomalies', 'count', 'stats', 'transect', 'trend', 'compare',
                 'areas', 'timelapse', 'burn', 'run', 'adjusted-area', 'calibrate-severity')
JSON_HELP = ('print the tables as JSON on the standard output, {"rows": [...]} (and the other tables of the command '
             'by name, e.g. episodes, and "files": the files written), with their values unrounded; the rest goes to '
             'the standard error')
# the commands that write files without a table: with --json, the table files (FILE_KEYS of each result)
FILE_COMMANDS = ('image', 'trend-map', 'compare-map', 'figure', 'recovery-map', 'breaks-map', 'ring', 'accuracy-sample')
FILE_HELP = ('print the files written as JSON on the standard output, {"files": [{"file", "readme", "parameters", '
             '"warnings", "references", ...}]}; the rest goes to the standard error')
# what the table files says of each result that wrote a file (those it has): its file, what it is, its README and
# parameters, its other files, its range, its warnings and its references (their texts)
FILE_KEYS = ('file', 'name', 'title', 'readme', 'parameters', 'csv', 'chart', 'png', 'thumbnail', 'bands', 'unit', 'min',
             'max', 'resolution', 'crs', 'data_source', 'warnings', 'main_warnings', 'references', 'credits')


def _file_row(res):
	"""The row of the table files of RES, a result of the services that wrote a file (FILE_KEYS)."""
	row = {k: res[k] for k in FILE_KEYS if res.get(k) not in (None, '', [])}
	if isinstance(row.get('references'), list):  # [{'text', 'doi'...}]: their texts
		row['references'] = [r.get('text', r) if isinstance(r, dict) else r for r in row['references']]
	return {k: v for k, v in _plain(row).items() if v is not None}  # (a NaN: none)


class _FilesWritten:
	"""The services, keeping (with --json) in the table files each result that wrote a file (a dict with file)."""

	def __init__(self, services):
		self._services = services

	def __getattr__(self, name):
		import inspect
		f = getattr(self._services, name)
		if not inspect.isfunction(f) or name.startswith('_'):  # (its classes, of the errors: as they are)
			return f

		@functools.wraps(f)  # (its signature, which run reads)
		def call(*args, **kwargs):
			res = f(*args, **kwargs)
			for r in res if isinstance(res, list) else [res]:
				if isinstance(r, dict) and r.get('file') and JSON_TABLES is not None:
					JSON_TABLES.setdefault('files', []).append(_file_row(r))
			return res
		return call


def _emit_json(stdout):
	"""Write the tables kept by _table (--json) to STDOUT, the standard output of the command."""
	stdout.write(json.dumps(JSON_TABLES, ensure_ascii=False, default=str) + '\n')
	stdout.flush()


# whether the commands that compute run first until their first request to Earth Engine (_before_earth_engine): the
# tests that fake the services turn it off (their services never ask Earth Engine: the command would run twice)
CHECK_BEFORE_EARTH_ENGINE = True


class _AsksEarthEngine(BaseException):
	"""The first request to Earth Engine of the run of _before_earth_engine (a BaseException: the services that catch
	the errors of Earth Engine do not catch it)."""


def _before_earth_engine(command):
	"""Run COMMAND (a function that computes, without arguments) before connecting to Earth Engine, with its output
	dropped, until its first request to Earth Engine: an error of the arguments that the services find before asking
	Earth Engine (a region, a date, a metric, a statistic, a variable or a sensor...) then stops the command at once with
	its message, without connecting (nor asking the broker of the shared account for a token). Then the command runs
	again, connected, from the start."""
	import io
	import ee
	from ee import ee_exception
	if not CHECK_BEFORE_EARTH_ENGINE or ee.data.is_initialized():
		return
	original = ee_exception.EEException.__init__

	def asks(self, *a, **k):  # the error of a request to Earth Engine without connecting: stop there
		if a and 'not initialized' in str(a[0]):
			raise _AsksEarthEngine
		original(self, *a, **k)
	global JSON_TABLES
	tables = None if JSON_TABLES is None else dict(JSON_TABLES)
	out, err = io.StringIO(), io.StringIO()
	ee_exception.EEException.__init__ = asks
	try:
		# its warnings (of the dates of the data...) once, in the run connected: those of this run are dropped and not
		# remembered (catch_warnings clears the registry of the warnings shown)
		with warnings.catch_warnings(), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
			command()
	except _AsksEarthEngine:
		pass
	except SystemExit:  # its own error (and the usage of argparse), before Earth Engine
		sys.stdout.write(out.getvalue())
		sys.stderr.write(err.getvalue())
		raise
	except KeyError as e:  # a variable or a sensor that the catalog does not have (catalog.find); else a bug: the run
		message = str(e.args[0]) if e.args else ''  # connected shows it
		if 'not in the catalog' not in message:
			return
		sys.stdout.write(out.getvalue())
		sys.stderr.write(err.getvalue())
		sys.exit(f'ERROR: {message}')
	except Exception:  # noqa: BLE001 - any other error: the run connected says it
		pass
	finally:
		ee_exception.EEException.__init__ = original
		JSON_TABLES = tables  # the run connected keeps them again


# the options of several numbers, which also take them with commas (see _list_args)
LIST_OPTIONS = ('--bbox', '--ylim', '--other-ylim')
TEXT_LISTS = ('--breaks',)  # one text with its numbers separated by commas, which also takes them separated by spaces
NUMBERS = re.compile(r'[-+]?\.?\d[-+\d.,;eE]*')  # a number, or several with commas or semicolons, the first maybe negative


def _list_args(argv):
	"""ARGV with --bbox=W,S,E,N and --bbox W,S,E,N as --bbox W S E N, and so the other LIST_OPTIONS (--ylim=-1,1 as
	--ylim -1 1): argparse reads -3.6,36.9,... (a west below 0) as an option, but -3.6 alone as a number. The numbers of
	the TEXT_LISTS, as one text: --breaks -0.1,0.1 as --breaks=-0.1,0.1, and --breaks 0 0.05 0.1 (with spaces, as --season
	takes its days) as --breaks=0,0.05,0.1."""
	out, numbers = [], None  # numbers: those given so far to the option of TEXT_LISTS that is the last of OUT
	for a in argv:
		name, equals, value = a.partition('=')
		if numbers is not None and NUMBERS.fullmatch(a):
			numbers.append(a)
			out[-1] = f"{out[-1].partition('=')[0]}={_one_list(out[-1].partition('=')[0], numbers)}"
			continue
		numbers = None
		if equals and name in LIST_OPTIONS:
			out += [name] + [x for x in value.split(',') if x.strip()]
		elif out and out[-1] in LIST_OPTIONS and ',' in a:
			out += [x for x in a.split(',') if x.strip()]
		else:
			out.append(a)
			if name in TEXT_LISTS:
				numbers = [value] if value else []
	return out


def _one_list(option, numbers):
	"""The NUMBERS given to OPTION, separated by spaces, as a text with commas; an only one, as it is. An error if some
	have commas or semicolons inside too: 0,05 0,1 may be two numbers or four."""
	if len(numbers) == 1:
		return numbers[0]
	each = [n.strip(',;') for n in numbers]
	if any(re.search('[,;]', n) for n in each):
		sys.exit(f"ERROR: {option} {' '.join(numbers)}: separate all the numbers in the same way, with commas ({option} "
		         f"0,0.05,0.1) or with spaces ({option} 0 0.05 0.1); with decimal commas, with semicolons ({option} "
		         '"0;0,05;0,1")')
	return ','.join(each)


# those of JSON_OPTIONS that are a region: they also take the path of a vector file
REGION_OPTIONS = ('region', 'exclude', 'within', 'ring_exclude', 'ring_within', 'offset_region')
JSON_OPTIONS = ('region', 'where', 'zones', 'pairs', 'exclude', 'within', 'ring_exclude', 'ring_within',
                'offset_region', 'line')


def _check_json(args):
	"""Exit with an error that names the option when one of the JSON_OPTIONS given is not valid JSON, before Earth
	Engine (a quote lost by the shell would fail later, after connecting, with an error of Python). A region
	(REGION_OPTIONS) that is the path of an existing file is left in ARGS as its JSON, {"file": path}."""
	for name in JSON_OPTIONS:
		value = getattr(args, name, None)
		if name in ('exclude', 'ring_exclude') and str(value).strip().lower() == 'effis':
			continue
		if value:
			try:
				json.loads(value)
			except ValueError as e:
				option, hint = '--' + name.replace('_', '-'), ''
				if name in REGION_OPTIONS and '{' not in value:  # a path, not a JSON with an error
					path = os.path.expanduser(value.strip())
					if os.path.exists(path):  # (a folder too: a .gdb)
						setattr(args, name, json.dumps({'file': path}, ensure_ascii=False))
						continue
					example = json.dumps({'file': value.strip()}, ensure_ascii=False)
					hint = f", nor the path of a file: there is no {path}. For a vector file, use {option} FILE or '{example}'"
				sys.exit(f'ERROR: {option} is not valid JSON ({e}){hint}')


# the FutureWarning of google.api_core (a library of Earth Engine) with a grpcio older than 1.83, 4 lines in every command:
# MonitorEO does not use grpcio, and the user of a command can do nothing with it (environment.yml asks for a newer one)
GRPCIO_WARNING = r'Package [^,]* depends on [^,]*\bgrpcio\b'


def main(argv=None):
	"""The command line: monitoreo COMMAND ... (see the docstring of this module)."""
	global JSON_TABLES, ARGS
	JSON_TABLES = ARGS = None
	warnings.filterwarnings('ignore', message=GRPCIO_WARNING, category=FutureWarning)  # only that one, before ee is imported
	stdout = sys.stdout
	try:
		out = _main(argv)
		sys.stdout = stdout  # (--json: the rest went to the standard error)
		if JSON_TABLES is not None:
			_emit_json(stdout)
		_flush(stdout)  # what is left, here, where a closed pipe is caught (not when Python ends)
	except SystemExit:  # an error, or --help: what it printed too
		_flush(stdout)
		raise
	except ImportError as e:
		from .areas import gdal_message, is_gdal_missing
		if not is_gdal_missing(e):
			raise
		sys.exit(f'ERROR: {gdal_message()}')
	except BrokenPipeError:
		_flush(stdout, '\n')  # it ends here if who read the output closed it, which only writing to it says
		raise  # another connection (that of Earth Engine)
	except Exception as e:  # an error of Earth Engine: what is wrong and what to do, without a traceback
		if 'ee' not in sys.modules or not isinstance(e, sys.modules['ee'].EEException):
			raise
		_flush(stdout)
		sys.exit(_earth_engine_error(e, ARGS))
	finally:
		sys.stdout = stdout
	return out


def _earth_engine_error(error, args):
	"""The two lines of an ERROR of Earth Engine (ee.EEException) in the command of ARGS: what is wrong, and what to do. When
	the computation is too big, or Earth Engine is busy, how to ask for less with the options that the command has; else, the
	command that gives them."""
	from . import timeseries
	text = ' '.join(str(error).split()).rstrip('.')
	text = f'ERROR: {text}' if 'earth engine' in text.lower() else f'ERROR: Earth Engine: {text}'
	if re.search(r'\bquota\b', text, re.I):
		return f'{text}\ntry again later, or with your own Earth Engine project (--project YOUR_PROJECT)'
	# (the codes as words: not the 500 of sur_refl_500m)
	busy = any(re.search(rf'\b{re.escape(s)}\b', text, re.I) for s in timeseries.RETRY_ERRORS)
	if not (busy or timeseries.too_big(error)):
		return f'{text}\nsee monitoreo {args.cmd} --help' if args else text
	less = []
	if getattr(args, 'topographic_correction', False):
		less.append('the same without --topographic-correction')
	if getattr(args, 'start', None):
		less.append('a shorter period (--start, --end)')
	pixel = next((f'--{o}' for o in ('resolution', 'scale') if hasattr(args, o)), None)
	if pixel:
		less.append(f'a bigger pixel ({pixel}, in metres)')
	if getattr(args, 'region', None):
		less.append('a smaller region')
	ask = f"ask for less: {', or '.join(less)}" if less else ''
	later = 'try again in some minutes, as Earth Engine may be busy' if busy else ''
	return f"{text}\n{'; or '.join(x for x in (ask, later) if x) or 'ask for less at once'}"


CLOSED_PIPE = 141  # the exit code of a program whose output was closed (128 + SIGPIPE), as the shells give it


def _flush(stream, end=''):
	"""Write END and what is left of STREAM, the standard output. If its reader closed it (monitoreo ... | head), which is not an
	error of the command, end without a traceback: what is left goes nowhere, so that Python does not fail again
	writing it when it ends (as the documentation of Python on SIGPIPE says)."""
	try:
		if stream is not None:
			stream.write(end)
			stream.flush()
	except BrokenPipeError:
		try:
			null = os.open(os.devnull, os.O_WRONLY)
			os.dup2(null, stream.fileno())
			os.close(null)
		except (OSError, ValueError):  # a stream without a file
			pass
		sys.exit(CLOSED_PIPE)


# the options that say the same thing with another name in another command (or in another program): an unknown option
# of a group suggests the one of its group that the command has, before the closest in letters
SAME_OPTIONS = (('--scale', '--resolution', '--res', '--pixel', '--pixel-size'),
                ('--out', '--output', '--path', '--file', '--csv'), ('--png', '--chart', '--plot', '--figure'),
                ('--start', '--from', '--begin', '--since'), ('--end', '--to', '--until'),
                ('--sensor', '--satellite'), ('--region', '--area', '--roi', '--aoi'), ('--stat', '--stats'),
                ('--vmin', '--min'), ('--vmax', '--max'))


# the options of a period as two dates or two years, by command
TWO_DATES = {'anomalies': ('--reference',), 'compare': ('--reference', '--other'), 'compare-map': ('--reference', '--other')}


def _reference_error(command, given, option='--reference'):
	"""The error of the period GIVEN (the values of OPTION, --reference or --other) to the parser COMMAND."""
	command.error(f'{option} takes two dates (YYYY-MM-DD) or two years, not ' + (
		', '.join(f'"{x}"' for x in given) or 'none'))


def _two_values(given, commands):
	"""The error of a --reference (or --other) with fewer than two values in the arguments GIVEN of a command of TWO_DATES
	(COMMANDS: the parser of each one), which argparse would only say to expect two."""
	name = next((g for g in given if g in commands), None)
	for option in TWO_DATES.get(name, ()):
		if option in given:
			values = given[given.index(option) + 1:][:2]
			values = values[:next((i for i, v in enumerate(values) if v.startswith('--')), 2)]
			if len(values) < 2:
				_reference_error(commands[name], values, option)


def _periods_options(p):
	"""The options of the two periods of compare and compare-map in their parser P, besides --start and --end: those of the other
	one, and both as the anomalies take their reference (see _periods)."""
	p.add_argument('--other-start', help='first day of the other period')
	p.add_argument('--other-end')
	p.add_argument('--reference', nargs=2, metavar=('FIRST', 'LAST'),
	               help='the reference period in one option, instead of --start and --end: two dates (YYYY-MM-DD) or two '
	                    'years, e.g. 2001 2020')
	p.add_argument('--other', nargs=2, metavar=('FIRST', 'LAST'),
	               help='the other period in one option, instead of --other-start and --other-end: two dates or two years, e.g. '
	                    '2024 2024')


def _periods(args, parser):
	"""The --reference and the --other of ARGS (compare, compare-map) as their --start and --end, --other-start and --other-end; the
	error of PARSER if a period is missing, or given in both ways."""
	from . import anomalies
	missing = []
	for option, first, last in (('reference', 'start', 'end'), ('other', 'other_start', 'other_end')):
		given = getattr(args, option)
		names = [f"--{x.replace('_', '-')}" for x in (first, last)]
		if given:
			twice = [n for n, x in zip(names, (first, last)) if getattr(args, x) is not None]
			if twice:
				parser.error(f"--{option} is {' and '.join(names)}: give it without {' or '.join(twice)}")
			try:
				days = anomalies.reference_days(given)
			except ValueError:
				_reference_error(parser, given, f'--{option}')
			setattr(args, first, days[0].isoformat())
			setattr(args, last, days[1].isoformat())
		lacks = [n for n, x in zip(names, (first, last)) if getattr(args, x) is None]
		if lacks:
			missing.append(' and '.join(lacks) + (f' (or --{option} FIRST LAST)' if len(lacks) == 2 else ''))
	if missing:
		parser.error(f"the following arguments are required: {', '.join(missing)}")


class Parser(argparse.ArgumentParser):
	"""A parser (also those of its subcommands) whose errors are not under the lines of its usage, some 25 in series: the
	error, and the command that gives them."""

	def error(self, message):
		self.exit(2, f'{self.prog}: error: {message}\nsee {self.prog} --help\n')


def _unknown_options(unknown, command):
	"""The error of the arguments UNKNOWN to the parser COMMAND of a subcommand, with the closest of its options."""
	options = [o for a in command._actions for o in a.option_strings if o.startswith('--')]
	hints = []
	for name in [u.partition('=')[0] for u in unknown if u.startswith('--')]:
		groups = [group for group in SAME_OPTIONS if name in group]  # not the closest in letters: it says something else
		close = [o for group in groups for o in group if o in options][:1] if groups else \
			difflib.get_close_matches(name, options, 1, 0.75)
		if close:
			hints.append(f"{close[0]} instead of {name}")
	return f"unrecognized arguments: {' '.join(unknown)}" + (f" (perhaps {', '.join(hints)}?)" if hints else '')


ARGS = None  # the arguments of the command that runs, for the message of its error (_earth_engine_error)


def _main(argv):
	global JSON_TABLES, ARGS
	from . import about
	parser = Parser(prog='monitoreo', description=about.DESCRIPTION['en'],
	                                 epilog=f"{about.ACKNOWLEDGEMENTS['en']} How to cite: {about.CITATION} "
	                                        f"{about.DISCLAIMER_TITLE['en']}: {about.DISCLAIMER['en']}")
	parser.add_argument('--version', action='version', version=f'{__version__} (released {__released__})')
	parser.add_argument('--project', help='Earth Engine project, with your account of `earthengine authenticate` '
	                    '(default: EE_PROJECT; none: the shared account of MonitorEO)')
	sub = parser.add_subparsers(dest='cmd', required=True)
	p = sub.add_parser('list', help='variables of the catalog')
	p.add_argument('--sensor')
	p.add_argument('--theme', help='only those of a theme: vegetation, water, snow, fire, energy, atmosphere, climate, '
	                               'terrain or ecosystems (other data of Earth Engine: monitoreo asset and monitoreo '
	                               'community)')
	p.add_argument('--text')
	p.add_argument('--lang', default='en', choices=('en', 'es'))
	info = p = sub.add_parser('info', help='everything about a variable')
	p.add_argument('variable')
	p.add_argument('--sensor')
	p = sub.add_parser('classes', help='the classes of a categorical layer (ECOREGION, BIOME of sensor RESOLVE): their '
	                                   'code (for --where with classes or exclude, and for --zones), name, colour and '
	                                   'biome (without Earth Engine)')
	p.add_argument('variable', help='a categorical layer: ECOREGION or BIOME')
	p.add_argument('--sensor', default='RESOLVE', help='its sensor (default: RESOLVE)')
	p.add_argument('--text', help='only those with these words at the start of a word of their code, name or biome, '
	                              'e.g. Iberian')
	p.add_argument('--limit', type=int, help='at most this number of classes (default: all)')
	p.add_argument('--lang', default='en', choices=('en', 'es'), help='language of the names of the biomes')
	p = sub.add_parser('parks', help='protected areas of WDPA by name, with or without its accents')
	p.add_argument('text')
	p.add_argument('--limit', type=int, default=20)
	p.add_argument('--ramsar', action='store_true', help='only the Ramsar sites')
	p = sub.add_parser('units', help='administrative units of FAO GAUL 2025 by name, with or without its accents, or the '
	                                 'municipalities of Spain')
	p.add_argument('text')
	p.add_argument('--level', type=int, default=1, choices=(1, 2, 3),
	               help='1: regions, states...; 2: provinces, districts...; 3: the municipalities of Spain (of the '
	                    'IGN, without Earth Engine: --region \'{"admin3": "18134"}\')')
	p.add_argument('--country', help='ISO3 code, e.g. ESP')
	p.add_argument('--limit', type=int, default=20)
	p = sub.add_parser('recipes', help='the recipes of the case studies done with MonitorEO (its skills): the list, or '
	                                   'the text of one')
	p.add_argument('name', nargs='?', help='a recipe: its text (SKILL.md)')
	p = sub.add_parser('seas', help='oceans and seas (the sea areas of the IHO, Marine Regions) by name, without Earth '
	                                'Engine: --region \'{"sea": 3324}\' or \'{"sea": "Alboran Sea"}\'')
	p.add_argument('text')
	p.add_argument('--limit', type=int, default=20)
	p = sub.add_parser('burnt', help='burnt areas of EFFIS (from 2000) in a region or a country, the largest first: '
	                                 'their official perimeter is --region \'{"effis_id": ID}\'')
	p.add_argument('--region', help='JSON dictionary: the burnt areas that touch it (its bounding box is asked to EFFIS); '
	                             '\'{"country": "ESP"}\' is the same as --country ES')
	p.add_argument('--country', help='two-letter code, e.g. ES or PT (without --region)')
	p.add_argument('--start', help='that began from this day (YYYY-MM-DD)')
	p.add_argument('--end', help='that began until this day (YYYY-MM-DD)')
	p.add_argument('--min-area', type=float, help='hectares')
	p.add_argument('--limit', type=int, default=20)
	p = sub.add_parser('asset', help='what an image or collection of images of Earth Engine is: type, bands, units, '
	                                 'scale, dates and how to cite it (reads its metadata in Earth Engine)')
	p.add_argument('asset', metavar='ID', help="its ID, as in ee.ImageCollection('ID') (e.g. IDAHO_EPSCOR/TERRACLIMATE)")
	p = sub.add_parser('datasets', help='search the Earth Engine data catalog by words (in English), dates and area '
	                                    '(without Earth Engine)')
	p.add_argument('text', nargs='*', help='words of its title, ID, keywords or description, e.g. snow cover')
	p.add_argument('--start', help='collections of images with data from this day (YYYY-MM-DD); the images, fixed '
	                               'layers without dates, whatever their dates')
	p.add_argument('--end', help='collections of images with data until this day')
	p.add_argument('--bbox', nargs=4, type=float, metavar=('W', 'S', 'E', 'N'),
	               help='with data over this area: west, south, east and north in degrees, e.g. --bbox -3.6 36.9 -2.6 37.3 '
	                    '(or --bbox=-3.6,36.9,-2.6,37.3)')
	p.add_argument('--kind', choices=('image', 'image_collection'), help='only images or only collections of images')
	p.add_argument('--limit', type=int, default=20, help='at most this number of datasets (default 20, at most 100)')
	p = sub.add_parser('community', help='the themes of the GEE Community Catalog, or its images and collections of '
	                                     'images (without Earth Engine)')
	p.add_argument('--theme', help='only those of a theme of the catalog (its name in English or Spanish, or part of it)')
	p.add_argument('--text', help='only those with these words in their title, ID, provider or tags')
	p.add_argument('--kind', choices=('image', 'image_collection'), help='only images or only collections of images')
	p.add_argument('--limit', type=int, help='at most this number of datasets (default: all)')
	p.add_argument('--lang', default='en', choices=('en', 'es'), help='language of the names of the themes')
	p = sub.add_parser('landcover', help='the land cover maps of the land cover masks (--where with landcover, year and '
	                                     'exclude or classes), their years and the classes of each map in each broad land cover '
	                                     '(without Earth Engine)')
	p.add_argument('--map', help='only this map: its classes in each broad land cover')
	p.add_argument('--lang', default='en', choices=('en', 'es'), help='language of the names of the land covers')
	computes = {}  # the subcommands of a variable or of data of Earth Engine by its ID, for the errors of _source
	computes['series'] = p = sub.add_parser('series', help='time series of a variable over a region')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p)
	p.add_argument('--region', required=True, help='JSON dictionary, e.g. \'{"wdpa_id": 555513}\' or, with within, '
	                                                '\'{"biome_id": 12, "within": {"country": "ESP"}}\'')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--start', required=True)
	p.add_argument('--end', required=True)
	_season_option(p)
	p.add_argument('--step', help=STEP_HELP, choices=('daily', '16-day', 'monthly', 'annual'))
	p.add_argument('--metric', help=METRIC_HELP + ' (default: mean, ' + ONLY_METRIC_HELP + ')')
	p.add_argument('--stat', default='mean', help=STAT_HELP + ' (default: mean)')
	p.add_argument('--scale', '--resolution', type=float)
	p.add_argument('--csv')
	p.add_argument('--png')
	p.add_argument('--doy', action='store_true', help='the chart with a line per year over the days of the year, to '
	                                                  'compare the years (not with --step annual)')
	p.add_argument('--interannual', metavar='METRIC',
	               help='with --doy, the seasonal profile instead: a line per variable, this metric of the values of each '
	                    'step of the year (each month, 16-day period or day) in the years of the period: mean, median, '
	                    'min, max, std (sample standard deviation), cv (coefficient of variation, in %%) or pN '
	                    '(percentile N, e.g. p25) (default with --other-variable: median)')
	p.add_argument('--other-variable', metavar='VARIABLE',
	               help='with --doy: a second variable of the catalog on a right y axis of the profile (e.g. NDVI, with '
	                    'NDSI as VARIABLE), computed as VARIABLE: the same region, period, step, metrics and pixel '
	                    'filters')
	p.add_argument('--other-sensor', help='the sensor of --other-variable (default: that of --other-collection or its '
	                                       'only one, else --sensor)')
	p.add_argument('--tide', choices=('m2',), help=TIDE_HELP)
	p.add_argument('--other-collection', metavar='ID',
	               help='the collection of --other-variable, when several have it (e.g. MODIS/061/MYD09A1, the NDWI of '
	                    'MODIS of Aqua; default: the one of the catalog without collection)')
	p.add_argument('--other-metric', help='the metric of --other-variable (default: its only metric, e.g. days of SCD, '
	                                      'or else --metric)')
	p.add_argument('--ylim', nargs=2, type=float, metavar=('MIN', 'MAX'),
	               help='with --doy: the range of the (left) y axis, e.g. --ylim -1 1 (default: from the minimum to the '
	                    'maximum of the values of its variable)')
	p.add_argument('--other-ylim', nargs=2, type=float, metavar=('MIN', 'MAX'),
	               help='the range of the right y axis, that of --other-variable (default as --ylim)')
	p.add_argument('--min-coverage', type=float, metavar='FRACTION', help=MIN_COVERAGE_SERIES_HELP)
	_ring_options(p)
	computes['recovery-map'] = p = sub.add_parser('recovery-map', help='the recovery after a disturbance on each pixel: '
	                                                                   'a GeoTIFF of the metrics of Marcos et al. (2023) '
	                                                                   'of the annual series of each pixel')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p)
	p.add_argument('--region', required=True, help='JSON dictionary of the area, e.g. \'{"file": "fire.gpkg"}\'')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--start', required=True, help='first day: at least --reference-years before the event (an annual step: as '
	                                               'many whole calendar years or, with --season, complete seasons)')
	p.add_argument('--end', required=True)
	p.add_argument('--event', required=True, help='date of the disturbance, YYYY-MM-DD')
	p.add_argument('--season', nargs=2, metavar=('MM-DD', 'MM-DD'), help='only these days of each year, e.g. 07-01 09-30')
	p.add_argument('--metric', help=METRIC_HELP + ' (default: median, ' + ONLY_METRIC_HELP + ')')
	p.add_argument('--reference-years', type=int, default=3, help='years before the event of the reference (default 3)')
	p.add_argument('--equilibrium', type=float, default=0.05, help='relative change of a stable year (default 0.05)')
	p.add_argument('--resolution', '--scale', type=float, help='pixel size in metres (default: that of the data)')
	p.add_argument('--out', help='GeoTIFF of the metrics (the yearly values go to <out>_yearly.tif)')
	_ring_options(p, help='the region is the affected area: also the metrics of the pixels of a control ring around '
	                      'it (matched by strata of elevation and aspect), without the disturbance, as their distribution without it (null), '
	                      'and the band beyond_null')
	computes['breaks-map'] = p = sub.add_parser('breaks-map', help='when each pixel changed, with LandTrendr '
	                                                               '(Kennedy et al. 2010, 2018): the year, magnitude '
	                                                               'and duration of its greatest, fastest or newest change')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p)
	p.add_argument('--region', required=True, help='JSON dictionary of the area, e.g. \'{"file": "fire.gpkg"}\'')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--start', required=True, help='first day (6 years at least)')
	p.add_argument('--end', required=True)
	p.add_argument('--season', nargs=2, metavar=('MM-DD', 'MM-DD'), help='only these days of each year, e.g. 07-01 09-30')
	p.add_argument('--metric', help=METRIC_HELP + ' (default: median, ' + ONLY_METRIC_HELP + ')')
	p.add_argument('--direction', choices=['decrease', 'increase'], default='decrease',
	               help='the change of a disturbance: decrease (a loss, e.g. the NDVI after a fire; default) or increase')
	p.add_argument('--min-magnitude', type=float, metavar='VALUE',
	               help='only the changes at least this big (positive, in the unit of the variable, e.g. 0.1 of NDVI): '
	                    'every pixel has a greatest change, also its noise')
	p.add_argument('--max-duration', type=int, metavar='YEARS',
	               help='only the changes that last this at most (3: the abrupt ones, a fire or a felling, which a slow and '
	                    'greater decline of the same pixel hides); in a gap of the images, the shortest they can have been')
	p.add_argument('--change-years', nargs=2, type=int, metavar=('FIRST', 'LAST'),
	               help='only the changes that start in these years, e.g. 2012 2020')
	p.add_argument('--sort', choices=['greatest', 'fastest', 'newest'], default='greatest',
	               help='the change of a pixel with several: the greatest (default), the fastest (the shortest and, of '
	                    'those, the greatest) or the newest; with fastest and newest give --min-magnitude, or it may be '
	                    'noise')
	p.add_argument('--max-segments', type=int, default=6, help='the most segments of the model of a pixel (6)')
	p.add_argument('--recovery-threshold', type=float, default=0.25, metavar='VALUE',
	               help='LandTrendr refuses a recovery faster than 1 / VALUE years (0.25: 4 years at least; 1: a year, '
	                    'for a fast recovery such as a shrubland after a fire)')
	p.add_argument('--pval-threshold', type=float, default=0.05, metavar='P',
	               help='LandTrendr refuses the models whose F test has a greater p-value (0.05; e.g. 0.1 with few '
	                    'years)')
	p.add_argument('--resolution', '--scale', type=float, help='pixel size in metres (default: that of the data)')
	p.add_argument('--out', help='GeoTIFF of the bands year (the first year of the change, after its vertex), '
	                             'magnitude, duration_years, pre_value, rate, rmse, n_segments (a pixel whose model '
	                             'has no vertex has only rmse and n_segments 1) and year_latest (after year when the change '
	                             'falls in a gap of the images: it started in one of those years)')
	p = sub.add_parser('ring', help='the control ring of an affected area: a vector file of the '
	                                                   'affected area and the ring, and the where that matches them')
	p.add_argument('--region', required=True, help='JSON dictionary of the affected area, e.g. \'{"file": "fire.gpkg"}\'')
	p.add_argument('--out', required=True, help='vector file to write (.gpkg, .geojson or .shp)')
	p.add_argument('--gap', type=float, default=150, help='metres between the affected area and the ring (150)')
	p.add_argument('--width', type=float, default=1500, help='width of the ring in metres (1500)')
	p.add_argument('--exclude', metavar='JSON', help=EXCLUDE_HELP)
	p.add_argument('--within', metavar='JSON', help='a region the ring stays inside, e.g. the protected area')
	p.add_argument('--match', nargs='*', metavar='VARIABLE',
	               help='fixed layers whose percentiles 5 to 95 in the affected area also keep the pixels (ELEVATION, '
	                    'SLOPE; none by default, ELEVATION with --no-strata)')
	p.add_argument('--strata', nargs=2, type=float, metavar=('METRES', 'SECTORS'),
	               help='the strata that match the pixels of the ring to those of the affected area: bands of elevation '
	                    'of METRES and SECTORS of aspect (0, 4 or 8; default 100 8)')
	p.add_argument('--no-strata', action='store_true', help='no strata: only the percentiles of --match')
	computes['recovery'] = p = sub.add_parser('recovery', help='severity and recovery after a disturbance (Marcos et al. '
	                                                           '2023): S95, DIT, RRT, RET of the affected area, its control '
	                                                           'and their difference')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p)
	p.add_argument('--region', required=True, help='JSON dictionary with the affected area and the control as two '
	                                                'features, e.g. \'{"file": "zones.gpkg", "name_field": "region"}\'')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--start', required=True, help='first day: at least --reference-years before the event (an annual step: as '
	                                               'many whole calendar years or, with --season, complete seasons)')
	p.add_argument('--end', required=True)
	_season_option(p)
	p.add_argument('--event', required=True, help='date of the disturbance, YYYY-MM-DD')
	p.add_argument('--affected', help='name of the affected feature of the region (default: the only one)')
	p.add_argument('--control', help='name of the control feature: also its metrics and those of the difference')
	p.add_argument('--pairs', metavar='JSON', help='several pairs at once, instead of --affected and --control: '
	                                               '\'[["fence1", "around1"], ["fence2", "around2"]]\'')
	_ring_options(p)
	p.add_argument('--step', help=STEP_HELP, choices=('monthly', '16-day', 'annual'))
	p.add_argument('--metric', help=METRIC_HELP + ' (default: mean, ' + ONLY_METRIC_HELP + ')')
	p.add_argument('--stat', default='mean', help=STAT_HELP + ' (default: mean)')
	p.add_argument('--reference-years', type=int, default=3, help='years before the event of the reference (default 3)')
	p.add_argument('--equilibrium', type=float, default=0.05,
	               help='relative change of the yearly medians below which the series is stable, RET (default 0.05)')
	p.add_argument('--direction', choices=('decrease', 'increase'),
	               help='the direction of the change, when it is known (a drop of the NDVI after a fire or a frost); '
	                    'default: that of the median of the first year after the event, which a few extreme steps (a '
	                    'winter with snow) can turn')
	p.add_argument('--placebo', action='store_true',
	               help='also the metrics of null events, the same day of each year before the event (a placebo in '
	                    'time): the p-value of the impact and the percentile of each metric among them')
	p.add_argument('--min-coverage', type=float, metavar='FRACTION', help=MIN_COVERAGE_LEFT_HELP)
	p.add_argument('--common-pixels', action='store_true', help=COMMON_PIXELS_HELP)
	p.add_argument('--scale', '--resolution', type=float)
	p.add_argument('--csv')
	p.add_argument('--png')
	computes['anomalies'] = p = sub.add_parser('anomalies', help='standardized anomalies (z) of each step against the '
	                                                             'same part of the year in a reference period, and the '
	                                                             'episodes of consecutive anomalous steps')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p)
	p.add_argument('--region', required=True, help='JSON dictionary, e.g. \'{"wdpa_id": 555700945}\'')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--start', required=True)
	p.add_argument('--end', required=True)
	p.add_argument('--reference', nargs=2, metavar=('FIRST', 'LAST'),
	               help='reference period, two dates (YYYY-MM-DD) or two years, e.g. 2001 2020 (default: the whole period); '
	                    'one that begins before --start makes the series start with it')
	p.add_argument('--threshold', type=float, default=1.5, help='|z| of an anomalous step (default 1.5)')
	_season_option(p)
	p.add_argument('--min-years', type=int, default=3, help='reference years that a part of the year needs (default 3)')
	p.add_argument('--step', help=STEP_HELP, choices=('daily', 'monthly', '16-day', 'annual'))
	p.add_argument('--metric', help=METRIC_HELP + ' (default: mean, ' + ONLY_METRIC_HELP + ')')
	p.add_argument('--stat', default='mean', help=STAT_HELP + ' (default: mean)')
	p.add_argument('--min-coverage', type=float, metavar='FRACTION', help=MIN_COVERAGE_LEFT_HELP)
	p.add_argument('--common-pixels', action='store_true', help=COMMON_PIXELS_HELP)
	p.add_argument('--scale', '--resolution', type=float)
	p.add_argument('--csv', help='CSV of the steps (the episodes go to <csv>_episodes.csv)')
	p.add_argument('--png')
	computes['count'] = p = sub.add_parser('count', help='images and valid observations of a variable per step over a '
	                                                     'region, after the pixel filters: to choose a period before '
	                                                     'analysing it')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p)
	p.add_argument('--region', required=True, help='JSON dictionary, e.g. \'{"wdpa_id": 555513}\'')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--start', required=True)
	p.add_argument('--end', required=True)
	_season_option(p)
	p.add_argument('--step', default='annual', choices=('daily', '16-day', 'monthly', 'annual'),
	               help='a row per year (default), month, 16 days or day with images')
	p.add_argument('--scale', '--resolution', type=float)
	p.add_argument('--csv')
	p.add_argument('--png')
	computes['image'] = image = p = sub.add_parser('image', help='GeoTIFF of the map of a variable over a region, '
	                                                             'aggregated in time, and of the true colour of the '
	                                                             'same images')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p, image=True)
	p.add_argument('--region', required=True, help='JSON dictionary, e.g. \'{"bbox": [-3.5, 37, -3, 37.2]}\'')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--start', help='first day (not for the fixed layers: ELEVATION and SLOPE of sensor Copernicus, '
	                               'TWI of sensor "MERIT Hydro", CANOPY_HEIGHT of sensor ETH, TREE_COVER of sensor '
	                               'Hansen, the BIO variables of WorldClim; nor for --image)')
	p.add_argument('--end', help='last day (not for the fixed layers)')
	_season_option(p)
	p.add_argument('--metric', help=METRIC_HELP + ' (default: median, ' + ONLY_METRIC_HELP + ')')
	p.add_argument('--temporal', default='period', choices=('period', 'annual', 'monthly', '16-day'), help=TEMPORAL_HELP)
	p.add_argument('--interannual', default='mean', help=INTERANNUAL_HELP)
	p.add_argument('--resolution', '--scale', type=float, help='pixel size in metres (default: that of the data; 1 to 10 km over '
	                                                'more than 100,000 km²)')
	p.add_argument('--out', help='GeoTIFF file of the variable')
	p.add_argument('--vmin', type=float, help='value of the first colour of its preview, README and QGIS style '
	                                         '(default: the low percentile of the values of the file); with --rgb and '
	                                         'without --out, the reflectance of the true colour')
	p.add_argument('--vmax', type=float, help='value of the last colour (default: the high percentile)')
	p.add_argument('--percentiles', nargs=2, type=float, metavar=('LOW', 'HIGH'),
	               help=PERCENTILES_HELP + '; with --rgb and without --out, those of the true colour (default 2 98)')
	p.add_argument('--rgb', metavar='FILE', help='GeoTIFF file of the true colour of the same images and pixels: bands '
	                                             'red, green and blue (surface reflectance), with the same metric; '
	                                             'with --out too, on its grid. Only the variables of Sentinel-2 and '
	                                             'Landsat and the cloud frequency of MODIS (rgb in monitoreo info), '
	                                             'with metric median, mean, min, max or pN')
	from .catalog import REGION_STATS, REGION_STATS_ZONES
	computes['stats'] = p = sub.add_parser('stats', help='statistics of the map of a variable over each feature of a '
	                                                     'region (also the fixed layers)')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p, image=True)
	p.add_argument('--region', required=True, help='JSON dictionary, e.g. \'{"wdpa_id": 555513}\' or the biome at '
	                                                'a point, \'{"biome_at": [-3.3, 37.1]}\'')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--start', help='first day (not for the fixed layers: ELEVATION and SLOPE of sensor Copernicus, '
	                               'TWI of sensor "MERIT Hydro", CANOPY_HEIGHT of sensor ETH, TREE_COVER of sensor '
	                               'Hansen, the BIO variables of WorldClim; nor for --image)')
	p.add_argument('--end', help='last day (not for the fixed layers)')
	_season_option(p)
	p.add_argument('--metric', help=METRIC_HELP + ' (default: median, ' + ONLY_METRIC_HELP + ')')
	p.add_argument('--temporal', default='period', choices=('period', 'annual', 'monthly', '16-day'), help=TEMPORAL_HELP)
	p.add_argument('--interannual', default='mean', help=INTERANNUAL_HELP)
	p.add_argument('--stats', help='the statistics over each feature, separated by commas: mean, median, min, max, std '
	                               '(standard deviation), cv (coefficient of variation, in %%) and pN (percentile N) '
	                               f"(default: {','.join(REGION_STATS)}; with --zones, {','.join(REGION_STATS_ZONES)}); "
	                               'of a categorical layer (ECOREGION, BIOME), mode (the majority class, the default) '
	                               'and count')
	p.add_argument('--scale', '--resolution', type=float, help='pixel size of the statistics in metres (default: that of the data, or '
	                                           'bigger over big regions: 1 to 10 km over more than 100,000 km²)')
	p.add_argument('--zones', help='the statistics of each band of another variable instead, a JSON dictionary, e.g. '
	                               '\'{"variable": "ELEVATION", "sensor": "Copernicus", "breaks": [1500, 2000, 2500]}\', '
	                               'or of each class of a categorical layer, without breaks, e.g. \'{"variable": "BIOME", '
	                               '"sensor": "RESOLVE"}\' (optionally "classes": the codes of those to keep), or of each '
	                               'broad land cover of a land cover map, e.g. \'{"landcover": "CORINE", "year": '
	                               '2018}\' (monitoreo landcover lists them; optionally "classes", those to keep)')
	p.add_argument('--csv', help='CSV file of the statistics')
	p.add_argument('--png', help='with --zones, chart of the statistics of each zone (PNG)')
	computes['transect'] = p = sub.add_parser('transect', help='profile of the map of a variable along a line, with the '
	                                                           'elevation')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p, image=True)
	p.add_argument('--line', required=True, help='the line, a JSON list of points [[lon, lat], ...] or a GeoJSON '
	                                             'LineString')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--start', help='first day (not for the fixed layers)')
	p.add_argument('--end', help='last day')
	_season_option(p)
	p.add_argument('--metric', help=METRIC_HELP + ' (default: median, ' + ONLY_METRIC_HELP + ')')
	p.add_argument('--temporal', default='period', choices=('period', 'annual', 'monthly', '16-day'), help=TEMPORAL_HELP)
	p.add_argument('--interannual', default='mean', help=INTERANNUAL_HELP)
	p.add_argument('--spacing', type=float, help='length of the segments in metres (default: the line / --points, at '
	                                             'least a pixel of the data)')
	p.add_argument('--points', type=int, default=100, help='segments of the line (default 100)')
	p.add_argument('--scale', '--resolution', type=float, help='pixel size of the values in metres (default: that of the data)')
	p.add_argument('--csv')
	p.add_argument('--png')
	for name, help_ in (('trend', 'seasonal trends (Mann-Kendall and Sen) of a variable over a region'),
	                    ('compare', 'a reference period against another, by part of the year')):
		computes[name] = p = sub.add_parser(name, help=help_)
		p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
		p.add_argument('--sensor', help=SENSOR_HELP)
		_source_options(p)
		p.add_argument('--region', required=True, help='JSON dictionary, e.g. \'{"wdpa_id": 555513}\'')
		p.add_argument('--where', help=WHERE_HELP)
		p.add_argument('--start', required=name != 'compare', help='first day (of the reference period, for compare)')
		p.add_argument('--end', required=name != 'compare')
		_season_option(p)
		if name == 'compare':
			_periods_options(p)
		p.add_argument('--step', default='annual' if name == 'trend' else None, choices=('monthly', '16-day', 'annual'),
		               help='default annual' if name == 'trend' else STEP_HELP)
		p.add_argument('--metric', help=METRIC_HELP + ' (default: mean, ' + ONLY_METRIC_HELP + ')')
		p.add_argument('--stat', default='mean', help=STAT_HELP + ' (default: mean)')
		if name == 'trend':
			p.add_argument('--test', default='mk', choices=TREND_TESTS, help=TEST_HELP)
			p.add_argument('--deseasonalize', action='store_true', help=DESEASONALIZE_HELP)
			p.add_argument('--tide', choices=('m2',), help=TIDE_HELP)
			p.add_argument('--check-metric', action=argparse.BooleanOptionalAction, default=None,
			               help='with the step annual and the metric mean or median, compute the trend with the other of the two too, and '
			                    'warn if its sign or its significance changes (default: for the satellite variables of the catalog)')
			p.add_argument('--zones', help='the trend of each zone instead, a JSON dictionary as that of monitoreo stats '
			                               '(the bands of a variable, the classes of a categorical layer or the land '
			                               'covers of a map), e.g. \'{"variable": "ELEVATION", "sensor": "Copernicus", '
			                               '"breaks": [2000, 2400]}\', and the trend of the yearly difference between each '
			                               'pair of zones: the test of whether the trend depends on the zone. The zones under 1 %% of '
			                               'the area or 30 pixels of their map are left out of the pairs, unless "all_pairs": true')
		p.add_argument('--min-coverage', type=float, metavar='FRACTION', help=MIN_COVERAGE_LEFT_HELP)
		p.add_argument('--common-pixels', action='store_true', help=COMMON_PIXELS_HELP)
		p.add_argument('--scale', '--resolution', type=float)
		p.add_argument('--csv')
		p.add_argument('--png')
	for name, help_ in (('trend-map', 'GeoTIFF of the trend (Mann-Kendall and Sen) of a part of the year on each pixel: '
	                                  'bands slope, tau, z, p_value, intercept and n'),
	                    ('compare-map', 'GeoTIFF of the difference of two periods on each pixel (other - reference): '
	                                    'bands difference, reference and other; with --z, the standardized anomaly')):
		computes[name] = p = sub.add_parser(name, help=help_)
		p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
		p.add_argument('--sensor', help=SENSOR_HELP)
		_source_options(p)
		p.add_argument('--region', required=True, help='JSON dictionary, e.g. \'{"wdpa_id": 555513}\'')
		p.add_argument('--where', help=WHERE_HELP)
		p.add_argument('--start', required=name != 'compare-map', help='first day (of the reference period, for compare-map)')
		p.add_argument('--end', required=name != 'compare-map')
		_season_option(p)
		if name == 'trend-map':
			p.add_argument('--step', default='annual', choices=('monthly', '16-day', 'annual'))
			p.add_argument('--part', type=int, help='with --step monthly or 16-day, the part of the year: the month (1 to '
			                                        '12) or the 16-day period (1 to 23)')
			p.add_argument('--metric', help=METRIC_HELP + ' (default: mean, ' + ONLY_METRIC_HELP + ')')
			p.add_argument('--test', default='mk', choices=TREND_TESTS, help=TEST_HELP)
			p.add_argument('--deseasonalize', action='store_true', help=DESEASONALIZE_HELP)
			p.add_argument('--min-years', type=int, metavar='N', help=MIN_YEARS_HELP)
			p.add_argument('--alpha', type=float, help='only the pixels whose trend has p_value below ALPHA, e.g. 0.05 '
			                                         '(the others NoData)')
			p.add_argument('--fdr', type=float, metavar='Q',
			               help='instead of --alpha: only the pixels significant at the false discovery rate Q of '
			                    'Benjamini-Hochberg over all the pixels of the region, e.g. 0.1 (Wilks 2016: Q = 2 alpha; '
			                    'Earth Engine computes the threshold p* first, from a histogram of the p-values)')
		else:
			_periods_options(p)
			p.add_argument('--metric', help=METRIC_HELP + ' (default: median, ' + ONLY_METRIC_HELP + ')')
			p.add_argument('--temporal', default='period', choices=('period', 'annual', 'monthly', '16-day'), help=TEMPORAL_HELP)
			p.add_argument('--step', choices=('annual', 'monthly', '16-day'),
			               help='annual: as in compare, the metric of each year, then the mean of the years of each '
			                    'period (--temporal annual), e.g. with --metric sum the annual totals; a map has no '
			                    'other step')
			p.add_argument('--interannual', default='mean', help=INTERANNUAL_HELP)
			p.add_argument('--z', action='store_true', help='the standardized anomaly: (other - mean of the years of '
			                                               'the reference) / their standard deviation (whole years), '
			                                               "and the p-value of the difference (Student's t)")
			p.add_argument('--detrend', action='store_true',
			               help='with --z: take out the linear trend of the reference years (at least 4): the other '
			                    'period against the prediction of their line for its mean year, in units of the '
			                    'residual standard deviation, and the p-value of that prediction (n - 2 degrees of '
			                    'freedom)')
			p.add_argument('--fdr', type=float, metavar='Q',
			               help='with --z: only the pixels whose other period differs from the reference years at the '
			                    'false discovery rate Q of Benjamini-Hochberg over all the pixels of the grid, e.g. 0.1')
		p.add_argument('--resolution', '--scale', type=float, help='pixel size in metres (default: that of the data)')
		p.add_argument('--out', help='GeoTIFF file (default: a name from the variable and the dates)')
		p.add_argument('--vmin', type=float, help='value of the first colour of its preview and QGIS style')
		p.add_argument('--vmax', type=float, help='value of the last colour')
		p.add_argument('--percentiles', nargs=2, type=float, metavar=('LOW', 'HIGH'), help=PERCENTILES_HELP)
	areas = computes['areas'] = p = sub.add_parser('areas', help='hectares and %% of each class of a land cover map, of '
	                                                             'the map of a variable cut at some values, of the '
	                                                             'trend of a variable on each pixel, or of the classes '
	                                                             'of a categorical layer')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor; none with '
	                                           '--landcover; a categorical layer (ECOREGION, BIOME of sensor RESOLVE) '
	                                           'without --breaks nor --trend: its own classes')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p, image=True)
	p.add_argument('--region', required=True, help='JSON dictionary, e.g. \'{"wdpa_id": 555513}\'')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--landcover', metavar='MAP', help='a land cover map (monitoreo landcover lists them): its classes, '
	                                                  'with their broad land cover')
	p.add_argument('--year', type=int, help='with --landcover, the year of the map (default: its last one)')
	p.add_argument('--other-year', type=int, metavar='YEAR',
	               help='with --landcover, the changes of the map from --year to this year: the hectares of each pair '
	                    'of classes and, with --png, a Sankey diagram of the broad land covers')
	p.add_argument('--breaks', help='the values where to cut the map of the variable, separated by commas or spaces, '
	                                'e.g. 1500,2000,2500 for ELEVATION (below 1500, 1500 to 2000, ...), or by semicolons with '
	                                'decimal commas ("0,1;0,2")')
	p.add_argument('--trend', action='store_true', help='the classes of the trend of the variable on each pixel: '
	                                                    'significant decrease, no significant trend and increase')
	p.add_argument('--start', help='first day (not for the fixed layers nor --landcover)')
	p.add_argument('--end', help='last day')
	_season_option(p)
	p.add_argument('--metric', help=METRIC_HELP + ' (default: median; with --trend, that of each year: mean; '
	                                + ONLY_METRIC_HELP + ')')
	p.add_argument('--temporal', default='period', choices=('period', 'annual', 'monthly', '16-day'), help=AREAS_TEMPORAL_HELP)
	p.add_argument('--interannual', default='mean', help=INTERANNUAL_HELP)
	p.add_argument('--step', choices=('annual', 'monthly', '16-day'),
	               help='with --breaks, the classes in each year (or season), month or 16 days of the period, with their first, '
	                    'lowest, highest and last step (default: one table of the whole period); with --trend, the step of the '
	                    'trend (default annual)')
	p.add_argument('--part', type=int, help='with --trend and --step monthly or 16-day: the month (1-12) or 16 days')
	p.add_argument('--alpha', type=float, default=0.05, help='with --trend: significant if p < alpha (default 0.05); the result says '
	                                                         'how many hectares chance alone would give')
	p.add_argument('--fdr', type=float, metavar='Q', help='with --trend, instead of --alpha: significant at the false discovery rate Q of '
	                                                      'Benjamini-Hochberg over all the pixels of the region, e.g. 0.1, as in '
	                                                      'trend-map')
	p.add_argument('--test', default='mk', choices=TREND_TESTS, help='with --trend: ' + TEST_HELP)
	p.add_argument('--min-years', type=int, metavar='N', help='with --trend: ' + MIN_YEARS_HELP)
	p.add_argument('--scale', '--resolution', type=float, help='pixel size in metres (default: that of the data, bigger in big regions: '
	                                           '1 to 10 km over more than 100,000 km²)')
	p.add_argument('--csv')
	p.add_argument('--png')
	computes['figure'] = p = sub.add_parser('figure', help='figure of the map of a variable for a report or a paper: '
	                                                       'grid, scale bar, north arrow, colour ramp and credits')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p, image=True)
	p.add_argument('--region', required=True, help='JSON dictionary, e.g. \'{"wdpa_id": 389011}\'')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--start', help='first day (not for the fixed layers)')
	p.add_argument('--end', help='last day')
	_season_option(p)
	p.add_argument('--metric', help=METRIC_HELP + ' (default: median, ' + ONLY_METRIC_HELP + ')')
	p.add_argument('--temporal', default='period', choices=('period', 'annual', 'monthly', '16-day'), help=TEMPORAL_HELP)
	p.add_argument('--interannual', default='mean', help=INTERANNUAL_HELP)
	p.add_argument('--vmin', type=float, help='value of the first colour (default: the low percentile of the map)')
	p.add_argument('--vmax', type=float, help='value of the last colour (default: the high percentile of the map)')
	p.add_argument('--percentiles', nargs=2, type=float, metavar=('LOW', 'HIGH'),
	               help=PERCENTILES_HELP)
	p.add_argument('--title', help='title of the figure (default: that of the map)')
	p.add_argument('--dpi', type=int, default=300, help='resolution of a PNG (default: 300)')
	p.add_argument('--out', required=True, help='the figure: PNG (.png), PDF (.pdf) or SVG (.svg)')
	computes['timelapse'] = p = sub.add_parser('timelapse', help='animation of a variable over a region (a timelapse): '
	                                                             'a frame per step of the period, with its date')
	p.add_argument('variable', nargs='?', help='a variable of the catalog (monitoreo list), with --sensor')
	p.add_argument('--sensor', help=SENSOR_HELP)
	_source_options(p)
	p.add_argument('--region', required=True, help='JSON dictionary, e.g. \'{"bbox": [-3.5, 37, -3, 37.2]}\'')
	p.add_argument('--where', help=WHERE_HELP)
	p.add_argument('--start', required=True)
	p.add_argument('--end', required=True)
	_season_option(p)
	p.add_argument('--step', default='annual', choices=('annual', 'monthly', '16-day', 'daily'),
	               help='a frame per year (default), month, 16 days or day with images (at most 120 frames)')
	p.add_argument('--metric', help=METRIC_HELP + ' (default: median, ' + ONLY_METRIC_HELP + ')')
	p.add_argument('--vmin', type=float, help='value of the first colour of every frame (default: the low percentile '
	                                         'of the values of each frame)')
	p.add_argument('--vmax', type=float, help='value of the last colour of every frame (default: the high percentile)')
	p.add_argument('--percentiles', nargs=2, type=float, metavar=('LOW', 'HIGH'),
	               help=PERCENTILES_HELP)
	p.add_argument('--own-colours', action='store_false', dest='same_colours',
	               help='each frame with its own colour ramp (the percentiles of its own values), instead of one ramp '
	                    'for every frame, from the lowest of the low percentiles of the frames to the highest of '
	                    'their high ones, the default')
	p.add_argument('--same-colours', action='store_true', help=argparse.SUPPRESS)  # the default: kept for scripts
	p.add_argument('--fps', type=float, default=1, help='frames per second (default: 1)')
	p.add_argument('--dimensions', type=int, default=600, help='width or height of the map in pixels (default: 600)')
	p.add_argument('--out', required=True, help='GIF (.gif) or video (.mp4, needs ffmpeg) of the animation')
	burn = p = sub.add_parser('burn', help='burn severity of a fire: dNBR with the classes of the USGS, the RBR, or the '
	                                       'RdNBR with the classes of Miller & Thode 2007')
	p.add_argument('--sensor', default='Sentinel-2', choices=('Sentinel-2', 'Landsat', 'Modis'),
	               help='Sentinel-2 (20 m, since 2017), Landsat (30 m, since 1984) or Modis '
	                    '(500 m, since 2000; only with --index RdNBR, whose classes are then approximate: a pixel of '
	                    '500 m mixes burned and unburned land)')
	p.add_argument('--region', required=True, help='JSON dictionary, e.g. \'{"bbox": [-5.23, 36.47, -5.10, 36.57]}\'')
	p.add_argument('--where', help=WHERE_HELP.replace('over the period,', 'over the period before the fire,'))
	p.add_argument('--start', required=True, help='first day of the period before the fire')
	p.add_argument('--end', required=True, help='last day of the period before the fire')
	p.add_argument('--other-start', required=True, help='first day of the period after the fire')
	p.add_argument('--other-end', required=True, help='last day of the period after the fire')
	p.add_argument('--season', nargs=2, metavar=('MM-DD', 'MM-DD'),
	               help='only these days of each year of both periods, e.g. 06-01 09-30 (the images of the same '
	                    'season before and after the fire, so that the phenology does not change the dNBR)')
	p.add_argument('--index', default='dNBR', choices=('dNBR', 'RBR', 'RdNBR'),
	               help='dNBR, with the classes of the USGS (default); RBR, the Relativized Burn Ratio (continuous, '
	                    'without classes); or RdNBR, the relative dNBR of Miller & Thode 2007 (Remote Sensing of '
	                    'Environment, https://doi.org/10.1016/j.rse.2006.12.006), dNBR / sqrt(|NBR before|) with |NBR '
	                    'before| at least 0.001 (Howe et al. 2022), for heterogeneous vegetation and to compare fires, '
	                    'with the classes of the article (unchanged, low, moderate and high severity; unchanged is not '
	                    'unburned), on the scale of the dNBR, without the factor 1000 of the article (0.641 here is 641 '
	                    'there) and without its offset (the dNBR of an unburned area outside the fire) unless '
	                    '--offset-region gives it. Its classes '
	                    'were calibrated with Landsat TM (30 m) and field plots of 14 fires of the Sierra Nevada of '
	                    'California, mostly in conifer and live oak forests (also pinyon pine and sagebrush), with field '
	                    'data one year after the fire: give a period after about one year after the fire, in the '
	                    'season of the period before')
	_topographic_option(p)
	p.add_argument('--collection', choices=BURN_COLLECTIONS, metavar='ID',
	               help='only with --index RdNBR and --sensor Modis: MODIS/061/MOD09GA (Terra, since 2000-02-24; '
	                    'default) or MODIS/061/MYD09GA (Aqua, since 2002-07-04)')
	p.add_argument('--metric', default='median', help='metric of the images of each period: mean, median, min, max or pN '
	                                                  '(default: median)')
	p.add_argument('--resolution', '--scale', type=float, help='pixel size in metres (default: that of the data; 1 to 10 km over '
	                                                'more than 100,000 km²)')
	p.add_argument('--csv', help='CSV file of the hectares of each class (dNBR, RdNBR) or of the statistics (RBR)')
	p.add_argument('--out', help='GeoTIFF file, with the bands dnbr, severity, nbr_before and nbr_after (RBR: rbr, '
	                             'dnbr, nbr_before and nbr_after; RdNBR: rdnbr, severity, dnbr, nbr_before and '
	                             'nbr_after)')
	p.add_argument('--perimeter', metavar='FILE',
	               help='vector file (.gpkg, .geojson or .shp) of the perimeter of the burned area: a MultiPolygon of '
	                    'the burned pixels of each feature of the region, to use as the region of other analyses '
	                    '(--region \'{"file": "FILE", "name_field": "region"}\')')
	p.add_argument('--burned-min', type=float, metavar='X',
	               help='with --perimeter: the index from which a pixel is burned (default: dNBR 0.1, RdNBR 0.069; '
	                    'needed with --index RBR, which has no classes)')
	p.add_argument('--min-ha', type=float, metavar='HA',
	               help='with --perimeter: the burned patches of less than HA hectares are left out and the unburned '
	                    'islands of less than HA inside them filled (default 1; 0: all)')
	keep = p.add_mutually_exclusive_group()
	keep.add_argument('--seed', nargs=2, type=float, metavar=('LON', 'LAT'),
	                  help='with --perimeter: only the burned patch nearest to this point (the one that contains it), '
	                       'e.g. the fire alone in a large region')
	keep.add_argument('--largest', action='store_true', help='with --perimeter: only the largest burned patch')
	p.add_argument('--offset-region', metavar='JSON',
	               help='a region (as --region) of unburned land near the fire, of the same vegetation: its median '
	                    'dNBR (the change that is not the fire: phenology, drought, the drying of pastures) is '
	                    'subtracted from the dNBR before the classes, the RBR and the RdNBR (the offset of Miller & '
	                    'Thode 2007 and Parks et al. 2014)')
	p = sub.add_parser('download', help='GeoTIFFs of a recipe of variables over a study area and its ecoregions')
	p.add_argument('recipe', help='YAML file of the recipe (see monitoreo.recipe)')
	p.add_argument('--area', required=True, help='vector file of the study area, or a region as JSON')
	p.add_argument('--layer', help='layer of the vector file, if it has several')
	p.add_argument('--out', required=True, help='folder of the files (those of the ecoregions go to its subfolder ecoregion)')
	p.add_argument('--dry-run', action='store_true', help='show the grids, sizes and number of images, without downloading')
	p.add_argument('--only', choices=('study', 'ecoregion'), help='download only the variables of one grid')
	p.add_argument('--overwrite', action='store_true', help='download again the files that are up to date')
	p.add_argument('--drive', action='store_true', help='export every grid to Google Drive (default: those with drive: true)')
	p.add_argument('--drive-dir', help='local folder of the files exported to Google Drive (default: Google Drive for desktop)')
	p.add_argument('--no-wait', action='store_true', help='do not wait for the export tasks: run again to import them')
	p.add_argument('--tile', type=int, default=512, help='size of the tiles computed by Earth Engine (pixels)')
	p.add_argument('--workers', type=int, default=8, help='tiles computed at the same time')
	p = sub.add_parser('publish', help='publish reports in the static viewer of results (for its administrators)')
	p.add_argument('reports', nargs='*', help='YAML files of the reports (see monitoreo.publish)')
	p.add_argument('--site', help='folder of the site (default: MONITOREO_SITE or ~/MonitorEO/visor)')
	p.add_argument('--remove', action='append', default=[], metavar='ID', help='remove this report from the site')
	p.add_argument('--lang', choices=['en', 'es'],
	               help='only with --remove: remove only this language of the report (en or es), not all of them')
	p.add_argument('--tags', action='append', default=[], nargs='+', metavar=('ID', 'TAG'),
	               help='give this published report these tags, without publishing it again (none: no tags; it keeps '
	                    'them if published again without tags), e.g. --tags 2026-10-teide-incendio Fire "National parks"')
	p.add_argument('--check', action='store_true', help='check the catalogue and every report of the site')
	p = sub.add_parser('serve', help='the viewer of results on this computer (with range requests, as the web servers)')
	serve = p
	p.add_argument('site', nargs='?', help='folder of the site (default: MONITOREO_SITE or ~/MonitorEO/visor)')
	p.add_argument('--site', dest='site_option', metavar='SITE', help='the same folder, as in monitoreo publish')
	p.add_argument('--port', type=int, default=8000)
	p = sub.add_parser('projects', help='the Google Cloud projects of your Google account (that of `earthengine '
	                                    'authenticate`) registered in Earth Engine, to give one with --project; Google '
	                                    'does not let MonitorEO list all your projects: those it finds, each one checked '
	                                    'in Earth Engine without computing; --project: one more to check')
	params = p = sub.add_parser('parameters', help='what of a JSON file of parameters of an analysis can be applied '
	                                              '(those that MonitorEO writes next to the files of each result, '
	                                              '<file>.parameters.json, and the other tools save), without computing')
	p.add_argument('file', help='JSON file of parameters ({"monitoreo", "analysis", "parameters"})')
	run = p = sub.add_parser('run', help='compute the analysis of a JSON file of parameters (see monitoreo '
	                                     'parameters): the parameters that cannot be applied are left out and listed')
	p.add_argument('file', help='JSON file of parameters ({"monitoreo", "analysis", "parameters"})')
	p.add_argument('--out', help='stem of the files written (default: <analysis>_<date-time> in this folder): .csv, '
	                             '.png, .tif or .gif, those of the analysis; an animation, as MP4 with an --out ending '
	                             'in .mp4')
	p = sub.add_parser('accuracy-sample', help='a stratified random sample of a map of classes (a GeoTIFF in a projected '
	                                           'CRS, e.g. the severity classes of burn) to assess its accuracy: a '
	                                           'vector file of points to label with their true class (Olofsson et al. '
	                                           '2014), without Earth Engine')
	p.add_argument('map', help='GeoTIFF of class codes')
	p.add_argument('--band', help='its band, by name or number from 1 (default the first)')
	p.add_argument('--points', type=int, help='points of the sample (default: 100 per class)')
	p.add_argument('--min-per-class', type=int, default=50, help='points of each class at least (50; all the pixels of a '
	                                                            'smaller class)')
	p.add_argument('--seed', type=int, default=0, help='seed of the random draw (0)')
	p.add_argument('--out', help='vector file of the points (default: <map>_sample.gpkg)')
	p = sub.add_parser('adjusted-area', help='the accuracy of a map of classes (user\'s, producer\'s, overall) and the '
	                                         'area of each class adjusted by its errors, with 95 %% intervals, from a '
	                                         'stratified sample labelled with the true classes (Olofsson et al. 2014), '
	                                         'without Earth Engine')
	p.add_argument('map', help='GeoTIFF of class codes, that of the sample')
	p.add_argument('sample', help='vector file of the points (that of accuracy-sample), labelled')
	p.add_argument('--band', help='band of the map, by name or number from 1 (default the first)')
	p.add_argument('--reference-field', default='reference_class', help='field of the true class (reference_class)')
	p.add_argument('--map-field', default='map_class', help='field of the class of the map (map_class)')
	p.add_argument('--csv', help='CSV file of the table of the classes')
	p = sub.add_parser('calibrate-severity', help='the thresholds of the severity classes of a burn index (dNBR, RdNBR, '
	                                              'RBR) from field plots of CBI or GeoCBI (Miller & Thode 2007 classes), '
	                                              'with bootstrap intervals, and the sensitivity of the burned areas to '
	                                              'them, without Earth Engine')
	p.add_argument('plots', help='vector file of the field plots, with the index and the CBI of each')
	p.add_argument('--index-field', required=True, help='field of the value of the index (without the factor 1000)')
	p.add_argument('--cbi-field', default='CBI', help='field of the CBI or GeoCBI, 0 to 3 (CBI)')
	p.add_argument('--index', default='dNBR', choices=('dNBR', 'RdNBR', 'RBR'), help='the burn index (dNBR)')
	p.add_argument('--index-map', help='GeoTIFF of the continuous index (e.g. that of burn): the hectares of each class '
	                                   'with the calibrated and the default thresholds, and their sensitivity')
	p.add_argument('--band', help='band of the index map, by name or number from 1 (default the first)')
	p.add_argument('--bootstrap', type=int, default=1000, help='bootstrap resamples of the intervals (1000)')
	p.add_argument('--seed', type=int, default=0, help='seed of the bootstrap (0)')
	p = sub.add_parser('about', help='what MonitorEO-OBSNEV is, who funds it and how to cite it')
	p.add_argument('--lang', default='en', choices=('en', 'es'))
	p = sub.add_parser('mcp', help='server MCP (stdio) for language models')
	p.add_argument('--no-update', action='store_true', help='do not install the last version of GitHub before starting')
	p = sub.add_parser('assistant', help='AI assistant, in a window of its own (language model of MonitorEO, GLM or '
	                                     'Ollama, and MCP server)')
	p.add_argument('--port', type=int, default=8765)
	p.add_argument('--browser', action='store_true', help='open it in the browser instead of in a window of its own')
	p.add_argument('--no-browser', action='store_true', help='open neither a window nor the browser (only the server)')
	p.add_argument('--no-update', action='store_true', help='do not install the last version of GitHub before starting')
	for name in JSON_COMMANDS:
		sub.choices[name].add_argument('--json', action='store_true', help=JSON_HELP)
	for name in FILE_COMMANDS:
		sub.choices[name].add_argument('--json', action='store_true', help=FILE_HELP)
	given = _list_args(sys.argv[1:] if argv is None else argv)
	if given and given[0] in sub.choices:  # before what is missing, which a mistyped option may be (--regoin)
		options = [o for a in sub.choices[given[0]]._actions for o in a.option_strings]
		typed = given[1:given.index('--')] if '--' in given else given[1:]
		wrong = [a for a in typed if re.match('--[a-z]', a) and not any(o.startswith(a.partition('=')[0]) for o in options)]
		if wrong:
			sub.choices[given[0]].error(_unknown_options(wrong, sub.choices[given[0]]))
	_two_values(given, computes)
	args, unknown = parser.parse_known_args(given)
	ARGS = args
	if unknown:  # with the help of the subcommand, not that of the whole program
		sub.choices[args.cmd].error(_unknown_options(unknown, sub.choices[args.cmd]))
	if args.cmd in ('compare', 'compare-map'):
		_periods(args, computes[args.cmd])
	_check_json(args)  # before Earth Engine
	if getattr(args, 'json', False):  # the tables to the standard output, as JSON; the rest to the standard error
		JSON_TABLES = {}
		sys.stdout = sys.stderr
	if args.cmd in computes and not (args.cmd == 'areas' and args.landcover):  # what it computes, or its error before
		args.source = _source(args, computes[args.cmd])  # Earth Engine
	elif args.cmd == 'areas':
		if args.variable or args.sensor:
			areas.error('--landcover has its own classes: give no VARIABLE nor --sensor')
		if args.topographic_correction:
			areas.error('--topographic-correction is for the variables of Landsat, not for --landcover')
		if args.snow_ndsi is not None:
			areas.error('--snow-ndsi is for the variables of Sentinel-2 and Landsat, not for --landcover')
		if args.harmonize or args.landsat7:
			areas.error('--harmonize and --landsat7 are for the variables of Landsat, not for --landcover')
		if args.view_zenith is not None:
			areas.error('--view-zenith is for the daily surface reflectance of MODIS, not for --landcover')
		off = ['--no-' + f for f in FILTER_HELP if getattr(args, f'no_{f}', False)]
		if getattr(args, 'water', None):
			off.append('--water')
		if off:
			areas.error(f"{', '.join(off)}: the pixel filters are for the variables, not for --landcover")
		args.source = {}
	if args.cmd == 'anomalies' and args.reference:
		from . import anomalies
		try:  # two years are their days
			args.reference = [d.isoformat() for d in anomalies.reference_days(args.reference)]
		except ValueError:
			_reference_error(computes['anomalies'], args.reference)
	if args.cmd == 'anomalies':  # for the command of the maps of its strongest episodes (see _anomalies)
		args.map_options = _same_options(args, computes['compare-map'],
		                                 ('start', 'end', 'season', 'metric', 'out', 'json', 'scale', 'resolution', 'step',
		                                  'reference'))
	if args.cmd == 'compare-map' and args.step:
		_step_of_a_map(args, computes['compare-map'])
	if getattr(args, 'season', None) and args.cmd in computes:  # each service of a command with dates takes it
		args.source['season'] = args.season
	if args.cmd == 'info' and '/' in args.variable:  # an ID of Earth Engine: not the list of every variable
		info.error(f'{args.variable} is not a variable of the catalog (monitoreo list): monitoreo asset {args.variable} '
		           'describes an ID of Earth Engine')
	if args.cmd == 'series':  # the options of the chart by day of the year, before Earth Engine
		given = [o for o, v in (('--interannual', args.interannual), ('--other-variable', args.other_variable),
		                        ('--other-sensor', args.other_sensor), ('--other-metric', args.other_metric),
		                        ('--other-collection', args.other_collection), ('--ylim', args.ylim),
		                        ('--other-ylim', args.other_ylim)) if v]
		if given and not args.doy:
			computes['series'].error(f"{', '.join(given)}: only with --doy (the chart by day of the year)")
		if (args.other_sensor or args.other_metric or args.other_ylim or args.other_collection) and \
				not args.other_variable:
			computes['series'].error('--other-sensor, --other-collection, --other-metric and --other-ylim are those of '
			                         'the variable of the right axis: give --other-variable')
	if args.cmd == 'image' and not (args.out or args.rgb):
		image.error('give --out (GeoTIFF of the variable), --rgb (GeoTIFF of its true colour) or both')
	if args.cmd == 'image' and args.rgb and not args.variable:
		image.error('--rgb is only for the variables of the catalog with a true colour (rgb in monitoreo info), not for '
		            'the data of Earth Engine given by its ID')
	if args.cmd == 'burn' and args.sensor == 'Modis' and args.index != 'RdNBR':
		burn.error(f'--sensor Modis is only for --index RdNBR: the {args.index} is computed with Sentinel-2 or Landsat')
	if args.cmd == 'burn' and (args.burned_min is not None or args.min_ha is not None or args.seed or args.largest) \
			and not args.perimeter:
		burn.error('--burned-min, --min-ha, --seed and --largest are for the perimeter of the burned area: give also '
		           '--perimeter FILE')
	if args.cmd == 'burn' and args.perimeter and args.index == 'RBR' and args.burned_min is None:
		burn.error('--index RBR has no classes: give --burned-min, the RBR from which a pixel is burned, for the '
		           'perimeter')
	if args.cmd == 'burn' and args.collection and (args.index, args.sensor) != ('RdNBR', 'Modis'):
		burn.error('--collection is only for --index RdNBR with --sensor Modis: MODIS/061/MOD09GA (Terra, the default) '
		           'or MODIS/061/MYD09GA (Aqua)')

	if args.cmd == 'about':
		print(about.text(args.lang))
		return
	if args.cmd == 'parameters':  # without Earth Engine
		_parameters(args, params)
		return
	if args.cmd == 'run':
		checked = _parameters(args, run, quiet=True)  # its errors before Earth Engine
		from . import services
		services.set_app('cli')  # a tool of MonitorEO: without a project, its shared account
		if JSON_TABLES is not None:
			services = _FilesWritten(services)  # also the files written (the table files)
		_before_earth_engine(lambda: _run(args, checked, services))  # the errors of its values, before connecting
		services.init(args.project, warn=False)
		try:
			with _data_warnings():
				return _run(args, checked, services)
		finally:
			_quota_notice(services)
	if args.cmd == 'serve':
		from . import publish
		if args.site and args.site_option:
			serve.error('give the folder of the site once: SITE or --site SITE')
		publish.serve(args.site_option or args.site, args.port)
		return
	if args.cmd == 'publish':
		return _publish(args)
	if args.cmd == 'assistant':
		return _assistant(args)
	from . import services
	services.set_app('cli')  # a tool of MonitorEO: without a project, its shared account
	if JSON_TABLES is not None:
		services = _FilesWritten(services)  # --json: also the files written (the table files)
	if args.cmd == 'list':
		other = _other_theme(args.theme)
		if other:  # in the words of the command line, not those of the services (describe_asset, collection=...)
			sys.exit(f"ERROR: {other['en']} has no variables of the catalog: {OTHER_THEMES[other['key']]}")
		try:
			rows = services.list_variables(args.sensor, args.text, args.lang, theme=args.theme)
		except ValueError as e:  # an unknown theme, or one of the data of Earth Engine outside the catalog
			sys.exit(f'ERROR: {e}')
		_table(rows, ['ref', 'variable', 'sensor', 'collection', 'resolution_m', 'unit', 'name'])
		return
	if args.cmd == 'info':
		try:
			told = services.describe_variable(args.variable, args.sensor)
		except KeyError as e:  # not in the catalog: the closest ones
			sys.exit(f'ERROR: {e.args[0]}')
		print(json.dumps(told, ensure_ascii=False, indent=1))
		return
	if args.cmd == 'classes':  # the table of classes of catalog.json: without Earth Engine
		try:
			rows = services.list_classes(args.variable, args.sensor, args.text, args.limit, args.lang)
		except (KeyError, ValueError) as e:
			sys.exit(f'ERROR: {e}')
		_table(rows, ['code', 'name', 'colour'] + (['group', 'group_name'] if rows and 'group' in rows[0] else []))
		layer = {'variable': args.variable.upper(), 'sensor': args.sensor}
		where = json.dumps([dict(layer, classes=[rows[0]['code'] if rows else 12])])
		print(f"\n{len(rows)} classes | e.g. --where '{where}' or --zones '{json.dumps(layer)}'")
		return
	if args.cmd == 'community':  # the copy of its index in MonitorEO: without Earth Engine
		return _community(args, services)
	if args.cmd == 'datasets':  # the copy of the index of the Earth Engine data catalog: without Earth Engine
		try:
			rows = services.find_datasets(' '.join(args.text), args.start, args.end, args.bbox, args.kind, args.limit)
		except ValueError as e:
			sys.exit(f'ERROR: {e}')
		_table([{k: r.get(k, '') for k in ('id', 'type', 'start', 'end', 'title')} for r in rows],
		       ['id', 'type', 'start', 'end', 'title'])
		print(f'\n{len(rows)} datasets of the Earth Engine data catalog | monitoreo asset ID describes one (its bands, '
		      'units and how to cite it); then compute it with --collection or --image and --band (several with '
		      '--band-reducer)')
		return
	if args.cmd == 'landcover':  # the table of correspondences of catalog.json: without Earth Engine
		return _landcover(args, services)
	if args.cmd == 'recipes':  # the files of the package: without Earth Engine
		from . import skills
		if args.name:
			if args.name not in skills.names():
				sys.exit(f"ERROR: unknown recipe {args.name!r}: the recipes are {', '.join(skills.names())}")
			print(skills.read(f'{skills.SCHEME}{args.name}/SKILL.md')[0])
			return
		for r in skills.catalog():
			print(f"{r['name']}\n  {r['description']}\n")
		print('monitoreo recipes NAME prints one; the MCP server serves them as skills (skill://monitoreo/NAME/SKILL.md)')
		return
	if args.cmd in ('accuracy-sample', 'adjusted-area', 'calibrate-severity'):  # local files: without Earth Engine
		return _accuracy(args, services)
	if (args.cmd == 'units' and args.level == 3) or args.cmd == 'seas' or \
			(args.cmd == 'burnt' and not args.region):  # the municipalities of Spain, the seas, the fires of a country
		return _compute(args, services)  # (their indexes): without Earth Engine
	if args.cmd == 'mcp':
		_mcp(args)
		return
	if args.cmd == 'projects':  # asks Earth Engine the configuration of each project, without connecting
		return _projects(args, services)
	if args.cmd == 'download':
		try:
			with _data_warnings():
				return _download(args, services)
		finally:
			_quota_notice(services)
	_before_earth_engine(lambda: _compute(args, services))  # the errors of the arguments, before connecting
	services.init(args.project, warn=False)
	try:
		with _data_warnings():
			_compute(args, services)
	finally:
		_quota_notice(services)


def _documented(res):
	"""The README and the parameters (monitoreo.parameters) written with the files of a result RES, for its line."""
	return ''.join(f' | {label} {res[k]}' for k, label in (('readme', 'README'), ('parameters', 'parameters'))
	               if res.get(k)) + _manual(res)


def _manual(res):
	"""The sections of the manual (the wiki) that explain the variables of the result RES (its manual), each in a line
	of its own after the line of the result."""
	links = res.get('manual') if isinstance(res, dict) else None
	return ''.join(f"\n  What {link['variable']} is: {link['url']}" for link in links or [] if isinstance(link, dict)
	               and link.get('url'))


def _parameters(args, parser, quiet=False):
	"""What of the JSON file of parameters ARGS.file can be applied (monitoreo.parameters.check): printed, unless
	QUIET; those that cannot, as warnings."""
	from . import parameters
	try:
		checked = parameters.check(args.file)
	except ValueError as e:
		parser.error(str(e))
	if not quiet:
		print(json.dumps({'analysis': checked['analysis'], 'parameters': checked['parameters']}, ensure_ascii=False,
		                 indent=1))
	for p in checked['not_applied']:
		print(f"WARNING: not applied: {parameters.text([p])}", file=sys.stderr)
	if checked.get('note'):
		print(f"NOTE: {checked['note']}", file=sys.stderr)
	return checked


# the files of each output of an analysis (its arguments): extension
OUTPUT_FILES = {'csv': '.csv', 'chart': '.png'}
PATH_EXT = {'map_figure': '.png', 'timelapse': '.gif', 'control_ring': '.gpkg'}


def _run(args, checked, services):
	"""Compute the analysis of the parameters CHECKED (see _parameters), with its files named after --out."""
	import datetime as dt
	from . import parameters
	analysis = checked['analysis']
	stem = args.out or f"{analysis}_{dt.datetime.now():%Y%m%d-%H%M%S}"
	names = inspect.signature(getattr(services, analysis)).parameters
	outputs = {k: stem + ext for k, ext in OUTPUT_FILES.items() if k in names}
	if 'path' in names:  # an animation: GIF, or MP4 with --out ending in .mp4
		ext = os.path.splitext(stem)[1].lower() if analysis == 'timelapse' else ''
		outputs['path'] = stem if ext in ('.gif', '.mp4') else stem + PATH_EXT.get(analysis, '.tif')
	try:
		res = getattr(services, analysis)(**checked['parameters'], **outputs)
	except (ValueError, KeyError) as e:
		sys.exit(f'ERROR: {e}')
	shown = {k: v for k, v in (res or {}).items() if k not in ('rows', 'profile', 'references', 'credits')
	         and not isinstance(v, (bytes, bytearray))}
	if isinstance(res, dict) and isinstance(res.get('rows'), list):
		shown['rows'] = len(res['rows'])
	print(json.dumps(shown, ensure_ascii=False, indent=1, default=str))
	for key in ('rows', 'zone_differences', 'region_differences', 'small_zones', 'profile', 'episodes', 'classes', 'stats') if JSON_TABLES is not None else ():
		table = (res or {}).get(key)
		if isinstance(table, list) and table and all(isinstance(r, dict) for r in table):
			_table(table, list(dict.fromkeys(c for r in table for c in r)), key)
	for key in ('zones_note', 'regions_note') if JSON_TABLES is not None else ():
		if (res or {}).get(key):
			JSON_TABLES[key] = res[key]
	if checked['not_applied']:
		print(f"WARNING: computed without: {parameters.text(checked['not_applied'])}", file=sys.stderr)


def _projects(args, services):
	"""The Google Cloud projects of the account of `earthengine authenticate` registered in Earth Engine."""
	try:
		found = services.own_projects([args.project] if args.project else [])
	except RuntimeError as e:
		sys.exit(f'ERROR: {e}')
	_table([{k: p[k] or '' for k in ('project', 'name', 'registration')} for p in found['projects']],
	       ['project', 'name', 'registration'])
	print(f"\n{len(found['projects'])} projects registered in Earth Engine"
	      f"{' of ' + found['account'] if found['account'] else ''} | use one with --project PROJECT (or the variable "
	      f"EE_PROJECT). Google does not let MonitorEO list all your projects: if yours is not here, give it anyway. "
	      f"To register one: {found['register']}")


@contextlib.contextmanager
def _data_warnings():
	"""While it lasts (a command that computes), hold the warnings of its results (coverage.DataDatesWarning: the days without images
	of their data, a trend that its years do not hold...) instead of showing them as Python warnings, and at the end, also after an
	error or Ctrl+C (but those of a table by zones that did not end), write each one once as the other warnings of the command line, «WARNING: ...» on the standard error, in order
	of importance (coverage.in_order)."""
	from .coverage import DataDatesWarning, in_order
	shown, kinds = warnings.showwarning, {}

	def show(message, category, filename, lineno, file=None, line=None):
		if issubclass(category, DataDatesWarning):
			kinds.setdefault(str(message), category)
		else:
			shown(message, category, filename, lineno, file, line)

	warnings.showwarning = show
	try:
		yield
	finally:
		warnings.showwarning = shown
		for text in in_order(list(kinds), kinds)[0]:
			print(f'WARNING: {text}', file=sys.stderr)


def _quota_notice(services):
	"""After a command that computes (also when it fails), warn when Earth Engine has put the project in restricted mode
	(see services.quota_warning: with the shared account, how to compute with your own project)."""
	quota = services.quota_warning()
	if quota:
		own = ' In the command line: --project YOUR_PROJECT.' if services.shared() else ''
		print(f'\nWARNING: {quota}{own}', file=sys.stderr)


def _community(args, services):
	"""The themes of the GEE Community Catalog (services.community_themes) or, with --theme, --text or --kind, its
	images and collections of images (services.community_datasets): from the copy of its index, without Earth
	Engine."""
	if not (args.theme or args.text or args.kind):
		rows = services.community_themes(args.lang)
		_table(rows, ['name', 'datasets'])
		print(f"\n{sum(r['datasets'] for r in rows)} images and collections of images of the GEE Community Catalog | "
		      'monitoreo community --theme NAME lists those of a theme')
		return
	try:
		rows = services.community_datasets(args.theme, args.text, args.kind, args.limit)
	except ValueError as e:  # an unknown theme
		sys.exit(f'ERROR: {e}')
	_table(rows, ['id', 'type', 'title'])
	print(f'\n{len(rows)} datasets of the GEE Community Catalog | monitoreo asset ID describes one (its bands, units '
	      'and how to cite it); then compute it with --collection or --image and --band (several with --band-reducer)')


def _asset(args, services):
	"""What an image or a collection of images of Earth Engine is (services.describe_asset), as JSON."""
	try:
		res = services.describe_asset(args.asset)
	except ValueError as e:  # an ID that this account cannot read, a table or a folder
		sys.exit(f'ERROR: {e}')
	print(json.dumps(res, ensure_ascii=False, indent=1))


def _accuracy(args, services):
	"""The commands of the accuracy of a map and of the calibration of the severity (local files, without Earth
	Engine)."""
	def num(v, f='.3g'):
		return '' if v is None else format(v, f)
	try:
		if args.cmd == 'accuracy-sample':
			res = services.accuracy_sample(args.map, points=args.points, band=args.band, path=args.out, seed=args.seed,
			                               min_per_class=args.min_per_class)
			per = ', '.join(f'{k}: {n}' for k, n in res['per_class'].items())
			print(f"{res['points']} points ({per}) | {res['file']}" + _documented(res))
			print('Label each point with its true class in the field reference_class, from the field or from images '
			      'of higher resolution, without looking at the map; then monitoreo adjusted-area MAP SAMPLE.')
			return
		if args.cmd == 'adjusted-area':
			res = services.adjusted_area(args.map, args.sample, args.reference_field, args.map_field, args.band)
			rows = [dict(r, **{k: round(r[k], 1) for k in ('mapped_ha', 'adjusted_ha', 'se_ha', 'ci95_ha')
			                   if r.get(k) is not None and JSON_TABLES is None},
			             **{k: round(r[k], 3) for k in ('user', 'user_se', 'producer', 'producer_se')
			                if r.get(k) is not None and JSON_TABLES is None}) for r in res['rows']]
			cols = ['class', 'points', 'mapped_ha', 'adjusted_ha', 'se_ha', 'ci95_ha', 'user', 'user_se', 'producer',
			        'producer_se']
			print(res['title'])
			_table(rows, cols)
			if args.csv:
				import csv
				with open(args.csv, 'w', newline='', encoding='utf-8') as f:
					w = csv.DictWriter(f, cols)
					w.writeheader()
					w.writerows({c: r.get(c) for c in cols} for r in res['rows'])
			print(f"overall accuracy {num(res['overall'])} ± {num(res['overall_se'] and 1.96 * res['overall_se'])} "
			      f"(95 %)")
			for n in res['notes']:
				print(f'NOTE: {n}')
			return
		res = services.calibrate_severity(args.plots, args.index_field, args.cbi_field, args.index, args.bootstrap,
		                                  args.seed, args.index_map, args.band)
	except (ValueError, OSError, RuntimeError) as e:
		sys.exit(f'ERROR: {e}')
	def r(v, k=3):  # (rounded for the screen; as computed with --json)
		return v if v is None or JSON_TABLES is not None else round(float(v), k)
	m = res['model']
	print(f"{res['title']}\n{args.index} = {num(m['a'])} + {num(m['b'])} exp({num(m['c'])} CBI); R² {num(res['r2'])}, "
	      f"RMSE {num(res['rmse'])}, leave-one-out RMSE {num(res['loo_rmse'])}")
	from . import accuracy
	_table([{'class': k, 'cbi': accuracy.CBI_LIMITS[k], 'value': r(t['value']),
	         'low95': r((t['ci95'] or [None, None])[0]), 'high95': r((t['ci95'] or [None, None])[1])}
	        for k, t in res['thresholds'].items()], ['class', 'cbi', 'value', 'low95', 'high95'], name='thresholds')
	if res.get('default_thresholds'):
		print(f"MonitorEO thresholds of {args.index}: {', '.join(num(v) for v in res['default_thresholds'])}")
	if res.get('areas'):
		a = res['areas']
		_table([{'class': c, 'calibrated_ha': r(a['calibrated'][i], 2),
		         'default_ha': r((a.get('default') or [None] * 9)[i], 2)}
		        for i, c in enumerate(a['classes'])], ['class', 'calibrated_ha', 'default_ha'], name='areas')
		names = [f'{c}_ha' for c in a['classes']]
		print(f'The areas with the calibrated thresholds moved together by each shift (in the unit of {args.index}):')
		_table([dict({'shift': x['shift'], 'thresholds': ' '.join(num(t) for t in x['thresholds'])},
		             **{n: r(v, 2) for n, v in zip(names, x['areas'])}) for x in res['sensitivity']],
		       ['shift', 'thresholds'] + names,
		       name='sensitivity')
	for n in res['notes']:
		print(f'NOTE: {n}')


def _not_contained(rows, text, what, hint=None, more=None):
	"""Say, on the standard error, that no name of WHAT (the areas searched) contains TEXT, when ROWS, those found, are
	only the closest names (a typo?) or none; with HINT, where it is (services.level_hint), instead of another spelling. MORE: what to add without HINT (services.island_hint)."""
	if rows and not rows[0].get('closest'):
		return
	sys.stdout.flush()
	more = f'. {more}' if more and not hint else ''
	print(f'No {what} has {text!r} in its name' + (f'. {hint}' if hint else '') + (
		': the closest names' if rows and not hint else '. The closest names of this level:' if rows else
		'' if hint else ', nor a similar one: try another spelling') + more, file=sys.stderr)


def _compute(args, services):
	if args.cmd == 'asset':
		_asset(args, services)
		return
	if args.cmd == 'parks':
		more = {'designation': 'ramsar'} if args.ramsar else {}
		areas = services.find_protected_areas(args.text, args.limit, **more)
		_not_contained(areas, args.text, 'Ramsar site' if args.ramsar else 'protected area')
		_table(_fmt(areas), ['SITE_ID', 'NAME', 'DESIG', 'COUNTRY', 'ISO3', 'REP_AREA'] + [
			k for k in ('VERTICES', 'COARSE_OUTLINE') if any(a.get(k) for a in areas)])
		coarse = [a for a in areas if a.get('COARSE_OUTLINE')]
		if coarse:
			sys.stdout.flush()
			print('COARSE_OUTLINE: very few vertices for its size, maybe an approximate outline. For a lake, a lagoon or a coast '
			      'use one that follows the shore.', file=sys.stderr)
		return
	if args.cmd == 'units':
		code = 'ADMIN3_CODE' if args.level == 3 else f'GAUL{args.level}_CODE'
		try:
			units = services.find_admin_units(args.text, args.level, args.country, args.limit)
		except ValueError as e:  # level 3 of a country that is not Spain
			sys.exit(f'ERROR: {e}')
		_not_contained(units, args.text, 'municipality of Spain' if args.level == 3 else
		               f'administrative unit of level {args.level}' + (f' of {args.country.upper()}' if args.country else ''),
		               services.level_hint(units, args.text, args.level, args.country),
		               services.island_hint(units, args.text))
		_table(_fmt(units), [code, 'DISP_EN', 'ISO3_CODE'])
		return
	if args.cmd == 'burnt':
		from . import references
		region = json.loads(args.region) if args.region else None
		try:
			rows = services.find_burnt_areas(region, args.country, args.start, args.end, args.min_area, args.limit)
		except ValueError as e:
			sys.exit(f'ERROR: {e}')
		_table(_fmt(rows), ['effis_id', 'firedate', 'finaldate', 'area_ha', 'country', 'province', 'commune'])
		print(f'\n{len(rows)} burnt areas of EFFIS | use one as --region \'{{"effis_id": ID}}\' | cite: '
		      + '; '.join(r['text'] for r in references.cite('find_burnt_areas', {'region': region})['references']))
		return
	if args.cmd == 'seas':
		seas = [dict(s, BOUNDS=s['BOUNDS'] if JSON_TABLES is not None else ' '.join(f'{b:g}' for b in s['BOUNDS']))
		        for s in services.find_seas(args.text, args.limit)]
		_table(_fmt(seas), ['MRGID', 'NAME', 'AREA_KM2', 'BOUNDS'])
		if not seas:
			print('No sea with that name: try its English name (e.g. Alboran, Biscay, Mediterranean)', file=sys.stderr)
		return
	if args.cmd in ('trend', 'compare'):
		_trend_or_compare(args, services)
		return
	if args.cmd in ('trend-map', 'compare-map'):
		_trend_or_compare_map(args, services)
		return
	if args.cmd == 'burn':
		_burn(args, services)
		return
	if args.cmd == 'timelapse':
		_timelapse(args, services)
		return
	if args.cmd == 'areas':
		_areas(args, services)
		return
	if args.cmd == 'transect':
		_transect(args, services)
		return
	if args.cmd == 'figure':
		print('  Earth Engine is drawing the map: from a few seconds to some minutes', file=sys.stderr, flush=True)
		try:
			res = services.map_figure(json.loads(args.region), start=args.start, end=args.end, metric=args.metric,
			                          temporal=args.temporal, interannual=args.interannual, vmin=args.vmin,
			                          vmax=args.vmax, path=args.out, title=args.title, dpi=args.dpi, where=_where(args),
			                          percentiles=args.percentiles, **args.source)
		except ValueError as e:
			sys.exit(_error(e, args))
		colours = f"{len(res['classes'])} classes" if res.get('classes') is not None else \
			f"colours {res['min']:.4g} to {res['max']:.4g} {res['unit']}".rstrip() + _stretch(res)  # categorical: classes
		print(f"{res['file']}: {res['name']} | {colours}" + _no_data(res) + _documented(res))
		return
	progress = lambda d, t: print(f'  {d}/{t} steps', file=sys.stderr)  # noqa: E731
	if args.cmd == 'image':
		_image(args, services)
		return
	if args.cmd == 'stats':
		_stats(args, services)
		return
	if args.cmd == 'count':
		_count(args, services, progress)
		return
	if args.cmd == 'recovery':
		_recovery(args, services, progress)
		return
	if args.cmd == 'anomalies':
		_anomalies(args, services, progress)
		return
	if args.cmd == 'recovery-map':
		try:
			res = services.recovery_map(json.loads(args.region), start=args.start, end=args.end,
			                            event=args.event, metric=args.metric,
			                            resolution=args.resolution, reference_years=args.reference_years,
			                            equilibrium=args.equilibrium, path=args.out, where=_where(args),
			                            ring=_ring(args),
			                            progress=lambda d, t, what='years': print(f'  {d}/{t} {what}', file=sys.stderr),
			                            **args.source)  # VARIABLE and --sensor, or --collection and --band
		except ValueError as e:
			sys.exit(f'ERROR: {e}')
		s = res['summary']
		print(f"{s['pixels']:,} pixels with metrics" + (
			('; recovered: not known, their references are too short or have a MAD of 0' if s['recovered_share'] is None else
			 f"; recovered (back in the reference): {100 * s['recovered_share']:.0f} %")
			+ (f", in a median of {s['RRT_median']:g} years" if s['RRT_median'] is not None else '')
			+ (f"; median impact {s['impact_pct_median']:g} %" if s['impact_pct_median'] is not None else '')
			+ (f", recovered {s['recovered_pct_median']:g} %" if s['recovered_pct_median'] is not None else '')
			if s['pixels'] else ': none has a reference and a year after the event'))
		null = s.get('null')
		if null:
			print(f"control without the disturbance ({null['pixels']:,} pixels): recovered "
			      + ('not known' if null['recovered_share'] is None else f"{100 * null['recovered_share']:.0f} %") + (f", in a median of {null['RRT_p50']:g} years"
			                                                  if null['RRT_p50'] is not None else '')
			      + f"; impact {null['impact_p2_5']:.3g} to {null['impact_p97_5']:.3g} (percentiles 2.5-97.5); "
			      f"impact beyond it on {100 * (s.get('beyond_null_share') or 0):.0f} % of the affected pixels")
		print(f"\n{res['title']} | GeoTIFF {res['file']} (bands {', '.join(res['bands'])}) | yearly {res['yearly']}"
		      + _documented(res))
		return
	if args.cmd == 'breaks-map':
		from . import breaks
		try:
			res = services.breaks_map(json.loads(args.region), start=args.start, end=args.end, metric=args.metric,
			                          resolution=args.resolution, direction=args.direction,
			                          min_magnitude=args.min_magnitude, max_segments=args.max_segments,
			                          recovery_threshold=args.recovery_threshold, pval_threshold=args.pval_threshold,
			                          sort=args.sort, max_duration=args.max_duration, change_years=args.change_years,
			                          path=args.out, where=_where(args), **args.source)  # VARIABLE and --sensor, or --collection
		except ValueError as e:
			sys.exit(f'ERROR: {e}')
		s = res['summary']
		years = ', '.join(f'{y}: {breaks.amount(s, n)}' for y, n in breaks.main_years(s))
		print(f"{s['pixels']:,} pixels with {'an' if res['direction'] == 'increase' else 'a'} {res['direction']}" + (f" ({s['ha']:,.0f} ha)" if s.get('ha') else '') + (
			f"; the years with most (its first year): {years}; median magnitude {s['magnitude_median']:.3g}; "
			f"{100 * s['abrupt_share']:.0f} % last one year" if s['pixels'] else '')
		      + (f"; {s['no_vertex']:,} pixels ({100 * s['no_vertex_share']:.0f} %) without a vertex in their model"
		         if s.get('no_vertex') else ''))
		for line in breaks.sentences(s):
			print('  ' + line)
		print(f"\n{res['title']} | GeoTIFF {res['file']} (bands {', '.join(res['bands'])})" + _documented(res))
		return
	if args.cmd == 'ring':
		try:
			res = services.control_ring(json.loads(args.region), args.gap, args.width,
			                            _exclude(args.exclude),
			                            json.loads(args.within) if args.within else None, args.match, path=args.out,
			                            strata=_strata(args.strata, args.no_strata) if args.strata or args.no_strata
			                            else True)
		except ValueError as e:
			sys.exit(_error(e, args))
		for name, ha in res['ha'].items():
			print(f'{name}: {ha:,.1f} ha')
		st = res.get('strata')
		print('matched: ' + ('; '.join([f'{k} {v[0]:g} to {v[1]:g}' for k, v in res['match'].items()]
		                               + ([f"{st['strata']} strata of {st['elevation_step']:g} m and "
		                                   f"{st['aspect_classes']} sectors of aspect ({100 * st['control_share']:.0f} % "
		                                   f"of the ring kept, {100 * st['dropped_share']:.1f} % of the affected area "
		                                   'left out)'] if st else [])) or 'nothing'))
		_balance(res.get('balance'))
		print(f"\n{res['title']} | {res['file']} | region: {{\"file\": \"{res['file']}\", \"name_field\": \"region\"}} "
		      f"with --where '{json.dumps(res['where'])}'" + _documented(res))
		return
	try:
		res = services.time_series(json.loads(args.region), start=args.start, end=args.end, step=args.step,
		                           metric=args.metric, stat=args.stat, scale=args.scale, csv=args.csv, chart=args.png,
		                           progress=progress, where=_where(args), doy=args.doy, interannual=args.interannual,
		                           other_variable=args.other_variable, other_sensor=args.other_sensor, ylim=args.ylim,
		                           other_ylim=args.other_ylim, min_coverage=args.min_coverage, ring=_ring(args),
		                           other_metric=args.other_metric, other_collection=args.other_collection, tide=args.tide,
		                           **args.source)
	except ValueError as e:  # e.g. an image given as a collection, a unit that is not UDUNITS
		sys.exit(_error(e, args))
	files = (f" | CSV {res['csv']}" if res['csv'] else '') + (f" | chart {res['chart']}" if res['chart'] else '')
	if args.doy and (args.interannual or args.other_variable):  # the seasonal profile: what the chart and the CSV have
		_profile(res, services, files)
		return
	rows, ended = _without_the_end(res['rows'])
	_table(_fmt(rows), ['region', 'date', 'value'] + (['value_images'] if args.tide else []) + ['n_pixels', 'n_images', 'coverage']
	       + [k for k in ('partial', 'low_coverage') if any(r.get(k) for r in rows)])
	if ended:
		print(f"No images from {ended[0]['date']} on: {len(ended)} rows without data left out of this table"
		      + (' (they are in the CSV)' if res['csv'] else ''))
	_tide_note(res)
	print(f"\n{res['title']} | scale {res['scale']:g} m" + (f" | unit {res['unit']}" if res['unit'] else '')  # none given
	      + files
	      + _documented(res))


def _without_the_end(rows):
	"""(the ROWS of a time series without those after the last image of its data, those left out, by date): the steps
	at its end in which no region has any image, if they are two or more. With --json, all of them stay."""
	last = max((str(r['date']) for r in rows if r['value'] is not None or r.get('n_images') != 0), default='')
	left = [r for r in rows if str(r['date']) > last] if JSON_TABLES is None else []
	if len({r['date'] for r in left}) < 2:
		return rows, []
	return [r for r in rows if str(r['date']) <= last], sorted(left, key=lambda r: str(r['date']))


def _num(x):
	return '-' if x is None else f'{x:.3g}'


def _balance(balance):
	"""Print the balance of the covariates of the control ring (control.balance): the means and the SMD of each."""
	if balance:
		print('balance (SMD, |SMD| > 0.25 an imbalance): ' + '; '.join(
			f"{k.lower()} {_num(v.get('affected'))} / {_num(v.get('control'))}, SMD {_num(v.get('smd'))}"
			for k, v in balance.items()))


def _recovery(args, services, progress):
	"""The recovery metrics after a disturbance (services.recovery_metrics): a row per series."""
	try:
		res = services.recovery_metrics(json.loads(args.region), start=args.start, end=args.end, event=args.event,
		                                step=args.step, metric=args.metric, stat=args.stat, scale=args.scale,
		                                affected=args.affected, control=args.control,
		                                reference_years=args.reference_years, equilibrium=args.equilibrium,
		                                min_coverage=args.min_coverage, common_pixels=args.common_pixels, csv=args.csv, chart=args.png, progress=progress,
		                                ring=_ring(args), pairs=json.loads(args.pairs) if args.pairs else None,
		                                placebo=args.placebo, direction=args.direction, where=_where(args), **args.source)
	except ValueError as e:
		sys.exit(_error(e, args))
	if JSON_TABLES is not None:  # --json: every column of the table (those of the CSV), and the checks of the control
		_table(res['rows'], services.RECOVERY_COLUMNS)
		for k in ('pre_fit', 'gaps', 'control_change', 'placebo'):
			got = {f"{p['affected']} | {p['control']}": p[k] for p in res['pairs'] if p.get(k)} if res.get('pairs') \
			      else res.get(k)
			if got:
				JSON_TABLES[k] = _plain(got)
		if res.get('ring'):
			JSON_TABLES['ring'] = _plain({k: v for k, v in res['ring'].items() if k != 'where'})
	else:
		_table(_fmt(res['rows']), ['series'] + (['region'] if args.pairs else []) + ['direction', 'n_reference', 'S95', 'minimum_effect',
		       'impact_pct', 'impact_mad', 'DIT_years', 'RRT_years', 'RET_years', 'recovered_pct'])
	if res.get('ring'):
		_balance(res['ring'].get('balance'))
	fits = [(f"{p['affected']} | {p['control']}", p.get('pre_fit')) for p in res.get('pairs') or []] or \
		[(f"{res['affected']} | {res['control']}", res.get('pre_fit'))]
	for name, fit in fits:
		if fit:
			t = fit.get('trend') or {}
			print(f"before the event, {name}: r of the anomalies {_num(fit.get('r'))}, sd of the difference "
			      f"{_num(fit.get('difference_sd'))}, trend of the difference {_num(t.get('sen_per_year'))} per year "
			      f"(p {_num(t.get('p_value'))})")
	gaps = [(f"{p['affected']} | {p['control']}", p.get('gaps')) for p in res.get('pairs') or []] or \
		[(f"{res['affected']} | {res['control']}", res.get('gaps'))]
	for name, g in gaps:
		if g:
			print(f"gaps, {name}: {100 * g['affected']:.0f} % and {100 * g['control']:.0f} %, {100 * g['union']:.0f} % "
			      'in either (filled in the difference)')
	nulls = [(f"{p['affected']} - {p['control']}", p.get('placebo')) for p in res.get('pairs') or []] or \
		[(res['affected'] if not res.get('control') else f"{res['affected']} - {res['control']}", res.get('placebo'))]
	for name, placebo in nulls:
		got = (placebo or {}).get('difference' if (placebo or {}).get('difference') else 'affected')
		if got:
			im = got['metrics']['impact_mad']
			rrt = got['metrics']['RRT_years']
			print(f"null events, {name}: {got['n']} ({got['events'][0]} to {got['events'][-1]}); impact "
			      f"{_num(im['observed'])} MAD, p {_num(im['p_value'])}; RRT percentile {_num(rrt['percentile'])}")
	files = (f" | CSV {res['csv']}" if res['csv'] else '') + (f" | chart {res['chart']}" if res['chart'] else '')
	found = [m for one in ([p.get('metrics') for p in res.get('pairs') or []] or [res.get('metrics')]) for m in (one or {}).values()]
	empty = '; '.join((['not back in the reference interval (median ± MAD)'] if any(
		m.get('RRT_years') is None and not m.get('reference_reason') and m.get('impact') is not None for m in found) else [])
		+ list(dict.fromkeys(f"not known, {m['reference_reason']}" for m in found if m.get('reference_reason')))
		+ (['not computed, see the notes of the metrics'] if any(
			m.get('impact') is None and not m.get('reference_reason') for m in found) else [])) or \
		'not back in the reference interval (median ± MAD)'
	print(f"\n{res['title']} | scale {res['scale']:g} m | years from the event; RRT empty: {empty}" + files
	      + _documented(res))


LAST_STEPS = 10  # of each region, in the table of the anomalies: 10 summers, or the last 10 months


def _last_steps(res):
	"""Print the z of the last LAST_STEPS steps of each region of the anomalies RES, also those that are in no episode: whoever
	asks for a dry year sees it without opening the CSV. Without those after the last image."""
	from . import composite
	regions, n = {}, 0
	for r in res['rows']:
		regions.setdefault(r['region'], []).append(r)
	rows = []
	for mine in regions.values():
		while mine and mine[-1]['value'] is None:
			mine = mine[:-1]
		n = max(n, len(mine))
		rows += [dict(r, step=composite.step_name(r['date'], res['step'], res.get('season'))) for r in mine[-LAST_STEPS:]]
	if not rows:
		return
	_table(_fmt(rows), ['region', 'step', 'value', 'reference_mean', 'reference_n', 'z', 'p_value']
	       + [k for k in ('low_coverage',) if any(r.get(k) for r in rows)])
	if n > LAST_STEPS:
		print(f"The last {LAST_STEPS} of {n} steps{' of each region' if len(regions) > 1 else ''}: "
		      + ('the others are in the CSV' if res['csv'] else 'give --csv FILE for all of them'))
	print()


def _anomalies(args, services, progress):
	"""The standardized anomalies of a variable (services.anomalies): its last steps, its episodes, and a summary per region."""
	try:
		res = services.anomalies(json.loads(args.region), start=args.start, end=args.end, step=args.step,
		                         metric=args.metric, stat=args.stat, reference=args.reference, threshold=args.threshold,
		                         min_years=args.min_years, scale=args.scale, min_coverage=args.min_coverage,
		                         common_pixels=args.common_pixels, csv=args.csv, chart=args.png, progress=progress, where=_where(args), **args.source)
	except ValueError as e:
		sys.exit(_error(e, args))
	if JSON_TABLES is not None:  # --json: the z of each step too
		_table(res['rows'], services.ANOMALY_COLUMNS)
	else:
		_last_steps(res)
	if res['episodes'] or JSON_TABLES is not None:
		_table(_fmt(res['episodes']), services.EPISODE_COLUMNS, 'episodes')
	else:
		print(f"No episode with |z| ≥ {res['threshold']:g}")
	for name, s in res['summary'].items():
		print(f"{name}: {s['steps_with_z']} of {s['steps']} steps with z; {s['negative_steps']} at most "
		      f"-{res['threshold']:g} and {s['positive_steps']} at least {res['threshold']:g}")
	files = (f" | CSV {res['csv']} and {res['episodes_csv']}" if res['csv'] else '') + (
		f" | chart {res['chart']}" if res['chart'] else '')
	print(f"\n{res['title']} | scale {res['scale']:g} m" + files + _documented(res))
	maps = res.get('episode_maps') or []
	if JSON_TABLES is not None:
		_table(maps, ['region', 'start', 'end', 'map'], 'episode_maps')
	order = services.anomaly.strongest_first(res['episodes']) if maps else []
	for sign in ('negative', 'positive'):  # both: the strongest of all may be a wet one, and the question a drought
		mine = [i for i in order if res['episodes'][i]['sign'] == sign]
		k = next((i for i in mine if maps[i].get('map')), None)
		if k is None:
			if mine:  # all of them across the new year, or with too few years: no map
				e = res['episodes'][mine[0]]
				print(f"The strongest {sign} episode by intensity ({e['region']}, {e['start']} to {e['end']}, peak "
				      f"{e['peak']:+.2f}) has no map on each pixel", file=sys.stderr)
			continue
		# where it was: the map of its standardized anomaly on each pixel
		strongest, m = res['episodes'][k], maps[k]['map']
		which = f'the strongest {sign} episode by intensity' + ('' if k == mine[0] else ' with a map')
		season = f" --season {' '.join(m['season'])}" if m.get('season') else ''
		highest = max((res['episodes'][i] for i in mine), key=lambda e: abs(e['peak']))
		if abs(highest['peak']) > abs(strongest['peak']):  # a longer episode of lower z: the most extreme one is another
			print(f"The {sign} episode with the most extreme step is another one: {highest['region']}, {highest['start']} to "
			      f"{highest['end']}, peak {highest['peak']:+.2f}", file=sys.stderr)
		print(f"The map of {which} ({strongest['region']}, {strongest['start']} to {strongest['end']}, "
		      f"peak {strongest['peak']:+.2f}, intensity {strongest['intensity']:+.2f}) "
		      f"on each pixel: monitoreo compare-map {args.map_options} --start {m['start']} "
		      f"--end {m['end']} --other-start {m['other_start']} --other-end {m['other_end']}{season} "
		      f"--metric {m['metric']} --z", file=sys.stderr)


def _count(args, services, progress):
	"""The images and valid observations of a variable per step (services.image_count): a row per step and region."""
	try:
		res = services.image_count(json.loads(args.region), start=args.start, end=args.end, step=args.step,
		                           scale=args.scale, csv=args.csv, chart=args.png, progress=progress, where=_where(args),
		                           **args.source)
	except ValueError as e:
		sys.exit(_error(e, args))
	_table(_fmt(res['rows']), services.IMAGE_COUNT_COLUMNS)
	files = (f" | CSV {res['csv']}" if res['csv'] else '') + (f" | chart {res['chart']}" if res['chart'] else '')
	print(f"\n{res['title']} | scale {res['scale']:g} m | observations: valid images per pixel (mean over the pixels "
	      f"with data; observations_all: over the whole region); coverage: fraction of the region with data" + files + _documented(res))


def _range_label(res, default='p1-p99'):
	"""The range of the colours of RES in a few words: pLOW-pHIGH (its percentiles), 'given' (vmin and vmax) or
	DEFAULT (a result without stretch)."""
	st = res.get('stretch') if isinstance(res.get('stretch'), dict) else {}
	if st.get('method') == 'given':
		return 'colours given'
	if st.get('method') == 'mixed':  # one end given, the other from a percentile (or the catalog)
		lo, hi = st.get('percentiles') or (None, None)
		other = 'catalog' if lo is None else f'p{hi:g}' if st.get('given') == 'min' else f'p{lo:g}'
		return f'vmin given-{other}' if st.get('given') == 'min' else f'{other}-vmax given'
	if st.get('percentiles'):
		lo, hi = st['percentiles']
		return f'p{lo:g}-p{hi:g}'
	return default


def _stretch(res):
	"""How the colours of RES were stretched, after ' | ' ('' without it)."""
	st = res.get('stretch')
	return f" ({st['text']})" if isinstance(st, dict) and st.get('text') else ''


def _no_data(res):
	"""The share of the region without data in the map RES (its no_data), after ' | ' ('' without it, or without any)."""
	text = (res.get('no_data') or {}).get('text')
	return f' | {text}' if text else ''


def _axis(lim):
	"""The range LIM of a y axis, (min, max) or None, in words."""
	return f'{lim[0]:g} to {lim[1]:g}' if lim else 'from the data'


def _profile(res, services, files):
	"""The table of a seasonal profile by day of the year (services.time_series with --doy and --interannual or
	--other-variable), its title and, for each variable, its pixel size, unit and y axis; then FILES (CSV and chart)."""
	names = res.get('variables') or []
	two = len(names) > 1
	_table(_fmt(res['profile']), [c for c in services.timeseries.PROFILE_COLUMNS if c != 'variable' or two])
	units, scales = res.get('units') or {}, res.get('scales') or {}
	if two:
		scale = ', '.join(f'{n} {scales[n]:g} m' if scales.get(n) else n for n in names)
		unit = ', '.join(f"{n} {units.get(n) or '(no unit)'}" for n in names)
		what = (f" | scale {scale} | units {unit} | left y axis ({names[0]}) {_axis(res.get('ylim'))}, right y axis "
		        f"({names[1]}) {_axis(res.get('other_ylim'))}")
	else:
		what = (f" | scale {res['scale']:g} m" + (f" | unit {res['unit']}" if res['unit'] else '')
		        + f" | y axis {_axis(res.get('ylim'))}")
	print(f"\n{res['title']}{what}{files}"
	      + _documented(res))


def _trend_or_compare_map(args, services):
	"""The GeoTIFF of the trend on each pixel (services.download_trend) or of the difference of two periods
	(services.download_comparison)."""
	tiles = lambda d, t: print(f'  {d}/{t} tiles', file=sys.stderr)  # noqa: E731
	same = dict(args.source, start=args.start, end=args.end, metric=args.metric, where=_where(args),
	            resolution=args.resolution, path=args.out, progress=tiles, vmin=args.vmin, vmax=args.vmax,
	            percentiles=args.percentiles)
	try:
		region = json.loads(args.region)
		if args.cmd == 'trend-map':
			res = services.download_trend(region, step=args.step, part=args.part, test=args.test, alpha=args.alpha,
			                              fdr=args.fdr, deseasonalize=args.deseasonalize, min_years=args.min_years, **same)
		else:
			res = services.download_comparison(region, other_start=args.other_start, other_end=args.other_end,
			                                   temporal=args.temporal, interannual=args.interannual, z=args.z,
			                                   fdr=args.fdr, detrend=args.detrend, **same)
	except ValueError as e:
		sys.exit(_error(e, args))
	first = res['bands'][0]
	colours = f"colours of the {first} {res['min']:.4g} to {res['max']:.4g} {res['unit']}".rstrip() \
		if res.get('min') is not None else 'no significant pixel' if res.get('none_significant') else 'no valid pixel'
	print(f"{res['file']}: {res['name']} | {res['grid']['width']} x {res['grid']['height']} pixels of "
	      f"{res['resolution']:g} m | bands {', '.join(res['bands'])} | {colours}" + _stretch(res) + _no_data(res) + _documented(res))


def _image(args, services):
	"""GeoTIFFs of the map of a variable (services.download_image, --out) and of the true colour of the same images
	(services.download_rgb, --rgb), or of one of them: with both, the true colour gets the pixel size of the map, so
	that both are on the same grid, and what has no true colour is refused before computing the map."""
	from . import variable as variables
	empty = []  # the files without any valid pixel: an error, not an empty map taken for a result
	tiles = lambda d, t: print(f'  {d}/{t} tiles', file=sys.stderr)  # noqa: E731
	try:
		region = json.loads(args.region)
		same = dict(args.source, start=args.start, end=args.end, metric=args.metric, temporal=args.temporal,
		            interannual=args.interannual, where=_where(args))
		resolution = args.resolution
		if args.out:
			if args.rgb:  # its refusals (variable, metric) before Earth Engine computes the map
				variables.check_rgb(services.make_spec(**same))
			res = services.download_image(region, resolution=resolution, path=args.out, progress=tiles, vmin=args.vmin,
			                              vmax=args.vmax, percentiles=args.percentiles,
			                              **same)
			images = 'fixed image' if res.get('images') is None else f"{res['images']} images"  # no dates: none
			if res.get('classes') is not None:  # a categorical layer: the classes in the file
				print(f"{res['file']}: {res['name']} | {res['grid']['width']} x {res['grid']['height']} pixels of "
				      f"{res['resolution']:g} m | {len(res['classes'])} classes: "
				      + '; '.join(c['label'] for c in res['classes'][:10]) + ('...' if len(res['classes']) > 10 else '')
				      + _no_data(res) + _documented(res) if res['classes'] else f"{res['file']}: no valid pixel")
			else:
				print(f"{res['file']}: {res['name']} | {res['grid']['width']} x {res['grid']['height']} pixels of "
				      f"{res['resolution']:g} m | {images} | {_range_label(res)} {res['min']:.4g} to {res['max']:.4g} "
				      f"{res['unit']}".rstrip() + _no_data(res) + _documented(res)
				      if res['min'] is not None else f"{res['file']}: no valid pixel")
			if not res['classes'] if res.get('classes') is not None else res['min'] is None:
				empty.append(res['file'])
			resolution = res['resolution']
		if args.rgb:
			alone = not args.out  # the range given is that of the true colour only without the map of the variable
			res = services.download_rgb(region, resolution=resolution, path=args.rgb, progress=tiles,
			                            percentiles=args.percentiles if alone else None,
			                            vmin=args.vmin if alone else None, vmax=args.vmax if alone else None, **same)
			print(f"{res['file']}: {res['name']} | {res['grid']['width']} x {res['grid']['height']} pixels of "
			      f"{res['resolution']:g} m | {res['images']} images | bands {', '.join(res['bands'])} | reflectance "
			      f"{res['min']:.4g} to {res['max']:.4g} ({_range_label(res, 'p2-p98')})" + _documented(res)
			      if res['min'] is not None else f"{res['file']}: no valid pixel")
			if res['min'] is None:
				empty.append(res['file'])
	except ValueError as e:
		sys.exit(_error(e, args))
	if empty:
		sys.exit(f"ERROR: no valid pixel in {', '.join(empty)}: no data over the region in that period, after the pixel "
		         'filters and --where (monitoreo count tells the images and valid observations of each step)')


def _stats(args, services):
	"""Statistics of the map of a variable over each feature of the region (services.region_stats): any of mean,
	median, min, max, std, cv (coefficient of variation, %) and pN, for any variable, also the fixed layers."""
	stats = [s.strip() for s in str(args.stats).split(',') if s.strip()] if args.stats else None  # those of the service
	try:
		res = services.region_stats(json.loads(args.region), start=args.start, end=args.end, metric=args.metric,
		                            temporal=args.temporal, interannual=args.interannual, stats=stats, scale=args.scale,
		                            where=_where(args), zones=json.loads(args.zones) if args.zones else None,
		                            csv=args.csv, chart=args.png, **args.source)
	except ValueError as e:
		sys.exit(_error(e, args))
	shown = list(res.get('stats') or stats or [])
	if any('mode_label' in r for r in res['rows']):  # a categorical layer: the name of the majority class too
		shown.insert(shown.index('mode') + 1 if 'mode' in shown else len(shown), 'mode_label')
	rows, empty = res['rows'], list(res.get('empty_zones') or [])
	if args.zones and JSON_TABLES is None:  # the bands without pixels: rows of the CSV and of --json, not of the table
		empty += [r for r in rows if not r.get('n_pixels')]
		rows = [r for r in rows if r.get('n_pixels')]
	_table(_fmt(rows), ['region'] + (['zone_label'] if args.zones else []) + shown + ['n_pixels']
	       + (['coverage'] if any('coverage' in r for r in rows) else []))
	if empty and JSON_TABLES is not None:
		_table(empty, ['region', 'zone', 'zone_label'], 'empty_zones')
	elif empty:
		several = len({r['region'] for r in rows + empty}) > 1
		names = ', '.join((f"{r['region']}: " if several else '') + r['zone_label'] for r in empty[:10])
		why = '--where or the pixel filters leave none' if res.get('empty_zones') else \
			'outside the region, or --where or the pixel filters leave none'  # the bands of a layer: all of them are rows
		print(f"{len(empty)} zone{'s' if len(empty) > 1 else ''} without pixels left out ({why}): {names}" + (f' and {len(empty) - 10} more' if len(empty) > 10 else ''))
	cv = ' | cv in %' if any(str(s).lower() == 'cv' for s in res.get('stats') or stats or []) else ''
	print(f"\n{res['title']} | scale {res['scale']:g} m" + (f" | unit {res['unit']}" if res['unit'] else '') + cv
	      + _documented(res))


def _areas(args, services):
	"""Hectares and % of each class (services.area_by_class): of a land cover map, of the map of a variable cut at
	--breaks or of its trend on each pixel."""
	try:
		res = services.area_by_class(json.loads(args.region), start=args.start, end=args.end, metric=args.metric,
		                             temporal=args.temporal, interannual=args.interannual, landcover=args.landcover,
		                             year=args.year, breaks=args.breaks, trend=args.trend, step=args.step,
		                             part=args.part, alpha=args.alpha, test=args.test, scale=args.scale, csv=args.csv, chart=args.png,
		                             where=_where(args), other_year=args.other_year, min_years=args.min_years,
		                             fdr=args.fdr, progress=lambda d, t: print(f'  {d}/{t} steps', file=sys.stderr), **args.source)
	except ValueError as e:
		sys.exit(_error(e, args))
	if res.get('step') and res['mode'] == 'breaks':
		_area_steps(res)
		return
	if res['mode'] == 'transitions':
		_table([{k: (f'{v:.1f}' if k in ('ha', 'percent') and isinstance(v, float) and JSON_TABLES is None else v) for k, v in r.items()}
		        for r in res['by_landcover']], ['region', 'from_label', 'to_label', 'ha', 'percent'])
		print()
		for region, ha in res['changed_ha'].items():
			print(f"{region}: changed {ha:.1f} ha, unchanged {res['unchanged_ha'][region]:.1f} ha (by class of the map)")
		pairs = res.get('by_pair') or []
		if len({r['year'] for r in pairs}) > 1 or JSON_TABLES is not None and pairs:  # of CORINE: in which pair of maps the change is
			if JSON_TABLES is None:
				print('\nHectares that differ between each two consecutive maps:')
			_table([{k: (f'{v:.1f}' if k in ('ha', 'percent') and isinstance(v, float) and JSON_TABLES is None else v) for k, v in r.items()}
			        for r in pairs], ['region', 'year', 'other_year', 'ha', 'percent'], name='by_pair')
		print(f"\n{res['title']} | pixels of {res['scale']:g} m | the broad land covers; every pair of classes in the CSV"
		      + (f" | CSV {res['csv']}" if res.get('csv') else '') + (f" | Sankey {res['chart']}" if res.get('chart')
		                                                              else '')
		      + _documented(res))
		return
	cols = ['region', 'class', 'label'] + (['landcover'] if res['mode'] == 'landcover' else []) + \
		(['group_label'] if res.get('by_group') is not None else []) + ['ha', 'percent'] + \
		(['coverage'] if res['mode'] in ('breaks', 'trend') else []) + \
		(['by_chance_ha'] if any('by_chance_ha' in r for r in res['rows']) else [])  # the biome of an ecoregion; the part with data
	digits = {'ha': 1, 'percent': 1, 'coverage': 2, 'by_chance_ha': 1}
	_table([{k: (f'{v:.{digits[k]}f}' if k in digits and isinstance(v, float) and JSON_TABLES is None else v) for k, v in r.items()}
	        for r in res['rows'] if r.get('ha') or r.get('coverage') == 0], cols)
	if res.get('by_chance'):
		if JSON_TABLES is not None:
			_table([res['by_chance']], [k for k in res['by_chance'] if k != 'text'], name='by_chance')
		print('\n' + res['by_chance']['text'])
	print(f"\n{res['title']} | pixels of {res['scale']:g} m | % of the area with classes"
	      + (f" | CSV {res['csv']}" if res.get('csv') else '') + (f" | chart {res['chart']}" if res.get('chart') else '')
	      + _documented(res))


def _area_steps(res):
	"""Print the classes of the breaks in each step (RES of services.area_by_class with breaks and a step): every class of each
	step, also those of 0 ha, and their key figures."""
	from . import classes, composite
	digits = {'ha': 1, 'percent': 1, 'coverage': 2, 'no_data_ha': 1}
	named = JSON_TABLES is None  # the steps by their name (the season 2022-23); in the JSON, their first day
	marks = [k for k in ('partial', 'low_coverage') if any(k in r for r in res['rows'])]
	_table([{**{k: (f'{v:.{digits[k]}f}' if named and k in digits and v is not None else '' if named and v is None else v)
	            for k, v in r.items()}, 'step': composite.step_name(r['date'], res['step'], res.get('season'))} for r in res['rows']],
	       ['region', 'step' if named else 'date', 'class', 'label', 'ha', 'percent', 'coverage', 'no_data_ha'] + marks)
	empty = res.get('empty_steps') or []  # why their rows are empty: the warning goes before the table, far from them
	if named:
		for line in classes.empty_text(empty, len({r['region'] for r in res['rows']}), res.get('season'), '--landsat7-fill'):
			print(line)
		print()
		for item in res['summary']:
			print(classes.summary_text(item))
	else:
		_table(res['summary'], ['region', 'class', 'label', 'first', 'lowest', 'highest', 'last', 'changes', 'trend', 'n_steps', 'left_out'],
		       name='summary')
		if empty:
			_table(empty, ['region', 'date', 'name', 'n_images', 'fill'], name='empty_steps')
	print(f"\n{res['title']} | pixels of {res['scale']:g} m | % of the area with classes"
	      + (f" | CSV {res['csv']}" if res.get('csv') else '') + (f" | chart {res['chart']}" if res.get('chart') else '')
	      + _documented(res))


def _timelapse(args, services):
	"""Animation of a variable over the region (services.timelapse): the GIF or the MP4, its frames and its colours."""
	try:
		res = services.timelapse(json.loads(args.region), start=args.start, end=args.end, step=args.step,
		                         metric=args.metric, vmin=args.vmin, vmax=args.vmax, fps=args.fps,
		                         dimensions=args.dimensions, path=args.out, where=_where(args),
		                         percentiles=args.percentiles, same_colours=args.same_colours,
		                         progress=lambda d, t: print(f'  {d}/{t} frames', file=sys.stderr), **args.source)
	except ValueError as e:
		sys.exit(_error(e, args))
	if JSON_TABLES is not None:  # --json: the range of the colours of each frame as numbers
		_table([{'frame': i, 'label': f['label'], 'images': f['images'], 'min': f.get('min'), 'max': f.get('max')}
		        for i, f in enumerate(res['frames'], 1)], ['frame', 'label', 'images', 'min', 'max'])
	else:
		_table([{'frame': i, 'label': f['label'], 'images': f['images'],
		         'colours': f"{f['min']:.4g} to {f['max']:.4g}" if f.get('min') is not None else ''}
		        for i, f in enumerate(res['frames'], 1)], ['frame', 'label', 'images', 'colours'])
	print(f"\n{res['file']}: {res['name']} | {res['n_frames']} frames, {res['fps']:g} per second | colours "
	      f"{res['min']:.4g} to {res['max']:.4g} {res['unit']}".rstrip() + _stretch(res)
	      + _documented(res))
	if res.get('note'):
		print(res['note'], file=sys.stderr)


def _transect(args, services):
	"""Profile of a variable along a line (services.transect): the value and the elevation of each segment."""
	try:
		res = services.transect(args.line, start=args.start, end=args.end, metric=args.metric, temporal=args.temporal,
		                        interannual=args.interannual, spacing=args.spacing, points=args.points, csv=args.csv,
		                        chart=args.png, where=_where(args), scale=args.scale, **args.source)
	except ValueError as e:
		sys.exit(_error(e, args))
	high = any('elevation' in r for r in res['rows'])  # none over the sea
	_table(_fmt(res['rows']), ['distance_m', 'value'] + (['elevation'] if high else []) + ['lon', 'lat'])
	print(f"\n{res['title']} | segments of {res['spacing']:.4g} m" + (' | elevation in m' if high else '')
	      + (f" | unit {res['unit']}" if res['unit'] else '') + (f" | CSV {res['csv']}" if res.get('csv') else '')
	      + (f" | chart {res['chart']}" if res.get('chart') else '')
	      + _documented(res))


def _fmt(rows, digits=4):
	if JSON_TABLES is not None:  # --json: the values as computed
		return rows
	return [{k: (f'{v:.{digits}g}' if isinstance(v, float) else v) for k, v in r.items()} for r in rows]


def _tide_note(res):
	"""What was done with the tide (option --tide) in the answer RES, in words, and with --json its numbers too."""
	if JSON_TABLES is not None:
		JSON_TABLES.update({k: res[k] for k in ('tide', 'tide_note') if res.get(k)})
	elif res.get('tide_note'):
		print(f"\n{res['tide_note']}")


def _trend_or_compare(args, services):
	progress = lambda d, t: print(f'  {d}/{t} steps', file=sys.stderr)  # noqa: E731
	try:
		region = json.loads(args.region)
		same = dict(args.source, start=args.start, end=args.end, step=args.step, metric=args.metric, stat=args.stat,
		            scale=args.scale, csv=args.csv, chart=args.png, progress=progress, where=_where(args),
		            min_coverage=args.min_coverage, common_pixels=args.common_pixels)
		if args.cmd == 'trend':
			res = services.trend_table(region, test=args.test, deseasonalize=args.deseasonalize,
			                           zones=json.loads(args.zones) if args.zones else None, check_metric=args.check_metric, tide=args.tide, **same)
		else:
			res = services.compare_series(region, other_start=args.other_start, other_end=args.other_end, **same)
	except ValueError as e:  # e.g. an image given as a collection, a unit that is not UDUNITS
		sys.exit(_error(e, args))
	if args.cmd == 'trend':
		from . import trends
		zoned = (['feature', 'zone', 'zone_label', 'zone_from', 'zone_to', 'zone_ha', 'zone_percent'] if JSON_TABLES is not None else
		         ['zone_ha', 'zone_percent']) if args.zones else []
		_table(_fmt(res['rows']), ['region'] + zoned + ['key', 'label', 'n', 'tau', 'z', 'p_value', 'significant',
		                                                'p_ar1', 'phi', 'slope', 'intercept']
		       + (list(trends.METRIC_COLUMNS) if JSON_TABLES is not None or any(r.get('p_other') is not None for r in res['rows']) else [])
		       + (list(trends.CHANGE_COLUMNS) if JSON_TABLES is not None else
		          [c for c in trends.CHANGE_COLUMNS if not c.startswith('value')] if any(r['change_year'] is not None for r in res['rows'])
		          else []))
		extra = f" | slope in {res['unit']} / year" if res['unit'] else ' | slope per year'  # no unit given
		cols = ['series', 'n', 'years', 'tau', 'z', 'p_independent', 'z_corrected', 'p_corrected', 'significant', 'p_ar1', 'phi',
		        'slope', 'p_homogeneity', 'p_homogeneity_corrected', 'homogeneous']
		if res.get('seasonal'):
			print('\nSeasonal Kendall test of each region over the parts of the year (Hirsch et al. 1982; corrected: with '
			      'the covariance of the parts, Hirsch & Slack 1984; significant: p_corrected < alpha):')
			_table(_fmt(res['seasonal']), ['region'] + cols, name='seasonal')
		if res.get('regional'):
			print('\nRegional Kendall test of each part of the year over the regions (Helsel & Frans 2006; corrected: '
			      'with the covariance of the regions):')
			_table(_fmt(res['regional']), ['key', 'label'] + cols, name='regional')
		if res.get('region_differences'):
			print('\nTrend of the yearly difference between the regions (region minus other_region; p_adjusted: Holm 1979; '
			      'significant: p_adjusted < alpha):')
			_table(_fmt(res['region_differences']), ['region', 'other_region', 'key', 'label', 'n', 'tau', 'z', 'p_value', 'p_adjusted',
			                                         'significant', 'p_ar1_adjusted', 'phi', 'slope'], name='region_differences')
		if res.get('zone_differences'):
			print('\nTrend of the yearly difference between the zones (zone minus other_zone; p_adjusted: Holm 1979; '
			      'significant: p_adjusted < alpha):')
			_table(_fmt(res['zone_differences']), ['region', 'key', 'label', 'zone_label', 'other_zone_label', 'n', 'tau', 'z',
			                                       'p_value', 'p_adjusted', 'significant', 'p_ar1_adjusted', 'slope'], name='zone_differences')
		for note in [k for k in ('zones_note', 'regions_note', 'small_zones') if res.get(k)]:
			if JSON_TABLES is not None:
				JSON_TABLES[note] = res[note]
			elif note != 'small_zones':  # (in the warnings)
				print(f'\n{res[note]}')
		if res.get('seasonal') or res.get('regional'):
			print('\nhomogeneous: whether the series combined share the trend (homogeneity test of van Belle & Hughes 1984; '
			      'corrected: with their covariance); False: read the trend of each one, not the common one')
		print('\np_ar1: the p-value if each year depends on the one before (test mk-ar1), phi: how much (0 to 1)')
		if any(r.get('p_other') is not None for r in res['rows']):
			print('slope_other, p_other: the trend with the other usual metric of each year, other_metric')
		if any(r['change_year'] is not None for r in res['rows']):
			print('p_change: whether the slope changes within the period; change_year: about when; slope_until, slope_since: the trend '
			      'up to that year and after it')
		_tide_note(res)
	else:
		_table(_fmt(res['profile']), ['region', 'key', 'label', 'reference', 'other', 'difference', 'std_reference',
		                              'std_other', 'n_reference', 'n_other', 'coverage_reference', 'coverage_other'])
		extra = ''
	print(f"\n{res['title']} | scale {res['scale']:g} m{extra}"
	      + (f" | CSV {res['csv']}" if res['csv'] else '') + (
		      f" and {res['differences_csv']}" if res.get('differences_csv') else '')
	      + (f" | chart {res['chart']}" if res['chart'] else '') + _documented(res))


def _burn(args, services):
	"""Burn severity of a fire (services.burn_severity): the hectares of each class of the USGS and the burned area of
	each region (dNBR), the statistics of the RBR, or the hectares of each class of Miller & Thode 2007, the changed
	area of each region and the statistics of the RdNBR, and the CSV, GeoTIFF and README written."""
	from . import fire
	try:
		res = services.burn_severity(json.loads(args.region), args.sensor, args.start, args.end, args.other_start,
		                             args.other_end, args.metric, season=args.season, resolution=args.resolution,
		                             path=args.out,
		                             csv=args.csv, index=args.index, where=_where(args), collection=args.collection,
		                             progress=lambda d, t: print(f'  {d}/{t} tiles', file=sys.stderr),
		                             perimeter=args.perimeter, burned_min=args.burned_min, min_ha=args.min_ha,
		                             seed=args.seed, largest=args.largest,
		                             offset_region=json.loads(args.offset_region) if args.offset_region else None,
		                             **_topographic(args))
	except ValueError as e:
		sys.exit(f'ERROR: {e}')

	def cells(rows):  # hectares with a decimal, the rest with 4 digits, and nothing for the open ends of the classes
		if JSON_TABLES is not None:  # --json: as computed
			return rows
		return [{k: '' if v is None else f'{v:.1f}' if k in ('ha', 'no_data_ha', 'no_data_percent') else f'{v:.4g}' if isinstance(v, float) else v
		         for k, v in r.items()} for r in rows]
	stats = services.RBR_COLUMNS  # region, mean, median, std, cv (%), p10, p90, min, max and ha
	if res['index'] == 'RBR':
		_table(cells(res['stats']), stats, 'stats')
	elif res['index'] == 'RdNBR':
		_table(cells(res['classes']), services.RDNBR_COLUMNS, 'classes')
		print()
		for region, ha in (res.get('burned_ha') or {}).items():  # unchanged is not unburned (Miller & Thode 2007)
			print(f'{region}: changed area (RdNBR >= {fire.RDNBR_BURNED:g}) {ha:.1f} ha')
		if res.get('stats'):
			print()
			_table(cells(res['stats']), stats, 'stats')
	else:
		_table(cells(res['classes']), services.BURN_COLUMNS, 'classes')
		print()
		for region, ha in res['burned_ha'].items():
			print(f'{region}: burned area (dNBR >= {fire.BURNED:g}) {ha:.1f} ha')
	if res['index'] == 'RBR':
		print()
	for region, text in fire.no_data_lines(res):  # also 0 ha: then the hectares are those of the whole region
		print(f'{region}: without data {text}')
	if res.get('offset') is not None:
		print(f"\ndNBR offset (median of --offset-region, subtracted): {res['offset']:.4g}")
	if res.get('perimeter'):
		print()
		for region, ha in res['perimeter_ha'].items():
			print(f"{region}: perimeter of the burned area ({res['index']} >= {res['burned_min']:g}, patches and "
			      f"islands of at least {res['min_ha']:g} ha) {ha:.1f} ha in {res['perimeter_patches'][region]} patches"
			      + (f" ({res['perimeter_kept']})" if res.get('perimeter_kept') else ''))
	print(f"\n{res['title']} | pixels of {res['scale']:g} m"
	      + (f" | CSV {res['csv']}" if res.get('csv') else '') + (f" | GeoTIFF {res['file']}" if res.get('file') else '')
	      + (f" | perimeter {res['perimeter']}" if res.get('perimeter') else '')
	      + _documented(res))


def _publish(args):
	from . import publish, services
	if args.lang and not args.remove:
		sys.exit('ERROR: --lang goes with --remove: the language of a report to publish is its lang in its YAML')
	try:
		if not (args.reports or args.remove or args.tags or args.check):
			publish.install_viewer(args.site)
			publish.update_catalog(args.site)
			print(f'Updated the viewer and the catalogue of {publish.site_folder(args.site)}')
		for rid in args.remove:
			res = services.remove_report(rid, args.site, args.lang)
			print(f"Removed {rid}{f' ({args.lang})' if args.lang else ''} from {res['site']}")
		for rid, *tags in args.tags:
			res = services.tag_report(rid, tags, args.site)
			print(f"Tags of {rid}: {', '.join(res['tags']) or 'none'}")
		for path in args.reports:
			res = services.publish_report(path, args.site)
			for r in res['reports']:
				print(f"Published {r['id']} ({r['lang']}): {r['title']}")
	except (ValueError, RuntimeError, FileNotFoundError) as e:
		sys.exit(f'ERROR: {e}')
	problems = services.check_site(args.site)
	for p in problems:
		print(f'  {p}', file=sys.stderr)
	if problems:
		sys.exit(f'ERROR: {len(problems)} problems in the site')
	print(f'Site {publish.site_folder(args.site)} is right; see it with: monitoreo serve {args.site or ""}'.rstrip())


def _mcp(args):
	"""Start the MCP server, after installing the last version of GitHub (then it starts again, with that version)."""
	if not args.no_update:
		from . import update
		if update.ensure_latest('mcp,plot') == 'updated':
			# -P: without the current folder in the path, whose files could take the place of the modules of Python
			cmd = [sys.executable] + (['-P'] if sys.version_info >= (3, 11) else []) + \
			      ['-m', 'monitoreo.cli', 'mcp', '--no-update']
			if os.name == 'nt':  # no exec on Windows: run it with the same stdin and stdout
				sys.exit(subprocess.call(cmd))
			os.execv(sys.executable, cmd)
	from . import mcp_server
	mcp_server.main()


def _assistant(args):
	"""Start the assistant, after installing the last version of GitHub (then it starts again, with that version);
	if it is open already, only open it."""
	if sys.stderr is None or sys.stdout is None:  # pythonw.exe (Windows) or an app of macOS: the messages to a file
		folder = os.path.expanduser(os.environ.get('MONITOREO_OUTPUT') or '~/MonitorEO')
		os.makedirs(folder, exist_ok=True)
		sys.stdout = sys.stderr = open(os.path.join(folder, 'assistant-output.log'), 'a', encoding='utf-8', buffering=1)
	if not args.no_update and not _listening(args.port):
		from . import update
		window = not (args.browser or args.no_browser)
		if (_update_in_window() if window else update.ensure_latest('assistant')) in ('updated', 'shown'):
			cmd = [sys.executable] + (['-s'] if sys.flags.no_user_site else []) + \
			      ['-m', 'monitoreo.cli', 'assistant', '--no-update', '--port', str(args.port)] + \
			      (['--browser'] if args.browser else []) + (['--no-browser'] if args.no_browser else [])
			if os.name == 'nt':
				sys.exit(subprocess.call(cmd))
			os.execv(sys.executable, cmd)
	from . import assistant
	assistant.run(args.port, browser=not args.no_browser, window=not (args.browser or args.no_browser))


def _listening(port):
	import socket
	with socket.socket() as s:
		return s.connect_ex(('127.0.0.1', port)) == 0


UPDATING = '''<!doctype html><meta charset="utf-8"><body style="font: 15px system-ui, sans-serif; margin: 28px;
color: #1f2d27; background: #fff"><h2 style="margin: 0 0 12px; color: #2e6b4f">Updating MonitorEO…</h2>
<p>There is a new version on GitHub: it is downloaded and installed (a minute) and then the assistant opens.</p>'''


def _update_in_window():
	"""update.ensure_latest('assistant') with a small window that says so while it installs a new version (an
	assistant opened without a terminal shows nothing else meanwhile): 'shown' if that window was shown, as then the
	assistant has to start in another process (pywebview starts once in each)."""
	from . import update
	try:
		if sys.platform.startswith('linux'):  # before pywebview starts its engine (only Linux needs the assistant here)
			from .assistant import _window_without_gpu
			_window_without_gpu()
		import webview
	except Exception:  # without pywebview the assistant opens in the browser: as in a terminal
		return update.ensure_latest('assistant')
	installing, done, out = threading.Event(), threading.Event(), {}

	def work():
		try:
			out['result'] = update.ensure_latest('assistant', installing=installing.set)
		finally:
			done.set()
			installing.set()
	threading.Thread(target=work, daemon=True).start()
	installing.wait()
	if done.is_set():  # the last version, or no connection: nothing to show
		return out.get('result', 'offline')
	try:
		win = webview.create_window('MonitorEO AI Assistant', html=UPDATING, width=520, height=200, resizable=False)
		webview.start(lambda: (done.wait(), win.destroy()))
	except Exception as e:
		print(f'WARNING: cannot show the window of the update ({type(e).__name__}: {e})', file=sys.stderr)
	done.wait()
	return 'shown'


def _download(args, services):
	from . import recipe
	try:
		rec = recipe.read(args.recipe)
		services.init(args.project or rec.get('project') or None, warn=False)
		area = json.loads(args.area) if args.area.lstrip().startswith('{') else args.area

		def progress(file, done, total):
			print(f'\r  {file}: {done}/{total} tiles', end='\n' if done == total else '', file=sys.stderr, flush=True)

		res = services.download_variables(rec, area, args.out, args.layer, only=args.only, dry_run=args.dry_run,
		                                  overwrite=args.overwrite, drive_all=args.drive, drive_dir=args.drive_dir,
		                                  wait=not args.no_wait, tile=args.tile, workers=args.workers,
		                                  log=None if args.dry_run else lambda m: print(m, flush=True),
		                                  progress=progress)
	except (ValueError, RuntimeError) as e:
		sys.exit(f'ERROR: {e}')
	if args.dry_run:
		print(f"Study area: {res['area']}")
		for name, g in res['grids'].items():
			print(f"{name} grid: {g['crs']}, {g['resolution']:g} m, {g['width']} x {g['height']} pixels, "
			      f"{g['mb_per_variable']:g} MB per variable")
		for e in res['ecoregions']:
			print(f"  ecoregion {e['ECO_ID']}: {e['ECO_NAME']} ({e['BIOME_NAME']})")
		for f in res['files']:
			n = f['images']
			print(f"  {f['file']}: {'fixed image' if n is None else str(n) + ' images'}"
			      + (f" (pixel filters: {', '.join(f['pixel_filters']) or 'none'})" if 'pixel_filters' in f else ''))
		return
	if res['done']:
		print(f"\nDone: {', '.join(res['folders'].values())} (NoData -9999).")
	else:
		sys.exit(1)


if __name__ == '__main__':
	main()
