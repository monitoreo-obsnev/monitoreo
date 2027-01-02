*[Versión en español](Línea-de-comandos)*

# Command line

The Python package installs the `monitoreo` command, which does the same as the functions of the
[Python package](Python-package) from the terminal: useful for shell scripts, scheduled tasks or a quick look without
opening Python. Installation:
[Python package](Python-package#installation).

Without a project, it computes with the shared account of MonitorEO. To use your Earth Engine account (and export to
Google Drive), give your project with `--project` (before the command) or with the environment variable `EE_PROJECT`:

```bash
monitoreo projects                          # your Google Cloud projects registered in Earth Engine
export EE_PROJECT=my-ee-project             # on Windows: set EE_PROJECT=my-ee-project
monitoreo --help                            # available commands
monitoreo series --help                     # options of a command
```

`monitoreo [--project P] projects` lists the Google Cloud projects of your Google account (that of `earthengine
authenticate`) registered in Earth Engine, to give one with `--project` (with `--project`, one more to check). Google
does not let MonitorEO list all your projects, so it gives those it finds (that of `EE_PROJECT` or `earthengine
set_project`, those of the Google Cloud CLI, the `ee-<user>` project that the Earth Engine registration creates, those
of BigQuery and, when one of them has the Resource Manager API enabled, all of them), each one checked in Earth Engine
without computing: if yours is missing, give it anyway
([Earth Engine account](Earth-Engine-account#3-your-project-in-monitoreo)).

In a scheduled task (cron, launchd, the Task Scheduler of Windows), which does not activate the conda environment, call
its `monitoreo` by its full path: it finds the data of GDAL and PROJ by itself.

```bash
0 6 1 * * ~/miniforge3/envs/monitoreo/bin/monitoreo image NDVI --sensor Sentinel-2 --region '{"wdpa_id": 389012}' --start 2026-06-01 --end 2026-06-30 --out ~/ndvi.tif
```

Regions are written as JSON between single quotes (see [Concepts](Concepts#regions)):
`'{"wdpa_id": 389012}'`, `'{"bbox": [-6.6, 36.8, -6.2, 37.2], "name": "Doñana"}'`, `'{"file": "zonas.gpkg", "name_field": "nombre"}'`. Several
rectangles, with their names, are `'{"boxes": {"Casa de Campo": [-3.77, 40.405, -3.72, 40.435], "Coca": [-4.55, 41.2,
-4.5, 41.24]}}'`: the tables have a row or a series for each one.
A vector file can also be given by its path, without JSON: `--region lava.geojson` is `'{"file": "lava.geojson"}'`, and
so in `--within`, `--exclude`, `--offset-region` and the options of the control ring. Its polygons have the names of their
field `name` (or `NAME`); for another field, write the JSON with `"name_field"`.
A biome of RESOLVE 2017 is `'{"biome_id": 12}'` (from 1 to 14, or 99, Rock and Ice; `monitoreo classes BIOME` lists
them) or `'{"biome_at": [-3.3, 37.1]}'`, that of a point ([Concepts](Concepts#biomes)), and any region takes
`"within"`, another region, to keep only its part inside it ([Concepts](Concepts#a-region-within-another-within)): the
Mediterranean biome in Spain is `'{"biome_id": 12, "within": {"country": "ESP"}}'`. A whole biome spans continents
(its statistics and grids are in EPSG:6933, see [Concepts](Concepts#projection-of-the-computations)): give it within a
region, or compute with MODIS or the climate at an annual step; for the pixels of a biome in a country, better the
country with `--where` on the classes of `BIOME` (below) or `--zones` of `BIOME`.

An ocean or sea, one of the 101 sea areas of the IHO of Marine Regions ([oceans and seas](Concepts#oceans-and-seas)), is
`'{"sea": 3324}'` (its MRGID) or `'{"sea": "Alboran Sea"}'` (its English name, in any case and with or without accents),
or a list, `'{"sea": [3324, 3322]}'`; `'{"sea_at": [-2.5, 36]}'` is the sea at a point, and `monitoreo seas` finds them
by name (below). The oceans are what is left of them out of their seas, and the whole Mediterranean is several sea areas
(a list). Over the open sea only the chlorophyll-a of MODIS (`Chl-a`, sensor `Modis`) has data; the other variables are
of the land, and their results over a sea carry a warning. A region of more than 100,000 km² (a country, a biome, most
seas) is a [large area](Concepts#large-areas): it is computed by default on pixels of 1 to 10 km, never finer than those
of the data; a `--scale` or `--resolution` given is used as given. They are two names of the same option, the size of the pixels in
metres: every command that has it takes both.

A watershed of [HydroBASINS](Concepts#regions) (HydroSHEDS) is `'{"basin_at": [-3.6, 37.1], "level": 8}'` (the watershed of that level, 1 coarse to 12 detailed, at a point) or `'{"basin_id": 2080703400}'` (its HYBAS_ID, or a list of one level); with `"upstream": true`, the whole watershed upstream of it (the basin and every basin that drains into it).

Write the options in full (`--csv`, `--temporal`): some abbreviations that used to work, such as `--c` or `--te`, could
now also be `--collection` or `--terrain`, and the command stops with `ambiguous option`.

An error is two lines: what is wrong, and the command that gives its options (`see monitoreo series --help`). When Earth
Engine has no capacity, memory or time for the computation, the second line says how to ask for less:

```
ERROR: Earth Engine capacity exceeded
ask for less: the same without --topographic-correction, or a shorter period (--start, --end), or a bigger pixel (--scale, in metres), or a smaller region; or try again in some minutes, as Earth Engine may be busy
```

A variable with a single sensor does not need `--sensor` (`monitoreo series SPEI12`, of SPEIbase; also `NDCI`, `LAI`, `ET` or
`GPP`): the title of the result says which one it is. Nor does one with one of its collections in `--collection`,
which is of a single sensor (`monitoreo trend CF --collection MODIS/061/MYD09GA`, of Modis). Otherwise, one with several asks for it, and
gives them.

## Find variables and areas

```bash
monitoreo list --sensor Landsat
```

```
ref  variable  sensor   collection  resolution_m  unit        name
3    LSWI      Landsat  LANDSAT     30            [unitless]  Land Surface Water Index
5    NDSI      Landsat  LANDSAT     30            [unitless]  Normalized Difference Snow Index
9    NDWI      Landsat  LANDSAT     30            [unitless]  Normalized Difference Water Index
...
```

`--theme` keeps those of a theme (`vegetation`, `water`, `snow`, `fire`, `energy`, `atmosphere`, `climate`, `terrain`
or `ecosystems`). The fixed layers of the terrain are the elevation and the slope of the Copernicus DEM and the
topographic wetness index of MERIT Hydro (`TWI`, sensor `MERIT Hydro`, 90 m; see
[Concepts](Concepts#twi-topographic-wetness-index)); those of the ecosystems, the ecoregions and biomes of RESOLVE
2017, categorical layers whose values are class codes (see [Concepts](Concepts#ecoregion-and-biome-ecoregions-and-biomes)):

```bash
monitoreo list --theme terrain
monitoreo list --theme ecosystems
```

```
ref  variable   sensor       collection                   resolution_m  unit        name
106  ELEVATION  Copernicus   COPERNICUS/DEM/GLO30_2024_1  30            [m]         Elevation
107  SLOPE      Copernicus   COPERNICUS/DEM/GLO30_2024_1  30            [°]         Slope
148  TWI        MERIT Hydro  MERIT/Hydro/v1_0_1           90            [unitless]  Topographic wetness index

ref  variable   sensor   collection               resolution_m  unit     name
149  ECOREGION  RESOLVE  RESOLVE/ECOREGIONS/2017  1000          [class]  Ecoregion
150  BIOME      RESOLVE  RESOLVE/ECOREGIONS/2017  1000          [class]  Biome
```

`monitoreo classes` gives the classes of a categorical layer (`ECOREGION` or `BIOME`; `--sensor` is `RESOLVE` by
default), without Earth Engine: their code (the one that goes in `classes` or `exclude` of `--where` and in `classes` of
`--zones`), their name, their colour and, for the ecoregions, their biome (`group`, `group_name`). `--text` keeps those
with these words at the start of a word of their code, name or biome (with or without accents: `Iberian` does not give
the Siberian ones), `--limit` gives at most that number and `--lang es`, the names of the biomes in Spanish:

```bash
monitoreo classes BIOME
monitoreo classes ECOREGION --text Iberian
```

```
code  name                                                              colour  group  group_name
792   Iberian conifer forests                                           cd8966  12     Mediterranean Forests, Woodlands & Scrub
793   Iberian sclerophyllous and semi-deciduous forests                 e54c00  12     Mediterranean Forests, Woodlands & Scrub
800   Northwest Iberian montane forests                                 d49e54  12     Mediterranean Forests, Woodlands & Scrub
803   Southeast Iberian shrubs and woodlands                            c63901  12     Mediterranean Forests, Woodlands & Scrub
805   Southwest Iberian Mediterranean sclerophyllous and mixed forests  a80000  12     Mediterranean Forests, Woodlands & Scrub

5 classes | e.g. --where '[{"variable": "ECOREGION", "sensor": "RESOLVE", "classes": [792]}]' or --zones '{"variable": "ECOREGION", "sensor": "RESOLVE"}'
```

```bash
monitoreo info NDSI --sensor Sentinel-2      # formula, collection, scale, filters, notes (JSON)
monitoreo parks "Doñana" --limit 4
monitoreo parks "Doñana" --ramsar
monitoreo units Granada --level 2 --country ESP
```

`parks` also takes a WDPA ID (`monitoreo parks 555524031`) and says which area it is.

`parks` and `units` search in any case and with or without accents (`monitoreo parks donana`). When no name contains the
text (a typo: `monitoreo units Monachill --level 3`), they list the closest names and say they are suggestions; without
any, they say so. A whole island is seldom an administrative unit: it is the region `{"island_at": [lon, lat]}`, with a point of
the island (La Gomera: `{"island_at": [-17.23, 28.12]}`). A sensor Terra or Aqua for a variable of MODIS is an
error that says both are sensor `Modis` and gives the collection of Aqua (`--collection MODIS/061/MYD13Q1`).

```
SITE_ID    NAME                       DESIG                                               COUNTRY  ISO3  REP_AREA  VERTICES
68175      Parque Nacional de Doñana  Wetland of International Importance (Ramsar Site)   Spain    ESP   1116      6009
389012     Doñana                     Parque Nacional                                     Spain    ESP   534.2     1336
555722013  Doñana                     Special Areas of Conservation (Habitats Directive)  Spain    ESP   1281      6318
555580771  Doñana                     Special Protection Area (Birds Directive)           Spain    ESP   1283      6318
```

`VERTICES` is the number of vertices of the outline. An area with very few for its size has `True` in the column
`COARSE_OUTLINE`, which only comes when there is one: maybe an approximate outline ([Regions](Concepts#regions)).

`monitoreo burnt` finds the burnt areas of EFFIS in a region or a country, from 2000, the largest first, and warns of the years that it
could not search. A region that is not a box (`bbox`) nor a country needs GDAL for the search, and so does the perimeter of a
fire: without it, the command says so before it starts. Their
[official perimeter](Concepts#official-perimeters) is `--region '{"effis_id": ID}'`, and that of an activation of
Copernicus EMS, `--region '{"ems": "EMSR375"}'`:

```bash
monitoreo burnt --region '{"wdpa_id": 555546231}' --start 2016-01-01 --min-area 50
monitoreo burnt --country PT --start 2022-01-01 --end 2022-12-31 --min-area 5000
```

`monitoreo seas` finds the oceans and seas by their English name, with their MRGID, without Earth Engine:

```bash
monitoreo seas mediterranean
```

```
MRGID  NAME                               AREA_KM2  BOUNDS
4280   Mediterranean Sea - Eastern Basin  1168342   10.016 30.068 36.216 37.801
4279   Mediterranean Sea - Western Basin  475507    -2.193 35.572 12.424 43.924
```

The monthly chlorophyll-a of MODIS in the Alboran Sea in 2020:

```bash
monitoreo series Chl-a --sensor Modis --region '{"sea": "Alboran Sea"}' --start 2020-01-01 --end 2020-12-31 \
    --step monthly --csv chl_alboran.csv --png chl_alboran.png
```

## Time series

The monthly MODIS NDVI in the Doñana National Park in 2023:

```bash
monitoreo series NDVI --sensor Modis --region '{"wdpa_id": 389012}' --start 2023-01-01 --end 2023-12-31 \
    --step monthly --csv ndvi_donana.csv --png ndvi_donana.png
```

```
region  date        value   n_pixels  n_images
Doñana  2023-01-01  0.4912  9416      2
Doñana  2023-02-01  0.4606  9316      2
...
Doñana  2023-10-01  0.3187  8525      1
Doñana  2023-11-01  0.3703  9325      2
Doñana  2023-12-01  0.457   9453      2

NDVI Modis | 2023-01-01 / 2023-12-31 | monthly mean, spatial mean | scale 250 m | unit [unitless] | CSV ndvi_donana.csv | chart ndvi_donana.png
```

Options: `--step` (`daily`, `16-day`, `monthly`, `annual`), `--metric` (in time: `mean`, `median`, `max`, `std`,
`cv`, `p95`...), `--stat` (over the region: `mean`, `median`, `min`, `max`, `std`, `cv` or `pN`; `cv`, the coefficient
of variation in %, see [Concepts](Concepts#standard-deviation-and-coefficient-of-variation)), `--scale` (pixel in
metres; by default that of the data, or bigger in big regions: 1 to 10 km in a [large area](Concepts#large-areas)),
`--csv` and `--png`. Without `--metric` and `--step`, `mean` and `monthly`, but a variable with only one metric takes
it: the mean of SCF and CF, the days of SCD and the melt-out day of SMOD, the latter with `--step annual` (one per year).
The GPP and the NPP, with one image per year, take `--step annual` too ([Concepts](Concepts#gpp-and-npp-gross-and-net-primary-production)).

If the period begins before the first image of the data, or ends after the last one of data that ended, the command says
so in a `WARNING:` line before computing (a period that ends before the first image, falls between Landsat 5 and Landsat
8 or begins after today is an error), and the chart says which data its values come from, in a line *Data: ...* under it
(see [Concepts](Concepts#the-dates-of-the-data)). `monitoreo info NDVI --sensor Sentinel-2` gives the dates of its
images (`data_dates`) and its data (`data_source`):

```
WARNING: The images of COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR)) start on 2017-03-28: the period asked for begins on 2016-01-01, so its first 15 months have no data.
```

With `--doy`, the chart has a line per year over the days of the year:

```bash
monitoreo series NDSI --sensor Modis --region '{"wdpa_id": 389011}' --start 2019-01-01 --end 2024-12-31 --step 16-day --doy --png snow.png
```

With `--doy` and `--interannual` (the metric between the years of each step of the year: `mean`, `median`, `min`,
`max`, `std`, `cv` or `pN`) or `--other-variable` (a second variable of the catalog, on the right axis; its sensor,
`--other-sensor`, by default that of `--sensor`; its collection, `--other-collection`, when several have it; its metric, `--other-metric`, by default its only one, or that of the left axis), the **seasonal profile** instead, a line per variable (see
[Concepts](Concepts#seasonal-profile-of-one-or-two-variables)). `--ylim` and `--other-ylim` give the minimum and the
maximum of the left and right axes when you want them; by default, each axis goes from the minimum to the maximum of
the values of its variable. The median of the years of the monthly NDSI of MODIS (from 0 to 100) and of its NDVI, from
2018 to 2024:

```bash
monitoreo series NDSI --sensor Modis --region '{"wdpa_id": 389011}' --start 2018-01-01 --end 2024-12-31 \
    --step monthly --doy --interannual median --other-variable NDVI --csv ndsi_ndvi.csv --png ndsi_ndvi.png
monitoreo series NDVI --sensor Sentinel-2 --region '{"wdpa_id": 389011}' --start 2018-01-01 --end 2024-12-31 \
    --step monthly --doy --interannual p25 --ylim -0.2 0.8          # the percentile 25 of the years, one axis
```

It prints the profile, what the chart and the CSV have (a row per region, variable and step of the year: `part`, `doy`,
`label`, `value` and `n_years`, the years with a value), and then its title with the pixel size, the unit and the y
axis of each variable. The axes are also written with commas: `--ylim=-1,1`.

Only the pixels above 1,500 m (`--where`, also in `image`, `trend` and `compare`; see
[Concepts](Concepts#filtering-the-study-area)):

```bash
monitoreo series NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2015-01-01 --end 2024-12-31 \
  --step annual --where '[{"variable": "ELEVATION", "sensor": "Copernicus", "min": 1500}]'
```

Without the water bodies and the built-up areas of CORINE Land Cover 2018 (a land cover mask, also a condition of
`--where`; `monitoreo landcover` lists the maps, their years and the land covers, and `monitoreo landcover --map CORINE`
the classes of a map in each; see [Concepts](Concepts#land-cover-mask)):

```bash
monitoreo landcover
monitoreo series NDVI --sensor Sentinel-2 --region '{"wdpa_id": 389011}' --start 2018-01-01 --end 2024-12-31 \
  --step annual --where '[{"landcover": "CORINE", "year": 2018, "exclude": ["water", "built"]}]'
```

To keep only some land covers, `"classes"` instead of `"exclude"`: `'[{"landcover": "CORINE", "year": 2018, "classes":
["trees"]}]'` keeps the pixels with half or more of trees. Both also take the codes of the classes of the map: the trees of
CORINE include the transitional woodland-shrub (324), and `"classes": [312]` keeps only the coniferous forest.

Only in the wet valley bottoms (the topographic wetness index, a fixed layer like the elevation, of 10 or more), and
only in the Mediterranean biome of Spain: a condition on a categorical layer (`ECOREGION`, `BIOME`) takes no `min` or
`max`, but `classes`, the codes of the classes kept, or `exclude`, those of the classes left out (`monitoreo classes`
gives them); a pixel is kept when the classes kept cover half of it or more:

```bash
monitoreo series NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2015-01-01 --end 2024-12-31 \
  --step annual --where '[{"variable": "TWI", "sensor": "MERIT Hydro", "min": 10}]'
monitoreo series NDVI --sensor Modis --region '{"country": "ESP"}' --start 2015-01-01 --end 2024-12-31 \
  --step annual --where '[{"variable": "BIOME", "sensor": "RESOLVE", "classes": [12]}]'
```

### How many images a period has

`monitoreo count` gives, for each year (`--step annual`, the default), month or 16 days, the images over the region,
the valid observations per pixel after the pixel filters and the fraction of the region with data (see
[Concepts](Concepts#per-pixel-filters)), to choose the period of a series or a trend. The months of Landsat 5 in the
valley of Ordesa in the 1990s:

```bash
monitoreo count NDVI --sensor Landsat --region '{"bbox": [-0.10, 42.64, -0.03, 42.68]}' --start 1990-01-01 \
  --end 1999-12-31 --step monthly --csv landsat5_months.csv
```

## Map as GeoTIFF

The median of the Sentinel-2 NDVI of summer 2023 in a circle of 1.5 km radius in Sierra Nevada, at the resolution of
the data (10 m):

```bash
monitoreo image NDVI --sensor Sentinel-2 --region '{"point": [-3.42, 37.13], "buffer": 1500}' \
    --start 2023-06-01 --end 2023-08-31 --out ndvi_summer.tif
```

```
ndvi_summer.tif: NDVI Sentinel-2 | 2023-06-01 / 2023-08-31 (median) | 300 x 301 pixels of 10 m | 19 images | p1-p99 <min> to <max> [unitless]
```

Options: `--metric` (`median` by default), `--temporal` and `--interannual` (the metric of each year and then across
years, see [Concepts](Concepts#maps-aggregation-over-time)), `--resolution` (pixel in metres; by default that of the
data, 1 to 10 km in a [large area](Concepts#large-areas)), `--out` and `--rgb` (below), and the colours of its
preview, its README and its QGIS style (`p1-p99` in the line printed), `--percentiles`, `--vmin` and `--vmax`
([The colours of the maps](#the-colours-of-the-maps)). It is
`download_image` of the [Python package](Python-package#7-download-a-map-as-geotiff): for small regions; large ones are
better exported to Google Drive. The grid is in the UTM zone of the centre of the region or, if the region spans more
than 40° of longitude, in EPSG:6933, of equal area (see
[Concepts](Concepts#projection-of-the-computations)).

The fixed layers take no `--start` or `--end`: the topographic wetness index over the park, and the biomes of a
province. The GeoTIFF of a categorical layer (`ECOREGION`, `BIOME`) has the **codes of the classes** in its band (on
pixels more than twice as big as its pixel of 1 km, the majority class), and the line printed says how many classes
the file has and the first ten; its README and its metadata (`classes`) give the name of each code:

```bash
monitoreo image TWI --sensor "MERIT Hydro" --region '{"wdpa_id": 389011}' --out twi.tif
monitoreo image BIOME --sensor RESOLVE --region '{"admin2": 141938}' --out biomes.tif
```

```
biomes.tif: <name> | <width> x <height> pixels of 1000 m | <n> classes: 12 Mediterranean Forests, Woodlands & Scrub; ...
```

**True colour.** `--rgb FILE` writes the true colour of the same images and pixels: a GeoTIFF with the bands `red`,
`green` and `blue` (float32 surface reflectance, NoData −9999), with the same metric (see
[Concepts](Concepts#true-colour-rgb-of-the-images)). With `--out` too, both files are written on the same grid (the map
first); `--rgb` alone writes only the true colour, and without `--out` or `--rgb` the command stops before connecting
to Earth Engine:

```bash
monitoreo image NDVI --sensor Sentinel-2 --region '{"point": [-3.42, 37.13], "buffer": 1500}' \
    --start 2023-06-01 --end 2023-08-31 --out ndvi_summer.tif --rgb ndvi_summer_rgb.tif
```

After the line of the map comes that of the true colour, with the range of its reflectance (the lowest percentile 2
and the highest percentile 98 of the three bands; with `--rgb` without `--out`, those of `--percentiles`):

```
<file>: <name>, true colour | <width> x <height> pixels of <m> m | <n> images | bands red, green, blue | reflectance <min> to <max> (p2-p98)
```

It is `download_rgb` of the [Python package](Python-package#true-colour-of-the-images). Only the variables of
Sentinel-2 and Landsat and the cloud frequency of MODIS have it (`"rgb": true` in `monitoreo info VARIABLE --sensor S`),
with `--metric` `median`, `mean`, `min`, `max` or `pN`; the others end with an `ERROR:` line that says why, before
anything is computed (see [Troubleshooting](Troubleshooting#data)).

## Animation (timelapse)

A GIF (or, with ffmpeg, an MP4; without it, the GIF) of a frame per second (`--fps`) with a frame per year, month, 16 days or day with images (`--step`), each with its
date, the same colours in every frame (from the lowest of the percentiles 1 to the highest of the
percentiles 99 of the frames, `--percentiles`; with `--vmin` and `--vmax`, that range)
and its README (see [Concepts](Concepts#animations-timelapses)). With `--own-colours`, each frame with its own colours
(between the percentiles of its own values; its range, in the column `colours` of the table of frames):

```bash
monitoreo timelapse NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2001-01-01 --end 2024-12-31 \
  --out ndvi.gif
monitoreo timelapse NDSI --sensor Sentinel-2 --region '{"wdpa_id": 389011}' --start 2019-01-01 --end 2024-12-31 \
  --step monthly --fps 2 --out ndsi.mp4
monitoreo timelapse NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2001-01-01 --end 2024-12-31 \
  --own-colours --out ndvi_own_colours.gif
```

## Figure of a map

For a report or a paper (PNG, PDF or SVG; see [Concepts](Concepts#figures-of-the-maps)):

```bash
monitoreo figure NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2023-06-01 --end 2023-08-31 --out ndvi.pdf
```

Earth Engine takes from a few seconds to some minutes to draw the map: a line says that it is doing it.

## The colours of the maps

The colour ramp of `image`, `figure` and `timelapse` is stretched between the percentiles 1 and 99 of the values of the
map over the region (in an animation, from the lowest to the highest of those of all the frames, one ramp; see
[Concepts](Concepts#map-colours)), and the line printed says the range and how it was computed. `--percentiles LOW
HIGH` gives others, and `--vmin` and `--vmax`, the values of the first and of the last colour (with only one of them,
the other end comes from its percentile); `--own-colours`, each frame of `timelapse` with its own ramp:

```bash
monitoreo figure NDVI --sensor Sentinel-2 --region '{"wdpa_id": 389011}' --start 2023-06-01 --end 2023-08-31 \
  --percentiles 2 98 --out ndvi_p2_p98.png
monitoreo image SCF --sensor Modis --region '{"wdpa_id": 389011}' --start 2021-10-01 --end 2022-05-31 \
  --metric mean --vmin 0 --vmax 100 --out scf.tif      # the SCF on its whole scale, 0 to 100 %
```

## Statistics of a map by polygon

`monitoreo stats` gives the statistics of the map of a variable (with the same options as `image`) over each feature of
the region: `--stats`, separated by commas, any of `mean`, `median`, `min`, `max`, `std`, `cv` (coefficient of
variation, in %) and `pN`; by default `mean,std,cv,min,p5,p50,p95,max` (with `--zones`, also `p25` and `p75`). Also of
the fixed layers, without dates:

```bash
# how much the annual precipitation changes from year to year (CV between years, in %), over the park
monitoreo stats PRECIP --sensor TerraClimate --region '{"wdpa_id": 389011}' --start 2001-01-01 --end 2020-12-31 \
    --metric sum --temporal annual --interannual cv --stats mean,median,p90
monitoreo stats ELEVATION --sensor Copernicus --region '{"wdpa_id": 389011}'
monitoreo stats TWI --sensor "MERIT Hydro" --region '{"wdpa_id": 389011}'
```

A categorical layer (`ECOREGION`, `BIOME`) has class codes, not quantities: its statistic is the **majority class**
(`--stats mode`, the default, and `count`, the pixels), with its code and name (`mode_label`); any other is an error
that says to use `monitoreo areas` for the area of each class:

```bash
monitoreo stats BIOME --sensor RESOLVE --region '{"wdpa_id": 389011}'
```

It is `region_stats` of the [Python package](Python-package#6-statistics-of-a-map-by-polygon).

## Area by class

The hectares and % of each class over each feature (see [Concepts](Concepts#area-by-class)):

```bash
monitoreo areas --region '{"wdpa_id": 389011}' --landcover CORINE --year 2018 --csv corine.csv --png corine.png
monitoreo areas --region '{"wdpa_id": 389011}' --landcover CORINE --year 2006 --other-year 2018 --png sankey.png
monitoreo areas ELEVATION --sensor Copernicus --region '{"wdpa_id": 389011}' --breaks 1500,2000,2500,3000
monitoreo areas NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2001-01-01 --end 2024-12-31 --trend
monitoreo areas ECOREGION --sensor RESOLVE --region '{"wdpa_id": 389011}' --csv ecoregions.csv --png ecoregions.png
monitoreo areas NDWI --sensor Sentinel-2 --region '{"bbox": [-4.23, 36.84, -4.14, 36.93]}' --start 2018-01-01 \
  --end 2026-12-31 --season 09-01 09-30 --breaks 0 --step annual --csv water.csv --png water.png
```

The last one is through time: with `--breaks` and `--step` (`annual`, `monthly` or `16-day`), the hectares of each class in
each step, here the water of a reservoir each September, and its first, lowest, highest and last step, with the trend if they are 10 years or more (see
[Concepts](Concepts#area-by-class-through-time)). Without `--step`, those of the whole period. `--step` with a land cover map or
a categorical layer is an error. A line under the table says why a step has no hectares («2012: no images in the season;
--landsat7-fill may fill it»).

The breaks are separated by commas (`--breaks 0,0.05,0.1`) or by spaces (`--breaks 0 0.05 0.1`), not by both. With decimal
commas, by semicolons and in quotes (`--breaks "0;0,05;0,1"`).

The break 0 of the NDWI is for open water. For flooded crops, use the LSWI in the weeks of the flooding (see
[the flooding of the paddies](Concepts#the-flooding-of-the-paddies)).

With `--trend`, a line under the table says how many hectares chance alone would give (5 % of those tested with `--alpha 0.05`, half in
each direction). `--fdr 0.1`, instead of `--alpha`, takes the trends significant at that false discovery rate, and the line says how
many of their hectares are expected to be false (see [Concepts](Concepts#hectares-expected-by-chance-in-the-trend)).

With a categorical layer (`ECOREGION` or `BIOME`, sensor `RESOLVE`) and without `--breaks` or `--trend`, its own
classes with area in the region, each with its colour in the chart: the ecoregions with their biome (`group_label` in
the table; `group` and `group_label` in the CSV). `--breaks` or `--trend` with it are an error: its classes are its own.

## Gradients: elevation bands and profiles

See [Concepts](Concepts#gradients-elevation-bands-and-profiles).

```bash
monitoreo stats NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2023-06-01 --end 2023-08-31 \
  --stats p25,p50,p75 --zones '{"variable": "ELEVATION", "sensor": "Copernicus", "breaks": [1500, 2000, 2500, 3000]}' \
  --csv bands.csv --png bands.png
monitoreo transect LST --sensor Modis --line '[[-3.60, 37.15], [-3.45, 37.10], [-3.39, 37.06]]' \
  --start 2023-07-01 --end 2023-08-31 --png profile.png
```

The bands can also be those of the topographic wetness index
(`--zones '{"variable": "TWI", "sensor": "MERIT Hydro", "breaks": [8, 12]}'`) or, without `breaks`, the **classes of a
categorical layer**: the NDVI of each biome of Spain, a row per biome with pixels in each feature (`zone`, its code, and
`zone_label`, its code and name; with `"classes"`, only those). A categorical layer as the variable gives the majority
class of each zone, without a chart. `transect` does not take a categorical layer (the mean of class codes is no
class):

```bash
monitoreo stats NDVI --sensor Modis --region '{"country": "ESP"}' --start 2023-06-01 --end 2023-08-31 \
  --stats p25,p50,p75 --zones '{"variable": "BIOME", "sensor": "RESOLVE"}' --csv biomes.csv --png biomes.png
```

Or the broad **land covers of a land cover map** of a year (`monitoreo landcover` lists them; with `"classes"`, only
those). The zones without pixels (outside the region, or left out by `--where` or the pixel filters) are not in the table: a
line under it says how many and which. The bands of `breaks` without pixels are in the CSV and in `--json`:

```bash
monitoreo stats LST --sensor Modis --region '{"bbox": [-3.75, 37.05, -3.5, 37.3]}' --start 2021-06-01 --end 2021-08-31 \
  --zones '{"landcover": "CORINE", "year": 2018, "classes": ["built", "cropland"]}' --csv covers.csv --png covers.png
```

## Trends and comparison of periods

The trend of the annual mean land surface temperature of Doñana from 2005 to 2024:

```bash
monitoreo trend LST --sensor Modis --region '{"wdpa_id": 389012}' --start 2005-01-01 --end 2024-12-31
```

```
region  key  label  n   tau      z       p_value  significant  slope   intercept
Doñana  all  year   20  0.06316  0.3893  0.697    False        0.0252  32.92

LST Modis | 2005-01-01 / 2024-12-31 | trends of the annual mean, spatial mean | scale 1000 m | slope in [ºC] / year
```

+0.025 ºC per year, but not significant (p = 0.70). By month, with a chart:

```bash
monitoreo trend NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2005-01-01 --end 2024-12-31 \
    --step monthly --csv trends.csv --png trends.png
```

The table also gives `p_ar1`, the p-value corrected if each year depends on the one before (MK-AR1), and `phi`, how much it does; a
warning says which trends stop being significant. `--test mk-ar1` (also in `areas --trend`) makes that correction the test.
`--test hamed-rao` and `--test tfpw` (columns `n_ratio` or `r1`) give more false trends with few years (see [Concepts](Concepts#autocorrelated-yearly-values-mk-ar1-hamed-rao-and-tfpw)).

With the annual step, it also gives the trend with the other metric of each year, the median if you asked for the mean or the reverse (`slope_other`,
`p_other`), and a warning if the sign or the significance changes. `--no-check-metric` does not compute it; `--check-metric` also does for the climate and the data given by their ID (see [Concepts](Concepts#does-the-trend-depend-on-the-metric-of-each-year)).

With 20 years with data or more, the table also says whether the trend changes within the period, e.g. a rise that stopped years ago:
`change_year`, and the slope and its p-value until then and since then (`slope_since`, `p_since`), with a warning in words (see [Concepts](Concepts#does-the-trend-change-within-the-period)).

In a salt marsh, `--tide m2` (also in `series`, with `--step annual`) takes the cycle of the tide out of the yearly values of
Sentinel-2 or Landsat, if the images show it, and says what it did (see [Concepts](Concepts#tides)). Here, the marshes of Santoña:

```bash
monitoreo trend WAVI --sensor Sentinel-2 --region '{"wdpa_id": 555523129}' --start 2017-07-01 --end 2026-09-30 --season 07-01 09-30 \
    --where '[{"landcover": "CORINE", "year": 2018, "classes": [421, 423]}]' --tide m2 --csv marsh.csv
```

Does the trend depend on the elevation, or on the land cover? With `--zones` (as in `monitoreo stats`), a trend per zone and a
second table with the trend of the yearly difference between each pair, also in `melt_differences.csv` (see
[Concepts](Concepts#trends-by-zones-does-the-trend-depend-on-the-elevation)):

```bash
monitoreo trend SMOD --sensor Modis --region '{"wdpa_id": 196014}' --start 2000-10-01 --end 2026-06-30 --season 10-01 06-30 \
    --metric melt --zones '{"variable": "ELEVATION", "sensor": "Copernicus", "breaks": [2000, 2400]}' --csv melt.csv
```

`monitoreo anomalies` gives the [standardized anomalies](Concepts#standardized-anomalies) of each step and their
episodes. It prints the last 10 steps of each region, with their z and p_value, also when there is no episode; all of them
go to the `--csv`:

```bash
monitoreo anomalies NDVI --sensor Modis --region '{"wdpa_id": 555700945}' --start 2001-01-01 --end 2024-12-31 --step annual --season 06-01 09-30 --reference 2001-01-01 2015-12-31 --csv anomalies.csv
```

Compare 2020-2024 with 2005-2009, month by month:

```bash
monitoreo compare NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2005-01-01 --end 2009-12-31 \
    --other-start 2020-01-01 --other-end 2024-12-31 --step monthly --csv comparison.csv --png comparison.png
```

The same on each pixel, as GeoTIFFs: `trend-map` (bands slope, tau, z, p_value, intercept and n; `--part 7` with
`--step monthly` for July, `--alpha 0.05` to keep only the significant pixels, or `--fdr 0.1` for those significant at
a false discovery rate of 0.1 over the pixels of the region; `--min-years 12` for the years with data that each pixel needs,
8 by default in a long period: see
[Concepts](Concepts#false-discovery-rate-of-the-trend-maps)) and `compare-map` (bands difference,
reference and other; with `--z`, the standardized anomaly of the other period against the years of the reference,
and with `--z --fdr 0.05` only the pixels whose difference is significant at that false discovery rate, from the band
p_value of a t test of Student; with `--z --detrend`, against the line of the reference years instead of their
mean: see [Concepts](Concepts#comparison-of-two-periods)). If no pixel is significant, the command writes the file, warns
and gives the smallest q (or p) that would keep any: see
[Concepts](Concepts#when-no-pixel-is-significant). Everything that writes a GeoTIFF needs GDAL, and without it says so
before computing:

```bash
monitoreo trend-map NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2001-01-01 --end 2024-12-31 \
    --season 06-01 09-30 --alpha 0.05 --out ndvi_trend.tif
monitoreo compare-map NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2005-01-01 --end 2009-12-31 \
    --other-start 2020-01-01 --other-end 2024-12-31 --out ndvi_difference.tif
# the mean of the annual totals of each period, and their difference
monitoreo compare-map ET --sensor Modis --region '{"effis_id": 55350}' --start 2016-01-01 --end 2020-12-31 \
    --other-start 2022-01-01 --other-end 2025-12-31 --step annual --metric sum --out et_difference.tif
```

`compare` and `compare-map` also take each period in one option, as `anomalies` takes its reference: `--reference` (instead
of `--start` and `--end`) and `--other` (instead of `--other-start` and `--other-end`), with two dates or two years:
`--reference 2005 2009 --other 2020 2024`, and `--other 2024 2024` for a single year.

`compare-map` takes `--step annual` as `compare` does: the metric of each year and then the mean of the years (the same
as `--temporal annual`). The steps `monthly` and `16-day` give a row for each part of the year in `compare`, which one
map cannot have: the error says what to give instead (`--temporal monthly`, or a `--season`).

Every command with dates takes `--season MM-DD MM-DD`: only those days of each year (e.g. `06-01 09-30`, the summer,
or `12-01 02-28`, a winter across the new year).

## Burn severity of a fire

The fire of August 2023 in Teide National Park, with the dNBR of Sentinel-2: a period before the fire (`--start`,
`--end`) and another after it (`--other-start`, `--other-end`), see [Concepts](Concepts#burn-severity-dnbr):

```bash
monitoreo burn --region '{"wdpa_id": 389013}' --start 2023-05-15 --end 2023-08-14 \
    --other-start 2023-09-15 --other-end 2023-11-30 --csv severity.csv
```

```
region    class  label                    dnbr_min  dnbr_max  ha       no_data_ha  no_data_percent
El Teide  -2     Enhanced regrowth, high            -0.25     3.0      1.4         0.0
El Teide  -1     Enhanced regrowth, low   -0.25     -0.1      602.9    1.4         0.0
El Teide  0      Unburned                 -0.1      0.1       17416.7  1.4         0.0
El Teide  1      Low severity             0.1       0.27      422.6    1.4         0.0
El Teide  2      Moderate-low severity    0.27      0.44      307.6    1.4         0.0
El Teide  3      Moderate-high severity   0.44      0.66      73.0     1.4         0.0
El Teide  4      High severity            0.66                0.1      1.4         0.0

El Teide: burned area (dNBR >= 0.1) 803.3 ha
El Teide: without data 1.4 ha of 18,827.2 ha (less than 0.1%)

Burn severity (dNBR, USGS) Sentinel-2 (median) | before 2023-05-15 / 2023-08-14, after 2023-09-15 / 2023-11-30 | pixels of 20 m | CSV severity.csv | README severity.README.txt
```

`no_data_ha` and `no_data_percent` are the hectares of the region without data in one of the two periods, the same in all its rows,
and the line `without data` sums them up. The hectares of the classes are only those of the rest: from 5 % without data there is a
warning ([Concepts](Concepts#burn-severity-dnbr)).

`--season MM-DD MM-DD` takes only those days of each year in both periods, and `--water qa` the water flagged in
each image instead of the permanent water.

The hectares of each class of the USGS and the burned area (dNBR ≥ 0.1) of each region, as in the
[Python package](Python-package#burn-severity). With `--out severity.tif`, also the GeoTIFF, with the bands `dnbr`,
`severity` (class −2 to 4), `nbr_before` and `nbr_after`. With `--index RBR`, the Relativized Burn Ratio, continuous and
without classes (see [Concepts](Concepts#rbr-relativized-burn-ratio)): its mean, median, percentiles 10 and 90, minimum,
maximum and hectares with data, and a GeoTIFF with the bands `rbr`, `dnbr`, `nbr_before` and `nbr_after`:

```bash
monitoreo burn --region '{"wdpa_id": 389013}' --start 2023-05-15 --end 2023-08-14 \
    --other-start 2023-09-15 --other-end 2023-11-30 --index RBR --out rbr.tif
```

With `--index RdNBR`, the relative dNBR of Miller and Thode (2007), with the severity classes of the article (see
[Concepts](Concepts#rdnbr-relative-dnbr-miller-and-thode-2007)): the hectares of each class (`class` 0 to 3, `label`,
`rdnbr_min`, `rdnbr_max`, `ha`), the changed area (RdNBR ≥ 0.069) of each region, the statistics of the RdNBR (mean,
median, percentiles 10 and 90, minimum, maximum and hectares with data), the CSV of the classes and a GeoTIFF with the
bands `rdnbr`, `severity` (class 0 to 3), `dnbr`, `nbr_before` and `nbr_after`. Its classes were calibrated one year
after the fire: give a period after about one year after the fire, in the same time of the year as the period before:

```bash
monitoreo burn --region '{"wdpa_id": 389013}' --start 2023-05-15 --end 2023-08-14 \
    --other-start 2024-05-15 --other-end 2024-08-14 --index RdNBR --csv rdnbr.csv --out rdnbr.tif
```

The RdNBR is also computed with MODIS (`--sensor Modis`, 500 m, only with `--index RdNBR`): the daily surface
reflectance of Terra (`MODIS/061/MOD09GA`, since 2000, the default) or, with `--collection MODIS/061/MYD09GA`, of Aqua
(since July 2002). Its classes are approximate (a pixel of 500 m mixes burned and unburned land), for large fires:

```bash
monitoreo burn --region '{"wdpa_id": 389013}' --start 2023-05-15 --end 2023-08-14 \
    --other-start 2024-05-15 --other-end 2024-08-14 --index RdNBR --sensor Modis --collection MODIS/061/MYD09GA
```

Options: `--index` (`dNBR` by default, `RBR` or `RdNBR`), `--sensor` (`Sentinel-2`, 20 m since 2017, by default;
`Landsat`, 30 m since 1984, for older fires; `Modis`, 500 m since 2000, only with `--index RdNBR`),
`--collection` (only with `--index RdNBR` and `--sensor Modis`: `MODIS/061/MOD09GA`, Terra, by default, or
`MODIS/061/MYD09GA`, Aqua),
`--metric` (`median` by default), `--resolution` (pixel in metres), `--where` (only the pixels that pass conditions,
computed over the period before the fire; see [Concepts](Concepts#filtering-the-study-area)), `--csv` and `--out`.

With `--perimeter`, also the **perimeter of the burned area** in a file of polygons (`.gpkg`, `.geojson` or `.shp`),
with its hectares on the screen, to use it as the region of another analysis (see
[Concepts](Concepts#perimeter-of-the-burned-area)). `--burned-min` is the value of the index from which a pixel is
burned (by default, dNBR 0.1 or RdNBR 0.069; needed with `--index RBR`) and `--min-ha`, the smallest burned patch and
unburned island (1 ha by default):

```bash
monitoreo burn --region '{"wdpa_id": 389013}' --start 2023-05-15 --end 2023-08-14 \
    --other-start 2023-09-15 --other-end 2023-11-30 --perimeter perimeter.gpkg --min-ha 2
monitoreo series NDVI --sensor Sentinel-2 --region '{"file": "perimeter.gpkg", "name_field": "region"}' \
    --start 2023-09-01 --end 2025-08-31
```

Over a large region, `--largest` or `--seed LON LAT` (a point in the fire) keep in the perimeter only the patch of
the fire, and `--offset-region` subtracts from the dNBR the median dNBR of unburned land near the fire, before the
classes, the RBR and the RdNBR (see [Concepts](Concepts#offset-of-the-dnbr)):

```bash
monitoreo burn --sensor Landsat --region '{"bbox": [-3.60, 36.88, -3.36, 37.06]}' --start 2005-06-01 \
    --end 2005-09-15 --other-start 2005-10-01 --other-end 2005-11-30 --perimeter lanjaron.gpkg \
    --seed -3.486 36.977 --offset-region '{"file": "ring.geojson"}'
```

## Recovery after a disturbance

`monitoreo recovery` measures how much a variable changed with a disturbance and how it recovers (Marcos et al., 2023),
over the affected area and, with a control, over the difference affected − control; `monitoreo recovery-map`, on each
pixel; and `monitoreo ring` writes the control ring around the affected area (see
[Concepts](Concepts#recovery-after-a-disturbance)). The fire of Lanjarón of 2005, with its perimeter as the region and
its control ring:

```bash
monitoreo recovery NDVI --sensor Landsat --region '{"file": "lanjaron_2005.gpkg"}' --start 1995-01-01 \
    --end 2025-12-31 --event 2005-09-22 --reference-years 10 --ring --csv recovery.csv --png recovery.png
monitoreo ring --region '{"file": "lanjaron_2005.gpkg"}' --out lanjaron_control.gpkg
monitoreo recovery-map NDVI --sensor Landsat --region '{"file": "lanjaron_2005.gpkg"}' --start 1999-01-01 \
    --end 2025-12-31 --event 2005-09-22 --season 07-01 09-30 --out recovery.tif
```

Without `--ring`, the control is another polygon of the region (`--affected` and `--control`, their names), and
several pairs go in `--pairs`. `--ring-gap`, `--ring-width`, `--ring-exclude`, `--ring-within` and `--ring-match`
change the ring, which `monitoreo series --ring` also gives. `--ring-exclude effis` leaves out the other burnt areas of EFFIS in the
ring, when the region is one of them (`{"effis_id": 55350}`), or give their IDs: `--ring-exclude '{"effis_id": [203085]}'`
(see [Concepts](Concepts#the-control-ring)). `recovery` and `recovery-map` also take data of Earth
Engine by its ID (`--collection`, `--band`..., see below). `--direction decrease` (or `increase`) gives the direction of
the change when it is known, instead of that of the first year after the event, which a winter with snow can turn
(see [Concepts](Concepts#recovery-after-a-disturbance)).

## The change of each pixel (LandTrendr)

`monitoreo breaks-map` maps when each pixel changed and how much, with LandTrendr, from one value a year of the season
given (see [Concepts](Concepts#the-greatest-change-of-each-pixel-landtrendr)). The abrupt losses of water
content of a wood, of three years at most:

```bash
monitoreo breaks-map LSWI --sensor Landsat --region '{"file": "wood.gpkg"}' --start 1985-01-01 --end 2025-12-31 \
    --season 07-01 08-31 --min-magnitude 0.05 --max-duration 3 --out changes.tif
```

It prints the hectares, the years with most of them (such as `2011-2013` where the images have a gap) and the abrupt
changes apart from the gradual ones. `--sort fastest` or `newest` takes another change of the pixels with several,
`--change-years 2012 2020` only those that start in those years, and `--direction increase` the gains. A year such as
`≤ 1986` has only changes that leave from the first year with data: nobody saw their start, and a warning says so when
they are more than 20 % of the area with a change (see
[Concepts](Concepts#the-greatest-change-of-each-pixel-landtrendr)).

## Other Earth Engine data, by its ID

`series`, `image`, `trend` and `compare` also compute any image or collection of images of Earth Engine by its ID,
instead of a variable of the catalog (see [Concepts](Concepts#earth-engine-data-by-its-id)): without `VARIABLE` and
`--sensor`, with `--collection ID` (images with dates) or, in `image`, `--image ID` (a fixed image, or a collection of
tiles without dates), and `--band` (one band, or several separated by commas with `--band-reducer`, below); if needed,
`--band-scale`, `--band-offset` and `--unit` (in UDUNITS), and in `image` with `--image` and one band, `--terrain
slope` or `aspect` (in degrees: its unit is `degree`, so give no `--unit`, or `--unit degree`). `stats`, `areas`,
`figure` and `transect` take them too. Either a variable with `--sensor`, or an ID with `--band` (`--collection` or
`--image`, not both): if not, the command stops before Earth Engine, with an `error:` line that says what
is missing; an ID given as `VARIABLE`, also with `--sensor`, too (`monitoreo info ID` says to use `monitoreo asset
ID`), and bands that cannot be combined (several without `--band-reducer`, `--band-reducer` with only one, a band given
twice or `--terrain` with several), in the same words as in Python. The mistakes in the
data (an ID that this account cannot read, an image or a collection of tiles without dates given with `--collection`, a
unit that is not UDUNITS) end with an `ERROR:` line; when the data have to be given as an image, it adds how (in
`image`, `--image ID` instead of `--collection`; in `series`, `trend` and `compare`, `monitoreo image --image ID --band
B`, which gives its GeoTIFF).

First, what the ID is: `monitoreo asset` prints `describe_asset` as JSON (whether it is an image or a collection, so
`--collection` or `--image`, its bands with their unit, scale and pixel, its dates, its licence and how to cite it). It
reads the metadata in Earth Engine, without computing, with the shared account or your project, like the commands that
compute:

```bash
monitoreo asset IDAHO_EPSCOR/TERRACLIMATE
```

The annual precipitation of TerraClimate (the sum of the precipitation of the 12 months of each year: its unit is `mm
month-1`, and that of the sum, `mm`) and its trend, in Sierra Nevada National Park:

```bash
monitoreo series --collection IDAHO_EPSCOR/TERRACLIMATE --band pr --unit "mm month-1" \
    --region '{"wdpa_id": 389011}' --start 1991-01-01 --end 2020-12-31 --step annual --metric sum \
    --csv precip.csv --png precip.png
monitoreo trend --collection IDAHO_EPSCOR/TERRACLIMATE --band pr --unit "mm month-1" \
    --region '{"wdpa_id": 389011}' --start 1991-01-01 --end 2020-12-31 --metric sum
```

The annual mean temperature of WorldClim (1960-1990), a fixed image stored in tenths of a degree, as GeoTIFF:

```bash
monitoreo image --image WORLDCLIM/V1/BIO --band bio01 --band-scale 0.1 --unit degC \
    --region '{"wdpa_id": 389011}' --out bio01.tif
```

**Several bands into one value.** With several bands in `--band`, separated by commas, `--band-reducer sum` or `mean`
combines them into one value on each pixel: their sum or their mean (see
[Concepts](Concepts#several-bands-their-sum-or-their-mean)). Each band is multiplied by `--band-scale` and
`--band-offset` is added to it, and then they are combined, only on the pixels with data in all of them and on the
pixels of the first one; with a collection, only its images with all the bands count. `--unit` is that of each band,
and so that of their sum or mean: a sum of bands is not turned from a rate into a total (the metric `sum` over time
is). The potential evapotranspiration of TerraClimate, the actual one (`aet`) plus the climatic water deficit (`def`),
stored in tenths of mm, and its total of each year (the metric `sum`, in mm); and the mean of the maximum temperature of
the warmest month and the minimum of the coldest one of WorldClim:

```bash
monitoreo series --collection IDAHO_EPSCOR/TERRACLIMATE --band aet,def --band-reducer sum --band-scale 0.1 \
    --unit "mm month-1" --region '{"wdpa_id": 389011}' --start 1991-01-01 --end 2020-12-31 --step annual --metric sum
monitoreo stats --image WORLDCLIM/V1/BIO --band bio05,bio06 --band-reducer mean --band-scale 0.1 --unit degC \
    --region '{"wdpa_id": 389011}'
```

The results name the reducer and the bands (*IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*), their files too
(`TERRACLIMATE_sum_aet_def`; with more than three bands, the reducer, how many and the first and the last, as
`sum12_jan-dec`), and their README says *the sum of the bands aet and def on each pixel; values × 0.1 + 0 (each band,
before the sum)*. `--band aet,def` without `--band-reducer` stops before Earth Engine:

```
monitoreo series: error: IDAHO_EPSCOR/TERRACLIMATE: give band_reducer, 'sum' or 'mean', to combine its 2 bands (aet, def) into one value on each pixel
```

**GEE Community Catalog.** `monitoreo community` lists its datasets from the copy of its index that comes with the
package, without Earth Engine ([Concepts](Concepts#gee-community-catalog)): without `--theme`, `--text` or `--kind`, a
table of its themes, with how many datasets each one has (`--lang es`, their names in Spanish); with them, a table with
the ID, the type and the title of each dataset of that theme (its name in English or in Spanish, or part of it), with
those words in its title, ID, provider or tags, or of that kind (`--kind image` or `image_collection`). All of them, or
at most `--limit`:

```bash
monitoreo community
monitoreo community --theme "Elevation and Bathymetry"
monitoreo community --text fabdem
```

```
id                                    type              title
projects/sat-io/open-datasets/FABDEM  image_collection  FABDEM (Forest And Buildings removed Copernicus 30m DEM)
```

FABDEM is a collection of tiles without dates (`monitoreo asset projects/sat-io/open-datasets/FABDEM` says so): it goes
in `--image`. The elevation of the ground (without trees or buildings) and its slope, in a circle of 1.5 km:

```bash
monitoreo image --image projects/sat-io/open-datasets/FABDEM --band b1 --unit m \
    --region '{"point": [-3.42, 37.13], "buffer": 1500}' --out fabdem.tif
monitoreo image --image projects/sat-io/open-datasets/FABDEM --band b1 --terrain slope \
    --region '{"point": [-3.42, 37.13], "buffer": 1500}' --out fabdem_slope.tif
```

The slope is in degrees (unit `degree`), whatever the unit of the band: without `--unit`, or with `--unit degree`;
`--unit m` is an error.

`monitoreo list --theme community` (or `earth_engine`) has no variables of the catalog: it says which commands and
options compute those data (`monitoreo community`, `monitoreo asset`, `--collection`, `--image`, `--band` and
`--band-reducer`).

`--rgb` and `burn` are only for the variables of the catalog (in `burn`, `--collection` only chooses that of MODIS of
the RdNBR: Terra or Aqua). The errors (an ID that this account cannot read, an image
given with `--collection`, no `--band`, several bands without `--band-reducer`, a unit that is not UDUNITS) are explained in
[Troubleshooting](Troubleshooting#data).


Search the Earth Engine data catalog by words in English, dates and area, without Earth Engine (see [Concepts](Concepts#searching-the-earth-engine-data-catalog)).
`--bbox` is west, south, east and north in degrees: four numbers, or `--bbox=W,S,E,N` with commas:

```bash
monitoreo datasets soil moisture --start 2020-01-01 --bbox -3.6 36.9 -2.6 37.3 --limit 5
```

## Download variables with a recipe

With a YAML recipe (see [Python package](Python-package#12-several-variables-for-a-model-recipes)) and the study area,
as a vector file or as a region:

```bash
monitoreo download recipe.yaml --area area.gpkg --out variables --dry-run     # only the plan
monitoreo download recipe.yaml --area area.gpkg --out variables               # download
monitoreo download recipe.yaml --area '{"wdpa_id": 389011}' --out variables --only study
```

Options: `--layer` (layer of the file), `--only study|ecoregion`, `--overwrite`, `--drive` (everything via Google
Drive), `--drive-dir` (local folder of Google Drive), `--no-wait` (do not wait for the exports: they are imported when
the command is repeated), `--tile` and `--workers`.

## Parameters of an analysis

Each command that writes files writes the parameters of its analysis next to them, `<file>.parameters.json`, the JSON
that every tool reads ([Concepts](Concepts#parameters-of-an-analysis)). `monitoreo parameters` says what of them can
be applied, without computing; `monitoreo run` computes them again (edit the file to change one):

```bash
monitoreo parameters ndvi.parameters.json            # the analysis and its parameters; what cannot be applied, as warnings
monitoreo run ndvi.parameters.json --out ndvi_again  # ndvi_again.csv, ndvi_again.png...
```

## Tables as JSON (`--json`)

The commands that print tables (`list`, `classes`, `parks`, `units`, `seas`, `burnt`, `datasets`, `community`,
`landcover`, `projects`, `series`, `count`, `trend`, `compare`, `stats`, `areas`, `transect`, `timelapse`, `anomalies`,
`recovery`, `burn` and `run`) take `--json`: their tables go to the standard output as JSON, `{"rows": [...]}` (and the
other tables of the command by name: `episodes` of `anomalies`, `classes` and `stats` of `burn`, `maps` and `classes`
of `landcover`, `pre_fit`, `gaps`, `placebo`, `ring` and `control_change` of `recovery`), each row with the columns of the table and the values as computed (unrounded; NaN as `null`), and the
rest of what the command says (notes, files written, warnings) goes to the standard error. To use them in a script or
with `jq`:

```bash
monitoreo series NDVI --sensor Sentinel-2 --region '{"wdpa_id": 555513}' --start 2020-01-01 --end 2020-12-31 --json | jq '.rows[] | [.date, .value]'
monitoreo anomalies NDVI --sensor Modis --region '{"wdpa_id": 555513}' --start 2010-01-01 --end 2024-12-31 --json > anomalies.json
```

The commands that write files (`image`, `trend-map`, `compare-map`, `figure`, `recovery-map` and `ring`) take
`--json` too: `{"files": [...]}`, each file written with what it is, its README, its parameters, its range, its
warnings and its references; and the commands with tables add to their JSON the files they write. `anomalies --json`
also has `episode_maps`, the arguments of the map of each episode with `compare-map --z` (and without `--json` it
prints the whole `compare-map` command of the strongest negative one and of the strongest positive one, those of the
greatest intensity, and says if another one has a more extreme step).

```bash
monitoreo image NDVI --sensor Sentinel-2 --region '{"wdpa_id": 555513}' --start 2023-06-01 --end 2023-08-31 --out ndvi.tif --json | jq -r '.files[0].readme'
```

The errors of the arguments (a region that is not one, a date, a metric, a statistic of the region, a variable or a
sensor that is not in the catalog, a reference period of the anomalies that is too short...) stop the command before
it connects to Earth Engine, with their message.

## Topographic correction (Landsat)

In the mountains, `--topographic-correction` corrects the reflectance of the Landsat images for the relief before the
variable is computed, so that the slopes facing the sun and those facing away are compared as if they were lit alike
(see [Topographic correction](Concepts#topographic-correction): when to use it). It works with the commands that
compute a variable (`series`, `image`, `stats`, `figure`, `timelapse`, `transect`, `trend`, `compare`, `areas`,
`burn`); not with Sentinel-2, which comes already corrected. The NDVI of Landsat of the summer of 2021 in the
Mulhacén, north and south faces alike:

```bash
monitoreo image NDVI --sensor Landsat --region '{"bbox": [-3.40, 37.03, -3.25, 37.10]}' --start 2021-07-01 \
    --end 2021-09-30 --metric median --out ndvi_mulhacen.tif --topographic-correction
```

## Pixel filters

The clouds, water, snow and aerosols of each image are removed by default (see
[Per-pixel filters](Concepts#per-pixel-filters)). `--no-clouds`, `--no-water`, `--no-snow` and `--no-aerosols` keep
them, in the commands that compute a variable of the catalog (not the data by their ID). A filter that removes what
the variable measures gives a warning (the snow filter with the NDSI); that of water is already off with the NDWI, Chl-a,
NDCI and WAVI, and `--water qa` turns it on. `--water qa|permanent|off` chooses which water the water filter removes: that flagged in each image (`qa`, the
default), the permanent water of the JRC Global Surface Water (`permanent`, the default of `burn`), which keeps the
dark ash of a burned area that the flags take for water, or none (`off`, as `--no-water`); see
[Per-pixel filters](Concepts#per-pixel-filters). The NDSI of the Sierra Nevada National Park, with its snow:

```bash
monitoreo series NDSI --sensor Sentinel-2 --region '{"wdpa_id": 389011}' --start 2023-01-01 --end 2023-06-30 \
    --step monthly --no-snow
```

## Snow by its NDSI (Sentinel-2 and Landsat)

`--snow-ndsi 0.4`, with the snow filter on, also removes from each image the pixels whose NDSI (green, SWIR1) is 0.4
or more: the patches of snow that the quality band misses, which raise the standard deviation or the minimum of a
moisture index in the mountains (see [Per-pixel filters](Concepts#per-pixel-filters)). It works with the same commands
as `--topographic-correction`, for the variables of Sentinel-2 and Landsat, and not for those that measure water (open
water has a high NDSI too). The standard deviation of the NDMI (`LSWI`) of June to September 2021 in the Mulhacén,
without the snow left in June:

```bash
monitoreo image LSWI --sensor Sentinel-2 --region '{"bbox": [-3.40, 37.03, -3.25, 37.10]}' --start 2021-06-01 \
    --end 2021-09-30 --metric std --out ndmi_sd_mulhacen.tif --snow-ndsi 0.4
```

## Daily NDWI and LSWI of MODIS: the view zenith angle

The NDWI and the LSWI of MODIS are those of the 8-day reflectance (`MOD09A1`); with `--collection MODIS/061/MOD09GA`
(Terra) or `MODIS/061/MYD09GA` (Aqua), those of the daily reflectance, with the filters of its band `state_1km` and
only the pixels seen at a view zenith angle of 40° or less (see
[Daily NDWI and LSWI of MODIS](Concepts#daily-ndwi-and-lswi-of-modis)). `--view-zenith 30` keeps those seen at 30° or
less; `--view-zenith off`, every pixel of the swath. The RdNBR of MODIS (`burn`) and the cloud frequency `CF` of MODIS,
which use the same daily images, take it too (40° by default). The daily NDWI of Terra in the marshes of Doñana in the autumn of
2023, without the water filter, which would remove the flooded pixels:

```bash
monitoreo series NDWI --sensor Modis --collection MODIS/061/MOD09GA --region '{"bbox": [-6.45, 36.85, -6.15, 37.10]}' \
    --start 2023-09-01 --end 2023-12-31 --step daily --view-zenith 30 --no-water
```

## Other commands

```bash
monitoreo projects              # your Google Cloud projects registered in Earth Engine
monitoreo about                 # description and acknowledgements
monitoreo mcp                   # MCP server (see the MCP server page)
monitoreo assistant             # AI assistant, in its own window (see the Assistant page)
monitoreo --version             # the version and the date it was released: 0.3.41 (released 2026-11-13)
```

A mistyped option gives an error with the closest one (`perhaps --region instead of --regoin?`), and a
variable that is not in the catalog, the closest ones, by their name in English or in Spanish (`monitoreo info Clorofila`
suggests `Chl-a`). The output can be cut with `| head`: the command ends without an error on the screen (exit code 141,
that of the commands of the shell).

The commands that compute warn you when they finish if Earth Engine has put the project in restricted mode (with the
shared account, how to use your project; see [Concepts](Concepts#eecus-and-research-eecus)). MonitorEO does not show
the EECUs spent: its count was not that of Earth Engine.
