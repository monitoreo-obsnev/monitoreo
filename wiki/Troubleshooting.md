*[Versión en español](Problemas-frecuentes)*

# Troubleshooting

## Report an error or suggest a change

Found a bug, or have feedback or a suggestion? If something does not work, or you miss a variable or an option, tell
us in one of two ways (the assistant, the QGIS plugin and the Earth Engine app have the button **Suggest a change or
report an error**, which fills in the tool and its version):

- **[An issue on GitHub](https://github.com/monitoreo-obsnev/monitoreo/issues/new/choose)**: public, with a GitHub account. Choose *Report an error* or *Suggest a change*;
  you can paste or drag screenshots, and you will see our answer.
- **[The anonymous form](https://docs.google.com/forms/d/e/1FAIpQLSddJakYhTHL2sVhIQtUX5rC7gYuaAAWYQ4krgFxS3-nzZMg0w/viewform)**: without an account, a name or an email, so we cannot answer you. Screenshots go
  as a link (upload them to Drive, Imgur or another site, share them with a link and paste it).

For an error, say the tool, the variable, the sensor, the region, the dates and the message you saw.

### Send the logs

The assistant and the QGIS plugin keep on this computer what they do and the errors they have, in the folder
`MonitorEO` (or in that of `MONITOREO_OUTPUT`): `assistant.log` and `assistant-output.log` the assistant, and
`qgis.log` the plugin (each task, how it ended and, if it failed, its traceback). Each log keeps its last 2 MB.

When something fails, the button **Send the logs**, next to the error (in the conversation of the assistant; in the
message bar of QGIS) or in the menu **Suggest a change or report an error**, opens a window with the newest lines of
those logs and a box to tell what you were doing. The logs reach that window already without what would say who you
are: your home folder (`~`), your user name and that of your computer, email addresses, keys and tokens, the ID of the
installation and your project of Earth Engine. Read them: you can delete or change anything. **Send** sends them to the
team with the anonymous form, as an error of that tool and its version: the beginning and the newest lines, as much
as the form takes (about 24 KB once encoded). So that more of the useful lines fit, a warning repeated appears once,
with how many times it was there, the retries of the requests to Earth Engine take a line, and the lines repeated in a
row, one with how many times; the errors and their tracebacks stay as they were. What you see is what is sent (a very
long description keeps its beginning, ending in « […]»). Before monitoreo 0.3.65 (QGIS plugin 0.3.55), long logs
failed with *"The form did not take the logs (HTTP 413)"*. If they cannot be sent (no network, or the form takes no answers), the window says why: copy the
text and use the form or an issue.

The Earth Engine app keeps no logs on the computer (everything happens in the browser): use the form or an issue with
the message you saw.

## Earth Engine

**"Please authorize access to your Earth Engine account" or "credentials not found".** You have not authenticated on
this computer: `earthengine authenticate` in the terminal of the environment, or the **Authenticate…** button of QGIS
([Python package](Python-package#installation), [QGIS plugin](QGIS-plugin#installation)). Without a project, MonitorEO
computes with its shared account, which needs no sign-in: if the project comes from the environment variable
`EE_PROJECT`, unset it (`unset EE_PROJECT`; on Windows, `set EE_PROJECT=`).

**"Project ... is not registered" or "Caller does not have required permission to use project".** The project is not
registered in Earth Engine or your account has no permission on it. Check the ID (not the display name) and register it
at https://code.earthengine.google.com/register.

**"... needs your own Earth Engine account".** Exports to Google Drive cannot be done with the shared account of
MonitorEO: sign in with your account and give your project in the tool (`mo.init('my-ee-project')`,
`mo_init("my-ee-project")`, `--project`, the **Project** field of QGIS, **Your project (optional)** in the assistant) or in the
environment variable `EE_PROJECT`. With the shared account, the GeoTIFFs of not very large regions are downloaded to
your computer (`download_image`, **Map (GeoTIFF)** with **Add the layer to the map**).

**"no Earth Engine project" (Python).** The Python package alone does not use the shared account unless asked: give
your project (`mo.init('my-ee-project')` or the variable `EE_PROJECT`) or, as a user of MonitorEO,
`mo.init(shared=True)` ([terms of use](Concepts#terms-of-use-of-the-shared-account)).

**"the shared account of MonitorEO is only for the tools of MonitorEO: update yours" or "this installation may not use
the shared account of MonitorEO".** Your version of the tool is older than v0.3.103 (package 0.3.113, MonitorEO Campo 0.5.4) and does not tell
the shared account its name (update it), or that installation or address is blocked for using it outside its
[terms of use](Concepts#terms-of-use-of-the-shared-account). Meanwhile, use your account and your project. In the
assistant, "the language model of MonitorEO only answers the assistants of MonitorEO" means the same for its model:
choose a model on your computer in **Settings**.

**"cannot connect to Earth Engine with the shared account of MonitorEO".** The shared account does not respond: there is
no internet connection, too many connections were made from your network in an hour or the service is down. Try again
later or use your account and your project. The same if a large computation fails because of the quota of the shared
account, which all its users share.

**"you have spent your research EECUs of this month".** With the shared account, each user has 100 EECU-h of
computation per month, for research only; when they are spent, the shared account does not compute for them until the
1st of the next month. Switch to your Earth Engine account and your project (as above) ([Concepts](Concepts#eecus-and-research-eecus)).

**"this version of MonitorEO is too old for the shared account: update it".** Versions before 0.3.21 cannot use the
shared account: update the package (`pip install -U` or `mo_install()`) or the QGIS plugin.

**Everything is slow, "Too many requests" (HTTP 429), or a warning of restricted mode.** The project you compute with
has spent its non-commercial quota of Earth Engine, which has put it in restricted mode (fewer requests at the same
time): see [Concepts](Concepts#eecus-and-research-eecus). With the shared account of MonitorEO, use your own Google Cloud
project registered in Earth Engine ([Earth Engine account](Earth-Engine-account)): in the assistant, **Use my Google
account** and your project in Settings; in QGIS, **Authenticate…** and your project in **Projects…** or **Project**; in R,
`mo_init("<your project>")`; in the command line, `--project`. With your own project, raise its tier or wait for the
next month.

**"Computation timed out", "User memory limit exceeded", "Too many concurrent aggregations" or "Earth Engine
capacity exceeded".** The computation is too large for an interactive request. MonitorEO already splits the time series into
chunks and retries when Earth Engine asks for it. "Capacity exceeded" can also be a moment of overload: the request is
repeated once as it is, and then in halves. If it persists:

- leave out the [topographic correction](Concepts#topographic-correction) of Landsat, the most expensive option: it makes
  a fit for each image,
- use a longer step (monthly or annual instead of daily),
- shorten the period or split the region,
- use a larger pixel (`scale` in time series, `resolution` in maps),
- or export to Google Drive, which does not have those limits.

**It is slow.** The first time something is computed, Earth Engine processes all the images; repeating it is much
faster. Sentinel-2 and Landsat over large areas and long periods are the most expensive: for trends of many years,
MODIS is usually enough.

**The tile URLs of a map stop working.** They expire after a few hours: ask for the map again.

## Data

**"the minimum of the colours given, 0.9, is beyond the other end of the colours of the map (0.8): give both the minimum
and the maximum (vmin and vmax), or other percentiles".** You gave only one end of the colours (`vmin`, or `vmax`), and
the other one, which comes from its percentile (by default the 99, or the 1), is on the other side: the ramp would be
painted the other way round, so the map is not computed. Give both ends (`vmin=0.2, vmax=0.9`) or other percentiles
(`percentiles=[1, 99.5]`). In the command line, `--vmin` and `--vmax`; in the Earth Engine app and in QGIS, **Min** and
**Max** of **Colour range**; in R, `vmin` and `vmax`: all of them show the same error. In the slope, the z and the
difference, the other end is the symmetric around 0 (see [Map colours](Concepts#map-colours)).

**The NDSI comes out empty or very low; the NDWI does not see water.** The snow filter removes the snow that the NDSI
measures: switch it off with `quality={'snow': False}` (`'auto'` switches it off only for the variables that measure it).
The QGIS plugin and the Earth Engine app switch it off by themselves when you choose the variable. The water filter is off
by default with the NDWI, Chl-a, NDCI and WAVI; up to version 0.3.170 of the package it was on, and needed
`{'water': False}` ([Concepts](Concepts#per-pixel-filters)).

**The Chl-a of Sentinel-2 comes out empty, or with a warning.** It has data only on water, and it is calibrated only for the
small high-mountain lakes of Sierra Nevada: elsewhere its values are not chlorophyll. In the open sea use the Chl-a of MODIS; in
other lakes, reservoirs and lagoons, the NDCI ([Concepts](Concepts#chl-a-chlorophyll-a-in-water)).

**"Chl-a of Modis is made for the open sea".** Most of the water of the region is a lake, a lagoon or less than 5 km from the
land: there its values are not reliable. In turbid or productive waters, the NDCI of Sentinel-2 is an alternative
([Concepts](Concepts#chl-a-chlorophyll-a-in-water)).

**"The images of ... start on 2017-03-28: the period asked for ... has no data" (or "... so its first 15 months have no
data").** The period begins before the first image of the data (or ends after the last one of data that ended): if it
ends before the first image (or falls between Landsat 5 and Landsat 8, or begins after today), nothing is computed; if
it begins after the last image of data that ended, it is computed with a warning, as Earth Engine may have added images
since; with some, those days have no data, and the series starts later than the period. The Sentinel-2 of MonitorEO is
its surface reflectance (Level-2A), from 28-3-2017: for earlier years, Landsat (from 1984) or MODIS (from 2000). The
message gives the dates of the data, and so does `describe_variable` (`data_dates`; see
[Concepts](Concepts#the-dates-of-the-data)).

**A month has a strange value.** Look at `n_images` and `n_pixels`: with a single image or few valid pixels (clouds,
snow) the value is not very representative. A robust metric (`median`) or a longer step helps. In the charts, the
**hollow** points and bars are those of the steps with data on less than half of the region (`coverage` < 0.5), or on
less than 80 % of what the best step sees (`low_coverage` 1): the warning of the result names the filter that removes most of the
lowest one, and how to turn it off (e.g. the water filter over dark lava: `--water permanent`).

**A year or a summer falls (or rises) suddenly and its point is hollow, with a good coverage.** Its images may be of a few days only: the warning
gives the dates (e.g. «2011-06-19 to 2011-06-28, 10 of its 92 days»). With Landsat, try to fill it with Landsat 7
(`--landsat7-fill`), or do not read it as a change. See **Years and seasons seen only on a few days** in [Concepts](Concepts#per-pixel-filters).

**The last year of the annual totals falls.** Probably it is not over: its sum has only a part of its days. The charts
draw it as a hollow diamond (or a hollow bar) with a note, and the CSV has 1 in its column `partial`. Do not compare it
with the other years: end the period in the last whole year, or choose a season that is over. See **Incomplete sums**
in [Concepts](Concepts#climate-precipitation-temperature-and-water-balance).

**The first or the last year is missing in the trend or in the anomalies.** The period cuts it, or it is not over: its months are
not those of a year. End the period on 31 December, or give a season with the months that there are. See **Incomplete years** in
[Concepts](Concepts#incomplete-years).

**The first or the last season is missing in the trend.** The period cuts it: one from October to May that ends on 31
December has only its first three months, which would look like a season with little snow. It is left out in every
metric, also in the means (NDVI, temperature, SCF) when 5 or more of its days, or an image of a monthly product, are missing, and the warning says which day to end (or start) the period
on. See **Incomplete seasons** in [Concepts](Concepts#incomplete-seasons).

**A year in the middle is a hollow diamond, or is missing in the trend.** The collection has no images in a part of that year,
and the warning says how many (*275 of its 365 images*). See [The gaps inside a
collection](Concepts#the-gaps-inside-a-collection).

**The map of a trend leaves pixels without colour.** They have data in fewer years than `min_years` asks for (8 by default in a
long period): the warning says how many they are. With `min_years=2` they all show, but their slope is mostly noise. See
[Concepts](Concepts#seasonal-trends-mann-kendall-and-sen).

**"... its call is not in the log of the MCP server and there is no ... next to it".** It is the warning of `monitoreo publish` when a file of the report
comes neither from the log of the MCP server nor with its `<file>.parameters.json`: the page cannot say its variable,
its unit nor its data. Copy that file next to it (every tool saves it with the result), or write `title`, `ylabel` and
`uses` in the YAML.

**"... steps with images have no data, or data on few pixels of the region ... dense dust or smoke".** It is the
warning of the ARSL: its cloud mask can take dense dust or smoke for cloud, so the very episode you look for may be missing
on those days. Compare the dates with the dust of MERRA-2 (see [ARSL](Concepts#arsl-aerosol-optical-depth)).

**"no protected area of WDPA".** The ID does not exist or is not a WDPA `SITE_ID`. Look it up by name
(`find_protected_areas`).

**The trend comes out without values (`n` < 2) or with high p-values.** At least 2 years with data are needed, and for
the test to make sense, 8-10 or more. A high p-value does not prove that there is no change.

**"has no true colour", "is a fixed layer, without dates: it has no images, nor true colour" or "the true colour of the
images takes the metrics mean, median, min, max or pN, not ...".** Only the variables of Sentinel-2 and Landsat and the
cloud frequency of MODIS have a true colour (`rgb` in `list_variables` and `describe_variable`, `"rgb": true` in
`monitoreo info`): not the NDVI, EVI, LST and other products of MODIS, the climate, the elevation, the slope, the TWI,
the BIO variables, the ecoregions nor the biomes. And the sum, the standard deviation, the count or the mode of the red, green and blue bands is not a colour:
use `median`, `mean`, `min`, `max` or a percentile, also as the metric between years (`interannual`). These errors come
before anything is computed ([Concepts](Concepts#true-colour-rgb-of-the-images)).

**"... compares a period before and a period after a fire: compute it with burn_severity and index ...".** The RBR
and the RdNBR compare two periods: time series, maps, trends and comparisons refuse them. Compute them with the burn
severity and its index (`index="RBR"` or `index="RdNBR"`; [Concepts](Concepts#burn-severity-dnbr)).

**"the burn index ... is computed with the sensors Sentinel-2, Landsat, not Modis: MODIS only with index RdNBR" or
"collection is only for the index RdNBR with sensor Modis".** MODIS (500 m) is only for the RdNBR, and `collection`
only chooses its MODIS: `MODIS/061/MOD09GA` (Terra, the default) or `MODIS/061/MYD09GA` (Aqua). For the dNBR and the
RBR, use Sentinel-2 or Landsat ([Concepts](Concepts#rdnbr-relative-dnbr-miller-and-thode-2007)).

**"... needs a period: this result has none (a fixed layer without dates), so give the condition its own, "period":
[start, end], or filter by other fixed layers (ELEVATION, SLOPE, TWI, the BIO variables of WorldClim)".** A result
without dates (a fixed layer or an image) filtered by a variable with dates: give the condition its own period, or
filter by another fixed layer ([Concepts](Concepts#filtering-the-study-area)).

### Ecoregions and biomes (categorical layers)

Their values are class codes, not quantities, and these errors come before anything is computed
([Concepts](Concepts#ecoregion-and-biome-ecoregions-and-biomes)):

**"... is a categorical layer: its statistic over a region is the majority class (mode), not ...; for the area of each
class, area_by_class".** The mean, the median or the percentiles of codes mean nothing: the statistic of `ECOREGION`
and `BIOME` over a region is the majority class (`mode`, the default) or the number of pixels (`count`). For the area
of each class, `area_by_class` (`monitoreo areas`, `mo_area_by_class()`).

**"... is a categorical layer, whose values are class codes: no profile along a line (the mean of each segment);
area_by_class gives the area of each class".** A profile averages the pixels of each segment, and the mean of two
classes is no class.

**"the classes of ... are its own (a categorical layer, of class codes): give no breaks"** (or *trend*). A categorical
layer already has its classes: call `area_by_class` with the variable and sensor, without `breaks` or `trend`. And
**"the zones of ... are its classes (a categorical layer, of class codes): give no breaks (classes, optionally, the
codes of those to keep)"**: as zones, each class is a zone; `classes` keeps only some. The other way round, **"classes
are for the zones of a categorical layer (ECOREGION, BIOME): ... takes breaks"**: the zones of a continuous variable
take `breaks`.

**"... is a categorical layer, whose values are class codes: a condition on it takes classes (the classes to keep) or
exclude (those to leave out), not min or max"**, **"the condition on ... of where takes classes or exclude, not
both"** or **"the condition on ... of where needs classes (the classes to keep) or exclude (those to leave out), e.g.
{"variable": "BIOME", "sensor": "RESOLVE", "classes": [12]}"**. A condition of `where` on `ECOREGION` or `BIOME` takes
`classes` or `exclude`, one of the two, with the codes of the classes. The other way round, **"classes and exclude are
for a categorical layer (ECOREGION, BIOME): ... takes min and max"**: a continuous variable takes `min` and `max`. In
QGIS, **"Only the pixels where: give the codes of the classes of ... (Classes…)"**, and in the Earth Engine app, *"Give
the codes of the classes (find them by their name)."*: write the codes, or find them by their name.

**"... has no classes ...: list_classes gives the codes of its classes"** or **"the codes of the classes are whole
numbers, e.g. [12]; not ..."**. The codes are those of the table of the layer: those of the biomes, from 1 to 14 and 99
(Rock and Ice); those of the ecoregions, their `ECO_ID`. `list_classes` (`monitoreo classes`, `mo_classes()`,
**Classes…** in QGIS) gives them and finds them by their name. And **"... is not a categorical layer: list_classes is
for the layers of class codes, ECOREGION and BIOME (sensor RESOLVE)"**: `list_classes` is only for them.

**"... resample takes auto or nearest, not ... (a value between two classes is no class)"** or **"... aggregate takes
auto, mode or none, not ... (the mean of class codes is no class)"**. The codes are never interpolated nor averaged:
on bigger pixels, the majority class.

### Biomes as the region

**"biome_id takes the codes of the biomes of RESOLVE Ecoregions 2017, 1 to 14 or 99 (Rock and Ice), not ...:
list_classes of BIOME gives them"** or **"biome_at is a point, [lon, lat] in degrees, e.g. [-3.3, 37.1]; not ...".** A
biome is its code (`list_classes('BIOME')`) or a point, longitude and latitude in degrees
([Concepts](Concepts#biomes)).

**"within is another region, a dictionary with one of: ...; e.g. {"country": "ESP"}"** or **"within takes a region with
an area: give the point a buffer (metres)"**. `within` is another region with an area, like those of `region`: a point
needs a radius ([Concepts](Concepts#a-region-within-another-within)).

**A biome takes long, gives "Computation timed out" or spends many EECUs.** A whole biome spans continents: give it
within another region (`within`, e.g. a country), or compute with MODIS or the climate, coarse pixels and an annual or
monthly step. For the pixels of a biome in a country, better the country with `where` on the classes of `BIOME`. In the
Earth Engine app, the biome is its part in the map view: if it says *"The region is too big for this app"*, zoom in;
and *"No biome at that point (the sea?)."* means that the point is in no ecoregion.

### Earth Engine data by its ID

**"Earth Engine has no image or collection ..., or this account cannot read it"** (in the Earth Engine app, *"or this
app cannot read it"*). The ID is wrong, or the asset is private. The ID is the text between the quotes of
`ee.Image('...')` or `ee.ImageCollection('...')` in the page of the dataset (e.g. `IDAHO_EPSCOR/TERRACLIMATE`), with its
capitals and its slashes; `describe_asset` (`monitoreo asset`, `mo_asset()`, **Read** in QGIS and in the app) checks it.
The data of the Earth Engine data catalog and of the GEE Community Catalog are public; a private asset needs the account
that can read it: your own account and project (the shared account of MonitorEO and the Earth Engine app read public
data only), or its owner sharing it with your account ([Concepts](Concepts#earth-engine-data-by-its-id)).

**"... is a table (ee.FeatureCollection), not an image" or "... is a folder".** MonitorEO computes images and
collections of images. A table of polygons can be the region (as a file or a GeoJSON: [Regions](Concepts#regions)); in
a folder, give the ID of an image or a collection inside it.

**"... is an image, not a collection of images: give it as an image (a fixed layer, without dates: maps, GeoTIFFs and
statistics of the region)"** or **"... is a collection of images without dates (tiles): give it as an image (their
mosaic, a fixed layer, without dates)".** An image, or a collection of tiles without dates (a DEM in pieces, such as
FABDEM), has no dates, and as a collection the period would leave it empty: give it as `image` (in the command line,
`monitoreo image --image ID`, which the error adds; **Use as** > **Fixed image (image)** in QGIS; in the app, **Read**
already leaves it as a fixed image).

**"... is given as a fixed image, without dates (image=): it has maps, GeoTIFFs and statistics of the region ..., but
no ...".** With `image` there are no dates, so only maps, their statistics and GeoTIFFs. If the ID is a collection
with dates, give it as `collection`; a collection of tiles without dates (a DEM) has only maps.

**"... is not a variable of the catalog: give an ID of Earth Engine as a collection or an image (describe_asset says
which), with its band, instead of the variable"** (in the command line, *"... is not a variable of the catalog
(monitoreo list): give an ID of Earth Engine with --collection ... and --band, instead of VARIABLE"*; in the MCP server
and R, *"... as collection or image ..., with band, instead of variable"*). An ID of Earth Engine was given as the
variable, with or without a sensor: give it as `collection` or `image`, with `band`, and without `variable` and
`sensor`. `monitoreo info` and `describe_variable` of an ID point to `monitoreo asset` and `describe_asset`.

**"variable ...: give the band of ... (one, or several with band_reducer; describe_asset lists them)"** (*"give band"*
in the MCP server and R, *"give --band: ... (one, or several separated by commas with --band-reducer; ...)"* in the
command line). With `collection` or `image`, `band` is required: one band, or several with `band_reducer`.
`describe_asset` lists them.

**"...: give band_reducer, 'sum' or 'mean', to combine its ... bands (...) into one value on each pixel".** With several
bands, say how they are combined on each pixel: `band_reducer='sum'` (`--band-reducer sum`) or `'mean'`
([Concepts](Concepts#several-bands-their-sum-or-their-mean)). The other way round, **"band_reducer combines several
bands: give two or more in band (a list, or a text with commas)"**: with one band, leave `band_reducer` out. **"unknown
band_reducer ...: use sum, mean"**: there are only the sum and the mean (the command line only takes `sum` or `mean`).

**"band ... is given twice: give each band once"** or **"terrain is the slope or the aspect of one band (an elevation):
give one band, without band_reducer"**. Each band goes once, and the slope or the aspect are of a single band: the slope
of a sum of bands is not that of an elevation.

**"Earth Engine data: check two or more bands of ... to combine them (or choose One band in Combine bands)"** or **"Earth
Engine data: to combine the bands ... of ..., choose Sum or Mean of the bands in Combine bands; or write one band"**
(QGIS), *"Check two or more bands to combine them (or choose One band)."* (Earth Engine app). With **Combine bands** on
**Sum of the bands** or **Mean of the bands**, check two bands or more in **Bands**; with several written in **Band**,
choose the sum or the mean, or leave one.

**The sum of some monthly bands comes out in `mm month-1`.** The unit of several bands combined is that of every band:
their sum is not turned from a rate into a total, as the metric `sum` of the images of a collection is. Twelve monthly
bands in mm sum to mm: give `unit='mm'`.

**"the unit of ... is written in UDUNITS (the units of the CF conventions), e.g. 'mm', 'degC', 'kg m-2', 'mm day-1' or
'1' (dimensionless), not ...".** `unit` is written in
[UDUNITS](https://docs.unidata.ucar.edu/udunits/current/), with letters, digits, spaces and `. ^ ( ) * / % + -`: `mm`,
`mm month-1`, `degC`, `m`, `W m-2`, `kg m-2`, `degree`, `1`. Not with accents or other symbols (`mm/día`, `µm`: `um`),
and not the code of a variable of the catalog (`NDVI`: an index is dimensionless, `1`). The spellings of the records of
the Earth Engine data catalog are translated: `°C`, `C` and `deg C` are `degC`; `°`, `deg` and `degrees` are `degree`;
`W/m^2` is `W m-2`; `mm/d` is `mm day-1`; `unitless`, `dimensionless`, `fraction` and `index` (in capitals or not) are
`1`. An empty `unit` is a unit not given (the results have none), not a dimensionless one.

**"the slope of ... is in degrees: give no unit, or 'degree' (not 'm', the unit of its band)"** (or *the aspect*).
With `terrain`, the result is the slope or the aspect of the band, in degrees whatever the unit of the band: give no
`unit` (it is then `degree`) or `degree`. The `arguments` of `describe_asset` carry the unit of the band (the `m` of a
DEM): leave it out when you add `terrain`. And **"terrain is for an image (image=, e.g. a DEM), not for a
collection"**: give the DEM as `image`.

**"... has its unit in the catalog (...): unit is for the data of Earth Engine outside it".** The variables of the
catalog have their unit: `unit` is only for `collection` or `image` without `variable`. The same with **"band_reducer:
only for the data of Earth Engine given by their ID (collection or image, instead of variable and sensor); ... is a
variable of the catalog"**: the variables of the catalog have their bands.

**"only the variables of the catalog of MonitorEO have a true colour".** `rgb_map`, `download_rgb` (`--rgb`) and the
burn severity are only for the variables of the catalog, not for the data given by their ID.

**"unknown theme ... of the GEE Community Catalog".** Give one of the themes of `community_themes` (`monitoreo
community`, `mo_community_themes()`), with its name in English or in Spanish
([Concepts](Concepts#gee-community-catalog)).

**The values of an ID are 10, 100 or 10,000 times too large.** The dataset stores them as integers: give `band_scale`
(and `band_offset`) as its page says, e.g. `band_scale=0.1` for `bio01` of WorldClim (tenths of a degree). The
datasets of the Earth Engine data catalog give them in `describe_asset`; those of the GEE Community Catalog, only in
their page.

**A map of land covers or classes with decimal values.** The bands with classes or bit flags are codes: their mean or
median is not a class. Use the metric `mode`, `min` or `max` (in QGIS and the Earth Engine app, which have no mode,
**Minimum** or **Maximum**).

**`describe_asset` says that the record of the Earth Engine data catalog (STAC) could not be read.** MonitorEO reads it
from `storage.googleapis.com` to give the units, scale and offset of the bands and how to cite the dataset: without
internet, with a firewall that does not let it through or after a timeout, the results cite the dataset with its page
in the Earth Engine data catalog and its terms of use. MonitorEO reads it again a minute later: repeat the request when
the connection is back.

## Python and MCP

**`ModuleNotFoundError: No module named 'monitoreo'`.** You are in another Python: activate the environment
(`conda activate monitoreo`) or install the package in yours ([Python package](Python-package#installation)).

**Strange errors when importing (`typing_extensions`, `pydantic`, `numpy`) in the MCP.** Packages installed with
`pip install --user` in `~/.local` replace those of the environment. Put `PYTHONNOUSERSITE=1` in the `env` of the MCP
server (it is already in the example configuration).

**Reading regions from files or downloading GeoTIFFs says that it needs GDAL (or "No module named 'osgeo'").** GDAL is
missing, and MonitorEO says so before computing: use the
conda environment (`conda install -c conda-forge gdal`).

**"The perimeter of a burnt area of EFFIS (a region {"effis_id": ...}) needs GDAL" or "Finding the burnt areas that touch a region ... needs
GDAL".** It is the same: the official perimeters and the search of fires in a region with an outline are read with GDAL. Install it
with conda, give the region as a `bbox` or a country for the search, or use QGIS, which already has it.

**"PROJ: proj_create_from_database: Open of .../share/proj failed" (or "Cannot find proj.db") when writing a GeoTIFF.**
PROJ does not find its data. Up to package 0.3.170 it happened when the conda environment was not activated (its
`monitoreo` called by its full path, as scheduled tasks do): update the package, or activate the environment. Up to
0.3.173, also in a venv made from the Python of conda with `--system-site-packages`: update it too. If it
goes on, the variable `PROJ_DATA` or `PROJ_LIB` of your system points to another PROJ, and MonitorEO keeps it: unset it.

**"No executable file at .../envs/monitoreo/bin/monitoreo" in Claude Desktop, or "No module named 'monitoreo.cli'" in its
logs.** The command `monitoreo` of the environment or part of the package is missing, usually because an update was cut. If `~/miniforge3/envs/monitoreo/bin/python` exists, install
the package again from the terminal:

```bash
~/miniforge3/envs/monitoreo/bin/python -m pip install --force-reinstall --no-deps https://github.com/monitoreo-obsnev/monitoreo/archive/refs/heads/main.zip
```

On Windows, in the Miniforge Prompt with `conda activate monitoreo`, the same command starting with `python -m pip`. Then
[start the server with the Python of the environment](MCP-server#always-the-latest-version), so that it does not happen
again, and quit Claude Desktop completely before opening it. If that `python` does not exist either, the environment is
not installed or is in another folder: `conda env list` gives its path.

**The MCP server does not appear in Claude Desktop.** Check that the path in `command` exists (`which python` or
`where python` with the environment activated), that the JSON is valid (if it is not, Claude Desktop warns when it
opens: a comma is usually missing or extra) and that you have not deleted what the file already had, and quit Claude
Desktop completely before opening it (macOS: `Cmd+Q`; Windows: **☰ > File > Exit**). The server logs are in the
**Developer** menu of Claude Desktop (on macOS, in `~/Library/Logs/Claude/mcp-server-monitoreo.log`; on Windows, in
`%APPDATA%\Claude\logs\`). Step by step: [step-by-step installation](MCP-server#step-6-add-monitoreo-to-claude-desktop).

**The MCP does not update.** It needs a connection to GitHub when it starts and the package must be installed in the
environment (not a development copy). Restart the client so it starts again.

**"Field required" for `start` or `end` in the MCP.** The tools of time series, trends and comparisons need their dates
(`start` and `end`; the comparisons, also `other_start` and `other_end`), with a variable of the catalog or with data
given by their ID: give them, as `YYYY-MM-DD`.

**"ambiguous option: --c could match --collection, --csv"** (or *--te could match --terrain, --temporal*). Write the
options of the command line in full (`--csv`, `--temporal`): with `--collection` and `--terrain`, some abbreviations
that used to work no longer say which option they are.

## Assistant

**"The MCP server of MonitorEO had stopped, and has started again: ask for it again".** The process that computes
stopped on its own (a crash). Ask again; if it happens again with the same request, **Send the logs**: since monitoreo
0.3.65 they say during which call it stopped and, in `assistant-output.log`, where it crashed (*Fatal Python error* or
*Windows fatal exception*). On Windows, a crash without those lines may be in the Event Viewer (Windows Logs >
Application, "Application Error" of `python.exe` or `pythonw.exe`). On Windows, before monitoreo 0.3.66, it happened with
every time series (*Windows fatal exception: code 0xc06d007f*): numpy computed with MKL in several threads, which crashed
with the OpenMP of LLVM of the environment; monitoreo now sets `MKL_THREADING_LAYER=SEQUENTIAL`.

**Windows does not let you open the installer ("Windows protected your PC").** The installer is not signed: press **More
info** and **Run anyway**.

**macOS does not let you open the installer ("… Not Opened", "Apple could not verify…" or "from an unidentified
developer").** macOS blocks unsigned programs downloaded with the browser, such as the `.command` file of the zip. Allow
it once: click **Done**, go to **System Settings > Privacy & Security**, scroll down to **Security** and click **Open
Anyway**, with your Mac password (or that of an administrator); the steps are in [Assistant](Assistant#installation).
Or install it with the Terminal command, which is not blocked and does not ask for a password.

**The `.command` file opens as text or says that you do not have permission.** It was downloaded outside the zip and
lost its permission to run: download
[asistente-monitoreo-macos.zip](https://github.com/monitoreo-obsnev/monitoreo/releases/latest/download/asistente-monitoreo-macos.zip)
and open the file inside it.

**On macOS, the installer stops with "ERROR: the Terminal may not access the Desktop…"** (or, in earlier versions of
the installer, with "Operation not permitted" on the Desktop). You clicked **Don't Allow** when macOS asked whether
**Terminal** may access your Desktop folder, and it does not ask again. Go to **System Settings > Privacy
& Security > Files & Folders > Terminal**, turn on **Desktop** (and **Downloads**, if you use the `.command` file) and
open the installer again.

**The installer stops with an "ERROR: ...".** It is almost always the connection: open it again, and it starts over. If it
fails again, delete the `MonitorEO/entorno` folder of your user (on Windows, also `C:\MonitorEO-pkgs`, if it is
there) and open it again.

**Windows: "micromamba needs the runtime of Visual C++ of Microsoft".** micromamba needs the Visual C++ runtime, which
a newly installed Windows does not have. The installer puts its DLLs next to micromamba (those of the package
`vc14_runtime` of conda-forge, if Microsoft signs them); this error appears when it could not download them. Open it
again with a connection, or install the runtime of Microsoft,
[vc_redist.x64.exe](https://aka.ms/vs/17/release/vc_redist.x64.exe) (it asks for an administrator), and open the
installer again.

**Closing the window closes the assistant.** That is how it is: the window is the assistant. If it is computing, it asks
first, because the computation would be lost; minimize it while you wait for a long computation.

**The assistant does not open with the double click.** Wait a minute: if there is a new version, it installs it first
(you see the small window **Updating MonitorEO…**). If it does not open, its messages are in
`MonitorEO/assistant-output.log`: attach it when you write to OBSNEV. If the computer cannot open the own window of the
assistant, it opens it in the browser; on Linux, the window needs Qt WebEngine, which the Ubuntu installer adds.

**The assistant does something strange or fails again and again.** Each call of the model to a tool, with its answer or
its error, is saved in `MonitorEO/assistant.log`: attach it when you write to OBSNEV or in an
[issue](https://github.com/monitoreo-obsnev/monitoreo/issues). What was asked (regions, dates) is recorded, not the
values of the results.

**The assistant does not answer a question about MonitorEO.** It needs the manual, which it downloads from GitHub the
first time: with a connection, ask again. If the manual does not say it, the assistant says so; the whole wiki is at
https://github.com/monitoreo-obsnev/monitoreo/wiki.

**The model shows as not downloaded** (or says "The model ... has to be downloaded"). Press **Install** (or **Download**) in **Settings**: the first time it downloads
about 5 GB. If the download fails, check the connection and the free disk space (at least 10 GB) and press again (the
model continues where it stopped).

**"Ollama does not start: see ...".** The log of the engine is in `~/MonitorEO/ollama/ollama.log`. If you already have the Ollama
application, open it and open the assistant again: it will use it. On a system for which MonitorEO has no Ollama (e.g.
Windows on ARM), install it from [ollama.com](https://ollama.com/download).

**"Ollama does not answer at http://server:11434".** With an Ollama on another computer (`"ollama"` in
`~/MonitorEO/assistant.json`), check that that server is on and reachable.

**"before computing with your project, sign in with your Google account...".** You typed a project in **Your project** without signing in: press
**Use my Google account**, or leave the project empty and press **Save** to compute with the shared account of
MonitorEO.

**"ERROR: the port 8765 is in use".** Another program uses that port: start with `monitoreo assistant --port 8800`.

**"This page is of an earlier session of the assistant".** The assistant was closed or restarted: close the tab and
open the assistant again (double click on **MonitorEO AI Assistant** on the Desktop or `monitoreo assistant`).

**A computation takes long and I want to ask for something else.** Click **Stop** (the button **Send** while the
assistant answers): it stops the answer and the computation in Earth Engine, and you can write another request at
once, for example with a shorter period or a sensor of coarser pixels.

**A map comes without its image, with «has no preview image».** Earth Engine could not make the PNG preview in 5
minutes (before, the map failed with «HTTPError: HTTP Error 400: Bad Request»). The map is in the panel of the maps;
for the report, click **Add this view to the report**.

**The map comes out gray or without the Earth Engine layer.** Earth Engine maps expire after a few hours: the assistant
asks for them again when you move around the map. If it is still not visible, ask for the map again. The **PNOA orthophoto (Spain only)** background only covers Spain: outside it, choose **Sentinel-2 cloudless (EOX, whole world)**.

**A layer cannot be read.** It must have polygons and a coordinate system (the `.prj` of a shapefile, which goes inside
the `.zip`). Reading layers needs GDAL: use the conda environment.

**A document cannot be read.** The message says why: a scanned PDF has no text (run it through OCR or copy what matters
to a `.txt`); a PDF with a password, save it without one; the old `.doc`, `.xls` and `.pptx`, save them as PDF, `.docx`,
`.xlsx` or CSV. PDFs need the package `pypdf`, which the assistant installs when it opens: if it says it is missing,
close it and open it again and, if it is still missing (a network that does not reach PyPI), install it with
`pip install pypdf` in the MonitorEO environment. If the documents go over 10 MB, remove some (× in **Documents**). See
[Your documents](Assistant#your-documents-reports-and-tables).

**The assistant mistakes the area or the options.** Look at **How it is computed** on the result card and ask it to
repeat with the right ones (for example, the WDPA of the area you want); pressing the area in the search list avoids most
of the confusion.

## R

**"the Python package monitoreo is not in the Python of reticulate".** R is using another Python. Set
`RETICULATE_PYTHON` to the path of the Python of the conda environment **before** `library(monitoreo)` (best in
`~/.Renviron`) and restart R, or install the package in the Python of reticulate with `mo_install()`.

**"RETICULATE_PYTHON is ..., but reticulate did not start it and uses ..."** (or *"Unable to find conda binary"*). R does not
compute with the Python that you chose: it is an error if the other one has no monitoreo, and a warning if it has, with the version
that computes, maybe not the one you expect. Usually the environment is of micromamba, without the `conda` command that reticulate looks for. Set also `RETICULATE_CONDA` to the path of
the micromamba program (`echo $MAMBA_EXE` in a terminal gives it), in `~/.Renviron`, and restart R.

**Searches with accents or special letters find nothing** (`mo_protected_areas("Doñana")`). The R session is not in UTF-8
(`Sys.getlocale()`). R 4.2 or later on Windows and RStudio use UTF-8; in a terminal, define `LANG=en_US.UTF-8`.

## QGIS

**The plugin does not appear after installing the zip.** Enable it in **Plugins > Manage and Install Plugins >
Installed**. If it gives an error when loading, uninstall it, restart QGIS and install the zip again.

**"The chart of this result needs matplotlib, which this QGIS does not have."** The QGIS of conda-forge comes without
matplotlib. The plugin draws the time series and the anomalies itself; the other results have their table and their CSV. To
have all the charts, close QGIS and install it in the environment of QGIS: `conda install -c conda-forge matplotlib-base`.

**The layer is added but cannot be seen.** Check that the map is centered on the region (the plugin does it when adding
it) and that the layer is switched on in the layers panel. A region of more than 4 million pixels is not computed: a
warning says what to change ([QGIS plugin](QGIS-plugin#4-add-the-map)); if the map cannot be downloaded, the plugin adds the Earth Engine tiles, which only have colors.

**Identify Features gives no values.** It works with GeoTIFF layers (the normal case). Earth Engine tile layers (the fallback when
the download fails) have no values: use **Export to Google Drive**.

**Layer is greyed out (no true colour).** Its tooltip says why: the variable is a fixed layer, its images have no
red, green and blue bands (only those of Sentinel-2 and Landsat and the cloud frequency of MODIS have them) or
**Compare with** is checked, and the map is then a difference. With **Both**, if only the true colour fails, the index
is added with a warning ([QGIS plugin](QGIS-plugin#4-add-the-map)).

**«Not computed. At 10 m, the pixels of the data, the map would have...».** The maps of the plugin are always at the
resolution of the data and have at most 4 million pixels. The warning says by what percentage the region exceeds the
limit and what to change: another sensor of the variable whose map fits, a smaller region (at most the percentage of its
extent it says) or **Export to Google Drive**, with no limit ([QGIS plugin](QGIS-plugin#4-add-the-map)).

**QGIS closes or freezes when computing.** Update the plugin to the latest version: the first versions drew the charts
outside the main thread, which in QGIS 4 for macOS could close QGIS.

Another problem? Open an [issue](https://github.com/monitoreo-obsnev/monitoreo/issues) with the tool, the version
(`monitoreo --version` or that of the plugin) and the error message.
