*[Versión en español](App-de-Earth-Engine)*

# Earth Engine app

**https://ee-ugr-default-project.projects.earthengine.app/view/monitoreo**

The MonitorEO app is used in the browser: there is nothing to install and no need for an Earth Engine account, because
it computes with the Google Cloud project of MonitorEO. It has almost everything of the [QGIS plugin](QGIS-plugin): maps,
time series, trends, comparison of periods and burn severity, with the same variables, filters and options (see
[Concepts](Concepts)). It gives the same results as the Python package: the same computation in both tools gives the
same values (the tests of the repository check it).

It opens in English; the button **Español** / **English** (top right of the panel) switches the language.

On a phone, or in a window less than 800 pixels wide, the panel, the map and the results take the whole width, one at a
time: **Map** (on top of the panel and of the results) shows the map, **☰ Options** (on the map and on top of the
results) goes back to the panel, and **Results** (on the map and on top of the panel) shows the last answer, which opens
by itself when you compute something. Choose the region and compute in the panel, then look at the map and the results.
In a wider window all three are side by side.

## The panel

Each group of the panel is a **section** folded under its title: a button **▸ Title** that opens it (**▾ Title**)
and closes it again. At first only **Region** and **Variable and period** are open; the others (**Pixel filters**,
**Map**, **Area by class**, **Gradients**, **Animation**, **Time series**, **Trends**, **Change map**, **Burn severity of a fire**,
**Parameters of the analysis** and **About MonitorEO**) are folded, so that you open only the one you want to use. A
section closed keeps what you set in it, and **Apply parameters** opens the section of the analysis it sets. In
**Pixel filters** are the filters of the pixels, the land cover mask and the condition **Only the pixels where**.

From top to bottom:

- Under the subtitle, the **first steps**: choose a region (search an area and choose it in the list, or another kind
  of region), then the variable and its period, then open **Map**, **Time series** or another analysis and click its
  button. Below, the version of MonitorEO of the app and the date it was released, e.g. **MonitorEO 0.3.41 ·
  released 2026-11-13**.
- **Suggest a change or report an error**: shows two links, a new issue on GitHub (public, with a GitHub account; you
  can paste screenshots) and the anonymous form (no account, name or email), both filled with the app and its version.
