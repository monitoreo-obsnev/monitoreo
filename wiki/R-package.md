*[Versión en español](R)*

# R package

The R package `monitoreo` calls, with [reticulate](https://rstudio.github.io/reticulate/), the functions of the Python
package: it computes exactly the same as the QGIS plugin and the MCP server. It returns `data.frame`s, GeoTIFF paths
for `terra` and, with [rgee](https://github.com/r-spatial/rgee), Earth Engine images.

The options (regions, periods, metrics, filters) are explained in [Concepts](Concepts). The examples on this page are
real and use the Sierra Nevada National Park (WDPA ID 389011).

## Installation

1. **The Python of MonitorEO.** The simplest is the conda environment of the
   [installation of the Python package](Python-package#installation) (and `earthengine authenticate`, or
   `rgee::ee_Initialize()` if you already use rgee, only to use your Earth Engine account).
2. **The R package**, from GitHub:

   ```r
   install.packages(c("remotes", "reticulate", "ggplot2", "sf", "terra", "leaflet"))
   remotes::install_github("monitoreo-obsnev/monitoreo", subdir = "r/monitoreo")
   ```

   For a specific version (the one cited with its DOI), add `ref = "v0.3.2"`; from a clone of the repository,
   `install.packages("r/monitoreo", repos = NULL, type = "source")`.

3. **Tell R which Python to use**, before loading the package or in `~/.Renviron`:

   ```r
   Sys.setenv(RETICULATE_PYTHON = "/Users/ana/miniforge3/envs/monitoreo/bin/python")
   # Windows: "C:/Users/ana/miniforge3/envs/monitoreo/python.exe"
   ```

   If the environment is of **micromamba**, which has no `conda` command, give R its program too; without it, reticulate says
   *"Unable to find conda binary"* and uses another Python. If that one has monitoreo too, `mo_init()` warns which one computes, and
   with which version:

   ```r
   Sys.setenv(RETICULATE_CONDA = "/Users/ana/.local/bin/micromamba")   # echo $MAMBA_EXE in a terminal gives it
   ```

   If you already use rgee with its own Python, you can install the Python package in it with `mo_install()`.

**Updating**: the Python package, with `mo_install()` or as the [installation of the Python
package](Python-package#installation) says; the R package, repeating `remotes::install_github(...)`.

## 1. Connect

```r
library(monitoreo)
mo_init()                        # without the EE_PROJECT variable: the shared account of MonitorEO
# mo_init("my-ee-project")       # or your account and your project (or mo_init() with EE_PROJECT); mo_init(""): the shared one
p <- mo_projects()               # your Google Cloud projects registered in Earth Engine (after earthengine authenticate)
# mo_init(p$project[1])
```

With the shared account you have your **research EECUs** (100 EECU-h per month, for research only): when they run out,
the shared account does not compute until the next month, and the error says so
([Concepts](Concepts#eecus-and-research-eecus)). MonitorEO does not show the EECUs spent. When Earth Engine puts the
project in restricted mode, `mo_init()` and the functions that compute give a `warning()`. Without
`mo_init()`, a function that computes stops and says to run it first.

`mo_projects(project = NULL)` gives a data.frame of your Google Cloud projects registered in Earth Engine (`project`,
`name`, `registration`: `"noncommercial"` or `"commercial"`), with the attributes `account` (your account) and
`register` (where to register one); `project`, one more to check. It needs no `mo_init()`. Google does not let it list
all your projects, so it gives those it finds (that of `EE_PROJECT` or `earthengine set_project`, those of the Google
Cloud CLI, the `ee-<user>` project that the Earth Engine registration creates, those of BigQuery and, when one of them
has the Resource Manager API enabled, all of them), each one checked in Earth Engine without computing: if yours is
missing, give it anyway ([Earth Engine account](Earth-Engine-account#3-your-project-in-monitoreo)).

When loaded, the package shows the description and the acknowledgements of MonitorEO; `mo_about("en")` gives them in
English.

## 2. Variables and regions

```r
mo_variables(sensor = "Modis", text = "NDVI")[, c("ref", "variable", "sensor", "collection", "resolution_m")]
```

```
  ref variable sensor        collection resolution_m
1  25     NDVI  Modis MODIS/061/MOD13Q1          250
2  26     NDVI  Modis MODIS/061/MYD13Q1          250
```

```r
mo_protected_areas("Doñana")[, c("SITE_ID", "NAME", "DESIG", "IUCN_CAT")]
```

```
    SITE_ID                 NAME                                          DESIG IUCN_CAT
1 555588792               Doñana Zona de Importancia Comunitaria ZIC (ZEPA/ZEC)       IV
2 555595662 Doñana Norte y Oeste Zona de Importancia Comunitaria ZIC (ZEPA/ZEC)       IV
3    389012               Doñana                                Parque Nacional       II
4    349268               Doñana                                 Parque Natural        V
...
```

`mo_variables(theme = "ecosystems")` gives those of a theme; the categorical layers (`"ECOREGION"` and `"BIOME"` of
`"RESOLVE"`) have the columns categorical and n_classes, and `mo_classes()` gives their classes, without Earth Engine
([Concepts](Concepts#ecoregion-and-biome-ecoregions-and-biomes)):

```r
mo_classes("BIOME", lang = "es")               # code, name (in Spanish) and colour of the 15 biomes
mo_classes("ECOREGION", text = "Iberian")      # the ecoregions with that word in their name, with their biome
```

Regions are built with functions:

```r
sn <- mo_wdpa(389011)                          # one or several protected areas: mo_wdpa(c(389011, 389012))
mo_ecoregion(793)                              # ecoregion by ID, or mo_ecoregion(lon = -3.3, lat = 37.1)
mo_biome(12)                                   # RESOLVE biome by its code, or mo_biome(lon = -3.3, lat = 37.1)
mo_biome(12, within = mo_country("ESP"))       # only its part within another region
mo_bbox(-3.6, 36.9, -2.6, 37.3)                # west, south, east, north (and name = "...", its name)
mo_boxes("Casa de Campo" = c(-3.77, 40.405, -3.72, 40.435),   # several rectangles, each with its name
         Coca = c(-4.55, 41.2, -4.5, 41.24))
mo_seas("alboran")                             # oceans and seas by English name, without Earth Engine (MRGID 3324)
alboran <- mo_sea(3324)                        # an ocean or sea by its MRGID, or mo_sea("Alboran Sea")
mo_sea(lon = -2.5, lat = 36)                   # the sea at a point
mo_point(-3.42, 37.13, buffer = 1500)          # circle of 1.5 km
zones <- mo_sf(sf::st_read("zonas.gpkg"), "nombre")   # any sf object of polygons; one series per polygon
```

A whole biome spans continents: give it within another region (`within`) or compute with MODIS or the climate and an
annual step. For the pixels of a biome in a country, better the country with a condition of `where` on the classes of
`"BIOME"` (below) or the zones of `"BIOME"` ([Concepts](Concepts#biomes)).

The [oceans and seas](Concepts#oceans-and-seas) are the 101 sea areas of the International Hydrographic Organization
(IHO), of Marine Regions, the same in every tool. The oceans are what is left of them out of their seas (the North
Atlantic Ocean has neither the North Sea nor the Mediterranean), and the whole Mediterranean is several sea areas, a
vector: `mo_sea(c(3324, 3322, 3363, 3386, 3314, 3351, 3315, 4279, 4280))`. Over the open sea only the chlorophyll-a of
MODIS has data, `mo_time_series(alboran, "Chl-a", "Modis", "2020-01-01", "2020-12-31", step = "monthly")`; the other
variables are of the land (Sentinel-2 and Landsat only see the coastal waters), and their results over a sea carry a
warning. A region of more than 100,000 km² (a country, a biome, most seas) is a [large area](Concepts#large-areas):
it is computed by default on pixels of 1 to 10 km, never finer than those of the data; a `scale` or `resolution` given
is used as given.

Only part of the region: `where`, in every function with a region
([Concepts](Concepts#filtering-the-study-area)):

```r
above <- list(list(variable = "ELEVATION", sensor = "Copernicus", min = 1500))
mo_time_series(sn, "NDVI", "Modis", "2015-01-01", "2024-12-31", step = "annual", where = above)
wet <- list(list(variable = "TWI", sensor = "MERIT Hydro", min = 10))            # the wet valley bottoms
# a categorical layer: the classes kept (classes) or left out (exclude), by their codes
mediterranean <- list(list(variable = "BIOME", sensor = "RESOLVE", classes = list(12)))
mo_map_layer(mo_country("ESP"), "NDVI", "Modis", "2023-06-01", "2023-08-31", where = mediterranean)
```

Without some land covers, or only with some, of a land cover map of a year (`mo_landcover_maps()` lists the maps, their years and the
classes of each map in each land cover; [Concepts](Concepts#land-cover-mask)):

```r
no_water <- list(list(landcover = "CORINE", year = 2018, exclude = c("water", "built")))
mo_time_series(sn, "NDVI", "Sentinel-2", "2018-01-01", "2024-12-31", step = "annual", where = no_water)
only_trees <- list(list(landcover = "CORINE", year = 2018, classes = "trees"))  # the pixels with half or more of it
only_conifers <- list(list(landcover = "CORINE", year = 2018, classes = 312))  # a class of the map, by its code
```

## 3. Time series

```r
ts <- mo_time_series(sn, "NDVI", "Sentinel-2", "2022-01-01", "2023-12-31", step = "monthly")
head(ts, 3)
```

```
        date n_images n_pixels        region     value
1 2022-01-01       30   346520 Sierra Nevada 0.3536522
2 2022-02-01       29   298880 Sierra Nevada 0.4035685
3 2022-03-01       31   224912 Sierra Nevada 0.2237470
```

It is a `data.frame` with `Date` dates and the attributes `title`, `unit` and `scale` (the pixel used, here 50 m).
Without `metric` and `step` (`NULL`), `"mean"` and `"monthly"` (in the maps, `"median"`), but a variable with only one
metric takes it: the mean of SCF and CF, the days of SCD and the melt-out day of SMOD, the latter with `step = "annual"`, as the GPP
and the NPP, with one image per year.

```r
mo_plot(ts)                                    # ggplot2: you can keep adding layers
write.csv(ts, "ndvi.csv", row.names = FALSE)   # or mo_time_series(..., csv = "ndvi.csv")
```

![Chart of mo_plot(): monthly Sentinel-2 NDVI in the Sierra Nevada National Park, 2022-2023](images/r_mo_plot.png)

The attribute `data_source` (or the element, in the results that are lists) says which data the values come from, and
`mo_plot()` writes it under the chart (*Data: COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))*).
If the period begins before the first image of the data, or ends after the last one of data that ended, you get an R
warning (also in the attribute `warnings`); a period that ends before the first image, falls between Landsat 5 and
Landsat 8 or begins after today is an error (see [Concepts](Concepts#the-dates-of-the-data)). `mo_describe("NDVI",
"Sentinel-2")$data_dates` gives the dates of its images:

```r
ts <- mo_time_series(sn, "NDVI", "Sentinel-2", "2016-01-01", "2026-12-31", step = "annual")
# Warning message:
# The images of COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR)) start on 2017-03-28: the period
# asked for begins on 2016-01-01, so its first 15 months have no data.
attr(ts, "data_source")
```

A part of a result keeps these attributes (its title, unit, references, credits, data source...), so `mo_plot()`,
`mo_references()` and `mo_manual()` work on it as on the whole one: `mo_plot(ts[ts$date >= as.Date("2020-01-01"), ])`,
`subset(ts, region == "park")` or `head(ts)`. `data.frame(ts)` drops them.

`mo_plot()` also draws the results of the other analyses, as the charts of Python, with ggplot2 (or base graphics):

| Result | Chart of `mo_plot()` |
|---|---|
| `mo_recovery_metrics()` | The series of each feature, the date of the event (black), the reference interval of the affected area (median ± MAD, grey) and its times tINF, tREF and tEQ (dashed) |
| `mo_anomalies()` | The z of each step (not the value) as bars, below 0 brown and above 0 green (blue and red for a temperature, purple and orange for the ARSL, the ALBEDO and the CF, blue and brown for the chlorophyll of the water), with the lines of ± the threshold; a panel per region |
| `mo_image_count()` | The valid observations per pixel of each step as bars, and the coverage (fraction of the region with data) as a red line on a right axis from 0 to 1; a panel per region |
| `mo_area_by_class()` | The hectares of each class in its colour, with its %, a panel per region; with `other_year`, the 15 largest changes from one class to another, in the colour of the class they go to. The colours are in the attribute `classes` (class, label, colour) |
| `mo_burn_severity()` | The hectares of each class in the colours of its legend, a panel per region; for the RBR, its range in each region (minimum to maximum, p10 to p90 and the median) |
| `mo_trend_table()` | The value of each year (points) and the line of Sen (dashed), with those of each part of the period (solid) if the trend changes within it, a panel per part of the year and a colour per region; with one region, its slope per year and its p-value |

```r
x <- mo_anomalies(mo_wdpa(555700945), "NDVI", "Modis", "2001-01-01", "2024-12-31", step = "annual")
mo_plot(x)                                       # the z of each year
lc <- mo_area_by_class(mo_wdpa(389011), landcover = "CORINE", year = 2018)
attr(lc, "classes")                              # each class with the colour of its broad land cover
mo_plot(lc) + ggplot2::labs(subtitle = "CORINE 2018")
```

Any other table gives an error that names the argument `chart` of its function, which saves the chart as a PNG.

If the R package and the Python package monitoreo are not the same version, the first call warns and points to
`mo_install()`: install both of the same release.

`doy = TRUE` draws a line per year over the days of the year (with `chart`, and with `mo_plot()`), and adds the columns
year and doy:

```r
snow <- mo_time_series(mo_wdpa(389011), "NDSI", "Modis", "2019-01-01", "2024-12-31", step = "16-day", doy = TRUE,
                       chart = "snow.png")
mo_plot(snow)
```

With `doy = TRUE` and `interannual` (the metric between the years of each step of the year: `"mean"`, `"median"`,
`"min"`, `"max"`, `"std"`, `"cv"` or `"pN"`) or `other_variable` (a second variable of the catalog, on the right axis,
with `other_sensor`, by default that of `other_collection` or the only one it has, else `sensor`, and `other_metric`, by default its only metric or that of the left axis), the result is the **seasonal profile** instead, a line per variable (see
[Concepts](Concepts#seasonal-profile-of-one-or-two-variables)): a `data.frame` with a row per region, variable and
step of the year (region, variable, part, doy, label, value and n_years). `ylim` and `other_ylim` (`c(min, max)`) set
the left and right axes when you want them; by default, each axis goes from the minimum to the maximum of its variable:

```r
p <- mo_time_series(sn, "NDSI", "Sentinel-2", "2018-01-01", "2024-12-31", step = "monthly", doy = TRUE,
                    interannual = "median", other_variable = "NDVI", quality = list(snow = "auto"))
mo_plot(p)                   # the NDSI on the left axis (blue), the NDVI on the right one (red)
attr(p, "variables")         # "NDSI Sentinel-2" "NDVI Sentinel-2"
attr(p, "ylim")              # NULL: from the values of the NDSI
head(attr(p, "rows"))        # the values of each year, of both variables
```

Its attributes are also `units`, `scales`, `interannual`, `ylabel`, `other_ylabel`, `other_ylim`, `title`, `csv`,
`references` and `credits` (those of both variables). `mo_plot()` draws the right axis with `ggplot2::sec_axis()` (or,
without ggplot2, with base graphics: `par(new = TRUE)` and `axis(4)`).

More examples:

```r
mo_time_series(sn, "LST", "Landsat", "2015-01-01", "2023-12-31", step = "annual", metric = "max")
# a salt marsh, without the cycle of the tide (see Concepts, Tides)
mo_time_series(mo_wdpa(555523129), "WAVI", "Sentinel-2", "2017-07-01", "2026-09-30", step = "annual", season = c("07-01", "09-30"),
               tide = "m2")
mo_time_series(zones, "NDVI", "Sentinel-2", "2023-01-01", "2023-12-31", season = c("06-01", "09-30"))
mo_time_series(sn, "NDSI", "Modis", "2022-10-01", "2023-06-30", step = "16-day", quality = list(snow = FALSE))
```

### How many images a period has

`mo_image_count()` gives the images and the valid observations of each year (or month, 16 days or day) after the pixel
filters, to choose a period ([Concepts](Concepts#per-pixel-filters)):

```r
mo_image_count(sn, "NDVI", "Landsat", "1985-01-01", "2000-12-31", season = c("06-01", "09-30"))
```

## 4. Maps

Earth Engine tiles in leaflet (over an orthoimage):

```r
layer <- mo_map_layer(sn, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31")
mo_leaflet(layer)
```

The fixed layers (`"ELEVATION"` and `"SLOPE"` of `"Copernicus"`, `"TWI"` of `"MERIT Hydro"`, the `"BIO"` of
`"WorldClim"`) go without `start` or `end`: `mo_map_layer(sn, "TWI", "MERIT Hydro")`
([TWI](Concepts#twi-topographic-wetness-index)). The ecoregions and the biomes (`"ECOREGION"`, `"BIOME"`, sensor
`"RESOLVE"`) are categorical layers: their map has the colour of each class and, instead of the ramp (`min`, `max` and
`palette`), `classes`, the legend of the classes in the region:

```r
b <- mo_map_layer(mo_country("ESP"), "BIOME", "RESOLVE")
b$classes                                      # value, label (code and name) and color of each class
```

#### The colours of the maps

The colour ramp is stretched between the percentiles 1 and 99 of the values of the map over the region, and `stretch`
says how (its `text` goes to the legends and the README; see [Concepts](Concepts#map-colours)). `percentiles` gives
others (two numbers, 0 ≤ low < high ≤ 100), and `vmin` and `vmax`, the values of the first and of the last colour (with
only one of them, the other end comes from its percentile). `mo_map_layer()`, `mo_map_figure()`, `mo_image()`,
`mo_trend_map()`, `mo_compare_map()`, `mo_download_image()`, `mo_download_trend()`, `mo_download_comparison()`,
`mo_timelapse()` (also `same_colours`), `mo_rgb_map()` and `mo_download_rgb()` (`c(2, 98)` by default) take them:

```r
layer <- mo_map_layer(sn, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31", percentiles = c(2, 98))
layer$stretch$text   # "stretched between the percentiles 2 and 98 of the values of the map over the region"
# the snow cover frequency on its whole scale, 0 to 100 %
mo_map_layer(sn, "SCF", "Modis", "2021-10-01", "2022-05-31", metric = "mean", vmin = 0, vmax = 100)
```

With rgee, the Earth Engine image and its colour ramp:

```r
x <- mo_image(sn, "LST", "Modis", "2023-06-01", "2023-08-31", metric = "mean")
rgee::Map$centerObject(x$image, 10)
rgee::Map$addLayer(x$image, x$vis, x$name)
```

Statistics of a map in each polygon:

```r
mo_region_stats(sn, "LST", "Modis", "2023-06-01", "2023-08-31", metric = "mean")
#          region     mean      std       cv      min       p5      p50      p95      max n_pixels
# 1 Sierra Nevada 32.20741 1.976974 6.138281 27.26778 29.40603 32.08767 34.90077 40.85588     1051
# the statistics you want (cv: coefficient of variation, in %), also between years
mo_region_stats(sn, "PRECIP", "TerraClimate", "2001-01-01", "2020-12-31", metric = "sum", temporal = "annual",
                interannual = "cv", stats = c("mean", "median", "p90"))
mo_region_stats(sn, "TWI", "MERIT Hydro")      # a fixed layer: without period
mo_region_stats(sn, "BIOME", "RESOLVE")        # a categorical layer: the majority class (mode and mode_label)
```

A categorical layer only takes `stats = "mode"` (the majority class, the default) and `"count"`; the area of each
class is `mo_area_by_class()`.

As GeoTIFF, for `terra` (small or medium regions; for large ones, use `mo_export_image()` to Google Drive):

```r
f <- mo_download_image(mo_point(-3.42, 37.13, 1500), "NDVI", "Sentinel-2", "2023-01-01", "2023-12-31",
                       path = "ndvi_p95.tif", metric = "p95")
terra::plot(terra::rast(f$file))
```

The GeoTIFF is in the UTM zone of the centre of the region (`crs = "auto"`; EPSG:6933, equal area, in a region wider
than 40° of longitude, such as a whole biome: see [Concepts](Concepts#projection-of-the-computations)) or another system
(`crs = "EPSG:25830"`), with the pixel of the data (1 to 10 km in a [large area](Concepts#large-areas)) or that of
`resolution`. That of a categorical layer holds the codes of the classes, and its element `classes` and its
README give the name of each code: `mo_download_image(sn, "ECOREGION", "RESOLVE", path = "ecoregions.tif")`.

**True colour.** `mo_rgb_map()` takes the arguments of `mo_map_layer()` and gives the true colour of the same images
and pixels: their red, green and blue surface reflectance, with the same metric, the three bands stretched together
(min and max: the lowest percentile 2 and the highest percentile 98 of the bands, or `vmin` and `vmax`; see
[Concepts](Concepts#true-colour-rgb-of-the-images)). `mo_leaflet()` takes several maps, the last one on top, with a
control to turn each one on and off; a true colour gets the caption "True colour (red, green, blue): reflectance from
min to max":

```r
rgb <- mo_rgb_map(sn, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31")
mo_leaflet(rgb, layer)        # both: the true colour, and the NDVI of the same images on top
```

As GeoTIFF, `mo_download_rgb()` takes the arguments of `mo_download_image()` and writes the bands `red`, `green` and
`blue` (float32, NoData −9999) on the same grid; with rgee, `mo_image(..., rgb = TRUE)` gives the image with those
bands and its `vis`:

```r
x <- mo_download_rgb(mo_point(-3.42, 37.13, 1500), "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31",
                     path = "ndvi_summer_rgb.tif")
terra::plotRGB(terra::rast(x$file), zlim = c(x$min, x$max), zcol = TRUE, stretch = "lin")
```

Only the variables of Sentinel-2 and Landsat and the cloud frequency of MODIS have it (column `rgb` of
`mo_variables()`, `mo_describe(variable, sensor)$rgb`), with `metric` `"median"`, `"mean"`, `"min"`, `"max"` or `"pN"`;
the others give an error before computing anything.

### Animation (timelapse)

```r
a <- mo_timelapse(mo_wdpa(389011), "NDVI", "Modis", "2001-01-01", "2024-12-31", "ndvi.gif")
a$frames[[1]]  # date, end, label, images, min and max (its colour range) of the first frame
# each frame with its own colours
mo_timelapse(mo_wdpa(389011), "NDVI", "Modis", "2001-01-01", "2024-12-31", "ndvi_own_colours.gif", same_colours = FALSE)
```

A frame per year (`step = "monthly"`, `"16-day"` or `"daily"` for the others), with its date and the same colours in
every frame, from the lowest of the percentiles 1 to the highest of the percentiles 99 of the frames (`percentiles`, or from `vmin` to
`vmax`); with `same_colours = FALSE`, each frame with its own colours, between the percentiles of its own values (see
[Concepts](Concepts#animations-timelapses)); a path ending in `.mp4` also writes a video (with ffmpeg).

### Area by class

```r
mo_area_by_class(mo_wdpa(389011), landcover = "CORINE", year = 2018)
x <- mo_area_by_class(mo_wdpa(389011), landcover = "CORINE", year = 2006, other_year = 2018, chart = "sankey.png")
attr(x, "changed_ha")
mo_area_by_class(mo_wdpa(389011), "ELEVATION", "Copernicus", breaks = c(1500, 2000, 2500, 3000))
mo_area_by_class(mo_wdpa(389011), "NDVI", "Modis", "2001-01-01", "2024-12-31", trend = TRUE)
e <- mo_area_by_class(mo_wdpa(389011), "ECOREGION", "RESOLVE")   # the ecoregions of the park, with their biome
attr(e, "by_group")                                               # the hectares of each biome
w <- mo_area_by_class(mo_bbox(-4.23, 36.84, -4.14, 36.93), "NDWI", "Sentinel-2", "2018-01-01", "2026-12-31",
                      breaks = 0, step = "annual", season = c("09-01", "09-30"))
attr(w, "summary")
mo_plot(w)
```

With `breaks` and `step` (`"annual"`, `"monthly"` or `"16-day"`), the hectares of each class through time, a row per region, step
and class, with the attribute `summary` (the first, lowest, highest and last step of each class, their changes and, by years, the trend of its hectares: `trend_slope`, `trend_p_value`, `trend_p_ar1`); `mo_plot()`
draws them. See [Concepts](Concepts#area-by-class-through-time).

With `trend = TRUE`, it prints the hectares that chance alone would give (attribute `by_chance`, column `by_chance_ha`); with `fdr = 0.1`,
instead of `alpha`, the trends significant at that false discovery rate and how many of their hectares are expected to be false (see
[Concepts](Concepts#hectares-expected-by-chance-in-the-trend)).

A data.frame with the hectares and % of each class (see [Concepts](Concepts#area-by-class)); for a land cover map, the
attribute `by_landcover` has those of each broad land cover. With a categorical layer (`"ECOREGION"`, `"BIOME"`)
without `breaks` or `trend`, its own classes with area in the region, with their colours; the ecoregions with their
biome (columns group and group_label) and the attribute `by_group`.

### Gradients: elevation bands and profiles

```r
mo_region_stats(mo_wdpa(389011), "NDVI", "Modis", "2023-06-01", "2023-08-31", stats = c("p25", "p50", "p75"),
                zones = list(variable = "ELEVATION", sensor = "Copernicus", breaks = c(1500, 2000, 2500, 3000)))
# the NDVI of each biome of Spain: the classes of a categorical layer are the zones, without breaks
mo_region_stats(mo_country("ESP"), "NDVI", "Modis", "2023-06-01", "2023-08-31", stats = c("p50"),
                zones = list(variable = "BIOME", sensor = "RESOLVE"))
# the LST of a city and of the cropland around it: the broad land covers of a land cover map
mo_region_stats(list(bbox = c(-3.75, 37.05, -3.5, 37.3)), "LST", "Modis", "2021-06-01", "2021-08-31",
                zones = list(landcover = "CORINE", year = 2018, classes = c("built", "cropland")))
p <- mo_transect(list(c(-3.60, 37.15), c(-3.45, 37.10), c(-3.39, 37.06)), "LST", "Modis", "2023-07-01", "2023-08-31")
plot(p$distance_m, p$value, type = "l")
```

The bands can also be those of the topographic wetness index (`list(variable = "TWI", sensor = "MERIT Hydro",
breaks = c(8, 12))`). With the zones of a categorical layer, each class with pixels in each feature is a row (zone, its
code, and zone_label, its code and name); `classes` keeps only some. A categorical layer has no profile
(`mo_transect()` gives an error). See [Concepts](Concepts#gradients-elevation-bands-and-profiles).

## 5. Trends

The trend of the NDVI of each month from 2005 to 2024 (MODIS):

```r
tr <- mo_trend_table(sn, "NDVI", "Modis", "2005-01-01", "2024-12-31", step = "monthly")
tr[, c("label", "n", "tau", "p_value", "significant", "slope")]
```

```
       label  n         tau     p_value significant         slope
1    January 20 -0.06315789 0.697031003       FALSE -0.0002659812
2   February 20  0.07368421 0.649670504       FALSE  0.0006624354
3      March 20  0.25263158 0.119393190       FALSE  0.0014753512
4      April 20  0.04210526 0.795207612       FALSE  0.0003653394
5        May 20  0.10526316 0.516412268       FALSE  0.0008568967
6       June 20  0.18947368 0.242809091       FALSE  0.0011871008
7       July 20  0.17894737 0.269981282       FALSE  0.0013375445
8     August 20  0.45263158 0.005267412        TRUE  0.0018529123
9  September 20  0.36842105 0.023140931        TRUE  0.0019901468
10   October 20  0.13684211 0.398920137       FALSE  0.0010093510
11  November 20  0.12631579 0.436178362       FALSE  0.0011457025
12  December 20  0.10526316 0.516412268       FALSE  0.0004527001
```

Only August and September have a significant trend (p < 0.05): about +0.002 NDVI units per year. `attr(tr, "yearly")`
has the values of each year and `mo_trend_table(..., chart = "trends.png")` draws the chart of each month with its Sen
line.

With `zones`, a trend per elevation band or land cover and, in `attr(tr, "zone_differences")`, whether each pair differs (see
[Concepts](Concepts#trends-by-zones-does-the-trend-depend-on-the-elevation)):

```r
tr <- mo_trend_table(list(wdpa_id = 196014), "SMOD", "Modis", "2000-10-01", "2026-06-30", metric = "melt",
                     season = c("10-01", "06-30"),
                     zones = list(variable = "ELEVATION", sensor = "Copernicus", breaks = c(2000, 2400)))
attr(tr, "zone_differences")  # the trend of the yearly difference of each pair
attr(tr, "zones_note")        # what they let say
attr(tr, "small_zones")       # the zones too small to be compared (zone_ha)
# without zones and with two to four regions (a place and its control): attr(tr, "region_differences") and attr(tr, "regions_note")
```

The columns `p_ar1` and `phi` give the p-value corrected if each year depends on the one before (MK-AR1) and how much it does,
with a warning if a trend stops being significant. With the annual step, `slope_other` and `p_other` give the trend with the other metric of each year (the
median if you asked for the mean), with a warning if the result changes; `check_metric = FALSE` does not compute it (see [Concepts](Concepts#does-the-trend-depend-on-the-metric-of-each-year)). With 20 years with data or more, `change_year`, `slope_since` and `p_since` say whether the trend
changes within the period and what happens since then (see [Concepts](Concepts#does-the-trend-change-within-the-period)). With `test = "mk-ar1"` that correction is the test; `"hamed-rao"` and
`"tfpw"` (columns `n_ratio` or `r1`) give more false trends with few years (see [Concepts](Concepts#autocorrelated-yearly-values-mk-ar1-hamed-rao-and-tfpw)); also in
`mo_trend_map()`, `mo_download_trend()` and `mo_area_by_class(trend = TRUE)`. In `mo_trend_map()` and
`mo_download_trend()`, `fdr = 0.1` keeps only the pixels significant at that false discovery rate over the pixels of the
region, instead of `alpha` (see [Concepts](Concepts#false-discovery-rate-of-the-trend-maps)). `min_years` is the years with
data that each pixel needs (8 by default in a long period; see [Concepts](Concepts#seasonal-trends-mann-kendall-and-sen)).

In each pixel, as GeoTIFF with the bands `slope`, `tau`, `z`, `p_value`, `intercept` and `n`:

```r
f <- mo_download_trend(sn, "NDVI", "Modis", "2005-01-01", "2024-12-31", path = "trend.tif")   # step = "annual"
r <- terra::rast(f$file)
r
```

```
class       : SpatRaster
size        : 121, 315, 6  (nrow, ncol, nlyr)
resolution  : 250, 250  (x, y)
coord. ref. : WGS 84 / UTM zone 30N (EPSG:32630)
names       :   slope, tau,         z, p_value, intercept,  n
```

```r
slope <- terra::ifel(r$p_value < 0.05, r$slope, NA)      # only the significant trend
terra::plot(slope, col = hcl.colors(11, "RdYlGn"), range = c(-0.005, 0.005))
```

![Sen's slope of the annual MODIS NDVI from 2005 to 2024 in the pixels with p < 0.05, drawn with terra](images/r_terra_slope.png)

For one month: `step = "monthly", part = 8` (August). The tile map: `mo_leaflet(mo_trend_map(...))`.

## 6. Compare two periods

```r
cmp <- mo_compare_series(sn, "NDVI", "Modis", "2005-01-01", "2009-12-31",    # reference
                         "2020-01-01", "2024-12-31")                         # other period
head(cmp[, c("label", "reference", "other", "difference")], 3)
```

```
     label reference     other    difference
1  January 0.4954321 0.4952818 -0.0001502843
2 February 0.4680880 0.4829461  0.0148581591
3    March 0.4335899 0.4606720  0.0270820311
```

The map of the difference: `mo_compare_map()` (tiles) or `mo_download_comparison()` (GeoTIFF with the bands
`difference`, `reference` and `other`).

## 7. Burn severity

```r
s <- mo_burn_severity(mo_wdpa(389013), "2023-05-15", "2023-08-14", "2023-09-15", "2023-11-30",
                      path = "severity.tif")          # Sentinel-2; sensor = "Landsat" for earlier fires
s[s$class >= 1, c("label", "ha")]                     # hectares of each severity class
terra::plot(terra::rast(attr(s, "file"))$severity)
r <- mo_burn_severity(mo_wdpa(389013), "2023-05-15", "2023-08-14", "2023-09-15", "2023-11-30",
                      index = "RBR", path = "rbr.tif")  # the RBR: mean, median, p10, p90, min, max and ha
d <- mo_burn_severity(mo_wdpa(389013), "2023-05-15", "2023-08-14", "2024-05-15", "2024-08-14",
                      index = "RdNBR", path = "rdnbr.tif")  # one year after: classes of Miller and Thode (2007)
d[, c("label", "rdnbr_min", "rdnbr_max", "ha")]         # hectares of each class of the RdNBR
attr(d, "burned_ha")                                  # hectares that changed: RdNBR >= 0.069
attr(d, "stats")                                      # mean, median, p10, p90, min and max of the RdNBR
m <- mo_burn_severity(mo_wdpa(389013), "2023-05-15", "2023-08-14", "2024-05-15", "2024-08-14",
                      sensor = "Modis", index = "RdNBR", collection = "MODIS/061/MYD09GA")  # MODIS Aqua, 500 m
```

The columns `no_data_ha` and `no_data_percent` (also in `attr(d, "stats")`) are the hectares of the region without data in one of the two
periods and their percentage: they are not in the classes, and from 5 % there is a `warning()`
([Concepts](Concepts#burn-severity-dnbr)).

With `index = "RdNBR"`, the relative dNBR of Miller and Thode (2007) with the severity classes of the article (see
[Concepts](Concepts#rdnbr-relative-dnbr-miller-and-thode-2007)): the period after, about one year after the fire and
in the same time of the year as the period before. Only the RdNBR is also computed with MODIS (`sensor = "Modis"`,
500 m, approximate classes): Terra (`MODIS/061/MOD09GA`) by default, or Aqua with `collection = "MODIS/061/MYD09GA"`.
The attribute `legend` has the classes with the colours of their maps, to draw the band `severity` of the GeoTIFF.

With `perimeter`, also the **perimeter of the burned area** in a file of polygons, to use it as the region of
another analysis (see [Concepts](Concepts#perimeter-of-the-burned-area)); `burned_min` and `min_ha` as in Python:

```r
p <- mo_burn_severity(mo_wdpa(389013), "2023-05-15", "2023-08-14", "2023-09-15", "2023-11-30",
                      perimeter = "perimeter.gpkg")   # dNBR >= 0.1, without patches nor islands of less than 1 ha
attr(p, "perimeter_ha")                               # hectares of each polygon of the region
burned <- sf::read_sf("perimeter.gpkg")
ndvi <- mo_time_series(mo_sf(burned, "region"), "NDVI", "Sentinel-2", "2023-09-01", "2025-08-31")
```

### Recovery after a disturbance

`mo_recovery_metrics()` measures how much a variable changed with a disturbance and how it recovers (Marcos et al.,
2023), over the affected area, its control and their difference; `mo_recovery_map()`, on each pixel; and
`mo_control_ring()` writes the control ring around the affected area (see
[Concepts](Concepts#recovery-after-a-disturbance)). The fire of Lanjarón of 2005, with its perimeter as the region:

```r
burned <- mo_sf(sf::st_read("lanjaron_2005.gpkg"))
r <- mo_recovery_metrics(burned, "NDVI", "Landsat", "1995-01-01", "2025-12-31", event = "2005-09-22",
                         reference_years = 10, ring = TRUE, csv = "recovery.csv", chart = "recovery.png")
attr(r, "metrics")$affected$RRT_years      # the recovery time, in years (r is the table of the metrics)
mo_control_ring(burned, path = "lanjaron_control.gpkg")
mo_recovery_map(burned, "NDVI", "Landsat", "1999-01-01", "2025-12-31", event = "2005-09-22",
                season = c("07-01", "09-30"), path = "recovery.tif")
```

### The change of each pixel (LandTrendr)

`mo_breaks_map()` maps when each pixel changed and how much, with LandTrendr, from one value a year (see
[Concepts](Concepts#the-greatest-change-of-each-pixel-landtrendr)):

```r
r <- mo_breaks_map(mo_sf(sf::st_read("wood.gpkg")), "LSWI", "Landsat", "1985-01-01", "2025-12-31",
                   season = c("07-01", "08-31"), min_magnitude = 0.05, max_duration = 3,   # only the abrupt losses
                   path = "changes.tif")
r$summary$starts      # the hectares by the year the change starts, the abrupt ones apart from the gradual ones
```

`sort = "fastest"` or `"newest"` takes another change of the pixels with several, and `change_years = c(2012, 2020)` only
those that start in those years. `from_first_ha` is the part of a start whose changes leave from the first year with data,
so nobody saw when they started; above 20 % of the area (`r$summary$from_first_share`) a warning gives the `change_years`
that leave them out.

## 8. Exports and recipes

```r
task <- mo_export_image(sn, "NDVI", "Sentinel-2", "2023-01-01", "2023-12-31", resolution = 10, folder = "MonitorEO")
mo_task_status(task$operation)

mo_download_variables("recipe.yaml", "zone.gpkg", "variables", dry_run = TRUE)   # recipe: see the Python package page
mo_download_variables("recipe.yaml", "zone.gpkg", "variables")
terra::rast(list.files("variables", "\\.tif$", full.names = TRUE))
```

The recipe can be a YAML or an R list (`yaml::read_yaml()`); its format is in
[Python package](Python-package#12-several-variables-for-a-model-recipes).

## 9. Other Earth Engine data, by its ID

Every `mo_*` function that computes takes, instead of `variable` and `sensor`, any image or collection of images of
Earth Engine by its ID: `collection` (images with dates) or `image` (a fixed image, or a collection of tiles without
dates), with `band` (one, or several combined on each pixel with `band_reducer`) and, if needed, `band_scale`,
`band_offset` and `unit` (in UDUNITS); with `image` and one band, also `terrain` (`?mo_params`). What they are, which
analyses each one has and how they are cited:
[Concepts](Concepts#earth-engine-data-by-its-id).

```r
a <- mo_asset("IDAHO_EPSCOR/TERRACLIMATE")   # what it is: it reads its metadata in Earth Engine, without computing
a$use                                        # "collection": images with dates
a$arguments                                  # those that compute its first band

# the precipitation of each month (mm month-1); the annual total, the sum of the 12 months of each year, in mm
pr <- mo_time_series(sn, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "pr", unit = "mm month-1",
                     start = "1991-01-01", end = "2020-12-31", step = "annual", metric = "sum")
attr(pr, "unit")                             # "mm"
mo_plot(pr)
mo_trend_table(sn, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "pr", unit = "mm month-1",
               start = "1991-01-01", end = "2020-12-31", step = "annual", metric = "sum")

# the annual mean temperature of WorldClim (1960-1990), a fixed image stored in tenths of a degree
mo_region_stats(sn, image = "WORLDCLIM/V1/BIO", band = "bio01", band_scale = 0.1, unit = "degC")
f <- mo_download_image(sn, image = "WORLDCLIM/V1/BIO", band = "bio01", band_scale = 0.1, unit = "degC",
                       path = "bio01.tif")
terra::plot(terra::rast(f$file))
```

**Several bands in one value.** `band` is also a vector of bands (`c("aet", "def")`) or a text with commas
(`"aet, def"`), with `band_reducer`: `"sum"` (their sum) or `"mean"` (their mean) on each pixel. Each band is
multiplied by `band_scale` and `band_offset` is added to it, and then they are combined, only where all of them have
data, on the pixels of the first band; the unit is that of each band (a sum of bands is not turned from a rate into a
total; the temporal metric `"sum"` is). `band_reducer` is needed with two bands or more and refused with one, and
`terrain` only goes with one band ([Concepts](Concepts#several-bands-their-sum-or-their-mean)):

```r
# the actual evapotranspiration plus the climatic water deficit of TerraClimate (the potential one): its annual total, in mm
pet <- mo_time_series(sn, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = c("aet", "def"), band_reducer = "sum",
                      band_scale = 0.1, unit = "mm month-1", start = "1991-01-01", end = "2020-12-31",
                      step = "annual", metric = "sum")
attr(pet, "title")                           # "IDAHO_EPSCOR/TERRACLIMATE sum of aet, def ..."
# the mean of the maximum temperature of the warmest month and the minimum of the coldest month of WorldClim
mo_region_stats(sn, image = "WORLDCLIM/V1/BIO", band = c("bio05", "bio06"), band_reducer = "mean",
                band_scale = 0.1, unit = "degC")
```

The datasets of the GEE Community Catalog, by its themes ([Concepts](Concepts#gee-community-catalog)), as data.frames,
from the copy of its index that comes with the package (without Earth Engine):

```r
mo_community_themes("es")                                  # its themes, their names in Spanish and how many datasets
dem <- mo_community(theme = "Elevation and Bathymetry")    # or "Elevación y batimetría"
dem[, c("id", "type", "title")]
mo_community(text = "fabdem")$docs                         # its page: its bands, units and how to cite it
mo_asset("projects/sat-io/open-datasets/FABDEM")$use       # "image": tiles without dates, in a mosaic

mo_region_stats(sn, image = "projects/sat-io/open-datasets/FABDEM", band = "b1", unit = "m")
f <- mo_download_image(sn, image = "projects/sat-io/open-datasets/FABDEM", band = "b1", terrain = "slope",
                       path = "fabdem_slope.tif")       # its slope, in degrees (unit "degree")
```

With `terrain`, the slope or the aspect is in degrees, whatever the unit of the band: give no `unit`, or `"degree"`
(not the `"m"` of the band that `mo_asset()` gives in its `arguments`).

The results cite their data (`mo_references()`): their record in the Earth Engine data catalog or, in the GEE
Community Catalog, the dataset and the catalog itself, with the credit lines of the Copernicus Sentinel data, the
Copernicus DEM and Landsat. The mistakes (an ID that this account cannot read, an ID given as `variable`, an image or a
collection of tiles without dates given as `collection`, a series of an `image`, no `band`, several bands without
`band_reducer` or `band_reducer` with only one, a band given twice, `terrain` with several bands, a `unit` that is not
UDUNITS or other than `"degree"` with `terrain`) give an error that says what to do
([Troubleshooting](Troubleshooting#data)). `mo_rgb_map()`, `mo_download_rgb()` and `mo_burn_severity()` are only for
the variables of the catalog.

## 10. Parameters of an analysis

Every result that writes files writes its parameters next to them (the attribute or element `parameters`), in the JSON
that every tool reads ([Concepts](Concepts#parameters-of-an-analysis)):

```r
mo_save_parameters("time_series", region = mo_wdpa(389011), variable = "NDVI", sensor = "Sentinel-2",
                   start = "2021-01-01", end = "2023-12-31", step = "monthly", path = "ndvi.json")
p <- mo_read_parameters("ndvi.json")   # analysis, parameters, not_applied (an R warning lists them)
p$parameters$sensor <- "Landsat"       # change one
x <- mo_run_parameters(p, csv = "ndvi_landsat.csv")
```

## Functions

| Function | What it does |
|---|---|
| `mo_init()`, `mo_install()`, `mo_about()` | Connect, install the Python package, description, acknowledgements and how to cite |
| `mo_references()` | References (with DOI) and credits of a result, to cite them ([more](Concepts#references-of-the-results)) |
| `mo_manual()` | Links to the sections of this manual that explain the variables of a result (`mo_manual(x, "es")`: in Spanish; [more](Concepts#what-each-variable-is-links-to-this-manual)) |
| `mo_projects()` | Your Google Cloud projects registered in Earth Engine, to give one to `mo_init()` |
| `mo_save_parameters()`, `mo_read_parameters()`, `mo_run_parameters()` | Save the parameters of an analysis as JSON, say what of them can be applied, and compute them again ([more](Concepts#parameters-of-an-analysis)) |
| `mo_variables()`, `mo_describe()` | Variables of the catalog |
| `mo_classes()` | The classes of a categorical layer (`"ECOREGION"`, `"BIOME"` of `"RESOLVE"`): code, name, colour and biome, without Earth Engine ([more](Concepts#ecoregion-and-biome-ecoregions-and-biomes)) |
| `mo_asset()` | What an image or collection of Earth Engine is, by its ID ([more](Concepts#earth-engine-data-by-its-id)) |
| `mo_find_datasets()` | Search of the Earth Engine data catalog by words, dates and area ([more](Concepts#searching-the-earth-engine-data-catalog)) |
| `mo_community_themes()`, `mo_community()` | Themes and datasets of the GEE Community Catalog ([more](Concepts#gee-community-catalog)) |
| `mo_protected_areas()` | Search WDPA protected areas (`designation = "ramsar"`: only Ramsar sites) |
| `mo_admin_units()` | Search administrative units of FAO GAUL 2025, and the municipalities of Spain (level 3). `mo_admin("Monachil", level = 3)` takes the name of a municipality of Spain too (an error lists them if several have it) |
| `mo_seas()` | Search oceans and seas (the sea areas of the IHO, Marine Regions) by their English name, with their MRGID, without Earth Engine ([more](Concepts#oceans-and-seas)) |
| `mo_burnt_areas()` | Burnt areas of EFFIS in a region or a country, from 2000, the largest first, with a `warning()` of the years that could not be searched ([official perimeters](Concepts#official-perimeters)) |
| `mo_ems()`, `mo_effis()`, `mo_wfs()`, `mo_url()` | Official perimeters as regions: an activation of Copernicus EMS, burnt areas of EFFIS, a layer of a WFS, a vector file on the web |
| `mo_wdpa()`, `mo_ecoregion()`, `mo_biome()`, `mo_country()`, `mo_admin()`, `mo_island()`, `mo_basin()`, `mo_sea()`, `mo_bbox()`, `mo_boxes()`, `mo_point()`, `mo_geojson()`, `mo_sf()` | Regions (a biome, also only within another region: `mo_biome(12, within = mo_country("ESP"))`; an ocean or sea by its MRGID or name, or the sea at a point: `mo_sea(3324)`, `mo_sea(lon = -2.5, lat = 36)`) |
| `mo_time_series()`, `mo_plot()` | Time series and its chart (with `doy`, a line per year, or the seasonal profile of one or two variables on two y axes) |
| `mo_map_layer()`, `mo_leaflet()`, `mo_image()` | Maps: tiles, leaflet (one or several maps) and rgee (with `rgb = TRUE`, the true colour) |
| `mo_rgb_map()`, `mo_download_rgb()` | True colour of the images of a map: tiles and GeoTIFF ([more](Concepts#true-colour-rgb-of-the-images)) |
| `mo_region_stats()` | Statistics of a map by polygon (of a categorical layer, the majority class) |
| `mo_download_image()`, `mo_download_variables()` | GeoTIFF on the computer |
| `mo_transect()` | Profile of a map along a line, with the elevation (and `zones` of `mo_region_stats()`: the statistics of each elevation band or of each class of a categorical layer) |
| `mo_area_by_class()` | Hectares and % of each class: of a land cover map, of a variable cut at `breaks`, of its trend or of a categorical layer |
| `mo_map_figure()` | Figure of a map for a report or a paper (PNG, PDF or SVG) |
| `mo_timelapse()` | Animation (timelapse): a GIF or MP4 with a frame per year, month, 16 days or day with images |
| `mo_trend_table()`, `mo_trend_map()`, `mo_download_trend()` | Seasonal trends |
| `mo_anomalies()` | [Standardized anomalies](Concepts#standardized-anomalies) and their episodes (`z = TRUE` in `mo_compare_map()` and `mo_download_comparison()`: their map) |
| `mo_compare_series()`, `mo_compare_map()`, `mo_download_comparison()` | Comparison of periods |
| `mo_burn_severity()` | Burn severity (dNBR, USGS classes; the RBR with `index = "RBR"`; or the RdNBR and the classes of Miller and Thode with `index = "RdNBR"`, also with MODIS) |
| `mo_image_count()` | Images and valid observations of each step of a period ([more](#how-many-images-a-period-has)) |
| `mo_recovery_metrics()`, `mo_recovery_map()`, `mo_control_ring()` | Severity and recovery after a disturbance, over the region and on each pixel, and the control ring ([more](#recovery-after-a-disturbance)) |
| `mo_breaks_map()` | When and how much each pixel changed, with LandTrendr ([more](#the-change-of-each-pixel-landtrendr)) |
| `mo_recipes()` | The recipes of the case studies done with MonitorEO: the list, or one ([more](MCP-server#recipes-of-the-case-studies-skills)) |
| `mo_export_image()`, `mo_export_time_series()`, `mo_task_status()` | Exports to Google Drive |

The arguments are those of the functions of the same name of the [Python package](Python-package): those that compute
also take `collection` or `image`, with `band`, `band_reducer`, `band_scale`, `band_offset`, `unit` and `terrain`
([9. Other Earth Engine data](#9-other-earth-engine-data-by-its-id)).
