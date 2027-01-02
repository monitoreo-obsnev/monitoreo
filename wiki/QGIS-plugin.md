*[Versión en español](QGIS)*

# QGIS plugin

The **MonitorEO** plugin computes time series, maps, trends and comparisons of the MonitorEO variables, and the burn
severity of a fire, from a QGIS panel, over protected areas, ecoregions, biomes, the map view or your own layers. The maps
arrive as GeoTIFF layers with values that you can query with **Identify Features**.

The options (variables, regions, metrics, filters, trends) are explained in [Concepts](Concepts).

**Language**: with QGIS in Spanish (*Settings → Options → General → User interface translation*), the panel is in
Spanish: its tabs, groups, buttons, options and lists, and the windows of the results (the help of the ⓘ buttons stays
in English). With QGIS in any other language, it is in English, as in this page.

## Installation

1. Download `monitoreo_qgis-<version>.zip` from the
   [latest release](https://github.com/monitoreo-obsnev/monitoreo/releases/latest) (under *Assets*).
2. In QGIS: **Plugins > Manage and Install Plugins > Install from ZIP**, choose the zip and click
   **Install Plugin**.
3. The **MonitorEO** button appears in the toolbar (and in the **Web** menu). Open the panel.
4. You can now compute: with the **Project** field empty, MonitorEO uses its shared account, without signing in. To
   compute with your Earth Engine account (and export to Google Drive), click **Authenticate…**, sign in with your
   Google account on the page that opens (once per computer; no terminal or `earthengine authenticate` needed),
   choose your project in the menu of **Projects…** (or type it in **Project**) and press **Connect**.

The zip contains the `monitoreo` package and the Earth Engine library: there is nothing else to install. It works in
QGIS 4.0.3 or later, on Windows, macOS and Linux (in QGIS 3, the plugin versions up to 0.3.3). To update, install the
zip of the new version over the old one.

## The panel

<img src="images/qgis_panel.png" width="340" align="right" alt="MonitorEO panel in QGIS">

At the top, always:

- **MonitorEO 0.3.31 · released 2026-11-13** (top left): the version of the plugin and the date it was released
  (hovering over it, also that of the package `monitoreo` it carries).
- **Suggest a change or report an error** (top right): a new issue on GitHub (public, with a GitHub account; you can
  paste screenshots and follow the answer) or the anonymous form (no account, name or email; screenshots as a link),
  both filled with the plugin and its version, or **Send the logs**: the newest lines of the log of the plugin, which
  you read and can change before sending them with the anonymous form. Each error of the message bar has that button
  too. See [Troubleshooting](Troubleshooting#send-the-logs).
- **Apply parameters**: the parameters of an analysis, pasted or opened (see
  [Parameters of an analysis](#parameters-of-an-analysis)).
- In every tab but **Data**, a line with what the analyses use: the region, the variable and its period, and the pixel
  filters that are not the default ones.

Below, the groups of the panel in tabs. As in the [Earth Engine app](Earth-Engine-app), each group is folded under its
title (▸, click it to unfold it, ▾): only the groups you open show their options, and a folded group shows on its title
what is chosen in it (e.g. **Region · Sierra Nevada**). At first the groups you always need are unfolded (the project,
the region, the variable, and the first group of each tab), and the others are folded. When you apply the parameters
of an analysis, its tab opens and its group unfolds.

- **Data**:
  - **Google Earth Engine**: the Google Cloud project (empty: the shared account of MonitorEO), **Connect**,
    **Authenticate…** and **Projects…** (your projects registered in Earth Engine).
  - **Region**: what to compute on.
  - **Variable and period**: first the **Theme** (Vegetation, Water, Snow, Fire, Energy and temperature, Atmosphere,
    Climate, Terrain, Ecosystems, or **All the variables**), then the variable and sensor of that theme; period,
    another period to compare and season. The themes **Earth Engine data (by its ID)** and **GEE Community Catalog**
    compute, instead of a variable, any image or collection of Earth Engine (see
    [Earth Engine data by its ID](#earth-engine-data-by-its-id)).
  - **Pixel filters** (folded): the per-pixel filters (clouds, water, snow, aerosols, Cloud Score+, snow by its NDSI,
    topographic correction), the **Land cover mask** (folded; check it to leave some land covers, such as water,
    built-up or cropland, out of every result, or to keep only some, see [Concepts](Concepts#land-cover-mask)) and **Only the pixels
    where**.
- **Series**: **Time series** (step, metrics, the folded options of the **Chart** and the list of computed
  **Series**), **Trends (Mann-Kendall and Sen)** (table of the region or map per pixel, with the folded **Options
  of the map**: significant pixels only and colour range) and **Change map (LandTrendr)** (when each pixel changed).
- **Maps**: **Map** (the variable summarized over time as a layer, the true colour of its images or both, with its
  folded **Colours**), **Area by class**, **Gradients (elevation bands and profiles)** and **Animation (timelapse)**.
- **Fire**: **Burn severity of a fire (dNBR, RBR or RdNBR)**, only in the theme **Fire** (and with **All the
  variables**), as in the Earth Engine app: index, sensor and the periods before and after the fire (see
  [9. Burn severity of a fire](#9-burn-severity-of-a-fire)).
- **Export**: **Export to Google Drive**, for large maps and series.
- **About**: description, acknowledgements and links.

Each option has a ⓘ button to its right: when clicked, it explains the option in a few lines, with a link to its
section of this manual. The one of **Variable** also describes the chosen variable: unit, pixel, dates and which
filters can be applied to it.

The computations run as QGIS tasks (status bar, at the bottom): QGIS does not freeze meanwhile and several can be
started at once. The warnings appear in the message bar, above the map, and stay in the **Log Messages** panel.

<br clear="right">

## Tutorial: the NDVI of Sierra Nevada National Park

### 1. Connect

With the **Project** field empty, MonitorEO computes with its shared account: there is nothing else to do (**Connect**
checks it). To use your account, type the identifier of your Earth Engine project in **Project** and click
**Connect**; the first time on the computer, click **Authenticate…** first and sign in with your Google account in
the browser (see [Installation](#installation)). The project is remembered for next time.

**Projects…** (next to **Authenticate…**; it also opens after you authenticate) shows a menu with your Google Cloud
projects registered in Earth Engine and **Shared account of MonitorEO (empty project)**: the one you choose goes to
**Project**. Google does not let MonitorEO list all your projects, so it gives those it finds (that of `earthengine
set_project`, those of the Google Cloud CLI, the `ee-<user>` project that the Earth Engine registration creates, those
of BigQuery and, when one of them has the Resource Manager API enabled, all of them), each one checked in Earth Engine
without computing: if yours is missing, type it in **Project**
([Earth Engine account](Earth-Engine-account#3-your-project-in-monitoreo)).

With the shared account you have your **research EECUs** (100 EECU-h a month, for research only): when you have spent
them, the shared account does not compute for you until next month. When Earth Engine puts the project in restricted
mode, the message bar warns of it. The plugin does not show the EECUs spent: its count was not that of Earth Engine
([Concepts](Concepts#eecus-and-research-eecus)).

### 2. Choose the region

In **Region** there are these options:

| Option | What it uses |
|---|---|
| **Layer (selected features or all)** | A polygon layer of the project: the selected features or, if there are none, all of them. **Name** is the field with the name of each polygon (the field `name`, or `NAME`, is chosen by itself; empty, their numbers); each one gives its own series. |
| **Map extent** | The rectangle you see on the map |
| **Protected area (WDPA)** | Type part of the name, click **Search** and choose the area in **Area**, with or without accents (when no name has the text, the closest ones come, after some seconds); with **Ramsar only**, only the Ramsar sites. With several areas (e.g. a place and its control), click **Add** with each one chosen, searching again between them: the region is those listed under **Area**, each with its row in the tables and its line in the charts; those of the same name (the WDPA has six *Sierra Nevada*, with other boundaries), with their WDPA ID. **Remove** takes out the one selected and **Clear**, all of them |
| **Administrative unit** | Type part of the name, choose **Level 1** (regions, states...) or **Level 2** (provinces, districts, municipalities...) of FAO GAUL 2025 and, if you like, the country (ISO3), or **Level 3 · Municipalities (Spain)** (the [municipalities of Spain](Concepts#municipalities-of-spain) of the IGN: their name, with or without accents, or their code of the INE; found at once, without Earth Engine), click **Search** and choose it in **Unit**. With several units (e.g. to compare two municipalities), click **Add** with each one chosen, searching again between them: the region is those listed under **Unit**, all of one level, each with its row in the tables and its line in the charts; **Remove** takes out the one selected and **Clear**, all of them. The Earth Engine app opens the parameters of one unit only |
| **Country** | The ISO3 code of a country (e.g. `ESP`): the whole country (big: use MODIS or a coarse pixel) |
| **Ecoregion at the center of the map** | The RESOLVE 2017 ecoregion of the center of the view |
| **Biome at the center of the map** | The RESOLVE 2017 biome (the union of its ecoregions) of the center of the view, only its part in the map view |
| **Island at the center of the map** | The island (of more than 1 km²) of the center of the view |
| **Sea or ocean (IHO)** | Type part of the English name of an ocean or sea (e.g. `Alboran`), click **Search** (or Enter) and choose it in **Sea**: up to 30 of the 101 sea areas of the IHO ([oceans and seas](Concepts#oceans-and-seas)), each with its area and its MRGID (*Alboran Sea · 54,482 km² (MRGID 3324)*), found at once, without Earth Engine |
| **Sea at the center of the map** | The sea area of the IHO of the center of the view |
| **Burnt area (EFFIS)** | The official perimeter of a fire of the European Forest Fire Information System: the year of the fire (from 2000; those before 2016 take some seconds more) and, if you like, the smallest area (**min. ha**), click **Search** and choose it in **Burnt area** (those that touch the map extent, the largest first, found without Earth Engine: [official perimeters](Concepts#official-perimeters)). If you know its EFFIS ID, write it in **or its ID** (`8639`, or several, `203085, 50364`) and press Enter: it is chosen without a search and the map goes to it; in the parameters, `{"effis_id": ...}` |
| **Copernicus EMS activation** | The perimeter of an activation of the Copernicus Emergency Management Service: its code (e.g. `EMSR686`), and optionally the number of an **AOI** (empty: all of them), the **Product** (grading, else the last delineation; or one of them) and a **monitoring** product; in the parameters, `{"ems": {"code": ...}}` |

A whole biome spans continents, so **Biome at the center of the map** keeps its part in the map view (the region
`{"biome_at": [lon, lat], "within": {"bbox": [...]}}`, with the center and the extent of the view): zoom out for more of
it, and then compute with MODIS or a coarse pixel. For the pixels of a biome in a country (at the pixel of the layer
BIOME), choose the country in **Country** and, in **Only the pixels where**, the layer `BIOME · RESOLVE` with its class
(see [Concepts](Concepts#biomes)).

The oceans and seas are those of Marine Regions, the same as in the other tools: the oceans are what is left of them out
of their seas (the North Atlantic Ocean has neither the North Sea nor the Mediterranean), and the whole Mediterranean is
several sea areas (Alboran, Balearic, Tyrrhenian...); the panel takes one sea. Over the open sea only the chlorophyll-a
of MODIS (`Chl-a`, sensor `Modis`) has data; the other variables are of the land (Sentinel-2 and Landsat only see the
coastal waters), and their results over a sea warn of it. A region of more than 100,000 km² (a country, a biome, most
seas) is a [large area](Concepts#large-areas): its statistics, series and maps are computed by default on pixels of 1 to
10 km, never finer than those of the data.

For the tutorial: **Protected area (WDPA)**, type `Sierra Nevada`, **Search**, and in **Area** choose
*Sierra Nevada · National Park · ESP · 859 km² (WDPA 389011)*. Look at the designation: the same name also has a
natural park, a SAC and a SPA, with different boundaries.

Optionally, in the group **Pixel filters** (tab **Data**), the group **Land cover mask** leaves out of every result (maps, series, trends,
comparisons, exports and the burn severity) the pixels of some land covers, or keeps only those of some: check it, and it unfolds with the **Map**
(ESA WorldCover, Dynamic World, CORINE Land Cover or MODIS MCD12Q1, with their pixel and coverage), its **Year**, what
to do with the **Pixels** (**Leave out these land covers** or **Keep only these land covers**) and the list **Land
covers**, where you check them (to leave out, water and built-up by default). Under each land cover, the list has the classes
of the map chosen in it, with their codes: checking the land cover checks all of them, and you can check only some, such as
*312 Coniferous forest* without *324 Transitional woodland-shrub*, which CORINE has among the trees. The classes checked are of that
map: with another map, only the broad land covers stay checked. A pixel is left out, or kept, when those land covers, together, cover half of it or more
([Concepts](Concepts#land-cover-mask)).

### 3. Choose the variable and the period

- **Variable**: `NDVI · Sentinel-2 · 10 m · S2_SR_HARMONIZED`. Each entry gives the sensor, the pixel and the collection.
  Write in the list to search it, by any part of the text; the other names of a variable count too: `NDMI` finds the
  LSWI, the same formula. Enter takes the first one found, also from another theme.
  The elevation and the slope (`ELEVATION · Copernicus` and `SLOPE · Copernicus`) and the topographic wetness index
  (`TWI · MERIT Hydro`, 90 m, unitless: see [Concepts](Concepts#twi-topographic-wetness-index)) are fixed layers,
  without dates: the period, the metrics, the filters, the time series and the trends are greyed out, and only the map
  is computed.
- The theme **Ecosystems** has the ecoregions and biomes of RESOLVE Ecoregions 2017 (`ECOREGION · RESOLVE` and
  `BIOME · RESOLVE`, 1 km): **categorical layers**, fixed too, whose values are class codes, not quantities. The ⓘ help
  of **Variable** says so (*A categorical layer, of N classes*). Their map has the colour of each class and the legend
  of those in the region, **Area by class** gives the area of each class, **Gradients** uses their classes as zones and
  **Only the pixels where** keeps or leaves out some classes; they have no profile along a line (see
  [Concepts](Concepts#ecoregion-and-biome-ecoregions-and-biomes)).
- **Period**: from `2023-06-01` to `2023-08-31` (summer 2023). **Whole record** puts the first and the last day of the
  images of the variable (until today if they go on), e.g. since 1984 with Landsat, for a trend; choosing a variable does not change the period by
  itself. The first and the last year may be incomplete. A period that ends before the first image of the data,
  falls between Landsat 5 and Landsat 8 or begins after today is refused, with their dates. One that begins before the
  first image (the Sentinel-2 surface reflectance, Level-2A, starts on 2017-03-28) or ends after the last one of data
  that ended is computed with a warning in the message bar and, in orange, in the window of the result (several warnings
  are one line, **⚠ 4 warnings: click to read them**, that opens and closes their list), which also says,
  under its first line and under its chart, which data the values come from (*Data: COPERNICUS/S2_SR_HARMONIZED
  (Harmonized Sentinel-2 MSI, Level-2A (SR))*; see [Concepts](Concepts#the-dates-of-the-data)).
- **Season**: with the **only** box and two `MM-DD` dates, only those days of each year (useful in periods of
  several years).
- **Remove pixels with**: clouds, water, snow and aerosols, checked by default. Choosing a variable unchecks and greys out
  the filter of what it measures: **snow** with the NDSI, **water** with the NDWI, the Chl-a and the NDCI, and
  **aerosols** with the ARSL; choosing another variable brings back the ones you had. With the snow cover frequency (SCF) and the snow cover days (SCD) they are fixed: greyed out,
  with **clouds** and **water** checked, and choosing another variable brings back the ones you had. The last box removes the Sentinel-2 clouds with Cloud Score+;
  unchecked, with the Sentinel-2 scene classification (SCL).
- **Water**: which water the filter **water** removes. Its first item (the default) is that of each analysis: the
  water flagged in each image, and the permanent water of the JRC Global Surface Water in the burn severity; the
  others choose the flags or the permanent water for any analysis. The flags take the dark ash of a fire for water:
  after a fire, choose the permanent water (see [Per-pixel filters](Concepts#per-pixel-filters)). Unchecking
  **water** removes none.
- **Snow also by its NDSI ≥ 0.4 (Sentinel-2, Landsat)**: unchecked by default. Checked, each image also loses the
  pixels whose NDSI is 0.4 or more, the patches of snow that its quality band misses (see
  [Per-pixel filters](Concepts#per-pixel-filters)). Enabled only with the filter **snow** checked, for the variables of
  Sentinel-2 and Landsat that do not measure water.
- **Topographic correction (Landsat)**: unchecked by default. Checked, the reflectance of the Landsat images is
  corrected for the relief (SCS+C) before the variable is computed: in the mountains, to compare slopes facing the sun
  and facing away. Enabled only for the variables of Landsat that are reflectances (Sentinel-2 comes already
  corrected). When to use it: [Topographic correction](Concepts#topographic-correction).
- **View zenith angle of at most (degrees)**: checked, with 40, by default. Only for the daily
  NDWI and LSWI of MODIS (`MODIS/061/MOD09GA` and `MYD09GA`): each image keeps the pixels seen at those degrees or
  less (band `SensorZenith`); unchecked, every pixel of the swath. See
  [Daily NDWI and LSWI of MODIS](Concepts#daily-ndwi-and-lswi-of-modis).

- **Only the pixels where**: up to two conditions, each a variable between a min and a max (empty: no limit), e.g.
  `ELEVATION · Copernicus` between `1500` and nothing for the pixels above 1,500 m, or `TWI · MERIT Hydro` with min `10`
  for the wet valley bottoms. A variable with dates is its mean over the **Period**. Series, maps, trends, comparisons
  and exports keep only those pixels ([Concepts](Concepts#filtering-the-study-area)).
  With a categorical layer (`ECOREGION · RESOLVE` or `BIOME · RESOLVE`), the condition, instead of a min and a max, is
  **is one of the classes** (only those) or **is none of the classes** (without them), with their codes separated by
  commas (**codes, e.g. 12, 4**); **Classes…** opens the list of its classes (code and name) and adds the code of the
  one chosen. E.g. `BIOME · RESOLVE` **is one of the classes** `12`: only the Mediterranean biome. A pixel is kept when
  the classes kept cover half of it or more.

### 4. Add the map

In the **Map** group: **Metric** `Median`, **Temporal aggregation** `Whole period` and **Add the layer to the map**.

When it finishes (about a minute) a layer appears with the median NDVI of each pixel, with the MonitorEO color ramp
(stretched between the percentiles 1 and 99 of its values: see [The colours of the maps](#the-colours-of-the-maps)),
and the map is centered on the region. It is a temporary GeoTIFF with
the values: activate **Identify Features** and click on the map to see the NDVI of a pixel (here, 0.65).

![QGIS with the median Sentinel-2 NDVI of summer 2023 in Sierra Nevada National Park and the value of a pixel in the Identify Results panel](images/qgis_mapa.png)

- The map is always at the resolution of the data (1 to 10 km in a [large area](Concepts#large-areas)), up to 4
  million pixels. If the region needs more, the plugin
  computes nothing: before starting, a yellow warning, which stays until you close it, says how many pixels the map
  would have, by what percentage it exceeds the limit and what to change: another sensor of the same variable whose map
  fits (with its pixel size), a region with at most that percentage of its extent, or **Export to Google Drive**, with
  no limit. For example, the NDVI of Sentinel-2 of the park, at 10 m, would have 24 million pixels (500% more): with
  Landsat (30 m) it has about 2.7 million and fits. The period does not change the number of pixels.
- The GeoTIFF is in the UTM projection of the center of the region or, if the region spans more than 40° of longitude
  (a whole biome), in EPSG:6933, an equal-area projection (see [Concepts](Concepts#projection-of-the-computations)).
- A categorical layer (`ECOREGION` or `BIOME`) arrives with the colour of each class of those in the region, with its
  code and name in the legend of the layer (*12 Mediterranean Forests, Woodlands & Scrub*); **Identify Features** gives
  the code of the class of each pixel. Its GeoTIFF holds the codes (in an export to Google Drive with a
  **Resolution** of more than twice its 1 km pixels, the majority class).
- **Temporal aggregation**: `Whole period` (the metric of all the images), `Each year, then between years` or `Each month,
  then between years` (the metric of each year or month and then the **Metric between years**). E.g. the median of the
  annual maxima: Metric `Maximum`, `Each year, then between years`, Metric between years `Median`.
- **Metric**, **Metric of each step**, **Metric between years** and **Statistic of the region** offer, for any
  variable, `Mean`, `Median`, `Minimum`, `Maximum`, the percentiles 5, 10, 25, 75, 90 and 95, `Standard deviation` and
  `Coefficient of variation (%)` (100 × standard deviation / mean; see
  [Concepts](Concepts#standard-deviation-and-coefficient-of-variation)). E.g. how much the mean NDVI changes from year
  to year: Metric `Mean`, `Each year, then between years`, Metric between years `Coefficient of variation (%)`.
- **Sum** is in the lists of the metrics of the images (not in **Metric between years** nor in the statistic) only for the
  variables whose sum is a total: the evapotranspiration (ET), the precipitation (PRECIP) and, of the water balance of
  TerraClimate, the potential and the actual evapotranspiration (PET, AET) and the climatic water deficit (CWD). E.g. the
  annual total: **Step** `Annual` and **Metric of each step** `Sum`; in a map, Metric `Sum`, `Each year, then between
  years`, Metric between years `Mean`. The sum of the others (NDVI, temperature, soil water) means nothing.

**Layer** chooses what **Add the layer to the map** adds: the **Index** (the map of the variable, as above), its **True
colour (RGB)** or **Both**. The true colour is a temporary GeoTIFF with the bands red, green and blue: the surface
reflectance of the same images (sensor, period, season and pixel filters) and of the same pixels (also those of **Only
the pixels where**), with the same **Metric**, **Temporal aggregation** and **Metric between years**, the three bands
stretched together between their percentiles 2 and 98 (or those of **Colour range**, if changed; see
[Concepts](Concepts#true-colour-rgb-of-the-images)). With
`Minimum` or `Maximum`, they are the colours of the image where the variable is lowest or highest on each pixel. It
helps to read the map of an index: whether a fall of the NBR is a burned area, bare soil, snow, water or clouds left by
the filters. Its layer has the name of the map followed by `, true colour`; its abstract (the tooltip in the
**Layers** panel) gives its range, *True colour (red, green, blue): reflectance from* min *to* max, and
**Identify Features** gives the reflectance of each band. **Both** adds the true colour and, on top of it, the index, on
the same grid: switch the index off, or lower its opacity, to see what is under it.

**Layer** is greyed out at **Index**, with the reason in its tooltip, for the fixed layers (elevation, slope, TWI, BIO,
ecoregions and biomes), the variables without true colour (the NDVI and EVI of MODIS, the climate...: only those of
Sentinel-2 and Landsat and the cloud frequency of MODIS have it) and with **Compare with** checked (the map is then the difference of two
periods). If only the true colour fails with **Both**, a warning says so and the index is added anyway.

#### The colours of the maps

The colour ramp of every map is stretched between the percentiles 1 and 99 of its own values over the region (see
[Concepts](Concepts#map-colours)). **Colour range**, in the groups **Map**, **Trends (Mann-Kendall and Sen)** and
**Animation (timelapse)**, changes it: the two percentiles (low and high, with up to two decimals; e.g. 2 and 98, or 5
and 95 for more contrast, 0 and 100 for the whole range) and, optional, **min** and **max**, the values of the first and
of the last colour in the unit of the map (with only one of them, the other end comes from its percentile; if it goes
beyond the other end, an error says so: see [Troubleshooting](Troubleshooting#data)). The legend of the layer and its
metadata (**Layer Properties → Information**) say the range and how it was stretched, e.g. *colours from 0.12 to 0.85
(stretched between the percentiles 2 and 98 of ...)*.

- With **Compare with**, the difference and, in **Trends**, Sen's slope are painted symmetric around 0, up to the
  largest of their two percentiles in absolute value (with only one end given, the other is its symmetric); the τ and
  the p-value keep their fixed scales.
- With **Layer** `True colour (RGB)` alone, the percentiles (if changed; otherwise 2 and 98) and the min and max are
  those of the reflectance of the three bands; with **Both**, **Colour range** is that of the index, and the true colour
  keeps its percentiles 2 and 98.
- **Same colours in every map of a series**, in the group **Map**: checked (by
  default), every map that **Add to the map** adds from the window of a series or of some trends has the colours of the
  first one, so that they can be compared, as the frames of an animation; unchecked, each one its own colours.
- The categorical layers (land cover, `ECOREGION`, `BIOME`) keep the colour of each class, and the burn severity its
  classes and the fixed range of the RBR.

For example, the NDVI of the summer between its percentiles 2 and 98: write `2` and `98` in **Colour range** of the
group **Map** and click **Add the layer to the map**.

**Figure (print layout)…**, beside **Add the layer to the map**, makes a print layout of the map of the canvas for a
report or a paper: the map with a grid of coordinates, the legend, a scale bar, a north arrow, the title and the credits
of the data (first, which data the values come from: *Data: ...*) with the citation of MonitorEO; edit it and export it
as PDF, PNG or SVG from its window (see [Concepts](Concepts#figures-of-the-maps)).

### 5. Compute the time series

In **Time series**: **Step** `Monthly`, **Metric of each step** `Mean` (of the images of each month, in each pixel) and
**Statistic of the region** `Mean` (of the pixels of the region). Change the period to `2022-01-01` –
`2023-12-31` and click **Compute the time series**.

A window opens with the chart, the table (with the images and valid pixels of each value) and the buttons
**Save CSV…** and **Save chart…**. Drag the line between the chart and the table to give more room to one or the other
(in every window of results). In a QGIS without matplotlib (that of conda-forge), the plugin draws the charts of the
time series and of the anomalies itself, and the other windows say that their chart needs it
(see [Troubleshooting](Troubleshooting#qgis)). Each computed series stays in the **Series** list: choose one and click
**Show** to open its window again. The snow cover days (SCD) are drawn with a bar per step; with **Step**
`Daily (days with images)`, a bar and a row of the table per day with images: the share of its clear pixels with snow,
from 0 to 1 day.

Steps: `Monthly`, `Annual`, `16 days` or `Daily (days with images)`. With a layer of several polygons, there is one line
per polygon.

**Count images and observations**, under it, counts before computing a series: the images of the variable in each step
of the **Step** and their valid observations (after the pixel filters) per pixel with data, as bars, and the fraction of the region with at
least one, as a line (see [How many images a period has](Concepts#how-many-images-a-period-has)). Its window has the
summary of each feature of the region and the table of each step (also with the observations per pixel of the whole region), and **Save CSV…**.

The chlorophyll-a of MODIS (`Chl-a`) has two entries in **Variable**, **MODIS-Aqua/L3SMI** and **MODIS-Terra/L3SMI**,
by their collection; applying parameters or changing the theme keeps the one chosen. With a profile by day of the year
and a variable on the right axis, **View zenith angle of at most (degrees)** applies to it too
when it is the daily NDWI or LSWI of MODIS.

**The map of each date**: in the window of the series, **Map of** offers the map of the whole period and that of each
date of the series: each month, year or 16-day block according to the **Step** (with the daily step, each month; only
those with images of the data: none before the first image or after today), with the **Metric of each step**. Choose one
and click **Add to the map**. It arrives as a GeoTIFF with values, in a layer group with the name of the series, with
the colours of the first one, so that they can be compared (**Same colours in every map of a series**,
checked by default) or, with it unchecked, with its own colours (the percentiles of **Colour range** of the group
**Map**). Those of each date
carry their days in the QGIS **Temporal Controller**: with several dates added, the controller shows them one after
another, like an animation.

If the variable has a true colour, the row reads **Map of** [date] **Layer** [**Index** | **True colour (RGB)** |
**Both**] **Add to the map**, as in [4. Add the map](#4-add-the-map). The true colour of a date goes into the same
group, under its index (e.g. *NDVI Sentinel-2 · Jun 2021 · true colour*), with the same days in the Temporal
Controller; with **Same colours in every map of a series** checked (by default), all the true colours of the series are
stretched as the first one, so that its dates can be compared.
The windows of the trends, comparisons and burn severities have no **Layer**.

With **Chart: a line per year, over the days of the year** checked (and a step shorter than a year), the window of the
series has a line per year from January to December, to compare the years (see
[Concepts](Concepts#a-line-per-year-over-the-days-of-the-year)).

Below it, **Between years** and **Right axis** make the **seasonal profile** instead, a line per variable (see
[Concepts](Concepts#seasonal-profile-of-one-or-two-variables)):

- **Between years**: **A line per year** (as before) or the metric between the years of the values of each step of the
  year (each month, 16-day period or day): **Mean**, **Median**, **Minimum**, **Maximum**, **Percentile 25**,
  **Percentile 75**, **Standard deviation** (of a sample, n − 1) or **Coefficient of variation (%)**. E.g. **Median**
  with the monthly step gives the median of the values of each month in the years of the period.
- **Right axis**: **None**, or a second variable of the catalog with dates, e.g. `NDVI (Sentinel-2)`, computed as the
  one of the **Variable** group (the same region, period, season, step, metric of each step, statistic of the region,
  **Remove pixels with**, **Only the pixels where** and **Land cover mask**) and drawn on a right y axis. With the SCF
  or the CF in **Variable**, whose filters are fixed (greyed out), it takes the filters checked before choosing them.
  With a variable here, **Between years** is a metric (**Median**, if it was **A line per year**), and going back to
  **A line per year** leaves **Right axis** at **None**. A variable with several collections has one item for each,
  with its collection, first the one it has without a collection: e.g. `NDWI (Modis, MODIS/061/MOD09A1)` (Terra) and
  `NDWI (Modis, MODIS/061/MYD09A1)` (Aqua), which can go on the right axis of the NDWI of Terra.
  The variables that cannot be computed with the metric of the images are greyed out: SCD only with **Days (snow
  cover)**, SMOD only with **Melt-out day (snow)**, the SCF and the CF only with the mean, no other one with those two,
  not the GPP nor the NPP (one image per year), and not the variable of **Variable** itself. With the annual step (SMOD, GPP and NPP have only that one), **Line per year** is
  greyed out, and so is **Each month, then between years** in **Temporal aggregation**.

The window of the series draws a line per variable over the days of the year: the first one blue on the left axis, the
other red on the right axis, each axis in the colour of its line and from the minimum to the maximum of the values
of its variable, a panel for each of the first four polygons (without matplotlib in QGIS, a
dash for each polygon). Its table (**Region**, **Variable**, **Step of the year**, **Day of the year**, **Value**,
**Unit** and **Years**, those with a value) and its CSV (**Save CSV…**) are the profile, what the chart shows. Each
variable takes the pixel filters you chose, without that of what it measures: with the NDSI of Sentinel-2 and the NDVI,
the NDSI keeps its snow and the NDVI is computed without it, on either axis (as `quality={'snow': 'auto'}` in Python, R
or the assistant).

**Control ring** (in the row of **Line per year**), with its **gap** and **width** in metres (150 and 1500 by default),
also computes the series of a ring around the region, outside it, as a control with the same filters (a second line;
`ring` in the parameters; not with **Compare with** or **Line per year**). **Leave out of the ring** removes the other fires: `effis` for all the other burnt areas of EFFIS in
the ring (with one of EFFIS as the region), their IDs (`203085, 50364`, those that the warning gives) or a region in
JSON. See [Concepts](Concepts#the-control-ring).

### 6. Trends

Has the vegetation of the park changed in the last 20 years, and in which months? For long series MODIS is advisable
(since 2000): choose `EVI · Modis · 250 m · MOD13Q1` or the NDVI, period `2005-01-01` – `2024-12-31`.

In **Trends (Mann-Kendall and Sen)**: **Parts of the year** `Months`, **Metric of each year** `Mean` and **Trend
table of the region**. The window shows, for each month, its values of each year with the Sen line, and the table with
the trend of each month: years with data, Kendall's τ, Z, p-value, whether it is significant (p < 0.05), Sen's slope
per year and initial value.

![Window of the monthly trends of the MODIS EVI from 2005 to 2024 in Sierra Nevada National Park](images/qgis_tendencias.png)

In the example, the EVI rises in almost every month, but only significantly in August and September.

The table also gives **p (MK-AR1)**, the p-value corrected if each year depends on the one before, and **φ (MK-AR1)**, how much it
does (from 0 to 0.99); a warning says which trends stop being significant.

With **Year** in **Parts of the year** and the mean or the median in **Metric of each year**, the table also has the trend with the other one
(**Other metric**, its slope and its p), and a warning if the sign or the significance changes. See [Concepts](Concepts#does-the-trend-depend-on-the-metric-of-each-year).

With 20 years with data or more, the table also says whether the slope changes within the period, e.g. a rise that stopped years ago:
**Changes about** (the year, approximate) and Sen's slope and its p **until then** and **since then**, which is what happens now. A warning says
it in words and the chart draws both lines. See [Concepts](Concepts#does-the-trend-change-within-the-period).

**Test**: `Mann-Kendall`, or corrected for the autocorrelation of the yearly values, `MK-AR1 (dependent years)` (the one we
recommend), `Hamed-Rao (autocorrelation)` or `TFPW (pre-whitening)`, which give more false trends with few years (the table adds
n/n\* or r1); for the table, the map and **Compute the areas** of the
trend. See [Concepts](Concepts#autocorrelated-yearly-values-mk-ar1-hamed-rao-and-tfpw).

**Trend map**: choose the **Part of the year of the map** (a month, a 16-day block or the year), check if you want
**only pixels with a significant trend (p < 0.05)**, or **or significant with FDR q =** (0.1 by
default: see [Concepts](Concepts#false-discovery-rate-of-the-trend-maps); the name of the layer gives its threshold p\*
and the pixels kept), and click **Trend map**. A GeoTIFF is added with six bands per
pixel: Sen's slope (the one that is painted, from red, decrease, to green, increase, or from blue to red for a temperature, symmetric around 0 up to the
largest of its percentiles of **Colour range** in absolute value), τ, Z, p-value, initial value and number of years.
**Identify Features** gives all six. **Years with data** leaves out the pixels with fewer years (**automatic**: 8 in
a long period), and a warning says how many (see [Concepts](Concepts#seasonal-trends-mann-kendall-and-sen)).

Also from the trends window: **Map of** offers the annual trend (that of the values of each year) and, with **Parts of
the year** `Months` or `16 days`, that of each month or block. Check **Significant pixels only (p < 0.05)** if you want
and click **Add to the map**: the same six-band GeoTIFF is added, in a group with the name of the trends and with its
the colours of its first map, to compare the months with each other (**Same colours in every map of a series**, checked by default) or, with it unchecked, with its own colours (those of **Colour range** of the group
**Trends**).

With **Parts of the year** `The year`, **Deseasonalize** computes each year from its monthly anomalies, every month
weighing the same, in the table and on each pixel of the map, so that a year with gaps in winter or summer is not
biased (`deseasonalize` in the parameters).

**Without the tide (yearly mean)**, in the time series (annual step) and the trend table of Sentinel-2 and Landsat, takes the
cycle of the tide out of the yearly values of a salt marsh or a tidal flat, if the images show it (`tide` in the parameters;
see [Concepts](Concepts#tides)).

**Table by zones** (**by the bands of Gradients**) gives the trend of each elevation band, class or land cover chosen in **Bands
of**, in the group **Gradients**, and a second table with the trend of the difference between each pair (**Save
differences...** saves it). In the window of the result, each table is in a tab under the chart (**Trends** and **Differences
between the zones**). Only the second table says whether the zones differ, not which of them are significant: see
[Concepts](Concepts#trends-by-zones-does-the-trend-depend-on-the-elevation).

How they are computed and how to read them: [Concepts](Concepts#seasonal-trends-mann-kendall-and-sen).

### 7. Compare two periods

Check **Compare with: other period** and choose its dates. The **Period** above is the reference period. For example,
reference `2005-01-01` – `2009-12-31` and the other period `2020-01-01` – `2024-12-31`. With the box checked:

- **Compute the time series** compares the two periods: the mean of each month (or 16 days, or year, according to the
  **Step**) in each period, the reference in blue and the other in red, with the table of values, differences and
  standard deviations between years. With **Step** `Annual`, the chart has the value of each year and the mean of each
  period.
- **Add the layer to the map** adds the difference (other − reference) of the metric of the map, with the bands
  `difference`, `reference` and `other`; with **Standardized** checked (group **Map**), the difference in standardized
  anomalies (z) of the yearly values instead (`z` in the parameters; see
  [Concepts](Concepts#standardized-anomalies)). With **only significant pixels: FDR q =**
  (next to **Standardized**, with its q, e.g. 0.1), only the pixels whose difference is significant (`fdr` in the
  parameters; see [Concepts](Concepts#comparison-of-two-periods)). With **against the line of the reference years** (under **Standardized**; a reference of at least 4 years), the other period against the
  prediction of the line of the reference years instead of their mean (`detrend` in the parameters).

### 8. Export to Google Drive

For large regions at full resolution or very long series: **Resolution** (empty, that of the data), **Drive folder**
and **Map (GeoTIFF)** or **Series (CSV)**. The panel follows the Earth Engine task and warns you when it finishes. If you
have Google Drive for desktop, the GeoTIFF is loaded into the project as soon as it syncs. Exporting needs your
account and your project: it is not possible with the shared account of MonitorEO, because the files go to the Drive of
the account that computes.

### 9. Burn severity of a fire

The fire of August 2023 in Teide National Park, as in the [Python package](Python-package#burn-severity) (see
[Concepts](Concepts#burn-severity-dnbr)):

1. **Region**: **Protected area (WDPA)**, search `Teide` and choose in **Area** the national park *El Teide* (WDPA
   389013).
2. The group **Burn severity of a fire (dNBR, RBR or RdNBR)**, in the tab **Fire**, is there with every theme: it
   unfolds when you choose the theme **Fire** and folds when you leave it (click its title to open or close it).
   **Metric of the images** (**Median** by default; also the mean, the minimum, the maximum or a percentile) is the
   metric of the images of each period on each pixel, and **Season**, with **only**, keeps the same days of each year
   (MM-DD) in both periods: in the parameters, `metric` and `season`.
3. **Index**: **dNBR (USGS classes)**. **Sensor**: **Sentinel-2 (20 m)** (**Landsat (30 m)** for fires before 2017).
4. **Before the fire**: `2023-05-15` to `2023-08-14`; **After the fire**: `2023-09-15` to `2023-11-30` (the dates the
   panel brings the first time). Each period is the median of its images on each pixel, with the per-pixel filters you
   chose in the group **Pixel filters** and its **Only the pixels where** (computed over the period before the fire).
5. **Compute the severity**.

A window opens with the hectares of each class of the USGS over each feature of the region, each class with its colour,
and the burned area (dNBR ≥ 0.1), and the size of the pixels it used. It always uses the pixels of the data: as the maps,
in regions of more than 4 million pixels it computes nothing and says what to change. So it gives the same hectares as the
other tools (803.3 ha burned in the [command line](Command-line#burn-severity-of-a-fire), with pixels of 20 m). It has the
references to cite and the buttons **Save CSV…** and **Save GeoTIFF…**. The map gets the
layer of the GeoTIFF with the band `severity` drawn with the classes and colours of the USGS, as in the other tools of
MonitorEO, and their names and dNBR in the legend of the layer; it also has the bands `dnbr`, `nbr_before` and
`nbr_after`, which **Identify Features** shows.

With the three indices, the window also gives the hectares of each feature without data in one of the two periods, which are not in
the other figures, and from 5 % there is a warning ([Concepts](Concepts#burn-severity-dnbr)).

With **Index** > **RBR (continuous, no classes)**, the window gives the mean, median, standard deviation, coefficient
of variation (%), percentiles 10 and 90, minimum, maximum and hectares with data of the RBR, and the layer, its band `rbr` from red (burned) to green (regrowth), from
−0.5 to 0.5 (see [Concepts](Concepts#rbr-relativized-burn-ratio)). The result stays in the list **Series** of the
group **Time series**, to open its window again.

With **Index** > **RdNBR (Miller & Thode 2007 classes)**, the relative dNBR of Miller and Thode (2007) (see
[Concepts](Concepts#rdnbr-relative-dnbr-miller-and-thode-2007)), the window gives the hectares of each class of the
article over each feature of the region (*Unchanged*, *Low severity*, *Moderate severity* and *High severity*), each
with its colour, the changed area (RdNBR ≥ 0.069) and, under them, the mean, median, standard deviation, coefficient
of variation (%), percentiles 10 and 90, minimum and maximum of the RdNBR. The layer has its band `severity` drawn with the classes and their colours, with their
names and RdNBR in the legend (*High severity (RdNBR ≥ 0.641)*), and the bands `rdnbr`, `dnbr`, `nbr_before` and
`nbr_after`. Its classes were calibrated one year after the fire: give a period **After the fire** about one year
after it, in the same time of the year as the period before (for the Teide fire, `2024-05-15` to `2024-08-14`).
Only with this index, **Sensor** also offers **MODIS Terra (500 m)** (since 2000) and **MODIS Aqua (500 m)** (since
July 2002), for large fires or when clouds leave few images of the others; with MODIS the classes are approximate,
as a pixel of 500 m mixes burned and unburned land. Back to the dNBR or the RBR, MODIS is no longer offered.

With **Perimeter** > **polygons of the burned area** (checked by default), the result also adds the **perimeter
of the burned area**: a layer of polygons with only their outline, over that of the severity, with the hectares of
each polygon of the region in the window of the result and **Save perimeter…** to save it as a GeoPackage. Choose it
in **Region** > **Layer** to compute other analyses inside the fire (e.g. the series of the NDVI of the years after
it). **Burned from** is the value of the index from which a pixel is burned (empty: that of its classes, dNBR 0.1 or
RdNBR 0.069; with the RBR it has to be written) and **smallest**, the smallest burned patch that is kept and the
smallest unburned island that stays as a hole (1 ha by default). See
[Concepts](Concepts#perimeter-of-the-burned-area).

### 10. Area by class

The group **Area by class** gives the hectares and % of each class over each feature of the region, in a window with
its chart and table (**Save CSV…** with its README). **Classes of**: a **Land cover map** (its **Map and year**), the
**Classes of the variable** cut at the **Breaks** (e.g. `1500, 2000, 2500` with ELEVATION, with the options of the group
**Map**) or the **Trend of the variable** (with the options of the group **Trends**: significant decrease, no
significant trend, significant increase). With a land cover map, **changes to** another year gives its changes: the
hectares of each pair of classes (first those that changed), the changed and unchanged area, a Sankey diagram and, for CORINE,
the hectares that differ between each two consecutive maps, with a warning (see
[Concepts](Concepts#changes-of-a-land-cover-map)). With `ECOREGION · RESOLVE` or `BIOME · RESOLVE` as the variable
(theme **Ecosystems**), **Classes of a categorical layer (the variable)** gives its own classes with area in the region,
each with its colour: the ecoregions with their biome, or the biomes (no **Breaks**). See
[Concepts](Concepts#area-by-class).

A chart of several panels, such as that of three classes by year, is as wide as the window, which opens as high as the screen lets
it: scroll to see the other panels, or drag the handle between the chart and the table.

With the **Trend of the variable**, the window says how many hectares chance alone would give, above the table. If **or significant with FDR q =** is
checked in **Trends**, the classes are those significant at that false discovery rate, and it says how many of their hectares are
expected to be false (see [Concepts](Concepts#hectares-expected-by-chance-in-the-trend)).

With the **Breaks**, **A table of** gives the hectares of each class over the whole period or in **each year**, **month** or
**16 days** (only of the **Season**, if checked), with a chart over time and, above it, the first, lowest, highest and last
step of each class, with the trend if they are 10 years or more: e.g. the water of a reservoir each September with NDWI, break `0` and *Each year*. See
[Concepts](Concepts#area-by-class-through-time).

### 11. Gradients: elevation bands and profiles

The group **Gradients**: **Bands of** a fixed layer (ELEVATION by default) cut at the values written, and **Statistics
of each band** gives the percentiles 25, 50 and 75 and the mean of the map of the variable (with the options of the group
**Map**) in each band, in a window with its table and chart; **Line** is a layer of lines (draw one in a new temporary
layer) and **Profile along the line** gives the map and the elevation along its selected line (or its first one). The
fixed layers of **Bands of** are the elevation, the slope, the TWI (`TWI · MERIT Hydro`, e.g. `8, 12` to separate
slopes, middle zones and wet valley bottoms) and the variables of WorldClim, and also the categorical layers
`ECOREGION · RESOLVE` and `BIOME · RESOLVE`: with them the breaks are greyed out and each of their classes in the region
is a zone (the variable in each ecoregion or biome). A categorical layer as the variable gives the majority class of
each zone, and has no profile along a line. With a land cover map (WorldCover, CORINE...) and its year, in the place of
the breaks, each of its broad land covers in the region is a zone. See [Concepts](Concepts#gradients-elevation-bands-and-profiles). With the box
of **Bands of** unchecked, **Statistics of the region or each band** gives the statistics of the map over the whole
region, without bands: mean, standard deviation, coefficient of variation (%), minimum, percentiles 5, 50 and 95,
maximum and pixels with a value (`region_stats` without `zones`).

### 12. Animation (timelapse)

The group **Animation (timelapse)** makes a GIF of the variable over the region and the period, with **A frame per**
year, month, 16 days or day with images, the **Metric of each frame** and its **Speed** (frames per second, 1 by
default): **Make the animation** opens a window that plays it, with the date, the first day and the images of each
frame, and **Save GIF…** saves it with its README. With **Same colours in every frame** checked (by default) or with
**min** and **max**, every frame has the same colours, so that they can be compared: from the lowest to the highest
of the percentiles of **Colour range** (1 and 99 by default) of all the frames. Unchecked, each frame has its own colours, between the percentiles of its own
values, and the table of the window gives its range (**Colours from**, **Colours to**). On each one are written its date, title, colour ramp and credits; the pixels without data in a frame are light
grey. It takes some minutes (Earth Engine computes each frame), at most 120 frames. The fixed layers (elevation, slope,
TWI, WorldClim, ecoregions and biomes) have no animation. See [Concepts](Concepts#animations-timelapses).

### 13. Standardized anomalies (z)

Was the summer of a year unusually dry? The group **Standardized anomalies (z)**, with the **Step**, **Metric of each
step** and **Statistic of the region** of **Time series**: a **Reference period** (at least 3 years, as two dates or two years, `2001` and `2020`; empty: the
whole period; one that begins before the period makes the series start with it) and a **Threshold |z|** (1.5 by default). The line **Metric: ... (from Time series)** says which
metric it takes (also in the recovery). **Compute the anomalies** opens a window with a bar
chart of the z of each step (its value minus the mean of the same part of the year in the reference, divided by its
standard deviation) with lines at ± the threshold, the table of the anomalies and the table of the episodes
(consecutive steps beyond the threshold with the same sign: start, end, steps, peak, intensity and mean z), with
**Save CSV…** and **Save episodes…**. **Map of** lists the episodes (that of the greatest intensity first): **Add to the map** adds
where the episode chosen was, the standardized anomaly of each pixel in its days against the reference years (a
GeoTIFF, as a comparison of periods in z). See [Concepts](Concepts#standardized-anomalies).

### 14. Recovery after a disturbance

The group **Recovery after a disturbance**: the **Event** (YYYY-MM-DD, e.g. the day of a fire), its **Step**
(`Monthly`, `16 days` or `Annual`), the **Years of the reference** before it (3 by default), the **Equilibrium**
(0.05) and the **Direction** of the change (`That of the first year`, by default, `Decrease` or `Increase`: give it
when it is known, e.g. a decrease of the NDVI after a fire or a frost, as a winter with snow can turn that of the first
year; see [Concepts](Concepts#recovery-after-a-disturbance)). **Compute the recovery** takes the period, season, metric, statistic and pixel filters of the panel, and opens
a window with the series of the affected region without its seasonality, its trend, the reference interval and the
metrics of Marcos et al. (2023) (direction, S95, minimum effect, impact in % and in MADs, DIT, RRT, RET and recovered share), in a table and a chart.
With **Control ring** checked, also those of the ring around the region and the difference affected − control (BACI): it
is the same check box as in **Time series**, where its gap and width (in metres) are chosen, and the group shows them («on, 150 m +
1500 m»). Or a control of its own: **Affected** and **Control**, the
names of two features of the layer of the region (**Region → Layer**, in its field of names), e.g. the zones of a
recipe; **Apply parameters** fills them from `affected` and `control`, and takes a region `{"file": ...}` as the layer
of the project that reads that file, or adds the file as a layer. See
[Concepts](Concepts#recovery-after-a-disturbance).

### 15. Change map (LandTrendr)

The group **Change map (LandTrendr)**, in the tab **Series**, maps when each pixel changed and how much: LandTrendr
joins the values of each year with straight lines, and the map gives the first year of the change, its magnitude and the
years that it lasts (see [Concepts](Concepts#the-greatest-change-of-each-pixel-landtrendr)).

1. In **Data**, choose the variable, a **long period** (15 years or more; 6 at least) and a **season** inside the
   calendar year, e.g. the Landsat NBR from 1985 to today, July and August.
2. In the group, the **Metric of each year** (median by default), the **Direction** (decrease, a loss, or increase) and
   the **Smallest change**, in the unit of the variable (e.g. 0.1 of NBR). Every pixel has some change, also the noise of an
   undisturbed one: choose it by looking at an undisturbed area.
3. For the fires and fellings, **Years that it lasts, at most** 3: otherwise a slow and greater decline of the same pixel
   hides them. **Of several changes** takes the greatest, the fastest or the newest, and **Started from … to** only those
   that start in some years. The folded **Options of LandTrendr** are for short series or fast recoveries.
4. **Change map** adds the GeoTIFF, coloured by the first year of the change, with the other bands in it, and opens a
   window with the hectares of each year, the abrupt changes (3 years at most) apart from the gradual ones, and the
   warnings. A year such as **2011-2013** means that the images have a gap: the change started in one of those years.
   **≤ 1986** means that the change left from the first year with data: nobody saw its start, and its hectares are in the
   column **Start not seen (ha)** ([Concepts](Concepts#the-greatest-change-of-each-pixel-landtrendr)). To keep the changes
   whose start was seen, give the years of the warning in **Started from … to**.

A change is not a disturbance, and its hectares are those of the map, without its errors: check some of them with the
images (**True colour**) or in the field.

## Parameters of an analysis

The parameters of each analysis can be saved and applied again, in the JSON that every tool of MonitorEO reads
([Concepts](Concepts#parameters-of-an-analysis)), to repeat an analysis exactly, to repeat it changing one field, or to
take it to Python, R, the command line, the assistant or the Earth Engine app:

- **Parameters ▾**, next to the button of each analysis: **Copy parameters** (to the clipboard) and **Save
  parameters…** (a `.json` file), with the fields of the panel as that button would compute them.
- **Apply parameters ▾**, under the version of the plugin: **Paste parameters** (from the clipboard) and **Open
  parameters…** (a `.json` file, saved by any tool, e.g. the `….parameters.json` next to the files of a result). They
  fill the panel (region, variable, dates, Compare with, season, pixel filters, conditions and the options of the
  analysis) and show the group of the analysis; they never compute: press its button.
- What cannot be applied is listed in a warning that stays until you close it, each with the reason: a parameter that
  this version does not have, a variable that is not in the catalog, a value that a list does not have, an option
  greyed out for the variable, or a region that the panel does not have (an ecoregion by its
  code). In that case the panel is left without a region, and the analyses ask for one: they do not compute over the one that was
  there before. A layer that is not in the project is added as a temporary layer, *Region of the parameters*,
  and so is a rectangle (`bbox`) with another shape than the window of the map.
- The window of each result lists its parameters with the references, and has **Copy parameters** and **Save
  parameters…**; saving its CSV, GeoTIFF or animation also writes `<name>.parameters.json` next to it.

## Earth Engine data by its ID

The themes **Earth Engine data (by its ID)** and **GEE Community Catalog**, in **Theme** after **Ecosystems**, compute any
image or collection of images of Earth Engine instead of a variable of the catalog (see
[Concepts](Concepts#earth-engine-data-by-its-id)). With **Earth Engine data (by its ID)**, the group **Variable** shows,
instead of the list of variables:

- **Earth Engine ID**: the ID of the image or the collection, as in the page of the dataset (`IDAHO_EPSCOR/TERRACLIMATE`;
  `ee.ImageCollection("IDAHO_EPSCOR/TERRACLIMATE")`, copied from the page, is also valid).
- **Read** (or Enter in the field): reads in Earth Engine what the ID is (a QGIS task, with the project of the panel;
  it computes nothing) and fills the fields below.
- **Band**: the bands of the ID; you can also type one (or, before **Read**, several separated by commas, to combine
  them).
- **Combine bands**: **One band** (by default), **Sum of the bands** or **Mean of the bands** on each pixel. With the
  sum or the mean, once the ID is read, **Band** becomes **Bands**, a list of the bands read with their pixel size where
  you check two or more (*check two or more bands*). The first of those checked, in the order of the bands of the ID,
  gives the pixels of the result and fills **Band scale**, **Band offset** and **Unit (UDUNITS)**, which apply to all
  of them: each band × scale + offset and then their sum or mean, only on the pixels with data in all of them. An
  orange note warns when the bands checked have pixels of different sizes (they are combined on those of the first) or their records give different units, scales or
  offsets (combine bands of the same quantity). The unit is that of each band: 12 monthly bands in mm sum to mm (see
  [Concepts](Concepts#several-bands-their-sum-or-their-mean)).
- **Use as**: **Images with dates (collection)** or **Fixed image (image)**. **Read** chooses it: a collection with
  dates, as images with dates; an image, or a collection of tiles without dates (a DEM), as a fixed image. An image
  can only be a fixed image: then the list is greyed out. A collection of tiles without dates as images with dates
  gives an error that says to use it as a fixed image.
- **Band scale**, **Band offset** and **Unit (UDUNITS)**: those of the chosen band, when its record in the Earth Engine
  data catalog gives them; if not, read them in the page of the dataset and type them (when the record gives a unit
  that is not UDUNITS, the empty field shows it). Empty, the values as they are stored and without unit. The unit is
  checked as in the other tools: `°C` or `C` is `degC`, `unitless` is `1`, and the code of a variable (`NDVI`) is not
  a unit.
- Below, the title, the source (Earth Engine data catalog, GEE Community Catalog or Earth Engine asset), the provider,
  the licence, the link to its page, its dates and how it is used.

The plugin has no `terrain`: the slope or the aspect of a DEM given by its ID are computed in
[Python](Python-package#13-other-earth-engine-data-by-its-id), [R](R-package#9-other-earth-engine-data-by-its-id), the
[command line](Command-line#other-earth-engine-data-by-its-id) or with the
[assistant](Assistant#other-earth-engine-data) (the slope of the Copernicus DEM is the variable `SLOPE` of the theme
**Terrain**).

The groups below work as with a variable, except:

- **Remove pixels with** is greyed out: these data keep only their own mask.
- With **Fixed image (image)**, as with the elevation, the period, the metrics, the time series, the trends, the
  comparison and the export of series are greyed out: only the map and its export to Google Drive.
- **Layer** stays at **Index**: the true colour is only for the variables of the catalog.
- **Only the pixels where** stays: its conditions are variables of the catalog.
- Bands with classes or bit flags (land covers, quality) are codes, not quantities: their mean or median mean
  nothing; use the **Minimum** or the **Maximum** (the help ⓘ of **Earth Engine ID** and of **Band** says so).

The layers and the windows of the results name the ID and the band (*IDAHO_EPSCOR/TERRACLIMATE pr*) or the bands
combined (*IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*), with the unit given, and their references are those of the
data. With the sum or the mean and fewer than two bands checked, the panel says *Earth Engine data: check two or more
bands of {ID} to combine them (or choose One band in Combine bands)*; with several bands written in **Band** and **One
band**, *Earth Engine data: to combine the bands a, b of {ID}, choose Sum or Mean of the bands in Combine bands; or
write one band*.

**Example: the precipitation of TerraClimate in Sierra Nevada National Park.** **Theme** **Earth Engine data (by its
ID)**; **Earth Engine ID** `IDAHO_EPSCOR/TERRACLIMATE` and **Read**; **Band** `pr`; **Use as** **Images with dates
(collection)**; **Unit (UDUNITS)** `mm month-1` (**Read** gives `mm`, those of each month); **Period** `1991-01-01` –
`2020-12-31`. **Compute the time series** with **Step** `Monthly` gives the precipitation of each month and, in
**Trends (Mann-Kendall and Sen)**, **Parts of the year** `Months` tells whether that of each month has changed. The
annual precipitation (the sum of the 12 months of each year) needs the metric `sum`, which the plugin does not offer
for the data by their ID (it does for PRECIP of the catalog, also of TerraClimate): compute it in [Python](Python-package#13-other-earth-engine-data-by-its-id),
[R](R-package#9-other-earth-engine-data-by-its-id), the [command line](Command-line#other-earth-engine-data-by-its-id)
or with the [assistant](Assistant#other-earth-engine-data).

**Example: the annual mean temperature of WorldClim.** **Earth Engine ID** `WORLDCLIM/V1/BIO` and **Read**; **Band**
`bio01`; **Use as** **Fixed image (image)**; **Band scale** `0.1` and **Unit (UDUNITS)** `degC` (stored in tenths of a
degree: **Read** fills them from its record); **Add the layer to the map**: the climate of 1960-1990, in °C.

**Example: the potential evapotranspiration of TerraClimate, the sum of two bands.** **Earth Engine ID**
`IDAHO_EPSCOR/TERRACLIMATE` and **Read**; **Combine bands** **Sum of the bands** and, in **Bands**, `aet` (actual
evapotranspiration) and `def` (climatic water deficit), whose sum is the potential evapotranspiration; **Use as**
**Images with dates (collection)**; **Band scale** `0.1` and **Unit (UDUNITS)** `mm month-1`. **Compute the time
series** gives that of each month, *IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*. Likewise, `bio05` and `bio06` of
`WORLDCLIM/V1/BIO` with **Mean of the bands**, **Fixed image (image)**, scale `0.1` and `degC` give the mean of the
maximum temperature of the warmest month and the minimum temperature of the coldest month.

### Searching the Earth Engine data catalog

In the theme **Earth Engine data (by its ID)**, **Search the catalog** finds datasets of the Earth Engine data catalog by
words in English: the collections with data in the **Period** and the images (fixed layers, like `WORLDCLIM/V1/BIO`) of
any date, over the map view when it is the region; choose one in **Dataset** and its ID is read. See
[Concepts](Concepts#searching-the-earth-engine-data-catalog).

### GEE Community Catalog

With the theme **GEE Community Catalog**, two more lists come above **Earth Engine ID**:

- **Theme of the catalog**: the themes of the [GEE Community Catalog](Concepts#gee-community-catalog), with how many
  datasets each one has, from the copy of its index in MonitorEO (without Earth Engine).
- **Dataset**: those of the theme. Choosing one fills **Earth Engine ID** and reads it.

Then as above. The index has no units or scales: look for them in the page of the dataset (the link below the fields)
and type them in **Band scale**, **Band offset** and **Unit (UDUNITS)**.

**Example: FABDEM.** **Theme of the catalog** *Elevation and Bathymetry*; **Dataset** *FABDEM (Forest And Buildings
removed Copernicus 30m DEM) (collection)*. **Read** finds a collection of tiles without dates, so **Use as** **Fixed
image (image)**, and its band `b1`. **Unit (UDUNITS)** `m` and **Add the layer to the map**: the elevation of the
ground, without trees or buildings, with pixels of 30 m. Its licence is CC BY-NC-SA 4.0: only for non-commercial use.

## Tips

- **Start small**: one year and a monthly step. Long periods with Sentinel-2 over large areas take minutes.
- **Repeating is fast**: Earth Engine caches what has already been computed.
- **Several regions at once**: select several polygons of a layer and choose their name field.
- **Check `Pixels` and `Images` in the table**: a month with few valid pixels (clouds, snow) is not very reliable.
- The maps are saved in a temporary folder of the system: to keep them, right-click the layer >
  **Export > Save As…**.

If something fails: [Troubleshooting](Troubleshooting#qgis).