- **Theme**: Vegetation, Water, Snow, Fire, Energy and temperature, Atmosphere, Climate, Terrain, Ecosystems or **All
  the variables**. The **Variable** list shows those of the theme; the section **Burn severity of a fire** is there with
  every theme, open in **Fire** (and in **All the variables**) and folded in the others. The chlorophyll-a of MODIS has
  two entries, **MODIS-Aqua/L3SMI** and **MODIS-Terra/L3SMI**, by their collection. The themes **Earth Engine data (by its ID)** and **GEE Community Catalog**
  compute, instead of a variable, any image or collection of Earth Engine (see
  [Earth Engine data by its ID](#earth-engine-data-by-its-id)).
- **Region**: a **Protected area (WDPA)** (type part of the name, with or without accents, **Search** and choose it; large ones take a few seconds
  to load; **Ramsar sites only** keeps only the Ramsar sites), an **Administrative unit** (level 1 or 2 of FAO GAUL
  2025, by name and, optionally, country, or level 3, a [municipality of Spain](Concepts#municipalities-of-spain) of
  the IGN, by name or code of the INE, with the credit of its data under the region), the **Ecoregion** of RESOLVE 2017, the **Biome** or the **Island** where you click on
  the map, a **Sea or ocean (IHO)** (see below), the **Map view** or a **Drawn polygon** (one
  click per vertex and double-click to close it). Below, its area is shown; while a search or the region is loading,
  it says so there (*Searching…*, *Loading the region…*), and the results beside the map stay as they are. Until
  the area of the region chosen appears, the buttons compute nothing and say so (*The region chosen is still loading,
  and nothing was computed…*): press them again then. A
  computation that is running when the region changes stops, and says so. The map
  frames the region when it is loaded, and again when the results open or close beside it (the map gets narrower or
  wider), unless you moved or zoomed the map in the meantime. A whole biome spans continents, so
  **Biome** keeps its part in the map view (*Click on the map over the biome: its part in the map view (a whole biome
  spans continents).*): the region is named by the name of the biome followed by `· Map view`, and the limit of the app
  (100,000 km², or more with MODIS or the climate: see [Limits](#limits)) applies to that part, so zoom in if it is too
  big. There is no biome in the sea (*No biome at that point (the sea?).*). See [Concepts](Concepts#biomes).
- **Sea or ocean (IHO)**: one of the 101 sea areas of the International Hydrographic Organization, of Marine Regions
  ([oceans and seas](Concepts#oceans-and-seas)): type its English name (e.g. `Alboran`), **Search** and choose it in
  **Choose the sea** (each with its area and its MRGID), or click on the map over the sea: the sea at that point. The
  credit of Marine Regions is shown under the region. The oceans are what is left of them out of their seas (the North
  Atlantic Ocean has neither the North Sea nor the Mediterranean), and the whole Mediterranean is several sea areas.
  Over the open sea only the chlorophyll-a of MODIS (`Chl-a · Modis`) has data; the other variables are of the land
  (Sentinel-2 and Landsat only see the coastal waters), and their results over a sea carry a warning. Most seas are
  [large areas](Concepts#large-areas): only with data of pixels of 250 m or more, on pixels of 1 to 10 km (see
  [Limits](#limits)).
- **Land cover mask**, in **Pixel filters**: **Leave out some land covers or keep only them** unfolds the map (ESA
  WorldCover, Dynamic World, CORINE Land Cover or MODIS MCD12Q1), its **Year of the map**, what to do (**Leave out the pixels of
  these land covers** or **Only the pixels of these land covers**) and a box for each land cover, with the classes of the map in it (e.g. *Water (511, 512, 521, 522, 523)* in CORINE). Under each one, **Show the classes of the map in each** lists
  its classes, to check only some, such as *312 Coniferous forest* without *324 Transitional woodland-shrub*; the
  classes checked are of that map, so another map keeps only the broad land covers checked. Every map,
  series, trend, comparison and fire uses only the pixels that remain, and their titles say which land covers were left out or
  kept
  ([Concepts](Concepts#land-cover-mask)).
- **Variable**: variable, sensor, pixel and collection (the LSWI also with its other names, *LSWI (= NDMI, NDII)*, for the
  search of the list); below, its name, unit, dates and formula. The elevation and
  the slope (sensor `Copernicus`) and the topographic wetness index (`TWI · MERIT Hydro`, 90 m, unitless: see
  [Concepts](Concepts#twi-topographic-wetness-index)) are fixed layers, without dates: the period, the filters, the
  metrics, the time series and the trends are greyed out, and only the map (and its GeoTIFF) is computed. The theme
  **Ecosystems** has the ecoregions and biomes of RESOLVE Ecoregions 2017 (`ECOREGION · RESOLVE` and
  `BIOME · RESOLVE`, 1 km), **categorical** fixed layers: a note says that their values are class codes, not quantities
  (*Categorical layer: its values are class codes, not quantities. ...*). Their map has the colour of each class and the
  legend of those in the region, **Area by class** gives the area of each one, in **Gradients** their classes are zones
  and **Only the pixels where** keeps or leaves out some; they have no profiles (see
  [Concepts](Concepts#ecoregion-and-biome-ecoregions-and-biomes)).
- **Period (YYYY-MM-DD)**, with two boxes: **Only this season of each year (MM-DD)** and **Compare with another
  period**. A day that does not exist (`2025-02-30`, `2025-13-01`, a season `06-31`) is refused, *Not a valid date*,
  and nothing is computed, as in the other tools; the season may end on `02-29`, the 28th in common years. A period that
  ends before it begins says so in the language of the panel. The charts of the time series show the first day of each
  step (that of the CSV), whatever the time zone of the computer.
- **Remove pixels with**: the filters for **clouds and shadows**, **water**, **snow** and **aerosols**. When you choose a variable, the ones that
  remove what it measures are unchecked (water with the NDWI, snow with the NDSI). With the snow cover frequency (SCF) and the snow cover days (SCD)
  they are fixed: all of them greyed out, with clouds and water checked. With a variable of Landsat that is a
  reflectance (NDVI, EVI, NBR...), the box **topographic correction SCS+C of Landsat** (unchecked) corrects its images
  for the relief, to compare slopes facing the sun and facing away: see
  [Topographic correction](Concepts#topographic-correction) (Sentinel-2 comes already corrected). With a variable of
  Sentinel-2 or Landsat that does not measure water, the box **snow also by its NDSI ≥ 0.4** (unchecked; enabled with
  the snow filter) also removes the patches of snow that the quality band misses: see
  [Per-pixel filters](Concepts#per-pixel-filters). With the daily NDWI or LSWI of MODIS (`MOD09GA`, `MYD09GA`), the box
  **only the pixels seen at a view zenith angle of at most (degrees):** (checked, 40) and its degrees: see
  [Daily NDWI and LSWI of MODIS](Concepts#daily-ndwi-and-lswi-of-modis). The list **water:** chooses which water is removed, in every
  analysis: that flagged in each image (the default), the permanent water of the JRC Global Surface Water (the default
  of the fires; after a fire, the flags take the dark ash for water) or none.
- **Only the pixels where**: with **a variable is between two values**, a variable and its min and max (empty: no
  limit), e.g. `ELEVATION · Copernicus` between `1500` and nothing, or `TWI · MERIT Hydro` from `10` (the wet valley
  bottoms); with dates, its mean over the period. Maps, series, trends, comparisons and fires keep only those pixels
  ([Concepts](Concepts#filtering-the-study-area)). With a categorical layer (`ECOREGION` or `BIOME`), instead of the
  min and max, **is one of the classes** or **is none of the classes** and their codes (**codes, e.g. 12, 4**); **find a
  class by its name** gives the codes of those with those words, and with BIOME all the biomes are listed below with
  their codes (e.g. `12` for the Mediterranean one). A pixel is kept when the classes kept cover half of it or more.
  The **?** button beside the title explains what it does, with examples, and links to
  [Filtering the study area](Concepts#filtering-the-study-area).
- **Map**: **Metric**, **Temporal aggregation** (**Whole period**, **Each year, then between years**...), **Layer**
  (**Index**, **True colour (RGB)** or **Both**: see [True colour](#true-colour)), **Colour range (percentiles)** with
  **Min** and **Max** (see [The colours of the maps](#the-colours-of-the-maps)) and **Add to the map**.
- **Area by class**: **Classes of** a land cover map (**Map and year**), of the variable cut at some values (**Breaks**,
  with the options of **Map**) or of its trend (with the options of **Trends**, significant with p < 0.05 or at the false discovery rate ticked there or here; a line says
  [how many hectares chance alone would give](Concepts#hectares-expected-by-chance-in-the-trend)); **Compute the areas** gives a bar
  chart, the hectares and % of each class (those of breaks with the colours that the map has at
  their values, as the other tools), and its CSV; with **Breaks**, **A table of** each year, month or 16 days gives them
  through time, with a chart per class and its first, lowest, highest and last step, with the trend if they are 10 years or more (see
  [Concepts](Concepts#area-by-class-through-time)); with a land cover map, **Its changes to** another year (two
different years: when it is ticked, the first one is the year before the other) gives a chart of each region (a stacked
bar per broad land cover of the first year, split by its land cover in the other year, each in its colour), the
hectares of each pair of broad land covers and the changed area (each pair of classes in the CSV). With `ECOREGION` or `BIOME` as the
variable, **The classes of a categorical layer** gives its own classes with area in the region, each with its colour,
and with the ecoregions also a table of the hectares of each biome. See [Concepts](Concepts#area-by-class).
- **Gradients**: **Bands of** a fixed layer (ELEVATION by default) cut at the values written: **Statistics of each band**
  gives a chart of the median of each band, the percentiles 25, 50 and 75 and the mean of the map (with the options of
  **Map**), and its CSV. **Draw a line and its profile**: draw a line on the map (a click per vertex, a double click to
  end it) and get the map and the elevation along it. **Bands of** offers the fixed layers: the elevation, the slope,
  the TWI, those of WorldClim and also `ECOREGION` and `BIOME`, whose classes are the zones, without breaks (*%s by
  classes of %s*: the percentiles 25, 50 and 75 and the mean of the map in each class with pixels in the region, in a
  table, and its CSV), and the land cover maps, with their year in the place of the breaks: the same for each of their
  broad land covers. A categorical layer as the variable has no percentiles by zones (its statistic is the majority
  class, in the Python package `region_stats`) nor a profile. See
  [Concepts](Concepts#gradients-elevation-bands-and-profiles). **Statistics of the region**, next to **Statistics of each
  band**, gives the statistics of the map over the whole region, without bands: the mean, standard deviation,
  coefficient of variation (%), minimum, percentiles 5, 50 and 95, maximum and pixels with a value of each region (as
  `region_stats` without `zones` in the package), in a table and its CSV; not for a categorical variable.

- **Animation (timelapse)**: **A frame per** (**Year**, **Month** or **16 days**), **Metric of each frame** and **Make
  the animation**: it plays the frames in the panel of results, with **Same colours in every frame** (checked by
  default) with the same colours in every frame (from the lowest to the highest of the
  percentiles of all the frames, in the legend) or, unchecked, each one with its own colours (the percentiles of **Colour
  range** of its values; its range, next to the slider and in the list of their dates), and the list of their dates, and **Download the GIF** prepares a link to
  it (without the dates written on it: the GIF of the other tools has them). See
  [Concepts](Concepts#animations-timelapses).
- **Sum**, in the lists of the metrics of the images, is offered only for ET, PRECIP, PET, AET and CWD, whose sum is a
  total (e.g. **Step** annual and **Sum**, the total of each year). See [Concepts](Concepts#climate-precipitation-temperature-and-water-balance).
- **Time series**: **Step**, **Metric of each step**, **Statistic of the region**, **A line per year, over the days of
  the year** (to compare the years: a chart for each polygon, and the year and the day of the year in the CSV) and
  **Compute the time series**. The snow cover days (SCD) come with a bar per step and their table under it (region,
  date, value, images and valid pixels); with the daily **Step**, a bar per day with images: the share of its clear
  pixels with snow, from 0 to 1 day. With
  **Compare with another period** checked, it compares the two periods by month, 16 days or year (with the annual
  step, the value of each year and the mean of each period); the CSV has the standard deviation between the years of each.
  **Count images and observations** gives, before computing a series, the images of each step and their valid
  observations after the pixel filters (bars) and the fraction of the region with at least one (a line, with one
  region), a summary per region, the table and its CSV (`image_count`; see
  [How many images a period has](Concepts#how-many-images-a-period-has)).
  - With **A line per year, over the days of the year** checked, **Metric between years** (**A line per year**, or a
    metric: mean, median, minimum, maximum, percentiles, standard deviation or coefficient of variation) and **Other
    index (right axis)** (**None**, or another variable of the catalog with dates, e.g. the NDVI with the NDSI) make the
    **seasonal profile** instead: a line per variable over the days of the year, for each step of the year the metric
    between the years of its values (the median, if only the other index is chosen), the other index computed as the
    first one (region, period, season, step, metrics, pixel filters, without that of what it measures, e.g. the snow of
    the NDSI, which still removes the snow of the NDVI; with the SCF, the CF or data by ID in the panel, whose filters
    are greyed out, those checked before choosing them, or else its default ones) on a right axis, each
    axis in the colour of its line and from the minimum to the maximum of the values of its variable; a
    chart for each polygon, and the CSV of the profile (a row per polygon, variable and step of the year, with
    `n_years`, the years with a value).
    See [Concepts](Concepts#seasonal-profile-of-one-or-two-variables).
- The metrics (of the map, of each step and between years) and the statistic of the region are, for any variable, the
  mean, median, minimum, maximum, percentiles, standard deviation and **Coefficient of variation (%)** (100 × standard
  deviation / mean; see [Concepts](Concepts#standard-deviation-and-coefficient-of-variation)); the burn severity of
  the RBR and the RdNBR also gives their standard deviation and coefficient of variation.
- **Trends (Mann-Kendall and Sen)**: **Trend table** of the region and **Trend map** of a part of the year (**Part of the year of the map**; Sen's
  slope, τ, Z, p-value, initial value or years with data), with the **Colour range** of **Map**: the slope and Z,
  symmetric around 0; τ (−1 to 1) and the p-value (0 to 0.1), with fixed colours. The table also gives p (MK-AR1),
  the p-value corrected if each year depends on the one before, and φ, how much it does, with a warning if a trend stops being
  significant; with the annual step, the trend with the other metric of each year, the median if you chose the mean or the reverse, with a warning if
  [the result changes](Concepts#does-the-trend-depend-on-the-metric-of-each-year); and, with 20 years with data or more, whether the trend changes within the period (**changes about**, and the slope **until then** and
  **since then**, drawn in the chart; see [Concepts](Concepts#does-the-trend-change-within-the-period)). **Test**: Mann-Kendall, or corrected for the autocorrelation of the yearly values, MK-AR1 (the one we recommend),
  Hamed-Rao or TFPW (see
  [Concepts](Concepts#autocorrelated-yearly-values-mk-ar1-hamed-rao-and-tfpw)). **Only pixels with a significant trend
  (p < 0.05)**, or **Or those significant at a false discovery rate q =** (0.1 by default): Earth Engine first computes
  the threshold p\* of Benjamini-Hochberg from the p-values of the region, and the name of the layer gives it with the
  pixels kept (see [Concepts](Concepts#false-discovery-rate-of-the-trend-maps)); the parameters keep it as `fdr`.
  **Years with data of each pixel (map)** leaves out the pixels with fewer years (empty: 8 in a long period), and a
  warning says how many (see [Concepts](Concepts#seasonal-trends-mann-kendall-and-sen)).
  With the step **The year**, **Each year from its months (annual step)** computes each year from its monthly anomalies,
  every month weighing the same (the mean of the climatologies of the months plus the mean anomaly of the months of
  that year; a year needs half of the months with values), in the table and on each pixel of the map, so that a year
  with gaps in winter or summer is not biased (`deseasonalize` in the parameters; see
  [Concepts](Concepts#seasonal-trends-mann-kendall-and-sen)).
  **Without the tide (yearly mean; Sentinel-2 and Landsat)**, also in **Time series** with an annual step, takes the cycle of the tide
  out of the yearly values of a salt marsh or a tidal flat, if the images show it (`tide` in the parameters; see
  [Concepts](Concepts#tides)). It computes each image, so it takes longer, and is not for the trend map nor the table by zones.
  **by the bands of Gradients** gives the **Trend table** of each band or land cover chosen in **Bands of**, in
  **Gradients**, and under it whether they differ: the trend of the yearly difference between each pair (see
  [Concepts](Concepts#trends-by-zones-does-the-trend-depend-on-the-elevation)).
- **Change map (LandTrendr)**: when each pixel changed and how much, from one value a year of the period and the season
  (15 years or more; 6 at least). **Direction** (a decrease or an increase), **Smallest change** (in the unit of the
  variable: choose it from an undisturbed area, as every pixel has some change), **Of several changes** (the greatest, the
  fastest or the newest), **Years that it lasts, at most** (3: only the abrupt ones, fires or fellings, which a slow
  decline of the same pixel hides) and **Started between the years**. **Change map** colours the pixels by the first year
  of their change (**Query pixel** gives the other bands) and gives a table of the hectares of each year, the abrupt
  changes apart from the gradual ones, and its CSV; a year such as 2011-2013 means a gap of the images, and the change
  started in one of those years, and **≤ 1986** that it left from the first year with data and its start was not seen (when
  more than 20 % of the area is so, a warning gives the years for **Started between the years**). Over a large area the hectares come from bigger pixels than those of the map (`breaks_map`
  in the parameters; see [Concepts](Concepts#the-greatest-change-of-each-pixel-landtrendr)).
- **Standardized anomalies (z)**: with the **Step**, **Metric of each step** and **Statistic of the region** of **Time
  series**, a **Reference period** (at least 3 years, as two dates or two years; empty: the whole period; one that begins before the period makes
  the series start with it) and a **Threshold
  |z|** (1.5 by default), **Compute the anomalies** gives a bar chart of the z of each step (its value minus the mean of
  the same part of the year in the reference, divided by its standard deviation) with lines at ± the threshold, a
  summary of each region, the table of the episodes (consecutive steps beyond the threshold with the same sign: their
  start, end, steps, peak, intensity and mean z) and the CSV of the anomalies and of the episodes (`anomalies` in the
  parameters; see [Concepts](Concepts#standardized-anomalies)). Under the episodes, **Map of the episode** maps where
  the episode chosen (that of the greatest intensity first) was: the standardized anomaly of each pixel in its days against the reference
  years; it sets the dates, the season and **Compare with** (in z) of the panel (put them back before another series
  or anomalies).
- **Burn severity of a fire (dNBR, RBR or RdNBR)**: **Index**, **Sensor** and periods **Before the fire** and **After the fire**; **Compute the severity** gives the map of the USGS classes
  and the area of each one with the dNBR, the continuous map of the RBR and its statistics (see
  [Concepts](Concepts#rbr-relativized-burn-ratio)), or, with **RdNBR (Miller & Thode 2007 classes)**, the map of the
  classes of Miller and Thode (2007) (and, in the list of layers, the continuous RdNBR under them), the hectares of
  each class, the changed area (RdNBR ≥ 0.069), the statistics of the RdNBR and its references (see
  [Concepts](Concepts#rdnbr-relative-dnbr-miller-and-thode-2007)). For the classes of the RdNBR, the period after
  goes about one year after the fire, in the same season as the period before. Only with the RdNBR, **Sensor** also
  offers **MODIS Terra (500 m)** (since 2000) and **MODIS Aqua (500 m)** (since July 2002), for large fires, with
  approximate classes. **Metric of the images of each period** (the median by default; the mean, the minimum, the
  maximum or a percentile) and **Only this season of each year, in both periods (MM-DD)** go in the parameters as
  `metric` and `season`.
  With the three indices, the result gives the hectares **Without data** of each region, which are not in the other figures, and a
  warning from 5 % ([Concepts](Concepts#burn-severity-dnbr)).
  Under each result, **Perimeter of the burned area**: **Compute the perimeter** draws the outline of the burned
  polygons (from the value of **Burned from**, empty for that of the classes of the index; the RBR needs it; without
  the patches and islands of less than **smallest** ha), gives their hectares, links to download it as GeoJSON or KML
  and **Use as the region**, which makes it the region of the next analyses (see
  [Concepts](Concepts#perimeter-of-the-burned-area)).
- **Recovery after a disturbance**: **Date of the event (YYYY-MM-DD)**, **Step**, **Reference years** (3 by default),
  **Equilibrium (relative change)** (0.05) and **Direction of the change** (that of the first year by default, or a
  decrease or an increase when it is known); **Compute the recovery** gives the series of the affected region without its
  seasonality (STL), its trend, the reference interval and the metrics of Marcos et al. (2023), with the period,
  season, metric, statistic and pixel filters of the panel. The control (optional): **Use this region as the control**
  with another region chosen, or **Control ring around the region** (with **Gap (m)** and **Width (m)**), one or the
  other; with it, also the series of the control and the difference affected − control (BACI); the app warns when the ring
  has fewer than 30 pixels and proposes a wider one, but cannot look for other fires inside it. The same ring checkbox
  is in **Time series** (see [Concepts](Concepts#recovery-after-a-disturbance)). The map of the recovery on each pixel
  is not in the app. Its parameters (`recovery_metrics`) keep the event, the step, the metric, the statistic, the
  reference years, the equilibrium and the ring; a control chosen as another region is not kept (it is a drawn region).
  **Apply parameters** takes `affected` and `control` when the region is a GeoJSON with both features (as a recipe
  gives them): the affected one becomes the region and the other the control, and its parameters give them back; it
  lists `pairs`, and `affected` and `control` of another kind of region, as not applied. A region of several parts is one
  affected area in the app; its parameters note that the other tools need `affected` (the name of the affected part)
  or a region of one part.
- **About MonitorEO**: funding, **How to cite** and links.

The results appear in a panel to the right of the map: the chart, the table and the buttons **Download CSV** and
**Download GeoTIFF**, which prepare a download link. The GeoTIFF is in the UTM projection of the center of the region
(or in EPSG:6933, an equal-area projection, if the region spans more than 40° of longitude, as in the other tools: see
[Concepts](Concepts#projection-of-the-computations)), with NoData -9999, and with larger pixels than those of the data
if the region is large (of 1 to 10 km at least in a [large area](Concepts#large-areas), of more than 100,000 km²). The ⤢
button of a chart opens it in another tab, from where it can be downloaded as an image.

Under the result, a line says which data its values come from (*Data: COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2
MSI, Level-2A (SR))*: the collections and their product level; also those of the elevation of a profile and of the layer
of the zones of the statistics of each band). A period that ends before the first image of the data, falls between
Landsat 5 and Landsat 8 or begins after today is refused, with their dates; one that begins before the first image (the
Sentinel-2 surface reflectance, Level-2A, starts on 2017-03-28) or ends after the last one of data that ended is
computed, with a warning in orange (⚠) over the result that says which days have no data, also over «No data in that
period.» (see [Concepts](Concepts#the-dates-of-the-data)). Those of a condition of «Only the pixels where» begin with
«where, the condition on ...»: they are about the variable of that condition, not the result. The dates of the data of
Earth Engine given by their ID are not checked in the app (the other tools check them with the Earth Engine data
catalog).

The map of a categorical layer (`ECOREGION`, `BIOME`) has the colour of each class and, in the legend, its classes in
the region with their code and name (at most 25, and then *and N more classes*); the result says how many there are
(*N classes in the region.*) and its GeoTIFF holds the codes (the majority class on pixels larger than those of the
layer).

### Swipe and frames

With **Compare with another period**, the result of **Add to the map** has **Swipe: the two periods side by side**: the
reference period on the left and the other one on the right, in two maps that move together, with the same colours (from
the percentiles of **Colour range** of both periods, 1 and 99 by default; of only one if the other has no pixels, and
those of the catalog if neither has them; or **Min** and **Max**, if given) and their colour bar on the left map. **Back
to one map**, **Close** or any other result return to the map of the app, with its legend (that of the difference). The
result of **Make the animation** has a slider, **Frame on the map**, that shows each frame on the map, cut to the region
(the base map around it stays visible).

### True colour

With **Layer** at **True colour (RGB)**, **Add to the map** adds the true colour of the same images and pixels as the
map (sensor, period, season, pixel filters and **Only the pixels where**), with the same **Metric**, **Temporal
aggregation** and **Metric between years** (see [Concepts](Concepts#true-colour-rgb-of-the-images)): a layer whose
name ends in `· True colour (RGB)`, with the bands red, green and blue stretched together from the lowest percentile 2
to the highest percentile 98 of the three over the region (or the percentiles of **Colour range**, if changed; it
takes no **Min** nor **Max**). The legend reads *True colour (red, green, blue):
reflectance from* min *to* max (from 0 to 0.3, with a note, if Earth Engine cannot compute the percentiles), and
**Download GeoTIFF of the true colour (bands red, green, blue)** gives its GeoTIFF: three float32 bands of surface
reflectance, NoData -9999. With **Both**, the true colour goes under the index, which hides it until you switch the
index off or make it transparent in the **Layers** menu of the map; the legend has the colour bar of the index and,
below, the line of the true colour.

**Layer** is greyed out at **Index**, with a note that says why, in the fixed layers, in the variables without true
colour (only those of Sentinel-2 and Landsat and the cloud frequency of MODIS have it), with **Compare with another
period** checked (the map is the difference of the two periods) and with the metrics that give no colours (the
standard deviation or the count, also between years). The trend map and the burn severity have no **Layer**.

### Query pixel

The button **Query pixel**, at the bottom right of the map, turns the query on and off. On, a click on the map is not a
region: it gives, under the button, the value at that point of each layer of the results shown on the map (the index,
the trend with its bands, the comparison, the burn severity...), at the scale of the map view, as the Inspector of the
Code Editor (zoom in to read the pixel of the data); a map of classes gives the code of the class (its name is in the
legend). The outlines of the region, of the control ring and of the burnt areas are left out. If a time series was
computed in that region, it also draws the series of that pixel with the same data, dates, step and metric: the value of
the pixel at the scale of that series (said under the chart), not the statistic of the region. While a pixel is being
computed, a click on another one is left out (the app says so): wait for its values and its series. Each click asks Earth Engine for those values with your account; the
series of a pixel takes as long as a short series. Off, a click chooses the regions again (ecoregion, biome, island,
sea).

### The colours of the maps

The colour ramp of every map (also the comparison, the trend map, each frame of the animation and the true colour) is
stretched between the percentiles 1 and 99 of its own values over the region (see [Concepts](Concepts#map-colours)). In
the options of **Map**, **Colour range (percentiles)** gives two other percentiles, and **Min** and **Max** (optional),
the values of the first and of the last colour (with only one of them, the other end comes from its percentile; if it
goes beyond the other end, an error says so); they also hold for **Trends** and **Animation** (*Colours: the colour
range of Map.*). For example, the NDVI of the summer between its percentiles 2 and 98: write `2` and `98` in **Colour
range** and click **Add to the map**; and an animation with each frame with its own colours: uncheck **Same colours
in every frame** (checked by default) and click **Make the animation**.

Under the colour bar, the legend says how it was stretched, e.g. *Colours: p2–p98 of the map over the region.*,
*Colours: symmetric around 0, up to the largest of |p1| and |p99| of the difference over the region.* or *Colours:
range given (Min and Max).*; if Earth Engine cannot compute the percentiles, the range of the catalog, with a note. The
true colour keeps its percentiles 2 and 98 unless those of **Colour range** are changed, and takes no **Min** nor
**Max**; the classes, the burn severity and the τ and p-value of a trend keep their fixed colours.

## Earth Engine data by its ID

The themes **Earth Engine data (by its ID)** and **GEE Community Catalog**, in **Theme** after **Ecosystems**, compute any
image or collection of images of Earth Engine instead of a variable of the catalog, with the same values as the other
tools (see [Concepts](Concepts#earth-engine-data-by-its-id)). With **Earth Engine data (by its ID)**, instead of the
list of variables:

- **Earth Engine ID**: the ID of the image or the collection, as in the page of the dataset
  (`IDAHO_EPSCOR/TERRACLIMATE`), and **Read**, which asks Earth Engine what it is: an image or a collection, its bands
  and their pixel. Under it, its title, its source (Earth Engine data catalog, GEE Community Catalog or Earth Engine
  asset), whether it is an image or a collection, its licence (that of the GEE Community Catalog; for the others, in
  its page) and the link **Page of the dataset**. If Earth Engine cannot read it, the error stays in red under the ID
  (and in the results, unless you have computed something since).
- **Band**: one of its bands, with its pixel size: those of its first image. A collection whose bands change from image to image (Sentinel-1: `VV` and `VH`, or `HH` and `HV`) may have more than the app lists; the QGIS plugin and the other tools list all of them (from the record of the Earth Engine data catalog).
- **Combine bands**, when the ID has more than one band: **One band**, **Sum of the bands** or **Mean of the bands** on
  each pixel. With the sum or the mean, **Band** becomes **Bands**, a box per band with its pixel size: check two or
  more (else *Check two or more bands to combine them (or choose One band).*). Each band × scale + offset and then, on
  each pixel with data in all of them, their sum or their mean, in the unit of the bands (12 monthly bands in mm sum to
  mm), on the pixels of the first; a note warns if the bands checked have pixels of different sizes. See
  [Concepts](Concepts#several-bands-their-sum-or-their-mean).
- **Use as**: **Images with dates (collection)** or **Fixed image (image)**. **Read** proposes one; an image, or a
  collection of tiles without dates such as a DEM, can only be a fixed image (the list is greyed out).
- **Band scale**, **Band offset** and **Unit (UDUNITS)**: as the page of the dataset says (e.g. `0.1` and `degC` for
  `bio01` of WorldClim, stored in tenths of a degree). **Read** leaves them empty: unlike the
  [QGIS plugin](QGIS-plugin#earth-engine-data-by-its-id), the app does not read the record of the Earth Engine data
  catalog. Empty, the values as they are stored and without unit. The unit is checked as in the other tools: `°C` or
  `C` is `degC`, `unitless` is `1`, and the code of a variable (`NDVI`) is not a unit.

The app has no `terrain` (the slope or the aspect of a DEM given by its ID): compute them in another tool, e.g.
[Python](Python-package#13-other-earth-engine-data-by-its-id) or the
[assistant](Assistant#other-earth-engine-data).

Then the map, the time series, the trends and the comparison of periods work as with a variable, except:

- **Remove pixels with** is greyed out: these data keep only their own mask.
- With **Fixed image (image)**, as with the elevation, the period, the metrics, the time series and the trends are
  greyed out: only the map and its GeoTIFF.
- **Layer** stays at **Index** (the true colour is only for the variables of the catalog), and **Only the pixels where**
  stays: its conditions are variables of the catalog.
- Bands with classes or bit flags (land covers, quality) are codes, not quantities: their mean or median mean
  nothing; use **Minimum** or **Maximum** (the app has no mode).
- Collections of images with pixels of 20 m or less (such as Sentinel-2 or Sentinel-1 by their ID) only for regions up
  to 5,000 km², as Sentinel-2 in the catalog ([Limits](#limits)); a fixed image, in any region of the app.

The app computes with the project of MonitorEO, so it reads **public data only**: the Earth Engine data catalog, the
GEE Community Catalog and the assets that their owner shares with anyone. For your own assets, use another tool with your
account (e.g. the [QGIS plugin](QGIS-plugin#earth-engine-data-by-its-id)).

**Examples.** The precipitation of TerraClimate: **Earth Engine ID** `IDAHO_EPSCOR/TERRACLIMATE`, **Read**, **Band**
`pr`, **Use as** **Images with dates (collection)**, **Unit (UDUNITS)** `mm month-1`, and **Compute the time series**
with **Step** `Monthly`: the precipitation of each month. The annual mean temperature of WorldClim (1960-1990):
`WORLDCLIM/V1/BIO`, **Band** `bio01`, **Fixed image (image)**, **Band scale** `0.1`, **Unit (UDUNITS)** `degC`, and
**Add to the map**. The potential evapotranspiration of TerraClimate, the sum of two bands:
`IDAHO_EPSCOR/TERRACLIMATE`, **Combine bands** **Sum of the bands**, **Bands** `aet` (actual evapotranspiration) and
`def` (climatic water deficit), **Images with dates (collection)**, **Band scale** `0.1`, **Unit (UDUNITS)**
`mm month-1`: the result is named *IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*. And the mean of `bio05` and `bio06` of
`WORLDCLIM/V1/BIO` (**Mean of the bands**, **Fixed image (image)**, `0.1`, `degC`).

### Searching the Earth Engine data catalog

In the theme **Earth Engine data (by its ID)**, **Search the Earth Engine data catalog** finds datasets by words in
English (in their title, ID and keywords): the collections with data in the years of the period and the images (fixed
layers, like `WORLDCLIM/V1/BIO`) of any date; choose one and its ID is read. See
[Concepts](Concepts#searching-the-earth-engine-data-catalog).

### GEE Community Catalog

With the theme **GEE Community Catalog**, two more lists come above **Earth Engine ID**: **Theme of the catalog**, the
themes of the [GEE Community Catalog](Concepts#gee-community-catalog), and **Dataset**, those of the theme, from a copy
of its index inside the app. Choosing a dataset fills **Earth Engine ID** and reads it. The index has no units or scales:
look for them in the page of the dataset.

For example, **Theme of the catalog** *Elevation and Bathymetry*, **Dataset** *FABDEM (Forest And Buildings removed
Copernicus 30m DEM) · collection*, **Band** `b1`, **Use as** **Fixed image (image)** (it is a collection of tiles
without dates), **Unit (UDUNITS)** `m`, and **Add to the map**: the elevation of the ground, without trees or buildings,
with pixels of 30 m (licence CC BY-NC-SA 4.0, only for non-commercial use).

## Parameters of the analysis

The group **Parameters of the analysis (JSON)**, at the end of the panel, gives the parameters of an analysis in the
JSON that every tool of MonitorEO reads ([Concepts](Concepts#parameters-of-an-analysis)), and applies them:

- **Analysis** follows the last one computed (it can be changed): **Show the parameters** writes its JSON in the box,
  to copy (Ctrl+A, Ctrl+C) and keep, share, or open in QGIS, Python, R or the command line.
  The box has one line: under it, the same JSON one parameter per line, to read and check it. With the parameters
  shown, computing another analysis writes those of the new one in the box (and says so), so that the JSON copied is
  always that of the last result. **Empty the box** clears it.
- Paste a JSON in the box (saved by any tool, e.g. a `….parameters.json` written next to the files of a result) and
  press **Apply parameters**: the panel takes its region, variable, dates, filters, conditions and the options of the
  analysis, and says which button computes it. It never computes by itself.
- What cannot be applied stays listed under the buttons, each with the reason: parameters that the app does not have
  (`scale`, `resolution`, `ylim`...), a variable that is not in the catalog, a region the app cannot use (a file, as
  `{"file": ...}` of Python, R or the command line, or a country), a value that a list does not have. An official
  perimeter (`effis_id`, `ems`, a `wfs` or a `url`) says that the app does not download perimeters, and where to compute
  it (QGIS, Python, R, `monitoreo run`) or to paste its GeoJSON. A view zenith angle for a variable that is not the daily
  NDWI or LSWI of MODIS, on either axis, is listed too.
  A step or a temporal aggregation shorter than a year for a variable with one value per year (GPP, NPP, the snow
  melt-out day) is listed, and the panel takes the annual step or the whole period. A JSON saved by another version says so.
- The app computes on the screen: a GeoTIFF or a table of the other tools (`download_image`, `download_trend`...) is
  applied as its map (`map_layer`, `trend_map`...), and the list says so.
- The colours go in the JSON too: `percentiles`, `vmin` and `vmax` of **Colour range** in the map, the true colour, the
  comparison, the trend map and the animation (`same_colours: false` when **Same colours in every frame** is unchecked), which **Apply
  parameters** puts in their boxes ([The colours of the maps](#the-colours-of-the-maps)).
- The comparison of periods in standardized anomalies goes in the JSON as `z: true` (the box **In standardized
  anomalies (z)**), with `temporal` `period` and no `interannual`: z takes each period by years and their mean
  ([Concepts](Concepts#standardized-anomalies)), so **Apply parameters** lists a `temporal` or an `interannual` given
  with it as not applied. With the box **Only the pixels significant at a false discovery rate q =** (under **In
  standardized anomalies (z)**, with its q), `fdr` goes too: the map keeps only the pixels whose difference is
  significant ([Concepts](Concepts#comparison-of-two-periods)), and its name says so. With the box **Take out the
  trend of the reference years** (also under **In standardized anomalies (z)**; a reference of at least 4 years),
  `detrend: true` goes too: the other period against the prediction of the line of the reference years, not their mean
  ([Concepts](Concepts#comparison-of-two-periods)); the map of an episode of the anomalies leaves it off.

## Limits

All the users of the app share the monthly computing quota of the MonitorEO project, so each request has a maximum
size:

| | |
|---|---|
| Region | up to 100,000 km² (a biome: its part in the map view); larger regions, [large areas](Concepts#large-areas) up to 100 million km² (every ocean), only with data of pixels of 250 m or more (MODIS, the climate), computed on pixels of 1 to 10 km |
| Sentinel-2 | regions of up to 5,000 km² (larger: Landsat or MODIS) |
| Collections given by their ID with pixels of 20 m or less | regions of up to 5,000 km², like Sentinel-2 (fixed images: any region) |
| Series, trends and comparisons | up to 400 steps (e.g. 33 years with a monthly step) |
| GeoTIFF | about 32 MB: in large regions, with larger pixels (larger in the true colour, which has three bands, than in the index) |

For what the app does not do, use the [QGIS plugin](QGIS-plugin) or the [Python package](Python-package) with your own
account: regions from your layers or files, exports to Google Drive, GeoTIFF at the resolution of the data in large
regions, recipes of variables for models and longer series.

## For administrators

The code is in the [`gee`](https://github.com/monitoreo-obsnev/monitoreo/tree/main/gee) folder of the repository:
`core.js` (the core of the Python package in JavaScript), `ui.js` (the panel), `catalog.js` (the catalog and the texts
of the package) and `build.py`, which writes them into the app. The app is published from the git repository of its
scripts in Earth Engine, `users/monitoreo-obsnev/monitoreo` (account everest@go.ugr.es, Earth Engine user
`monitoreo-obsnev`). Every push to it also goes to its backup, `users/javiermartinez/monitoreo`, whose `master` goes
to the same commit: a mirror, which keeps every version if the repository of the app were lost (its `master` only moves
forward, so no push drops a version of it).

**Why the app is split.** Earth Engine refuses any file of a repository bigger than 512 KiB (524,288 bytes; the size
of the push does not matter), and the app in a single script (`monitoreo_app.js`) is about 1 MB. So in the
repository the app is the script `app` (`ui.js`, about 480 KB), the module `core` (`core.js`, about 460 KB without its
comments), the module `recovery` (a block of `core.js`, about 65 KB) and the
modules `catalog_1`, `catalog_2`... with the catalog (its keys packed into modules of at most 516,096 bytes): `app`
loads `core` with `require('users/monitoreo-obsnev/monitoreo:core')`, and `core` loads the other modules
the same way; Earth Engine bundles them when it publishes the app. `core.js` stays a single file here: two comment lines
say where the block begins and ends («gee/build.py: the module recovery begins here»), and `split_core` of `gee/build.py`
takes it out when it writes the files. If `core` gets near the limit again, mark another block with a name of its own (and
add the name to `MODULE`): its functions cannot use `ee` nor `CATALOG`, and `split_core` says what else is in the way. They are
in ASCII, with the accents as `\u` escapes, like `monitoreo_app.js`. `python gee/build.py --modules DIR` writes them
into a folder, without Earth Engine.

**Once**, on the computer that publishes: open https://earthengine.googlesource.com/new-password signed in as
everest@go.ugr.es and run the script that it gives with `~/.gitcookies-everest` in place of `~/.gitcookies`, and
without its line `git config --global http.cookiefile ...`: `~/.gitcookies` keeps the credential of your own account
(the one of the backup, `users/javiermartinez/monitoreo`) and stays the one git uses by default. `push_app.py` gives
git only the path of each cookie file, and never reads nor prints a cookie.

**To publish a new version:**

1. In the pull request: `python gee/build.py --project ee-ugr-default-project` (after changing `core.js`, `ui.js`,
   `catalog.json` or `about.py`; it needs Earth Engine for the band names). After changing only `core.js` or `ui.js`,
   `python gee/build.py --app-only` writes `monitoreo_app.js` from the `catalog.js` there is, without Earth Engine.
2. In the pull request: `EE_PROJECT=ee-ugr-default-project pytest tests/test_gee.py` (with `npm install` in `gee`):
   compares the app with the Python package in the same cases. `tests/test_gee_modules.py`, without Earth Engine,
   checks that the files of the repository are under the limit and that, with their modules, they give the same
   catalog and the same panel as `catalog.js`, `core.js` and `ui.js`.
3. After the merge (and the release), on `main` (`git switch main && git pull`): `python gee/push_app.py`. It writes the files into its clone of the repository (`~/.cache/monitoreo/gee-app`),
   removes those no longer needed (an old `catalog_N`), commits them if something changed
   (`MonitorEO app v<plugin version> (gee of monitoreo-obsnev/monitoreo <commit>)`), pushes the commit to the
   repository with `~/.gitcookies-everest` and then to the backup with `~/.gitcookies`, and prints the path of the app
   and the SHA-256 of each file. It refuses if the checkout is not the `main` that GitHub has now (it asks GitHub with
   `git ls-remote`: a local `origin/main` may be from before the merge) or `gee/` has uncommitted changes
   (`--allow-any` to publish anyway); `--dry-run` writes and commits in the clone and pushes nothing. `--help` has the
   other options (`--repo`, `--backup`, `--cookies`, `--backup-cookies`, `--cache`, `--replace-backup`).
4. In the Code Editor, with the account of the project, open the script `users/monitoreo-obsnev/monitoreo:app` and
   press **Run**, before publishing it: the panel has to appear, with the new version and no error in the **Console**.
   Earth Engine refuses code that Node, where the tests run, takes (the app of v0.3.150 showed only the map). If it
   does not start, do not publish it.
5. **Apps** > the pencil of **MonitorEO** > source code:
   **Overwrite from repository script path** `users/monitoreo-obsnev/monitoreo:app` > **UPDATE**.
   Then open the public app and check that its panel appears.

**The backup never loses a version.** Before pushing anything, `push_app.py` reads the backup with its own cookie, so
a cookie that does not work stops it before the repository of the app moves. The `master` of the backup only moves
forward, to a commit that has it in its history; the only thing it replaces is the test README the backup was created
with. If the repository of the app was lost and created again, empty, its next commit would have no parent: then
nothing is pushed, and the message gives the `git push` (in the clone) that restores the repository from its backup;
then run `push_app.py` again. `--replace-backup` replaces the history of the backup with that of the repository (the
versions of the backup that the repository does not have are lost), only when that is wanted. If the push to the
backup fails after the one to the repository of the app (a cookie without write access), the message says that the
repository already has the commit and the backup does not: renew the cookie of the backup and run `push_app.py` again,
which commits nothing new and mirrors it. Another repository (`--repo`, a test) needs its own `--backup`: the default
backup only mirrors `users/monitoreo-obsnev/monitoreo`.

**The fallback**, if the git route cannot be used (no cookie, a push refused): paste `monitoreo_app.js`, the whole app
in a single script that `build.py` still writes, in a new script of the Code Editor, with the account of the project,
and in **Apps**, the pencil of **MonitorEO** > source code: **Current contents of editor** > **Update**.

The limits of the table are at the top of `ui.js` (`LIMITS`).
