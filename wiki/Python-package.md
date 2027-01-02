*[Versión en español](Python)*

# Python package

The `monitoreo` package is the base of all the tools: the QGIS plugin, the MCP server and the R package call its
functions. They are all in `monitoreo.services`, return Python dictionaries and lists (easy to pass to pandas) and can
write CSV, PNG and GeoTIFF files.

The common options (regions, periods, metrics,
filters) are explained in [Concepts](Concepts).

The examples on this page are real and use the **Sierra Nevada National Park** (WDPA ID 389011).

## Installation

With [Miniforge](https://github.com/conda-forge/miniforge) (conda with conda-forge only; the `defaults` channel of
Anaconda requires a license for large organizations):

```bash
curl -O https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/main/environment.yml
conda env create -f environment.yml
conda activate monitoreo
```

The `monitoreo` environment brings Python 3.12, Earth Engine, GDAL (to read vector layers and write GeoTIFF),
matplotlib (charts), the MCP server and the `monitoreo` package from GitHub.

Or with pip, in any Python 3.9 or later (without GDAL, regions from files do not work):

```bash
pip install "monitoreo[mcp,plot] @ https://github.com/monitoreo-obsnev/monitoreo/archive/refs/heads/main.zip"
```

If you have never used a terminal or conda, the [step-by-step installation](MCP-server#step-3-python-miniforge)
explains how to install Miniforge and the environment on Windows and macOS.

**Your Earth Engine account**, only if you are going to use it (without it, `mo.init(shared=True)` computes with the
shared account of MonitorEO): once per computer, in a terminal with the environment activated,

```bash
earthengine authenticate
```

(or `rgee::ee_Initialize()` if you already use rgee). The browser opens to sign in with your Google account. The
credentials are saved in `~/.config/earthengine/credentials` and also work for the command line, the MCP server, R
and QGIS. How to create the account and choose your project: [Earth Engine account](Earth-Engine-account).

Check that everything works:

```bash
monitoreo parks "Sierra Nevada"
```

It should list the protected areas with that name and their WDPA ID, computed with the shared account; with your
account, `monitoreo --project my-ee-project parks "Sierra Nevada"`.

**Updating**: repeat the pip installation adding `--force-reinstall`. `monitoreo --version` (or
`monitoreo.__version__`) gives the installed version.

## 1. Connect to Earth Engine

```python
from monitoreo import services as mo

mo.init(shared=True)          # the shared account of MonitorEO
# mo.init('my-ee-project')    # or your account and your project (or mo.init() with EE_PROJECT)

p = mo.own_projects()  # your Google Cloud projects registered in Earth Engine (after earthengine authenticate)
# {'account': 'you@mail', 'projects': [{'project': 'ee-yourname', 'name': None, 'registration': 'noncommercial'}],
#  'register': 'https://code.earthengine.google.com/register'}
```

Without a project nor `shared=True`, `mo.init()` does not connect and asks for a project: the shared account is only
for MonitorEO and its users, not for other applications built with the package
([terms of use](Concepts#terms-of-use-of-the-shared-account)). The tools of MonitorEO (QGIS, the assistant, R, the
command line and the MCP server) still use it when they have no project.

With the shared account you have your **research EECUs**: 100 EECU-h per month, for research only; when they run out,
`init()` does not connect to the shared account until the next month, and the error says so
([Concepts](Concepts#eecus-and-research-eecus)). MonitorEO does not show the EECUs spent. When Earth Engine puts the
project in restricted mode, `mo.quota_warning()` gives the warning.

`mo.own_projects(known=())` lists the Google Cloud projects of the account of `earthengine authenticate` registered in
Earth Engine (`registration`: `noncommercial` or `commercial`), to give one to `mo.init()`; `known`, others to check.
Google does not let it list all your projects, so it gives those it finds (that of `EE_PROJECT` or `earthengine
set_project`, those of the Google Cloud CLI, the `ee-<user>` project that the Earth Engine registration creates, those
of BigQuery and, when one of them has the Resource Manager API enabled, all of them), each one checked in Earth Engine
without computing: if yours is missing, give it anyway. `register` is where to register one
([Earth Engine account](Earth-Engine-account#3-your-project-in-monitoreo)).

## 2. Choose the variable

A variable with a single sensor (`SPEI12`, of SPEIbase) does not need `sensor`, nor does one with its collection
(`variable='CF', collection='MODIS/061/MYD09GA'`, of Modis); the title of the result names it.

```python
mo.list_variables(sensor='Sentinel-2', text='NDVI')
```

```python
[{'ref': 27, 'variable': 'NDVI', 'sensor': 'Sentinel-2', 'collection': 'COPERNICUS/S2_SR_HARMONIZED',
  'name': 'Normalized Difference Vegetation Index', 'theme': 'Vegetation', 'group': 'Carbon (Primary Production)',
  'resolution_m': 10, 'dates': '28/03/2017-now', 'unit': '[unitless]', 'rgb': True}]
```

`mo.list_variables()` gives the 82 entries of the catalog (each variable with each sensor, with the NBR), and
`mo.list_variables(theme='ecosystems')` those of a theme. `mo.describe_variable('NDSI', 'Sentinel-2')` gives its
formula (`N(B3, B11)`), scale, the per-pixel filters applied to it and which filters would remove its signal
(`'measures': ['snow']`: with the NDSI the snow must be kept, `quality={'snow': False}`). In both, `rgb` tells
whether the images of the variable have a [true colour](#true-colour-of-the-images), as `mo.has_rgb('NDVI', 'Modis')`
(`False`). The categorical layers (the ecoregions and the biomes, `ECOREGION` and `BIOME` of `RESOLVE`) have
`categorical` and `n_classes`; `describe_variable` gives their classes (up to 50; if there are more, `classes_note`
says to list them with `list_classes`):

```python
mo.list_classes('BIOME', lang='es')[11]
# {'code': 12, 'name': 'Bosques, bosques abiertos y matorrales mediterráneos', 'colour': 'fe0000'}
mo.list_classes('ECOREGION', 'RESOLVE', text='Iberian')     # by words of their name, with their biome (5)
# [{'code': 792, 'name': 'Iberian conifer forests', 'colour': 'cd8966', 'group': 12,
#   'group_name': 'Mediterranean Forests, Woodlands & Scrub'}, ...]
```

`list_classes` does not use Earth Engine: it reads the table of classes of the package (see
[Concepts](Concepts#ecoregion-and-biome-ecoregions-and-biomes)).

## 3. Choose the region

```python
mo.find_protected_areas('Sierra Nevada')
```

```python
[{'SITE_ID': 555722086, 'NAME': 'Sierra Nevada', 'DESIG': 'Special Areas of Conservation (Habitats Directive)', ...},
 ...
 {'SITE_ID': 389011, 'NAME': 'Sierra Nevada', 'DESIG': 'Parque Nacional', 'IUCN_CAT': 'II', 'ISO3': 'ESP',
  'COUNTRY': 'Spain', 'REP_AREA': 858.83, 'STATUS_YR': 1999, ...},
 {'SITE_ID': 349467, 'NAME': 'Sierra Nevada', 'DESIG': 'Parque Natural', ...}, ...]
```

The region of the national park is `{'wdpa_id': 389011}`. Other ways to give the region (ecoregions, biomes,
rectangles, points, GeoJSON, files): [Concepts](Concepts#regions).

```python
sn = {'wdpa_id': 389011}
zones = {'file': 'zonas.gpkg', 'name_field': 'nombre'}          # one series per polygon
point = {'point': [-3.42, 37.13], 'buffer': 1500}               # circle of 1.5 km radius
biome = {'biome_at': [-3.3, 37.1]}                              # the RESOLVE biome of a point (or {'biome_id': 12})
mediterranean_es = {'biome_id': 12, 'within': {'country': 'ESP'}}   # only its part within another region
```

A whole biome spans continents: give it within another region (`within`, which works with any region) or compute with
MODIS or the climate and an annual step. For the pixels of a biome in a country, better the country with a condition
of `where` on the classes of `BIOME` (below) or the zones of `BIOME`
([Concepts](Concepts#biomes), [within](Concepts#a-region-within-another-within)).

The [oceans and seas](Concepts#oceans-and-seas) are the 101 sea areas of the International Hydrographic Organization
(IHO, *Limits of Oceans and Seas*), of Marine Regions, the same in every tool. `find_seas` finds them by their English
name, in any case and with or without accents, without Earth Engine:

```python
mo.find_seas('alboran')
```

```python
[{'MRGID': 3324, 'NAME': 'Alboran Sea', 'AREA_KM2': 54482, 'BOUNDS': [-5.354, 35.071, -1.188, 36.842]}]
```

```python
alboran = {'sea': 3324}                                # or {'sea': 'Alboran Sea'}: its MRGID or its name
sea = {'sea_at': [-2.5, 36]}                           # the sea at a point
two = {'sea': [3324, 3322]}                           # a list: one series per sea
chl = mo.time_series(alboran, 'Chl-a', 'Modis', '2020-01-01', '2020-12-31', step='monthly')
```

The oceans are what is left of them out of their seas: the North Atlantic Ocean has neither the North Sea nor the
Mediterranean, and the whole Mediterranean is several sea areas, a list (Alboran Sea 3324, Balearic (Iberian Sea)
3322, Ligurian Sea 3363, Tyrrhenian Sea 3386, Adriatic Sea 3314, Ionian Sea 3351, Aegean Sea 3315, Mediterranean Sea -
Western Basin 4279 and Mediterranean Sea - Eastern Basin 4280). Over the open sea only the chlorophyll-a of MODIS
(`Chl-a`, `Modis`: the L3SMI of Aqua and Terra, 4.6 km) has data; the other variables are of the land (Sentinel-2 and
Landsat only see the coastal waters), and their results over a sea carry a warning (`warnings`). The results over a sea
cite Marine Regions (Flanders Marine Institute 2024, CC BY 4.0, https://doi.org/10.14284/699).

A region of more than 100,000 km² (a country, a biome, most seas) is a [large area](Concepts#large-areas): its
series, trends, comparisons, statistics, areas by class and maps to download are computed by default on pixels of 1 to
10 km, never finer than those of the data; a `scale` or `resolution` given is used as given.

### Only part of the region

`where` keeps only the pixels whose variables pass some conditions, in every function with a region
([Concepts](Concepts#filtering-the-study-area)):

```python
above = [{'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 1500}]
mo.time_series(sn, 'NDVI', 'Modis', '2015-01-01', '2024-12-31', step='annual', where=above)
wet = [{'variable': 'TWI', 'sensor': 'MERIT Hydro', 'min': 10}]                   # the wet valley bottoms
```

A condition on a categorical layer (`ECOREGION` or `BIOME` of `RESOLVE`) keeps the pixels of some classes (`classes`)
or leaves them out (`exclude`), by their codes (`list_classes`), instead of `min` and `max`. A pixel is kept when the
classes kept cover half of it or more:

```python
mediterranean = [{'variable': 'BIOME', 'sensor': 'RESOLVE', 'classes': [12]}]
mo.map_layer({'country': 'ESP'}, 'NDVI', 'Modis', '2023-06-01', '2023-08-31', where=mediterranean)
```

A condition can also leave out some land covers, or keep only some, after a land cover map of a year (`mo.landcover_maps()` lists the
maps, their years and the classes of each map in each land cover; [Concepts](Concepts#land-cover-mask)):

```python
no_water = [{'landcover': 'CORINE', 'year': 2018, 'exclude': ['water', 'built']}]
mo.time_series(sn, 'NDVI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='annual', where=no_water)
only_trees = [{'landcover': 'CORINE', 'year': 2018, 'classes': ['trees']}]  # the pixels with half or more of it
only_conifers = [{'landcover': 'CORINE', 'year': 2018, 'classes': [312]}]  # a class of the map, by its code
```

## 4. Time series

The monthly mean of the Sentinel-2 NDVI in the park, from 2022 to 2023, with CSV and chart:

```python
ts = mo.time_series(sn, 'NDVI', 'Sentinel-2', '2022-01-01', '2023-12-31', step='monthly',
                    metric='mean', stat='mean', csv='ndvi_sierra_nevada.csv', chart='ndvi_sierra_nevada.png')
ts['rows'][:2]
```

```python
[{'region': 'Sierra Nevada', 'date': '2022-01-01', 'value': 0.3537, 'n_pixels': 346520, 'n_images': 30},
 {'region': 'Sierra Nevada', 'date': '2022-02-01', 'value': 0.4036, 'n_pixels': 298880, 'n_images': 29}]
```

`ts` also has `title`, `unit`, `scale` (the pixel used: 50 m, because the park is large; see
[Concepts](Concepts#from-the-pile-of-images-to-a-number-metric-and-statistic)), `csv` and `chart`:

![Monthly series of the Sentinel-2 NDVI in the Sierra Nevada National Park, 2022-2023](images/ndvi_sierra_nevada.png)

`ts` also says which data its values come from, `data_source` (the line *Data: ...* under the chart), and, if the period
begins before the first image of the data or ends after the last one of data that ended, `warnings`, which also come as
Python warnings (`monitoreo.coverage.DataDatesWarning`); those of a condition of `where` begin with «where, the
condition on ...», and a period that ends before the first image, falls between Landsat 5 and Landsat 8 or begins after
today is an error, before Earth Engine (see [Concepts](Concepts#the-dates-of-the-data)):

```python
ts = mo.time_series(sn, 'NDVI', 'Sentinel-2', '2016-01-01', '2026-12-31', step='annual')
# DataDatesWarning: The images of COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR)) start on
# 2017-03-28: the period asked for begins on 2016-01-01, so its first 15 months have no data.
ts['data_source']   # 'COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))'
ts['warnings']      # the same text, in a list
mo.describe_variable('NDVI', 'Sentinel-2')['data_dates']   # {'start': '2017-03-28', 'end': None}: it goes on
```

A variable of Landsat that is not harmonized (the NDSI, for example, or any with `quality={'harmonize': False}`) whose
values come from Landsat 5 or 7 and from Landsat 8 or 9 has a warning too, `monitoreo.coverage.LandsatSensorsWarning`
(a `DataDatesWarning`): part of a change may come from the change of sensor (see
[Concepts](Concepts#per-pixel-filters), Landsat 5 and 7 harmonized).

With pandas:

```python
import pandas as pd
df = pd.DataFrame(ts['rows'])
df['date'] = pd.to_datetime(df['date'])
df.pivot(index='date', columns='region', values='value')      # one column per region
```

Variants:

```python
mo.time_series(sn, 'LST', 'Modis', '2010-01-01', '2023-12-31', step='annual', metric='max')   # annual maximum
mo.time_series(sn, 'NDVI', 'Landsat', '1985-01-01', '2023-12-31', step='annual',
               season=['06-01', '09-30'])                                           # only the summers
mo.time_series(sn, 'NDSI', 'Modis', '2022-10-01', '2023-06-30', step='16-day',
               quality={'snow': False})                                             # the snow is not removed
mo.time_series(sn, 'SCF', 'Landsat', '1990-10-01', '2023-05-31', step='annual',
               season=['10-01', '05-31'])                      # snow cover frequency of each season (with the mean)
mo.time_series(sn, 'SCD', 'Modis', '2000-10-01', '2023-05-31', step='annual', metric='days',
               season=['10-01', '05-31'])                      # snow cover days of each season (with the metric days)
mo.time_series(sn, 'SMOD', 'Sentinel-2', '2017-01-01', '2023-12-31', step='annual',
               metric='melt')                                  # snow melt-out day of each year (with the metric melt)
mo.time_series(point, 'NDVI', 'Sentinel-2', '2023-01-01', '2023-12-31', step='daily')  # every image
mo.time_series({'wdpa_id': 555523129}, 'WAVI', 'Sentinel-2', '2017-07-01', '2026-09-30', step='annual',
               season=('07-01', '09-30'), tide='m2')  # a salt marsh, without the cycle of the tide (see Concepts, Tides)
```

### By the days of the year

A line per year over the days of the year, to compare the years (see
[Concepts](Concepts#a-line-per-year-over-the-days-of-the-year)):

```python
mo.time_series({'wdpa_id': 389011}, 'NDSI', 'Modis', '2019-01-01', '2024-12-31', step='16-day', doy=True,
               chart='snow.png')
```

Or the **seasonal profile**, a line per variable: with `interannual`, the metric between the years of each step of the
year (`mean`, `median`, `min`, `max`, `std`, `cv` or `pN`), and with `other_variable` (and `other_sensor`, by default that of `other_collection` or the only one it has, else
`sensor`), a second variable of the catalog on the right axis (see
[Concepts](Concepts#seasonal-profile-of-one-or-two-variables)). The median of the years of the monthly NDSI and NDVI of
Sentinel-2 from 2018 to 2024, each axis from the minimum to the maximum of its variable (the default):

```python
pr = mo.time_series(sn, 'NDSI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='monthly', doy=True,
                    interannual='median', other_variable='NDVI',
                    quality={'snow': 'auto'},          # the snow kept in the NDSI, which measures it, not in the NDVI
                    csv='ndsi_ndvi.csv', chart='ndsi_ndvi.png')
pr['variables']                 # ['NDSI Sentinel-2', 'NDVI Sentinel-2']: the left axis and the right one
pr['ylim'], pr['other_ylim']    # (None, None): each axis from the values of its variable
pd.DataFrame(pr['profile']).pivot(index=['doy', 'label'], columns='variable', values='value')  # a column each
```

`pr['profile']` is what the chart and the CSV show: a row per region, variable and step of the year, with `region`,
`variable`, `part` (the month `1`-`12`, the 16-day period `0`, `1`..., or the day `MM-DD`), `doy` (where it is drawn),
`label` (`Jan`...), `value` and `n_years` (the years with a value). `pr` also has `units` and `scales` (of each
variable, by its name), `ylabel` and `other_ylabel`, `ylim` and `other_ylim` (the axes given; `None`: from the data),
`interannual`, and `rows`, the values of each year of both variables, each with its `variable`. The axes are set with
`ylim=(0, 0.8)` and `other_ylim=(-0.2, 1)`; with a single variable (`interannual` without `other_variable`), there is
one axis.

### How many images a period has

`image_count` gives, for each year (or month, 16 days or day), the images and the valid observations of a variable over the
region after the pixel filters, to choose a period before analysing it ([Concepts](Concepts#per-pixel-filters)):

```python
c = mo.image_count(sn, 'NDVI', 'Landsat', '1985-01-01', '2000-12-31', season=['06-01', '09-30'], csv='images.csv')
c['summary']   # per polygon: steps, images, steps without data, minimum and median observations, minimum coverage
```

## 5. Map

The median of the summer 2023 NDVI, as Earth Engine tiles and a PNG preview:

```python
layer = mo.map_layer(sn, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', metric='median',
                     thumbnail='ndvi_summer_2023.png')
layer['url']       # 'https://earthengine.googleapis.com/v1/projects/.../maps/.../tiles/{z}/{x}/{y}'
layer['min'], layer['max'], layer['bounds']   # ramp (percentiles 1 and 99) and extent [west, south, east, north]
layer['stretch']['text']   # how the ramp was stretched: 'stretched between the percentiles 1 and 99 of ...'
```

![Median of the Sentinel-2 NDVI of summer 2023 in the Sierra Nevada National Park](images/ndvi_verano_2023.png)

The colour ramp is the one of MonitorEO for the NDVI: from brown (bare soil or rock, NDVI close to 0) to
dark green (dense vegetation), with blue only below 0 (water or snow, almost always).

The elevation, the slope, the topographic wetness index and the variables of WorldClim are fixed layers, without
dates: they go without period or metric, e.g. `mo.map_layer(sn, 'SLOPE', 'Copernicus')` or
`mo.map_layer(sn, 'TWI', 'MERIT Hydro')` (see [Concepts](Concepts#elevation-and-slope-elevation-and-slope) and
[TWI](Concepts#twi-topographic-wetness-index)).

The ecoregions and the biomes (`ECOREGION` and `BIOME`, sensor `RESOLVE`) are categorical fixed layers: their values
are class codes. Their map has the colour of each class and, instead of the ramp (`min`, `max` and `palette` are
`None`), the legend of the classes in the region ([Concepts](Concepts#ecoregion-and-biome-ecoregions-and-biomes)):

```python
b = mo.map_layer({'country': 'ESP'}, 'BIOME', 'RESOLVE')
b['classes']   # [..., {'value': 12, 'label': '12 Mediterranean Forests, Woodlands & Scrub', 'color': '#fe0000'}, ...]
```

The URL is valid for a few hours in any XYZ tile viewer. With folium:

```python
import folium
m = folium.Map(location=[37.07, -3.1], zoom_start=10)
folium.TileLayer(layer['url'], attr='Google Earth Engine', name=layer['name']).add_to(m)
m
```

To work with the Earth Engine image (geemap, more computations with `ee`), `composite_image` returns it with the
region:

```python
image, regions = mo.composite_image(sn, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', metric='median')
# image is an ee.Image with the band 'value'
```

Aggregations across years (see [Concepts](Concepts#maps-aggregation-over-time)):

```python
mo.map_layer(sn, 'LST', 'Modis', '2014-01-01', '2023-12-31', metric='max', temporal='annual', interannual='median')
```

### The colours of the map

The colour ramp is stretched between the percentiles 1 and 99 of the values of the map over the region, and `stretch`
says how (see [Concepts](Concepts#map-colours)). `percentiles` gives others (two numbers, 0 ≤ low < high ≤ 100: if not,
a `ValueError` before computing anything) and `vmin` and `vmax`, the values of the first and of the last colour (with
only one of them, the other end comes from its percentile). `map_layer`, `map_figure`, `thumbnail`, `trend_map`,
`compare_map`, `download_image`, `download_trend`, `download_comparison`, `timelapse`, `rgb_map` and `download_rgb` (2
and 98 by default) and the functions of `monitoreo.notebook` take them:

```python
layer = mo.map_layer(sn, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', percentiles=[2, 98])
layer['stretch']   # {'method': 'percentiles', 'percentiles': [2, 98], 'text': 'stretched between the percentiles 2
                   #  and 98 of the values of the map over the region'}
# the snow cover frequency on its whole scale, 0 to 100 %
mo.map_layer(sn, 'SCF', 'Modis', '2021-10-01', '2022-05-31', metric='mean', vmin=0, vmax=100)
```

The slope and the z of `trend_map` and the difference of `compare_map` and `download_comparison` are symmetric around 0,
up to the largest of their two percentiles in absolute value (with only one end given, the other is its symmetric); the
tau (−1 to 1), the p-value (0 to 0.1) and the layers of classes have fixed colours.

### True colour of the images

`rgb_map` takes the same arguments as `map_layer` and gives the true colour of the same images and pixels: their red,
green and blue surface reflectance, with the same metric, the three bands stretched together between the lowest
percentile 2 and the highest percentile 98 of the bands over the region (or `vmin` and `vmax`). It helps to read the
map of an index: burned areas, bare soil, snow, water or clouds left by the filters (see
[Concepts](Concepts#true-colour-rgb-of-the-images)).

```python
rgb = mo.rgb_map(sn, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', metric='median',
                 thumbnail='rgb_summer_2023.png')
rgb['bands'], rgb['min'], rgb['max']   # ['red', 'green', 'blue'] and the reflectance range of the three bands
```

With folium, add its `TileLayer` before that of the NDVI to have the true colour under it. As GeoTIFF, `download_rgb`
takes the arguments of `download_image` and writes three float32 bands, `red`, `green` and `blue` (NoData −9999), on
the same grid as the GeoTIFF of the variable:

```python
r = mo.download_rgb(point, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', path='ndvi_summer_rgb.tif')
r['bands'], r['min'], r['max']         # its 'min' and 'max': the range to show the three bands together
```

Only the variables of Sentinel-2 and Landsat and the cloud frequency of MODIS have it (`mo.has_rgb(variable, sensor)`),
with the metrics `median`, `mean`, `min`, `max` or `pN` (with `max` and `min`, the colours of the image where the
variable is highest or lowest on each pixel); the others are refused with a `ValueError` before computing anything.

### Animation (timelapse)

A frame per year (or month, 16 days or day with images) with its date, the same colours in every frame (from the
lowest of the percentiles 1 to the highest of the percentiles 99 of the frames, or from `vmin` to `vmax`), to compare the frames, and the
pixels without data in light grey (see [Concepts](Concepts#animations-timelapses)). With `same_colours=False`, each
frame with its own colours (between the percentiles 1 and 99 of its own values, with its range written on it):

```python
a = mo.timelapse({'wdpa_id': 389011}, 'NDVI', 'Modis', '2001-01-01', '2024-12-31', step='annual', path='ndvi.gif')
a['frames'][:2]   # [{'date': '2001-01-01', 'end': '2002-01-01', 'label': '2001', 'images': 23, 'min': ..., 'max': ...}, ...]
a['min'], a['max'], a['stretch'], a['readme']   # the lowest and the highest of the ranges of the frames, and how
# each frame with its own colours
mo.timelapse({'wdpa_id': 389011}, 'NDVI', 'Modis', '2001-01-01', '2024-12-31', path='ndvi_own_colours.gif',
             same_colours=False)
# an MP4 video (with ffmpeg), two frames per second, a frame per month of the summers
mo.timelapse({'wdpa_id': 389011}, 'NDSI', 'Sentinel-2', '2019-01-01', '2024-12-31', step='monthly',
             season=['06-01', '09-30'], fps=2, path='ndsi.mp4')
```

### Figure for a report or a paper

```python
mo.map_figure({'wdpa_id': 389011}, 'NDVI', 'Modis', '2023-06-01', '2023-08-31', path='ndvi.pdf')  # or .png, .svg
```

The map with its grid, scale bar, north arrow, colour ramp and credits (see [Concepts](Concepts#figures-of-the-maps)).
A categorical layer (`ECOREGION`, `BIOME`) has the legend of its classes in the region instead of the colour ramp (at
most 11, then how many more), and the answer has `classes` instead of `min`, `max` and `palette`.

## 6. Statistics of a map by polygon

```python
mo.region_stats(sn, 'LST', 'Modis', '2023-06-01', '2023-08-31', metric='mean')
```

```python
{'rows': [{'region': 'Sierra Nevada', 'mean': 32.26, 'std': 2.09, 'cv': 6.49, 'min': 26.91, 'p5': 29.32,
           'p50': 32.23, 'p95': 34.99, 'max': 41.31, 'n_pixels': 1223, 'coverage': 1.0}],
 'stats': ['mean', 'std', 'cv', 'min', 'p5', 'p50', 'p95', 'max'],
 'scale': 1000.0, 'unit': '[ºC]', 'title': 'LST Modis | 2023-06-01 / 2023-08-31 (mean)'}
```

`stats` chooses the statistics: any of `mean`, `median`, `min`, `max`, `std` (standard deviation), `cv` (coefficient
of variation, 100 × standard deviation / mean, in %) and percentiles `pN`, for any variable, also the fixed layers
(`mo.region_stats(sn, 'TWI', 'MERIT Hydro')`); by default, `mean`, `std`, `cv`, `min`, `p5`, `p50`, `p95` and `max`.
A categorical layer (`ECOREGION`, `BIOME`) only takes `mode` (the majority class, the default) and `count`:
`mo.region_stats(sn, 'BIOME', 'RESOLVE')` gives in each row `mode` (the code of the class) and `mode_label` (its code
and name); the area of each class is `area_by_class`. With `temporal` and `interannual`, the map is that
of a value between years, e.g. how much the annual precipitation changes from year to year (see
[Concepts](Concepts#standard-deviation-and-coefficient-of-variation)):

```python
mo.region_stats(sn, 'PRECIP', 'TerraClimate', '2001-01-01', '2020-12-31', metric='sum', temporal='annual',
                interannual='cv', stats=['mean', 'median', 'p90'])   # in %
```

### Area by class

The hectares and % of each class (see [Concepts](Concepts#area-by-class)): of a land cover map of a year, of the map of a
variable cut at some values, of its trend on each pixel, or of the classes of a categorical layer:

```python
a = mo.area_by_class({'wdpa_id': 389011}, landcover='CORINE', year=2018, csv='corine.csv', chart='corine.png')
next(r for r in a['rows'] if r['class'] == 311)  # its row (rows: every class of the map, by code, also with 0 ha):
# {'region': ..., 'map': 'CORINE Land Cover', 'year': 2018, 'class': 311, 'label': '311 Broad-leaved forest', 'landcover': 'trees', 'ha': ..., 'percent': ...}
a['by_landcover']   # the hectares of each broad land cover in each feature
# its changes from 2006 to 2018: each pair of classes, the changed area and a Sankey diagram
c = mo.area_by_class({'wdpa_id': 389011}, landcover='CORINE', year=2006, other_year=2018, chart='sankey.png')
c['changed_ha'], c['unchanged_ha'], c['by_landcover'][:3]
c['by_pair']  # of CORINE: the hectares that differ between each two consecutive maps (2006-2012, 2012-2018)
mo.area_by_class({'wdpa_id': 389011}, 'ELEVATION', 'Copernicus', breaks=[1500, 2000, 2500, 3000])
t = mo.area_by_class({'wdpa_id': 389011}, 'NDVI', 'Modis', '2001-01-01', '2024-12-31', trend=True)
t['by_chance']['text']  # the hectares that chance alone would give (fdr=0.1: those expected to be false)
# the ecoregions of the park (without breaks or trend): mode 'classes', each with its biome (group, group_label)
e = mo.area_by_class({'wdpa_id': 389011}, 'ECOREGION', 'RESOLVE', csv='ecoregions.csv', chart='ecoregions.png')
e['by_group']       # the hectares of each biome in each feature
# through time (breaks and step): the water of a reservoir each September, a row per step and class, and its key figures
w = mo.area_by_class({'bbox': [-4.23, 36.84, -4.14, 36.93]}, 'NDWI', 'Sentinel-2', '2018-01-01', '2026-12-31',
                     season=['09-01', '09-30'], breaks=[0], step='annual', csv='water.csv', chart='water.png')
w['summary'][1]['lowest']   # {'date': '2023-09-01', 'name': '2023', 'ha': 127.6, ...}
```

Without `step`, the classes with `breaks` are those of the whole period. See [Concepts](Concepts#area-by-class-through-time) for
the columns `no_data_ha`, `low_coverage` and `partial`, and for an example with its checks.

With `trend`, `by_chance` has the hectares tested (`tested_ha`) and those that would be significant without any trend (`expected_ha`, half in
each direction; `by_chance_ha` in the rows). With `fdr` instead of `alpha`, the trends significant at that false discovery rate, its
threshold in `fdr` and the hectares expected to be false in `by_chance['false_ha']`. See [Concepts](Concepts#hectares-expected-by-chance-in-the-trend).

The classes of a categorical layer are its own, those with area in the region, with their colours; `breaks` and
`trend` do not go with it.

### Gradients: elevation bands and profiles

```python
# the NDVI of each elevation band of 500 m (see Concepts, Gradients)
z = mo.region_stats({'wdpa_id': 389011}, 'NDVI', 'Modis', '2023-06-01', '2023-08-31', stats=['p25', 'p50', 'p75'],
                    zones={'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [1500, 2000, 2500, 3000]},
                    csv='bands.csv', chart='bands.png')
# or the bands of the topographic wetness index: {'variable': 'TWI', 'sensor': 'MERIT Hydro', 'breaks': [8, 12]}
# the NDVI of each biome of Spain: the classes of a categorical layer are the zones, without breaks
b = mo.region_stats({'country': 'ESP'}, 'NDVI', 'Modis', '2023-06-01', '2023-08-31', stats=['p25', 'p50', 'p75'],
                    zones={'variable': 'BIOME', 'sensor': 'RESOLVE'}, csv='biomes.csv')
# the LST of a city and of the cropland around it: the broad land covers of a land cover map
c = mo.region_stats({'bbox': [-3.75, 37.05, -3.5, 37.3]}, 'LST', 'Modis', '2021-06-01', '2021-08-31',
                    zones={'landcover': 'CORINE', 'year': 2018, 'classes': ['built', 'cropland']})
# the LST along a line up the Sierra Nevada, with the elevation
p = mo.transect([[-3.60, 37.15], [-3.45, 37.10], [-3.39, 37.06]], 'LST', 'Modis', '2023-07-01', '2023-08-31',
                chart='profile.png')
p['rows'][0]   # {'distance_m': 500.0, 'lon': ..., 'lat': ..., 'value': 43.5, 'elevation': 684.0}
```

With the zones of a categorical layer, each class with pixels in each feature is a row (`zone`, its code, and
`zone_label`, its code and name; `zone_from` and `zone_to` empty) and, with `chart`, the chart of each class; `'classes': [12, 13]` keeps only
those. A categorical layer has no profile along a line (`transect` gives a `ValueError`).

## 7. Download a map as GeoTIFF

The 95th percentile of the 2023 NDVI in a circle of 1.5 km, at 10 m:

```python
r = mo.download_image(point, 'NDVI', 'Sentinel-2', '2023-01-01', '2023-12-31', metric='p95', path='ndvi_p95.tif')
```

```python
{'file': 'ndvi_p95.tif', 'grid': {'crs': 'EPSG:32630', 'resolution': 10.0, 'width': 300, 'height': 301, ...},
 'resolution': 10.0, 'native_resolution': 10.0, 'images': 74, 'unit': '[unitless]', 'min': 0.31, 'max': 1.0, ...}
```

The GeoTIFF is float32 with NoData −9999, in the UTM zone of the centre of the region (`crs='auto'`; in a region wider
than 40° of longitude, such as a whole biome, EPSG:6933, equal area: see
[Concepts](Concepts#projection-of-the-computations)) or another system (`crs='EPSG:25830'`), with the
pixel of the data (in a [large area](Concepts#large-areas), of more than 100,000 km², of 1 to 10 km, never finer than
that of the data) or the one requested (`resolution=20`). `min` and `max` are the colours of its preview, its README and
its QGIS style: its percentiles 1 and 99, or others with `percentiles`, or `vmin` and `vmax`. Earth Engine computes it
in tiles, in parallel: for regions
of a few million pixels. With `max_pixels=4_000_000`, a larger region is downloaded with pixels 2, 3... times larger;
at full resolution, it is better to [export it to Google Drive](#11-export-to-google-drive). The true colour of the same
images, on the same grid: `download_rgb` ([True colour of the images](#true-colour-of-the-images)).

The GeoTIFF of a fixed layer goes without period or metric: `mo.download_image(sn, 'TWI', 'MERIT Hydro', path='twi.tif')`.
That of a categorical layer holds the codes of the classes (on pixels more than twice as big as its nominal pixel,
1 km, the majority class); the answer has `classes`, the legend of the classes in the file, instead of `min`, `max`
and `palette`, and its README and its metadata (`classes`) give the name of each code:

```python
e = mo.download_image(sn, 'ECOREGION', 'RESOLVE', path='ecoregions.tif')
e['classes']   # the classes in the file: [{'value' (its code), 'label' (code and name), 'color'}, ...]
```

## 8. Seasonal trends

Has the NDVI of each month changed between 2005 and 2024? With MODIS (20 years):

```python
t = mo.trend_table(sn, 'NDVI', 'Modis', '2005-01-01', '2024-12-31', step='monthly',
                   csv='trends_ndvi.csv', chart='trends_ndvi.png')
[(r['label'], round(r['slope'], 4), round(r['p_value'], 3), r['significant']) for r in t['rows']]
```

```python
[('January', -0.0003, 0.697, False), ('February', 0.0007, 0.65, False), ('March', 0.0015, 0.119, False),
 ('April', 0.0004, 0.795, False), ('May', 0.0009, 0.516, False), ('June', 0.0012, 0.243, False),
 ('July', 0.0013, 0.27, False), ('August', 0.0019, 0.005, True), ('September', 0.002, 0.023, True),
 ('October', 0.001, 0.399, False), ('November', 0.0011, 0.436, False), ('December', 0.0005, 0.516, False)]
```

The mean NDVI of the park rises in every month except January, but the rise is only significant (p < 0.05) in the late
summer: about +0.002 units per year in August and September. Each row also has `n` (years with data), `tau`, `z` and
`intercept`; `t['yearly']` has the annual values of each month. The chart shows those values and the Sen line of each
month:

![Monthly trends of the MODIS NDVI from 2005 to 2024 in the Sierra Nevada National Park](images/tendencias_ndvi.png)

**Autocorrelated years.** If the value of a year depends on those of the years before (a slow recovery, dry years in a
row), the Mann-Kendall test finds significant trends too often. So each row also has
`p_ar1`, the corrected p-value (MK-AR1), and `phi` (how much a year depends on the one before, from 0 to 0.99), with a warning if a
trend stops being significant. `test='mk-ar1'` makes that correction the test of `trend_table`, `trend_map`, `download_trend`
and `area_by_class(trend=True)`. `test='hamed-rao'` and `test='tfpw'` (columns `n_ratio` or `r1`) are still there, but with few
years they give more false trends. See
[Concepts](Concepts#autocorrelated-yearly-values-mk-ar1-hamed-rao-and-tfpw).

```python
t = mo.trend_table(sn, 'NDVI', 'Modis', '2005-01-01', '2024-12-31', step='monthly')
pd.DataFrame(t['rows'])[['label', 'p_value', 'p_ar1', 'phi']]
```

**Does it depend on the metric?** With the annual step and the mean or the median of each year, each row also has the trend with the other one
(`other_metric`, `slope_other`, `p_other`), with a warning if the sign or the significance changes. `check_metric=False` does not compute it;
`check_metric=True` also computes it for the climate and the data given by their ID. See [Concepts](Concepts#does-the-trend-depend-on-the-metric-of-each-year).

**Did it stop?** With 20 years with data or more, each row also tests whether the slope changes within the period: `p_change`, and, if it does,
`change_year` (about when), `slope_until` and `p_until`, and `slope_since` and `p_since`, the trend since then, with a warning that says it in
words. See [Concepts](Concepts#does-the-trend-change-within-the-period).

```python
t = mo.trend_table({'admin3': '04902'}, 'ALBEDO', 'Landsat', '1985-01-01', '2026-12-31', season=('06-01', '08-31'))
pd.DataFrame(t['rows'])[['region', 'slope', 'p_change', 'change_year', 'slope_until', 'slope_since', 'p_since']]
```

**Does it depend on the elevation?** With `zones` (as in `region_stats`), a trend per elevation band or land cover and, for each pair, the trend of
their yearly difference. Do not compare which zones are significant: see [Concepts](Concepts#trends-by-zones-does-the-trend-depend-on-the-elevation).

```python
z = mo.trend_table({'wdpa_id': 196014}, 'SMOD', 'Modis', '2000-10-01', '2026-06-30', metric='melt', season=['10-01', '06-30'],
                   zones={'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [2000, 2400]}, csv='melt.csv')
z['rows']               # the trend of each band
z['zone_differences']   # whether each pair differs (p_adjusted, significant)
print(z['zones_note'])  # what they let say
```

**In each pixel.** The map of Sen's slope of the annual NDVI, only where the trend is significant:

```python
mo.trend_map(sn, 'NDVI', 'Modis', '2005-01-01', '2024-12-31', step='annual', output='slope', alpha=0.05,
             thumbnail='trend_ndvi_annual.png')
```

![Sen's slope of the annual MODIS NDVI from 2005 to 2024, only the pixels with p < 0.05: green, increase; red, decrease](images/tendencia_ndvi_anual.png)

With `fdr=0.1` instead of `alpha`, only the pixels significant at a false discovery rate of 0.1 over the pixels of the
region (Benjamini-Hochberg; the result has `fdr`: its threshold `p_star`, `m` and `significant`): see
[Concepts](Concepts#false-discovery-rate-of-the-trend-maps).

The pixels with data in few years are left out: `min_years`, 8 by default in a long period (the result has `few_years`: how
many; see [Concepts](Concepts#seasonal-trends-mann-kendall-and-sen)).

Green: increase; red: decrease; white, the pixels without a significant trend. With values, as GeoTIFF:

```python
d = mo.download_trend(sn, 'NDVI', 'Modis', '2005-01-01', '2024-12-31', step='annual', path='trend_ndvi_annual.tif')
d['bands']    # ['slope', 'tau', 'z', 'p_value', 'intercept', 'n']
d['unit']     # '[unitless] / year'
```

For one month or one 16-day block: `step='monthly', part=8` (August) or `step='16-day', part=14` (days 209-224).
`output` chooses the band of the tile map: `'slope'`, `'tau'`, `'z'`, `'p_value'`, `'intercept'` or `'n'`. The
colours of the slope and the z are symmetric around 0, up to the largest of their percentiles 1 and 99 in absolute
value (`percentiles` and `vmin` and `vmax` change them); the tau goes from −1 to 1 and the p-value from 0 to 0.1.

## 9. Compare two periods

The NDVI of each month in 2020-2024 against 2005-2009:

```python
c = mo.compare_series(sn, 'NDVI', 'Modis', '2005-01-01', '2009-12-31',     # reference period
                      '2020-01-01', '2024-12-31',                          # the other period
                      step='monthly', csv='comparison_ndvi.csv', chart='comparison_ndvi.png')
c['profile'][6:8]  # July and August
```

```python
[{'region': 'Sierra Nevada', 'part': 7, 'key': 'm07', 'label': 'July', 'reference': 0.3914, 'other': 0.4204,
  'difference': 0.029, 'std_reference': 0.0214, 'std_other': 0.0172, 'n_reference': 5, 'n_other': 5,
  'coverage_reference': 0.878, 'coverage_other': 0.8763},
 {'region': 'Sierra Nevada', 'part': 8, 'key': 'm08', 'label': 'August', 'reference': 0.3782, 'other': 0.41,
  'difference': 0.0318, 'std_reference': 0.0084, 'std_other': 0.0084, 'n_reference': 5, 'n_other': 5,
  'coverage_reference': 0.8723, 'coverage_other': 0.8777}]
```

![Mean monthly MODIS NDVI in 2005-2009 and in 2020-2024 in the Sierra Nevada National Park](images/comparacion_ndvi.png)

`c['rows']` has the values of each year of the two periods. The map of the difference (the median of 2020-2024 minus
that of 2005-2009):

```python
mo.compare_map(sn, 'NDVI', 'Modis', '2005-01-01', '2009-12-31', '2020-01-01', '2024-12-31',
               metric='median', thumbnail='difference_ndvi.png')
mo.download_comparison(sn, 'NDVI', 'Modis', '2005-01-01', '2009-12-31', '2020-01-01', '2024-12-31',
                       metric='median', path='difference_ndvi.tif')     # bands difference, reference, other
```

![Difference of the median MODIS NDVI between 2020-2024 and 2005-2009: green, increase; red, decrease](images/diferencia_ndvi.png)

The colours of the difference are symmetric around 0 (no change, the colour in the middle), up to the largest of its
percentiles 1 and 99 in absolute value; `percentiles=[2, 98]`, or `vmin` and `vmax`, change them.

### Burn severity

The August 2023 fire in the Teide National Park, with Sentinel-2 (see
[Concepts](Concepts#burn-severity-dnbr)):

```python
s = mo.burn_severity({'wdpa_id': 389013}, 'Sentinel-2', '2023-05-15', '2023-08-14',   # before
                     '2023-09-15', '2023-11-30', path='severity.tif', csv='severity.csv')   # after
s['burned_ha']                                  # {'El Teide': 803.3}: hectares with dNBR >= 0.1
[(r['label'], round(r['ha'])) for r in s['classes'] if r['class'] >= 1]
# [('Low severity', 423), ('Moderate-low severity', 308), ('Moderate-high severity', 73), ('High severity', 0)]
s['classes'][0]['no_data_percent']              # % of the region without data (and no_data_ha), the same in all its rows
r = mo.burn_severity({'wdpa_id': 389013}, 'Sentinel-2', '2023-05-15', '2023-08-14',
                     '2023-09-15', '2023-11-30', index='RBR', path='rbr.tif')   # the RBR, continuous
r['stats']                                      # [{'region', 'mean', 'median', 'p10', 'p90', 'min', 'max', 'ha'}]
d = mo.burn_severity({'wdpa_id': 389013}, 'Sentinel-2', '2023-05-15', '2023-08-14',
                     '2024-05-15', '2024-08-14', index='RdNBR', path='rdnbr.tif')   # one year after
d['classes']                                    # [{'region', 'class', 'label', 'rdnbr_min', 'rdnbr_max', 'ha'}]
d['burned_ha']                                  # hectares that changed: RdNBR >= 0.069
d['stats']                                      # mean, median, p10, p90, min and max of the RdNBR
m = mo.burn_severity({'wdpa_id': 389013}, 'Modis', '2023-05-15', '2023-08-14',   # MODIS Aqua, 500 m
                     '2024-05-15', '2024-08-14', index='RdNBR', collection='MODIS/061/MYD09GA')
```

The rows of `classes` and `stats` have `no_data_ha` and `no_data_percent`, the hectares of the region without data in one of the two
periods and their percentage: they are not in the classes nor in `burned_ha`, and from 5 % there is a `coverage.BurnNoDataWarning`
([Concepts](Concepts#burn-severity-dnbr)).

With `index='RBR'` it gives the RBR instead of the dNBR and its classes (see [Concepts](Concepts#rbr-relativized-burn-ratio)).
With `index='RdNBR'`, the relative dNBR of Miller and Thode (2007) and its severity classes (`class` 0 to 3:
*Unchanged*, *Low severity*, *Moderate severity* and *High severity*), the changed area (`burned_ha`, RdNBR ≥ 0.069),
the statistics of the RdNBR (`stats`) and a GeoTIFF with the bands `rdnbr`, `severity`, `dnbr`, `nbr_before` and
`nbr_after` (see [Concepts](Concepts#rdnbr-relative-dnbr-miller-and-thode-2007)). Its classes were calibrated with the
period after one year after the fire, in the same time of the year as the period before. Only the RdNBR is also
computed with MODIS (`sensor='Modis'`, 500 m, approximate classes): Terra (`MODIS/061/MOD09GA`) by default, or Aqua
with `collection='MODIS/061/MYD09GA'`.

With `perimeter`, also the **perimeter of the burned area** in a file of polygons (`.gpkg`, `.geojson` or `.shp`),
to use it as the region of another analysis (see [Concepts](Concepts#perimeter-of-the-burned-area)):

```python
s = mo.burn_severity({'wdpa_id': 389013}, 'Sentinel-2', '2023-05-15', '2023-08-14', '2023-09-15', '2023-11-30',
                     perimeter='perimeter.gpkg')  # dNBR >= 0.1, without patches nor islands of less than 1 ha
s['perimeter_ha']                                 # hectares of each polygon of the region
burned = {'file': 'perimeter.gpkg', 'name_field': 'region'}
ndvi = mo.time_series(burned, 'NDVI', 'Sentinel-2', '2023-09-01', '2025-08-31')  # the recovery, inside it
```

`burned_min` changes the value from which a pixel is burned (needed with `index='RBR'`, which has no classes) and
`min_ha`, the smallest patch and island (`min_ha=0`: every pixel).

### Recovery after a disturbance

`recovery_metrics` measures how much a variable changed with a fire, a frost or an avalanche and how it recovers (the
metrics of Marcos et al., 2023: S95 or impact and the times DIT, RRT and RET), over the affected area and, with a
control, over the difference affected − control; `recovery_map`, the same on each pixel; and `control_ring`, the
control ring around the affected area (see [Concepts](Concepts#recovery-after-a-disturbance)). The fire of Lanjarón of
22 September 2005, with its perimeter as the region (e.g. that of `burn_severity` with `perimeter`):

```python
burned = {'file': 'lanjaron_2005.gpkg'}
r = mo.recovery_metrics(burned, 'NDVI', 'Landsat', '1995-01-01', '2025-12-31', event='2005-09-22',
                        reference_years=10, ring=True, csv='recovery.csv', chart='recovery.png')
m = r['metrics']['affected']
m.get('S95'), m.get('impact_pct'), m.get('RRT_years')   # S95 (negative: a drop, in the unit of the variable), it in % of
                                             # the reference and the recovery time, in years
r['metrics']['difference']                   # those of the affected area minus its control ring (BACI)

ring = mo.control_ring(burned, path='lanjaron_control.gpkg')   # both areas, to see them on a map
ring['ha'], ring['where']                    # their hectares, and the conditions that match their pixels by elevation and aspect

mo.recovery_map(burned, 'NDVI', 'Landsat', '1999-01-01', '2025-12-31', event='2005-09-22',
                season=['07-01', '09-30'], path='recovery.tif')   # RRT_years and the others, a band each
```

Without `ring`, the control is another polygon of the region (`affected` and `control`, their names), and several
pairs go in `pairs`. `time_series(..., ring=True)` also gives the series of the ring and of the difference.

### The change of each pixel (LandTrendr)

`breaks_map` maps when each pixel changed and how much, with LandTrendr, from one value a year (see
[Concepts](Concepts#the-greatest-change-of-each-pixel-landtrendr)):

```python
r = mo.breaks_map({'file': 'wood.gpkg'}, 'LSWI', 'Landsat', '1985-01-01', '2025-12-31', season=['07-01', '08-31'],
                  min_magnitude=0.05, max_duration=3, path='changes.tif')   # only the abrupt losses, of 3 years at most
r['summary']['starts']      # [{'years': '2016', 'ha': ..., 'abrupt_ha': ..., 'gradual_ha': ...}, ...]; '2011-2013': a
                            # change in a gap of the images, which started in one of those years
```

`sort='fastest'` or `'newest'` takes another change of the pixels with several, and `change_years=(2012, 2020)` only
those that start in those years. A start with `from_first_ha` has changes that leave from the first year with data, whose
start was not seen: `r['summary']['from_first_share']` is their part of the area, and above 0.2 a `BreaksWarning` gives the
`change_years` that leave them out.

## 10. Read the GeoTIFF files

With GDAL (it comes in the conda environment) or rasterio:

```python
from osgeo import gdal
ds = gdal.Open('trend_ndvi_annual.tif')
names = [ds.GetRasterBand(i + 1).GetDescription() for i in range(ds.RasterCount)]   # slope, tau, ...
slope = ds.GetRasterBand(1).ReadAsArray()        # NoData: -9999
```

## 11. Export to Google Drive

For large maps at full resolution or very long series. Earth Engine computes them with no time limit and leaves them
in a folder of your Google Drive:

```python
task = mo.export_image(sn, 'NDVI', 'Sentinel-2', '2023-01-01', '2023-12-31', metric='median',
                       resolution=10, folder='MonitorEO')
mo.task_status(task['operation'])     # {'state': 'RUNNING', 'progress': 0.4, ...} until 'SUCCEEDED'

mo.time_series_to_drive(sn, 'NDVI', 'Sentinel-2', '2017-04-01', '2023-12-31', step='daily', folder='MonitorEO')
```

The tasks can also be seen at https://code.earthengine.google.com/tasks.

## 12. Several variables for a model: recipes

`download_variables` downloads several variables and metrics on **aligned grids** (same CRS, same edges, NoData
−9999) over a study area and, with a coarser pixel, over the ecoregions it touches. It is what
[eHabitat+](https://github.com/javimarlop/eHabpy) uses to prepare its input variables. The recipe is a YAML (or a
dictionary):

```yaml
crs: auto                                   # UTM of the centre of the area (EPSG:6933 if it spans over 40° of longitude), or e.g. EPSG:25830
study: {resolution: 10, buffer: 500}        # study area: rectangle + 500 m, direct download
ecoregion: {resolution: 100, drive: true}   # optional: the ecoregions it touches, via Google Drive
period: ['2021-01-01', '2023-12-31']
quality: {clouds: true, water: true, snow: true, aerosols: true, cloud_score: 0.6}
variables:
  - {index: NDVI, sensor: Sentinel-2, metric: [p95, p5]}                       # one file per metric
  - {index: LST, sensor: Modis, temporal: annual, metric: max, interannual: median}
  - {name: slope, image: COPERNICUS/DEM/GLO30_2024_1, band: DEM, terrain: slope}  # any Earth Engine image
  - {name: landcover, image: ESA/WorldCover/v200, band: Map, categorical: true}  # classes: the majority class
```

First, a trial run (`dry_run`) to see the size of the grids and the number of images:

```python
p = mo.download_variables('recipe.yaml', {'wdpa_id': 389011}, 'variables', dry_run=True)
p['grids']['study']       # {'crs': 'EPSG:32630', 'resolution': 10.0, 'width': 7962, 'height': 3102,
                          #  'pixels': 24698124, 'mb_per_variable': 94.22, ...}
[f['file'] for f in p['files']]
# ['1_NDVI_S2_p95.tif', '2_NDVI_S2_p5.tif', '3_LST_MODIS_annual-max_median.tif', '4_slope.tif']
```

And then the download:

```python
mo.download_variables('recipe.yaml', 'study_area.gpkg', 'variables', log=print)
```

- The variables of the study area end up in `variables/` and those of the ecoregions in `variables/ecoregion/`, with
  their polygons in `ecoregions.gpkg`.
- `monitoreo.json` keeps how each file was made: when you repeat it, only what has changed is downloaded
  (`overwrite=True` downloads everything).
- The grids with `drive: true` are exported to Google Drive (with no size limit) and imported from Google Drive for
  desktop when they finish. If it is interrupted, when you repeat it the exports in progress are awaited instead of
  launching them again.

## 13. Other Earth Engine data, by its ID

Every function that computes takes, instead of `variable` and `sensor`, any image or collection of images of Earth
Engine by its ID: `collection` (images with dates) or `image` (a fixed image, or a collection of tiles without dates),
with `band` (one, or several combined on each pixel with `band_reducer`) and, if needed, `band_scale`, `band_offset`
and `unit` (in UDUNITS); with `image` and one band, also `terrain`. What they are, which analyses each one has and how
they are cited: [Concepts](Concepts#earth-engine-data-by-its-id).

First, what the ID is (it reads its metadata in Earth Engine, without computing):

```python
d = mo.describe_asset('IDAHO_EPSCOR/TERRACLIMATE')
d['type'], d['use'], d['cadence']      # ('image_collection', 'collection', '1 month')
d['dates']                             # ['1958-01-01', '2024-12-01'], as its record says
next(b for b in d['bands'] if b['band'] == 'pr')
# {'band': 'pr', 'description': 'Precipitation accumulation', 'units': 'mm', 'unit': 'mm', 'resolution_m': 4638.3, ...}
d['arguments']      # those that compute its first band: {'collection': 'IDAHO_EPSCOR/TERRACLIMATE', 'band': ..., ...}
d['references']     # how to cite it (Abatzoglou et al., 2018, with its DOI); d['credits'], those its terms ask for
```

The precipitation of each month of TerraClimate and the annual mean temperature of WorldClim (1960-1990), a fixed image
stored in tenths of a degree:

```python
pr = dict(collection='IDAHO_EPSCOR/TERRACLIMATE', band='pr', unit='mm month-1')    # mm of each month
ts = mo.time_series(sn, **pr, start='1991-01-01', end='2020-12-31', step='annual', metric='sum',
                    csv='precip_terraclimate.csv', chart='precip_terraclimate.png')
ts['unit']          # 'mm': the sum of the 12 months of each year is the annual total
mo.trend_table(sn, **pr, start='1991-01-01', end='2020-12-31', step='annual', metric='sum')   # has it changed?

bio01 = dict(image='WORLDCLIM/V1/BIO', band='bio01', band_scale=0.1, unit='degC')
mo.region_stats(sn, **bio01)                       # mean, minimum, percentiles and maximum, in degC
mo.download_image(sn, **bio01, path='bio01.tif')   # without period or metric: a fixed image
```

**Several bands in one value.** `band` is also a list of bands (`['aet', 'def']`) or a text with commas
(`'aet, def'`), with `band_reducer`: `'sum'` (their sum) or `'mean'` (their mean) on each pixel. Each band is
multiplied by `band_scale` and `band_offset` is added to it, and then they are combined, only where all of them have
data, on the pixels of the first band. The unit is that of each band, and so that of their sum or mean: a sum of bands
is not turned from a rate into a total (the temporal metric `sum` is). The actual evapotranspiration plus the climatic
water deficit of TerraClimate is the potential evapotranspiration; and the mean of the maximum temperature of the
warmest month and the minimum of the coldest month of WorldClim ([Concepts](Concepts#several-bands-their-sum-or-their-mean)):

```python
pet = dict(collection='IDAHO_EPSCOR/TERRACLIMATE', band=['aet', 'def'], band_reducer='sum', band_scale=0.1,
           unit='mm month-1')
ts = mo.time_series(sn, **pet, start='1991-01-01', end='2020-12-31', step='annual', metric='sum')
ts['title'], ts['unit']   # 'IDAHO_EPSCOR/TERRACLIMATE sum of aet, def ...', 'mm': the total of each year

bio = dict(image='WORLDCLIM/V1/BIO', band=['bio05', 'bio06'], band_reducer='mean', band_scale=0.1, unit='degC')
mo.region_stats(sn, **bio)
```

`band_reducer` is needed with two bands or more and refused with one; `terrain` only goes with one band. The results
are named by the ID and the combination (*IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*), their files by the end of the
ID, the combination and the bands (`TERRACLIMATE_sum_aet_def`; with more than three bands, the combination, how many
they are and the first and the last, as `sum12_jan-dec`), and the README and the report say *the sum of the bands aet
and def on each pixel; values × 0.1 + 0 (each band, before the sum)*.

The datasets of the GEE Community Catalog, by its themes ([Concepts](Concepts#gee-community-catalog)), from the copy of
its index that comes with the package (without Earth Engine):

```python
mo.community_themes('es')[2]
# {'theme': 'Elevation and Bathymetry', 'name': 'Elevación y batimetría', 'datasets': 15}
[d['id'] for d in mo.community_datasets(theme='Elevation and Bathymetry')]     # or 'Elevación y batimetría'
# ['projects/sat-io/open-datasets/ASTER/GDEM', ..., 'projects/sat-io/open-datasets/FABDEM', ...]
mo.community_datasets(text='fabdem')
# [{'id': 'projects/sat-io/open-datasets/FABDEM', 'title': 'FABDEM (Forest And Buildings removed Copernicus 30m DEM)',
#   'type': 'image_collection', 'theme': 'Elevation and Bathymetry', 'provider': 'Hawker, L., Uhe, P., ...',
#   'license': 'Creative Commons Attribution Non Commercial Share Alike 4.0 International', 'tags': '...',
#   'docs': 'https://gee-community-catalog.org/projects/fabdem/'}]
mo.describe_asset('projects/sat-io/open-datasets/FABDEM')['use']   # 'image': tiles without dates, in a mosaic

fabdem = dict(image='projects/sat-io/open-datasets/FABDEM', band='b1')
mo.region_stats(sn, **fabdem, unit='m')            # the elevation of the ground, without trees or buildings
mo.download_image(sn, **fabdem, terrain='slope', path='fabdem_slope.tif')   # its slope, in degrees (degree)
```

- The mistakes give a `ValueError` that says what to do: an ID that this account cannot read, an ID given as
  `variable`, an image or a collection of tiles without dates given as `collection`, a time series, a trend or a
  comparison of an `image`, no `band`, several bands without `band_reducer` (or `band_reducer` with only one), a band
  given twice, `terrain` with several bands, a `unit` that is not UDUNITS, or a `unit` other than `degree` with
  `terrain` ([Troubleshooting](Troubleshooting#data)).
- `rgb_map`, `download_rgb` and `burn_severity` are only for the variables of the catalog.
- In a recipe of `download_variables` they are given with the same keys, with `scale` and `offset` instead of
  `band_scale` and `band_offset`: `{collection: IDAHO_EPSCOR/TERRACLIMATE, band: pr, unit: mm month-1, temporal:
  annual, metric: sum}`; several bands, in a list with `band_reducer` in that variable: `{name: bio_temp, image:
  WORLDCLIM/V1/BIO, band: [bio05, bio06], band_reducer: mean, scale: 0.1, unit: degC}`. An empty `unit` (`unit: ''`) is
  a unit not given, as in the functions, not a dimensionless one (`unit: '1'`).
- Only in a recipe, a variable of a `collection` can count its images at or above a number, `above` (in the unit of
  its band, after `scale` and `offset`): each image is 1 there and 0 below (its pixels without data stay so), so the
  metric `sum` counts them and `mean` is their fraction, in unit 1. The days with 1 mm of rain or more of each January
  of ERA5-Land: `{name: wet_days, collection: ECMWF/ERA5_LAND/DAILY_AGGR, band: total_precipitation_sum, scale: 1000,
  unit: mm, above: 1, metric: sum, temporal: annual, season: ['01-01', '01-31']}`. The README of the file says it.


Search the Earth Engine data catalog by words in English, dates and area (see [Concepts](Concepts#searching-the-earth-engine-data-catalog)):

```python
mo.find_datasets('soil moisture', start='2020-01-01', end='2020-12-31', bbox=[-3.6, 36.9, -2.6, 37.3], limit=5)
# [{'id': 'NASA/SMAP/SPL3SMP_E/005', 'title': ..., 'type': 'image_collection', 'start': ..., 'gsd': ..., 'page': ...}, ...]
```

## 14. In a notebook, on the maps of geemap

In Jupyter or Google Colab, `monitoreo.notebook` puts the maps of MonitorEO on the interactive maps of
[geemap](https://geemap.org) (Wu, 2020), with the colour ramp of the variable and its unit, the outline of the region
and the credits of the data. Install MonitorEO with the extra `notebook` (geemap) or, with MonitorEO already installed,
just geemap (`pip install geemap`):

```bash
pip install "monitoreo[notebook] @ https://github.com/monitoreo-obsnev/monitoreo/archive/refs/heads/main.zip"
```

```python
import monitoreo.services as mo
from monitoreo import notebook
mo.init(shared=True)  # or mo.init('my-ee-project')

m = notebook.Map()
cite = notebook.add_map(m, {'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31')
m  # the map, with its colour bar, the outline of the park and the credits

# the two periods side by side (a split map), with the same colours
m2, cite2 = notebook.compare({'wdpa_id': 389011}, 'NDVI', 'Modis', '2005-06-01', '2005-08-31', '2023-06-01', '2023-08-31')
m2

# the map of each year with a time slider: all of them with the same colours and their colour bar
# or, with same_colours=False, each one with its own colours (its range in its label)
m3 = notebook.Map()
notebook.time_slider(m3, {'wdpa_id': 389011}, 'NDVI', 'Modis', '2019-01-01', '2023-12-31', step='annual')
m3
```

Each function takes the arguments of `map_layer` (pixel filters, `where`, data of Earth Engine by its ID...) and returns
what to cite with the map (`references`, `credits`). The map of a categorical layer (`ECOREGION`, `BIOME`) has, instead
of the colour bar, the legend of its classes in the region (and `add_map` returns its `classes`). The colours, as in
`map_layer`: the percentiles 1 and 99 of the map, or others with `percentiles`, or `vmin` and `vmax` ([The colours of
the map](#the-colours-of-the-map)). `mo.composite_image()` gives the image of Earth Engine of a map, for other uses with
geemap or the Code Editor.

> Wu, Q. (2020). geemap: A Python package for interactive mapping with Google Earth Engine. *Journal of Open Source
> Software*, 5(51), 2305. https://doi.org/10.21105/joss.02305

## 15. The parameters of an analysis, as JSON

Every result that writes files writes its parameters next to them (`parameters` in the answer), in the JSON that every
tool reads ([Concepts](Concepts#parameters-of-an-analysis)). `monitoreo.parameters` saves them, says what can be
applied and computes them again:

```python
from monitoreo import parameters

parameters.save('time_series', dict(region={'wdpa_id': 389011}, variable='NDVI', sensor='Sentinel-2',
                                    start='2021-01-01', end='2023-12-31', step='monthly'), 'ndvi.json')
p = parameters.check('ndvi.json')          # analysis, parameters, not_applied (each with its reason)
p['parameters']['sensor'] = 'Landsat'      # change one
res = parameters.run(p, csv='ndvi_landsat.csv')   # compute it (res['not_applied'], what was left out)
```

## Reference

| Function | What it does | Returns |
|---|---|---|
| `init(project, shared)` | Connects to Earth Engine: with your project (or that of `EE_PROJECT`) or, with `shared=True`, with the shared account of MonitorEO, which does not export to Google Drive; with neither, it asks for a project | the project |
| `own_projects(known=())` | Your Google Cloud projects registered in Earth Engine (those MonitorEO finds, without computing), to choose one | `account`, `projects` (`project`, `name`, `registration`), `register` |
| `about(lang)` | Description, acknowledgements, logos and links | dict |
| `parameters.save(analysis, args, path)`, `parameters.check(source)`, `parameters.run(source, **outputs)` | The parameters of an analysis as JSON: save them, say what can be applied, compute them again ([section 15](#15-the-parameters-of-an-analysis-as-json)) | path; dict (`analysis`, `parameters`, `not_applied`); the result |
| `list_variables(sensor, text, lang, theme)` | Variables of the catalog (`theme='ecosystems'`: those of a theme) | list |
| `describe_variable(variable, sensor)` | Everything about a variable (of a categorical layer, also its classes) | dict |
| `list_classes(variable, sensor, text, limit, lang)` | The classes of a categorical layer (`ECOREGION`, `BIOME` of `RESOLVE`): code, name, colour and, of the ecoregions, their biome (without Earth Engine) | list |
| `describe_asset(asset)` | What an image or collection of Earth Engine is, by its ID: image or collection, bands, units, scale, dates, licence and how to cite it (it reads its metadata in Earth Engine) | `type`, `use`, `bands`, `arguments`, `references`, ... |
| `community_themes(lang)`, `community_datasets(theme, text, kind, limit)` | Themes and datasets of the GEE Community Catalog (without Earth Engine) | lists |
| `find_protected_areas(text, designation=None)` | Protected areas of WDPA by name, with or without accents (`designation='ramsar'`: only Ramsar sites), the strict reserves and national parks (IUCN Ia, Ib, II) first; `REP_AREA` from the polygons where WDPA reports 0 (`AREA_FROM`: `GIS_AREA`); `VERTICES` of the outline, and `COARSE_OUTLINE: True` when they are very few for its size ([Regions](Concepts#regions)) | list |
| `find_admin_units(text, level=1, country=None)` | Administrative units of FAO GAUL 2025 by name, with or without accents, with their code; level 3, the municipalities of Spain (IGN, without Earth Engine). In both, when no name has the text, the closest ones, with `closest: True` | list |
| `island_hint(rows, text, island=None)` | After a search of `find_admin_units` without the name, at any level: the sentence that says that a whole island is the region `{'island_at': [lon, lat]}` (without Earth Engine) | text or `None` |
| `level_hint(rows, text, level=1, country=None, island=None)` | After a search of `find_admin_units` at level 1 or 2 without the name (`rows`, its answer): the sentence that says that a municipality of Spain has it, at level 3, with its code, and that a whole island is the region `{'island_at': [lon, lat]}` (without Earth Engine) | text or `None` |
| `find_seas(text, limit=20)` | [Oceans and seas](Concepts#oceans-and-seas) (the sea areas of the IHO, Marine Regions) by their English name, with their MRGID (without Earth Engine) | list (`MRGID`, `NAME`, `AREA_KM2`, `BOUNDS`) |
| `areas.basins_in(bbox, level)`, `areas.save_region(region, path)` | The watersheds of [HydroBASINS](Concepts#regions) of a level (1 to 12) in a box, to choose them on a map (`HYBAS_ID`, `NEXT_DOWN`, `UP_AREA` in km², ...); write any region to a GeoPackage, GeoJSON or shapefile (EPSG:4326, with `name`, `id` 1, 2, ... and the `hybas_id` of the watersheds): they compute in Earth Engine | GeoJSON; path |
| `find_burnt_areas(region=None, country=None, start=None, end=None, min_area_ha=None, limit=50)` | Burnt areas of EFFIS that touch a region or in a country (`'ES'`, `'PT'`), from 2000, the largest first; a `coverage.BurntAreasWarning` says the years that could not be searched ([official perimeters](Concepts#official-perimeters)) | list (`effis_id`, `firedate`, `finaldate`, `area_ha`, `country`, `province`, `commune`, `lastupdate`, `region`) |
| `time_series(region, variable, sensor, start, end, step, metric, stat, ..., doy, interannual, other_variable, other_sensor, ylim, other_ylim)` | Time series; with `doy`, by the days of the year: a line per year or, with `interannual` or `other_variable`, the seasonal profile of one or two variables, on two y axes | `rows`, `csv`, `chart`, `scale`, `unit`, `title`; with the profile, also `profile`, `variables`, `units`, `ylim`, `other_ylim` |
| `map_layer(region, variable, sensor, start, end, metric, temporal, ..., vmin, vmax, percentiles)` | Map tiles | `url`, `min`, `max`, `palette`, `stretch` (of a categorical layer, `classes`, the legend of its classes in the region), `bounds`, `thumbnail` (`None`, and the reason in `thumbnail_error`, if Earth Engine cannot make the PNG preview in 5 minutes: the tiles are the map) |
| `rgb_map(...)`, `has_rgb(variable, sensor)` | Tiles of the true colour of the same images and pixels as `map_layer`; whether a variable has it | `url`, `bands`, `min`, `max`, `stretch`, `bounds`, `thumbnail`; `True` or `False` |
| `thumbnail(...)` | Preview of the map | PNG (bytes) |
| `composite_image(...)` | The Earth Engine image of the map | `(ee.Image, ee.FeatureCollection)` |
| `region_stats(..., stats, zones)` | Statistics of the map by polygon (`stats`: any of `mean`, `median`, `min`, `max`, `std`, `cv`, `pN`; of a categorical layer, `mode` and `count`), or of each band or class of another layer (`zones`) | `rows`, `stats`, `scale`, `unit` |
| `area_by_class(region, variable, sensor, ..., landcover, year, breaks, trend)` | Hectares and % of each class: of a land cover map, of a variable cut at some values, of its trend or of a categorical layer | `rows`, `mode`, `classes`, `csv`, `chart`; `by_landcover` or `by_group` |
| `class_map(region, variable, sensor, ..., landcover, year, breaks, trend)` | Map tiles of the classes of `area_by_class`, with its colours | `url`, `classes` (the legend), `bounds`, `mode`, `scale`, `thumbnail` |
| `download_image(..., path, vmin, vmax, percentiles)` | Map as GeoTIFF | `file`, `grid`, `resolution`, `min`, `max` (its colours), `stretch`, ... (of a categorical layer, `classes`) |
| `download_rgb(..., path)` | True colour as GeoTIFF (bands `red`, `green`, `blue`), on the grid of `download_image` | `file`, `grid`, `bands`, `min`, `max`, ... |
| `trend_table(..., step, alpha, zones)` | Trends of the region, or of each band or land cover (`zones`) | `rows`, `yearly`, `csv`, `chart`; with `zones`, `zone_differences`, `zones_note`, `small_zones`, `differences_csv`; with 2 to 4 regions, `region_differences`, `regions_note`, `differences_csv` |
| `trend_map(..., step, part, output, alpha)` | Tiles of the trend map | like `map_layer` |
| `download_trend(..., step, part, path)` | Trends by pixel as GeoTIFF | `file`, `bands`, ... |
| `anomalies(region, variable, sensor, start, end, step, reference, threshold, min_years)` | [Standardized anomalies](Concepts#standardized-anomalies) and their episodes | `rows`, `episodes`, `summary`, `csv`, `episodes_csv`, `chart` |
| `compare_series(..., other_start, other_end, step)` | Comparison of periods | `profile`, `rows`, `csv`, `chart` |
| `compare_map(...)` / `download_comparison(..., path)` | Map of the difference | like `map_layer` / `download_image` |
| `burn_severity(region, sensor, start, end, other_start, other_end, path, csv, index, collection)` | Burn severity (dNBR, USGS classes; with `index='RBR'`, the RBR; with `index='RdNBR'`, the RdNBR and the classes of Miller and Thode, also with MODIS) | `classes`, `burned_ha` (or `stats` of the RBR; the RdNBR, all three), `file` |
| `image_count(region, variable, sensor, start, end, step, season)` | Images and valid observations of each step of a period ([more](#how-many-images-a-period-has)) | `rows`, `summary`, `csv`, `chart` |
| `recovery_metrics(region, variable, sensor, start, end, event, affected, control, ring, pairs, ...)` | Severity and recovery after a disturbance (Marcos et al., 2023), with a control ([more](#recovery-after-a-disturbance)) | `metrics`, `rows`, `series`, `csv`, `chart` |
| `recovery_map(region, variable, sensor, start, end, event, season, path, ...)` | The recovery on each pixel, as a GeoTIFF | `file`, `yearly`, `bands`, `summary` |
| `breaks_map(region, variable, sensor, start, end, season, direction, min_magnitude, sort, max_duration, change_years, path, ...)` | When and how much each pixel changed, with LandTrendr ([more](#the-change-of-each-pixel-landtrendr)) | `file`, `bands`, `years`, `summary` |
| `control_ring(region, gap, width, exclude, within, match, path)` | The control ring around an affected area | `region`, `where`, `ha`, `file` |
| `export_image(...)` / `time_series_to_drive(...)` | Exports to Google Drive | `operation`, `file`, `folder` |
| `task_status(operation)` | State of an export | `state`, `progress`, `error` |
| `download_variables(recipe, area, folder, ...)` | Recipe of variables as GeoTIFF | summary |

The functions that make maps take `percentiles`, `vmin` and `vmax` and return `stretch`
([The colours of the map](#the-colours-of-the-map)); `timelapse`, also `same_colours`.

The functions that compute also take, instead of `variable` and `sensor`, `collection` or `image`, with `band`,
`band_reducer`, `band_scale`, `band_offset`, `unit` and `terrain`
([13. Other Earth Engine data](#13-other-earth-engine-data-by-its-id)).
Each function has its full documentation, also of these arguments: `help(mo.time_series)`.
