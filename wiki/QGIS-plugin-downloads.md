*[Versión en español](Descargas-del-plugin-de-QGIS)*

# QGIS plugin usage statistics

How many times the [QGIS plugin](QGIS-plugin) of MonitorEO has been downloaded from
[plugins.qgis.org](https://plugins.qgis.org/plugins/monitoreo_qgis/), day by day, and how it compares with the plugins
published about as long ago.

The figures of this page update by themselves every day: they are those of the latest run of the action
[Plugin stats](https://github.com/monitoreo-obsnev/monitoreo/actions/workflows/plugin-stats.yml) of the repository,
which runs every day at 04:37 UTC. The numbers of the day (the total downloads, those of each version, the new ones per
day and the percentile in its cohort) are in the table of the
[README of the branch `plugin-stats`](https://github.com/monitoreo-obsnev/monitoreo/blob/plugin-stats/README.md), and
their history in [`summary.csv`](https://github.com/monitoreo-obsnev/monitoreo/blob/plugin-stats/summary.csv) (one row
per day) and [`versions.csv`](https://github.com/monitoreo-obsnev/monitoreo/blob/plugin-stats/versions.csv) (the
downloads of each version, each day).

## MonitorEO among the plugins of its age

![MonitorEO among the plugins of plugins.qgis.org](https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/plugin-stats/report/cohort.png)

The bands are the downloads of the plugins of each age, today: 10 to 90 %, 25 to 75 % and the median. The red dot is
MonitorEO, one per day. The vertical axis is logarithmic.

## Downloads of each version

![Downloads of each version of MonitorEO](https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/plugin-stats/report/versions.png)

The downloads of each published version, with the date it was uploaded, and their median (the dashed line).

## Day by day

![New downloads and percentile, day by day](https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/plugin-stats/report/daily.png)

Above, the new downloads of each day and their mean over the last 7 days (they appear from the second day of data).
Below, the percentile of MonitorEO in its cohort: among all the plugins and among those of the same theme.

## How to read them

- **A download is not a user.** plugins.qgis.org counts each install and each update. With a release every few days,
  the same users download it again, so the total grows with the pace of releases. The downloads of one version (their
  median) are a rough upper bound of the users who were active while it was the latest one, and still include the
  downloads of the team and of robots.
- **The cohort** is the plugins (not deprecated) published within ±25 % of the age of MonitorEO (at least ±7 days).
  Its percentile says which share of them has fewer downloads. The other plugins do not necessarily publish as often,
  so the comparison favours a plugin with many releases.
- **The bands** of the first figure are a cross-section: the plugins of each age today, not the path of one plugin.
  Older cohorts lived other times (for example, before QGIS 4), so they are a reference, not a forecast.
- **The same theme** is the plugins whose name or tags speak of Earth Engine, remote sensing, NDVI, Sentinel, Landsat,
  MODIS or time series: a small group, whose percentile moves a lot.

## Where they come from

`.github/plugin_stats.py` reads every day the catalogs `plugins.xml` of plugins.qgis.org (those of QGIS 3.40, 3.44 and
4.0) and the page of the plugin, and keeps in the branch `plugin-stats` the catalog of the day, the downloads of each
version, the summary and these figures. That branch only keeps these files and is never merged into `main`. Nothing
computes in Earth Engine.

To run it by hand: *Actions > Plugin stats > Run workflow*. If the figures stop changing, look there at the latest run.
The figures may take a few minutes to show as new, because of the caches of GitHub and of the browser.
