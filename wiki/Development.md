*[Versión en español](Desarrollo)*

# Development

For those who change the code of MonitorEO or publish its versions. To use the tools, start with
[Home](English#where-do-i-start).

## How a change is made

Three people change MonitorEO at the same time, and each function reaches every tool. So every change follows the
same path:

1. **One branch per change**, from an up-to-date `origin/main` (`git fetch origin` and
   `git switch -c <topic> origin/main`). There are never commits on `main`.
2. **Look at what the others are doing, and announce your change** (team decision of 2026-11-27). Branches stay on
   each computer until their pull request, so the work in progress is only seen in the issues labelled
   `in progress` and in the open pull requests (`gh issue list --label "in progress"`, `gh pr list --state open`). If
   one touches the same files or function, agree with its author before starting. Once you know what your change will
   touch, open an issue with the label `in progress`, assigned to yourself, with what it will do and what it will
   touch; its pull request closes it (`Closes #<n>`). A release (its branch `release-*` is the announcement) and
   documentation alone do not need one.
3. **The change in every tool that has that function**, with its help:
   - a new variable comes with its references with DOI (of the formula and of the Earth Engine data, with its credit
     line), its unit in UDUNITS, and its place in the help of the MCP server, the assistant, QGIS and R;
   - a new option reaches the command line, the MCP server, the assistant, QGIS, R, the Earth Engine app, the field
     app and the viewer, or the pull request says why not.
4. **Tests** that cover the change, and the offline tests pass (see [Tests](#tests)). If the roxygen of R changed,
   the help is regenerated with roxygen2. If the catalog changed, the Earth Engine app is rebuilt with `gee/build.py`;
   the test `test_app_has_the_catalog` warns if not.
5. **The wiki**, in the Spanish and English pages of the folder `wiki/` of the repository, on the same branch and in
   the same pull request as the code. If its sections or pages change, the sidebar (with every section) is rebuilt
   with `python wiki/scripts/sidebar.py`; the test `tests/test_wiki_folder.py` warns if not.
6. **The changelog**, at the end of `README.md`: what users notice goes, in English, under `### Unreleased`, one line
   per change with the tools it reaches: `- **QGIS plugin, Earth Engine app**: <what users get>.`, or
   `- **Assistant** (fix): <the error that no longer happens>.` for a fix. The next version gives it its heading.
   `.github/changelog.py` has the format and the names of the tools; `tests/test_changelog.py` checks it.
7. Just before the pull request, **`main` is merged into the branch** (`git merge origin/main`, no rebase) and the
   tests are run again: a merge without text conflicts can still break what `main` added in the meantime.
8. **A pull request to `main`**, with the list of the template (`.github/PULL_REQUEST_TEMPLATE.md`) and what was not
   checked. On every pull request GitHub runs the offline tests and the checker of the branch (the workflow **Tests**,
   `.github/workflows/tests.yml`) on the merge of the branch with `main`, in a clean environment; a pull request is
   merged only with that workflow green (the protection of `main` can require it). Whoever opened it merges it when it
   is ready and green
   (`gh pr checks <n> --watch`, then `gh pr merge <n> --merge --delete-branch`); nothing is pushed to `main` directly.
   When it is merged, the workflow **Wiki** (`.github/workflows/wiki.yml`) copies `wiki/` over the `master` of the
   wiki and publishes it: nobody pushes the wiki by hand or edits it in the web editor of GitHub, which the next run
   overwrites (team decision of 2026-12-21).
9. **Merged branches are always deleted.** The workflow `.github/workflows/delete-merged-branch.yml` deletes the
   branch on GitHub when its pull request is merged. Locally, delete them with `git branch -d <branch>` (it does not
   delete an unmerged branch). With `git config fetch.prune true`, `git fetch` forgets the
   branches deleted on GitHub.

**With Claude Code**, the repository carries this methodology as a *skill*, `monitoreo-change`
(`.claude/skills/monitoreo-change`). Claude follows it in every change without being asked, and a `CLAUDE.md`
reminds it. It has guides for each kind of change (`references/`: a new variable, a function or option, the
documentation, a version). It also has a checker of the branch, which works with or without Claude:

```bash
python .claude/skills/monitoreo-change/scripts/check_change.py --tests
```

The checker looks at:
- that the work is on a branch, and that it merges into `origin/main` without conflicts;
- that `main` has not changed the skill or `CLAUDE.md` since the branch started (Claude reads them from the branch,
  so a branch behind `main` would follow the old rules until `main` is merged in);
- in a version: that its tag is new and after the last one, and that no other version is in progress;
- the references, the data and the UDUNITS units of every variable;
- that the Earth Engine app, the wiki (`wiki/`) and the help of the tools know the new variables;
- the R help, `.zenodo.json` and the versions;
- the changelog of the README: its format, its last release against the versions of the files and, if the branch
  changes what users get, that it has its lines.

Claude asks before pushing a branch, opening or merging a pull request, updating the Earth Engine app in the Code
Editor or deploying the broker of the shared account; the issue that announces a change it opens without asking. After
each merge that changes what users get it publishes a version, without asking again (team decision of 2026-11-09);
documentation you ask for without code goes in a pull request that changes only `wiki/`, which it opens and merges
when **Tests** is green, also without asking again (2026-12-21). Before it computes
in Earth Engine, it says with which project. To improve the skill, change it in a pull request like any
other change; `evals/` has its test cases. Each of us has their own Claude, and the memory of one is invisible to the
others: the decisions of the team go into the skill or `CLAUDE.md`, through a pull request, never only into the
memory of one Claude.

## Languages of the texts

The texts of the tools (QGIS plugin, AI assistant, Earth Engine app, results viewer, reports, installers,
command line, R and Python packages, MCP server) are in English; the documentation is in Spanish and English. Each
wiki page has its English page (and the README has both languages). So the new texts of a tool are written in English,
and the new sections of the manual are written in both languages. The AI assistant keeps answering in the
language of each question.

## Where each tool is

They all use **the same functions** (`monitoreo.services`), so the same computation gives the same result in all of
them; the Earth Engine app is the JavaScript translation of the core of the package.

| Tool | Folder of the [repository](https://github.com/monitoreo-obsnev/monitoreo) | Manual |
|---|---|---|
| Earth Engine app | `gee` | [Earth Engine app](Earth-Engine-app) |
| Python package `monitoreo` and command line | `src/monitoreo` (`cli.py`) | [Python package](Python-package), [Command line](Command-line) |
| QGIS plugin **MonitorEO** | `qgis/monitoreo_qgis` | [QGIS plugin](QGIS-plugin) |
| MCP server | `src/monitoreo/mcp_server.py` | [MCP server](MCP-server) |
| AI assistant | `src/monitoreo/assistant.py` (web server, window and MCP client), `ui/assistant.html` (the page, with Leaflet in `ui/vendor`), `report.py` (the report and the map views), `report_es.py` (its texts in Spanish), `engine.py` (Ollama) and `manual.py` (search in this wiki); `wiki.py`, the section of this wiki of each variable, for the links of the results (`manual`; its copy in `gee/core.js`, `wikiSection`; `tests/test_wiki_links.py` checks that every variable of the catalog has its own and that their headings are those of Conceptos and Concepts) | [Assistant](Assistant) |
| R package `monitoreo` | `r/monitoreo` | [R package](R-package) |
| Results viewer | `src/monitoreo/viewer`, `monitoreo publish` | [Results viewer](Results-viewer) |
| Field app **MonitorEO Campo** (Android and iPhone) | `campo` (see [Field app](#field-app)) | [Field app](Field-app) |

Everything is computed in Google Earth Engine: with the account and project of each user or, without a project, with
the [shared account](#shared-account) of MonitorEO (the app, always with the project of MonitorEO). The only server is
the small broker of the shared account, in Cloud Run.

## Catalog

`src/monitoreo/catalog.json` is the catalog of variables and is maintained by hand in this repository: collection,
formula, scale and offset of the bands, unit, quality bands and colour ramp of each one. `catalog.EXTRA` adds the NBR,
the RBR and the RdNBR of Sentinel-2 and Landsat (fires; the RdNBR, also of MODIS Terra and Aqua), the fixed layers (the
elevation and the slope, with the template `DEM`; the variables of WorldClim; the topographic wetness index, `TWI`,
ref 148, with the template `MERIT_HYDRO`) and the categorical layers `ECOREGION` (149) and `BIOME` (150), with the
template `RESOLVE`: 82 entries in all (`tests/test_offline.py`). The Earth Engine app carries a copy, written by
`gee/build.py`.

**The topographic wetness index.** Its formula in the catalog is `TWI(elv,upa)`, the two bands of MERIT Hydro
(`sensors.parse_formula` recognizes it, `sensors.is_twi`), and its constants are in `sensors.TWI` (`area_scale`, the m²
of a km² of `upa`, and `min_tan_slope`, 0.001). `variable._twi` computes it on the grid of the elevation, so that the
interpolation and the mean of the bigger pixels are those of the TWI; `twiImage` of `gee/core.js` makes the same calls
of Earth Engine in the same order, and `tests/test_themes.py` compares them
(`test_the_app_builds_the_twi_as_the_package`).

**Publications of the team.** The pages [Publications](Publications) and [Publicaciones](Publicaciones) list
articles of the team, each a section `###` with the question it answered (the title, which the assistant searches),
the citation with its DOI, a summary in our own words and **With MonitorEO**: the variables, the tools and the request
for the assistant. `manual.LISTS` makes the search skip their introduction, and a question that asks for articles or
examples (`manual.EXAMPLES`) weighs them more. To add an article, write its section in both pages with the same format,
under the theme of its main variable.

**Themes.** `catalog.THEMES` groups the variables for the menus of the QGIS plugin and the Earth Engine app (and the
`theme` of `list_variables`): each theme has its variables (`indices`) and, if any, its own analyses (`analyses`, e.g.
`burn_severity` in `fire`). Every variable goes in one theme (`tests/test_themes.py` and `check_change.py` check it); a
new kind of functionality, such as species distribution models, gets its own theme in both menus. An analysis of a
theme is in every tool (`tests/test_burn_tools.py` checks it): the command line (`monitoreo burn`), the R package, and
the QGIS plugin and the Earth Engine app only in its theme (`theme_has` in `qgis/monitoreo_qgis/dock.py`, `themeHas`
in `gee/ui.js`). The maps of the burn severity are drawn by `fire.map_style` (the band `severity` and the classes of its
index, those of the USGS for the dNBR or those of Miller and Thode for the RdNBR, `fire.CLASSES`; or the ramp of the
RBR) and `fire.class_label` (the legend) in the assistant (`report.map_style`) and in the QGIS plugin, which bundles
`monitoreo` without `report.py`.

**Earth Engine data by its ID and the GEE Community Catalog.** Outside the catalog, the tools compute any image or
collection of Earth Engine by its ID ([Concepts](Concepts#earth-engine-data-by-its-id)): `variable.py` has the kinds
`collection` and `image` of a spec (with `band`, `scale`, `offset`, `unit` and `terrain`), `check_asset` (also a
collection of tiles without dates, with `assets.first_date`) and `check_dates` refuse what cannot be computed,
`given_unit` gives the unit of the data (`degree` with a `terrain`; empty is not given) and `_udunits_text` refuses the
units that are not UDUNITS after translating `DIMENSIONLESS`, `UNIT_WORDS` and `assets.UNITS`; `data_name` names the
data (ID, band and terrain) in every title. Several bands combined on each pixel (`band_reducer`, `BAND_REDUCERS`:
`sum` and `mean`): `check_bands` checks them before Earth Engine, in the same words in every tool (also `customEntry` of
`gee/core.js` and `check_data` of the R package), `_combine` sums or averages them only where all of them have data, in
the projection of the first one, and `band_text`, `band_words` and `band_stem` name them in titles, sentences and files;
`tests/test_themes.py` (`test_the_app_combines_bands_as_the_package`) compares the app with the package, and
`qgis/test_bands_offline.py` tests **Combine bands** of the QGIS plugin. `services.make_spec` refuses an ID given as
`variable` before anything else,
and `_with_source_doc` adds `SOURCE_DOC` to the docstring of every function with `**source`; `catalog.unit_of` turns the
sums of rates per month, per day or per N days into totals (`RATE_UDUNITS`). `assets.py` reads what an ID is
(`describe`: `ee.data.getAsset` and `listImages`, and the STAC record of the Earth Engine data catalog, whose units it
translates to UDUNITS with `UNITS`; a record that cannot be read now is read again after `RETRY` seconds, and the IDs of
that catalog without a record are cited with its page, `in_data_catalog`) and how to cite it (`cite`, used by
`references.of_asset`, which adds the credit lines of `references.FAMILIES`: Copernicus Sentinel, Copernicus DEM and
Landsat). `community.py` lists the GEE Community Catalog from `community.json.gz`, a copy (compressed) of its index
(`community_datasets.json` of `samapriya/awesome-gee-community-datasets`, CC BY 4.0) without its tables and its
insiders-only datasets; refresh it with `python -m monitoreo.community`, which fails if the catalog has a theme that
`community.THEMES` (its names in Spanish) does not know. `catalog.OTHER_THEMES` adds the themes `earth_engine` and
`community` to the menus (`services.themes`). The reports and READMEs describe these data in `report.item_facts`
(**Data**). Tests: `tests/test_assets.py`, `tests/test_assets_tools.py` (the tools) and `tests/test_assets_qgis.py` (the
help ⓘ of QGIS), without Earth Engine. In the tools: `monitoreo asset` and `monitoreo community` (`cli.py`); the tools
`describe_asset`, `community_themes` and `community_datasets`, and `SOURCE_DOC` in the description of every tool with
`band` (`mcp_server.py`); `mo_asset()`, `mo_community_themes()` and `mo_community()` (R); `data_block` in
`qgis/monitoreo_qgis/dock.py`; and, in the Earth Engine app, `customEntry`, `assetInfo` and `fromCollection` of
`gee/core.js`, checked against Python by `tests/test_gee.py` (in Earth Engine) and `tests/test_themes.py` (units, errors
and the panel, without Earth Engine). The app carries a slim copy of the index in `gee/catalog.js` (`community_index` of
`gee/build.py`): rebuild it after refreshing the index.

**The dates of the data.** `coverage.py` gives the Earth Engine collections of each variable with the dates of their
images and their short titles (with the product level), from the copy of the index of the Earth Engine data catalog
(`eecatalog.json.gz`, refreshed with `python -m monitoreo.eecatalog`; the Landsat of the catalog is its four
collections, Landsat 7 until 2003-05-31): `coverage.check`, called by `variable.specs` for every spec (also those of the
conditions of `where` and of the recipes), refuses a period before the first image, in a gap between the collections or
after today (`coverage.refused`, which `steps.map_steps` also uses to offer only the maps of the steps with images) and
warns of the days without them (those of a condition of `where` begin with *where, the condition on ...*:
`coverage.labelled`); `services._cited` collects those warnings (`coverage.collect`) into `warnings` of the answers and
the data of their values (`coverage.used`, from `make_spec`) into `data_source`, which `charts` writes under the charts
and `report.item_facts` in **Data source** and **Warnings** ([Concepts](Concepts#the-dates-of-the-data)). The other
tools pass them on: `_notes` of `mcp_server.py`, `data_warnings` of `assistant.py`, `_data_warnings` of `cli.py`,
`notes_label` and `result_warnings` of the QGIS plugin, `cited`, `answer` and `coverage.noted` (`mo_image()`) of R, and
in the app `checkPeriod`, `notes`, `withNotes` and `sourceText` of `gee/core.js` (the panel of `gee/ui.js` keeps those
of each computation, `runNotes`), from the key `coverage` of `gee/catalog.js` (`coverage.app_index`: rebuild it with
`python gee/build.py --indexes-only` after refreshing the index). Tests: `tests/test_coverage.py` (also the app, in
Node) and `qgis/test_dates_offline.py`.

**Restricted mode, logs and crashes.** earthengine-api warns (a `UserWarning` of `ee/data.py`) when an answer of Earth
Engine says that the project is in restricted mode (header `x-earth-engine-quota-status`, `parallelism_restricted`);
`services.watch_quota` wraps `warnings.showwarning` to note it (and prints it at most every 5 minutes) and
`services.quota_warning` gives its text for the project connected (shared account or own), which `mcp_server.tool`
(`quota_warning` in the answers, and at the end of the errors of the tools that compute), `assistant.py` (a notice and
the model), `_quota_notice` of `cli.py`, `quota_text` of the QGIS plugin and `quota_check` of R pass on. The broker (`broker/main.py`, `restricted`) asks Earth Engine for a constant
(`value:compute`) with a token of monitoreo-public every `QUOTA_TTL` (600 s) and reads that header: `/usage` gives
`restricted` (`null` when it cannot ask; also `true` when Earth Engine has counted the whole quota, `quota_reached`)
and, while it is `true`, 0 left (`left_hours`, `project_left_hours`), but it still gives tokens. The tools no longer
read `/usage` nor show the EECUs spent (`services.eecu_usage`, `eecu_warning`, `monitoreo eecu`, the MCP tool
`eecu_usage`, `mo_eecu()` and the bars of the assistant and QGIS were removed: their count was not that of Earth
Engine and confused users): the warning of restricted mode comes from the answers of Earth Engine to the computations
(`services.watch_quota`). "Send the logs"
(`logs.py`) fits the request to the form in `BODY_BYTES` (it answered HTTP 413 above some 32.7 KB, measured on
2026-11-19): `collect` compacts the logs (`compact`: warnings repeated, retries of googleapiclient) and cuts them by the
size of the request (`size`), so that what the user sees is what is sent. The MCP server enables `faulthandler` (also
`-X faulthandler` when the assistant starts it), and `Assistant._until_closed` logs the call during which it stopped on
its own (`stopped_text`). Tests: `tests/test_restricted_mode.py`, `tests/test_logs.py`, `tests/test_assistant.py`.

**Categorical layers.** The ecoregions and biomes of RESOLVE Ecoregions 2017 (`ECOREGION` and `BIOME`, sensor
`RESOLVE`, theme `ecosystems` of `catalog.THEMES`; [Concepts](Concepts#ecoregion-and-biome-ecoregions-and-biomes)) are
entries with `classes`, the key of their table of classes in the section `classes` of `catalog.json`: `ecoregions` (847
rows: the ECO_ID of each ecoregion and Rock and Ice, 0, with its name, its colour and its biome, `group`) and `biomes`
(15 rows: the 14 biomes and Rock and Ice, 99, a code of MonitorEO, with its name, its colour and its name in Spanish,
`name_es`). `monitoreo/categorical.py` does it all: `image` rasterizes the polygons (the ECO_ID of each pixel) and takes
the biome from the ECO_ID with the table (`remap`), with the majority class on pixels more than twice as big as 1 km;
`legend` and `vis` give the legend and the colours of the maps (`services._class_map`, with the classes of the region
from `present`); `condition`, `keep` and `text`, the conditions of `where` with `classes` or `exclude`; `check_stats`
and `check_options` refuse the statistics and resamplings that would mix the classes; `find`, the search of
`list_classes`. `classes.mode_of` gives the mode `classes` of `area_by_class` (and `classes.by_group`, the hectares of
each biome), `services.zones_of` the zones by class, and `readme.py`, `report.py` and `publish.py` describe the codes
(without a unit: `catalog.CLASS_UNIT`, `[class]`, has no UDUNITS name, `NO_UDUNITS`). The Earth Engine app has the same
in `gee/core.js` (`isCategorical`, `categoricalImage`, `classVis`, `categoryLegend`, `classCondition`, `classKeep`,
`classZone`, `classAreaLegend`...). Tests: `tests/test_categorical.py` (without Earth Engine: the table, the module, the
tools and the app with node) and the cases of `tests/test_gee.py` with `ref` 149 and 150 (with Earth Engine).

**Biomes, `within` and the coordinate system.** `areas.check` checks a region before asking Earth Engine anything (also
its `within`, and the codes of `biome_id` with `biome_codes`). A biome is the union of its ecoregions, those of
`catalog.ecoregions_of_biome` (those of the table of classes, so that Rock and Ice is 99 and not the 11 of the data),
dissolved with a tolerance of 100 m (`BIOME_MAX_ERROR`); with `within`, only those that touch that region are joined,
and `_within` keeps the part of each polygon inside it. `areas.auto_crs` (and `crs_for`, without Earth Engine) chooses
the system of the statistics and grids: the UTM zone of the centre or, if the region spans more than `WIDE_DEGREES`
(40) degrees of longitude, `GLOBAL_CRS` (EPSG:6933 by its WKT, as Earth Engine does not parse the code; `GLOBAL_CRS_CODE` and `crs_name` name it to users, `crs_code` identifies it with GDAL); `timeseries.region_crs` and
`services._grid` use it, and the app, `regionCrs` of `gee/core.js`. `references._region` cites RESOLVE with a biome,
and the data of the region of `within`; `report.region_text` names the ecoregions of a list by their names. Tests:
`tests/test_regions.py` (without Earth Engine) and the cases of `tests/test_gee.py` with biomes.

**Suggestions and errors.** `about.feedback(tool, version)` gives the links of the button **Suggest a change or report
an error**: the GitHub templates of `.github/ISSUE_TEMPLATE` (error and suggestion, with the fields `tool` and
`version` filled from the URL) and the anonymous Google Form of the team (account everest@go.ugr.es; no sign-in, no
email and no files, so that it stays anonymous). If the questions of the form change, update `about.FORM_FIELDS` (the
`entry.` ids, in the preview of the form, `FB_PUBLIC_LOAD_DATA_`) and `about.TOOLS`.

**True colour.** The true colour of the images of a variable ([Concepts](Concepts#true-colour-rgb-of-the-images)) is
computed with them, not apart. `sensors.RGB` has the red, green and blue bands of each sensor with their scale and
offset (Sentinel-2, Landsat, and `MOD09GA` and `MYD09GA` of the cloud frequency), and `sensors.rgb_of(entry)` says
whether a variable has them. With `rgb=True`, `sensors.collection` (and `scf_collection`, `cf_collection`) adds them to
each image, masked where the variable has no data (`_with_rgb`), so that they are the same pixels. `composite`
aggregates them with the metric (its `bands`) and, with `max` and `min`, takes them from the image of the extreme of
the variable (`MOSAICS`, with `qualityMosaic`); `composite.check_rgb_metric` and `variable.check_rgb` refuse, without
Earth Engine, what has no colours. `variable.image(spec, region, res, rgb=True)` gives the bands `red`, `green` and
`blue`; `maps.rgb_vis` stretches them together (`RGB_STRETCH`, the percentiles 2 and 98; `RGB_RANGE`, 0 to 0.3,
without computing them), and the tools call `services.rgb_map`, `download_rgb` and `has_rgb` (the field `rgb` of
`list_variables` and `describe_variable`). They cite their data, not the formula (`references.RGB`), and the viewer
does not publish them yet (`publish._results`). In the QGIS plugin, `maps_work` (`dock.py`) computes the index and its
true colour with the same options, the true colour on the pixel size of the index; in the assistant, **Layer** asks
`/api/map/step` with `rgb` (`Assistant.step_map`: `rgb_map` with the arguments of the map, under its key plus `|rgb`;
each one without `quick`, stretched between the percentiles 2 and 98 of its own reflectance, one at a time), and
`report.map_view` draws **Both** as two layers. The Earth Engine app has the same in `gee/core.js`
(`RGB`, `rgbOf`, `checkRgb`, `image(..., rgb)`, `rgbVis`), with the same messages. Tests: `tests/test_rgb.py` (the
services, without Earth Engine) and the true colour of `tests/test_ee.py` (with it), `tests/test_rgb_tools.py`
(command line and MCP server), `tests/test_assistant_rgb.py`, `tests/test_rgb_qgis.py` and `qgis/test_rgb_offline.py`
(QGIS plugin, see [QGIS plugin](#qgis-plugin)), `tests/test_rgb_gee.py` (the app: the same refusals as Python, with
node, and `monitoreo_app.js` up to date), the `rgb_*` cases of `tests/test_gee.py` (the stretch of the app and of
Python, with Earth Engine) and, in R, `r/monitoreo/tests/testthat/test-monitoreo.R`.

**Map colours.** Every colour ramp is stretched between the percentiles `maps.STRETCH = (1, 99)` of the values of the
map over the region ([Concepts](Concepts#map-colours)); the true colour, between those of `maps.RGB_STRETCH = (2, 98)`.
`maps.check_percentiles(percentiles, default=None)` checks, before Earth Engine, those the user gives (a list or tuple
of two numbers, or a text such as `'1,99'` or `'2 98'`; 0 ≤ low < high ≤ 100; otherwise, `ValueError`), and every
service calls it first. `maps.ordered(vmin, vmax, given, what)` refuses with a `ValueError` a single end given that goes
beyond the other one, that of its percentile (the ramp would be painted the other way round); in the slope, the z and
the difference, the other end is its symmetric around 0. `download_trend`, `download_comparison` and `download_rgb` also
take `percentiles`, `vmin` and `vmax`. The reducer is `ee.Reducer.percentile([lo, hi], ['lo', 'hi'])` (`maps._reducer`):
its outputs are named, `value_lo` and `value_hi` (of the true colour, `red_lo`, `red_hi`...), because those of Earth
Engine for a percentile with decimals (2.5) are not obvious. `maps.vis_params(..., percentiles=None, describe=False)`
and `maps.rgb_vis(...)`, with `describe=True`, return the ramp and how it was stretched: `maps.stretch_of(over, (lo,
hi), vmin_given, vmax_given, catalog=False)` gives `{'method': 'percentiles' | 'given' | 'mixed' | 'catalog' | 'fixed',
'percentiles': [lo, hi], 'text'}` (`maps.stretch_text`, its text), which is the `stretch` of the results of `map_layer`,
`map_figure`, `rgb_map`, `trend_map`, `compare_map`, `download_image`, `download_rgb`, `download_comparison` and
`timelapse`. `report.colours_text` puts it in the facts of the README (*Colours*), `report._how` in the legends of the
reports, `publish` in those of the viewer (`legend['how']`, with the percentiles `p_low` and `p_high` of each band) and
`assistant.stretch_text` in those of the page of the assistant. `maps.frame_ranges(images, geom, scale, percentiles)`
gives the range `(lo, hi)` of each frame or step in a single request (`getInfo`), `(None, None)` if it has no values,
and `maps.frame_stretch(ranges, percentiles, vmin_given, vmax_given)` says how they were stretched (`per_frame`;
`catalog` if it fails in all of them, or those without values in `catalog_frames`, from 1): `services.timelapse` uses it
with `same_colours=False` (by default, one ramp for every frame, from the lowest to the highest of those ranges: `maps.union`, or, if Earth
Engine cannot compute them, that of the map of `animation.range_image`; and always with `vmin` and `vmax`; `frames[i]` has
its `min` and `max`, and `animation.frames` and the GIF, a ramp per frame), and so does `notebook.time_slider`. `trend_map` and `compare_map` make the slope, the z and
the difference symmetric; the tau, the p_value, the classes, the burn severity and the RBR (`fire.RBR_RANGE`) have fixed
ranges. In the assistant, the box *Colours* asks `/api/map/range` (`Assistant.set_range`), which makes the map of the
result again with its `percentiles`, `vmin` and `vmax` and keeps them in it (`item['range']`), and `Assistant.map_call`
passes them to the maps of its steps. In QGIS, `ColourRange` (the fields of each group) and `restretch` (`dock.py`); in
the app, `colourRange` and `stretchText` (`gee/ui.js`) and `mo.STRETCH`, `mo.checkPercentiles`, `mo.checkRange`,
`mo.stretchReducer`, `mo.stretchOf`, `mo.frameRanges` and `mo.frameVis` (`gee/core.js`). Tests: `tests/test_stretch.py`
(every tool, without Earth Engine), `tests/test_stretch_gee.py` (the app, with node), `tests/test_animation.py`,
`tests/test_notebook.py`, `tests/test_assistant.py` and `qgis/test_parameters_offline.py`.

Details of the computation, in the code:

- `FIXES` in `catalog.py`: the scale of the LAI of MCD15A3H is 0.1, not 0.01.
- The scale and offset of the bands are applied before the formula (EVI, the albedo and the chlorophyll of Sentinel-2
  need reflectances, not the unscaled bands).
- The band names of the formulas are compared case-insensitively (`LST_day_1km` of entries 15 and 16).
- The MODIS flag values (e.g. 250 = cloud in `NDSI_Snow_Cover`) are always discarded.
- Landsat 7 is only used until 31-5-2003, as the catalog says.
- The tables of classes of RESOLVE come from the attribute table of its shapefile, with the biome of each ecoregion as
  the data give it (e.g. ECO_ID 316, Godavari-Krishna mangroves, in biome 13); the colours of 8 ecoregions (ECO_ID 204,
  245, 259, 286, 316, 317, 453 and 763) are those that the example of the Earth Engine catalog sets, because those of
  the asset may be older.
- WDPA changed its schema in Earth Engine: the ID is now `SITE_ID` (before, `WDPAID`).
- The public tables of Earth Engine that MonitorEO derives from the data of others (the seas of Marine Regions,
  `monitoreo.seas`, and the municipalities of the IGN, `monitoreo.municipalities`) carry, in every feature and in the
  asset, their source, citation, licence and modifications (`monitoreo.tables`), as CC BY 4.0 asks: an export of Earth
  Engine keeps the properties of the features, not those of the asset. `upload` writes them; for a table that lacks
  them, `python -m monitoreo.seas attribute --project ee-ugr-default-project` (or `monitoreo.municipalities`) exports
  it with them and replaces it, without its harvest. If MonitorEO changes how a table is made, change its
  `MODIFICATIONS` too.

## Tests

```bash
PYTHONPATH=src python -m pytest tests -q -m "not ee"   # without Earth Engine or network
EE_PROJECT=my-project pytest -m ee                  # with Earth Engine (the gee app, with npm install in gee)
```

GitHub runs the offline tests on every pull request and every push to `main` (workflow **Tests**,
`.github/workflows/tests.yml`), with the packages of `environment.yml` from conda-forge and without the wiki: the tests
that need its clone are skipped there. Its job **R tests** runs those of the R package, without Earth Engine. By hand:

```bash
RETICULATE_PYTHON=$(which python) PYTHONPATH=$PWD/src Rscript -e 'pkgload::load_all("r/monitoreo"); testthat::test_dir("r/monitoreo/tests/testthat")'
```

The tests use the code of `src/` of the clone even if the environment has the GitHub version installed. If there are
packages installed with `pip install --user`, add `PYTHONNOUSERSITE=1` (see [Troubleshooting](Troubleshooting)).

To test the command line or the MCP server with unpublished changes:
`PYTHONPATH=src python -m monitoreo.cli mcp --no-update` (or `pip install -e .` in a separate environment, which
neither `monitoreo mcp` nor eHabitat+ update). The assistant, the same way: `PYTHONPATH=src python -m monitoreo.cli assistant --no-update`.

In the assistant, the model only sees the answers of `list_variables`, `describe_variable` and
`find_protected_areas` (`ADVICE` in `assistant.py`) and those of the exports to Google Drive and `task_status`
(`TASKS`, without values: the identifier and the state of the task); those of the computation and download tools
(`RESULTS`) go to the page and the report, and the model receives an acknowledgement without values. The `manual` tool
is not of the MCP server: the assistant answers it with `manual.search`, which searches this wiki (downloaded from
`raw.githubusercontent.com/wiki/...` to `~/MonitorEO/wiki`); so what is written here is what the assistant knows about
MonitorEO. `OTHER_TOOLS` recognizes the requests for other tools, and `fix_links` changes the links to the wiki that do
not exist. `tests/test_assistant.py` checks it with a test model. The instructions of the model (`PROMPT`, with the
guide of sensors and the list of variables of the catalog) are in the same file and are updated with the package.

The page opens in its own window with [pywebview](https://pywebview.flowrl.com) (WebKit on macOS, WebView2 on Windows,
Qt WebEngine or GTK on Linux): `run` starts the server in a thread and the window in the main one, and closing it stops
the server (if a computation is running, pywebview asks first: the `closing` event sets `confirm_close`, and
`WINDOW_TEXTS` translates the question and the macOS menu; the page then does not show **Close the assistant**); without
pywebview, or if it cannot open it, it uses the browser (`--browser` forces it). The update at startup
(`_update_in_window` in `cli.py`) shows a small window while pip installs and then starts the assistant in another
process, because pywebview only starts once in each. The maps of the page use [Leaflet](https://leafletjs.com) 1.9.4,
copied in `ui/vendor/leaflet` (BSD-2 license) so that it works without depending on a CDN, with the Earth Engine tiles
of `map_layer`, `trend_map` and `compare_map` (the viewer of results does the same: OpenLayers, proj4, geotiff.js and
Vega are copied from their packages of npm in `viewer/assets/vendor`, with their licences and the SRI of those files,
checked by `tests/test_publish.py`); the results over regions (`PERIOD_MAP`) also bring the map of the median
of their period, or of their last year if it is longer (`Assistant.period_map`: `map_layer` with `quick=False` and
`preview=False`, only the tiles, without preview, with its colours between the percentiles 1 and 99 of its values:
`Assistant.map_call`; if Earth Engine cannot compute them, the colour ramp of the catalog; `quick` is hidden from the
model like the arguments of `HIDDEN`). The maps of each step (`steps.map_steps`, with the windows of `composite.windows`
and `composite.bins`, the same ones as the series) are made when they are chosen in the page (`/api/map/step`,
`Assistant.step_map`), all with the range of the map of the result (`assistant.common_range`: that of the whole period,
its percentiles 1 and 99, or the range the user chose for the result, `/api/map/range`), so that they can be compared
as the frames of an animation; the maps of classes, the true colour, the parts of a trend and the metrics of
`animation.TOTALS` (sum, count and days, whose range of the period would be as many times bigger as its dates) keep
each one its own colours (its percentiles 1 and 99). The QGIS plugin offers the same steps in the windows of its series and trends (`result_maps`
in `dock.py`), but as GeoTIFF (`download_image` and `download_trend`), with the ramp of the first map of the result
applied in QGIS (**Same colours in every map of a series**, checked by default) or, unchecked, each one with
its own ramp. If the
percentiles fail in any map, `maps.vis_params` also uses the ramp of the catalog. The value and the series of a pixel
are `region_stats` and `time_series` with `{"point": [lon, lat]}`. **Add this view to the report** composes on the
server (`report.map_view`, with Pillow) the background tiles and the Earth Engine ones of the frame, with the pixel
marked and the credits, in a PNG that goes inside the report.

The installers are in `installer/`: `macos/instalar.sh`, `linux/instalar.sh` and `windows/instalar.bat` (saved with Windows line endings,
`-text` in `.gitattributes`, and without accents). They install the `environment.yml` of `main` with micromamba in
`~/MonitorEO/entorno`, create the Desktop shortcut (on Windows, a shortcut with the same name) and open the assistant
with `python -s -m monitoreo.cli assistant`,
without a terminal: on macOS, the app `MonitorEO AI Assistant.app` (an `Info.plist` and a script; since the computer
itself creates it, it is not quarantined and does not need to be signed); on Windows, a shortcut to `pythonw.exe`.
Without a terminal, the messages go to `~/MonitorEO/assistant-output.log`. They are downloaded from
`raw.githubusercontent.com` with the one-line commands of [Assistant](Assistant#installation) (what curl downloads is
not quarantined on macOS nor given the Internet mark on Windows, so they are not blocked for being unsigned) or as a
zip: the workflow `.github/workflows/installers.yml` compresses them (`asistente-monitoreo-macos.zip`, with
`Install the MonitorEO AI assistant.command` with the execute permission, and `asistente-monitoreo-windows.zip`, with
`Install the MonitorEO AI assistant.bat`) and attaches them to each release; the wiki links
them at `releases/latest/download/`. To attach them to a release that already exists: *Actions > Assistant installers >
Run workflow*, with its tag. For macOS and Windows to open the zips without warnings they would have to be signed (on
macOS, with an Apple Developer ID certificate and its notarization). To test the macOS one without touching your
folder: `HOME=/tmp/test bash installer/macos/instalar.sh` (the app it opens at the end uses your real `HOME`, because
macOS does not pass it the one of the command: close it).

The Windows one checks that `micromamba.exe` starts: it needs the Visual C++ runtime (`MSVCP140.dll`,
`VCRUNTIME140.dll`...), which a newly installed Windows does not have (the error `0xC0000135`). If it is missing, it
copies next to `micromamba.exe` the DLLs of the package `vc14_runtime` of conda-forge (a `.conda`: a zip with a
`.tar.zst`, which the `tar` of Windows 11 opens), only if Microsoft signs them (`Get-AuthenticodeSignature`), without
installing anything in the system. It installs with `CONDA_PKGS_DIRS=%SystemDrive%\MonitorEO-pkgs`, which it deletes
at the end: micromamba keeps the packages under the address of their channel
(`pkgs\https\conda.anaconda.org\conda-forge\win-64\...`) and, in the folder of the user, some paths pass the 260
characters of `MAX_PATH` (the long paths of Windows need an administrator); there the longest has 234 with any user
name. For the same reason the environment has `matplotlib-base` and not `matplotlib`, which on Windows brings PySide6
and Qt (`qt6-main`, with paths of 261 characters for a user name of 6 letters), which it does not use. The Desktop
shortcut opens the assistant with `pythonw.exe`, without a console: `update._pip` gives pip a stderr (its stdout),
because otherwise `subprocess` would give it a closed pipe, where writing makes it end with the status 120 even when
it has installed the package. It was tested in a newly installed Windows 11 in a virtual machine (UTM on a Mac), with
an administrator user.

The icon of the app, of the Windows shortcut and of the Ubuntu launcher is the logo of the QGIS plugin
(`qgis/monitoreo_qgis/icon.png`, of 64 px) drawn again at a larger size, with its geometry and its colours and
transparent corners: `installer/icons/make_icons.py` (with Pillow; the `.icns`, only on a Mac, with `iconutil`)
writes `monitoreo-assistant.icns`, `.ico` and `.png` in `installer/icons`, from where the installers download them.

The Ubuntu one (`linux/instalar.sh`, for 22.04, 24.04 and 26.04 LTS, on x86_64 and aarch64) is downloaded with
`wget`, which Ubuntu always has (curl not), and is not zipped: the file manager of Ubuntu does not run scripts. It
adds `pyqt6-webengine` and `qtpy` to the `environment.yml`, because pywebview needs Qt WebEngine on Linux (the environment has
no Qt: it has `matplotlib-base`, matplotlib without it), and writes the launcher `entorno/bin/monitoreo-assistant`,
which `~/.local/share/applications/monitoreo-assistant.desktop` and its copy on the Desktop open (trusted with
`gio set ... metadata::trusted true`, so that Ubuntu opens it). The launcher chooses PyQt6 (`QT_API`), X11 (XWayland
on Wayland) and `RESOURCE_NAME=monitoreo-assistant`, which gives the window the `WM_CLASS` of the `.desktop` (else it
is `cli.py` and the dock does not match it to its icon), and removes the sandbox of Chromium
(`QTWEBENGINE_DISABLE_SANDBOX=1`): its seccomp filter kills the process of the page (SIGSYS) with recent kernels and
glibc, and Ubuntu 24.04 only gives user namespaces to the programs with an AppArmor profile; the window only shows the
local page of the assistant. The job `linux` of `installers.yml` tests it on Ubuntu 22.04 and 24.04 (also on each
push that changes `installer/`, `environment.yml` or the workflow): it installs it, opens the assistant in a virtual
screen (Xvfb) and checks that the screenshot is not blank. Locally, with Docker and an `ubuntu:24.04` image with
`wget`, `xvfb`, `x11-utils` and `imagemagick`, as a user that is not root.

The version of Ollama that the assistant installs is `OLLAMA` in `engine.py`, with the size and the SHA-256 of the
file of each system in `ASSETS` (the `digest` of each file in
`https://api.github.com/repos/ollama/ollama/releases/tags/<version>`). Whoever already has another version installed
keeps using it (`Engine.installed`); the new one is downloaded when there is none.

## QGIS plugin

**Build the zip** by hand: `python qgis/build_plugin.py` (it downloads the dependencies, so it needs internet; the
result is in `dist/`). The zip contains `monitoreo` and the Earth Engine library with its dependencies (pure Python,
valid on Windows, macOS and Linux). With `bandit` and `detect-secrets` installed, it analyzes it like plugins.qgis.org
and fails if the plugin or `monitoreo` have any finding.

**Test it without a window** with the Python of QGIS (it computes in Earth Engine):

```bash
PYTHONNOUSERSITE=1 PYTHONPATH=src EE_PROJECT=my-project /Applications/QGIS-final-4_0_3.app/Contents/MacOS/python qgis/test_plugin.py
```

Without Earth Engine, `qgis/test_rgb_offline.py` checks the widgets and layers of the true colour (**Layer** in the
group Map and in the window of a series, **Both**, the Temporal Controller, the tiles when the GeoTIFF cannot be
downloaded) with the map services faked, offscreen, in a few seconds (`earthengine-api` from the `ext/` that
`build_plugin.py` makes, or from `PYTHONPATH`):

```bash
PYTHONNOUSERSITE=1 PYTHONPATH=src /Applications/QGIS-final-4_0_3.app/Contents/MacOS/python qgis/test_rgb_offline.py
```

On Linux, QGIS 4 of conda-forge runs them too, with the `python` of its environment (activated) and
`PYTHONPATH=src:$CONDA_PREFIX/share/qgis/python`. QGIS finds its own prefix (its providers, such as WMS); for another one,
set `QGIS_PREFIX_PATH` (`qgis/qgis_prefix.py`). They end with `os._exit(0)` after `OK`, because QGIS may crash there while Python takes its windows apart.

`qgis/test_landcover_offline.py`, the same way, checks the group **Land cover mask** (before **Variable**, the years of
each map, the land covers left out or kept and the condition of `where` that every computation sends). The table of the land
cover masks is the section `landcover` of `catalog.json` (`src/monitoreo/landcover.py`, `landcoverKeep` and the others
in `gee/core.js`, copied to `gee/catalog.js` by `build.py`); `tests/test_landcover.py` checks it, without Earth Engine,
and three cases of `tests/test_gee.py`, with it.

`qgis/test_period_offline.py`, the same way, checks the button **Whole record** with every variable of the catalog and the
search of the list **Variable**.

`qgis/test_effis_offline.py`, the same way, checks the burnt areas of EFFIS (the search, with its warnings, and **or its ID**, with an
ID that does not exist) with a simulated EFFIS.

`qgis/test_perimeter_offline.py`, the same way, checks the perimeter of the burned area in the group of the burn
severity (**Perimeter**, **Burned from** and **smallest**, the RBR without a value refused, the layer of polygons,
**Save perimeter…** and the layer chosen as the region). The computation is `fire.perimeter` (`burnPerimeter` in
`gee/core.js`): `tests/test_burn_perimeter.py` checks it without Earth Engine, and the cases `burn_perimeter` of
`tests/test_gee.py`, with it, in Python and in the app.

**Publish a version** right after merging each pull request that changes what users get (anything in `src/`,
`qgis/`, `r/` or `gee/`, or the catalog; team decision of 2026-11-09): the QGIS plugin reaches its users only through
a version. Changes of the docs, tests or workflows wait for the next one, and a stack of pull requests merged together
gets a single version, after the last:

**One version at a time** (team decision of 2026-11-27): two versions started at once would take the same numbers,
branch and tag. Before starting one, check that no other is in progress (`gh pr list --state open --search
"head:release-"`, `git ls-remote --heads origin 'release-*'`). The plugin version goes one patch step above the last
tag on GitHub (`git ls-remote --tags --sort=-v:refname origin 'v*' | grep -v '\^{}' | head -1`), and the package one
step above its
version in `main`. If one is in progress, wait for its merge; a pull request merged before that
version merges `main` in goes into it. Push the branch of the version and open its pull request as soon as its commit
is made: that is how the others see it. The checker fails if the tag exists already, is not after the last one, or
another branch `release-*` started before it is on GitHub.

1. A branch `release-<plugin version>` from an up-to-date `origin/main`, with a single commit that raises both
   versions by one patch step: the plugin's, `version=` in `qgis/monitoreo_qgis/metadata.txt`, and the package's, in
   `pyproject.toml`, `src/monitoreo/__init__.py` and `r/monitoreo/DESCRIPTION` (the three the same; see
   [Python and R packages](#python-and-r-packages)), and sets the date of today in `__released__` of
   `src/monitoreo/__init__.py`, the one the tools show next to their version (the tests fail if it is not that of the
   heading of the version), and takes them to the copy of the Earth Engine app with `python gee/build.py --about-only`
   (without Earth Engine: `gee/catalog.js` and `gee/monitoreo_app.js`). The same commit gives the version its lines in the changelog of
   `README.md`: `### Unreleased` becomes the heading of the version,
   `### [v<plugin version>](https://github.com/monitoreo-obsnev/monitoreo/releases/tag/v<plugin version>) · <date> · package <package version>`,
   after checking its lines against what was merged since the last tag (`git log --oneline <tag>..origin/main`).
   Subject of the commit:
   `monitoreo <package version> and QGIS plugin <plugin version>: <what users get>`.
2. Check what the workflows will check: the offline tests (`tests/test_changelog.py` fails if the changelog does not
   have the new version), `python .github/changelog.py notes v<version>` (the notes the release will have on GitHub),
   `python qgis/build_plugin.py` (with `bandit` and
   `detect-secrets` installed it runs the same security scan as plugins.qgis.org) and that `metadata.txt` has no `%`.
3. Open the pull request of the release against `main`, like any other change, and merge it when it is ready and
   the workflow **Tests** is green. If `main` moved in the meantime, merge it in first and check the lines of the
   changelog again. Nothing is pushed directly to `main`.
4. After the merge, put an annotated tag with the plugin version on the merge commit and push it:
   `git tag -a v0.3.16 -m "MonitorEO 0.3.16"` and `git push origin v0.3.16`. The workflow creates the release.
   Claude always tags it this way. It is also valid to publish it on GitHub (*Releases > Draft a new release*, new tag
   on that commit, *Publish release*), but GitHub then makes a lightweight tag, without author or message.
5. A few minutes later, the workflow `.github/workflows/qgis-plugin.yml` (*Actions* tab) builds the zip on GitHub
   (its `metadata.txt` carries the changelog of the last versions, which the plugin manager of QGIS shows), writes the
   notes of the release from its lines of the changelog, attaches the zip and, if the repository has the secret
   `QGIS_PLUGINS_TOKEN`, uploads it to
   [plugins.qgis.org](https://plugins.qgis.org/plugins/monitoreo_qgis/), where it goes through the security analysis
   and the approval before being published. It fails if the tag does not match `version=` (`0.2` and `v0.2.0` are valid
   for `0.2.0`). The workflow `installers.yml` attaches the installers of the assistant, and Zenodo archives the release
   as a new version, with its DOI, with the metadata of `.zenodo.json`.

To attach the zip to a release that already exists: *Actions > QGIS plugin > Run workflow*, with its tag.

**Its downloads**, day by day and compared with the plugins of its age: [QGIS plugin usage statistics](QGIS-plugin-downloads).
The action *Plugin stats* (`.github/plugin_stats.py`) collects them every day and keeps them in the branch
`plugin-stats`.

## Python and R packages

The version is in `pyproject.toml`, `src/monitoreo/__init__.py` and `r/monitoreo/DESCRIPTION`. They are installed from
GitHub (branch `main` or a tag), so a change reaches whoever installs from `main` as soon as its pull request is
merged; the MCP server updates itself to the latest version of GitHub every time it starts
([MCP server](MCP-server#always-the-latest-version)).

## Shared account

With `init(shared=True)`, or without a project in a tool of MonitorEO (the project field empty in QGIS and in the
assistant, `mo_init("")` in R, the command line without `--project` nor `EE_PROJECT`, the MCP server), the tools
compute with the service account `monitoreo-public` of the project
`ee-ugr-default-project`. Its token, valid for one hour and only for Earth Engine, is given by the broker in `broker/`
(`main.py`, only with the Python standard library), deployed in Cloud Run at
https://monitoreo-broker-872770286973.europe-west1.run.app (`GET /token`; its address is in `services.BROKER`, and
`MONITOREO_BROKER` changes it). The package asks for another token when it expires and does not allow exporting to
Google Drive with this account.

The shared account is only for the tools of MonitorEO ([terms of use](Concepts#terms-of-use-of-the-shared-account)).
Each one names itself with `services.set_app(...)` (`qgis`, `cli`, `mcp`, `assistant`, `r`; `python` is the package
alone, with `init(shared=True)`; the field app sends `campo`), and only then does `init()` without a project use the
shared account: the package alone asks for a project (`services.NO_PROJECT`), so that an application built with it does
not use it unawares. `services._broker` sends the name and the version of the package in each request
(`?app=...&version=...`). In the broker:

- `REQUIRE_APP=1` (0 by default, until few versions from before v0.3.103, package 0.3.113 and MonitorEO Campo 0.5.4,
  are left) gives no tokens nor answers to requests without a tool (400, `code: app`);
- `BLOCKED` (addresses, user IDs or tools separated by commas) gives nothing to those it names (403, `code: blocked`);
- `/chat` only answers the assistants of MonitorEO (`ASSISTANTS`), from the tool `assistant`, from `campo` or from a
  version that does not say its tool. Those of the package begin their instructions with `ASSISTANT` ("You are the
  assistant of MonitorEO"), and those of the field app with `CAMPO` ("Eres el asistente de MonitorEO Campo"). The model
  only gets the tools of that assistant (`ASSISTANT_TOOLS` or `CAMPO_TOOLS`); the others are dropped and their names go
  to the log (`dropped_tools=`), and without any the answer is 403, `code: scope`. The only request without tools is the
  test of the model in the settings of the field app (`CAMPO_TEST`). A new tool of an assistant also goes in its list
  (`tests/test_offline.py` checks both), and the broker is deployed with the version that brings it;
- `CHAT_DAY` (4000 by default, 1000 before 2026-12-10; at most 78 a day in November 2026) limits the requests of `/chat` of everyone together a
  day (429, `code: all`), whatever their IDs. Each instance of Cloud Run counts its own from the start of the day (UTC)
  or of the instance, and there are at most 2, so it is a limit of the cost, not an exact count;
- `/usage` gives `project_other_hours`: what the project computed without the ID of a user (the Earth Engine app, the
  team, or someone with a token outside the tools), to watch it.

They are changed when deploying: `REQUIRE_APP=1 BLOCKED=203.0.113.7 broker/deploy.sh ee-ugr-default-project`. Unlike
the others, `deploy.sh` keeps them from the broker deployed when they are not given, so that a deploy of someone else
does not end a block; `REQUIRE_APP=0` and `BLOCKED=` (empty) undo them. Whoever copies on purpose the name of a tool and the instructions of the assistant can still
use them: with open code and without user accounts, these measures prevent the use by default or by oversight, not the
deliberate one, which `BLOCKED` cuts off once it is seen.

There is no key that can leak: the service runs as `monitoreo-broker`, which can only create tokens of
`monitoreo-public`, and this one has the role `monitoreoCompute`, which only computes (values, pixels, maps, thumbnails
and tables of the public Earth Engine catalog): it does not read the assets of the project nor its tasks, nor export.
That is why the role `earthengine.viewer` is not used, as it would let anyone with a token read the assets of the
project. The container is built by `monitoreo-build` (role `run.builder`). Each address can ask for `LIMIT` tokens per hour (240 by default, 60 before 2026-12-10: the participants of a workshop all come from the same address);
the Earth Engine quota is that of the project, shared with the app.

Each user of the shared account has their **research EECUs**: `USER_LIMIT` EECU-h per month (100 by default, 25 before 2026-12-10), so that
nobody spends the quota of the project, which belongs to everyone. The user is the anonymous identifier of each
installation (`services.user_id()`: `mo-` and 16 random hexadecimal digits, in `~/.config/monitoreo/user_id`), which
the package sends when asking for the token (`/token?user=`) and sets as the Earth Engine *workload tag* of everything
it computes. The broker (`monitoreo-broker`, with the Monitoring Viewer role of the project) reads the metric
«Completed EECU-seconds» of Cloud Monitoring grouped by *workload tag* since the 1st of the month (one query for
everybody, every 5 minutes) and gives no tokens to whoever has spent theirs until the next month (403 with
`code: spent`; the token they already have lasts one hour more at most). `GET /usage?user=` tells what the user and
the project have spent. Without an identifier (versions before 0.3.21) there is no token, except with
`REQUIRE_USER=0`; if Cloud Monitoring does not answer, tokens are given. They are changed when deploying:
`USER_LIMIT=20 broker/deploy.sh ee-ugr-default-project`. The limit relies on good faith: whoever deletes the
identifier file starts with a new one (the switch below is still there).

Earth Engine counts the monthly quota of a project in the quota counters of Cloud Monitoring, not in the completed
computations: `serviceruntime.googleapis.com/quota/allocation/usage` and `serviceruntime.googleapis.com/quota/limit`,
resource `consumer_quota`, `quota_metric` `earthengine.googleapis.com/monthly_eecu_usage_time`. That counter also has
the computations running or failed and goes down when Earth Engine settles them; it reached the limit (3,600,000
EECU-seconds, 1,000 EECU-h) of `ee-ugr-default-project` on 2026-11-17 at 19:48 UTC, which put it in restricted mode,
while the completed computations were some 45 % of it. `quota_seconds` (in the broker) reads the
newest point of each one in the last 50 hours of this month (the limit is written about once a day and the usage
every 15 minutes while it changes; never the counter of the month before), and gives `None` without them or when the limit is the int64 maximum (no monthly
limit). Reading them needs only `monitoring.timeSeries.list` (role Monitoring Viewer), as before. In the broker,
`/usage` takes `project_limit_hours` from `quota/limit` (`EECU_LIMIT`, 100,000 by default, that of the Partner tier of the project, only when it cannot be read),
scales `project_reserve_hours` to it and gives `project_left_hours` from the completed computations (as before);
it adds `quota_reached` (counted ≥ 99.5 % of the limit), `project_quota_used_hours`, `project_quota_limit_hours`,
`project_quota_percent` and `project_quota_time` (UTC), and `restricted` is also `true` when `quota_reached`. The
research EECUs of each user are still their completed computations (the counter is not by user), and tokens are
refused only by the completed computations, not by the counter, which may go down the next day.

With their own account, `services.own_projects(known=())` lists the Google Cloud projects of the account of
`earthengine authenticate` registered in Earth Engine (`{account, projects: [{project, name, registration}],
register}`), for the list of the assistant (`/api/projects`), **Projects…** of QGIS, `monitoreo projects`, the MCP tool
`own_projects` and `mo_projects()` of R. The OAuth client of Earth Engine has no Resource Manager API, so it cannot list
all the projects of the user: the candidates are `known`, `EE_PROJECT`, the project of `earthengine set_project`
(in the credentials), those of the Google Cloud CLI (`_gcloud_projects`, from its files, without running it),
`ee-<user>` (from the e-mail of the account) and those of BigQuery; when one already found answers the Resource
Manager API, all those of the account. Each candidate (at most `PROJECTS_MAX`, 60) is asked to Earth Engine
(`projects/{project}/config`, its `registrationState`: nothing is computed), and only those registered are given. Tests:
`tests/test_offline.py`, `tests/test_assistant.py`, `tests/test_restricted_mode.py`.

- **Deploy or update**: `broker/deploy.sh ee-ugr-default-project` with `gcloud` logged in with an account that owns the
  project (everest@go.ugr.es). It can be repeated: it creates what is missing and deploys a new revision. Only from
  `main` as GitHub has it, after the merge of its pull request (`git switch main && git pull`), with nothing
  uncommitted in `broker/`: the broker is one for everyone, and a branch behind `main` would take away what the
  others added. `deploy.sh` refuses otherwise; `ALLOW_ANY=1` skips that check, only for a test project.
- **Stop it at once** (the tokens already given stop being valid):
  `gcloud iam service-accounts disable monitoreo-public@ee-ugr-default-project.iam.gserviceaccount.com --project ee-ugr-default-project`,
  and `enable` to open it again.
- **Usage**: the Cloud Run logs (`monitoreo-broker`, region europe-west1) and the Earth Engine quota of the project in
  the Google Cloud console.

## Earth Engine app and results viewer

- The app is generated with `gee/build.py` and published from the Code Editor: see
  [Earth Engine app](Earth-Engine-app#for-administrators).
- The viewer is a static folder written by `monitoreo publish`: see
  [Results viewer](Results-viewer#maintenance).

## Field app

MonitorEO Campo (`campo/`) is a web page (`campo/app/src/main/assets/www`: `app.js`, `ai.js`, `index.html`) inside a
minimal native app: `MainActivity.java` and `Net.java` on Android, and `ios/Campo/*.swift` on iPhone. It computes with
`gee/core.js` and `gee/catalog.js` **unchanged**, copied into `www/lib/`. `campo/INTEGRACION.md` describes the
architecture, the bridge to the native code and the assistant.

**Always with the core of this repository.** The copy in `www/lib/` has to be that of `gee/`:

- `gee/build.py` copies it every time it writes the Earth Engine app;
- `python campo/sync.py core` copies it by hand, after changing `gee/core.js`;
- the Android build also copies it before building (task `monitoreoCore` of `campo/app/build.gradle`);
- `tests/test_campo.py` fails if the copy is not that of `gee/`, or if `core.js` no longer has a function that the app
  uses (`mo.<name>` in `app.js` and `ai.js`). Renaming or removing one of those functions requires changing the app in
  the same PR.

**Developed here.** Since 2026-12-03 the app is developed in this repository, in `campo/`, like the other tools: a
branch from `origin/main`, its tests, its entry `**Field app**` in the changelog and a PR. So a change of the core that
users see in a result (a new warning, a field of the answer) reaches the screens of the app (`app.js`) and its
assistant (`ai.js`) in the same PR. A change of the app raises its version (`versionName` and `versionCode` of
`campo/app/build.gradle`): its notice of a new version compares it with the APK of the last release.

Until then it was developed in its own repository, `kampax/monitoreo-campo` (private), of which `campo/` was a git
subtree; nothing goes back to it now. Its last changes not yet here come in once, before it is archived, on a branch of
the change and with no changes pending (by someone with access to it):

```bash
git switch -c campo-last-changes origin/main
python campo/sync.py pull            # brings its last commits into campo/ and copies the core of gee/
```

`python campo/preparar.py` copies the core of `gee/` into the app too, and `--check` says whether it has it.

**Build.**

- Android: JDK 17 and the Android SDK (compileSdk 35). `cd campo && ./gradlew assembleRelease` leaves the APK in
  `campo/app/build/outputs/apk/release/`.
- iPhone: only on a Mac, with XcodeGen (`campo/ios/project.yml`).

In the iPhone simulator (Xcode and `brew install xcodegen`), with a simulator open (`open -a Simulator`), and with the
version of `campo/app/build.gradle`, as the workflow does:

```bash
cd campo
(cd ios && xcodegen generate)
V=$(sed -n "s/.*versionName '\(.*\)'.*/\1/p" app/build.gradle); C=$(sed -n 's/.*versionCode \([0-9]*\).*/\1/p' app/build.gradle)
xcodebuild -project ios/Campo.xcodeproj -scheme Campo -configuration Debug -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' -derivedDataPath build MARKETING_VERSION=$V CURRENT_PROJECT_VERSION=$C build
xcrun simctl install booted build/Build/Products/Debug-iphonesimulator/Campo.app
xcrun simctl launch booted es.ugr.monitoreo.campo
```

The app uses the UIKit scene life cycle (`SceneDelegate` in `campo/ios/Campo/AppDelegate.swift` and
`UIApplicationSceneManifest` in `campo/ios/Info.plist`): built with the iOS 27 SDK, an app without scenes closes at
launch. On iOS, `style.css` gives the fields 16 px (with less, iOS zooms the page in when typing and does not zoom back)
and takes the native look off the date fields (iOS draws them wider than half the screen, and they overlap).

The workflow `.github/workflows/campo.yml` (**Field app**) builds both:

- on every push to `main` that changes `campo/`, `gee/core.js` or `gee/catalog.js`, as artifacts (the `.ipa`, only if
  `campo/ios/` or the workflow changed: the rest of the app is copied into it unchanged);
- with every tag `v*`, attached to the release (`MonitorEO-Campo-<version>.apk` and `.ipa`).

The `.ipa` needs a Mac of GitHub (a macOS runner), and at times of high demand there is none: GitHub cancels the job
`ios` after about 15 minutes in the queue, without running any step, and the run appears as failed although the code is
fine. The workflow `.github/workflows/campo-retry-ios.yml` (**Field app, retry**), which starts with each tag, watches
it for almost 6 hours and runs again the build of the last tag, up to 24 attempts in all. If they run out, or for
another run, open the run in *Actions* and press *Re-run failed jobs*. A build that did start and failed is an error to
fix, and is not run again.

The APK is signed with the key of the secrets `CAMPO_KEYSTORE` (the keystore in base64), `CAMPO_KEYSTORE_PASSWORD`,
`CAMPO_KEY_ALIAS` and `CAMPO_KEY_PASSWORD`. Without them it is signed with a debug key, for testing only: Android does
not install an APK over one signed with another key. The `.ipa` has no signature.

**Version.** `versionName` and `versionCode` of `campo/app/build.gradle`; the `.ipa` has the same.

## License

Copyright (C) 2026 OBSNEV, Universidad de Granada.

[GNU General Public License v3.0 or later](https://www.gnu.org/licenses/gpl-3.0.html) (GPL-3.0-or-later; full text in
[`LICENSE`](https://github.com/monitoreo-obsnev/monitoreo/blob/main/LICENSE)): it can be used, copied, modified and
redistributed, also for commercial purposes, keeping the authorship notices (MonitorEO, OBSNEV, Universidad de
Granada) and distributing the modified versions with the same license and their source code. It is the license of the
QGIS plugins (QGIS is GPL v2 or later) and it admits the Apache 2.0 licensed libraries that the plugin carries
(earthengine-api and Google's). The data and maps of the results viewer have their own license
([CC BY 4.0](Results-viewer) by default).
