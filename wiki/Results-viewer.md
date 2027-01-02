*[Versión en español](Visor-de-resultados)*

# Results viewer: publishing the analyses so that anyone can see them

The results viewer is a static website with the monitoring analyses published by the OBSNEV. Whoever visits it chooses a
report in the catalog and sees its interactive maps and charts, its texts and its data, **without an Earth Engine
account**: the results are already computed and are read from files, without spending the quota of any project.

Only the **administrators** (the OBSNEV team) publish: the site has no accounts or forms, and whoever can write to the
folder of the site or to its repository publishes. This page explains what a visitor sees and how it is published,
reviewed and maintained.

The public site is **<https://monitoreo-obsnev.github.io/resultados/>**, from the repository
[monitoreo-obsnev/resultados](https://github.com/monitoreo-obsnev/resultados). Its data and maps are published under the
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license: they can be copied, redistributed and adapted for
any purpose, even commercially, provided the source is credited.

## What visitors see

**The catalog** (`index.html`) has one card per report, with its image, the area, the question, the short answer, the
variables, the years of the data, the types of analysis and its tags (e.g. the project, PRESINMED). It can be filtered
by area, variable, type of analysis, year of the data and tag (**Tag**, only if some report has tags), and
searched by text. The filters stay in the address of the page, which can be sent: `?tag=PRESINMED` are the reports of
PRESINMED. The image of the card of a report whose maps open over the orthophoto (`basemap: pnoa`) is its first map over
the PNOA orthophoto.

<p align="center"><img src="images/visor_catalogo.jpg" width="760" alt="Catalog of the results viewer with the reports of seven national parks and the filters by park, variable, analysis and year"></p>

**Each report** (`report.html?id=...`) shows:

- Its question and, right below it, the short answer.
- The area (with its link to the WDPA), its surface, the variables, the periods, the analyses, the date, the authorship
  the series it belongs to and its tags (each one leads to the catalog with the reports of that tag).
- The result.
- Under the title of each result, if it has any, **its warnings about the data** («Warnings about the data»): days
  without images, Landsat sensors not harmonized, Landsat 7 after 2003 with its stripes without data, a pixel filter
  that removes what the variable measures or the open sea. In a report in Spanish they are in Spanish (publish again a
  report published before January 2027 to have them so); and under the result, a line **Data:** with the Earth
  Engine collections of its values and their product level.
- **One map per GeoTIFF**, over “Map (OpenStreetMap)” or “PNOA orthophoto (Spain)” (or “No base map”): the one chosen by
  whoever published it (`basemap`; otherwise OpenStreetMap), which can be changed in **Base map**. It opens with the
  whole map or, if the report says so (`view`), on a part of it (e.g. where its small patches are seen); the button
  **⤢** shows the whole map. With its **Opacity**: you choose the layer of the GeoTIFF in **Layer** (e.g. the
  slope, the p-value or the years with data of a trend), and in the trends, the pixels without a significant trend can
  be shown in grey (“Grey where the trend is not significant (p ≥ 0.05)”). If the
  map has only its significant pixels (`alpha` or `fdr`), its title says so, e.g. “significant pixels only (FDR q = 0.1,
  Benjamini-Hochberg)”, unless you give the item a title of your own; without any, the legend says that the layer is empty. **When you click a pixel**, the values of all its layers appear, read from the GeoTIFF at its
  original resolution. You zoom in and out with the mouse wheel or the buttons, and **Show the layer** hides the layer
  of the result, to see the base map under it. The GeoTIFF of a
  categorical layer (the ecoregions or the biomes, `ECOREGION` and `BIOME` of `download_image`) is drawn with the
  colour of each class and its legend has the classes of the map, with their code and name, as the burn severity; a
  click on a pixel gives its class (see [Concepts](Concepts#ecoregion-and-biome-ecoregions-and-biomes)). The colours of
  the layer of the result are its own (its percentiles 1 and 99, or others with `percentiles`, or `vmin` and `vmax`),
  and those of the other continuous layers are stretched between the percentiles 1 and 99 of their values (symmetric
  around 0 the slope, the z and the difference; fixed the τ, −1 to 1, the p-value, 0 to 0.1, and the classes); the
  dNBR, the RBR and the RdNBR are red where they are positive, a loss (the burned
  area), and green where negative; the S95 and the impact of a map of the recovery, in the unit, in % and in MADs (the value after
  the event minus the median), are red below 0, and the direction of the change is two classes, decrease
  (red) and increase (green), or blue and red for a temperature (`LST`, `LST_NIGHT`, `TMEAN`, `TMIN`, `TMAX`); under the colour bar, the legend says how (*Colours: stretched between the percentiles 1 and 99 of ...*; see
  [Concepts](Concepts#map-colours)).
- **The map of the greatest change of each pixel** (`breaks_map`, see
  [Concepts](Concepts#the-greatest-change-of-each-pixel-landtrendr)): the years are whole numbers, coloured from the
  first (light) to the last one with a change (dark), and the pixels with a model but without a change are grey, **No
  change detected** in the legend and in the click (with `min_magnitude`, *No change of at least 0.1 detected*: the
  smaller ones have no value either). The first year has **≤** before it (≤ 1986) when its changes leave from the first
  year with data: their start was not seen. In any map, a pixel without a value in the layer shown is not painted, e.g. the
  recovery time of a pixel that has not recovered.
- **Lines over time for an area by class in steps** (`area_by_class` with `breaks` and `step`): the hectares of each class in
  each step, a panel per class (the first 8; the table has them all), with hollow points in the steps not to compare; of a
  region with several features, one at a time, chosen in **Region**.
- **One bar chart per area by class** (`area_by_class`): the hectares of each class with its colour and its %, and a
  legend with the colour of each class (the burn severity too, that of its classes); of a region
  with several features, one at a time, chosen in **Region** (those with the same name numbered: “Sierra Nevada (2)”);
  for the changes of a land cover map, a chart of each region (a bar per broad land cover of the first year, split by
  its land cover in the other year, each in its colour; its tooltip gives the hectares and the % of the region, and a
  click on the legend keeps one land cover), in the language of the report, and the table of the pairs of classes
  (the reports published before this version show the Sankey diagram of the first region). The classes of a categorical layer have their own colours, and the table of the ecoregions, the
  column **Biome** (the biome of each one).
- **One chart per gradient** (the type of analysis Gradients): the median of each elevation band with its percentiles
  25 and 75 (`region_stats` with `zones`; without the median among the statistics chosen, the mean or else the first
  of them; without the percentiles 25 and 75, those of 5 and 95 if they are there, or else no band: the legend says
  which), and a profile along a line over its elevation (`transect`; without it over the sea). The statistics of a categorical layer
  (`region_stats` of `ECOREGION` or `BIOME`) give its majority class (**Majority class**), with its code and name.
- **One chart of the standardized anomalies** (`anomalies`, the type of analysis Standardized anomalies): a bar per
  step with its z, brown below the usual and teal above it as in the other tools (a temperature, blue and red; the
  aerosols, the albedo and the clouds, purple and orange; the chlorophyll of the water, blue and brown), and dashed lines at the threshold of its episodes (± 1.5 by
  default), with a selector of the region when there are several; with an annual step, a wide bar per year and the years
  on the axis. The recovery after a disturbance
  (`recovery_metrics`, `recovery_map`), the number of images (`image_count`) and the statistics of regions
  (`region_stats` without zones) are types of analysis of their own too, with their tables and maps. The table of the
  recovery shows its main columns (impact, in % and in MADs, DIT, RRT, RET and share recovered), and the button **Show all
  the columns** the others. The number of
  images has its chart: the valid observations of each step as bars and the fraction of the region with data as a line
  (right axis, 0 to 1), with a selector of the region when there are several.
- **One figure per figure of a map** (`map_figure`, or `map_layer` with `figure` of the MCP server and the assistant),
  with its file (PNG, PDF or SVG) to download.
- **One animation per GIF** (a timelapse, `timelapse`), playing, with its date, title, colour ramp (the same in every frame
  or, with `same_colours=False`, that of each frame) and credits written on each frame, and its MP4 video to download if it
  was made (if it was deleted or moved, the animation is published without it).
- **A swipe between two layers** of a GeoTIFF of several layers: **Compare with (left)** shows another layer on the left
  of a line, drawn on the map, that you move with **Line**, e.g. the reference period on the left and the other one on the right of a
  comparison, with the same colours (from the lowest of their percentiles 1 to the highest of their percentiles 99, or
  of those chosen for the map; its legend says so: *stretched between the lowest percentile 1 and the highest percentile
  99 of the two periods*).
  The layer on the left has its own legend too, above that of the main layer, and each one says its side (**Left:**,
  **Right:**).
- **The parameters of each result**: under **How it was computed**, **Download `<id>.parameters.json`** and **Copy the
  parameters**: the file of [Parameters](Concepts#parameters-of-an-analysis) that every tool opens (the QGIS plugin, the assistant, the command
  line `monitoreo run`, Python and R) to repeat the analysis with other dates or another region.
- **Suggest a change or report an error**, in the footer of every page (the link **Feedback** at its top goes there): a
  new issue of GitHub (public, with an account) or the anonymous form, both filled with the viewer and its version.
- **One chart with a line per year** for a time series published with `doy: true` (`time_series` with `doy`): the
  value over the days of the year, from January to December, one line per calendar year from the oldest (light) to the
  newest (dark, thicker), with a selector of the region when there are several (see
  [Concepts](Concepts#a-line-per-year-over-the-days-of-the-year)), and the y axis of its `ylim` if it was given. With
  many years, **Years** has a checkbox for each one to choose those shown (**All** and **None**: all or none), and
  each year keeps its colour.
- **One chart of the seasonal profile** for a time series published with `doy: true` and `interannual` or
  `other_variable` (the type of analysis Seasonal profile): a line per variable over the days of the year, the first
  one on the left axis and the other one on the right axis, each axis with its own scale and its title with its unit
  (the `ylim` and `other_ylim` of the call, else from the minimum to the maximum of its variable), with a
  selector of the region when there are several (see
  [Concepts](Concepts#seasonal-profile-of-one-or-two-variables)). Its table and its CSV are the profile: a row per
  region, variable and step of the year, with the years with a value (`n_years`).
- **The card of a trend** of the year: its slope, its p-value and, if it is significant, whether it also is when each year
  depends on the one before (the table also has the trend with the [other metric](Concepts#does-the-trend-depend-on-the-metric-of-each-year) of each year; the p-value of MK-AR1; see [Concepts](Concepts#autocorrelated-yearly-values-mk-ar1-hamed-rao-and-tfpw)).
- **One chart per table**: the time series (with the Sen lines of their trends, also those of each part of the period where a trend changes within it, which a note says in words, and, if they are long, an overview to
  choose the years), the trends of each month (the significant ones in color), the trends of a single part of the year
  (in figures), the comparison of two periods with its difference (with an annual step, the value of each year
  and the mean of each period), and the area of each burn severity class of a fire:
  those of the USGS with the dNBR, or those of Miller and Thode (2007) with the RdNBR (see
  [Concepts](Concepts#rdnbr-relative-dnbr-miller-and-thode-2007)), each with its colour, as on its map. The RBR,
  which has no classes, is a table of its statistics in each region (mean, median, percentiles 10 and 90, minimum,
  maximum and hectares). The hectares of the region without data, if the CSV has them, have a figure of their own. Each chart has its table (**Show the table** / **Hide the table**), can be downloaded as PNG or SVG and shows the values when the mouse hovers over it.
- The method and the sections of the report, the downloads (GeoTIFF, CSV, charts, PDF) and, in each result, **How it
  was computed**: the tool, the equivalent Python call and its arguments. The Earth Engine data by their ID are named
  by their ID and band or, with several bands combined, by their sum or mean (*IDAHO_EPSCOR/TERRACLIMATE sum of aet,
  def*; see [Concepts](Concepts#several-bands-their-sum-or-their-mean)).
- How to cite it and its license, and the description, the acknowledgements and the logos of MonitorEO-OBSNEV.

<p align="center"><img src="images/visor_mapa.jpg" width="760" alt="Map of the summer NDVI trend from 1985 to 2024 in Ordesa y Monte Perdido National Park, with the values of the six layers of a pixel"></p>

<p align="center"><img src="images/visor_serie.jpg" width="760" alt="Mean NDVI of July and August in Ordesa from 1985 to 2024, with the Sen lines of the whole series and of each Landsat generation, and the figures of the trend"></p>

It works on mobile and in dark mode, and nothing needs to be installed.

**In English and in Spanish.** The header of both pages has a switch **English / Español**. The language is that of
the address (`?lang=es` or `?lang=en`), else the one the visitor chose last time (saved in the browser), else that of
the browser (Spanish if it is Spanish, English otherwise). Each language is entirely in its language: the catalog shows
only the reports published in it, and every text of the pages (filters, buttons, the sheet of the report, “How it was
computed”, the downloads, “How to cite”, the maps, the charts with their tooltips and tables, the messages and the
footer) is in that language, with its numbers and dates (in Spanish, `0,25` and `29 oct 2026`). Switching the language
on a report opens the same report in the other language; if it is not published in that language, the page says so,
with a link to the version that exists and to the catalog. The links between the pages keep the language. When the
language comes only from the browser or from a saved choice (not from `?lang=`), a catalog without any report in that
language opens in the language that has them; and when it comes only from the browser, a report published only in the
other language (an old link `report.html?id=...`) opens in that language.

## Publishing a report

You need the MonitorEO Python environment with GDAL (the conda one of the [installation of the Python package](Python-package#installation)): the GeoTIFFs
are converted to **Cloud Optimized GeoTIFF** (COG), which the browser reads in parts.

### 1. Compute the results

With the [MCP server](MCP-server), [Python](Python-package), the [command line](Command-line) or [R](R-package). The
GeoTIFF and CSV files of `download_trend`, `download_comparison`, `download_image`, `burn_severity`, `time_series`,
`trend_table` and `compare_series` are published, and the figures of the maps (of `map_figure`, or of `map_layer` with
`figure`; a PNG, PDF or SVG without its call is published as a figure too), with the PNGs of their charts and any other
file (a PDF). A file outside the log of the MCP server needs its `<file>.parameters.json` next to it (every tool saves it with the
result): the title, the variable, the unit and the data come from it. Without it, `monitoreo publish` warns.
The [true colour](Concepts#true-colour-rgb-of-the-images) of `download_rgb` cannot be published yet (the viewer colours
one band of a GeoTIFF with a ramp, not three bands as colours): `monitoreo publish` refuses it, so leave it out of the
report; its GeoTIFF and README stay on the computer.

### 2. Describe the report

A YAML file with the texts and the results in the order of the page (the dates, with or without quotes:
`start: 2001-01-01`):

```yaml
id: 2026-10-teide-incendio              # lower case, digits and hyphens; by default, the date and the title
title: Which part of the park did the August 2023 fire burn, and with what severity?
summary: 956 ha burned on the north-eastern edge according to the dNBR and the USGS scale.
answer: |-
  The severity was classified with the dNBR and the official USGS scale...

  During the emergency, about 2,300 ha were mentioned...
method: Data: Sentinel-2 NBR (10 m), median from 15 May to 14 August 2023 (before)...
sections:
  - title: Against REMOTE
    text: REMOTE has no fire indices...
region: {name: Teide, full_name: Teide National Park, area_km2: 188}
authors: [Observatorio de Cambio Global de Sierra Nevada (OBSNEV), Universidad de Granada]
published: 2026-10-29                   # by default, today
collection: National Parks Network, October 2026
tags: [National Parks Network]        # short labels, e.g. the project: the catalog filters by them
basemap: pnoa                           # base map of its maps: osm (default), pnoa (orthophoto) or none
files: mcp_out                          # where to look up the result files by name
results:
  - answer: data/te_burn.json           # the answer of an MCP tool saved with its call
    title: Fire severity of August 2023 (dNBR and USGS scale)
    caption: Severity class of each 10 m pixel.
    chart_title: Area of each severity class inside the park
downloads:
  - {path: informe.pdf, title: Full report (PDF)}
```

The texts of a report are shown as written, in the language of the report (`lang`, below). Each result can be:

| Form | For |
|---|---|
| `answer: data/x.json` | the answer of an MCP tool saved with its call (`{call: {tool, args}, text: [result]}`; the result as an object or as the JSON text that the MCP clients give) |
| `tool:`, `args:` and `result:` | the call and what a function of `monitoreo.services` returned |
| `file: path/of/the/file.tif` | a file written by the MCP server: its call is looked up in its `calls.jsonl` log |

and can have `title`, `caption`, `palette` (the colors of the main layer of a map, e.g. `[8c510a, f2efe6, 01665e]`),
`band` (the layer shown first), `significance: false` (no gray in the trends), `basemap` (the base map of that map,
if it is not that of the report), `view` (where the map opens, `[west, south, east, north]` in degrees; also the part
of the map in the catalog image), `class_labels` (the names of the classes of an area by class, in their order, e.g.
`[Dry, Intermediate, Wet]` instead of “below 0.05”, “0.05 to 0.1”, “0.1 or more”; and of a map in classes), `breaks`
(a map in the classes of its values, as `area_by_class` with `breaks`, e.g. `[0.05, 0.10]`: its layers, except the
difference of a comparison, with a colour per class, those of `area_by_class` or those of `palette`, one per class, and
on clicking a pixel its value and its class), `chart_title` and `chart_caption` (those of the chart, or of the table of the RBR,
of `burn_severity`), `png` (the PNG of its chart to download: see [Two languages](#two-languages)) and `labels` (see
below). Of the report one can also give `question`, `keywords`, `license`, `thumbnail` (the catalog image; by default,
the first map), `lang` and `labels`.

**Name of the area.** Without `region`, the report takes the name of the protected area, the administrative unit or the
country from its tables, and the WDPA ID from the calls. A report with maps alone has no table: if Earth Engine is not
connected, its area is «Protected area WDPA» and the number, so give its `region`.

**Names of the regions in the charts.** The series, zones and legends of the charts are named after the regions of the
calls, as their CSVs have them (e.g. `pinar_denso`, `afectada_solana_sant_maurici`, `control`). `labels` gives the
names the viewer shows instead, in the language of the report, without changing the data files (each chart of
`report.json` keeps them in `region_labels`):

```yaml
labels: {pinar_denso: Dense pine forest, afectada_solana_sant_maurici: Burned south slope, control: Control}
results:
  - answer: data/series.json
    labels: {control: Control ring}       # of this result only, over those of the report
```

**Tags and base map.** `tags` are short labels (up to 40 characters, without `<` or `>`), such as the project or the
series of reports: they appear on the card and on the page of the report, and the catalog filters by them. `basemap`
is the base map its maps open over: `osm` (OpenStreetMap, the default), `pnoa` (the PNOA orthophoto of the Instituto
Geográfico Nacional, only of Spain) or `none`. With `pnoa`, the catalog image is the map over the orthophoto (taken
from the WMS service of the IGN when publishing; without connection, without it) and the credits of the report cite
the orthophoto (*PNOA orthophoto CC BY 4.0 scne.es*).

A result can also be a table made from several (`result: {csv: table.csv, unit: '%', ylabel: ...}`, without
`tool`), e.g. the % of each class of nine `area_by_class`, one per summer: with the columns `region`, `date` and `value`
it is a time series, annual if all its dates are the 1st of January; with `trend: true`, with the Sen line of its own
values (and the Mann-Kendall p-value in its legend). With `chart: series_two` and the column `variable` with two
variables (e.g. the NDVI and the LSWI of each year), it is a chart of both over the years, the first on the left axis
and the second on the right one (their titles, `ylabel` and `other_ylabel`). As it has no call, the method of the report
has to say how it was made, and `uses:` the variables of the catalog it was made from (e.g.
`uses: [{variable: NDVI, sensor: Landsat}, {variable: LSWI, sensor: Landsat}]`): the report lists them among its
variables and cites their references, as those of a call.

**License.** The data and maps of a report are published under the CC BY 4.0 license unless another is given in
`license:`: `CC-BY-SA-4.0`, `CC0-1.0` or `{name: ..., url: ..., text: ...}` (the text follows a colon: "they can be..."). The
viewer shows it in the sheet of the report and in “How to cite”, and that of the site in the footer of each page.

The area, its WDPA ID, the variables, the periods and the types of analysis are taken from the calls. A YAML can have
several reports in `reports:`; its other keys apply to all of them.

### Two languages

A report is in one language, `lang: en` (English, the default) or `lang: es` (Spanish). The two languages of a report
are **two reports with the same `id`** and different `lang`, each with its texts in its language; their results (data,
maps, tables) are the same files. In one YAML, a `lang` at the top applies to all its reports:

```yaml
id: 2026-10-teide-incendio
files: mcp_out
results: [{answer: data/te_burn.json}]
reports:
  - {lang: en, title: Which part of the park did the August 2023 fire burn?, summary: 956 ha burned ...}
  - {lang: es, title: ¿Qué parte del parque quemó el incendio de agosto de 2023?, summary: Ardieron 956 ha ...}
```

The texts that publishing writes itself come out in the language of the report: the default titles of the results, the
names and units of the layers of the maps, their legends (the severity classes, the classes of the values) and how
their colours were stretched, the names of the variables and of the analyses, the titles of the files in the downloads,
the periods (`15 may 2023 - 14 ago 2023`), the default authorship and the license. The codes of the variables (NDVI,
LST) and the references stay as they are.

Each language has its own catalog image (`thumbnail.png`, `thumbnail.es.png`: a `thumbnail` of each spec, or its
first map). Other images with texts can be different in each language too: the figures (`file:` of a PNG, PDF or SVG)
and the downloads. If the file of one language is not the same as that of the other, each keeps its own
(`files/figure.es.png`); publishing one language never replaces the files of the other. The PNG charts that the tools draw (`time_series`, `trend_table`,
`compare_series`, `area_by_class`...) have their texts in English: a report in Spanish does not offer them (the viewer
draws each chart from its CSV, in Spanish), unless its result gives one with `png: path/of/the/chart.png`. Other
images that the tools draw are shown as they are, with their texts in English: the animations (GIF and MP4 of
`timelapse`), the figures of maps (`map_figure`, or `map_layer` with `figure`) and the Sankey diagram of the changes of
a land cover in a table without its broad land covers (`area_by_class` with two years drew it; the viewer now draws
the chart of each region instead). Publishing a report in Spanish with them prints a warning for each one;
to have them in Spanish, give your own file (`file:` of the figure or animation, `png:` of the diagram).


### 3. Publish to the site folder

```bash
monitoreo publish informe.yaml --site ~/visor
```

It converts the GeoTIFFs to COG, copies the CSVs and the downloads, makes the catalog image, writes the `report.json` of
the report and rebuilds `catalog.json` with all the reports, and copies the viewer. Before writing anything it checks the
report: if a file or a piece of data is missing, it publishes nothing. Publishing the same `id` and language again
replaces that report; the other language of the same `id` and its files stay.

```bash
monitoreo serve ~/visor          # the viewer on this computer: http://127.0.0.1:8000/ (or: serve --site ~/visor)
```

### 4. Publish it on the internet

The site folder is a static website: it is published with any web server that handles byte-range requests (the maps
are read in parts), such as GitHub Pages, nginx or Apache.

- **GitHub Pages** (the OBSNEV site): the folder is a clone of the repository
  [monitoreo-obsnev/resultados](https://github.com/monitoreo-obsnev/resultados), separate from the code one so as not to
  weigh it down with the maps, with Pages enabled on its `main` branch (root folder). Publishing is `git add -A`,
  `git commit` and `git push`, and the site updates in a minute; only whoever has write permission on that repository can
  do it, and the history records who published what and when.

  ```bash
  git clone git@github.com:monitoreo-obsnev/resultados.git ~/resultados    # once
  monitoreo publish informe.yaml --site ~/resultados
  cd ~/resultados && git add -A && git commit -m "Informe ..." && git push
  ```

- **OBSNEV web server**: `rsync -av --delete ~/visor/ servidor:/var/www/visor/`. Whoever has access to the server
  publishes.

Check the site before uploading it (or in the continuous integration of the site repository):

```bash
monitoreo publish --check --site ~/visor
```

### From the assistant (MCP)

The `publish_report` tool publishes to the site folder (`site`, the `MONITOREO_SITE` variable or
`~/MonitorEO/visor`) the files that the other tools have just written, with the texts of the report. The server saves
each call that writes files in `MONITOREO_OUTPUT/calls.jsonl`, and from there it gets the call of each file. It also
takes `tags`, `basemap` and `lang` (`en` or `es`: for both languages, call it twice with the same `report_id`). For example: *"Publish in the viewer the map and the table of the trend you just computed,
with the title 'Has the greenness of Sierra Nevada changed?', a one-sentence summary, the tag PRESINMED and the
orthophoto as base map"*. The report stays in the folder; it becomes
public when you upload it (step 4).

### From Python

```python
import monitoreo.services as mo

mo.publish_report('informe.yaml', site='~/visor')          # or a dictionary with the same keys
mo.check_site('~/visor')                                    # [] if everything is fine
mo.remove_report('2026-10-teide-incendio', site='~/visor')            # both languages
mo.remove_report('2026-10-teide-incendio', site='~/visor', lang='es') # only the Spanish one
```

## What each report stores

```
visor/
  index.html, report.html, assets/      the viewer
  catalog.json                          the reports, from the newest to the oldest: one entry per id and language
  reports/2026-10-teide-incendio/
    report.json                         the report in English: texts, area, variables, periods, results, files and calls
    report.es.json                      the same report in Spanish
    maps/*.tif                          the maps as COG, with all their layers
    data/*.csv                          the tables
    files/                              the PNG charts of the tools and the other downloads
    thumbnail.png                       the catalog image (thumbnail.es.png: that of the report in Spanish)
```

Each entry of `catalog.json` has its `lang` and its `path` (`reports/<id>/report.json` or `reports/<id>/report.es.json`),
and the catalog has the footer of each language (`about_by_lang`, `license_by_lang`). The sites published before the
languages, whose reports have no `lang`, are in English and stay valid.

`report.json` describes each result: a map (its COG, its reference system, its bounds in degrees, its resolution and,
for each layer, its name, its unit, its legend and its statistics) or a chart (its CSV, its type and its unit), with the
tool and the arguments that produced it and the equivalent Python call, and its warnings (`warnings`) and the data of
its values (`data_source`), if the result has them. They are open data: anyone can use
`catalog.json` and `report.json` to read the results from another program.

## Maintenance

- **Remove a report**: `monitoreo publish --remove ID --site ~/visor` (both languages); only one of them, with its
  files that the other one does not use: `monitoreo publish --remove ID --lang es --site ~/visor`.
- **Change the tags of a published report** without publishing it again (e.g. those published before the tags, whose
  YAML is elsewhere): `monitoreo publish --tags ID Snow "National parks" --site ~/visor` (`--tags ID` alone removes
  them; in Python, `services.tag_report`): those of both languages. Published again from a YAML without `tags`, a
  report keeps those it had;
  `tags: []` removes them.
- **Correct a report**: change the YAML and publish it again (same `id`).
- **Update the viewer** after updating `monitoreo`: `monitoreo publish --site ~/visor` copies the new viewer and
  rebuilds the catalog, without touching the reports.
- The browser libraries (OpenLayers, proj4, geotiff.js and Vega-Lite) are loaded from jsDelivr in fixed versions
  and with their fingerprint (SRI): the viewer does not change until they are updated in `src/monitoreo/viewer`.
- Size: a COG takes a little more than its GeoTIFF (it carries overviews to see it from afar). GitHub accepts files of
  up to 100 MB and Pages sites of up to 1 GB; for more, the OBSNEV server.

## First reports: the National Parks Network

The seven analyses of the report *MonitorEO for the monitoring of the National Parks Network* (October 2026),
computed with the MCP server, are published with a single YAML (`publicar.yaml`, next to the report):

| Park | Question | Results |
|---|---|---|
| Sierra Nevada | In which season of the year has the greenness changed since 2001, and where? | map of the EVI trend, trends by month, monthly series |
| Sierra de Guadarrama | Is the surface of the park warming up in summer? | map of the 2023 temperature (Landsat), series and summer trend (MODIS) |
| Picos de Europa | Does the park have less snow today than at the beginning of the century? | map of the spring snow difference, comparison by month |
| Aigüestortes i Estany de Sant Maurici | In which months is snow being lost? | trends by month, monthly series |
| Ordesa y Monte Perdido | How has the vegetation changed in 40 years? | map of the NDVI trend, series with the Sen lines, three trends |
| Sierra de las Nieves | How much greenness did the park lose in the 2023 drought? | map of the summer NDVI difference, comparison by month |
| Teide | Which part of the park did the August 2023 fire burn? | map of the severity (dNBR), hectares of each class |

```bash
monitoreo publish publicar.yaml --site ~/resultados
```
