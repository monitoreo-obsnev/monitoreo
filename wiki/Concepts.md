*[Versión en español](Conceptos)*

# Concepts

What all the tools share: which variables there are, how the region and the period are given, how time and space are
summarized and which filters are applied. Python, R, the MCP server and the QGIS plugin use the same option names, so
this page is valid for all four.

## Variables

Those of the MonitorEO catalog, computed with Google Earth Engine. The QGIS plugin and the Earth Engine app group them
by **themes**: first the theme, then its variables and its own analyses (the burn severity, in **Fire**).

| Theme | Variables |
|---|---|
| Vegetation | [NDVI](#ndvi-normalized-difference-vegetation-index), [EVI](#evi-enhanced-vegetation-index), [LAI](#lai-leaf-area-index), [CLre](#clre-and-clreb7-red-edge-chlorophyll-index), [CLreB7](#clre-and-clreb7-red-edge-chlorophyll-index), [WAVI](#wavi-water-adjusted-vegetation-index), [MSAVI2](#msavi2-modified-soil-adjusted-vegetation-index), [GPP](#gpp-and-npp-gross-and-net-primary-production), [NPP](#gpp-and-npp-gross-and-net-primary-production), [TCB](#tcb-tcg-and-tcw-tasseled-cap-of-landsat), [TCG](#tcb-tcg-and-tcw-tasseled-cap-of-landsat), [TCW](#tcb-tcg-and-tcw-tasseled-cap-of-landsat), [CANOPY_HEIGHT](#canopy_height-and-tree_cover-canopy-height-and-tree-cover), [TREE_COVER](#canopy_height-and-tree_cover-canopy-height-and-tree-cover) |
| Water | [NDWI](#ndwi-normalized-difference-water-index), [LSWI](#lswi-land-surface-water-index), [MSI](#msi-moisture-stress-index), [Chl-a](#chl-a-chlorophyll-a-in-water), [NDCI](#ndci-normalized-difference-chlorophyll-index) |
| Snow | [NDSI](#ndsi-normalized-difference-snow-index), [SCF](#scf-snow-cover-frequency), [SCD](#scd-snow-cover-days), [SMOD](#smod-snow-melt-out-day) |
| Fire | [NBR](#nbr-and-rbr-fires), [RBR](#nbr-and-rbr-fires), [RdNBR](#rdnbr-relative-dnbr-fires), [BURNDATE](#burndate-burn-date), and the burn severity |
| Energy and temperature | [LST](#lst-land-surface-temperature), [LST_NIGHT](#lst-land-surface-temperature), [ALBEDO](#albedo), [ET](#et-and-le-evapotranspiration-and-latent-heat), [LE](#et-and-le-evapotranspiration-and-latent-heat) |
| Atmosphere | [ARSL](#arsl-aerosol-optical-depth), [CF](#cf-cloud-frequency) |
| Climate | [PRECIP](#climate-precipitation-temperature-and-water-balance), [TMEAN](#climate-precipitation-temperature-and-water-balance), [TMIN](#climate-precipitation-temperature-and-water-balance), [TMAX](#climate-precipitation-temperature-and-water-balance), [PET](#climate-precipitation-temperature-and-water-balance), [AET](#climate-precipitation-temperature-and-water-balance), [CWD](#climate-precipitation-temperature-and-water-balance), [SOILM](#climate-precipitation-temperature-and-water-balance), [VPD](#climate-precipitation-temperature-and-water-balance), [PDSI](#pdsi-and-spei-drought-indices), [SPEI1](#pdsi-and-spei-drought-indices), [SPEI3](#pdsi-and-spei-drought-indices), [SPEI6](#pdsi-and-spei-drought-indices), [SPEI12](#pdsi-and-spei-drought-indices), [BIO01](#bio01-to-bio19-bioclimatic-variables-of-worldclim) to [BIO19](#bio01-to-bio19-bioclimatic-variables-of-worldclim) |
| Terrain | [ELEVATION](#elevation-and-slope-elevation-and-slope), [SLOPE](#elevation-and-slope-elevation-and-slope), [ASPECT](#aspect-aspect), [TWI](#twi-topographic-wetness-index) |
| Ecosystems | [ECOREGION](#ecoregion-and-biome-ecoregions-and-biomes), [BIOME](#ecoregion-and-biome-ecoregions-and-biomes) (categorical layers, of classes) |

In Python, the command line, R and the MCP server, `list_variables` gives the theme of each variable and filters by it
(`theme='climate'`, `--theme climate`, `mo_variables(theme = "climate")`).

The menus have two more themes, without variables of the catalog: **Earth Engine data (by its ID)**, any image or
collection of images of Earth Engine ([Earth Engine data by its ID](#earth-engine-data-by-its-id)), and **GEE Community
Catalog**, the datasets of that catalog by its own themes ([GEE Community Catalog](#gee-community-catalog)).

| Variable | What it measures | Sensors (pixel) | Unit |
|---|---|---|---|
| [`NDVI`](#ndvi-normalized-difference-vegetation-index) | Normalized difference vegetation index | Sentinel-2 (10 m), Landsat (30 m), MODIS Terra MOD13Q1 and Aqua MYD13Q1 (250 m) | – |
| [`EVI`](#evi-enhanced-vegetation-index) | Enhanced vegetation index | Sentinel-2, Landsat, MODIS MOD13Q1 and MYD13Q1 | – |
| [`LAI`](#lai-leaf-area-index) | Leaf area index | MODIS MCD15A3H (500 m) | – |
| [`CLre`](#clre-and-clreb7-red-edge-chlorophyll-index) | Red-edge chlorophyll index (B8 / B5 − 1) | Sentinel-2 (20 m) | – |
| [`CLreB7`](#clre-and-clreb7-red-edge-chlorophyll-index) | Red-edge chlorophyll index with B7 (B7 / B5 − 1) | Sentinel-2 (20 m) | – |
| [`WAVI`](#wavi-water-adjusted-vegetation-index) | Water adjusted vegetation index | Sentinel-2 (10 m) | – |
| [`MSAVI2`](#msavi2-modified-soil-adjusted-vegetation-index) | Modified soil adjusted vegetation index | Sentinel-2 (10 m), Landsat | – |
| [`TCB`](#tcb-tcg-and-tcw-tasseled-cap-of-landsat), [`TCG`](#tcb-tcg-and-tcw-tasseled-cap-of-landsat), [`TCW`](#tcb-tcg-and-tcw-tasseled-cap-of-landsat) | Tasseled Cap brightness, greenness and wetness | Landsat | – |
| [`GPP`](#gpp-and-npp-gross-and-net-primary-production), [`NPP`](#gpp-and-npp-gross-and-net-primary-production) | Gross and net primary production, yearly | MODIS Terra MOD17A3HGF and Aqua MYD17A3HGF (500 m) | kg C/m²/year |
| [`Chl-a`](#chl-a-chlorophyll-a-in-water) | Chlorophyll concentration (water) | Sentinel-2 (20 m), MODIS Aqua and Terra L3SMI (4.6 km) | mg m⁻³ |
| [`NDCI`](#ndci-normalized-difference-chlorophyll-index) | Normalized difference chlorophyll index (water) | Sentinel-2 (20 m) | – |
| [`NDWI`](#ndwi-normalized-difference-water-index) | Normalized difference water index | Sentinel-2, Landsat, MODIS MOD09A1 and MYD09A1 (500 m, 8 days), MOD09GA and MYD09GA (500 m, daily) | – |
| [`LSWI`](#lswi-land-surface-water-index) | Land surface water index | Sentinel-2 (20 m), Landsat, MODIS MOD09A1 and MYD09A1 (500 m, 8 days), MOD09GA and MYD09GA (500 m, daily) | – |
| [`MSI`](#msi-moisture-stress-index) | Moisture stress index (SWIR1 / NIR) | Sentinel-2 (20 m), Landsat | – |
| [`NDSI`](#ndsi-normalized-difference-snow-index) | Normalized difference snow index | Sentinel-2 (20 m), Landsat, MODIS MOD10A1 and MYD10A1 (500 m) | – |
| [`SCF`](#scf-snow-cover-frequency) | Snow cover frequency | Landsat, Sentinel-2 (20 m), MODIS MOD10A1 and MYD10A1 (500 m) | % |
| [`SCD`](#scd-snow-cover-days) | Snow cover days | Landsat, Sentinel-2, MODIS MOD10A1 and MYD10A1 | days |
| [`SMOD`](#smod-snow-melt-out-day) | Snow melt-out day | Sentinel-2 (20 m), Landsat, MODIS MOD10A1 and MYD10A1 (500 m) | day of year |
| [`ET`](#et-and-le-evapotranspiration-and-latent-heat) | Evapotranspiration | MODIS MOD16A2GF and MOD16A2 (500 m) | kg/m²/8 days |
| [`LE`](#et-and-le-evapotranspiration-and-latent-heat) | Latent heat | MODIS MOD16A2GF and MOD16A2 | J/m²/day |
| [`LST`](#lst-land-surface-temperature) | Land surface temperature | Landsat, MODIS MOD11A1 and MYD11A1 (1 km) | ºC |
| [`LST_NIGHT`](#lst-land-surface-temperature) | Land surface temperature of the night | MODIS MOD11A1 and MYD11A1 (1 km), ECOSTRESS (70 m) | ºC |
| [`ALBEDO`](#albedo) | Albedo | Sentinel-2 (20 m), Landsat, MODIS MCD43A3 (500 m) | – |
| [`ARSL`](#arsl-aerosol-optical-depth) | Aerosol optical depth | MODIS MCD19A2 (1 km) | – |
| [`NBR`](#nbr-and-rbr-fires) | Normalized burn ratio (fires) | Sentinel-2 (20 m), Landsat | – |
| [`RBR`](#nbr-and-rbr-fires) | Relativized Burn Ratio: burn severity, continuous (compares two periods) | Sentinel-2 (20 m), Landsat | – |
| [`RdNBR`](#rdnbr-relative-dnbr-fires) | Relative dNBR: burn severity, with its classes (compares two periods) | Sentinel-2 (20 m), Landsat (30 m), MODIS Terra MOD09GA and Aqua MYD09GA (500 m) | – |
| [`BURNDATE`](#burndate-burn-date) | Burn date: the day of the year when each pixel burned | MODIS MCD64A1 (500 m, since 2000), ESA FireCCI51 (250 m, 2001-2020) | day of year |
| [`ELEVATION`](#elevation-and-slope-elevation-and-slope) | Elevation | Copernicus DEM GLO-30 (30 m) | m |
| [`SLOPE`](#elevation-and-slope-elevation-and-slope) | Slope | Copernicus DEM GLO-30 | degrees |
| [`ASPECT`](#aspect-aspect) | Aspect: the direction each slope faces | Copernicus DEM GLO-30 | degrees from the north |
| [`TWI`](#twi-topographic-wetness-index) | Topographic wetness index | MERIT Hydro (90 m) | – |
| [`CANOPY_HEIGHT`](#canopy_height-and-tree_cover-canopy-height-and-tree-cover) | Canopy height (2020) | ETH Global Canopy Height (10 m) | m |
| [`TREE_COVER`](#canopy_height-and-tree_cover-canopy-height-and-tree-cover) | Tree cover (2000) | Hansen Global Forest Change v1.13 (30 m) | % |
| [`CF`](#cf-cloud-frequency) | Cloud frequency | MODIS Terra MOD09GA and Aqua MYD09GA (1 km), Sentinel-2, Landsat | % |
| [`PRECIP`](#climate-precipitation-temperature-and-water-balance) | Precipitation | ERA5-Land (11 km) and TerraClimate (4.6 km), monthly; CHIRPS (5.5 km), daily | mm/month, mm/day |
| [`TMEAN`](#climate-precipitation-temperature-and-water-balance), [`TMIN`](#climate-precipitation-temperature-and-water-balance), [`TMAX`](#climate-precipitation-temperature-and-water-balance) | Mean, minimum and maximum air temperature | ERA5-Land; `TMIN` and `TMAX`, also TerraClimate | °C |
| [`PET`](#climate-precipitation-temperature-and-water-balance), [`AET`](#climate-precipitation-temperature-and-water-balance), [`CWD`](#climate-precipitation-temperature-and-water-balance) | Reference and actual evapotranspiration, climatic water deficit | TerraClimate | mm/month |
| [`SOILM`](#climate-precipitation-temperature-and-water-balance) | Soil moisture | TerraClimate | mm |
| [`VPD`](#climate-precipitation-temperature-and-water-balance) | Vapour pressure deficit | TerraClimate | kPa |
| [`PDSI`](#pdsi-and-spei-drought-indices) | Palmer drought severity index | TerraClimate, monthly | – |
| [`SPEI1`](#pdsi-and-spei-drought-indices), [`SPEI3`](#pdsi-and-spei-drought-indices), [`SPEI6`](#pdsi-and-spei-drought-indices), [`SPEI12`](#pdsi-and-spei-drought-indices) | Standardised precipitation-evapotranspiration index of 1, 3, 6 and 12 months | SPEIbase v2.11 (0.5°, monthly, 1901-2024) | – |
| [`BIO01`](#bio01-to-bio19-bioclimatic-variables-of-worldclim) to [`BIO19`](#bio01-to-bio19-bioclimatic-variables-of-worldclim) | Bioclimatic variables (climate of 1960-1990) | WorldClim 1.4 (1 km) | °C, mm, % |
| [`ECOREGION`](#ecoregion-and-biome-ecoregions-and-biomes) | Ecoregion of each pixel (its code, `ECO_ID`) | RESOLVE Ecoregions 2017 (1 km) | class, no unit |
| [`BIOME`](#ecoregion-and-biome-ecoregions-and-biomes) | Biome of each pixel (its code, `BIOME_NUM`) | RESOLVE Ecoregions 2017 (1 km) | class, no unit |

The sensors are written `Sentinel-2`, `Landsat` (Landsat 5, 7 until May 2003, 8 and 9 together) and `Modis`; the elevation and the
slope and the aspect, `Copernicus`, and the topographic wetness index, `MERIT Hydro` (fixed layers, without dates); the climate,
`ERA5-Land`, `TerraClimate`, `CHIRPS`, `SPEIbase` and `WorldClim`; the ecoregions and biomes, `RESOLVE` (categorical layers, without
dates). Case and spaces do not matter (`merit hydro` is `MERIT Hydro`).
Available dates: Sentinel-2 from 28-3-2017, Landsat from 1984 and MODIS from 2000 (Aqua from July 2002); every tool
checks the period against them (see [The dates of the data](#the-dates-of-the-data)).

### Sensors

Each sensor has its pixel size (the spatial resolution), its frequency and its dates:

| Sensor | Pixel | One image every | From | For |
|---|---|---|---|---|
| Sentinel-2 | 10 m (20 m the red-edge and shortwave infrared bands, and so the LSWI, MSI, NDSI, NDCI, chlorophyll, CLre, CLreB7, NBR, albedo and burn severity) | about 5 days | 28-3-2017 (surface reflectance, Level-2A) | Small or detailed areas (plots, edges, lagoons) and recent periods |
| Landsat | 30 m | 16 days (8 when two satellites are in orbit at once) | 1984 | Long time series and trends of decades. Between May 2012 and March 2013 there are no images |
| MODIS | 250 m to 1 km (4.6 km chlorophyll) | 1 day, or composites of 4, 8 or 16 days depending on the variable | 2000 | Large regions, seasonality and the variables that only MODIS gives (evapotranspiration, LAI, aerosols) |

Clouds, water, snow or aerosols leave fewer useful images than these (see
[Per-pixel filters](#per-pixel-filters)); how many there are in each step is told by the results (`n_images`).

When a sensor has several collections for the same variable (the MODIS NDVI is in MOD13Q1, from Terra, and in MYD13Q1,
from Aqua), the first one in the catalog is used; to choose another, give `collection` (`'MODIS/061/MYD13Q1'`) or
`ref`, the number of the variable in the catalog. The complete list, with its number, collection, formula and notes, is
in each tool: `list_variables` and `describe_variable` in Python and MCP, `mo_variables()` and `mo_describe()` in R,
`monitoreo list` and `monitoreo info` in the command line, and the **Variable** drop-down of the QGIS plugin.

**Other Earth Engine data.** Any other image or collection of images of Earth Engine is computed by its ID, in every
tool: `collection` (images with dates) or `image` (a fixed image), with `band`, e.g. `IDAHO_EPSCOR/TERRACLIMATE` and
`pr`, or several bands summed or averaged on each pixel (`band_reducer`). See
[Earth Engine data by its ID](#earth-engine-data-by-its-id).

## Remote sensing in a nutshell

The basics to understand the variables and use them with care (true of any satellite, not only of MonitorEO):

- **What an optical satellite measures.** The sunlight that the surface reflects in several **bands** of the spectrum:
  blue, green, red, near infrared (NIR) and shortwave infrared (SWIR). Corrected for the atmosphere, it is the **surface
  reflectance**, from 0 to 1; Sentinel-2, Landsat and MODIS deliver it already corrected. The **thermal** bands
  measure instead the radiation that the surface emits, from which its temperature is obtained.
- **Normalized indices.** Almost all the variables are indices of the form (A − B) / (A + B) between two bands in which
  the target behaves very differently: healthy vegetation reflects much near infrared and absorbs red; water and snow
  absorb shortwave infrared. They range from −1 to 1 and have no units: they are **relative indicators**, good for
  comparing dates and places with the same sensor, not direct measurements of biomass or moisture.
- **Derived products.** LAI, evapotranspiration, surface temperature, the MODIS albedo, aerosols and the MODIS
  chlorophyll are estimates by the science teams of each mission, with their own models and assumptions and physical
  units. They carry an uncertainty, described in their reference papers (below).
- **A pixel mixes what is inside it.** A Sentinel-2 pixel (10 m) can be a forest gap; a MODIS one (500 m) mixes forest,
  scrub, rock or a village. In small or narrow areas (a pond, a river, a plot), the edge pixels mix the inside with the
  outside.
- **Clouds, shadows and snow** hide the surface: MonitorEO removes those pixels (see [Per-pixel filters](#per-pixel-filters))
  and summarizes the images that are left. In winter, in high mountains, few may be left: look at `n_images` and
  `n_pixels`.
- **Each sensor gives somewhat different values.** Their bands are not identical, so the Sentinel-2 NDVI is not
  exactly that of Landsat or of MODIS: do not mix sensors in a series or a trend. `Landsat` merges the surface
  reflectance of Collection 2 Level 2 of Landsat 5, 7 (until May 2003), 8 and 9, processed by the USGS. Without
  adjustment, small, systematic differences remain: with Collection 2, over Europe, about 0.02 of NDVI between Landsat
  5 and 7 and about 0.03 between Landsat 7 and 8 ([Trevisiol et al.,
  2024](https://doi.org/10.1109/TGRS.2023.3343071)); Landsat 8 and 9 carry almost the same sensor. That is why, by
  default, MonitorEO turns the reflectance of Landsat 5 and 7 into that of Landsat 8 and 9 ([Landsat 5 and 7
  harmonized](#per-pixel-filters), with functions that MonitorEO fitted on Collection 2). Even so, in trends of
  decades a step in 2013 (from Landsat 5 and 7 to Landsat 8, after the gap of May 2012 to March 2013) may be the
  change of sensor: compare it with MODIS (since 2000) or Sentinel-2 (since 2017). Data of Landsat given by their ID
  are taken as they are.
- **It is an estimate.** For management decisions, check the values against field data or knowledge of the place.

On the sensors: Sentinel-2 ([Drusch et al., 2012](https://doi.org/10.1016/j.rse.2011.11.026)), Landsat
([Wulder et al., 2019](https://doi.org/10.1016/j.rse.2019.02.015)) and MODIS
([Justice et al., 2002](https://doi.org/10.1016/S0034-4257(02)00084-6)).

## What each variable measures

What each variable of the catalog measures, how MonitorEO computes it and what to bear in mind when reading it. The
values given are **indicative**: they depend on the place, the season and the sensor. The Sentinel-2 bands that appear
are B2 (blue), B3 (green), B4 (red), B5 (red edge, 705 nm), B7 (red edge, 783 nm), B8 (near infrared), B8A (narrow near infrared, 865 nm, 20 m), B11 and B12 (shortwave infrared, 20 m).

### NDVI: Normalized Difference Vegetation Index

- **What it measures**: the greenness of vegetation, linked to its amount and its photosynthetic activity. It is the
  most used vegetation index.
- **In MonitorEO**: (NIR − red) / (NIR + red), with B8 and B4 in Sentinel-2 and `nir` and `red` in Landsat; in MODIS, the
  NDVI of MOD13Q1 and MYD13Q1 (16-day composites, 250 m).
- **How to read it**: water and snow give negative values or values close to 0; bare soil and rock, low ones (around
  0.1–0.2); dense and healthy vegetation, high ones (above 0.6).
- **Beware**: it saturates with very dense vegetation (it stops rising even if there are more leaves) and, in sparse
  vegetation, the soil seen between the plants changes it. Sudden drops on a single date are usually unfiltered clouds
  or snow. In salt marshes and tidal flats, part of the changes between years can be of the [tides](#tides).
- **References**: [Tucker (1979)](https://doi.org/10.1016/0034-4257(79)90013-0); for MODIS,
  [Huete et al. (2002)](https://doi.org/10.1016/S0034-4257(02)00096-2).

### EVI: Enhanced Vegetation Index

- **What it measures**: like the NDVI, the greenness of vegetation, with a correction for the soil and the atmosphere
  that uses the blue band.
- **In MonitorEO**: 2.5 × (NIR − red) / (NIR + 6 × red − 7.5 × blue + 1), with B8, B4 and B2 in Sentinel-2 and the same
  bands in Landsat; in MODIS, the EVI of MOD13Q1 and MYD13Q1.
- **How to read it**: it gives lower values than the NDVI on the same vegetation.
- **Beware**: it was designed to saturate less than the NDVI in dense vegetation
  ([Huete et al., 2002](https://doi.org/10.1016/S0034-4257(02)00096-2)), but not every study finds that it detects
  changes better ([Hilker et al., 2015](https://doi.org/10.1016/j.rse.2015.05.020)): do not choose it for that alone.
  It is more sensitive to errors in the blue band. Over bright targets that the pixel filters miss (snow in the shadow
  of the relief, clouds) the blue term takes the denominator to 0 or below, and the EVI has no meaning: it explodes, or
  gives snow the value of vegetation. That is why, in Sentinel-2 and Landsat, the pixels of each image whose denominator
  is below 0.5 have no data. The threshold is of MonitorEO, not of the article: in Sierra Nevada (November 2021) it left
  out 5 % of the pixels that passed the filters, 98 % of them snow (NDSI of 0.4 or more), and in early summer almost
  none; on grassland, maize and tropical forest, less than 0.2 %. It applies with the snow filter off
  too, and it is **not a snow filter**: the snow with a higher denominator stays, with an EVI too high. In places and
  seasons with snow, add the snow filter by the NDSI (`snow_ndsi`) or use the NDVI, and do not mix EVI files of before
  and after this change (version 0.3.140) in a series.

### CLre and CLreB7: Red-edge Chlorophyll Index

- **What it measures**: the chlorophyll content of vegetation, with the red edge, the steep rise of reflectance between
  the red and the near infrared, which shifts with chlorophyll.
- **In MonitorEO**: NIR / red edge − 1 of Sentinel-2
  ([Gitelson et al., 2003](https://doi.org/10.1078/0176-1617-00887);
  [Gitelson et al., 2005](https://doi.org/10.1029/2005GL022688)). `CLre` uses B8 / B5 − 1; `CLreB7`, B7 / B5 − 1, the
  version for Sentinel-2 of [Clevers and Gitelson (2013)](https://doi.org/10.1016/j.jag.2012.10.008). Both have a
  pixel of 20 m, that of B5 (and B7).
- **How to read it**: 0 without vegetation (rock, soil); it grows with chlorophyll, up to 5 or more in dense green
  vegetation. Negative values are water or snow.
- **Beware**: B5 is 20 m; with B8 (10 m), `CLre` mixes two resolutions. It is not the chlorophyll of water: for that,
  NDCI or Chl-a. In dark pixels (forests on slopes in the shadow, in winter) B5 is near 0 and the ratio is noise that
  grows without limit, so the pixels of each image with a B5 below 0.01, about twice the
  [uncertainty of a surface reflectance](https://doi.org/10.1029/2007JD009662), have no data. The threshold is of
  MonitorEO. In winter it leaves out forest in the shadow (5.7 % of the pixels of an area of Peneda-Gerês, 9 % in the
  Black Forest), so the mean is that of the slopes with more light; the values just above it are still high. Some pixels lose all the
  data of a winter (in Peneda-Gerês, December 2023, the coverage went from 97.5 to 89.3 %): with a changing coverage,
  part of a winter trend may not be of the vegetation.

### WAVI: Water Adjusted Vegetation Index

- **What it measures**: the greenness of vegetation also where there is water under or around it (wet meadows, aquatic
  vegetation): a SAVI with the blue band instead of the red one.
- **In MonitorEO**: 1.5 × (NIR − blue) / (NIR + blue + 0.5), with B8 and B2 of Sentinel-2 (10 m)
  ([Villa et al., 2014](https://doi.org/10.1109/JSTARS.2014.2315718)).
- **How to read it**: like the SAVI, from −1 to 1; near 0 or negative in open water, rock and snow; higher with
  more vegetation.
- **Beware**: the water filter removes the pixels of water, where the aquatic vegetation is: as with the NDWI, the tools
  leave it off with the WAVI. In salt marshes and tidal flats, part of the changes between years can be of the [tides](#tides).

### MSAVI2: Modified Soil Adjusted Vegetation Index

- **What it measures**: the greenness of vegetation where much soil is seen between the plants (drylands, scrub, burned
  areas that recover, sparse high-mountain pastures), with less of the effect of the bright soil than the NDVI.
- **In MonitorEO**: (2 × NIR + 1 − √((2 × NIR + 1)² − 8 × (NIR − red))) / 2 of the surface reflectance
  ([Qi et al., 1994](https://doi.org/10.1016/0034-4257(94)90134-1)), with B8 and B4 in Sentinel-2 (10 m) and `nir` and
  `red` in Landsat. It is the SAVI with a soil factor L that adapts itself to each pixel, instead of a fixed 0.5.
- **How to read it**: from −1 to 1; bare soil and rock near 0 (0.1 in the high Sierra Nevada in summer), dense
  vegetation 0.6 to 0.9; lower than the NDVI on the same pixel.
- **Beware**: for dense vegetation, the NDVI or the EVI tell more; the MSAVI2 is for the sparse one.

### TCB, TCG and TCW: Tasseled Cap of Landsat

- **What they measure**: three weighted sums of the six reflective bands of Landsat: the **brightness** (TCB), the
  overall albedo of the surface; the **greenness** (TCG), the contrast of the near infrared with the visible bands, green
  vegetation; and the **wetness** (TCW), the contrast of the visible and near infrared with the two shortwave infrared
  bands, the water of the canopy and the soil and the structure of a forest.
- **In MonitorEO**: the coefficients of [Crist (1985)](https://doi.org/10.1016/0034-4257(85)90102-6) for TM reflectance
  factors (blue, green, red, NIR, SWIR1, SWIR2), applied to the surface reflectance of Landsat 5, 7, 8 and 9, as the
  studies with Landsat time series do:
  - TCB = 0.2043 blue + 0.4158 green + 0.5524 red + 0.5741 NIR + 0.3124 SWIR1 + 0.2303 SWIR2
  - TCG = −0.1603 blue − 0.2819 green − 0.4934 red + 0.7940 NIR − 0.0002 SWIR1 − 0.1446 SWIR2
  - TCW = 0.0315 blue + 0.2021 green + 0.3102 red + 0.1594 NIR − 0.6806 SWIR1 − 0.6109 SWIR2
- **How to read them**: without unit. In a summer of the pine forest of the valley of Ordesa, TCB about 0.2, TCG 0.1 to
  0.16 and TCW about −0.04; bare soil and rock raise the brightness, and a fire, a harvest or a pest lowers the wetness,
  which recovers more slowly than the greenness.
- **Beware**: series that cross 2013 have Landsat 5 and 7 harmonized with Landsat 8 and 9 by default (quality
  `harmonize`); the brightness can go up or down after a fire, so the greenness and the wetness say more of the recovery.

### GPP and NPP: gross and net primary production

- **What it measures**: the carbon fixed by the vegetation in a year, per m²: the gross primary production (GPP), all
  that photosynthesis fixes, and the net one (NPP), what is left after the respiration of the plants, that is, their
  growth.
- **In MonitorEO**: the yearly products of MODIS MOD17A3HGF (Terra, 2001-2025) and MYD17A3HGF (Aqua, 2003-2025), v6.1,
  gap-filled, 500 m ([Running et al., 2004](https://doi.org/10.1641/0006-3568(2004)054[0547:ACSMOG]2.0.CO;2)), in kg of
  carbon per m² and year (`kg m-2 year-1` in UDUNITS: the carbon is said in the name, as in the CF conventions). Their
  fill values (water, built-up land, barren land, snow and ice) are removed, and they have no pixel filters.
- **How to read it**: an image per year, dated on its 1 January: a time series with `step='annual'` (the default for
  them), or a map of a year (or the mean of several). A shorter step, `deseasonalize`, and a season or a period without a
  1 January (e.g. April to June) have no data, so they are an error; a year of the period without its 1 January (a
  period that starts in June) has none either, and a warning names it. With a season that has a 1 January (October to
  May), the value is that of the whole year of that 1 January, not that of the season. Some 0.4-0.5 kg C/m²/year of GPP and 0.25-0.3 of NPP in the high Sierra Nevada; above
  1 in forests. The NPP can be negative where the respiration is bigger than the photosynthesis.
- **Beware**: a model (light use efficiency, with the meteorology of a reanalysis and the FPAR of MODIS), not a
  measurement: its values follow the vegetation and the weather, but they differ from those of eddy covariance towers.

### LAI: Leaf Area Index

- **What it measures**: the leaf area over each square metre of ground (m²/m², counting one side of the leaf): a LAI of
  3 is three layers of leaves.
- **In MonitorEO**: the MODIS product MCD15A3H (Terra and Aqua together, every 4 days, 500 m).
- **How to read it**: 0 on bare soil; 5 or more in dense forests.
- **Beware**: it is an estimate from a model of how light goes through vegetation, from the reflectance
  ([Myneni et al., 2002](https://doi.org/10.1016/S0034-4257(02)00074-3)). With a 500 m pixel, in mixed landscapes it is
  an average of several covers.

### Chl-a: chlorophyll a in water

- **What it measures**: the concentration of chlorophyll a of phytoplankton (mg/m³), an indicator of the trophic state
  of the water: more chlorophyll, more algae.
- **In MonitorEO**:
  - **MODIS** (Aqua and Terra, NASA's L3SMI product, 4.6 km pixel): NASA's standard ocean colour algorithm, which
    combines band ratios ([O'Reilly et al., 1998](https://doi.org/10.1029/98JC02160)) with an index for waters poor in
    chlorophyll ([Hu et al., 2012](https://doi.org/10.1029/2011JC007395)).
  - **Sentinel-2**: the model of bands of Table 3b of [Llodrà-Llabrés et al. (2026)](https://doi.org/10.1029/2026WR043523),
    **calibrated only in the small high-mountain lakes of Sierra Nevada** (oligo-mesotrophic: 0.03 to 4.5 mg/m³ in its
    56 samples of 2020, 2021 and 2023):
    `1.0702 − 0.5751·z(B12) + 1.9729·z(B4) − 1.1902·z(B8)`, where z is the surface reflectance of each band
    standardized with the mean and standard deviation of the samples (the constants of the formula, which give exactly
    the coefficients of the article with [its data](https://www.hydroshare.org/resource/36d2115b22c144d4ab3f08d3e21245a8)).
    It is only valid on the water of those lakes, best 40-60 m from the shore and worse closer than about 20 m: over
    land, other waters (reservoirs, coastal lagoons) or the shore its values, even negative, are not chlorophyll. Nor is
    it valid on water altered by Saharan dust: the article left out its samples of 2022, of an extreme dust deposition,
    and on them, in the same lakes, the model gives 0.4 to 17.8 mg/m³ (half above 4) where 0.02 to 2.8 were measured.
    Values above about 4.5 mg/m³, the highest of its samples, are outside its calibration.
  - The model was calibrated with images corrected with 6SV and MonitorEO uses the Sen2Cor reflectance
    (COPERNICUS/S2_SR_HARMONIZED). In lakes, Sen2Cor has done better than ELM
    ([Llodrà-Llabrés et al., 2023](https://doi.org/10.1016/j.jag.2023.103605)), but it has not been compared with 6SV in
    these lakes. As each band is divided by a standard deviation of only about 0.015, a difference of 0.01 of reflectance
    changes the result by about +1.3 mg/m³ in B4, −0.8 in B8 and −0.4 in B12 (the standard deviation of the chlorophyll
    of the samples is 1.1 mg/m³).
  - **In MonitorEO the Chl-a of Sentinel-2 has data only on water**: the pixels of each image with an NDWI above 0 (green
    above near infrared, [McFeeters, 1996](https://doi.org/10.1080/01431169608948714)). In the inner pixels of the lakes of
    Sierra Nevada above 2500 m (July to October, 2021 to 2023) that keeps 85 % of the clear observations; the water class of
    Sentinel-2 (SCL), only 29 %; and the permanent water of the JRC, none, as the ice covers them for months. It is not
    perfect: about 2 % of the observations of the land around the Bay of Malaga pass it (dark or shaded surfaces). As the land
    has no data, the coverage of a region with land is low: draw the polygon of the lake, better than a box around it. Up to version
    0.3.170 of the package the land had values: do not mix files of before and after in a series.
  - **Outside Sierra Nevada every result carries a warning**: its values are not chlorophyll. In the open sea use the Chl-a of
    MODIS, and in other lakes, reservoirs and lagoons the [NDCI](#ndci-normalized-difference-chlorophyll-index), an index and
    not a concentration. The limit is the Natural Park of Sierra Nevada with 2 km around it: inside it there are also
    reservoirs and ponds for which the model is not calibrated, and there is no warning for them.
  - Up to version 0.3.57 of the package the Chl-a of Sentinel-2 was the model of B8, B3 and B4 of a draft of the article
    without that standardization: it gave about 1.07 mg/m³ everywhere, and those values are not comparable with those of
    now.
- **Beware: the MODIS product is made for the open sea.** In lakes, reservoirs, coastal lagoons and next to the coast its
  values are not reliable, for three reasons: its algorithm takes the ratio of blue and green for chlorophyll, and the
  sediments, the dissolved organic matter and the bottom change that ratio too (in the Baltic the standard algorithms often
  fail: [Soja-Woźniak et al., 2014](https://doi.org/10.1117/1.JRS.8.083605)); a 4.6 km pixel mixes water and
  land; and the light that the land reflects reaches the sensor from the water around it (in simulations of Aqua, above its
  noise even 36 km offshore: [Bulgarelli and Zibordi, 2018](https://doi.org/10.1016/j.rse.2017.12.021)). In turbid
  or productive waters, the [NDCI](#ndci-normalized-difference-chlorophyll-index) is an alternative since 2017: an index, not
  a concentration, that a shallow bottom also changes.
  - **Every result has a warning when less than half of the water of the region is open sea**: sea of the water mask of
    the Copernicus DEM with nothing but sea within 5 km, about a pixel. It is a convention: the effect of the land goes
    further, so **a result without the warning may still be affected near the coast**. It is not given either in the
    middle of the widest lagoons, which that mask takes for sea (Patos, Maracaibo), nor in the closed seas far from the coast,
    such as the Baltic, where the algorithm fails too. The field app always gives it.
- **Colours**: from light green (little) to a very dark green (much), on a logarithmic scale when the range of the map of
  MODIS is wide: see [Colours of the maps](#colours-of-the-maps).
- **MODIS: dates, gaps and versions** (the images of the Earth Engine collections, checked on 28 December 2026):
  - The data of Aqua end on 30 November 2025 and those of Terra on 29 November 2025: a later period has no data and the
    result warns of it.
  - Aqua has no images from 30 July to 5 August 2002, from 1 July to 24 August 2021, from 1 November to 3 December 2021 and
    from 1 to 14 April 2022. The longest gaps of Terra are 6 to 17 August 2000, 15 June to 1 July 2001, 1 July to 8 August
    2021 and 10 to 27 October 2022. The mean of a month or a year with a gap is that of the days left: with the seasonal
    cycle of chlorophyll, the lack of a whole month can bias the annual mean. MonitorEO warns of those steps and leaves
    them out of the trends and the anomalies: see [The gaps inside a collection](#the-gaps-inside-a-collection).
  - **The images come from several versions of NASA's software.** Their properties say it: those before 1 March 2022 were
    made up to the spring of 2022, and the later ones from November 2024 on, with newer versions and more bands. NASA
    reprocesses the whole series from time to time (the last one, [R2022](https://oceancolor.gsfc.nasa.gov/data/reprocessing/r2022/),
    with new coefficients and calibration), so by those dates the collection **probably** mixes two reprocessings, but
    neither NASA nor the page of the collection says so: it is an inference of MonitorEO. A step in a long series around
    March 2022 may therefore come from the processing. In the Alboran Sea (February to April), some 55 coastal pixels
    have data only from 2022 on, against about 3750 in all. For a trend, compare the series up to 2021 with the whole one,
    or use the L3 files of a single reprocessing from the [Ocean Color Web](https://oceancolor.gsfc.nasa.gov/). In the Mar
    Menor, from July to October, 3 pixels have data until 2021 (5 in 2011 and 2012) and 8 from 2022: its trend of 2003-2025
    kept only 4 years. With the [common pixels](#per-pixel-filters) and `min_coverage=0` it has 22 (1 January 2027), but
    those pixels may also have other values since 2022 because of the processing.
  - **Its distribution is skewed**: a few pixels with a lot of chlorophyll raise the mean of a region (in the
    Alboran Sea, February to April 2025, the mean is 0.80 mg/m³ and the median 0.38). Compute the spatial median too
    (`stat='median'`) to check the mean: chlorophyll in the sea is roughly log-normal
    ([Campbell, 1995](https://doi.org/10.1029/95JC00458)).

### NDCI: Normalized Difference Chlorophyll Index

- **What it measures**: chlorophyll a in turbid and productive waters (reservoirs, ponds, estuaries), where the ocean
  algorithms fail ([Mishra and Mishra, 2012](https://doi.org/10.1016/j.rse.2011.10.016)).
- **In MonitorEO**: (B5 − B4) / (B5 + B4) of Sentinel-2: the red edge, where chlorophyll reflects, against the red,
  where it absorbs.
- **How to read it**: it rises with chlorophyll. It is a relative index, not a concentration: to turn it into mg/m³ it
  has to be calibrated with water samples.
- **Only the water**: on land the NDCI has a value, but it is not chlorophyll of the water. If more than 5 % of the region is not
  water, the result (series, trend, anomalies, comparison, statistics or areas) has a **warning** with that percentage. To keep
  only the water, draw its outline or give the condition `where` `[{"variable": "NDWI", "sensor": "Sentinel-2", "min": 0}]`. In
  the Ramsar site of the Mar Menor (July to October, 2017-2026) 12 % is not water: the mean of 2022 is −0.023 with everything and
  −0.040 with only the water, and the whole difference between years is 0.03. The limit of 5 % is of MonitorEO.
- **One mask for the whole period**: that condition uses the mean NDWI of the period, not that of each image. A dense bloom at the
  surface, or sunglint, can reflect more near infrared than green and look like land on that day: in the Albufera of Valencia, on 14
  June 2022, the NDWI of the image was negative on 81 % of the pixels that are water in the mean of the year. A bloom that lasts
  most of the period can still be left out: check it on the map.
- **Colours**: the ramp of the chlorophyll, from light green (less) to dark green (more); its changes, trends and anomalies go
  from blue (less) to brown (more), because more chlorophyll in a lagoon is not an improvement ([Map colours](#map-colours)).
- **In the Mar Menor**: the NDCI of MonitorEO is not calibrated there. If you need mg/m³, there are published models with
  Sentinel-2 and samples of the lagoon: [Zhan et al. (2022)](https://doi.org/10.23818/limn.41.18), with (R560 + R705) / (R560 + R665) and
  an error (RMSE) of 2.6 mg/m³, and [Caballero et al. (2022)](https://doi.org/10.3390/rs14122744), with Sentinel-2 and Landsat 8 in 2021
  and a median error of 0.41 mg/m³. They correct the atmosphere with processors for water (C2RCC and ACOLITE), not with that
  of the images of MonitorEO (Sen2Cor), so their coefficients cannot simply be applied to these reflectances.
- **Beware**: the water filter is off by default. In shallow margins, seagrass, macroalgae and the bottom raise the NDCI without
  more chlorophyll in the water: submerged plants reflect in the red edge too, a signal that is seen under little water and is
  almost lost deeper ([Dierssen et al., 2019](https://doi.org/10.3390/rs11141664)). In clear, dark water B5 and B4 are near 0 and the index is noise, often far below 0, so the pixels
  of each image where B5 + B4 is below 0.02 (a mean reflectance of 0.01, about twice the
  [uncertainty of a surface reflectance](https://doi.org/10.1029/2007JD009662)) have no data. The threshold is of
  MonitorEO. In 16 km² of the Mar Menor the mean of November 2021 was −0.56 on all the pixels, and only 1 % of them pass
  the threshold; from May to August all do, and in the Albufera of Valencia, rich in chlorophyll, 2021 does not change.
  A step with few pixels is still unsure: look at `n_pixels`, or ask for a minimum coverage (`min_coverage`). Do not mix
  NDCI files of before this change (up to version 0.3.158 of the package) with later ones in a series.

### NDWI: Normalized Difference Water Index

There are two indices with this name, and MonitorEO uses one or the other depending on the sensor:

- **Sentinel-2 and Landsat: the open-water NDWI** ([McFeeters, 1996](https://doi.org/10.1080/01431169608948714)),
  (green − NIR) / (green + NIR), with B3 and B8 in Sentinel-2. Water gives positive values and vegetation and soil,
  negative ones: it serves to outline **open water** (reservoirs, lakes, ponds). The threshold that separates
  water changes from one site to another: 0 is only a starting point. **Turbid or very shallow water, and water with plants
  in it, can stay below 0**: for flooded crops, see [the flooding of the paddies](#the-flooding-of-the-paddies).
- **MODIS: the NDWI of the water in vegetation**
  ([Gao, 1996](https://doi.org/10.1016/S0034-4257(96)00067-3)), with the NIR (band 2) and an infrared of ~1.24 µm (band
  5): it rises with the water in the leaves. **It is not comparable** with that of Sentinel-2 and Landsat. Without
  `collection`, that of the 8-day surface reflectance at 500 m of Terra, `MODIS/061/MOD09A1` (since 2000-02-18; of
  Aqua, `'MODIS/061/MYD09A1'`, since 2002-07-04), with the pixel filters of its band `StateQA` (clouds, cloud shadows,
  water, snow and high aerosols). The NDWI computed by Earth Engine from the daily reflectance,
  `collection='MODIS/MOD09GA_006_NDWI'` (463 m, from 2000 to February 2023), stays, so that the results computed with
  it do not change. For daily values, see [the daily NDWI and LSWI of MODIS](#daily-ndwi-and-lswi-of-modis).
- **Beware**: with the open-water NDWI the water filter is off by default, as it would remove exactly what you want to
  measure. On coasts with tides, each image has another water level: see [tides](#tides). **With Landsat, turn off also that of aerosols** (`{'aerosols': False}`, or `'auto'`): the quality band of Landsat 8 and 9 flags much of the open water as high aerosol, and that of Landsat 5
  and 7 has no such flag, so a series would change in 2013. In the lagoon of Fuente de Piedra (Málaga), it flagged up to 96 %
  of the water pixels of a date; with it, the hectares flooded each spring differed from those of Sentinel-2 by 149 ha on
  average (2018 to 2026), and by 18 ha without it. The QGIS plugin, the Earth Engine app and the field app turn it off
  themselves; the other tools warn.
- **The mean NDWI of a region is not the surface of its water**. If a fraction *f* of the region is water, its mean is
  *f* · W + (1 − *f*) · L, with W the mean NDWI of the water and L that of the land. It changes with *f*, but also with the
  turbidity or the depth of the water (W) and with the vegetation and the soil around it (L), which are most of the
  pixels when the region is much bigger than the water. For how much water there is, use [Area by class](#area-by-class) with
  the break 0, which gives the hectares of open water (0 or more) of each period. The series, the trends, the comparisons of
  periods, the anomalies and the recovery warn of it when the statistic of the region is the mean or the median of this
  NDWI (not of that of MODIS, which is of the vegetation). The maps are of each pixel, and do not have this problem.
  - **An example**: a rectangle of 80 km² with the reservoir of La Viñuela (Málaga), Sentinel-2, Septembers of 2022 to 2025,
    computed with MonitorEO. The least water was that of 2023, but the lowest mean was that of 2024, because the NDWI of
    the land went down; and from 2022 to 2023 the mean went up while the water went down:

    | September | Water (NDWI of 0 or more) | Mean of the region | Mean of the water (W) | Mean of the land (L) |
    |---|---|---|---|---|
    | 2022 | 150 ha | −0.382 | 0.76 | −0.403 |
    | 2023 | 128 ha | −0.373 | 0.82 | −0.393 |
    | 2024 | 180 ha | −0.410 | 0.90 | −0.440 |
    | 2025 | 338 ha | −0.369 | 0.77 | −0.419 |

    The hectares depend on the threshold too: check them with other breaks (e.g. −0.1 and 0.1) before comparing years.
- **Reflectance below 0**: the atmospheric correction leaves the near infrared of clear water slightly below 0. In
  Sentinel-2 and Landsat it counts as 0 (an NDWI of 1, water), instead of leaving the pixel without data.
- **Checked on 14 water bodies** (springs and summers of 2018, 2021 and 2024, the area with an NDWI above 0 of Landsat against
  that of Sentinel-2): without the aerosol filter and with the reflectances below 0 as 0, 8 came much closer to Sentinel-2
  (the mean difference in Lake Ohrid went from 25 % of its area to 0.2 %, in the Mar Menor from 22 % to 0.2 %), 5 stayed about
  the same and one got worse. Two limits:
  - **Dark lakes** (peaty or deep, such as Sanabria, Loch Ness or Loch Katrine): the NDWI of Landsat is about 0 there, with the
    filter or without it, so the threshold 0 misses much of the water. Use Sentinel-2, or a lower threshold checked on the site.
  - **Shaded slopes in winter**: dark or snowy north faces can look like water (a few hundred hectares more in the summits of
    Sierra Nevada from November to January). Give the water body as the region, not the whole mountain, or keep only the flat
    land (*Only the pixels where*, slope below 5°).

### LSWI: Land Surface Water Index

- **What it measures**: the water in vegetation and the soil moisture: it falls with drought and rises after rain or
  with irrigation ([Xiao et al., 2004](https://doi.org/10.1016/j.rse.2004.03.010)).
- **In MonitorEO**: (NIR − SWIR1) / (NIR + SWIR1), with B8 and B11 in Sentinel-2 (20 m) and `nir` and `swir1` in Landsat:
  Gao's NDWI formula with the ~1.6 µm infrared. In MODIS, bands 2 and 6 of the 8-day surface reflectance at 500 m, those
  of the article: `collection='MODIS/061/MOD09A1'` (Terra, the first one) or `'MODIS/061/MYD09A1'` (Aqua), with the pixel
  filters of its band `StateQA`. For daily values, see [the daily NDWI and LSWI of MODIS](#daily-ndwi-and-lswi-of-modis).
- **How to read it**: higher, more water.
- **Other names of the same formula**: **NDMI**, Normalized Difference Moisture Index
  ([Wilson & Sader, 2002](https://doi.org/10.1016/S0034-4257(01)00318-2)), and **NDII**, Normalized Difference Infrared
  Index (Hardisky et al., 1983, *Photogrammetric Engineering and Remote Sensing*, 49(1), 77–83; see
  [Sriwongsitanon et al., 2016](https://doi.org/10.5194/hess-20-3361-2016)). They are not variables
  of the catalog: the error of `NDMI` leads to the `LSWI`, and so do the searches of the variables. Not to be confused with the NDWI of Sentinel-2 and Landsat, that of
  [McFeeters (1996)](https://doi.org/10.1080/01431169608948714) with the green and the near infrared, which measures the
  **open water**; the NDWI of MODIS is that of [Gao (1996)](https://doi.org/10.1016/S0034-4257(96)00067-3), of the water
  in the vegetation, with another infrared (1.24 µm).
- **Beware**: it adds up the signal of the leaves and that of the soil, and does not separate them.

#### The flooding of the paddies

How many hectares of rice fields are flooded? The NDWI with the break 0 does not say it: their water is a few centimetres deep
and turbid, so the soil under it and the sediment raise the near infrared, and soon the seedlings do too. The shortwave infrared
of the LSWI is absorbed by a thin layer of water, also a turbid one.

- **The basis**: in the weeks of the flooding and the transplanting the LSWI comes close to the NDVI or goes above it, which
  does not happen with the crop grown. [Xiao et al. (2005)](https://doi.org/10.1016/j.rse.2004.12.009) map the paddies of
  southern China with it, and [Xiao et al. (2006)](https://doi.org/10.1016/j.rse.2005.10.004) those of South and Southeast Asia,
  with 8-day images of MODIS; their rule is LSWI + 0.05 ≥ NDVI or EVI (as described by
  [Teluguntla et al., 2015](https://doi.org/10.3390/rs70708858)). In the marshes and paddies of Doñana,
  [Kordelas et al. (2018)](https://doi.org/10.3390/rs10060910) also use the shortwave infrared of Sentinel-2, and in the
  Albufera of Valencia [Cavallo et al. (2021)](https://doi.org/10.3390/rs13173525) keep the NDWI for the open water and add
  other indices for the shallow one.
- **In MonitorEO**: [Area by class](#area-by-class) of the LSWI with a break, only in the weeks of the flooding (**Season**), and
  the NDVI of the same weeks, to see that the crop is not green yet: **a green crop also has a high LSWI**. It is not the rule
  of Xiao et al., which compares both indices in each pixel, but a simpler version of it. **Turn the water filter off**
  (`{'water': False}`): it is on by default in the LSWI and the NDVI, and it removes the fields that the image flags as water.
- **An example**: Isla Mayor (Seville, 11,472 ha, most of them rice fields), Sentinel-2, medians of each June, when they are
  flooded, and of each August, when the rice is green. Hectares computed with MonitorEO on 31 December 2026:

  | Year | June: NDWI of 0 or more | June: LSWI of 0.1 or more | August: NDVI of 0.5 or more |
  |---|---|---|---|
  | 2018 | 3,195 | 10,051 | 9,420 |
  | 2019 | 154 | 9,720 | 8,947 |
  | 2020 | 3,260 | 9,641 | 9,048 |
  | 2021 | 360 | 4,820 | 4,565 |
  | 2022 | 62 | 2,437 | 2,234 |
  | 2023 | 19 | 83 | 49 |
  | 2024 | 569 | 6,755 | 6,506 |
  | 2025 | 201 | 9,758 | 9,273 |

  The LSWI of June follows the green crop of August in the eight years, also in the drought of 2021 to 2023; the NDWI does not:
  it saw 154 ha of water in 2019 and 201 in 2025, with some 9,000 ha of crop after them. In June the NDVI is below 0.3 in 95 % of the
  municipality or more, but in 2019 (75 %). In August the LSWI is 0.1 or more in about as many hectares (9,915 in 2025): by then
  the green crop alone gives a high LSWI, so it no longer says whether there is water under it (there may be). With the default water filter, June of 2024 lost 915 ha of
  LSWI of 0.1 or more.
- **The limits**: it is one place, and the comparison is between two indices of the same satellite, not with field data nor with
  the declared crop. The break 0.1 was chosen here with 2024 and 2025: check yours with others (0 and 0.2) and with the true
  colour. **The hectares are of flooded or saturated soil**: a wet soil and one under a few centimetres of water
  reflect a similar shortwave infrared, and it cannot tell them apart (Cavallo et al., 2021, in the winter flooding of the
  Albufera), so rain on bare soil and other irrigation count too. The weeks of the flooding change with the place and the
  year: look at the monthly LSWI and NDVI first.

```python
import monitoreo.services as mo
paddies, june, keep = {'admin3': '41902'}, ['06-01', '06-30'], {'water': False}
f = mo.area_by_class(paddies, 'LSWI', 'Sentinel-2', '2018-01-01', '2025-12-31', season=june, breaks=[0.1],
                     step='annual', quality=keep)
v = mo.area_by_class(paddies, 'NDVI', 'Sentinel-2', '2018-01-01', '2025-12-31', season=june, breaks=[0.3],
                     step='annual', quality=keep)          # is the crop still not green in those weeks?
# of a single year, only the pixels that are not green yet
bare = [{'variable': 'NDVI', 'sensor': 'Sentinel-2', 'metric': 'median', 'max': 0.3, 'quality': keep}]
o = mo.area_by_class(paddies, 'LSWI', 'Sentinel-2', '2025-06-01', '2025-06-30', breaks=[0.1], quality=keep, where=bare)
```

With a step, the condition (`where`) would take the NDVI of the whole period, not that of each year: so it is for a single
year.

Cavallo, C., Papa, M. N., Gargiulo, M., et al. (2021). Continuous monitoring of the flooding dynamics in the Albufera Wetland
(Spain) by Landsat-8 and Sentinel-2 datasets. *Remote Sensing*, 13(17), 3525. https://doi.org/10.3390/rs13173525

Kordelas, G. A., Manakos, I., Aragonés, D., et al. (2018). Fast and automatic data-driven thresholding for inundation mapping
with Sentinel-2 data. *Remote Sensing*, 10(6), 910. https://doi.org/10.3390/rs10060910

Teluguntla, P. G., Ryu, D., George, B., et al. (2015). Mapping flooded rice paddies using time series of MODIS imagery in the
Krishna River Basin, India. *Remote Sensing*, 7(7), 8858-8882. https://doi.org/10.3390/rs70708858

Xiao, X., Boles, S., Liu, J., et al. (2005). Mapping paddy rice agriculture in southern China using multi-temporal MODIS
images. *Remote Sensing of Environment*, 95(4), 480-492. https://doi.org/10.1016/j.rse.2004.12.009

Xiao, X., Boles, S., Frolking, S., et al. (2006). Mapping paddy rice agriculture in South and Southeast Asia using
multi-temporal MODIS images. *Remote Sensing of Environment*, 100(1), 95-113. https://doi.org/10.1016/j.rse.2005.10.004

### Daily NDWI and LSWI of MODIS

- **What they are**: the NDWI (bands 2 and 5) and the LSWI (bands 2 and 6) of MODIS, as above, from the daily surface
  reflectance at 500 m of Terra, `collection='MODIS/061/MOD09GA'` (since 2000-02-24), or of Aqua,
  `'MODIS/061/MYD09GA'` (since 2002-07-04), Collection 6.1. They are computed only when the collection is given: without
  it, the NDWI and the LSWI of MODIS are those of the 8-day `MOD09A1`.
- **Pixel filters**: those of its band `state_1km` (clouds, cloud shadows, water, snow and high aerosols), as the 8-day
  reflectance.
- **View zenith angle** (`{'view_zenith': 40}`, the default): a daily image of MODIS keeps the whole swath, and far
  from the nadir its pixels are larger (up to about 2 × 4.8 km at the edge) and look through more atmosphere, so only
  the pixels seen at 40° or less (band `SensorZenith`) are kept; give other degrees (`{'view_zenith': 30}`) or
  `false` for every pixel. The 8-day reflectance already keeps the observation of each pixel with the lowest view
  angle, among other criteria. In the command line, `--view-zenith 30` (or `off`); in QGIS and the Earth Engine app, the
  check box **Only the pixels seen at a view zenith angle of at most (degrees)** (in QGIS, **View zenith angle of at
  most (degrees)**) with its degrees, for these four
  variables only. The same filter (40° by default, other degrees or `false`) applies too to the RdNBR of MODIS (to the
  NBR before and after the fire) and to the cloud frequency (CF) of MODIS, which use those same daily images.
- **When to use them**: for changes of a few days (a flood, irrigation, the first days after a storm) or for more
  images in cloudy places; for series of months or years, the 8-day ones have fewer gaps and less noise.

### MSI: Moisture Stress Index

- **What it measures**: the water stress of the vegetation: the middle infrared (~1.6 µm) is absorbed by the water of
  the leaves, and the near infrared is not, so their ratio grows as the leaves dry
  ([Hunt and Rock, 1989](https://doi.org/10.1016/0034-4257(89)90046-1)).
- **In MonitorEO**: SWIR1 / NIR of the surface reflectance, with B11 and B8 in Sentinel-2 (20 m) and `swir1` and `nir`
  in Landsat.
- **How to read it**: **higher is drier**: below about 1 in green, watered vegetation; above 1.5 in dry vegetation and
  bare soil (around 0.9-1 in the rock and scree of the high Sierra Nevada); it has no upper limit.
- **Beware**: it is the LSWI seen the other way round, with the same bands (LSWI = (1 − MSI) / (1 + MSI)): it adds no
  information to it, but many studies of drought and disturbances use it. The pixels of each image whose near infrared is
  below 0.01 (deep shadow, water) have no data, as in the CLre: there the ratio is noise and grows without limit.

### NDSI: Normalized Difference Snow Index

- **What it measures**: snow, which reflects much in the visible and absorbs the shortwave infrared (clouds reflect in
  both) ([Hall et al., 1995](https://doi.org/10.1016/0034-4257(95)00137-P)).
- **In MonitorEO**:
  - **Sentinel-2 and Landsat**: (green − SWIR1) / (green + SWIR1), with B3 and B11 in Sentinel-2; from −1 to 1.
  - **MODIS** (MOD10A1 and MYD10A1, daily, 500 m): the band `NDSI_Snow_Cover`, the Collection 6 NDSI **on a scale from
    0 to 100**, not from −1 to 1.
- **How to read it**: the classic products took an NDSI of 0.4 or more as snow, but snow at the edges or under trees
  gives lower values; that is why MODIS now gives the NDSI itself instead of a yes or no
  ([Riggs et al., 2017](https://doi.org/10.5194/essd-9-765-2017)).
- **Beware**: the snow filter removes exactly what it measures: turn it off (`{'snow': False}` or `'auto'`).

### SCF: snow cover frequency

- **What it measures**: how often there is snow or ice on each pixel: of all the times the satellite saw it without
  clouds in the period, the percentage in which it had snow, from 0 to 100 %. A pixel seen without clouds 25 times in a season, 6
  of them with snow, has an SCF of 24 %.
- **In MonitorEO**: with Landsat (30 m; Landsat 5, 7 until May 2003, 8 and 9), with Sentinel-2 (20 m, since 2017) and
  with MODIS (500 m), these two below. In each image of Landsat, each pixel has snow (100) or not (0):
  - **In the sun**: snow if NDSI ≥ 0.35, green > 0.1 and NIR > 0.1 (surface reflectance). The last two discard dark
    surfaces and water, which can also give a high NDSI. The pixels that Landsat flags as water are removed.
  - **In the shadow of the relief**: in winter the sun is low and the steep north slopes are in shadow. Snow in shadow
    only gets diffuse light and would not reach those thresholds, and there the surface reflectance of Landsat 8 and 9
    is negative. So the shadow is computed for each image with the position of the sun and the SRTM elevation model
    (Earth Engine's `hillShadow`, with a reach of 70 pixels, 2.1 km), and a pixel in shadow **above 1500 m** has snow if
    its NDSI ≥ 0.35 and its green ≥ 0.08 in the top-of-atmosphere (TOA) reflectance. **Below 1500 m**, a pixel in shadow
    has no data: snow is rare there and the threshold could not be checked. In shadow, the water flag is ignored: there
    it marks shadow, not water.
  - **Clouds**: the pixels flagged as cloud or with a medium or high cloud confidence (bits 3 and 9 of `QA_PIXEL`) are
    removed; cloud shadows are kept. Only scenes with less than 80 % of clouds are used.
  - **With MODIS** (Terra MOD10A1 since 2000, Aqua MYD10A1 since July 2002; 500 m, an image a day), from the daily snow
    product: snow if `NDSI_Snow_Cover` ≥ 35 (an NDSI of 0.35, the same threshold) and no snow from 0 to 34; clouds,
    water, night and the other fill values (200 to 255) have no data. It has no rule of the shadow: its NDSI comes from
    the NASA product ([Hall et al., 1995](https://doi.org/10.1016/0034-4257(95)00137-P);
    [Riggs et al., 2017](https://doi.org/10.5194/essd-9-765-2017)). In the ZEC Sierra Nevada it gives the same SCF per
    season as the study of the OBSNEV with MODIS (0.04 points of mean difference, 2008-09 to 2021-22). **It needs no
    rule of the shadow**: its NDSI is that of the TOA reflectance, without thresholds of brightness, and the screens of
    the product (that of low visible reflectance) do not take the snow away in the shadow. Checked against the SCF of
    Landsat 8 and 9, with its rule of the shadow, on the 112 days of both from November to May, 2014-15 to 2024-25, in
    the high Sierra Nevada: MODIS Terra saw 98.4 % of the snow of Landsat in the shadow of the relief (pixels of 500 m
    at least half in shadow) and 98.4 % in the sun.
  - **With Sentinel-2** (since March 2017, an image every 5 days): the same rules as Landsat with its green (B3), near
    infrared (B8) and SWIR1 (B11, of 20 m, so the SCF is of 20 m) bands. In the sun, the surface reflectance (L2A); in
    the shadow of the relief, above 1500 m, the TOA of the same scene (Level-1C), with the mean sun of each scene.
    Clouds from Cloud Score+ (`cs_cdf` below 0.6; [Pasquarella et al.,
    2023](https://doi.org/10.1109/CVPRW59228.2023.00206)), always, whatever `quality`, and water from the class 6 of
    the SCL; only the scenes with less than 80 % of clouds. Checked in the ZEC Sierra Nevada, seasons 2017-18 to 2025-26
    ([Gascoin et al., 2019](https://doi.org/10.5194/essd-11-493-2019), with Sentinel-2):
    - the same days as Landsat (238 days): 99.6 % of the pixels agree in the sun and 95 % in the shadow (with the
      surface reflectance in the shadow, 92.7 %: hence the TOA);
    - Cloud Score+ does not take snow for cloud: it flags as cloud 4 % of the pixels with snow and no clouds according
      to MODIS at the same time, and 8 % of those without snow (the SCL, 7 % and 10 %);
    - per season, its SCF is +0.2 points on average from that of Landsat and −0.4 from that of MODIS Terra; each pixel
      has some 35 to 41 clear observations per season (Landsat, 10 to 24).

  The SCF of a pixel is the **mean** of its images, so its metric is always the mean (`metric='mean'`), also in maps,
  whose default is the median: the other metrics give an error, and QGIS and the Earth Engine app set it themselves.
  The SCF of a region (with the statistic `mean`) is the mean of the SCF of its pixels.
- **How to read it**: 0 % is a pixel never seen with snow; 100 %, always. For the snow season of each year, use a season
  such as `['10-01', '05-31']` with the annual step: each value is that of a season, which the charts and tables name
  2020-21 (October 2020 to May 2021; see [the names of the seasons](#the-names-of-the-seasons)). `n_images` says how many images went into each value.
- **Beware**:
  - The thresholds (NDSI 0.35, green 0.1 and 0.08, 1500 m) were set and checked in **Sierra Nevada**, in the study of the
    snow of the massif and its glacial lakes of the OBSNEV (1985–2026). Elsewhere, and above all the limit of 1500 m of the
    rule of the shadow, check them before trusting the values.
  - The NDSI does not tell snow from ice: over a lake, «snow» means a frozen or snow-covered lake.
  - Its pixel filters are fixed: it always removes clouds and water, and never snow or aerosols; `quality` does not
    change them. In the Earth Engine app and in QGIS the boxes are greyed out, with those of clouds and water checked.
  - The SRTM covers from 60° N to 56° S: outside, there is no shadow and no data.
  - **A season that is not over**: its SCF is the mean of the images there are, and those of autumn have less snow than
    the whole season. In the Sierra Nevada National Park, on 27 December 2026, the season 2026-27 had an SCF of 0.7 %
    (z = -3.47), with only its first 3 months. It **is left out** of the anomalies, the recovery, the trends and the
    comparisons, with a warning, and so is a past season that the period cuts: see [Incomplete seasons](#incomplete-seasons).
  - Like the other Landsat variables, a series of decades mixes Landsat 5 and 7 with 8 and 9, and between May 2012 and
    March 2013 there are no images.

```python
# SCF of each snow season (October to May) in the Sierra Nevada National Park
mo.time_series({'wdpa_id': 389011}, 'SCF', 'Landsat', '1990-10-01', '2025-05-31', step='annual', metric='mean',
               season=['10-01', '05-31'])
```

### SCD: snow cover days

- **What it measures**: how many days each pixel had snow or ice in a season, a year or a month, from 0 to the days of
  the period: the snow cover frequency (SCF) turned into days, what the literature calls snow persistence.
- **In MonitorEO**: with Landsat (30 m, since 1984), with Sentinel-2 (20 m, since 2017) and with MODIS Terra (MOD10A1,
  since 2000) and Aqua (MYD10A1, since July 2002), of 500 m. It comes from the same images as the SCF of its sensor (snow = 100, no snow = 0, with its rules
  and its fixed filters), month by month:

  days = sum over the months of (SCF of the month / 100 × days of that month in the period)

  A month without any clear image on a pixel takes the SCF of the other months (their mean, weighted by their days), so
  the result is the SCF weighted by months × the days of the period; if every month has images, it is the sum above. Its
  metric is always `days` (`metric='days'`), also in maps; between years (`interannual`) and over the region, any. QGIS
  and the Earth Engine app set it themselves.
- **How to read it**: with the annual step and the season `['10-01', '05-31']`, the snow cover days of each season (it
  counts in the year in which it starts); with the monthly step, those of each month. In a map of the whole period
  (`temporal='period'`), with a season, the mean days of each season; without a season, of each 12 months from the first
  day: a period of a year or less gives its days, and one of several years, the mean per year. Trends give days per year.
- **Chart and table**: the series of snow cover days are drawn with **a bar per step** (of each season, month or day),
  those of several regions side by side, with their table under or next to them: in every tool (Python, command line,
  MCP server, assistant, QGIS, R, Earth Engine app and results viewer). With the daily step (`step='daily'`), a bar and
  a row for **each day with images**: the share of its clear pixels with snow, from 0 to 1 day (0.8 = 80 % of the
  pixels seen that day had snow). A day with images but all clouds has no bar (in the table, no value and 0 valid
  pixels). To see which days had snow, MODIS has an image every day; Sentinel-2, one every 5; Landsat, one every 8 to
  16.
- **Beware**:
  - It is an **estimate**: with Landsat there is an image every 8 to 16 days, fewer with clouds, and the days come from
    those there are. Look at `n_images`: with few images the value is unreliable (e.g. the season 2011-12 has 2, because
    MonitorEO does not use Landsat 7 after May 2003 and Landsat 8 starts in 2013). Sentinel-2, with an image every 5
    days since 2017, follows them better than Landsat, and MODIS, with an image a day, better still, but with 500 m
    pixels.
  - Checked in the ZEC Sierra Nevada (seasons 2008-09 to 2021-22): the SCF of MODIS matches that of the study of the
    OBSNEV (0.04 points of mean difference), and the days of Landsat and MODIS follow the SCF × the days of the season,
    somewhat above when the snowiest months are the cloudiest. In the seasons 2017-18 to 2025-26, the days of
    Sentinel-2 follow those of MODIS Terra (a correlation of 0.95 between seasons; Landsat, 0.89), some 2 days below on
    average.
  - **A season or a month that is not over** (also if the period ends today), or a season, a year or a month whose data
    start or end inside it: its snow cover days come only from the part seen, so in December a season has the little
    snow of autumn. A warning names it in the series, and the standardized anomalies, the recovery, the trends and the
    comparisons of periods (series and maps) **leave it out**. In the Sierra Nevada National Park (MODIS Terra, seasons
    from October to May since 2000-01), on 27 December 2026, the season 2026-27 gave 2.5 days and turned a trend of
    -1.36 days per year into one of -1.60.
  - **A season that the period cuts**, though it is over: a period from 2000-10-01 to 2024-12-31 has only the first 3
    months of the season 2024-25. It is left out in the same way, with a warning that says which day to end (or to start)
    the period on. In the National Park of Aigüestortes i Estany de Sant Maurici (MODIS Terra, October to May) those months
    have 33 snow cover days, against 156 of the whole season, and counted as a season they made a trend of -1.37 days per
    year instead of -1.16 without them (-1.22 with the period up to 2025-05-31, which has the season whole). At the start, a period from 2001-01-01 has only 5 of the 8 months of 2000-01, and its trend was
    -0.83 (p = 0.20) instead of -1.10 (p = 0.05) without that season. If the period has no whole season, a map of a
    comparison says so: to compare only some months, give a season with those months.
  - **The first and the last year cut by the period**: without a season, an annual series from 2000-10-01 to 2025-05-31
    has 3 months of 2000 and 5 of 2025, and one that ends today has only a part of this year. They are left
    out of the analyses in every metric: see [Incomplete years](#incomplete-years).
  - The same warnings as the SCF of its sensor: thresholds set in Sierra Nevada and, with Landsat and Sentinel-2, the
    shadow with the SRTM.
- **References**: [Macander et al. (2015)](https://doi.org/10.1016/j.rse.2015.02.028), with Landsat;
  [Hammond et al. (2018)](https://doi.org/10.1002/joc.5674) and [Gascoin et al. (2015)](https://doi.org/10.5194/hess-19-2337-2015),
  with MODIS; [Gascoin et al. (2019)](https://doi.org/10.5194/essd-11-493-2019), with Sentinel-2.

```python
# snow cover days of each season (October to May) in the Sierra Nevada National Park, with MODIS
mo.time_series({'wdpa_id': 389011}, 'SCD', 'Modis', '2000-10-01', '2025-05-31', step='annual', metric='days',
               season=['10-01', '05-31'])
# map of the mean snow cover days per season, with Landsat
mo.map_layer({'wdpa_id': 389011}, 'SCD', 'Landsat', '2013-10-01', '2025-05-31', metric='days',
             season=['10-01', '05-31'])
# snow cover days of each month of the season 2021-22, with Sentinel-2
mo.time_series({'wdpa_id': 389011}, 'SCD', 'Sentinel-2', '2021-10-01', '2022-05-31', step='monthly', metric='days')
# each day of February 2022 with a MODIS image: the share of the clear pixels with snow (a bar chart)
mo.time_series({'wdpa_id': 389011}, 'SCD', 'Modis', '2022-02-01', '2022-02-28', step='daily', metric='days',
               chart='snow_days.png')
```

### SMOD: snow melt-out day

- **What it measures**: the day of the year (1 = 1 January) when each pixel loses its snow: that of the first clear image
  without snow after the last one with snow, in the season of each year. The literature calls it the snow melt-out day
  (SMOD) or snow disappearance date.
- **In MonitorEO**: with Sentinel-2 (20 m, since 2017), with Landsat (30 m, since 1984) and with MODIS Terra (MOD10A1,
  since 2000) and Aqua (MYD10A1, since July 2002), of 500 m. It comes from the same images as the SCF of its sensor (snow
  = 100, no snow = 0), with its rules, its correction of the shadows of the relief (in Landsat and Sentinel-2, the TOA
  reflectance above 1500 m; MODIS needs none, it sees the snow in the shadow as in the sun) and its fixed filters:

  SMOD = day of the first image without snow after the last image with snow of the season

  The season is, unless another one is given, 1 January to 31 August (`season=['01-01', '08-31']`): from 1 January, to
  see the melt-out of the middle mountain (February, March), and until 31 August, so that the first snowfall of autumn
  is not taken for the last one of spring. A pixel without snow in the whole season takes the day of its first clear
  image (the snow had gone before, or there was none); one whose snow does not go in the season has no data. Its metric
  is always `melt` (`metric='melt'`; Melt-out day in QGIS and in the Earth Engine app, which set it themselves).
- **How to read it**: one value per year (or per season of each year). Series and trends, with the annual step
  (`step='annual'`); maps, of a period (`temporal='period'`: the mean of the day of each year) or of each year
  (`temporal='annual'`, with any metric between years). The monthly, 16-day and daily steps make no sense and are
  refused. The trend (Sen's slope) is in days per year: negative, the melt-out comes earlier. A season across the new
  year (`['10-01', '07-31']`) counts the days from the 1 January of its spring (those before are 0 or negative) and
  belongs to the year in which it starts.
- **Beware**:
  - A season without its end (not over yet, or cut by the end of the period) has the day of the snow seen until then: with
    the season from October to August, the period up to 2024-12-31 gave 2024-25 the day 364 in Aigüestortes, and 2023-24 had
    the day 145. It is left out of the trends, the anomalies, the recovery and the comparisons, with a warning.
  - It is the day of an image: it can be up to the days between two clear images after the real melt-out (Sentinel-2,
    5; Landsat, 8 to 16; more with clouds). MODIS, with an image a day, follows it better, but with pixels of 500 m.
  - A late snowfall (May, June) delays the melt-out until that snow goes: that is what it measures.
  - Checked with Sentinel-2 at 315 points of wet meadows (borreguiles) of Sierra Nevada (samples of B. P. Cazorla,
    unpublished), from 2017 to 2025, with the season from 1 March, against the melt-out computed with other rules of
    snow (SCL 11, or NDSI > 0.4 with NIR > 0.11) and other clouds (s2cloudless): the same day in 40 % of the cases,
    within 10 days in 73 %, and about 5 days earlier in the median (an image of Sentinel-2). The correlation is 0.88
    over all the values, 0.80 between the anomalies of each year within each point and 0.97 between the medians of
    the years.
  - The same warnings as the SCF of its sensor: thresholds set in Sierra Nevada and, in Landsat and Sentinel-2, the
    shadow from the SRTM.
- **References**: [Barrou Dumont et al. (2025)](https://doi.org/10.5194/tc-19-2407-2025), the SMOD of 38 years with
  Landsat, SPOT and Sentinel-2 in the Alps and the Pyrenees; [Dietz et al. (2012)](https://doi.org/10.3390/rs4082432),
  the end of the snow with MODIS; [Gascoin et al. (2019)](https://doi.org/10.5194/essd-11-493-2019), the snow of
  Sentinel-2.

```python
# snow melt-out day of each year in the Sierra Nevada National Park, with Sentinel-2
mo.time_series({'wdpa_id': 389011}, 'SMOD', 'Sentinel-2', '2017-01-01', '2025-12-31', step='annual', metric='melt')
# its trend from 1985 to 2025, with Landsat (days per year)
mo.trend_table({'wdpa_id': 389011}, 'SMOD', 'Landsat', '1985-01-01', '2025-12-31', metric='melt')
# map of the mean snow melt-out day of 2017 to 2025
mo.map_layer({'wdpa_id': 389011}, 'SMOD', 'Sentinel-2', '2017-01-01', '2025-12-31', metric='melt')
```

### ET and LE: evapotranspiration and latent heat

- **What they measure**: ET, the water that goes from the soil and the plants to the atmosphere (evaporation and
  transpiration), in kg/m² every 8 days (1 kg/m² is 1 mm of water); LE, the energy spent in it (J/m²/day).
- **In MonitorEO**: the MODIS product MOD16 (500 m, 8-day sums), which estimates it with the Penman-Monteith equation
  from MODIS and weather data ([Mu et al., 2011](https://doi.org/10.1016/j.rse.2011.02.019)): from 2000 its gap-filled
  version, MOD16A2GF.061 ([Running et al., 2021](https://doi.org/10.5067/MODIS/MOD16A2GF.061)), made once a year, up
  to its last image (December of last year), and after it the 8-day product MOD16A2.061
  ([Running et al., 2021](https://doi.org/10.5067/MODIS/MOD16A2.061)), which in Earth Engine begins in 2021. Until
  November 2026 MonitorEO used only MOD16A2.061, so it had no ET nor LE before 2021.
- **How to read it**: each value of ET is the total of the 8 days of its image (5 or 6 in the last one of the year), and
  each value of LE a mean per day; the monthly mean of a series is the mean of those values, not the total of the month.
- **The total of a month or a year** is the metric `sum`, in kg/m² (mm of water) for ET and J/m² for LE. Each image gives
  to a month or a year the days that they share, as if its days were equal, so a month has the total of its own days,
  whatever the images that begin in it, and the 12 months add up to the year. The LE is multiplied by the days of each
  image. There is no sum by day (`step='daily'`): an image is of 8 days.
- **Clouds**: the ET and the LE have no cloud filter, in any metric, because their gaps under the clouds are filled
  already. Until December 2026 MonitorEO removed those filled values: the ET of 2019 in the Picos de Europa National
  Park was 467 mm, and it is 611 mm with all its images. The clouds are more frequent when the ET is low, so the annual
  mean was too high too (by 10 % there, on average from 2001 to 2025).
- **The last year is provisional**: MOD16A2.061 does not have its gaps filled yet. From 2022 to 2025 its annual mean was
  0 to 5 % away from that of MOD16A2GF.061 in the Picos de Europa and in Sierra Bermeja, and that of a month up to 13 %: a
  warning says so.
- **Beware**: it is a model, not a measurement, with a 500 m pixel: its uncertainty grows at fine scales.

### LST: Land Surface Temperature

- **What it measures**: the temperature of the "skin" of the land (soil, canopies, rock, roofs), in °C, from the
  thermal radiation it emits. **It is not the air temperature**: in full sun, bare soil can be many degrees above it
  ([Li et al., 2013](https://doi.org/10.1016/j.rse.2012.12.008)).
- **In MonitorEO**:
  - **MODIS** (MOD11A1 of Terra and MYD11A1 of Aqua, daily, 1 km): the daytime temperature, with the split-window
    algorithm ([Wan and Dozier, 1996](https://doi.org/10.1109/36.508406); [Wan, 2014](https://doi.org/10.1016/j.rse.2013.08.027)).
    Terra passes in the morning and Aqua in the early afternoon: their values are not comparable with each other.
  - **Landsat**: the Collection 2 surface temperature ([Cook et al., 2014](https://doi.org/10.3390/rs61111244)), served
    at 30 m but measured with thermal pixels of 60 to 120 m depending on the satellite.
- **Beware**: there are data only under clear skies, so the series have gaps and lean towards the days without clouds.
  The time of the pass, the slope and the aspect (sunny or shady slopes) change it a lot.
- **Which MODIS pixels are kept** (`clouds` filter, day and night, Terra and Aqua): those whose quality flag (`QC_Day`,
  `QC_Night`) says that the error of the temperature is 1 °C or less: bits 0-1 = 0 (good quality), or bits 0-1 = 1 (other
  quality) with bits 6-7 = 0. The others have no data, **also under a clear sky**.
  - Until package 0.3.170 only the first ones were kept. Over dry, bare land the emissivity is less certain, so the flag is
    almost never 0 even when the temperature is good: in a box around Tabernas (Almería), the summers from 2003 to 2024 had
    data on 7 % of the area (36.6 °C, Terra by day), and now on all of it (40.5 °C). In El Ejido the coverage goes from 39 to 87 %.
    In Ordesa and Picos de Europa nothing changes, and in Sierra Nevada the mean rises 0.5 °C. **Do not mix values computed
    before and after this change.**
  - The new pixels were compared with the good ones on the same day, against Landsat 8 and 9 (same pixel, 7 areas of Spain,
    2014-2024: +0.2 ± 0.1 °C) and against the air temperature of 86 stations (0 to +0.3 °C, by day and at night).
  - The pixels with a stated error of up to 2 °C stay out. They would fill more days, but they more often have clouds and are
    colder: in summer, against Landsat, 1.4 °C in Ordesa and 0.8 °C in Picos de Europa.
  - **Limits**: the 7 areas were chosen, and they differ a lot; Landsat can only check the morning pass of Terra; in the
    driest places almost no pixel is of good quality, so there the comparison rests on a few of them; and nothing here shows
    that the trends are better. In winter, over greenhouses and mountains, there are still few days: look at the coverage.
  - `quality: {"clouds": false}` keeps every value of the product, with its worst ones. The errors of the product are described
    by [Wan (2014)](https://doi.org/10.1016/j.rse.2013.08.027) and [Duan et al. (2019)](https://doi.org/10.1016/j.rse.2019.02.020).
- **Snow**: the LST of MODIS (day and night) leaves out the pixels with snow that day by default, as that of Landsat:
  those where the daily snow product of the same satellite (MOD10A1 of Terra, MYD10A1 of Aqua) has an NDSI_Snow_Cover
  of 35 or more. `quality: {"snow": false}` keeps them (to study the snow itself).
- **Annual trends**: an annual value is the mean of the clear images of the year, which in a mountain are mostly of
  summer; `trend_table` with `deseasonalize: true` gives each month the same weight (see Seasonal trends).
- **The hour of the MODIS images**: the surface warms and cools by several degrees within a few hours, so the LST of two
  years can be compared only if the satellite passes at the same hour. Terra and Aqua no longer have fuel to keep theirs.
  In the summers of the south of the Iberian Peninsula (local solar time, bands `Day_view_time` and `Night_view_time`):

  | | Steady until | Hour until then | Summer of 2026 | False change by day | False change at night |
  |---|---|---|---|---|---|
  | Terra (MOD11A1) | 2021 | 11:00 and 22:00 | 9:15 and 20:20 | cooling | warming |
  | Aqua (MYD11A1) | 2022 | 13:05 and 2:05 | 15:05 and 4:00 | it depends on the place | cooling |

  A trend, a comparison of periods or an anomaly of `LST` or `LST_NIGHT` that goes beyond those years gives a warning in
  every tool. End the period in 2021 (Terra) or 2022 (Aqua), or see the hour of your place and season:
  `time_series(region, collection='MODIS/061/MOD11A1', band='Night_view_time', band_scale=0.1, unit='h', ...)`. No
  correction is applied: it would need the daily cycle of each cover
  ([Julien & Sobrino, 2021](https://doi.org/10.3390/rs13050925); [Wilson et al., 2023](https://doi.org/10.1117/12.2680308)).
  The cloud frequency of MODIS gives a warning of its own: see [CF](#hour-of-the-clouds).
- **The hour of the Landsat images**: Landsat 8 and 9 keep their hour (about 10:11 of local solar time at the equator), but
  Landsat 5 drifted all its life ([Zhang & Roy, 2016](https://doi.org/10.1016/j.rse.2016.08.022)) and Landsat 7 drifts
  since its last manoeuvre in 2017 ([Qiu et al., 2021](https://doi.org/10.1016/j.srs.2021.100026)). At their hour the
  surface is warming, so an earlier image is colder. Minutes before Landsat 8 (medians of 18 places, from 65° N to 45° S, measured
  with MonitorEO in December 2026; the places differ by some 5 minutes; below 0, after it):

  | | 1984–1994 | 1995 | 1996 | 1997 | 1998–2003 | 2004–2011 | 2012–2019 | 2020 | 2021 | 2022 | 2023 |
  |---|---|---|---|---|---|---|---|---|---|---|---|
  | Landsat 5 | 29–42 | 54 | 46 | 29 | 20–24 | 7–18 | – | – | – | – | – |
  | Landsat 7 | – | – | – | – | 7–12 | 6–11 | −3 to 11 | 29 | 57 | 92 | 129 |

  A trend, a comparison of periods or the anomalies of the `LST` of Landsat warn when the mean hours of two periods differ by
  15 minutes or more, when the hours of a period move by as many along its linear trend, or when two of its years differ by 25
  (all three are conventions). How much it weighs: in
  the summers of 2020 to 2023, in which both satellites saw the same places at different hours, the LST of Landsat 7 was below
  that of Landsat 8 by 4.4 to 10.2 °C in Tabernas (Almería) and by 1.7 to 6.6 °C in the greenhouses of El Ejido. With the summers of
  2014 to 2023 that is about 5 and 3 °C an hour, a rough figure: also in 2014 to 2018, at almost the same hour, both satellites
  differed by up to 2.6 °C in Tabernas. So the 36 minutes between 1985–1994 and 2015–2024 may explain some 2 to 3 of
  the 5.2 °C that the summers of Tabernas seem to have warmed. The rest is not proven warming either: the sensors are different ones,
  and there are only images with clear sky. No correction is applied, as it depends on the cover, the season and the
  weather. What to do:
  - compare the change with that of a nearby control area **of the same land cover**: both had the same hours, so the
    difference between their changes loses most of the bias. With another cover (greenhouses against bare soil) it does not,
    because each one warms at its own pace;
  - or use only the years from 2013, with Landsat 8 and 9 alone: a short series, but without this bias. **Beginning in 2000 is not
    enough**: until 2024 the hours still move some 21 minutes, almost as fast as from 1997.

  The effect of the drift on the trends of the LST of Landsat is described by
  [Gök et al. (2024)](https://doi.org/10.5194/tc-18-5259-2024).

- **At night** (`LST_NIGHT`): the land surface temperature of the night, to see the cold air that pools in valleys
  and hollows (inversions) and the cold refuges of the mountains:
  - sensor `Modis`: MOD11A1 (Terra, about 22:00 local solar time until 2021) and MYD11A1 (Aqua, about 2:00 until
    2022; then other hours: see **The hour of the MODIS images**, above), band `LST_Night_1km`, 1 km, since
    2000, with the quality filter of **Which MODIS pixels are kept**, above (its band `QC_Night`);
  - sensor `ECOSTRESS`: ECO_L2T_LSTE v002 (`NASA/ECOSTRESS/L2T_LSTE/V2`, [Hook & Hulley, 2022](https://doi.org/10.5067/ECOSTRESS/ECO_L2T_LSTE.002);
    [Hulley et al., 2022](https://doi.org/10.1109/TGRS.2021.3079879)), 70 m, since 2018-07-09, from the International
    Space Station, which passes over a place at a different hour each time: only its images between 22 h and 4 h of
    local solar time (the hour of the image plus the longitude of the centre of its tile / 15), night all the year in
    the mid latitudes, without clouds nor water (its bands `cloud` and `water`). Its images of the day are too few for
    series (in Sierra Nevada, 2 to 8 a year), so it has no day LST. A few nights a month: monthly or annual steps.

### ALBEDO

- **What it measures**: the fraction of the solar radiation that the surface reflects, from 0 (it absorbs it all) to 1
  (it reflects it all): fresh snow is above 0.8 and a dark forest is around 0.1. Less albedo is more energy absorbed,
  for example when snow melts or after a fire.
- **In MonitorEO**:
  - **MODIS** (MCD43A3, 500 m): the mean of the shortwave albedo with direct light (*black-sky*) and with diffuse light
    (*white-sky*), from a model of how the surface reflects in each direction
    ([Schaaf et al., 2002](https://doi.org/10.1016/S0034-4257(02)00091-3)). It keeps the full inversions (quality 0) and
    the magnitude inversions (quality 1, with too few clear observations for the full model), which are those over
    snow and in cloudy winters: with only the first, the albedo of snow was almost missing (until package 0.3.98).
  - **Landsat**: the conversion of the bands to shortwave albedo of [Liang (2001)](https://doi.org/10.1016/S0034-4257(00)00205-4).
  - **Sentinel-2** (20 m): the conversion of [Bonafoni and Sekertekin
    (2020)](https://doi.org/10.1109/LGRS.2020.2967085), 0.2266·B2 + 0.1236·B3 + 0.1573·B4 + 0.3417·B8 + 0.1170·B11 +
    0.0338·B12 (surface reflectance): each weight is the share of the solar radiation at the surface that falls in the
    wavelength interval of its band. Its pixel is 20 m because B11 and B12 are 20 m bands. Before version 0.3.67 of the
    QGIS plugin and the Earth Engine app (0.3.77 of the package) it used weights without a reference, mostly of the
    visible and red-edge bands, which gave less albedo to vegetation: do not compare values from before and after.
- **Beware**: those of Landsat and Sentinel-2 assume that the surface reflects equally in all directions, and on slopes
  the illumination changes the value.
- **Do not mix the albedo of different sensors**, nor join their series. Means of the years with data
  of both between 2000 and 2026 (26 summers, June to August, and 23 or 24 periods of November and December), in two municipalities of
  Almería (Spain) with MonitorEO:

  | Municipality | Landsat, summer | MODIS, summer | Landsat, Nov–Dec | MODIS, Nov–Dec |
  |---|---|---|---|---|
  | El Ejido (mostly greenhouses) | 0.332 | 0.242 | 0.218 | 0.235 |
  | Tabernas (mostly semi-desert) | 0.160 | 0.151 | 0.126 | 0.133 |

  The big difference is that of the greenhouses in summer, and it does not come from seeing different pixels: in the summer of 2020,
  on the pixels that both see, it was 0.33 and 0.25. Their trends differ too: in El Ejido, Landsat has no trend (−0.0002
  per year; p = 0.72) and MODIS falls by 0.0006 per year (p = 0.02). A part of that disagreement comes from the aerosols filter,
  which only Landsat 8 and 9 have: without it, Landsat tends to fall too (−0.0008 per year; p = 0.05). That makes neither series the
  true one: give both, say the sensor and the filters, and do not conclude from one alone. The cause of the difference in level
  is not tested here; a candidate is that MODIS models how the surface reflects in each direction, and Landsat takes for albedo
  what it reflects towards the satellite.
- **With greenhouses, the season decides what you measure.** In the Campo de Dalías the farmers usually whitewash the roofs with
  slaked lime in summer and remove it at the end of August, and the albedo of the area goes from 0.35 in summer to 0.20 in winter
  ([Campra et al., 2008](https://doi.org/10.1029/2008JD009912), with the conversion of Liang on the reflectances of MODIS, 2001–2005, only
  in the plain of the greenhouses). The albedo product of MODIS, that of MonitorEO, hardly changes with the season in the table above,
  and why is not known here. A change of the summer albedo can come from
  the dates or the practice of the whitewashing, not from the area of greenhouses. In El Ejido, the MODIS of November and December
  rises (0.0020 per year; p = 0.02 with the autocorrelation) while that of the summer falls. Choose a season that does not cross
  the end of August, always compare the same one, and say which one it is.
- **The aerosols filter leaves gaps in the map.** In the summer of 2026, 3.3 % of El Ejido has no data with the filters, and 1.0 %
  without that of the aerosols. The pixels that it removes altogether are not the brightest ones there: their mean albedo is 0.15,
  against 0.32 of the rest (by WorldCover, grass, water, built-up area and bare soil, mostly by the coast and the town). Compare the
  result with `--no-aerosols` ([Per-pixel filters](#per-pixel-filters)), but without the filter it is not always better: over plastic
  greenhouses, the reflectance of Landsat 8 was farther off where its band marks high aerosol
  ([Aguilar et al., 2020](https://doi.org/10.3390/rs12122015)).
- **Colours**: from dark blue (low) to yellow (high), the ramp *cividis*
  ([Nuñez et al., 2018](https://doi.org/10.1371/journal.pone.0199239)), which reads the same without telling red from green and does not
  end in white. More albedo is neither better nor worse, so its changes go from purple (less) to orange (more).

### ARSL: Aerosol Optical Depth

- **What it measures**: how much the particles suspended in the atmosphere (dust, smoke, pollution, sea salt) dim the
  light, at 550 nm and without units: low values, clean atmosphere; high ones, episodes of dust or smoke from fires.
- **In MonitorEO**: `Optical_Depth_055` of the MODIS product MCD19A2, from the MAIAC algorithm (1 km, at each pass of
  Terra and Aqua) ([Lyapustin et al., 2018](https://doi.org/10.5194/amt-11-5741-2018)).
- **Beware**: it is the column of the whole atmosphere, not the air quality at ground level, and there are no data
  under clouds.
- **Episodes of dense dust or smoke may be missing.** The cloud mask of MAIAC can take them for cloud: the contrast of
  brightness of a plume competes with that of a cloud, and the specific test of dust is applied only in the regions where
  it is common ([Lyapustin et al., 2018](https://doi.org/10.5194/amt-11-5741-2018)); in fires, part of the clear pixels
  of smoke are discarded this way ([Ye et al., 2022](https://doi.org/10.3390/rs14236113)). On 15 and 16 March 2022, with
  the great dust outbreak over the Iberian Peninsula, there are no data at all around Sierra Nevada (there may have been
  clouds too). The data are not missing at random, so the mean and the maximum can be **lower** than the real ones.
  MonitorEO **warns**, in the series, the days of the year, the anomalies and the trends, of the steps with images that
  have no data, or data on few pixels (less than half of those of the best step of the series: the sea never has data). The
  maps and the statistics of a period do not warn: look at the daily series first.
- **The coverage of a month does not say it all**: in March 2022, 90 % of the pixels of that area have some data in the
  month, although the days of the dust are missing. To look for episodes, use the step `daily`.
- **A complement**: the dust of the reanalysis MERRA-2, `NASA/GSFC/MERRA/aer/2`, band `DUEXTTAU` (optical thickness of
  the dust at 550 nm, without units, hourly since 1980 and without gaps because of clouds), as
  [Earth Engine data by its ID](#earth-engine-data-by-its-id). Its pixels are of 0.5° × 0.625° (about 55 km): it tells
  **which days** there was dust over a district, not where. It is not fully independent, because it assimilates, among
  others, aerosols of MODIS ([Randles et al., 2017](https://doi.org/10.1175/JCLI-D-16-0609.1);
  [GMAO, 2015](https://doi.org/10.5067/KLICLTZ8EM9D)). In the command line:

  ```bash
  monitoreo series --collection NASA/GSFC/MERRA/aer/2 --band DUEXTTAU --region '{"bbox": [-3.8, 36.95, -3.0, 37.35]}' \
    --start 2022-03-08 --end 2022-03-24 --step daily
  ```

- **Each pass, once.** In some months (May to December 2003, January to April 2008, January to June 2022 and August 2023,
  and a few tiles of April 2003 and February 2004) the Earth Engine collection has two productions of the same images.
  MonitorEO uses only the newest one of each day and tile, and `n_images` counts only the tiles of the region. Until the
  package 0.3.164 both went in: the mean of March 2022 in that area was 0.088 and is now 0.094.
- **Colours**: more aerosol is neither better nor worse, so its changes go from purple (less) to orange (more), not from
  red to green.

### NBR and RBR: fires

The NBR, (NIR − SWIR2) / (NIR + SWIR2), falls sharply after a fire: burnt vegetation reflects less near infrared and
more shortwave infrared. Its difference between before and after the fire (dNBR), the RBR and the RdNBR measure the
severity: see [Burn severity](#burn-severity-dnbr) and, for the RdNBR, [the next section](#rdnbr-relative-dnbr-fires).

### RdNBR: relative dNBR (fires)

- **What it measures**: the severity of a fire **relative to the vegetation there was before**, that is, which part
  of it the fire killed, not how much. The dNBR measures an absolute change: a fire that kills a whole sparse shrubland
  gives a lower dNBR than one that kills half of a dense forest, so with the same thresholds the first one comes out as
  low or moderate severity. The RdNBR divides the dNBR by the square root of the NBR before, so that killing all the
  vegetation gives high severity whether there was little or much of it. That is why it works better in
  **heterogeneous landscapes** (forest, shrubland and grassland in the same fire) and lets one **compare fires** of
  different places and years with the same thresholds
  ([Miller and Thode, 2007](https://doi.org/10.1016/j.rse.2006.12.006)). In the article, its classes were more accurate
  than those of the dNBR for high severity, about the same for moderate and somewhat less for unchanged and low, with a
  similar overall accuracy (59.9 % with the RdNBR and 58.7 % with the dNBR). The dNBR says how much vegetation died;
  the RdNBR, which proportion of what there was: the authors propose using both.
- **Formula** (Miller and Thode, 2007):

  RdNBR = dNBR / √|NBR before|, with dNBR = NBR before − NBR after

  The NBR, (NIR − SWIR2) / (NIR + SWIR2), of each period is the metric (`metric`, the median by default) of its images
  with the per-pixel filters. |NBR before| is at least 0.001, as in
  [Howe et al. (2022)](https://doi.org/10.3390/rs14205249), so as not to divide by zero where the NBR before is 0.
- **In MonitorEO**: the variable `RdNBR`, with the NBR of:
  - **Sentinel-2** (since 28-3-2017): bands B8A and B12, 20 m, as the dNBR and the RBR (see
    [The NBR of Sentinel-2](#the-nbr-of-sentinel-2-b8a-and-b12)). Howe et al. (2022) compared the RdNBR of Sentinel-2,
    with B8, and that of Landsat 8 in western North America, and the thresholds of their classes came out close to
    those of the article.
  - **Landsat** (since 1984; Landsat 5, 7 until May 2003, 8 and 9): NIR and SWIR2, 30 m (bands 4 and 7 of the Landsat
    TM of the article).
  - **MODIS** (sensor `Modis`, 500 m): bands 2 (NIR, 841-876 nm) and 7 (SWIR, 2105-2155 nm) of the daily surface
    reflectance of Terra (`MODIS/061/MOD09GA`, since 24-2-2000, the default) or of Aqua (`MODIS/061/MYD09GA`, since
    4-7-2002, with `collection`), the MODIS NBR of
    [Veraverbeke et al. (2010)](https://doi.org/10.1016/j.rse.2010.05.029), with the per-pixel filters of its band
    `state_1km` (clouds and their shadows, water, snow and aerosols).

  It compares two periods, so only `burn_severity` with `index="RdNBR"` computes it (see
  [RdNBR in the burn severity](#rdnbr-relative-dnbr-miller-and-thode-2007)): the time series, maps and trends of one
  period refuse it, as they do the RBR.
- **How to read it**: it has no units and no fixed limits. Positive, less vegetation than before (burned); around 0,
  no change; negative, more vegetation than before (regrowth). In the Earth Engine app, the layer of the continuous
  RdNBR goes from −1.2 to 1.2, from green (regrowth) to red (burned). Its **severity classes** are those of the article (its Table 4): the RdNBR
  that its regression on the severity measured in the field (CBI, from 0 to 3) in 741 plots of 14 fires predicts at the
  limits of the CBI classes. The article multiplies the NBR by 1000; MonitorEO does not, so its thresholds are those
  of the article divided by 1000:

| Class | CBI measured in the field | RdNBR in MonitorEO | RdNBR in the article (× 1000) | Color |
|---|---|---|---|---|
| Unchanged | 0 to 0.1 | < 0.069 | < 69 | `#0ae042` |
| Low severity | 0.1 to 1.24 | 0.069 to 0.316 | 69 to 315 | `#fff70b` |
| Moderate severity | 1.25 to 2.24 | 0.316 to 0.641 | 316 to 640 | `#ff641b` |
| High severity | 2.25 to 3 | ≥ 0.641 | ≥ 641 | `#a41fd6` |

  The article draws its classes in grey; MonitorEO uses the UN-SPIDER colours of the dNBR classes of the same name
  (unburned, low, moderate-high and high severity), so that the maps of both indices read alike. A pixel **has
  changed** (low to high severity) with an RdNBR ≥ 0.069.
- **Beware**:
  - **"Unchanged" is not "unburned"**: one year after the fire, the area was indistinguishable from before, which
    does not always mean that it did not burn (Table 2 of the article): a surface fire of very low severity whose
    vegetation has already recovered can end up in this class.
  - **The classes were calibrated** with Landsat TM (30 m) and field plots of 14 fires (2002 to 2004) of the Sierra
    Nevada of California, mostly in conifer and live oak forests (also pinyon pine and sagebrush), with the CBI measured in the field one year after the
    fire (the **extended assessment**). To use them, the **period after** must be **one year after the fire, in the
    same time of the year as the period before** (fire in August 2023: before, May to August 2023; after, May to
    August 2024). With a period right after the fire (initial assessment), or in other ecosystems and with other
    sensors, the thresholds can be different: check the classes against field data.
  - **With MODIS (500 m), the classes are approximate**: a pixel of 500 m mixes burned and unburned land, so its
    RdNBR is less extreme, the hectares of each class are approximate and small fires are missed. It is useful for
    large fires, or where clouds leave few Landsat or Sentinel-2 images (MODIS gives one every day).
  - Where there was **little vegetation before** (NBR before close to 0: rock, bare soil), a small dNBR gives a
    large RdNBR. The article itself warns of this effect: look at it with care in those areas.
- **Differences with the article**, as in the dNBR and the RBR of MonitorEO:
  - on the scale of the dNBR, **without the factor 1000** (an RdNBR of 0.641 here is 641 there);
  - **without the offset** of the article, the mean dNBR of an unburned area outside the fire, which it subtracts to
    correct the differences of rainfall between years;
  - |NBR before| of at least 0.001 (Howe et al., 2022);
  - each period is the metric (the median) of its images, not a single image of each date as in the article;
  - each pixel is classified on its own, while the article averaged 3×3 Landsat pixels (90 m, the size of its field
    plots) before fitting its thresholds, so the maps of MonitorEO are noisier at the edges of the classes.
- **References**:
  - Miller, J. D., & Thode, A. E. (2007). Quantifying burn severity in a heterogeneous landscape with a relative
    version of the delta Normalized Burn Ratio (dNBR). *Remote Sensing of Environment*, 109(1), 66–80.
    https://doi.org/10.1016/j.rse.2006.12.006
  - Howe, A. A., Parks, S. A., Harvey, B. J., Saberi, S. J., Lutz, J. A., & Yocom, L. L. (2022). Comparing Sentinel-2
    and Landsat 8 for burn severity mapping in Western North America. *Remote Sensing*, 14(20), 5249.
    https://doi.org/10.3390/rs14205249
  - Veraverbeke, S., Lhermitte, S., Verstraeten, W. W., & Goossens, R. (2010). The temporal dimension of differenced
    Normalized Burn Ratio (dNBR) fire/burn severity studies: The case of the large 2007 Peloponnese wildfires in
    Greece. *Remote Sensing of Environment*, 114(11), 2548–2563. https://doi.org/10.1016/j.rse.2010.05.029 (the NBR of
    MODIS)

### BURNDATE: burn date

- **What it measures**: when each pixel burned: the day of the year (1 = 1 January) of the first detection of the burn,
  from a monthly burned area product, band `BurnDate`.
- **In MonitorEO**: sensor `Modis`, with two collections: MODIS MCD64A1 v6.1 (Terra and Aqua, 500 m, since November
  2000; [Giglio et al., 2018](https://doi.org/10.1016/j.rse.2018.08.005)), the first one, or
  `collection='ESA/CCI/FireCCI/5_1'`, FireCCI51 of the Fire_cci project of the ESA Climate Change Initiative (MODIS
  Terra at 250 m, 2001-2020; [Lizundia-Loiola et al., 2020](https://doi.org/10.1016/j.rse.2019.111493)). Only the
  burned pixels have a value: the unburned ones (0) and the flags (not observed, not burnable, water) have no data.
- **Its only metric is `min`**: the first day the pixel burned in the period. Give a period within one year (a year, a
  season): the day of the year is of its own year, and a pixel can burn again another year. A map shows the burned area
  coloured by its date; a monthly series, the mean day of the burned pixels of each month (no value where nothing
  burned).
- **How to read it**: the fire of Sierra Bermeja (Málaga), which began on 8 September 2021 (day 251), gives a median
  day of 253 in MCD64A1; that of Coín and Mijas of 30 August 2012 (day 243), 244 in MCD64A1 and 248 in FireCCI51.
- **Beware**: the day has an uncertainty of some days (the product gives it, but MonitorEO does not use it), and small
  fires (a few pixels of 250 or 500 m) may be missed. For the severity of a fire, the burn severity (dNBR, RBR, RdNBR).

### ELEVATION and SLOPE: elevation and slope

The aspect of the same DEM, `ASPECT`, has a section of its own: [ASPECT: aspect](#aspect-aspect).

The elevation (m) and the slope (degrees: 0 is flat and 90, vertical) of the digital elevation model **Copernicus DEM
GLO-30** (`COPERNICUS/DEM/GLO30_2024_1`), made with the radar of the TanDEM-X satellites between 2011 and 2015, with
30 m pixels. The slope is that of `ee.Terrain.slope`; on pixels more than twice as big as those of the data, it is the
mean of the slopes of their 30 m pixels.

- Sensor `Copernicus`. They are **fixed layers, without dates**: they have a map, a GeoTIFF and statistics of the region, but
  no time series, trends or comparison of periods. `start` and `end` are not needed, and the period, the metric and the
  pixel filters do not apply. In the Earth Engine app and in QGIS those options are greyed out.
- **Beware**: it is a surface model, so it gives the height of the tree canopy and of the buildings, not that of the
  ground. In Spain, the MDT of the IGN (LiDAR) gives that of the terrain, but it is not in the Earth Engine catalog.

```python
# Elevation and slope of the Sierra Nevada National Park
mo.region_stats({'wdpa_id': 389011}, 'ELEVATION', 'Copernicus')     # mean, std, CV, minimum, percentiles and maximum
mo.download_image({'wdpa_id': 389011}, 'SLOPE', 'Copernicus', path='slope.tif')
```

### ASPECT: aspect

The direction that each slope faces, in degrees clockwise from the north (0 and 360 north, 90 east, 180 south, 270
west), of the same Copernicus DEM GLO-30 (30 m), from `ee.Terrain.aspect` (the gradient of the four neighbours of each
pixel, [Zevenbergen and Thorne, 1987](https://doi.org/10.1002/esp.3290120107)).

- Sensor `Copernicus`; a **fixed layer, without dates**, like the elevation and the slope.
- The **flat pixels** (slope 0: lakes, the sea, some plains) have no aspect, so no data.
- It is an angle: 359 and 1 are both north. As a condition of **only the pixels where** (`where`), a `min` greater
  than the `max` goes across the north: `{'variable': 'ASPECT', 'sensor': 'Copernicus', 'min': 315, 'max': 45}` keeps
  the slopes that face north; `min` 135 and `max` 225, those that face south.
- On pixels more than twice as big as those of the data (e.g. 1 km), the **circular mean** of its 30 m pixels (the
  angle of the mean of their sines and cosines), not their mean: the mean of 350 and 10 is 0, not 180.
- **Beware**: the statistics over a region (mean, percentiles) are those of the numbers, not circular: to compare the
  north and south faces, filter the region with `where` (or make zones of it) instead of averaging the aspect.

```python
# The NDVI of summer of the north faces of the Sierra Nevada National Park
north = [{'variable': 'ASPECT', 'sensor': 'Copernicus', 'min': 315, 'max': 45}]
mo.region_stats({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2022-06-01', '2022-08-31', where=north)
```

### TWI: topographic wetness index

- **What it measures**: how wet the soil tends to be because of the relief alone
  ([Beven & Kirkby, 1979](https://doi.org/10.1080/02626667909491834)): high in the valley bottoms and flats, where the
  water of the slopes above converges, and low on the ridges and steep slopes. It is the position of each pixel in the
  relief, not the moisture of a date (for that, the soil moisture of TerraClimate, `SOILM`, or the LSWI).
- **In MonitorEO**: `TWI = ln(a / tan β)` of **MERIT Hydro** v1.0.1 (`MERIT/Hydro/v1_0_1`,
  [Yamazaki et al., 2019](https://doi.org/10.1029/2019WR024873)), the hydrography of the MERIT DEM at 3 arc-seconds
  (some 90 m):
  - `a` is the upstream drainage area of each pixel (the band `upa`, from the single flow directions, D8, of MERIT
    Hydro) per metre of contour: at least the area of the pixel itself, divided by the square root of its area
    ([Marthews et al., 2015](https://doi.org/10.5194/hess-19-91-2015));
  - `β` is the slope of the hydrologically adjusted elevation (the band `elv`), with `ee.Terrain.slope`, like the
    [slope](#elevation-and-slope-elevation-and-slope)
    ([Zevenbergen & Thorne, 1987](https://doi.org/10.1002/esp.3290120107)), and `tan β` is at least 0.001 on the flats,
    so as not to divide by zero (Marthews et al., 2015);
  - it is computed on the grid of MERIT Hydro; on pixels more than twice as big, it is the mean of the TWI of their
    90 m pixels (the mean of the logarithms, not the logarithm of the mean).
- **How to read it**: it has no unit; it goes from about 3.5 to 30, and most land is between 5 and 15. Rivers and lakes
  are kept and give the highest values. D8 sends all the water of a pixel to a single neighbour, so it gives lower
  values on the hillslopes than the indices of multiple flow directions: compare the TWI with that of this same method.
  With pixels of 90 m, it describes hillslopes and valleys, not a plot.
- Sensor `MERIT Hydro`. It is a **fixed layer, without dates**, like the elevation: map, GeoTIFF and statistics of the
  region, and also conditions of `where` (only the wet valley bottoms: `{'variable': 'TWI', 'sensor': 'MERIT Hydro',
  'min': 10}`) and bands of the [gradients](#gradients-elevation-bands-and-profiles), but no time series, trends or
  comparison of periods. `start` and `end` are not needed, and the period, the metric and the pixel filters do not
  apply.
- **Licence**: MERIT Hydro is licensed under CC BY-NC 4.0 or ODbL 1.0; the credits of the results say so.

```python
# The topographic wetness index of the Sierra Nevada National Park, and the NDVI only in its wet valley bottoms
mo.region_stats({'wdpa_id': 389011}, 'TWI', 'MERIT Hydro')
mo.map_layer({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31',
             where=[{'variable': 'TWI', 'sensor': 'MERIT Hydro', 'min': 10}])
```

- **References**:
  - Beven, K. J., & Kirkby, M. J. (1979). A physically based, variable contributing area model of basin hydrology.
    *Hydrological Sciences Bulletin*, 24(1), 43–69. https://doi.org/10.1080/02626667909491834
  - Marthews, T. R., Dadson, S. J., Lehner, B., Abele, S., & Gedney, N. (2015). High-resolution global topographic
    index values for use in large-scale hydrological modelling. *Hydrology and Earth System Sciences*, 19(1), 91–104.
    https://doi.org/10.5194/hess-19-91-2015
  - Yamazaki, D., Ikeshima, D., Sosa, J., Bates, P. D., Allen, G. H., & Pavelsky, T. M. (2019). MERIT Hydro: A
    high-resolution global hydrography map based on latest topography dataset. *Water Resources Research*, 55(6),
    5053–5073. https://doi.org/10.1029/2019WR024873
  - Zevenbergen, L. W., & Thorne, C. R. (1987). Quantitative analysis of land surface topography. *Earth Surface
    Processes and Landforms*, 12(1), 47–56. https://doi.org/10.1002/esp.3290120107


### CANOPY_HEIGHT and TREE_COVER: canopy height and tree cover

- **What they measure**: the structure of the forest canopy, as fixed layers, without dates (like the elevation):
  - `CANOPY_HEIGHT` (sensor `ETH`): the height of the top of the canopy in 2020, in metres, at 10 m, of ETH Zurich
    ([Lang et al., 2023](https://doi.org/10.1038/s41559-023-02206-6)): a deep learning model estimates it from the
    Sentinel-2 images of 2020, trained with the canopy heights of the GEDI lidar (an image of the GEE Community
    Catalog, `users/nlang/ETH_GlobalCanopyHeight_2020_10m_v1`; its standard deviation is
    `users/nlang/ETH_GlobalCanopyHeightSD_2020_10m_v1`). It is an estimate, not a measurement: its errors grow with the
    height of the trees and on steep slopes, and the gaps smaller than its pixel are not seen.
  - `TREE_COVER` (sensor `Hansen`): the % of each 30 m pixel covered by the canopy of the vegetation taller than 5 m in
    2000, from Landsat, of the Global Forest Change v1.13 (2000-2025)
    ([Hansen et al., 2013](https://doi.org/10.1126/science.1244693); band `treecover2000` of
    `UMD/hansen/global_forest_change_2025_v1_13`). It is the cover of 2000: the losses since then are its band
    `lossyear` (1 to 25 for 2001 to 2025), which can be computed with `image` and `band`.
- **How to use them**: maps, GeoTIFFs and statistics of a region; zones of `region_stats` (e.g. the NDVI trend by
  classes of tree cover) and conditions of `where` (only the forest: `{'variable': 'TREE_COVER', 'sensor': 'Hansen',
  'min': 50}`; only the tall stands: `{'variable': 'CANOPY_HEIGHT', 'sensor': 'ETH', 'min': 10}`). No time series,
  trends or comparison of periods; `start` and `end` are not needed, and the period, the metric and the pixel filters
  do not apply. On pixels more than twice as big as those of the data, the mean of their pixels.
- **Licence**: both are CC BY 4.0; the credits of the results say so.

```python
# The canopy height of the Sierra de las Nieves National Park, and the NDVI only where the tree cover passed 50 %
mo.region_stats({'wdpa_id': 555700945}, 'CANOPY_HEIGHT', 'ETH')
mo.map_layer({'wdpa_id': 555700945}, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31',
             where=[{'variable': 'TREE_COVER', 'sensor': 'Hansen', 'min': 50}])
```

- **References**:
  - Lang, N., Jetz, W., Schindler, K., & Wegner, J. D. (2023). A high-resolution canopy height model of the Earth.
    *Nature Ecology & Evolution*, 7(11), 1778–1789. https://doi.org/10.1038/s41559-023-02206-6
  - Hansen, M. C., Potapov, P. V., Moore, R., Hancher, M., Turubanova, S. A., Tyukavina, A., et al. (2013).
    High-resolution global maps of 21st-century forest cover change. *Science*, 342(6160), 850–853.
    https://doi.org/10.1126/science.1244693
### CF: cloud frequency

- **What it measures**: how often there are clouds over each pixel: of all the times the satellite saw it in the period,
  the percentage in which it had clouds, from 0 to 100 %. It is a variable of the habitat: clouds reduce radiation and
  evaporation and bring water (fog), and their frequency explains the distribution of cloud forests and of many species
  ([Wilson and Jetz, 2016](https://doi.org/10.1371/journal.pbio.1002415)).
- **In MonitorEO**: each image is 100 where its cloud flags say cloud and 0 where they say clear, and the frequency is
  their **mean** (its only metric). MODIS (`MOD09GA` of Terra and `MYD09GA` of Aqua, daily, 1 km): bits 0-1 of
  `state_1km` cloudy or mixed, as Wilson and Jetz. Sentinel-2: Cloud Score+ below 0.6 (the threshold of the cloud filter
  of MonitorEO). Landsat: `QA_PIXEL` cloud or medium or high cloud confidence. Cloud shadows do not count. It has no
  pixel filters: clouds are what it measures.
- **How to read it**: MODIS, which passes every day (Terra in the morning, Aqua in the afternoon), gives the climate of
  clouds; Sentinel-2 and Landsat, every 5 to 16 days, only the cloudiness at the time they pass.
- <a id="hour-of-the-clouds"></a>**The hour of Terra and Aqua**: clouds have a daily cycle, so their frequency at 9 h is not that at
  11 h. Terra passes earlier each year since 2022, and Aqua later since 2023 (see [The hour of the MODIS images](#lst-land-surface-temperature)).
  The drift of other satellites has given false trends of the clouds
  ([Devasthale et al., 2012](https://doi.org/10.5194/amt-5-267-2012); [Norris and Evan, 2015](https://doi.org/10.1175/JTECH-D-14-00058.1)),
  and that of Aqua already does with another property of the clouds, the number of their droplets, probably because the sun and the
  view have other angles at its new hour ([Liu et al., 2026](https://doi.org/10.1029/2025GL120318)). So a trend, a comparison of periods or the anomalies of the CF of MODIS that go beyond 2021 (Terra)
  or 2022 (Aqua) give a warning in every tool.
  - **The direction of the false change depends on the place.** From June to September of 2003–2021, when both kept their
    hour, Aqua (about 13 h) saw 15 points fewer clouds than Terra (about 11 h) on the coast of Lima, 7 more in Sierra
    Nevada, 9 more around Manaus and the same (less than 1 point) in La Gomera and Doñana. An equal CF at those two hours does not say that it is
    also equal at 9 or at 15 h.
  - **What to do**: end the period in 2021 (Terra) or 2022 (Aqua) and compare both satellites. A change that is only in the later
    years, or only in one of them, is not proof of a change of the climate. No correction is applied.
  - **Example**: Sierra Nevada (36.90–37.25° N, 3.60–2.60° W), June to September. In the years that kept their hour both satellites
    agree: the CF falls by 0.19 points a year with Terra (2001–2021, p = 0.24) and by 0.17 with Aqua (2003–2022, p = 0.35), neither
    significant. Until 2026 they no longer do: Terra falls by 0.20 (p = 0.03; 0.06 if each year depends on the one before) and Aqua by
    0.05 (p = 0.75). In 2026 Aqua saw 15.9 points more than Terra, the widest gap of the 24 years (1.3 to 12.0 in 2003–2021).
    This suits the change of hour, but does not prove it: five more years also lower a p-value by themselves.
- **Colours**: more clouds are neither better nor worse, so the changes of the CF go from purple (less) to orange (more), not from red
  to green.

### Climate: precipitation, temperature and water balance

They are not satellite images but climate models and interpolations, with pixels of 1 to 11 km: the climate of a
region, not of a plot. They have no pixel filters.

- **ERA5-Land** (`ERA5-Land`): ECMWF reanalysis at 0.1° (some 11 km), monthly from 1950 to a few months ago
  ([Muñoz-Sabater et al., 2021](https://doi.org/10.5194/essd-13-4349-2021)): `PRECIP` (mm of each month) and `TMEAN`,
  `TMIN` and `TMAX` (°C of the air at 2 m).
- **TerraClimate** (`TerraClimate`): monthly climate and water balance at some 4.6 km, 1958-2024
  ([Abatzoglou et al., 2018](https://doi.org/10.1038/sdata.2017.191)): `PRECIP`, `TMIN`, `TMAX`, `PET` (reference
  evapotranspiration), `AET` (actual), `CWD` (climatic water deficit, PET - AET), `SOILM` (soil moisture, mm) and `VPD`
  (vapour pressure deficit, kPa).
- **CHIRPS v3** (`CHIRPS`): daily precipitation at 0.05° (some 5.5 km) since 1981, from satellite and rain gauges, only
  between 60°S and 60°N ([Funk et al., 2015](https://doi.org/10.1038/sdata.2015.66)).
- **Totals**: the precipitation of a year is the metric `sum` of its images (`step='annual', metric='sum'`); in a map,
  the mean of the annual totals is `temporal='annual', metric='sum', interannual='mean'`. A sum of monthly or daily
  values is a total, so its unit is `mm` (not `mm/month`).
- **Incomplete sums**: when the data start or end inside a year (or season, or month), or it is not over yet, its sum has
  only a part of its days and looks like a dry one: a warning names it, and the trends, the comparisons of periods,
  the standardized anomalies and the recovery leave it out. With TerraClimate, which ends in December 2024, the sum of October 2024 to May 2025 has 3 of its 8 months.
  The same with the first and the last season, month or 16 days when the period starts or ends inside them (not with one
  image a year, nor when only the end of the month of a monthly image is missing: its value is whole): the warning
  says which day to start or end it on.
  The [snow cover days](#scd-snow-cover-days) follow the same rule.
- <a id="incomplete-years"></a>**Incomplete years**: without a season, a period that ends on 31 March makes a "year" of January to March. It is another
  season, not another climate: in Aigüestortes the mean air temperature of 2025 until March is -2.0 °C, and that of the whole year
  5.0 °C. That year, and one that is not over, is left out of the trends, the anomalies, the recovery, the changes of LandTrendr and the
  comparisons by years **in every metric**, also in the means (temperature, NDVI, SCF), with a warning. A sum or the snow cover days do
  not allow a day less; a mean keeps the year without fewer than 5 of its days, as in the monthly means of WMO
  ([WMO-No. 1203](https://www.ncei.noaa.gov/pub/data/normals/WMO/Guidelines%20for%20the%20Calculation%20of%20Climate%20Normals.WMO%20No1203_en.pdf), 4.4.1; a year
  without one of its months has no value either, 4.3.3). The first year of the data (MODIS starts in February 2000) has the rule of [the
  gaps](#the-gaps-inside-a-collection): a mean keeps it with 80 % of its days or more. A single year does not change: its days are
  chosen on purpose. To use the months of this year that there are, give a season with those months, which compares the same ones of each year.
  In a **time series** the value stays, marked: the charts draw it as a **hollow diamond** (or a hollow bar) with a note
  that says not to compare it, and its row of the CSV has `partial` 1 (the column is there only if a step has it; the CSV exported to Google Drive does not have it: its warning names
  the steps). E.g.
  the annual total of the evapotranspiration of the current year, which looks like a fall because its last months are
  missing.
- <a id="incomplete-seasons"></a>**Incomplete seasons**: the same for the first and the last season when the period cuts them, or when the season is not
  over: with a season from May to September, a period that ends on 31 May has only the May of that year, whose NDVI or temperature is
  not that of the season. It is left out **in every metric**, with a warning that says which day to start or end the period on. A mean
  keeps a season without fewer than 5 of its days, if it has 80 % of them or more, and with an image a month (ERA5-Land, TerraClimate) it needs those of all its months; a sum, the snow cover days and the [melt-out day](#smod-snow-melt-out-day)
  have their own rule, above. A single season does not change. The months and the 16 days of a mean do not have this rule.
- **Sums with pixel filters**: the sum of a variable with [pixel filters](#per-pixel-filters) (e.g. the NDVI of MODIS)
  adds only the images that they leave on each pixel, so a cloudy year looks like a low one. In a time series, a step whose
  pixels keep on average less than 95 % of their images has a warning, a hollow diamond in the charts and `partial` 1 in its row and in the CSV; the
  standardized anomalies, the recovery, the trends and the comparisons leave it out, and their maps do so on each pixel.
  The map of a sum, and the comparison of the sums of two whole periods
  (`temporal='period'`), only have a warning. The 95 % is a convention of MonitorEO. Use the mean, which does not grow with the
  number of images, or turn the filters off if the images are good without them.

```python
mo.time_series({'wdpa_id': 389011}, 'PRECIP', 'ERA5-Land', '1991-01-01', '2020-12-31', step='annual', metric='sum')
```

### PDSI and SPEI: drought indices

Two monthly indices of drought, without unit: **0 is normal, negative is drier and positive wetter** than usual in the
place and the season. They are climate data for a region, not for a plot, and have no pixel filters.

- **PDSI** (`PDSI`, sensor `TerraClimate`): the Palmer Drought Severity Index (Palmer, 1965, *Meteorological drought*,
  Research Paper 45 of the U.S. Weather Bureau) of TerraClimate, 1958-2024, some 4.6 km
  ([Abatzoglou et al., 2018](https://doi.org/10.1038/sdata.2017.191)): the water balance of the soil of the month and
  the months before. −1 to −2 mild, −2 to −3 moderate, −3 to −4 severe and below −4 extreme drought.
- **SPEI** (`SPEI1`, `SPEI3`, `SPEI6`, `SPEI12`, sensor `SPEIbase`): the Standardised Precipitation-Evapotranspiration
  Index ([Vicente-Serrano et al., 2010](https://doi.org/10.1175/2009JCLI2909.1)) of SPEIbase v2.11 of the CSIC,
  1901-2024, 0.5° (some 55 km), with the FAO-56 Penman-Monteith reference evapotranspiration
  ([Beguería et al., 2014](https://doi.org/10.1002/joc.3887); data:
  [Beguería et al., 2024](https://doi.org/10.20350/digitalCSIC/16497), licence CC BY 4.0): the precipitation minus the
  reference evapotranspiration of the last 1, 3, 6 or 12 months, standardized (a number of standard deviations). Below
  −1 dry, below −1.5 severely dry, below −2 extremely dry. The short scales follow the soil and the vegetation, the
  long ones the rivers, reservoirs and groundwater. Each scale is a variable, as the bioclimatic variables, so that
  each can be mapped, filtered and compared with the others.
- **Beware**: the pixel of the SPEI is 55 km: a small study area takes the value of the pixel it falls in. The page of
  SPEIbase v2.11 in the Earth Engine catalog asks to cite the data as SPEIbase v2.10 (its DOI), which MonitorEO does.

```python
# The drought of 2022 in the Iberian Peninsula: the SPEI of 3 months and the PDSI of each month
iberia = {'bbox': [-9.0, 37.0, -1.0, 42.5]}
mo.time_series(iberia, 'SPEI3', 'SPEIbase', '2022-01-01', '2023-12-31', step='monthly')
mo.time_series(iberia, 'PDSI', 'TerraClimate', '2022-01-01', '2023-12-31', step='monthly')
```

### BIO01 to BIO19: bioclimatic variables of WorldClim

The 19 bioclimatic variables of WorldClim 1.4 ([Hijmans et al., 2005](https://doi.org/10.1002/joc.1276), licence CC
BY-SA 4.0): the climate of 1960-1990, interpolated from weather stations at some 1 km. They are **fixed layers,
without dates** (like the elevation), sensor `WorldClim`:

| Variable | What it is | Unit |
|---|---|---|
| `BIO01` | Annual mean temperature | °C |
| `BIO02` | Mean diurnal range | °C |
| `BIO03` | Isothermality (BIO02 / BIO07 × 100) | % |
| `BIO04` | Temperature seasonality (standard deviation) | °C |
| `BIO05` | Max temperature of the warmest month | °C |
| `BIO06` | Min temperature of the coldest month | °C |
| `BIO07` | Temperature annual range | °C |
| `BIO08` | Mean temperature of the wettest quarter | °C |
| `BIO09` | Mean temperature of the driest quarter | °C |
| `BIO10` | Mean temperature of the warmest quarter | °C |
| `BIO11` | Mean temperature of the coldest quarter | °C |
| `BIO12` | Annual precipitation | mm |
| `BIO13` | Precipitation of the wettest month | mm |
| `BIO14` | Precipitation of the driest month | mm |
| `BIO15` | Precipitation seasonality (coefficient of variation) | % |
| `BIO16` | Precipitation of the wettest quarter | mm |
| `BIO17` | Precipitation of the driest quarter | mm |
| `BIO18` | Precipitation of the warmest quarter | mm |
| `BIO19` | Precipitation of the coldest quarter | mm |

### ECOREGION and BIOME: ecoregions and biomes

The ecoregions and biomes of **RESOLVE Ecoregions 2017**
([Dinerstein et al., 2017](https://doi.org/10.1093/biosci/bix014), licence CC BY 4.0): 846 terrestrial ecoregions and
Rock and Ice, in 14 biomes. They are the variables of the theme **Ecosystems**, sensor `RESOLVE`, and they are
**categorical layers**: their values are **class codes**, not quantities, the `ECO_ID` of the ecoregion of each pixel
(`ECOREGION`) and the `BIOME_NUM` of its biome (`BIOME`). They are fixed layers, without dates, like the elevation.

- **How they are made**: MonitorEO rasterizes the polygons of `RESOLVE/ECOREGIONS/2017`, the `ECO_ID` of the polygon of
  each pixel (the pixels outside every polygon, such as the sea and the big lakes, have no data), and the biome of each
  pixel comes from its `ECO_ID` with the table of classes of MonitorEO, so both layers have the same boundaries. Their
  nominal pixel is **1 km**, that of the downloads and statistics by default; maps are rasterized at their own pixel,
  which does not make the boundaries more accurate. On pixels more than twice as big, each pixel is the **majority
  class** (the mode) of its 1 km pixels.
- **The codes are never interpolated nor averaged**: a value between two classes is no class. `resample` only takes
  `auto` or `nearest`, and `aggregate`, `auto`, `mode` or `none`.
- **Rock and Ice** (`ECO_ID` 0) is the **biome 99**, a code of MonitorEO, as in the WWF terrestrial ecoregions of 2001:
  in the data it has the `BIOME_NUM` 11, that of Tundra, with `BIOME_NAME` N/A, and it would merge into it.
- **The biome of each ecoregion is that of the data**, as it is: e.g. `ECO_ID` 316, *Godavari-Krishna mangroves*, is in
  biome 13, Deserts & Xeric Shrublands. The data have 58 ecoregions in biome 7 and 102 in biome 13 (Table 1 of the
  article says 57 and 103).
- **Names and colours**: the names of the ecoregions are those of RESOLVE, in English; the biomes also have their names
  in Spanish. The colours are those of RESOLVE (those of 8 ecoregions, as the example of the dataset in the Earth Engine
  catalog corrects them).
- **Not to be confused with the regions**: `{'ecoregion_id': 793}` and `{'biome_id': 12}` are the polygon over which it is
  computed ([Regions](#regions), [Biomes](#biomes)); `ECOREGION` and `BIOME`, the class of each pixel.

| Code | Biome (`BIOME_NAME`) | In Spanish |
|---|---|---|
| 1 | Tropical & Subtropical Moist Broadleaf Forests | Bosques húmedos tropicales y subtropicales de hoja ancha |
| 2 | Tropical & Subtropical Dry Broadleaf Forests | Bosques secos tropicales y subtropicales de hoja ancha |
| 3 | Tropical & Subtropical Coniferous Forests | Bosques de coníferas tropicales y subtropicales |
| 4 | Temperate Broadleaf & Mixed Forests | Bosques templados de hoja ancha y mixtos |
| 5 | Temperate Conifer Forests | Bosques templados de coníferas |
| 6 | Boreal Forests/Taiga | Bosques boreales y taiga |
| 7 | Tropical & Subtropical Grasslands, Savannas & Shrublands | Pastizales, sabanas y matorrales tropicales y subtropicales |
| 8 | Temperate Grasslands, Savannas & Shrublands | Pastizales, sabanas y matorrales templados |
| 9 | Flooded Grasslands & Savannas | Pastizales y sabanas inundables |
| 10 | Montane Grasslands & Shrublands | Pastizales y matorrales de montaña |
| 11 | Tundra | Tundra |
| 12 | Mediterranean Forests, Woodlands & Scrub | Bosques, bosques abiertos y matorrales mediterráneos |
| 13 | Deserts & Xeric Shrublands | Desiertos y matorrales xerófilos |
| 14 | Mangroves | Manglares |
| 99 | Rock and Ice | Roca y hielo |

What is done with them:

- **Maps** with the colour of each class and the **legend** of the classes in the region, not a colour ramp:
  `map_layer` gives `classes` (`[{value, label, color}]`, e.g. *12 Mediterranean Forests, Woodlands & Scrub*) and empty
  `min`, `max` and `palette`; the figures and the maps of geemap draw that legend.
- **GeoTIFF of codes**: its band has the code of the class of each pixel (float32, NoData −9999), and its README gives
  the code, name and colour of each class in the file (also its metadata, in `classes`). They have no unit, not even
  `1`: as the flag values of the CF conventions, what each code is is said by its classes.
- **The majority class of a region**: the statistic of `region_stats` is the mode (`mode`, by default, with
  `mode_label`, its code and name) and the number of pixels (`count`); the mean or the percentiles of codes mean
  nothing, and give an error.
- **The area of each class**: `area_by_class` with the variable and sensor, without breaks nor trend
  ([Area by class](#area-by-class)): the ecoregions with their biome, and the hectares of each biome.
- **Zones by class**: the statistics of another variable in each ecoregion or biome, with `zones={'variable': 'BIOME',
  'sensor': 'RESOLVE'}`, without breaks ([Gradients](#gradients-elevation-bands-and-profiles)).
- **Only some classes**: a condition of `where` with `classes` (the classes kept) or `exclude` (those left out), e.g.
  `{'variable': 'BIOME', 'sensor': 'RESOLVE', 'classes': [12]}` ([Filtering the study area](#filtering-the-study-area)).
- **Their classes**, without Earth Engine: `list_classes` gives the code, name and colour of each (of the ecoregions,
  also their biome, `group` and `group_name`), and finds them by the words of their code, name or biome, in English or
  in Spanish, with or without accents (`text='Iberian'` finds the Iberian ecoregions, not the Siberian ones).
  `describe_variable` gives the classes of `BIOME` and says how to list the 847 of `ECOREGION`.
- **They have no** time series, trends, comparisons of periods, animations, true colour or profiles along a line (the
  mean of codes over a segment is no class).

```python
# The biomes of the Sierra Nevada National Park, the hectares of each ecoregion and the median NDVI of each biome of
# Spain
mo.map_layer({'wdpa_id': 389011}, 'BIOME', 'RESOLVE')
mo.area_by_class({'wdpa_id': 389011}, 'ECOREGION', 'RESOLVE')
mo.region_stats({'country': 'ESP'}, 'NDVI', 'Modis', '2023-06-01', '2023-08-31', stats=['p50'],
                zones={'variable': 'BIOME', 'sensor': 'RESOLVE'})
mo.list_classes('ECOREGION', 'RESOLVE', text='Iberian')
```

| Tool | Their classes |
|---|---|
| Python, MCP server | `list_classes('BIOME', lang='es')`, `list_classes('ECOREGION', text='Iberian')` |
| Command line | `monitoreo classes BIOME --lang es`, `monitoreo classes ECOREGION --text Iberian` |
| R | `mo_classes("BIOME", lang = "es")`, `mo_classes("ECOREGION", text = "Iberian")` |
| Assistant | ask for it: *"Which Iberian ecoregions are there?"* |
| QGIS | the button **Classes…** of **Only the pixels where**; theme **Ecosystems** |
| Earth Engine app | **find a class by its name**, in **Only the pixels where**; theme **Ecosystems** |

## Earth Engine data by its ID

Besides the variables of its catalog, MonitorEO computes **any image or collection of images of Earth Engine** given by
its ID, the path of its asset: the text between the quotes of `ee.Image('...')` or `ee.ImageCollection('...')` in the
page of the dataset, such as `IDAHO_EPSCOR/TERRACLIMATE` (the whole call, copied from the page, is also valid). It can
be a dataset of the [Earth Engine data catalog](https://developers.google.com/earth-engine/datasets), of the
[GEE Community Catalog](#gee-community-catalog) or an asset of a project that your account can read. They are computed
with the same tools and options as the variables (region, period, season, step, metric, statistic, `where`), with these
arguments instead of `variable` and `sensor`:

| Argument | What it is |
|---|---|
| `collection` | The ID of a collection of images **with dates**. Its images are aggregated in time like those of a variable (step, metric, temporal aggregation, season): time series, maps, statistics, GeoTIFFs, trends and comparisons of periods. An image, or a collection of tiles without dates, given as `collection` is an error that says to give it as `image`. |
| `image` | The ID of a **fixed image**, without dates, or of a collection of tiles without dates (a DEM in pieces), which are joined in a mosaic. Like the [elevation](#elevation-and-slope-elevation-and-slope), it has maps, their statistics and GeoTIFFs, but no time series, trends or comparisons, and no period or metric. |
| `band` | The band to compute, and it is required: one (`'pr'`), or several combined on each pixel with `band_reducer` (a list, `['aet', 'def']`, or a text with commas, `'aet, def'`). Only the images that have it are used (with several bands, those that have all of them): some collections change their bands from image to image (Sentinel-1, `COPERNICUS/S1_GRD`, has `VV` and `VH` or `HH` and `HV`), and `describe_asset` lists those of its record that its first image has not. |
| `band_reducer` | With several bands, how they are combined into one value on each pixel: `sum` (their sum) or `mean` (their mean). It is required with two bands or more, and an error with one. See [Several bands: their sum or their mean](#several-bands-their-sum-or-their-mean). |
| `band_scale`, `band_offset` | Many datasets store their values as integers: the value is the stored one × `band_scale` + `band_offset` (e.g. `band_scale=0.1` for a temperature stored in tenths of a degree). Without them, the values as stored. With several bands, they apply to each band before they are combined. |
| `unit` | The unit of the values (after `band_scale` and `band_offset`), in [UDUNITS](https://docs.unidata.ucar.edu/udunits/current/): `mm`, `mm month-1`, `degC`, `m`, `kg m-2`, `W m-2` or `1` (dimensionless). Without it (or empty), the results have no unit. `unitless`, `dimensionless`, `fraction` and `index` (in capitals or not) are `1`, and the spellings of the records of the Earth Engine data catalog are translated to UDUNITS: `C` and `°C` are `degC`, `deg` and `°` are `degree`, `W/m^2` is `W m-2`, `mm/d` is `mm day-1`. The code of a variable of the catalog (`NDVI`) is not a unit: it is an error. With several bands, that of every band, which is that of their sum or mean. |
| `terrain` | Only with `image` and one band: the `slope` or the `aspect` of the band (of a DEM), in degrees whatever the unit of the band: the unit of the result is `degree`. Give no `unit`, or `degree`: any other, such as the `m` of the elevation that `describe_asset` gives in its `arguments`, is an error. Not in QGIS or the Earth Engine app. |
| `categorical` | Only with `image` and one band: its values are **class codes** (a land cover map, e.g. `image='ESA/WorldCover/v200'`, `band='Map'`), not quantities. They are never interpolated (nearest neighbour) nor averaged: on pixels more than twice as big as those of the image, each pixel gets the majority class (mode) of its pixels, as the [categorical layers](#ecoregion-and-biome-ecoregions-and-biomes) of the catalog. No `band_scale`, `band_offset`, `unit` or `terrain`; `resample` only `auto` or `nearest`, `aggregate` only `auto`, `mode` or `none`. Its statistic over a region (`region_stats`) is `mode` (by default) or `count`, without the names of the classes, and it has no profile along a line (`transect`). In a recipe, `categorical: true` in the variable; in the command line, `--categorical`. The GeoTIFFs are float32 like the others, with the codes exact. Not in QGIS or the Earth Engine app. |

With `variable`, `collection` keeps its meaning: one of the collections of that variable in the catalog (see
[Sensors](#sensors)). An ID given as `variable` (with or without `sensor`) is an error that says to give it as
`collection` or `image`, with its `band`: no variable of the catalog has `/` in its name.

**First, what the ID is.** `describe_asset` reads in Earth Engine what an ID is, without computing anything: whether it
is an image or a collection, and so whether it goes in `collection` or in `image` (`use`; a collection without dates
goes in `image`), its bands with their pixel size, its dates and, for the datasets of the Earth Engine data catalog,
what their record says of each band (description, unit, also in UDUNITS when it can be translated, scale, offset and
classes), its licence, its page and how to cite it. Its `arguments` are those that compute its first band. In each
tool:

| Tool | What the ID is | Compute it |
|---|---|---|
| [Python](Python-package#13-other-earth-engine-data-by-its-id) | `describe_asset('IDAHO_EPSCOR/TERRACLIMATE')` | `collection=` or `image=`, with `band=`, `band_reducer=`, `band_scale=`, `band_offset=`, `unit=` and `terrain=`, in every function that computes |
| [Command line](Command-line#other-earth-engine-data-by-its-id) | `monitoreo asset IDAHO_EPSCOR/TERRACLIMATE` | `--collection` (in `series`, `image`, `trend` and `compare`) or `--image` (in `image`), with `--band` (several, separated by commas), `--band-reducer`, `--band-scale`, `--band-offset`, `--unit` and `--terrain` |
| [R](R-package#9-other-earth-engine-data-by-its-id) | `mo_asset("IDAHO_EPSCOR/TERRACLIMATE")` | `collection =` or `image =`, with `band =`, `band_reducer =`, `band_scale =`, `band_offset =`, `unit =` and `terrain =`, in every `mo_*` function that computes |
| [MCP server](MCP-server#other-earth-engine-data) and [assistant](Assistant#other-earth-engine-data) | tool `describe_asset` | the same arguments in every tool that computes: ask for it with the ID |
| [QGIS](QGIS-plugin#earth-engine-data-by-its-id) and [Earth Engine app](Earth-Engine-app#earth-engine-data-by-its-id) | theme **Earth Engine data (by its ID)**: **Earth Engine ID** and **Read** | **Band** (or **Combine bands** and **Bands**), **Use as**, **Band scale**, **Band offset** and **Unit (UDUNITS)** |

The manual of each tool uses the same three examples (and, for several bands, the two of
[Several bands: their sum or their mean](#several-bands-their-sum-or-their-mean)):

- **`IDAHO_EPSCOR/TERRACLIMATE`, band `pr`**: the precipitation of each month of TerraClimate (some 4.6 km, since 1958),
  a collection with dates. Its record says `mm`, those of each month, so `unit='mm month-1'`. The annual precipitation
  is the metric `sum` of the images of each year (`step='annual'`), and the sum of a rate per month is a total, in
  `mm`, as in the [climate](#climate-precipitation-temperature-and-water-balance) of the catalog. It is `PRECIP` of
  `TerraClimate`, which serves to check it.
- **`WORLDCLIM/V1/BIO`, band `bio01`**: the annual mean temperature of WorldClim 1.4 (the climate of 1960-1990), an image
  stored in tenths of a degree: `image`, `band_scale=0.1` and `unit='degC'`. It is `BIO01` of `WorldClim`.
- **`projects/sat-io/open-datasets/FABDEM`, band `b1`**: FABDEM, the Copernicus DEM of 30 m without forests and
  buildings (the height of the ground, not that of the canopy: see the
  [elevation](#elevation-and-slope-elevation-and-slope)), of the theme *Elevation and Bathymetry* of the
  [GEE Community Catalog](#gee-community-catalog). It is a collection of tiles without dates: `image`, `unit='m'` and,
  for its slope, `terrain='slope'` without `unit` (the slope is in degrees: its unit is `degree`, not `m`).

What changes from the variables of the catalog:

- **No pixel filters.** Those of MonitorEO (clouds, water, snow, aerosols) are made for the variables of its catalog,
  with their quality bands: these data keep only their own mask, the pixels without data in Earth Engine. `quality`
  does not apply (in QGIS and the app, its boxes are greyed out), and if the dataset has a quality band, MonitorEO does
  not use it.
- **`where` works**: its conditions are variables of the catalog, e.g. the precipitation of TerraClimate only above
  1,500 m of `ELEVATION` ([Filtering the study area](#filtering-the-study-area)).
- **Which analyses.** With `collection`: time series, maps, statistics by polygon, GeoTIFFs, trends, comparisons of
  periods, exports to Google Drive and recipes. With `image`: maps, statistics by polygon, GeoTIFFs and exports of
  maps; a time series, a trend or a comparison gives an error before computing. The
  [true colour](#true-colour-rgb-of-the-images) and the [burn severity](#burn-severity-dnbr) are only for the variables
  of the catalog.
- **Bands with classes or bit flags** (land covers, quality bands) are codes, not quantities: the mean or the median of
  two classes is not a class. Use the metric `mode` (the most frequent value), `min` or `max` in Python, the command
  line, R, the MCP server and the assistant; QGIS and the Earth Engine app have no mode: **Minimum** or **Maximum**.
  `describe_asset` warns of them (in QGIS, the help ⓘ of **Earth Engine ID** says to use the Minimum or the Maximum).
- **The pixel** is that of the band (`resolution_m` in `describe_asset`; with several bands, that of the first) and, in
  large regions, a larger one, as with the variables.
- **The results** name the ID, the band (or how its bands are combined) and, with `terrain`, `slope` or `aspect`
  (*IDAHO_EPSCOR/TERRACLIMATE pr*, *IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*, *COPERNICUS/DEM/GLO30 DEM slope*), also
  when the ID is given as the whole call (`ee.ImageCollection("...")`), and their files the end of the ID, the band (or
  the reducer and the bands) and `slope` or `aspect` (`TERRACLIMATE_pr_...`, `TERRACLIMATE_sum_aet_def_...`,
  `GLO30_DEM_slope`). Their unit
  is the one given (with `terrain`, `degree`): in the charts as `[mm]`, and in UDUNITS in the CSV, the README and the
  GeoTIFF. The README and the reports say which data, band, scale, offset and unit were computed and, for a collection,
  that no pixel was discarded.
- **The unit of a sum.** With the metric `sum`, a rate per month or per day (`mm month-1`, `mm day-1`, `mm d-1`,
  `mm/d`) or per the days of each image (`mm (5 day)-1` of the pentads of CHIRPS, `kg m-2 (8 day)-1`) gives a total
  (`mm`, `kg m-2`), as the annual precipitation of TerraClimate; a rate per hour or per second stays as it is.
- **How they are cited.** Each result gives its references and credits (see
  [References of the results](#references-of-the-results)):
  - the datasets that the catalog of MonitorEO already uses (TerraClimate, WorldClim...), as it says (Abatzoglou et
    al., 2018; Hijmans et al., 2005);
  - the other datasets of the Earth Engine data catalog, as their record (STAC) says: the articles of its citation, with
    their DOI (one reference for each DOI), and the dataset with its DOI or its page; as credit, its licence or its
    terms of use. If its record cannot be read (no internet), the dataset with its page in that catalog and its terms
    of use, and `describe_asset` says so; the record is read again a minute later;
  - the data whose terms of use ask for a credit line whatever the dataset, also outside the catalog of MonitorEO, with
    the same words as its variables: the Copernicus Sentinel data (`COPERNICUS/S1...`, `COPERNICUS/S2...`,
    `COPERNICUS/S3/...`, `COPERNICUS/S5P/...`: *Contains modified Copernicus Sentinel data* and the years), the
    Copernicus DEM (`COPERNICUS/DEM/...`, with its references) and Landsat (`LANDSAT/...`: *Landsat Collection 2
    Level-1 data courtesy of the U.S. Geological Survey*, or Level-2 for the IDs with `_L2`);
  - those of the [GEE Community Catalog](#gee-community-catalog): the dataset with its page, which says how to cite it,
    its licence, and the catalog itself (Roy et al., 2026);
  - any other asset (of `users/` or `projects/`): its ID, with its link to the Code Editor. Add the citation that its
    owner asks for.
- **Private assets** (e.g. `projects/my-project/assets/my_map`) are read with the account that computes. The shared
  account of MonitorEO and the Earth Engine app read **public data only**: the Earth Engine data catalog, the GEE
  Community Catalog and the assets that their owner shares with anyone. Compute yours with your Earth Engine account and
  your project ([Earth Engine account](Earth-Engine-account)).

### Several bands: their sum or their mean

Some data store a quantity in several bands: the 12 months of a year in an image, the depths of a soil property, the
terms of a balance. With several bands in `band` and `band_reducer`, MonitorEO combines them into **one value on each
pixel**, their **sum** (`sum`) or their **mean** (`mean`), which is computed as one band (maps, series, statistics,
GeoTIFFs, trends, comparisons, recipes):

1. each band is multiplied by `band_scale` and `band_offset` is added to it, the same for all of them;
2. on each pixel **with data in every band**, their sum or their mean (a pixel that lacks a band has no data: without
   it, a sum would be smaller);
3. on the **pixels of the first band**, which are those of the result.

- **The unit** is that of every band, so that of their sum or mean: give that of the bands. The sum of bands **does not
  turn a rate into a total**: 12 monthly bands in `mm` sum to `mm`, so their unit is `mm`, not `mm month-1`. The metric
  `sum` of the images of a collection does (the unit of a sum, above).
- **Combine bands of the same quantity**, with the same scale and the same unit: `band_scale`, `band_offset` and `unit`
  apply to all of them. In QGIS, a note warns when the bands checked have pixels of different sizes or their records
  give another unit, scale or offset; in the Earth Engine app, when their pixels differ in size.
- In a collection, **only the images that have every band are used**.
- `band_reducer` is **required** with two bands or more and an error with one, each band is given once, and `terrain`
  is only for one band: the slope of a sum of bands is not that of an elevation. All those errors come before computing
  ([Troubleshooting](Troubleshooting#earth-engine-data-by-its-id)).
- **The results** say how they were combined: the title, *IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*; the files,
  `TERRACLIMATE_sum_aet_def` (with more than three bands, the reducer, how many and the first and the last, as
  `sum12_jan-dec`); and the README and the reports, *Earth Engine image collection IDAHO_EPSCOR/TERRACLIMATE, the sum of
  the bands aet and def on each pixel; values × 0.1 + 0 (each band, before the sum)*.

The two examples of the manual of each tool:

- **`IDAHO_EPSCOR/TERRACLIMATE`, bands `aet` and `def`, `sum`**: the actual evapotranspiration plus the climatic water
  deficit of each month of TerraClimate, which is the reference (potential) evapotranspiration (the deficit is `pet` −
  `aet`). Both are stored in tenths of mm (`band_scale=0.1`), those of each month: `unit='mm month-1'`. The total of
  each year is the metric `sum` of its images (`step='annual'`), in `mm`.
- **`WORLDCLIM/V1/BIO`, bands `bio05` and `bio06`, `mean`**: the mean of the maximum temperature of the warmest month
  and the minimum temperature of the coldest month of WorldClim 1.4, an image stored in tenths of a degree: `image`,
  `band_scale=0.1` and `unit='degC'`.

```python
pet = dict(collection='IDAHO_EPSCOR/TERRACLIMATE', band=['aet', 'def'], band_reducer='sum', band_scale=0.1,
           unit='mm month-1')
mo.time_series({'wdpa_id': 389011}, **pet, start='1991-01-01', end='2020-12-31', step='annual', metric='sum')
mo.region_stats({'wdpa_id': 389011}, image='WORLDCLIM/V1/BIO', band=['bio05', 'bio06'], band_reducer='mean',
                band_scale=0.1, unit='degC')
```

| Tool | How |
|---|---|
| Python, MCP server | `band=['aet', 'def'], band_reducer='sum'` (or `band='aet, def'`) |
| Command line | `--band aet,def --band-reducer sum` |
| R | `band = c("aet", "def"), band_reducer = "sum"` |
| Assistant | ask for it: *"the sum of the bands aet and def of IDAHO_EPSCOR/TERRACLIMATE"* |
| QGIS | **Combine bands**: **Sum of the bands** or **Mean of the bands**, and the bands checked in **Bands** |
| Earth Engine app | **Combine bands**: **Sum of the bands** or **Mean of the bands**, and the bands checked |

### Searching the Earth Engine data catalog

To find data that the catalog of MonitorEO does not have, MonitorEO searches the **Earth Engine data catalog** (its 794
images and collections of images, without its tables and deprecated datasets) by **words in English**, **dates** and
**area**, as the dataset search of geemap (Wu, 2020): those with most of the words in their title, ID, keywords,
provider or description first (at least half of the words), over the area; of the collections of images, those with
data in the period, and the **images**, fixed layers without dates (a DEM, the climate of WorldClim), whatever their dates.
It searches a **copy of its index** in MonitorEO, so it needs neither Earth Engine nor the internet (the Earth Engine app
searches the title, ID and keywords). Each result has its ID, title, type (image or collection of images), dates, pixel
and page in the catalog; a collection **without an end date** goes on (its last image is at most 120 days older than the
copy of the index, or at most 30 days after it, that of a forecast: there are data up to now, with the delay of each
dataset). Then describe it by its ID (its bands, units and how to cite it) and compute it as above.

### Images of MonitorEO: depth to bedrock

None of the Earth Engine catalogs has a global depth to bedrock (only iSDAsoil, of Africa), so MonitorEO keeps that of
Spain in a public image that every account can read: the absolute depth to bedrock of SoilGrids250m 2017 (BDTICM, in cm, a
pixel of 1/480 degree, about 250 m) of Shangguan et al. (2017,
[10.1002/2016MS000686](https://doi.org/10.1002/2016MS000686)), ISRIC - World Soil Information. It is the GeoTIFF of
ISRIC clipped to three rectangles (west, south, east, north, in degrees): the Iberian Peninsula (-9.6, 35.9, 3.4, 43.9,
which takes in Portugal, Andorra and a strip of the south of France), the Balearic Islands (1.1, 38.6, 4.4, 40.1) and
the Canary Islands (-18.2, 27.6, -13.3, 29.5); not Ceuta nor Melilla. It has the same values and grid, and no data
between the rectangles. Use it as any image by its ID:

| Argument | Value |
|---|---|
| `image` | `projects/ee-ugr-default-project/assets/monitoreo/depth_to_bedrock_soilgrids2017_es` |
| `band` | `BDTICM` |
| `unit` | `cm` (or `band_scale` 10 and `unit` `mm`) |

e.g. the depth to the root restricting layer of the InVEST model Annual Water Yield. Its **licence is the
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)**: attribute any public use of it, or of a work produced
from it, keep its licence clear, offer under the ODbL any adapted version that you use in public and, if you
redistribute it behind restrictions (such as an account), also a version without them. The results of the Python
package, the command line, the MCP server, the assistant, the R package and the QGIS plugin cite it (with
SoilGrids250m, Hengl et al. 2017, [10.1371/journal.pone.0169748](https://doi.org/10.1371/journal.pone.0169748)) and
give that credit; in the Earth Engine app, the asset (its link) has them in its description. The original file,
without an account of Earth Engine:
[BDTICM_M_250m_ll.tif](https://files.isric.org/soilgrids/former/2017-03-10/data/BDTICM_M_250m_ll.tif) (8.5 GB, the
world). **Elsewhere**, clip it to your area with `python -m monitoreo.bedrock clip DIR --bbox W S E N` (GDAL reads
only the rows of the rectangle, without downloading the whole file) and, with an Earth Engine project of your own,
make it an image of your project with `python -m monitoreo.bedrock upload DIR/BDTICM_M_250m_ll_clip.tif --bbox W S E N
--project YOUR_PROJECT --bucket YOUR_BUCKET --asset projects/YOUR_PROJECT/assets/...` (it stays private and without
properties: give it the citation and the licence of ISRIC, ODbL 1.0, before you share it); or use the clipped GeoTIFF
as a local file. Its maintainers make the image of Spain with `clip DIR` and `upload` (see the module).

## GEE Community Catalog

The [GEE Community Catalog](https://gee-community-catalog.org) gathers datasets that the users of Earth Engine share as
public assets, most of them in `projects/sat-io/open-datasets/...`: elevation models, soils, land covers, hydrology,
climate, population, fires... They are neither in the Earth Engine data catalog nor in that of MonitorEO, but they are
computed like any [Earth Engine data by its ID](#earth-engine-data-by-its-id). MonitorEO keeps a copy of its index
(licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), with more than a thousand images and collections
of images by its themes, so that every tool lists them without Earth Engine and without the internet. It leaves out its
tables, which are not rasters, and the datasets of its theme *Insiders only*, which are not public.

The themes of the catalog, whose name in English or in Spanish is valid in `theme`:

| Theme of the catalog | In Spanish |
|---|---|
| Population & Socioeconomic | Población y socioeconomía |
| Geophysical, Biological & Biogeochemical | Geofísica, biología y biogeoquímica |
| Elevation and Bathymetry | Elevación y batimetría |
| Terrain and Topography | Relieve y topografía |
| Soil Properties | Propiedades del suelo |
| Global Land Use and Land Cover | Usos y cubiertas del suelo globales |
| Regional Land Use and Land Cover | Usos y cubiertas del suelo regionales |
| Hydrology | Hidrología |
| Oceans and Shorelines | Océanos y costas |
| Agriculture, Vegetation and Forestry | Agricultura, vegetación y bosques |
| Analysis Ready Data | Datos listos para el análisis |
| Global Utilities, Assets and Amenities Layers | Infraestructuras y servicios globales |
| Biodiversity, Ecosystems & Habitat Layers | Biodiversidad, ecosistemas y hábitats |
| Weather and Climate Layers | Tiempo y clima |
| Global Events Layers | Eventos globales |
| Disaster Response | Respuesta a desastres |
| Fire Monitoring and Analysis | Seguimiento y análisis de incendios |

To use one of its datasets:

1. **Find it**: the themes, with how many datasets each one has (`community_themes`), and the datasets of a theme
   (`community_datasets(theme='Elevation and Bathymetry')`), or those with some words in their title, ID, provider or
   tags (`text='fabdem'`), or of one kind (`kind='image'` or `'image_collection'`). Each one has its `id`, `title`,
   `type`, `theme`, `provider`, `license`, `tags` and `docs`, its page in the catalog.
2. **Read what it is** with `describe_asset`: many are collections of tiles without dates, which go in `image`. The
   index of the catalog has no units, scale or offset of the bands: read them in its page and give them with `unit`,
   `band_scale` and `band_offset`.
3. **Compute it** with `collection` or `image` and `band`, like any [data by its ID](#earth-engine-data-by-its-id).

| Tool | Themes | Datasets |
|---|---|---|
| Python | `community_themes(lang='en')` | `community_datasets(theme, text, kind, limit)` |
| Command line | `monitoreo community` (`--lang es`: their names in Spanish) | `monitoreo community --theme "Elevation and Bathymetry"` (or `--text`, `--kind`, `--limit`) |
| R | `mo_community_themes()` | `mo_community(theme = "Elevation and Bathymetry")` |
| MCP server and assistant | `community_themes` | `community_datasets`: *"Which elevation models does the GEE Community Catalog have?"* |
| QGIS and Earth Engine app | theme **GEE Community Catalog**: **Theme of the catalog** | **Dataset**, which fills the **Earth Engine ID** and reads it |

- **They are public**: the shared account of MonitorEO and the Earth Engine app read them.
- **Each one has its licence** (`license` and its page): many are CC BY 4.0, and some only for non-commercial use, such
  as FABDEM (CC BY-NC-SA 4.0). The credits of the results give it.
- **Their authors maintain them**, neither Google nor MonitorEO: their dates, units and quality are as their page says.
- **How to cite them**: the dataset as its page asks (the results cite it with its page and its provider) and the
  catalog, which the results also include:

  > Roy, S., Majumdar, S., & Swetnam, T. (2026). A community data commons for equitable Earth Science. EarthArXiv
  > (preprint, accepted in Earth's Future). https://doi.org/10.31223/X5WN4J
  >
  > Roy, S., Majumdar, S., & Swetnam, T. (2026). samapriya/awesome-gee-community-datasets: Community Catalog [Computer
  > software]. Zenodo. https://doi.org/10.5281/zenodo.7144933

The maintainers of MonitorEO refresh the copy of the index ([Development](Development#catalog)).

## Regions

A region is a dictionary (in Python), a list (in R) or a JSON object (in the MCP and the command line) with **one** of
these keys:

| Region | Python / JSON | R | QGIS |
|---|---|---|---|
| [WDPA](https://www.protectedplanet.net) protected area by its ID | `{'wdpa_id': 389011}` or a list of IDs | `mo_wdpa(389011)` | Protected area (WDPA) |
| Protected area by its exact name | `{'wdpa_name': 'Sierra Nevada'}` | – | – |
| [RESOLVE 2017](https://ecoregions.appspot.com) ecoregion by its ID | `{'ecoregion_id': 793}` | `mo_ecoregion(793)` | – |
| The ecoregion of a point | `{'ecoregion_at': [-3.3, 37.1]}` | `mo_ecoregion(lon = -3.3, lat = 37.1)` | Ecoregion at the center of the map |
| [Biome](#biomes) of RESOLVE 2017 by its code (1 to 14, or 99 Rock and Ice) | `{'biome_id': 12}` or a list | `mo_biome(12)` | – |
| The biome of a point | `{'biome_at': [-3.3, 37.1]}` | `mo_biome(lon = -3.3, lat = 37.1)` | Biome at the center of the map (its part in the canvas) |
| A whole country (ISO3 code), of [FAO GAUL 2025](https://data.apps.fao.org) | `{'country': 'ESP'}` | `mo_country("ESP")` | Country |
| Administrative unit of level 1 (region, state...) by its GAUL code | `{'admin1': 3880}` (Andalusia) | `mo_admin(3880, level = 1)` | Administrative unit (FAO GAUL) |
| Administrative unit of level 2 (province, district, municipality...) by its GAUL code | `{'admin2': 141938}` (province of Granada) | `mo_admin(141938, level = 2)` | Administrative unit (FAO GAUL) |
| A [municipality of Spain](#municipalities-of-spain) (level 3) by its code of the INE | `{'admin3': '18134'}` (Monachil) or a list | `mo_admin("18134", level = 3)` | Administrative unit, level 3 |
| The island of a point (of more than 1 km², [Global Islands](https://doi.org/10.1080/1755876X.2018.1529714)) | `{'island_at': [2.9, 39.6]}` | `mo_island(2.9, 39.6)` | Island at the center of the map |
| An [ocean or sea](#oceans-and-seas) of the IHO by its MRGID or its English name | `{'sea': 3324}` or `{'sea': 'Alboran Sea'}` (Alboran Sea), or a list | `mo_sea(3324)`, `mo_sea("Alboran Sea")` | Sea or ocean (IHO) |
| The sea of a point | `{'sea_at': [-2.5, 36.0]}` | `mo_sea(lon = -2.5, lat = 36)` | Sea at the center of the map |
| A watershed of [HydroBASINS](https://doi.org/10.1002/hyp.9740) (HydroSHEDS) by its HYBAS_ID; with `upstream`, the whole watershed upstream of it | `{'basin_id': 2080703400}` or a list (of one level), and `'upstream': True` | `mo_basin(2080703400, upstream = TRUE)` | – |
| The watershed of HydroBASINS of a level (1, coarse, to 12, detailed) at a point | `{'basin_at': [-3.6, 37.1], 'level': 8}` (and `'upstream': True`) | `mo_basin(lon = -3.6, lat = 37.1, level = 8)` | – |
| Rectangle (degrees) | `{'bbox': [-3.6, 36.9, -2.6, 37.3]}` (west, south, east, north; and `name`) | `mo_bbox(-3.6, 36.9, -2.6, 37.3)` | Map extent |
| Several rectangles, each with its name | `{'boxes': {'Casa de Campo': [-3.77, 40.405, -3.72, 40.435], 'Coca': [-4.55, 41.2, -4.5, 41.24]}}` | `mo_boxes("Casa de Campo" = c(-3.77, 40.405, -3.72, 40.435), Coca = c(-4.55, 41.2, -4.5, 41.24))` | A layer with the rectangles |
| Point, with a buffer in meters | `{'point': [-3.31, 37.05], 'buffer': 500}` | `mo_point(-3.31, 37.05, 500)` | – |
| GeoJSON (geometry, Feature or FeatureCollection) | `{'geojson': ..., 'name_field': 'name'}` | `mo_geojson(...)` | – |
| Vector file (GeoPackage, shapefile...) | `{'file': 'zones.gpkg', 'name_field': 'name'}` (and `layer`) | `mo_sf(sf::st_read("zones.gpkg"), "name")` | Layer (selected features or all) |
| An [official perimeter](#official-perimeters) of [Copernicus EMS](https://mapping.emergency.copernicus.eu): the burnt or flooded area of an activation | `{'ems': 'EMSR375'}` (and `aoi`, `product`, `monitoring`) | `mo_ems("EMSR375")` | – |
| A burnt area of [EFFIS](https://forest-fire.emergency.copernicus.eu) by its id | `{'effis_id': 17545}` or a list | `mo_effis(17545)` | – |
| A layer of a WFS (e.g. the burnt areas of ICNF) | `{'wfs': URL, 'layer': 'BDG:ardida_2022'}` (and `cql_filter`, `filter`, `name_field`, `dissolve`) | `mo_wfs(URL, "BDG:ardida_2022")` | Add it as a layer |
| A vector file on the web (e.g. the fire perimeters of REDIAM) | `{'url': URL}` (and `layer`, `filter`, `name_field`, `dissolve`) | `mo_url(URL)` | Add it as a layer |

With any of them, `within` keeps only its part inside another region
([A region within another](#a-region-within-another-within)).

- **Several polygons give several time series**: one per protected area, ecoregion, biome or feature, with its name
  (from `name_field`, or from the field `name` or `NAME`, the same for a GeoJSON, a vector file, a WFS, a file on the
  web and a layer of QGIS or R). Without that field, or without a value in it, their number.
- **The name of a rectangle or a point** is `bbox` or `point` in the tables, the charts and the files. Give it its own
  with `name`: `{'bbox': [-3.77, 40.405, -3.72, 40.435], 'name': 'Casa de Campo'}` (in R, `mo_bbox(..., name = "Casa de
  Campo")`).
- **To compare areas, ask for them in one region** (`boxes`, a list of IDs or a layer): all of them are then computed
  with the same pixel size. Computed one by one without `scale`, each area has the pixel that suits its size (e.g. 10 m
  and 20 m), and part of their difference may come from the pixel. In `recovery_metrics`, an affected area and its
  control may be two boxes: `affected='Casa de Campo', control='Coca'`.
- **The WDPA ID** (`SITE_ID`) is looked up by name: `find_protected_areas('Doñana')` in Python and MCP,
  `mo_protected_areas("Doñana")` in R, `monitoreo parks Doñana` or the **Search** button of QGIS. The same name usually
  has several designations (national park, natural park, SAC, SPA...) with different boundaries. The case and the
  accents do not matter (`monfrague` finds *Monfragüe*; `donana`, *Doñana*): in the name, the longest word of the text may
  have at most one accent (of a vowel, ñ or ç) that was not written, or the two of «-ção». When no name has the
  text, the closest ones come (`monfrage` gives *Monfragüe*), marked as suggestions (`closest`): check which one it is before using it. The Earth
  Engine app does not give the closest ones.
- **Check the outline before computing, above all in lagoons, lakes and coasts.** Some areas of the WDPA are drawn with very few
  vertices. The Ramsar site of the Mar Menor (102876) has 13 for 154 km²: it takes in land, salt pans and open sea, and
  leaves part of the lagoon out. Its Special Area of Conservation (555524031) has 4,650 and follows the shore. The search gives
  the number of vertices (`VERTICES`, in Python, R, MCP and the command line) and marks in every tool the outlines with very few
  for their size (`COARSE_OUTLINE`; "maybe an approximate outline"). The rule: the mean distance between vertices (the perimeter
  divided by their number) is over 15 % of the side of a square of the same area. When the detailed outlines of 20 wetlands of
  Spain, France, Italy and Portugal were simplified to that point, about 10 % of their area was misplaced, and more beyond it. It is
  a notice, not a measure of the error: an area whose limits really are straight lines is marked too, and so can be a
  small round lagoon with a right outline; an outline with many vertices can be misplaced or include land. Look at it
  on the map.
- **Some WDPA IDs:**

  | Protected area | WDPA ID |
  |---|---|
  | Sierra Nevada National Park | 389011 |
  | Sierra Nevada Natural Park | 349467 |
  | Doñana National Park | 389012 |
  | Doñana Natural Park | 349268 |

- **Ramsar sites** (wetlands of international importance) are protected areas of the WDPA: search them with
  `find_protected_areas('Doñana', designation='ramsar')`, `mo_protected_areas("Doñana", designation = "ramsar")`,
  `monitoreo parks Doñana --ramsar`, the box **Ramsar only** of QGIS or of the app, or by asking the assistant. Those
  that the WDPA only has as points (some 300 of the ~2,400) cannot be a region.
- **The code of an administrative unit** is looked up by name: `find_admin_units('Granada', level=2,
  country='ESP')` in Python and MCP, `mo_admin_units("Granada", level = 2, country = "ESP")` in R, `monitoreo units
  Granada --level 2 --country ESP`, the **Search** button of QGIS or of the app, or by asking the assistant, with or
  without accents and with the closest names when none has the text, as the protected areas. The units
  are those of [FAO GAUL 2025](https://data.apps.fao.org) (licence CC BY 4.0): level 1 (autonomous communities,
  regions, states...) and level 2 (provinces, districts, municipalities..., depending on the country). Each is named
  by its full name (*Granada, Andalucía, Spain*), because names repeat from one country to another. A country is the
  union of its units of level 1, simplified to 500 m. A country or a big region is a [large area](#large-areas),
  computed by default on pixels of 1 to 10 km: compute with MODIS or the climate.
- <a id="municipalities-of-spain"></a>**Municipalities of Spain** are the administrative units of **level 3**: the
  8,132 municipalities of the [INSPIRE service of administrative units](https://www.ign.es/wfs-inspire/unidades-administrativas)
  of the Instituto Geográfico Nacional (IGN, licence CC BY 4.0 ign.es; the boundaries have an uncertainty of about
  40 m), simplified to about 10 m (their areas change by 0.01 % in the median), in a public table of Earth Engine, the same for every tool, the Earth Engine app too. Each one is given by
  its code of the INE, 5 digits (`'18134'`, Monachil), and found by name without Earth Engine, in any case and with
  or without accents: `find_admin_units('monachil', level=3)`, `mo_admin_units("monachil", level = 3)`,
  `monitoreo units monachil --level 3`, level 3 in QGIS and the app, or the assistant. A search at level 1 or 2 that
  finds nothing says when a municipality of Spain has the name (*use level 3 (Isla Mayor, 41902)*) and that a whole island (La Gomera) is the region `island_at`. Names repeat (Castejón,
  Torrent...): each one comes with its province. The shared lands (mancomunidades, facerías) are not municipalities,
  so they are not there. Every result of a municipality credits the IGN, and every municipality of the table carries
  the properties `source`, `citation`, `license`, `license_url` and `modifications`, which stay with the geometries
  exported from Earth Engine (the asset has them too, with a `description`).
- Islands are those of more than 1 km² of Global Islands (Sayre et al. 2019, licence CC BY-SA 4.0), with their name
  if they have one (in English: *Majorca*).
- Vector files need GDAL (the conda environment and QGIS bring it).

### Official perimeters

<a id="official-perimeters"></a>The perimeters that official services publish are regions too. MonitorEO downloads
them once, to `~/MonitorEO/perimeters` (with a note next to each file of where it comes from and when), sends their
polygons to Earth Engine simplified by 5 m, and cites them with the credit lines their sources ask for:

- **Copernicus EMS** (rapid mapping): `{'ems': 'EMSR375'}` is the observed event (the burnt area of a fire, the
  flooded area of a flood) of each area of interest (AOI) of the activation, a feature each, from its grading product
  or, without one, its last delineation (its last monitoring). `aoi` (its number), `product` (`'delineation'` or
  `'grading'`) and `monitoring` (its number; 0 is the first product) choose others. It works with the activations of
  the dashboard of EMS (from 2023) and with the earlier ones, whose vector packages their page links. The credit line
  is the one of the [citation guidelines of EMS](https://mapping.emergency.copernicus.eu/about/citation-guidelines/),
  e.g. *Copernicus Emergency Management Service (© 2019 European Union), [EMSR375] La Granja de San Ildefonso (AOI01):
  Grading Map*.
- **EFFIS**: `{'effis_id': 17545}` is a burnt area of the European Forest Fire Information System (2000 to today),
  named by its place, date and hectares. `find_burnt_areas` finds them in a region
  (`find_burnt_areas({'wdpa_id': 555546231}, start='2016-01-01', min_area_ha=50)`) or in a country
  (`find_burnt_areas(country='PT', start='2022-01-01', end='2022-12-31')`), the largest first: also
  `monitoreo burnt`, `mo_burnt_areas()`, the MCP server and the assistant. EFFIS serves by place only the burnt
  areas **from 2016**: those of 2000 to 2015 in a region are asked by the countries that it touches, and those whose
  perimeter touches the region are kept, which takes some seconds more (the fire of Garajonay of 2012, 8639, comes this way). If
  the period begins before 2000, or EFFIS does not answer for those years, a warning says which years were not searched: an empty
  list does not prove that there were no fires, and EFFIS lacks some small ones. A region that
  is only a country, `{'country': 'ESP'}`, is asked by its country: the burnt areas that EFFIS records in it, in seconds
  and without its outline, so a fire of the neighbour that crosses the border is not among them, and the final date
  (`finaldate`) is empty. They cite San-Miguel-Ayanz et al. (2012), [doi:10.5772/28441](https://doi.org/10.5772/28441).
- **A WFS**: `{'wfs': 'https://si.icnf.pt/wfs/areas_ardidas', 'layer': 'BDG:ardida_2022', 'cql_filter': 'AreaHaSIG >
  10000', 'name_field': 'Cod_SGIF'}` are the burnt areas of ICNF (Portugal) of 2022 of more than 10,000 ha.
  `cql_filter` goes to the server (GeoServer understands it), `filter` is an OGR SQL condition applied after the
  download, and `dissolve` joins all the features in one. The layers of a WFS are in its GetCapabilities.
- **A file on the web**: `{'url': ...}` (GeoJSON, GeoPackage, KML, a zipped shapefile...), with `layer`, `filter`,
  `name_field` and `dissolve`, e.g. the fire perimeters that REDIAM (Andalusia) publishes as files. A server whose
  certificate cannot be verified is not used: download the file yourself and give it as `{'file': ...}`.
- The answers of the services are kept 7 days, and the products of EMS for ever (each version has its own name).
  Downloads of more than 500 MB are refused. The Earth Engine app cannot download outside Earth Engine, so it does not
  have them; in QGIS, add the WFS or the file as a layer, which is a region.

### Biomes

A biome of RESOLVE Ecoregions 2017 ([Dinerstein et al., 2017](https://doi.org/10.1093/biosci/bix014)) is a region like
the others: `{'biome_id': 12}`, by its code (from 1 to 14, or 99, Rock and Ice: the table of
[ECOREGION and BIOME](#ecoregion-and-biome-ecoregions-and-biomes), or `list_classes('BIOME')`), or a list of them (a
polygon per biome); or `{'biome_at': [lon, lat]}`, the biome of the ecoregion at a point (none in the sea).

- Each biome is **the union of its ecoregions**, those of the table of classes of MonitorEO (so Rock and Ice, 99, is
  one too), with a tolerance of 100 m, and it is named by its English name (*Mediterranean Forests, Woodlands &
  Scrub*).
- **A whole biome spans continents**: the Mediterranean one is in five regions of the world, and the tundra and the
  boreal forests go round the world. Compute it **within another region** (`within`, below), or with MODIS or the
  climate, coarse pixels and an annual or monthly step. Its statistics and grids are in an equal-area projection
  ([Projection of the computations](#projection-of-the-computations)).
- **`within` cuts its outline.** For the pixels of a biome in a country, at the pixel of the layer `BIOME`, better use
  the country with a condition of `where` on the classes of `BIOME` (`{'variable': 'BIOME', 'sensor': 'RESOLVE',
  'classes': [12]}`), or the zones of the classes of `BIOME` ([ECOREGION and BIOME](#ecoregion-and-biome-ecoregions-and-biomes)).
- The results cite the ecoregions of RESOLVE (Dinerstein et al., 2017) as the region.

| Tool | How |
|---|---|
| Python, MCP server, command line | `{'biome_id': 12}`, `{'biome_at': [-3.3, 37.1]}`, `{'biome_id': 12, 'within': {'country': 'ESP'}}` |
| R | `mo_biome(12)`, `mo_biome(lon = -3.3, lat = 37.1)`, `mo_biome(12, within = mo_country("ESP"))` |
| Assistant | ask for it: *"annual NDVI of MODIS of the Mediterranean biome in Spain"* |
| QGIS | **Region**: **Biome at the center of the map**, the biome that contains the center of the canvas, only its part in the map extent |
| Earth Engine app | **Region**: **Biome**, clicking on the map: its part in the map view, with the limit of 100,000 km² of the app (more with MODIS or the climate: [large areas](#large-areas)) |

### Oceans and seas

The oceans and seas are the 101 **sea areas of the International Hydrographic Organization** (IHO, its *Limits of
Oceans and Seas*, with the Southern Ocean of Marine Regions), from the intersect of the Exclusive Economic Zones and IHO
sea areas, version 5, of [Marine Regions](https://www.marineregions.org) (Flanders Marine Institute, 2024,
[doi:10.14284/699](https://doi.org/10.14284/699), licence CC BY 4.0): its 572 parts (a sea by each exclusive economic
zone and by the high seas) dissolved by sea, in a public table of Earth Engine, the same for every tool, the Earth
Engine app too. (*IHO Sea Areas* itself, of 2018, has a licence CC BY-NC-SA 4.0: non commercial, share alike.)

- A sea is given by its **MRGID** (the identifier of Marine Regions: 3324, the Alboran Sea) or by its **English name**,
  in any case and with or without accents (`'Alboran Sea'`), or by a list of them (a result per sea):
  `{'sea': 3324}`, `{'sea': 'Alboran Sea'}`; or as the sea at a point, `{'sea_at': [-2.5, 36.0]}` (none on land).
- They are found by name without Earth Engine: `find_seas('alboran')` in Python and MCP, `mo_seas("alboran")` in R,
  `monitoreo seas alboran`, **Sea or ocean (IHO)** in QGIS and the app, or by asking the assistant. Each one comes with
  its area (km², that of Marine Regions) and its bounds.
- **The oceans are what is left of them out of their seas**: the North Atlantic Ocean has neither the North Sea nor the
  Mediterranean. And a sea may be several areas: the Mediterranean is nine (the Alboran Sea, the Balearic (Iberian)
  Sea, the Ligurian, Tyrrhenian, Adriatic, Ionian and Aegean seas, and its Western and Eastern basins), given as a
  list; `find_seas('mediterranean')` gives its two basins.
- The polygons are simplified to about 100 m (0.001°) and, those of more than 100,000 km², to about 1 km (0.01°), as
  those are computed on pixels of 1 to 10 km: their areas change by 0.07 % in the median, and up to 4 % in the seas
  of fjords and deltas of high latitudes (the Norwegian, Laptev and Beaufort seas).
- **Only some variables have data over the open sea**: of the catalog, the chlorophyll-a of MODIS (`Chl-a`, sensor
  `Modis`: the Ocean Color L3SMI of Aqua and Terra, 4.6 km; in the copy of the Earth Engine data catalog of MonitorEO
  its images end on 30 November 2025, and a later period warns of it). The rest of the catalog is of the land (the
  land products of MODIS, ERA5-Land, TerraClimate, CHIRPS, WorldClim...), and Sentinel-2 and Landsat only see the
  coastal waters (Sentinel-2, [up to 20 km from the shore](https://sentinel.esa.int/web/sentinel/user-guides/sentinel-2-msi/revisit-coverage),
  and the Mediterranean and the closed seas): their results over a sea say so in a warning. Other data of the sea can be computed by their ID
  ([Earth Engine data by its ID](#earth-engine-data-by-its-id)), e.g. the sea surface temperature of NOAA OISST,
  `NOAA/CDR/OISST/V2_1`.
- **The whole Mediterranean Sea** is one more region, `{'sea': 1905}` or `{'sea': 'Mediterranean Sea'}` (MRGID of the
  [gazetteer of Marine Regions](https://www.marineregions.org/gazetteer.php?p=details&id=1905)): its 10 sea areas of the
  IHO (the Western and Eastern basins, the Alboran, Balearic, Ligurian, Tyrrhenian, Adriatic, Ionian and Aegean seas and
  the Strait of Gibraltar; not the Sea of Marmara) joined, with a value per step and not one per area. The searches of
  *Mediterranean* give it first. A list of seas, instead, gives a result per sea.
- Most seas (75 of the 101) have more than 100,000 km²: they are [large areas](#large-areas).
- The results of a sea cite Marine Regions, with its credit line.
- **The table carries its attribution**: every sea of the public table of Earth Engine
  (`projects/ee-ugr-default-project/assets/monitoreo/seas_iho`) has the properties `source`, `citation`, `doi`,
  `license` (`CC-BY-4.0`), `license_url` and `modifications` (what MonitorEO changed: the dissolution by sea, the
  repairs, the simplification and the rounding of the coordinates), which stay with the geometries exported from Earth
  Engine; the asset has them too, with a `description` and the disclaimer of Marine Regions (the data have no legal
  value and are not meant for navigation). The original data and their current versions are at
  [marineregions.org](https://www.marineregions.org).

| Tool | How |
|---|---|
| Python, MCP server, command line | `{'sea': 3324}`, `{'sea': ['Alboran Sea', 'Balearic (Iberian Sea)']}`, `{'sea_at': [-2.5, 36.0]}` |
| R | `mo_seas("alboran")`, `mo_sea(3324)`, `mo_sea(lon = -2.5, lat = 36)` |
| Assistant | ask for it: *"monthly chlorophyll of MODIS in the Alboran Sea in 2020"* |
| QGIS | **Region**: **Sea or ocean (IHO)** (search by name) or **Sea at the center of the map** |
| Earth Engine app | **Region**: **Sea or ocean (IHO)**, by name or clicking on the map |

### A region within another (within)

Any region takes `within`, another region with an area: of each polygon only its part inside it is kept, and those
outside it are left out. The Mediterranean biome in Spain is `{'biome_id': 12, 'within': {'country': 'ESP'}}`, and the
Sierra Nevada National Park in the province of Granada, `{'wdpa_id': 389011, 'within': {'admin2': 141938}}`.

- The region of `within` is any of those above (also with its own `within`); a point needs a radius (`buffer`).
- The intersection is computed with a tolerance of 100 m. With a biome, only its ecoregions that touch the region of
  `within` are joined, which makes it much cheaper.
- The title of the results adds *within* and the other region, and their references include those of it (e.g. FAO GAUL
  for a country).
- In R, `mo_biome(12, within = mo_country("ESP"))` or, with any region, `r <- mo_wdpa(389011); r$within <-
  mo_admin(141938, level = 2)`; in QGIS and the Earth Engine app, the biome is cut this way to the map view.

### Projection of the computations

The statistics of a region (series, statistics of a map, areas by class) are computed on square pixels of a projection
in metres, and the GeoTIFFs are in it with `crs='auto'`, the default:

- the **UTM zone** (WGS 84) of the centre of the region;
- or **EPSG:6933** (WGS 84 / NSIDC EASE-Grid 2.0 Global, equal area), if the region spans **more than 40° of
  longitude**, where a UTM zone would distort it: a whole biome, Russia, the Mediterranean Sea. Spain with the
  Canary Islands spans some 22°: UTM. The tools give it to Earth Engine by its definition (its WKT), as Earth Engine
  does not recognise the code EPSG:6933; the answers, the READMEs and the GeoTIFFs name it EPSG:6933. Before monitoreo
  0.3.65 (QGIS plugin 0.3.55), the computations of these regions failed with *"Projection: The CRS of a map
  projection could not be parsed"*.

A region across the meridian of 180° (an island or a unit of Fiji) is measured by its real width, not by its bounds in
longitude and latitude (which then go from -180° to 180°): a small one keeps the UTM zone of its centre.

With another `crs` (e.g. `crs='EPSG:25830'`), the GeoTIFFs are in that one. The Earth Engine app uses the same rule.

### Large areas

A region of **more than 100,000 km²** (its biggest feature: a country, a biome, most seas) is a large area: its series,
trends, comparisons, statistics, areas by class and the maps to download are computed by default on pixels of **1 to
10 km**, those that give about a million pixels (ten million for the areas by class), rounded to 1, 2, 5 or 10 km, and
never finer than those of the data. The smaller regions keep the pixel of the data, or a bigger one for about a million
pixels, as before.

| Region | km² | NDVI of MODIS (250 m) | Chl-a of MODIS (4.6 km) |
|---|---|---|---|
| Alboran Sea | 54,482 | 250 m (not a large area) | 4.6 km |
| Spain | about 506,000 | 1 km | – |
| Mediterranean Sea – Western Basin | 475,507 | 1 km | 4.6 km |
| North Atlantic Ocean | 34,363,916 | 10 km | 10 km |

- A `scale` (statistics) or `resolution` (maps) given is used as it is, e.g. `scale=250` for the NDVI of MODIS on its
  own pixels, which takes longer and spends more EECUs.
- The maps on the screen (map layers) are drawn by Earth Engine at the scale of the zoom: the rule is not for them.
- In the Earth Engine app, a large area (up to 100 million km², every ocean) is computed only with data of pixels of
  250 m or more (MODIS, the climate); Sentinel-2 (up to 5,000 km²) and Landsat (up to 100,000 km²) keep their limits.

## Period and season

- **Period**: first and last day, both included, as `YYYY-MM-DD` (`'2022-01-01'`, `'2023-12-31'`).
- **Season** (optional, `season`): only those days of each year, as `['MM-DD', 'MM-DD']`. `['06-01', '09-30']` is the
  summer of each year; `['11-01', '02-28']` crosses the year and counts in the year in which it starts.

### The names of the seasons

A season that crosses the new year belongs to two years, and its name says both: with `['10-01', '06-30']` and the annual
step, the value from October 2022 to June 2023 is **2022-23** in the charts, the tables, the warnings, the key lines of the
assistant and the results viewer. The snow of 2022-23 is that of the winter of 2023, not that of 2022, which is 2021-22; and a
trend of 25 years «2000-01 to 2024-25» has 25 seasons. If the period starts or ends inside a season, the part of it that is
left has the name of the whole one (from 1 January 2000, the first one is 1999-00).

In the charts with an annual step, the label of each year or season is under its point, which is on the first day of its
season: with `['07-01', '10-31']`, the value of 2020 is on 1 July 2020 and so is its label. When they do not all fit, one in
every few is written.

The files keep numbers and dates, so that any program can read them: in the CSV, `date` is the day on which the season
starts (`2022-10-01`), and the columns of years (`first_year`, `last_year`) have the year in which it starts (2022).
The other steps (months, 16 days) and the seasons inside a year keep their dates.

### The dates of the data

Each collection of images has its dates. The Sentinel-2 of MonitorEO is its surface reflectance
(`COPERNICUS/S2_SR_HARMONIZED`, Level-2A, SR), which starts on 28-3-2017, although the reflectance at the top of the
atmosphere of Sentinel-2 in Earth Engine (`COPERNICUS/S2_HARMONIZED`, Level-1C, TOA, without atmospheric correction)
starts in June 2015; and some collections ended (`MODIS/MOD09GA_006_NDWI`, the daily NDWI of MODIS, in February 2023:
without a collection, the NDWI of MODIS is that of the 8-day reflectance of Terra, `MODIS/061/MOD09A1`, which goes on;
the daily one, only when its collection is given). Every
tool checks the period against them before computing, with the dates of the copy of the index of the
[Earth Engine data catalog](https://developers.google.com/earth-engine/datasets) that MonitorEO keeps (refreshed at
each release):

- a period that **ends before the first image** of the data, falls between Landsat 5 and Landsat 8 (from May 2012 to
  March 2013) or **begins after today** (whatever the data) is an error that says the dates of the data;
- a period that **begins before the first image**, or ends (or even begins) after the last image of data that ended in
  that copy, is computed with a warning that those days have no data (Earth Engine may have added images since the copy,
  as it does every year with TerraClimate), e.g. for a series of the NDVI of Sentinel-2 from 2016 to 2026: *The images
  of COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR)) start on 2017-03-28: the period asked for
  begins on 2016-01-01, so its first 15 months have no data.* Each tool shows it: in the answer (`warnings`) and as a
  Python warning, as an R warning, in a `WARNING:` line of the command line, in the message bar and the window of the
  result in QGIS, in a notice of the assistant and over the result of the Earth Engine app. Those of a condition of
  `where` (**Only the pixels where**) begin with *where, the condition on NDVI (Sentinel-2): ...*: they are about the
  variable of that condition, not the result.

The results also say which data their values come from (`data_source`): the Earth Engine collections and their title,
with their product level; their charts say it in a line under them, and **How it is computed** of the reports and of the
assistant in **Data source**, e.g. *Data: COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))*. That
of Landsat names the collections of the period: *LANDSAT/LC08/C02/T1_L2 and LANDSAT/LC09/C02/T1_L2 (USGS Landsat 8 and 9
Level 2, Collection 2, Tier 1)* from 2016. `describe_variable` (`mo_describe()` in R, `monitoreo info` in the command
line) gives the first and last day of the images of a variable, `data_dates` (`end` empty: they go on), and its
`data_source`. The data of Earth Engine given by their ID are checked with the dates of their record of the Earth Engine
data catalog, if they have one (not in the Earth Engine app, whose copy of the index only has their years); their last
image is the day before the end of the extent of the record, which for a yearly collection is the end of its last year
(`ESA/WorldCover/v200`, of 2021, ends on 2022-01-01). The maps of each step of a result that the assistant (**Date**,
**▶ Play**) and the QGIS plugin (**Map of**) offer are only those with images of the data.

### The order of the warnings

A result can have several warnings. Every tool gives them in this order, whatever the order in which they were found:

1. **What may change the conclusion**: a trend that is no longer significant with MK-AR1 (the Mann-Kendall test for years that
   depend on the one before), one that depends on the metric of each year (mean or median), a trend that changes within the
   period, a control that changed too, hectares counted on only a part of the region, a jump of the sensor or of the hour of its images, the tide...
2. **How much of the region and of the period has data**: steps that see a part of the region or a few days, days without
   images, small zones, and any other warning.
3. **Notes about the sensors**: the later images of Landsat 7, the Landsat 5 images left out for their faults.

The order says what to read first, not that the last ones do not matter: a step seen in part can also move a trend.

In a [table of trends by zones](#trends-by-zones-does-the-trend-depend-on-the-elevation) there is **one warning of each kind for
all the zones**: the years that every zone shares, and then only those of some (*Also in some zones: 1988, 1995 in Trees*). If
they share none, those of each zone (*By zones: 1992 in Cropland; 2014 in Trees, Grassland*). The percentage and the dates of a
year are those of the zone that sees the least of it, and each list names a few and says how many more there are. The
complete list, with each step of each zone, is in `partial_steps` of the answer of the package and in the attribute
`partial_steps` of R; the MCP server gives the 40 steps with the least data and how many there are (`partial_steps_total`).

In the answers of the package and the MCP server, `main_warnings` is how many of the first `warnings` are of the group 1. The
[assistant](Assistant) shows those and folds the others. The command line prints the warnings at the end of the
computation, not while it runs.

### The gaps inside a collection

A collection can have gaps between its first and its last image. The chlorophyll of MODIS-Aqua in Earth Engine
(`NASA/OCEANDATA/MODIS-Aqua/L3SMI`), for example, has no images from 1-7-2021 to 24-8-2021, from 1-11-2021 to 3-12-2021 nor
from 1-4-2022 to 14-4-2022: the annual mean of 2021 comes from 275 of its 365 days, without most of the minimum of the summer.
MonitorEO compares the images of each step with those that it should have by the **calendar of the collection** (one a day, a
month or every 4, 8 or 16 days), not with those of the other years, so that a leap year or a new satellite is not taken for a
gap:

- **When it is a gap**: the step has less than **80 %** of its images (less than 95 % in a sum; of 3 or 4 images, when more
  than one is missing). Both limits are conventions of MonitorEO, not thresholds of the literature.
- **Landsat, Sentinel-2, ECOSTRESS and MAIAC** have no fixed number of images: for them, what counts is the days of the step in the
  dates of their data. With Landsat, 2012 and 2013 are marked (between Landsat 5 and Landsat 8: 2013 has 289 of its 365 days,
  79 %), and 1984; with Sentinel-2, 2017, which begins on 28 March. The gaps of these collections in a place (clouds, orbits)
  show in `n_images` and with `image_count`.
- **In a time series** the value stays, with a warning (*275 of its 365 images*), a hollow diamond in the charts and `partial`
  1 in the CSV. A step without any image has no value, and the warning names it too.
- **The trends, the standardized anomalies, the comparisons, the recovery and the breaks leave those steps out**, in the
  tables and in the maps. If too few years are left, an error says so.
- **Only a warning**: the maps of the mean of several years or months (`temporal='annual'` or `'monthly'`), the animations (not in
  the Earth Engine app) and the comparisons of all the images of two periods (`temporal='period'`).
- **Not checked**: the map of a single period (`temporal='period'`) and the data given by an ID that is not in the catalog of
  MonitorEO.

Leaving them out is not always what gives the smallest error. With the gap of 2021 simulated in each year of a whole series,
the mean error of Sen's slope is smaller without that year in the very seasonal variables (land surface temperature: 0.08
against 0.11 °C per decade), and larger in the less seasonal ones (chlorophyll: 0.006 against 0.003 mg m⁻³ per decade),
because a year is lost too. MonitorEO leaves it out because the bias does not show in the result, and a missing year does. Two
ways of not losing it: a `season` without the gap (from February to April, 2021 is whole), or `deseasonalize`, which computes
the year from its other months.

## From the pile of images to a number: metric and statistic

A time series summarizes the data twice:

1. **In time, at each pixel** (`metric`): the images of each step (`step`) are reduced to one per pixel. Steps:
   `'daily'` (each day with images), `'16-day'` (blocks of 16 days from 1 January), `'monthly'` and `'annual'`.
2. **In space, over the region** (`stat`): the pixels of that image are reduced to one value per polygon.

Metrics and statistics, for **any continuous variable** of the catalog (all but the categorical layers, `ECOREGION`
and `BIOME`): `mean`, `median`, `min`,
`max`, `std` (standard deviation), `cv` (coefficient of variation, in %) and percentiles `pN` (`p5`, `p25`, `p75`,
`p95`, `p2.5`...); as a metric, also `sum`, `count` and `mode`. Each row of the time series also carries `n_images`, the
images of that step over its region (of the sum of ET and LE, those with some of their 8 days in it), and `n_pixels`, the valid pixels that went into the value: a value with few pixels (almost all
cloudy) is unreliable. With several regions in one call, such as a place and its control, `n_images` counts those of each region apart, the same as when it is
computed alone. Until version 0.3.176 of the package, each region had the images of all of them together: 73 instead of 36 and 37 in the marshes of Santoña and Urdaibai in
the summer of 2017 (WAVI of Sentinel-2). `n_images` counts scenes, not days: a region on two tiles of Sentinel-2 has two images in each pass. `n_pixels` is [not an area](#n_pixels-is-not-an-area). The snow cover frequency (SCF) and the cloud frequency (CF) only have the mean of their images
as the metric, the snow cover days (SCD) the metric `days` and the snow melt-out day (SMOD) the metric `melt`, but any statistic over the region and between years; the fixed layers (elevation, slope, TWI,
WorldClim) have no images nor metric, only the statistics of their map over the region (`region_stats`). The
categorical layers (`ECOREGION`, `BIOME`) have class codes: their statistic over the region is the majority class
(`mode`) or the number of pixels (`count`), and the area of each class is given by `area_by_class`
([ECOREGION and BIOME](#ecoregion-and-biome-ecoregions-and-biomes)).

### n_pixels is not an area

`n_pixels` tells how much data a value has. It counts each valid pixel that the region touches as a whole one, also those of
its edge, of which only a part is inside. Do not multiply it by the area of a pixel: the result is larger than the region, the
more so the coarser the pixel and the smaller or more irregular the region. In Aigüestortes National Park (Pyrenees),
756 pixels of the snow of MODIS would be 18,900 ha at their nominal 500 m, or 16,200 ha at the 463 m they really measure, and
the park has 13,900 ha: the parts of those pixels inside it add up to 646 whole ones.

The mean of the region is not affected: there each pixel weighs by the part of it that is inside. For hectares, use
[`area_by_class`](#area-by-class), which adds only the part of each pixel inside the region; for the part of the region
with data, the column `coverage`.

### Standard deviation and coefficient of variation

They measure how much the values vary: those of the images of each pixel (as `metric`), those of the years (as
`interannual`, see [Maps](#maps-aggregation-over-time)) or those of the pixels of the region (as `stat` of the time
series, trends and comparisons, or in `stats` of `region_stats`).

- **Standard deviation** (`std`): that of the population (Earth Engine `stdDev`), in the unit of the variable.
- **Coefficient of variation** (`cv`): 100 × standard deviation / mean, **in %** (Pearson, 1896,
  [doi:10.1098/rsta.1896.0007](https://doi.org/10.1098/rsta.1896.0007)). It compares the variability of places or
  variables with different means. It has a meaning for variables with a true zero and positive values (precipitation,
  NDVI of vegetation, albedo, evapotranspiration), not with a mean near 0 (an index around 0, a temperature in °C):
  there it soars and means nothing. Where the mean is 0 it has no value. With a negative mean it is negative (σ / μ,
  as Pearson defined it).

The units of the results say so: a coefficient of variation is in `%` (`[%]` in the tables and axes), and the results
with it cite Pearson (1896).

```python
# How much the annual precipitation changes from year to year on each pixel (coefficient of variation between the
# years, in %), and its mean, median and percentile 90 over the Sierra Nevada National Park
mo.region_stats({'wdpa_id': 389011}, 'PRECIP', 'TerraClimate', '2001-01-01', '2020-12-31', metric='sum',
                temporal='annual', interannual='cv', stats=['mean', 'median', 'p90'])
# The coefficient of variation of the NDVI of the pixels of the park each month (its spatial heterogeneity)
mo.time_series({'wdpa_id': 389011}, 'NDVI', 'Modis', '2020-01-01', '2020-12-31', stat='cv')
```

**Pixel size of the time series.** By default, that of the data; in large regions, a larger one (10, 20, 50, 100... m)
so that the largest has about a million pixels: the Sierra Nevada National Park with Sentinel-2 is computed with 50 m
pixels. It can be set with `scale` (meters).

### A line per year over the days of the year

A time series of several years can be drawn with **a line per year** over the days of the year (from January to
December), to compare the years at a glance: when the snow comes and goes, how green each spring is, which summer was
the hottest. The newest year is the darkest and thickest line, as the day-of-year charts of geemap (Wu, 2020); the CSV
has the **year** and the **day of the year** (1-366) of the first day of each step. It needs a step shorter than a
year (16 days, a month or a day with images). Each line is a calendar year, so a season that crosses the new year (the
snow of October to May) is split between two lines. With several polygons, the PNG draws the first four, a panel each,
and the Earth Engine app a chart for each; the CSV has them all. The y axis goes from the data, or from `ylim` (its
minimum and maximum, e.g. `ylim=(-1, 1)`). To sum up the years in a single line, see the
[seasonal profile](#seasonal-profile-of-one-or-two-variables).

### Seasonal profile of one or two variables

The lines of the years compare them; the **seasonal profile** sums them up: **a line per variable**, the course of a
typical year. For each step of the year (each month, each 16-day period or each calendar day), the values of that step
in the years of the period are reduced with a **metric between the years** (`interannual`, with `doy`): e.g. the
median NDVI of each month of 2018-2024 is, for January, the median of the 7 values of January, one per year, and so on
for each month. You choose the metric:

- `mean`, `median`, `min`, `max` and the percentiles `pN` (`p25`, `p75`...; with linear interpolation between the two
  closest years, as `numpy.percentile`): the typical year, or its range (minimum and maximum, p25 and p75).
- `std`, the **sample** standard deviation of the years (divided by n − 1, whereas the other `std` of MonitorEO, those
  of Earth Engine, are of the population, divided by n; it needs 2 years), and `cv`, the coefficient of variation,
  100 × std / |mean|, in % (it needs 2 years and a mean other than 0): how much each step of the year changes from year
  to year (see [Standard deviation and coefficient of variation](#standard-deviation-and-coefficient-of-variation)).

So a profile reduces three times: `metric`, the images of each step on each pixel; `stat`, the pixels of the region;
and `interannual`, the years. `metric='mean', stat='mean', interannual='median'` is, for each month, the median over
the years of the spatial mean of the monthly mean.

**The step of the year** is what the years share:

- monthly (`step='monthly'`): the month, 1 to 12. A season that starts and ends in the same month and crosses the
  new year (a hydrological year from 15 October to 14 October) has two parts of that month in each year, kept apart:
  `10` (`Oct 1-14`) and `10-15` (`Oct 15-31`);
- 16 days (`step='16-day'`): the number of the 16-day period from 1 January (0 is 1-16 January, 1 is 17 January to
  1 February...), or from the first day of the season if there is one. When the period starts after that day (from
  1 January with a season from 1 November), the steps of its first year start on its first day: each one goes with the
  closest period of the other years (1 January with the period of 4 January, 1 November + 64 days);
- daily (`step='daily'`, the days with images): the calendar day (`MM-DD`), with the years that have images that day.

Each step is drawn on a day of the year (1-366, `doy`): a month on the day of its first day (the median of those days
in the years, as a leap year moves them by one day); a 16-day period on that of its first day in a year of 365 days
(after 31 December it goes on from 1 January: a winter from 1 November is drawn from November to March, not in
summer); a calendar day on its day in a leap year, so that 29 February (60) and 1 March (61) stay apart. Each one has
its name (`label`: `Jan` to `Dec`, or a day such as `Jan 17`). `n_years` says how many years had a value in that step:
the value of a few years says less of a typical year. A step without a value in any year stays, empty, with `n_years`
0. The x axis goes from January to December, so a season that crosses the new year (the snow of October to May) starts
on the right of the chart and ends on its left. Polygons of the same name (a protected area with several
designations) stay apart: the second one is `Sierra Nevada (2)`, as in the results viewer.

**Two variables, two y axes.** `other_variable` (and `other_sensor`, by default that of `other_collection` or the only one it has, else that of the first one, and
`other_collection`, when several collections have it: e.g. `MODIS/061/MYD09A1`, the NDWI of MODIS of Aqua) adds a
second variable of the catalog on the **right axis**: e.g. the NDSI and the NDVI, to see when the snow goes and the
vegetation greens. It is computed exactly as the first one: the same region, period, season, step, metric, statistic,
pixel filters (`quality`), conditions of the study area (`where`) and rule for the pixel size (each variable with its
own pixel: `scale_m` in the CSV), with the rules of its catalog entry (the SCF and the CF only take the metric `mean`, the snow cover days, SCD, the metric `days`, and the snow melt-out day, SMOD, the metric `melt`).
It is a variable of the catalog with dates: not a fixed layer, nor data of Earth Engine by its ID (the first variable
can be one). With `other_variable` and no `interannual`, the metric between the years is the median. In the chart the
first variable is the blue line, on the left axis, and the other one the red line, on the right axis, each axis label
in the colour of its line, with both names in the legend.

The pixel filters chosen are the same for both variables, each one as they apply to it: with the NDSI and the NDVI,
`quality={'snow': 'auto'}` keeps the snow in the NDSI, which measures it, and removes it from the NDVI (see
[Per-pixel filters](#per-pixel-filters)); the README and the report give the discarded pixels of each one. With the
SCF or the CF on the left axis, whose filters are fixed, the variable of the right axis takes the filters chosen:
`quality`, or the default ones, in Python, R, the command line and the MCP server; in the QGIS plugin and the Earth
Engine app, those checked before choosing the SCF or the CF (their own filters are greyed out). The QGIS plugin gives each
axis the filters chosen without that of what its variable measures, as `'auto'`, and the Earth Engine app does so for
the right axis (the left one takes the filters of the panel, which unchecks that of what its variable measures): the
snow filter that the NDSI unchecks still removes the snow of the NDVI on the other axis, also after the SCF, the CF or
data by their ID.

**The y axes**: by default, **each axis fits its own variable**: it goes from the minimum to the maximum of the values
of that variable in the chart (with the small margin of the chart), not forced to include 0, so that the seasonal
changes of each one can be seen, whatever its scale (e.g. the NDSI of MODIS, the NDSI snow cover of MOD10A1 and
MYD10A1, from 0 to 100, next to the NDVI). `ylim` and `other_ylim` set the minimum and maximum of the left and right
axes when you want them, e.g. `ylim=(-1, 1)` to compare the same index in several charts.

**What it gives**: the chart (the PNG, a panel for each of the first four polygons; the Earth Engine app, a chart for
each) and the CSV of the profile (what the chart shows), a row per polygon, variable and step of the year: `region`,
`variable` (its name and sensor, e.g. `NDVI Sentinel-2`), `part` (the step of the year: `1`-`12`, `0`, `1`... or
`MM-DD`), `doy`, `label`, `value`, `n_years`, and how it was computed: `sensor`, `step`, `metric`, `stat`,
`interannual`, `unit` (that of the variable of the row, in UDUNITS) and `scale_m`. The values of each year stay in the
result (`rows` in Python, each with its `variable` when there are two). It needs a step shorter than a year, and it
cites the references of both variables.

```python
# The median of the years of the monthly NDSI (left axis) and NDVI (right axis) of Sentinel-2 in the Sierra Nevada
# National Park, 2018-2024: when the snow goes and the vegetation greens
mo.time_series({'wdpa_id': 389011}, 'NDSI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='monthly', doy=True,
               interannual='median', other_variable='NDVI', quality={'snow': 'auto'}, chart='ndsi_ndvi.png')
# How much the NDVI of each month changes from year to year (coefficient of variation between the years, in %)
mo.time_series({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='monthly', doy=True,
               interannual='cv')
```

## Maps: aggregation over time

A map is the variable summarized over time at each pixel, with `metric` (the median by default) and:

- `temporal='period'`: the metric of all the images of the period.
- `temporal='annual'`: the metric of each year and then, across years, `interannual` (any metric: `mean`, `median`,
  `min`, `max`, `std`, `cv`, `pN`...). E.g. `metric='max', temporal='annual', interannual='median'` is the median of
  the annual maxima, and `metric='mean', temporal='annual', interannual='cv'`, how much the annual mean changes from
  year to year, in %.
- `temporal='monthly'`: the same with each month.

The maps of a standard deviation or a coefficient of variation take their colours from their own range (the percentiles
1 and 99 of the map: see [Map colours](#map-colours)), not from that of the variable; if Earth Engine cannot compute it,
from 0 to 100 % the coefficient of variation and from 0 to half the range of the variable the standard deviation.

Maps are obtained in three ways:

- **Earth Engine tiles** (`map_layer`): an XYZ URL for QGIS, Leaflet or any viewer. They last a few hours and only have
  colors, not values.
- **GeoTIFF on your computer** (`download_image`): float32, NoData −9999, in the UTM coordinate system of the center of
  the region or, if it spans more than 40° of longitude, in EPSG:6933 (`crs='auto'`: see
  [Projection of the computations](#projection-of-the-computations)), or another (`crs='EPSG:25830'`), with the pixel
  of the data or that of `resolution`. Earth Engine computes it by tiles, so it is good for small or medium regions (a
  few million pixels).
- **GeoTIFF in Google Drive** (`export_image`): with no limit of size or time, for large regions at full resolution.

The map of a categorical layer (`ECOREGION`, `BIOME`) has the colour of each class and the **legend** of the classes in
the region instead of a colour ramp, and its GeoTIFF, the codes of the classes, with their names in the README
([ECOREGION and BIOME](#ecoregion-and-biome-ecoregions-and-biomes)).

### Map colours

A **change** (the slope of a trend, a difference between periods, a z) has a ramp symmetric around 0: from red (less) to
green (more), or, for a **temperature** (`LST`, `LST_NIGHT`, `TMEAN`, `TMIN`, `TMAX`), from blue (cooler) to red (warmer), the
usual colours of the maps of warming, which people who do not tell red from green can read too. For the aerosols (`ARSL`), the
albedo (`ALBEDO`) and the cloud frequency (`CF`), whose increase is neither good nor bad by itself, it goes from purple (less) to orange (more). For the chlorophyll of the water (`NDCI`,
`Chl-a`), whose increase is often a problem, it goes from blue (less) to brown (more), without the green that reads as an improvement.

The **pixels of the region without data** have no colour: in a figure (`map_figure`) they are hatched in grey, with «no data» and
their percentage of the region in the legend, and in a preview they are grey. In the tiles, in QGIS and in the Earth Engine app
the background map shows there. The result says that percentage and its possible cause (`no_data`): the filters removed those
pixels from every image, or no image has a value there. For a variable where having no value is a result (a pixel that did not
burn), the legend says «no value» and the grey has no stripes. The pixels that the conditions (`where`) leave out are not counted nor painted grey, nor are those of the maps
of only the significant pixels, where what is missing is not a gap of the data.

The colour ramp of every map is **stretched between the percentiles 1 and 99 of its own values over the region**: the
first colour for the lowest 1 % of the pixels, the last one for the highest 1 % and, between them, the ramp of the
variable. So a few extreme values (a cloud the filters left, the shore of a reservoir) do not take most of the ramp,
and each map shows its own contrasts (before, the percentiles 5 and 95). It holds for every map
with a colour ramp: the tiles and their previews (`map_layer`), the figures (`map_figure`), the maps of trends
(`trend_map`) and comparisons (`compare_map`), the colours of a GeoTIFF (`download_image` and `download_comparison`:
those of its preview, its README and its QGIS style), the geemap maps, those of the reports, the
[results viewer](Results-viewer) and the [Earth Engine app](Earth-Engine-app). The true colour keeps its percentiles 2
and 98 by default, of the three bands together ([True colour](#true-colour-rgb-of-the-images)).

- **Every date, the same range**: the map of each step of a series (the dates of the map of the
  [assistant](Assistant#maps), the time slider of geemap) and each frame of an animation (also in the app and in QGIS)
  take by default one ramp for all of them, so that the same colour is the same value on every date and they can be
  compared. That of an animation and of the time slider goes **from the lowest of the percentiles 1 to the highest of the
  percentiles 99 of all the frames**, so an abrupt change (a lava flow, a fire, a felling) shows before and after. Until the
  version 0.3.175 it was that of the map of the whole period, which, with more years after the change than before, left almost
  every frame of before in the last colour. That of the dates of the assistant is still that of the map of the whole period.
  The limit of this rule: a single frame with clouds left, or with few pixels, can widen the range of all of them; then give
  `vmin` and `vmax`, or narrower `percentiles` (`[5, 95]`). To give
  each frame its own range, from its own values and written in its label or on the frame (the patterns of each date
  show better, but the same colour is no longer the same value on two dates): `same_colours=False` (`--own-colours` in
  the command line, the checkbox **Same colours in every frame** unchecked in the app and in QGIS). `vmin` and `vmax`
  together always give one range to all of them. In the assistant, the dates of a sum, a count or days keep each its
  own range (that of the whole period would be many times bigger), and the true colour its own stretch.
- **Symmetric around 0**: Sen's slope and the z of a trend, and the difference of two periods, go from −m to m, with m
  the largest of |p1| and |p99|, so that 0 (no change) is the colour in the middle. With only one end given (`vmin` or
  `vmax`), the other one is its symmetric around 0.
- **The logarithmic scale of the chlorophyll**: the chlorophyll a of the sea spreads over several orders of magnitude and
  its distribution is about log-normal ([Campbell, 1995](https://doi.org/10.1029/95JC00458)): on a linear scale, a few very
  rich coastal waters take almost the whole ramp and the open sea is left in one colour. In the maps of the `Chl-a` of
  MODIS whose maximum is at least 10 times their minimum (both above 0), the colours are on a **logarithmic scale**:
  multiplying the concentration by the same number moves the same along the ramp. The colours change, never the values.
  The legend and the result say it («on a logarithmic scale»; `log` in `stretch`), and the number in the middle of the
  bar is the one halfway on that scale (1 between 0.1 and 10). With a smaller range, with a `palette` of yours, in the
  standard deviation and the coefficient of variation, in the differences and in the trends, the scale is linear. So is
  that of the `Chl-a` of Sentinel-2: its model can give negative values, which have no logarithm. The palette of the
  result has 50 to 256 colours, evenly spaced in value, so that any program paints it right; beyond about 500 times the
  minimum, the lowest values have less contrast than an exact logarithmic scale would give them (the bar of the legend
  shows it as it is).
- **The blue of the vegetation indices is only for the values below 0** (`NDVI`, `EVI`, `MSAVI2`, `LAI`, `CLre`, `CLreB7` and `WAVI`):
  the blue at the start of their ramp goes from the minimum of the map to 0, and from 0 (or from the minimum, if higher) to the
  maximum the ramp goes from brown to dark green. A map without negative values has no blue. Before, blue was the colour of the
  lowest value of each map, whatever it was, and a lava flow with an NDVI of 0.02 looked like a lake. The blue is **not a water
  mask**: water usually has a negative NDVI, but so do snow, clouds left and some dark surfaces, and turbid water or water with
  algae can have a positive one. For the water there are the `NDWI` and the [area by class](#area-by-class). The standard
  deviation and the coefficient of variation of these indices have no blue.
- **The `NDWI` of MODIS** (that of Gao, of the moisture of the vegetation) has the ramp of the `LSWI`: the driest vegetation is white
  or brown, not blue.
- **The ramp of the chlorophyll** (`Chl-a` and `NDCI`) is *algae* of cmocean, from light green to a very dark green ([Thyng et al.,
  2016](https://doi.org/10.5670/oceanog.2016.66)): its lightness always goes down, in similar steps, so that its order is
  read also without telling red from green, or printed in grey. The former one went from blue to orange and to green.
- **Fixed scales**: the tau of a trend (−1 to 1) and its p-value (0 to 0.1); the maps of classes (land cover,
  `ECOREGION`, `BIOME`: the colour of each class), the burn severity classes (dNBR, RdNBR) and the style of the RBR
  GeoTIFF. The SCF and the SCD follow the stretch like any other variable: for the whole scale of the SCF, 0 to 100 %,
  `vmin=0` and `vmax=100`.
- **How to change it**: `percentiles` (two numbers, 0 ≤ low < high ≤ 100: e.g. `[2, 98]`; `[5, 95]` gives more
  contrast, `[0, 100]` the whole range) and `vmin` and `vmax`, the values of the first and of the last colour (with only
  one of them, the other end comes from its percentile; if that end given goes beyond the other one, e.g. `vmin=0.9` in
  a map whose percentile 99 is 0.8, it is an error that says so: see [Troubleshooting](Troubleshooting#data)). They
  are `percentiles=[2, 98]` in
  [Python](Python-package#the-colours-of-the-map), `percentiles = c(2, 98)` in [R](R-package#the-colours-of-the-maps),
  `--percentiles 2 98`, `--vmin` and `--vmax` in the [command line](Command-line#the-colours-of-the-maps),
  `percentiles`, `vmin` and `vmax` in the tools of the [MCP server](MCP-server#the-colours-of-the-maps), the box
  «Colours: percentiles … or min … max … Apply» over the map of the [assistant](Assistant#the-colours-of-the-maps) and
  **Colour range** in the [QGIS plugin](QGIS-plugin#the-colours-of-the-maps) and in the map options of the
  [Earth Engine app](Earth-Engine-app#the-colours-of-the-maps).
- **The result says it**: every result with a map has `stretch`, how its colours were stretched: `method`
  (`percentiles`; `given`, `vmin` and `vmax`; `mixed`, one of them; `catalog`; or `fixed`), `percentiles` and `text`.
  The legend, the README (e.g. «Colours: 0.12 to 0.63: stretched between the percentiles 1 and 99 of the values of the
  map over the region»), the reports and the viewer say the range and how it was computed. If Earth Engine cannot
  compute the percentiles (big regions and long periods run out of memory) or the map is quick (`quick`), the colours
  take the range of the variable in the catalog, and the result says so; in an animation or in the maps of each date,
  if it fails in every frame, the range of the catalog for all of them, and if only some have no values, `stretch` lists
  them (`catalog_frames`, from 1) and its text says so.

```python
# the median NDVI of the summer between its percentiles 2 and 98, instead of 1 and 99
mo.map_layer({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', percentiles=[2, 98])
# an animation with each frame with its own colours, to see the patterns of each year (by default, the same in all)
mo.timelapse({'wdpa_id': 389011}, 'NDVI', 'Modis', '2001-01-01', '2024-12-31', path='ndvi.gif', same_colours=False)
```

### True colour (RGB) of the images

The map of an index says *how much*, not *what*. In a Landsat NBR series of 1986-2026 that falls sharply in 2005-2006,
the map of the NBR of 2006 shows red and green patches, but it does not tell whether they are a burned area, bare soil,
snow, water or clouds left by the filters. The **true colour** of the images shows it as the eye would see it: the red,
green and blue surface reflectance of the **same images and pixels** as the map of the variable (sensor, period, season,
pixel filters and `where` conditions), summarized with the same `metric`, `temporal` and `interannual`:

```python
mo.map_layer(region, 'NBR', 'Landsat', '2006-01-01', '2006-12-31')   # the NBR of 2006
mo.rgb_map(region, 'NBR', 'Landsat', '2006-01-01', '2006-12-31')     # the true colour of the same images and pixels
```

- **Metric**: `median`, `mean` and the percentiles `pN` are computed band by band; `max` and `min` give the colours of
  the image where the variable is highest or lowest on each pixel (Earth Engine `qualityMosaic`), so that they are the
  colours of one date and not a mix of the brightest bands of several (clouds, snow). `sum`, `std`, `count` and `mode`
  give no colours and are refused, also as the metric between years (`interannual`).
- **Stretch**: the three bands are stretched **together**, between the lowest of their percentiles 2 and the highest of
  their percentiles 98 over the region, so that the colours keep their balance (a stretch of each band would tint
  them); `percentiles` (e.g. `[1, 99]`), `vmin` and `vmax` change it. When it is not computed (`quick`) or Earth
  Engine cannot compute it, the reflectance from 0 to 0.3. Each date has its own, from its own reflectance (the dates of
  the map of the assistant too).
- **Which variables**: those of Sentinel-2 (bands B4, B3 and B2) and Landsat (Collection 2 Level-2: SR_B3, SR_B2 and
  SR_B1 of Landsat 5 and 7; SR_B4, SR_B3 and SR_B2 of Landsat 8 and 9), and the cloud frequency of MODIS (`MOD09GA` and
  `MYD09GA`: `sur_refl_b01`, `b04` and `b03`). Not the other MODIS products (`MOD13Q1`, of the NDVI and the EVI, has no
  green band), the climate, the fixed layers (elevation, slope, TWI, BIO, ecoregions and biomes) nor the RBR and the
  RdNBR, which compare two periods. `list_variables` and `describe_variable` say it in `rgb`.
- **Unit**: surface reflectance, without units (`[unitless]` in the texts, `1` in
  [UDUNITS](https://docs.unidata.ucar.edu/udunits/current/) in the files). Its GeoTIFF has three float32 bands, `red`,
  `green` and `blue`, NoData −9999, on the same grid as the GeoTIFF of the variable with the same arguments.
- **References**: those of its data (the Earth Engine datasets, the pixel filters, the region, Earth Engine and
  MonitorEO), not the formula of the variable, whose values it does not show, except when the variable chooses the
  image or the pixels: with the metric max or min, and the algorithms of the SCF and the CF.

It is `rgb_map` (tiles) and `download_rgb` (GeoTIFF) in [Python](Python-package#true-colour-of-the-images) and in the
[MCP server](MCP-server#tools), `monitoreo image --rgb` in the [command line](Command-line#map-as-geotiff),
`mo_rgb_map()` and `mo_download_rgb()` in [R](R-package#4-maps), and the **Layer** list (**Index**, **True colour
(RGB)** or **Both**, the index over its true colour) of the [QGIS plugin](QGIS-plugin#4-add-the-map), the
[assistant](Assistant#maps) and the [Earth Engine app](Earth-Engine-app#true-colour). It cannot be published in the
[results viewer](Results-viewer#1-compute-the-results) yet.

### Animations (timelapses)

An animation shows how a variable changes over the period: **a frame per year, month or 16 days** (in Python, the
command line, the MCP server, QGIS and R, also per day with images), each the metric of the images of its step on each
pixel, as the map of that step. By default every frame has **the same colours**, so that they can be compared: from
the lowest of the percentiles 1 to the highest of the percentiles 99 of all the frames (or the `percentiles` you give), or
from the minimum to the maximum (`vmin` and `vmax`). So the frames before and after a disturbance both show; if clouds left in
a frame widen the range of all of them, give `vmin` and `vmax`. With `same_colours=False` (unless `vmin` and `vmax` are both given), each frame has **its own colours**,
stretched between the percentiles of its own values, with its range written on it and in the README
([Map colours](#map-colours)). The pixels of the region without data in a step (no
images, or all of them left out by the filters) are **light grey**, and those outside the region white, with its
outline in black. On each frame of the GIF are written its date, the title, the colour ramp with its unit and the
credits of the data and of the region (all of them, in as many lines as they need), and its README lists the date and
the images of each frame. A map narrower than 200 pixels (a strip of land) is centred on a frame 200 pixels wide, white
around it, so that its texts fit. At most 120 frames: for long periods, a frame per year. The fixed layers (elevation,
slope, TWI, WorldClim, ecoregions and biomes) have no animation.

Earth Engine computes the colours of each frame on the same grid (web Mercator, with as many pixels on its longest side
as the width or height of the frames) and they are joined in a GIF of a frame per second (`fps`; with ffmpeg, also an MP4 video: without it, the GIF and a
note that says why), as the timelapses
of geemap (Wu, 2020). The data finer than those pixels are computed on them, and the coarser ones on their own pixels:
the README gives that size (*Pixel size of the computation*), about 160 m for a region 100 km wide with 600 pixels.

> Wu, Q. (2020). geemap: A Python package for interactive mapping with Google Earth Engine. *Journal of Open Source
> Software*, 5(51), 2305. https://doi.org/10.21105/joss.02305

### Figures of the maps

For a report or a paper, a map becomes a **figure** (PNG, PDF or SVG) as the maps of cartoee of geemap (Wu, 2020): the
map that Earth Engine makes of the variable, with the outline of the region, on its **longitudes and latitudes** (a
grid in degrees), a **scale bar** and a **north arrow**, its **colour ramp** with its unit (for a categorical layer,
the **legend** of its classes in the region: the first 11 and how many more), the pixels without data hatched in grey with
their percentage, a title and, at the foot,
the **credits** of the data and the **citation of MonitorEO**. It is drawn in geographic coordinates with the aspect of
its mean latitude, so that the shapes and the scale bar are right in the middle of the map. In QGIS, the same is a
**print layout** of the map of its canvas, which can be edited before exporting it.

## Per-pixel filters

By default the pixels with **clouds** (and their shadows), **water**, **snow** and, where there is a quality band for
it (Landsat 8 and 9, and the NDVI, EVI and LAI of MODIS), **aerosols** are removed; with the variables that
measure water (NDWI, Chl-a, NDCI, WAVI), the water is kept. They are changed with `quality`:

```python
quality={'snow': False}                       # keep the snow
quality={'water': 'auto', 'snow': 'auto'}     # 'auto': off in the variables that measure it
quality={'cloud_score': None}                 # Sentinel-2 clouds with the SCL mask
quality={'scene_clouds': 20}                  # only scenes with less than 20 % clouds
quality={'topographic': True}                 # Landsat: topographic correction (see below)
quality={'snow_ndsi': 0.4}                    # snow also by its NDSI (Sentinel-2 and Landsat, see below)
quality={'water': 'permanent'}                # the permanent water of the JRC, not that flagged in each image (see below)
quality={'water': 'qa'}                       # the water flagged in each image (the default of most variables; also in the burn severity)
quality={'harmonize': False}                  # Landsat 5 and 7 as they are, not as Landsat 8 and 9 (see below)
quality={'landsat7': True}                    # Landsat 7 after 2003 too, with its stripes (see below)
quality={'landsat7': 'fill'}                  # only in the steps that the others see on less than 80 % of the region
```

- Sentinel-2 clouds are removed with [Cloud Score+](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_CLOUD_SCORE_PLUS_V1_S2_HARMONIZED)
  (`cloud_score`: a pixel is clear if its score is at least 0.6). With `None` the SCL classification of Sentinel-2 is
  used.
- **Beware of the variables that measure what a filter removes**: the NDSI measures snow, the NDWI, Chl-a and NDCI
  measure water, and the WAVI the vegetation in and around water. The water filter is off by default for the
  last four, in every tool (up to version 0.3.170 of the package it was on in the command line and in Python, R and the MCP
  server, with a warning), and `{'water': True}` turns it on. With the NDSI, switch off that of snow (`{'snow': False}` or `'auto'`). The filter of aerosols of Landsat also removes open water: switch it off too with the
  [NDWI](#ndwi-normalized-difference-water-index) of Landsat. When one of those filters is on, the result says so in its warnings (the command line, the MCP server, the assistant,
  the Python and R packages); the QGIS plugin and the Earth Engine app switch them off themselves.
- **The filter of aerosols of Landsat exists only for Landsat 8 and 9** (`SR_QA_AEROSOL`,
  [Vermote et al., 2016](https://doi.org/10.1016/j.rse.2016.04.008)): Landsat 5 and 7 have no such band. Besides hazy days,
  it takes some covers for haze, in almost every image in some places: greenhouses, salt pans, open water, shaded slopes. So a comparison of Landsat 5 or 7 with 8 or 9 may be made with different pixels. The time series, the
  trends of the tables, the recovery, the anomalies and the comparisons of periods warn when the steps of Landsat 8 and 9 see on average more than 3
  points less of the region than those of Landsat 5 and 7 (a convention). Then repeat the
  analysis without the filter (`{'aerosols': False}`, `--no-aerosols`) and see if the result holds; if both differ, give both.
  Between 1985–1994 and 2015–2024 the change of the summers was:

  | | With the filter | Without it | Region seen by Landsat 8 and 9, with and without |
  |---|---|---|---|
  | Albedo, El Ejido | +0.092 | +0.082 | 94 % and 98 % |
  | NDVI, El Ejido | −0.051 | −0.043 | 94 % and 98 % |
  | NDVI, Picos de Europa | +0.080 | +0.061 | 86 % and 90 % |

  In the six other places tried nothing warned, but no warning does not mean no effect: in Alcornocales the NDVI changed by +0.042 with
  the filter and +0.038 without it, and the region seen was the same. In Doñana (+0.024 and +0.022), Tabernas, Sierra Nevada, Baza and
  La Mancha both were almost equal.

  Whether to use the filter has no single answer, so it stays on by default and the warning asks to try both ways. In favour: the
  observations that it removes are further from the usual summer of their pixel than the rest (on average, in the eight places; the usual summer was
  that of the observations not removed, which favours the filter somewhat). Against: in the summers of 2014 to 2019, that Landsat 7 (without the filter) and Landsat 8
  saw at the same time, the NDVI of both was further apart with the filter than without it in Picos de Europa (0.070 and 0.048),
  Alcornocales (0.023 and 0.019) and Doñana (0.017 and 0.015), closer in El Ejido (0.018 and 0.024), and the same in the other
  four; in Picos, because of the pixels lost, as on the same pixels both gave 0.009. With `landsat7: true` the steps with images
  of both groups do not count for the warning, so it has fewer to compare. The maps have no such warning, as they do not compute the
  coverage of each step.
- **Saturated pixels** (Landsat, always): over a very bright target a detector reaches its maximum and its value is no longer that of
  the target ([Karnieli et al., 2004](https://doi.org/10.1016/j.jag.2004.04.001)). It happens above all in Landsat 5 and 7, whose
  detectors have 8 bits, and the band `QA_RADSAT` of the product says it, band by band. MonitorEO removes, whatever the filters, the
  pixels with a band of the formula saturated or with a reflectance above 1. Not in the NDSI, the SCF, the SCD, the SMOD and the
  albedo, where the saturated pixels are the snow itself: over 2,000 m in Sierra Nevada it would lower the mean albedo of the winters
  from 0.66 to 0.31. In return, the albedo of Landsat 5 and 7 over very bright surfaces (snow, gypsum, plastic) may be too high, even
  above 1. Removing bright pixels is not neutral either: where the ground saturates often, as in gypsum dunes or greenhouses, the less
  bright dates and pixels are left.
- **Faulty scenes of Landsat 5** (always): from **21 August to 18 October 2001** and from **29 January to 30 April 2002**, the
  calibration shutter of Landsat 5 was often out of step with its mirror, and it is seen in the images of the whole world: two wide
  bands of dark stripes, in all the bands ([USGS](https://www.usgs.gov/landsat-missions/shutter-synchronization-anomalies)). The
  thermal band gives temperatures of −100 or 80 °C, and the cloud mask, which uses it
  ([Zhu and Woodcock, 2012](https://doi.org/10.1016/j.rse.2011.10.028)), fails too: on 5 April 2002 a cloud covered the whole of
  Monfragüe and `QA_PIXEL` took it for clear. So the scenes of Landsat 5 of both periods are not used, nor those that USGS flags
  (`SENSOR_ANOMALIES` = `SHUTTER_INTRUSION`); those of Landsat 7 are left, so these months have fewer images. A period with any day
  of both periods gives a warning, in every tool; in the snow and the albedo, it says that some images may have the stripes.
  - In the **NDSI, the SCF, the SCD, the SMOD and the albedo**, which need every date they can get, only the flagged ones and those of
    5 April 2002 are left out: in Sierra Nevada the last day of snow of 2002 is 117 like this, and it would be 76 without both
    periods (114 with MODIS). Some of their scenes of those months may have the stripes: take those years with care.
  - **How they were dated**: USGS flags only scenes from March to May 2002. MonitorEO compared the temperature of up to 20 scenes a day of the
    whole world, with less than 10 % of clouds, with that of ERA5-Land: 28 % failed in the first period and 54 % in the second, against
    0.3 % in Landsat 7. So good scenes are lost too.
  - **What it does not cover**: single days from May 2001 to January 2002 (the worst, 19 November), about 6 % of the scenes of July and early
    August 2001, 3 % of those of 1992 and 6 % of those of the spring of 1984. Check the extreme values of Landsat 5 on those dates.
- **Snow by its NDSI** (`snow_ndsi`, off by default): with the snow filter on, each image of Sentinel-2 and Landsat
  also loses the pixels whose NDSI (green and shortwave infrared,
  [Hall et al., 1995](https://doi.org/10.1016/0034-4257(95)00137-P)) is that number or more, e.g. 0.4: the patches and
  edges of snow that its quality band (SCL, QA_PIXEL) misses. One image of June with some snow left is enough to raise
  the standard deviation or the minimum of a moisture index (NDMI, LSWI) in mountains. In the command line,
  `--snow-ndsi 0.4`; in QGIS and the Earth Engine app, the check box **Snow also by its NDSI ≥ 0.4**. Not for MODIS
  nor the data by their ID, and it makes no sense with the NDSI, the SCF, the SCD or the SMOD, which measure snow; it does not
  apply to the variables that measure water (NDWI, Chl-a, NDCI, WAVI), as open water has a high NDSI too.
- **Permanent water** (`{'water': 'permanent'}`): instead of the water flagged by the quality band of each image
  (QA_PIXEL of Landsat, SCL of Sentinel-2), it removes the permanent water of the
  [JRC Global Surface Water](https://developers.google.com/earth-engine/datasets/catalog/JRC_GSW1_4_GlobalSurfaceWater)
  ([Pekel et al., 2016](https://doi.org/10.1038/nature20584)): the pixels where water was seen in at least 50 % of the
  observations of 1984 to 2021. The flag of each image takes dark surfaces for water: after the fire of Lanjarón of
  2005, Landsat 5 flagged as water 442 of the 3384 ha burned. The burn severity uses it whenever the water filter is on,
  and any other analysis of a burned area (series, maps, trends, recovery, anomalies) should use it too.
  So the water filter has three states in every analysis and tool: the water flagged in each image (`'qa'`, the
  default of most variables, and `True`), the permanent water (`'permanent'`, the default of the burn severity) and none (`False` or
  `'off'`, the default of the variables that measure water). In the command line, `--water qa|permanent|off`; in the QGIS plugin, the list **Water** under the check
  boxes of the filters (its first item is the default of each analysis); in the Earth Engine app, the list
  **water:** next to them; in the Field app, **Agua que se quita** (Water removed). `{'water': 'qa'}` gives the burn
  severity the flags of each image, as before v0.3.77; the parameters of an analysis (`.parameters.json`) keep the
  state.
- **The water of MODIS** (NDVI, EVI, LSWI, RdNBR and LAI): these products do not say where each image saw water, but a class of
  land and water from a coarse map, and it calls *shoreline* or *shallow water* a lot of dry land: in the spring of 2023, 54 %
  of Monfragüe, 57 % of Doñana and 66 % of El Teide, a volcano without lakes ([MOD13 guide](https://lpdaac.usgs.gov/documents/621/MOD13_User_Guide_V61.pdf)).
  So the filter also reads how often Landsat saw water in each pixel of MODIS (the mean occurrence of the JRC Global Surface Water, and 100 % in the ocean of the water mask of the Copernicus DEM, since the JRC gives 0 % to shallow seas such as the Great Bahama Bank):

  | Class of the product | Removed when the JRC saw water in |
  |---|---|
  | Land; shorelines | 50 % or more of the observations |
  | Shallow ocean, shallow inland water, ephemeral water (in the LAI, fresh water) | 10 % or more |
  | Deep inland water, moderate or deep ocean (in the LAI, ocean) | always |

  In 14 protected areas of Spain (spring of 2023), against the land of [ESA WorldCover](https://doi.org/10.5281/zenodo.7254221) it
  keeps 99 % of the pixels of land, and 21 % of those with half or more of water (more water stays in than before). Before (up to package 0.3.172) only the class of land was kept:
  66 % of the land and 8 % of the water. The mean NDVI changes most where the land removed was different: from 0.20 to 0.16 in
  El Teide, from 0.39 to 0.37 in Doñana and from 0.53 to 0.54 in Monfragüe. **Do not mix values of both versions in one series.**
  Limits: the 10 % is our choice (from 1 to 25 % the results are almost the same); in the Atlantic Islands of Galicia it still loses a fifth of the land, narrow against the pixel; the occurrence is that of 1984 to 2021,
  not that of each date, so the marsh of Doñana stays in also when it is flooded, and its NDVI is then that of plants and water together. The snow cover of MODIS (SCF)
  has a mask of water of its own, already in the product, which cannot be corrected here.
- **Landsat 5 and 7 harmonized** (`{'harmonize': True}`, on by default): the sensors of Landsat 5 (TM) and 7 (ETM+)
  see the same surface with other reflectances than that of Landsat 8 and 9 (OLI), whose bands are narrower: its NDVI
  is higher, also in Collection 2 (on average over the land, that of OLI is 0.031 above that of ETM+, and that of ETM+
  0.015 above that of TM). In a series from 1985 to 2025 that is a step in 2013 that a trend takes for a change. So,
  by default, each reflectance band of Landsat 5 and 7 is turned into that of OLI before the variable is computed,
  with functions that MonitorEO fitted on Collection 2: one for Landsat 7 (ETM+ to OLI; for example, OLI = 0.0048 +
  1.0225 × NIR of ETM+) and one for Landsat 5 (TM to OLI); Landsat 8 and 9 do not change. They were fitted with the
  method of [Roy et al., 2016](https://doi.org/10.1016/j.rse.2015.12.024), on images of two satellites that sensed the
  same ground one day apart where the swaths of adjacent paths overlap: 6853 pairs of ETM+ and OLI (2013–2016) and
  9775 of TM and ETM+ (1999–2011), at random points of the 14 biomes of the Earth weighted by their land area, by
  reduced major axis ([Warton et al., 2006](https://doi.org/10.1017/S1464793106007007)), which treats both sensors
  alike. With them, the NDVI of Landsat 7 differs from that of Landsat 8 by 0.003 on average (by about 0.01 at most in
  any biome), and that of Landsat 5 from that of Landsat 7 by 0.001; the folder
  [harmonization](https://github.com/monitoreo-obsnev/monitoreo/tree/main/harmonization) of the repository has the
  sample, the fit and its validation. Until v0.3.103 they were the functions of ETM+ to OLI of Roy et al. (2016)
  themselves, fitted on data processed before Collection 2, whose slopes (0.85 to 0.91) lowered the dNBR of a fire by
  about 15 %. It applies to the variables of Landsat computed from its reflectance, the NBR of the burn severity too:
  the dNBR of a fire between images of Landsat 5 or 7 is a little lower than without it (in an example, 0.62 instead
  of 0.64), as it would be seen by Landsat 8. The TM changed over its life: the difference of the NDVI between ETM+
  and TM grew from about 0.007 in 1999 to 0.021 in 2011, and one function for the whole period leaves about −0.008 in
  1999 and +0.004 in 2011 (before 1999 there is no ETM+ to check it with). Nor was the function of Landsat 7 checked
  after 2016 (its images after 2003 come with **Also Landsat 7 after 2003**), when its orbit drifted. It does not
  apply to the LST, the SCF, the SCD, the SMOD or the CF, nor to the NDWI and the NDSI, which measure water and snow:
  the pixels of water and snow were left out of the sample of the functions; on the dark reflectance of open water a
  small error of a function is a large change of the NDWI (that of open water, 0.33, would become 0.25 or less), and
  on the bright one of snow it moves the NDSI across its threshold of snow (about 0.4; that of the SCF, SCD and SMOD
  of Landsat is 0.35). To use the reflectance of each sensor as it is, `{'harmonize': False}`; in the command line,
  `--no-harmonize`; in QGIS and the Earth Engine app, uncheck the box **Harmonize Landsat 5 and 7 with Landsat 8 and 9
  (Collection 2)**. The difference between a burned area and its control (both with the same sensors) does not need
  it; the trend of one area over the change of sensor does. When a variable of Landsat without it (those that cannot
  have it, as the snow, or any with `{'harmonize': False}`) takes its values from Landsat 5 or 7 and from Landsat 8 or
  9, in a period with images of both (one that crosses 2013, or any after 2013 with Landsat 7 after 2003) or in the
  two periods of a comparison (one before and one after), the result says so in its warnings: part of the change may
  come from the change of sensor, not from the surface. For example, the NDSI or the SCF from 1985 to 2025: the
  warning does not stop the computation, but a trend with a step in 2013 has to be read with care (compare, for
  example, the trends before and after 2013). It does not warn of the counts of images (`image_count`, metric
  `count`), which do not read the reflectance.
- **Landsat 7 after 2003** (`{'landsat7': True}`, off by default): MonitorEO uses Landsat 7 only until 2003-05-31,
  when the scan line corrector of its sensor failed; after it, each image has stripes without data (about 22 % of the
  scene). With `landsat7` its images after that day are used too: more images in cloudy places, and images from
  2012-05-05 to 2013-03-18, between the last of Landsat 5 and the first of Landsat 8, a period that without it has no
  data (the tools refuse it and say so). In the command line, `--landsat7`; in QGIS and the Earth Engine app, the check
  box **Also Landsat 7 after 2003**. The stripes lower the valid pixels of each step: use it with the minimum coverage.
  With `{'landsat7': 'gap'}` (command line `--landsat7-gap`; in QGIS and the Earth Engine app, also the check box
  **Only in the gap between Landsat 5 and 8**), only its images of 2011-11-18 to 2013-03-17, when Landsat 5 had
  stopped its regular acquisitions and Landsat 8 had not begun: the series of the other years keep Landsat 5, 8 and 9
  alone. With `{'landsat7': 'fill'}` (`--landsat7-fill`; in QGIS, the check box **Only in the steps with few images**),
  only in the steps (years, seasons, months) that Landsat 5, 8 and 9 see on less than 80 % of what the best step of the
  region sees, whatever the year, and as long as Landsat 7 sees more (in a map of a single step, on less than 80 % of the whole region), and in the years and
  seasons with data on few of their days (see **Years and seasons seen only on a few days**): the real gap of Landsat is not only that of 2012,
  as Landsat 5 took few images in some summers. In the pine woods of the Sierra de Baza (July and August) it fills 2008
  (from 49 to 100 %), 2012 (from 0 to 100 %) and 2011 (from 0 to 18 %, then left out for its coverage), and the other
  years do not change. The result says which steps it filled and by how much. It costs one more request to Earth Engine,
  for the coverage of each step, and the steps chosen depend on the region: `gap` gives the same images in all of them.
  Every result with images of Landsat 7 after 2003-05-31 warns of their stripes and of their days, and cites
  [Roy et al. (2016)](https://doi.org/10.1016/j.rse.2015.12.024), who compared the reflectance and the NDVI of ETM+
  (Landsat 7) and OLI (Landsat 8): they are not the same, so harmonize them where it applies (on by default). With the `LST`,
  `fill` stops at the end of 2019, as Landsat 7 passes earlier and earlier since then (see
  [The hour of the Landsat images](#lst-land-surface-temperature)); `True` still uses its later images, with a warning.
- **Steps that see only part of the region** (since package 0.3.171). A year with a single image, or a month with clouds
  or snow, has the value of the pixels seen, and those pixels are not a random sample: they may be the driest or the
  greenest ones. In the pine woods of the Sierra de Baza, July and August 2008 have a single image of Landsat 5, which
  sees 49 % of the pines, the wetter half: the LSWI of the region came out as 0.081 (z = +0.68), a wet year; with the
  whole region seen by Landsat 7 it is 0.047 (z = −1.2), a dry one. So:
  - `anomalies`, `trend_table`, `compare_series` and `recovery_metrics` **leave out** the steps with data on less than
    80 % of what the **best step** of each region sees, with a warning that names them and their coverage. They are
    compared with the best step, not with all the pixels, so that the sea, the water or the shadow, which never have
    data, do not count.
  - `time_series` keeps them and **only warns**: do not compare their value with the others. Their rows (and the CSV) have
    `low_coverage` 1, and the charts draw their points hollow.
  - The warning **names the pixel filter** that removes most of the region in the lowest step, how much of it would have data
    without that filter and how to turn it off. It is that of the lowest step only (one more request to Earth Engine): the
    others may have another cause. Over the lava of La Palma of 2021, the summers of 2022 to 2026 keep 34 to 53 % of the
    pixels of the LST of Landsat, because the water filter takes the dark rock for water (the test of water of
    [Zhu & Woodcock, 2012](https://doi.org/10.1016/j.rse.2011.10.028), the source of the quality band of Landsat, looks for a low NDVI and a dark near infrared); with
    `--water permanent`, which removes only the permanent water, they keep them all, and the summer of 2022 goes from 47.5 to
    49.5 °C (31 December 2026). The warning only counts pixels: whether the filter is right in your region is your decision.
  - `partial_steps`, in the answer, has the list: region, step, coverage, images, satellites and whether it was left out.
  - A step **without any image over the region** is always named, also in the maps of the trend and of the comparison,
    even if the collection has images of other places on those days. With several regions, the warning says which one has
    no data in each step. Two regions of the same name are numbered: `Baza`, `Baza (2)`.
  - Where a pixel without data may be a result and not a gap (the snow melt-out day, SMOD; the burn date, BURNDATE; the
    water of each image, the Chl-a of Sentinel-2, which shrinks with the reservoir in a dry year; the
    statistic `count`; the data by their ID), nothing is left out: only the warning.

  `min_coverage` changes the threshold: a number is a fraction of **all** the pixels of the region (e.g. 0.5), and 0 keeps
  every step. In the command line, `--min-coverage`; in QGIS and the Earth Engine app, **Minimum coverage**; the field app
  takes the default. In the time series and their export, with a number, the steps below it have no value. The pixels of
  the region are those that the conditions of **where** and the land cover mask keep. A condition of where on Landsat in
  2012-2013 needs its own `landsat7`.

  **The 80 % is a convention of MonitorEO, not a statistical test**, and it is demanding with short steps in mountains. In
  a test with the monthly mean NDVI (30 December 2026) it left out 64 % of the months with a value of Landsat in the
  high Sierra Nevada, 88 % in Picos de Europa and 22 % in Doñana (2003-2024), and with Sentinel-2 (2018-2024) 33, 26 and
  5 %; with one value a year of Landsat, 5, 33 and 0 %. When it takes more than half of the steps, the warning says so,
  and suggests what the analysis does not use yet: a longer step (one value a year, with a season), a smaller coverage or the
  common pixels. **If the coverage jumps at a date** (all the steps left out are on the same side of it, with at least 3
  years on each side), the clouds are seldom the cause, but a change of the images, of their processing or of what the
  pixel filters remove: the warning gives the date and suggests the common pixels first. They correct which pixels are seen, not
  a change of their values: look whether the series also jumps there. And if a filter began to remove a part of the ground (the
  lava of La Palma, taken for water), correct the filter instead: on common pixels that change is not seen. The results of these
  analyses change from those of earlier versions, which `min_coverage=0` repeats (except those of an annual
  recovery with years without a value: see Recovery).
- **Years and seasons seen only on a few days.** The coverage says how much of the region is seen, not **when**. The summer of 2011 of
  El Ejido has images of Landsat only on 19 and 28 June: its coverage is 97 %, but its albedo is that of June, lower than that of the
  whole summer, and it looked like a fall. So, in the steps of a year or of a season of 59 days or more of Landsat, Sentinel-2
  and ECOSTRESS, MonitorEO looks at the first and the last day with data (after the filters; the median of the pixels of the region, on a
  sample of them) and warns when they span **less than half of the days that the best step** of the region spans:
  - The warning names the step and its dates: «2011 (2011-06-19 to 2011-06-28, 10 of its 92 days)». Its point is hollow, its row
    has `low_coverage` 1 and `partial_steps` has `data_from` and `data_to`.
  - The step **keeps its value** in every analysis, also in the trends: whether to leave it out is your decision. It does not count for the
    highest and lowest steps of a series (Assistant and MCP server) nor for the key figures of the area by class. Also with `min_coverage` 0.
  - With Landsat after 2003, try `{'landsat7': 'fill'}`: in El Ejido, the summer of 2011 goes from 10 to 66 of its 92 days, and its
    albedo from 0.298 to 0.308: still below that of 2010 (0.335, or 0.320 if Landsat 7 also
    completes 2010), so the warning does not say that the fall is false, but that those
    two dates could not tell.
  - If not even the best step reaches half of its days (the snow hides the ground half of the year), none is named: a warning says
    that all the values are of a part of the year, and `fill` fills none for its days.
  - If Earth Engine cannot compute those days (a very big region), a warning says so: then no year named does not mean that they are all right.

  **The half is a convention, not a statistical test.** In a simulation (1 January 2027: albedo, NDVI and LST of Landsat, 2014-2026, in five places
  of Spain, leaving out dates at random), the error of the value of a summer, in standard deviations between years, was 1.7 with
  less than 10 % of the days, 1.0 with 25-40 % and 0.8 with 40 % or more, where it no longer fell. Not every step named is wrong: counting also springs and
  whole years, 6 out of 10 were more than one standard deviation away, and so were 3 out of 10 of those not named. The simulation tested the
  fraction of the days of the step itself, not the rule relative to the best one. **What it does not see:** two dates at both
  ends of the season without any between them; the months and the periods of 16 days; nor the map or the statistics of a single period.
- **Common pixels** (`common_pixels`, off; `--common-pixels`, **Compare common pixels**): another way to compare steps that
  see different parts, in the same four analyses. From each pixel **its own mean** is subtracted, that of the steps of
  the reference of the same part of the year (in the trends, of all the years), the region is averaged, and the regional
  mean of those means is added back. So a step that sees only the wet part of the woods is compared with that part. It is
  the anomaly method of the temperature series with gaps ([Jones, 1994](https://doi.org/10.1175/1520-0442(1994)007%3C1794:HSATVA%3E2.0.CO;2)). A
  pixel needs a value in half of the steps of the reference. Only with the mean of the region (`stat='mean'`) and steps
  of 16 days, a month or a year. It does not turn off the filter of coverage: to keep the steps in part, give
  `min_coverage=0`. **It corrects which pixels are seen, not what is not seen**: in Baza, 2008 goes from 0.081 to 0.064
  (z = −0.23), in the right direction but far from the 0.047 of the whole region, because the half that was not seen dried
  more. If there are images, filling (`fill`) is better than correcting.
- **Hollow points**: the rows (and the CSV) always have the coverage of each step (`coverage`, from 0 to 1), and the
  charts of the series, the days of the year, the trends and the anomalies draw **hollow** the points (or the bars) with
  data on less than half of the region, or that the warning of the steps in part names (`low_coverage`: less than 80 % of
  what their best step sees, or few of the days of a year or a season); it is a convention to look at those steps with care, and in a region with sea or
  other pixels that never have a value all of them may be hollow. They are **circles**: a hollow **diamond** is another case, a
  step that the period cuts or with a part of its days or images (`partial`), whatever its coverage.
- **Results of a small part of the region**: when no step sees more than 80 % of the region, or more than half of it if you
  give a `min_coverage` or 0, the series, trends, comparisons, anomalies and recovery warn with the coverage of the best step,
  and say which pixel filter removes most of the region of the lowest coverage, how much of it would have data without that filter, and how to turn it
  off (e.g. `--no-water`), or that the filters are not the cause. They count the pixels of the best step again without each filter, with one more
  request to Earth Engine; if it fails, or over more than 5 years, the warning only names the filters that are on. Turning off the filter of clouds or snow brings back bad
  pixels: a longer step or another season is better. The statistics of a map (`region_stats`) without zones
  have the column `coverage`, with a warning below half. The table of `compare_series` has the mean coverage of each period
  (`coverage_reference`, `coverage_other`): if they differ, part of the difference may come from the pixels seen. The
  statistics by zones and the maps do not have this warning yet.
- **How many images a period has** (`image_count` in Python and the MCP server, `monitoreo count` in the command line,
  `mo_image_count()` in R; the assistant asks for it by itself): for each year, month or 16 days of a period, the
  **images** of the step over the region (`n_images`), the **valid observations per pixel** after the pixel filters
  (`observations`: the images with a value on each pixel, averaged over the pixels with at least one; `observations_all`: over
  all the pixels of the region, 0 in those without any) and the **coverage** (the fraction of the region with at least
  one). With few pixels with data the first looks like plenty: the MODIS LST of Tabernas in the summer of 2020 had 32
  observations on the 10 % of its pixels with data, and 3.4 on average over the municipality. Use it before a series or a trend when the data may be
  few (the summers of Landsat 5 in the 1990s, cloudy winters, a short season) to choose the period, the step and the
  season. In QGIS and the Earth Engine app, the time series with the metric **count** gives the observations. In
  composites (16 days or a month of MODIS: one image per step, so at most one observation per pixel) the chart draws
  the coverage instead, which tells the steps apart.
- The MODIS fill values (e.g. 250, cloud, in the snow of MOD10A1) are always removed.
- The data given by their ID ([Earth Engine data by its ID](#earth-engine-data-by-its-id)) have no pixel filters: they
  keep only their own mask.

In QGIS they are the **Remove pixels with** check boxes of the **Variable** group; the filter of what the variable
measures is unchecked and greyed out when you choose it.

## Tides

In salt marshes, tidal flats and mangroves, each image catches the land more or less covered by water. Sentinel-2 and Landsat
pass over a place at about the same hour, so they do not see all the tides: the main lunar tide (M2, every 12.42 hours) seems
to go round every **14.77 days**, that of the spring and neap tides. This is *aliasing*, as a wheel that seems to turn
slowly in a film. The mean of a year then depends on **which tides its few clear images caught**, and a part of the changes
between years can be of the water and not of the vegetation
([Eleveld et al., 2014](https://doi.org/10.1016/j.rse.2013.12.019);
[Bishop-Taylor et al., 2019](https://doi.org/10.1016/j.ecss.2019.03.006)).

**The warning.** The time series, comparisons, anomalies, trends and recovery of Sentinel-2 and Landsat warn when 5 % of the
region or more is land that the tide can cover: the pixels of 30 m with a probability of 50 % or more in the map of tidal flats, salt
marshes and mangroves of 2019 of [Murray et al. (2022)](https://doi.org/10.1126/science.abm9583). Both limits are of
MonitorEO. The map does not say how much the sea rises: it also marks land of the Mediterranean with hardly any tide (20 % of a
region of the Camargue, 24 % of one of Doñana, where the marsh is behind a dyke). There, ignore the warning.

**The median and the percentile 90 do not correct it.** In seven tidal wetlands of Spain, Portugal and France (WAVI of
Sentinel-2, July to September, 2017 to 2026), we estimated each year with two separate halves of its images: the two medians
differed from each other as much as the two means or more, up to 1.8 times.

**Without the tide** (`tide='m2'` in `time_series` and `trend_table`; `--tide m2`; **Without the tide** in the QGIS
plugin and the Earth Engine app) takes that cycle out of the yearly values. It needs no data of the tide:

1. It computes the value of each image (each day), not that of the year, so it takes longer.
2. It keeps the images that see at least 80 % of what the best one sees of the region, and the years with 3 or more of them.
3. It fits to all of them a value per year, a curve of the season, and a sine and a cosine of 14.77 days.
4. It takes the sine and the cosine out of each image, and the value of the year is the mean of its images.

**It only does so if the cycle is real.** The fit would explain something even with values at random, so it is judged on
images that it did not see: each image is predicted from a fit without it. The tide is taken out only if it explains 10 % or
more of the variance of those images within the years (`tide_r2_out`), with 30 images or more, and if the images of each year
are spread over the cycle; else, a year with only spring tides could not be told from a good year. When it is not taken out,
the values are the plain means of the images, and a warning says why.

| Region (WAVI of Sentinel-2, July to September, 2017 to 2026) | Variance explained in images left out | Error of a year, of that without the correction |
|---|---|---|
| Seven tidal wetlands | 44 to 92 % | 29 to 80 % |
| Eight places without tide, inland or behind a dyke | 0.3 % or less: not applied | (100 to 106 % if it were applied) |

With these values shuffled at random between the dates, it was applied by mistake 0 to 4 % of the times. In Santoña, the trend of the WAVI went from
+0.0031 per year (p = 0.38) to +0.0036 (p = 0.02); in the bay of Mont-Saint-Michel, a trend that was near the limit (p = 0.08)
went to zero. **It can show a trend or remove one.**

**Beware**:

- It is for `step='annual'`, `metric='mean'` and the variables of Sentinel-2 and Landsat. It cannot be combined with the
  control ring, the minimum coverage, the common pixels or the years from their months. Its trends are not compared with
  those of the median, which has the tide.
- **Landsat is less reliable than Sentinel-2.** One satellite passes every 16 days, and then the cycle looks like a slow wave of
  half a year, which a summer without tide can imitate. The option asks it for a clearer cycle, 30 % instead of 10 % (in
  simulated series without tide, up to 5 % still passed). It also refuses the years in which the hour of Landsat changed by 15 minutes or
  more ([why](#lst-land-surface-temperature)), as another hour sees another tide: use the years from 2013, or 2005 to 2019.
- The cycle is the same in all the years. If the marsh changes much (it is lost, or the plants reach the flats), part of its tide stays.
- **A rise of the sea or of the ground stays in the values**: it is not the vegetation either.
- It takes out only the M2 tide. Weather tides, the discharge of rivers and the other tides stay as noise.
- With the water filter on by default (NDVI, EVI...), the option removes the permanent water instead of the water flagged
  in each image: what each image flags is the tide itself. In a very wet marsh without plants the signal can be lost.
- These values are the mean of the images. Without the option, the value is the mean of the pixels, each over its own valid images: the two
  can differ a little. The CSV has both values of each year, `value` and `value_images` (with the tide).
- With few images a year the values stay uncertain. Check the change with field data, the daily series (`step='daily'`) or a tide gauge.

Where there is a tide gauge or a model of the tide, other methods choose or filter the images by their water level, as Eleveld et al. (2014) and
Bishop-Taylor et al. (2019) do; for the salt marshes of MODIS and Landsat there are also the filters of
[O'Connell et al. (2017)](https://doi.org/10.1016/j.rse.2017.08.008) and
[Narron et al. (2022)](https://doi.org/10.1016/j.ecolind.2022.109045). MonitorEO does not include them.

## Topographic correction

In the mountains, the same vegetation does not look the same on every slope. A slope that faces the sun receives more
light and looks **brighter** in the images; a slope that faces away from it looks **darker**, as if it had less
vegetation or a different cover. The **topographic correction** removes most of that effect: it brings the reflectance
of each pixel to what it would be if its slope were lit like flat ground, before the variable (NDVI, EVI...) is
computed.

**Only for Landsat.** The images of Sentinel-2 that MonitorEO uses (Level-2A, processed with Sen2Cor) **come already
corrected** for the relief, and correcting them again would overcorrect them. In Sierra Nevada, in winter, the median
near-infrared reflectance of the north and south faces (slopes over 15°) is 0.068 and 0.262 in the uncorrected
Sentinel-2 images (Level-1C), but 0.191 and 0.184 in the Level-2A images of MonitorEO. Landsat (Collection 2,
Level-2) is not corrected: there the north faces are darker (0.145 against 0.208 in summer 2021), and the correction
brings them closer (0.165 and 0.190).

### When should I use it?

Switch it on (with Landsat) when:

- your study area is **in the mountains** (many slopes steeper than about 5°), and
- you **compare slopes with a different aspect** (north faces against south faces, two valleys, the two sides of a
  ridge), or you map a variable over a whole mountain range and want the shady slopes not to look poorer than they
  are, or
- you use images with a **low sun**: winter, high latitudes, early dates. The lower the sun, the larger the shadows and
  the effect of the relief.

Leave it off when:

- the land is **flat or gently rolling**: it changes nothing there (only slopes of 5° or more are corrected) and it
  only makes the computation slower;
- you only follow **the same place over the years in the same season** (a trend of the NDVI of a summer meadow): the
  sun and the slope are almost the same every year, so the effect of the relief hardly changes the trend;
- the variable is about **water or snow** (NDWI, NDSI): water is flat, and snow has its own rules in the shadow (the
  SCF); or it is not a reflectance (LST, SCF, SCD, SMOD, CF, MODIS, the climate): those do not take it, and the tools say so.

If you are not sure, compute your result with and without it: if the values of the slopes facing the sun and of
those facing away from it get closer, it was worth it.

### How to switch it on

```python
quality={'topographic': True}                 # Python and the MCP server (with the other pixel filters)
```

```r
quality = list(topographic = TRUE)            # R
```

```bash
monitoreo series NDVI --sensor Landsat --region '{"bbox": [-3.40, 37.03, -3.25, 37.10]}' --start 2021-06-01 --end 2021-09-30 --topographic-correction
```

In the QGIS plugin it is the box **Topographic correction (Landsat)** under **Remove pixels with**; in the Earth
Engine app, the box **topographic correction SCS+C of Landsat** next to the pixel filters. They are enabled only for
the variables of Landsat that are reflectances. To the AI assistant, ask for it in words ("with the topographic
correction").

### How it works

MonitorEO uses the **SCS+C** method (sun-canopy-sensor + C) of [Soenen et al.
(2005)](https://doi.org/10.1109/TGRS.2005.852480), made for forests in rugged terrain. For each image:

1. The **illumination** of each pixel, `IC = cos Z cos S + sin Z sin S cos(A − a)`, is computed from the position of
   the sun at the time of the image (zenith `Z` and azimuth `A`) and the slope `S` and aspect `a` of the
   [SRTM](https://doi.org/10.1029/2005RG000183) (30 m). `IC` is 1 on a slope that faces the sun straight on, and 0 or
   less on one in its own shadow.
2. For each band, a straight line is fitted between its reflectance and `IC` over the pixels of the **study area and
   10 km around it** with a slope of at least 5°, lit by the sun and without clouds: its intercept `b` and slope `m`
   give `C = b / m`, which says how much of the light is diffuse (it does not depend on the slope).
3. Each band is corrected as `L × (cos S cos Z + C) / (IC + C)`, and the variable is computed with the corrected
   bands. The true colour of the same images is corrected too.

Limits:

- Pixels with a slope below 5°, in the shadow of the relief (`IC < 0`) or outside the SRTM (north of 60° N and south
  of 56° S) keep their reflectance, and so does a band whose reflectance does not grow with the illumination in the
  study area (`m ≤ 0`: there is nothing to correct).
- `C` is fitted in your study area, so the same pixel can change slightly between two results of very different
  study areas.
- On slopes that the sun barely lights (`IC` near 0), the correction can give too high values in some images, as in
  any SCS+C correction: look at the maps of the steepest shady slopes with care, and prefer a median of several
  images (a map of a period) to a single date.
- It needs a fit for each image: it takes longer in Earth Engine. A long series is asked in blocks of 5 years (12 months, 23
  periods of 16 days or 50 days), which may take several minutes, as more at once can exceed the capacity of Earth Engine.
  On common pixels (`common_pixels`) each request needs the whole reference, so a long one can still exceed it.

The results say it: the README and the report have the line **Topographic correction**, and cite Soenen et al.
(2005) and the SRTM.

## Filtering the study area

Only part of a study area: the vegetation above 1,500 m, the pixels where it rains less than 600 mm a year, the flat
land. Every tool with a region takes `where`, a list of conditions that the pixels must all pass; the others are left
out of the series, maps, statistics, trends, comparisons, burn severities and downloads, as if they were outside the
region.

Each condition is a variable of the catalog (with its sensor) between `min` and `max` (one of them, or both, in the
unit of the variable), the classes of a categorical layer to keep or leave out, or the land covers to leave out or keep after a
land cover map of a year ([Land cover mask](#land-cover-mask)):

```python
import monitoreo as mo
high_and_dry = [
    {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 1500},
    {'variable': 'PRECIP', 'sensor': 'TerraClimate', 'metric': 'sum', 'temporal': 'annual', 'max': 600},
]
mo.time_series({'wdpa_id': 389011}, 'NDVI', 'Modis', '2015-01-01', '2024-12-31', step='annual', where=high_and_dry)
```

- A **fixed layer** (ELEVATION, SLOPE, ASPECT, TWI, BIO01 to BIO19) has no dates: its value is the condition.
- An **angle** (`ASPECT`, degrees from the north): a `min` greater than the `max` goes across the north, from `min` to
  360 and from 0 to `max`: the slopes that face north are `{'variable': 'ASPECT', 'sensor': 'Copernicus', 'min': 315,
  'max': 45}` (*ASPECT (Copernicus) ≥ 315 or ≤ 45 °* in the README). Only the aspect: in the other variables, a `min`
  greater than the `max` keeps no pixel.
- A **categorical layer** (`ECOREGION`, `BIOME`) is filtered by its classes, by their codes (`list_classes` gives
  them), not by `min` or `max`: `classes` keeps only the pixels of those classes and `exclude` leaves them out, e.g.
  only the Mediterranean biome, `{'variable': 'BIOME', 'sensor': 'RESOLVE', 'classes': [12]}`; a condition takes one of
  the two, not both. A pixel is kept when the classes kept cover **half of it or more** (or those left out, less than
  half): on pixels more than twice as big as those of the layer (1 km), the share of its 1 km pixels, as in the
  [land cover mask](#land-cover-mask); otherwise, the class of the pixel. Where the layer has no data (the sea), the
  pixel is left out.
- A **variable with dates** is aggregated over the period of the result (its `start`, `end` and `season`) with the
  `metric` of the condition (by default `mean`; the CF and the SCF only take the mean, and the snow cover days the
  metric `days`), and optionally `temporal` and
  `interannual` (the mean of the annual totals: `'metric': 'sum', 'temporal': 'annual'`) and `quality`. With
  `'period': [start, end]` it takes its own period instead, e.g. the climate of 1991-2020; a fixed layer filtered by a
  variable with dates needs it.
- **One mask for the whole result**: the same pixels for every step of a series or a trend, and for both periods of a
  comparison (the conditions of the other period are computed over the reference period); in a fire, over the period
  before it.
- A pixel where a condition has **no data** is left out (e.g. a pixel always under clouds in the NDVI).
- The conditions are computed on the pixels of the result: one of bigger pixels (WorldClim, of 1 km, or the
  elevation, of 30 m, under the 10 m of Sentinel-2) is interpolated on them (bilinear), as their maps, in every tool,
  also in the Earth Engine app. Those of a categorical layer are not interpolated (half of the pixel, above).
- The README and the report say which pixels were kept (*Pixels of the region: only where ELEVATION (Copernicus) ≥
  1,500 m; ...*, *... BIOME (RESOLVE) is 12 Mediterranean Forests, Woodlands & Scrub*), and the references include
  those of the variables of the conditions.

| Tool | How |
|---|---|
| Python, MCP server | `where=[...]` in every function with a region, e.g. `[{'variable': 'BIOME', 'sensor': 'RESOLVE', 'classes': [12]}]`; in a recipe of `download_variables`, for all its variables or for one |
| Command line | `--where '[{"variable": "ELEVATION", "sensor": "Copernicus", "min": 1500}]'` in `series`, `image`, `trend` and `compare`; the classes, `'[{"variable": "BIOME", "sensor": "RESOLVE", "exclude": [13]}]'` |
| R | `where = list(list(variable = "ELEVATION", sensor = "Copernicus", min = 1500))`; the classes, `list(list(variable = "BIOME", sensor = "RESOLVE", classes = list(12)))` |
| Assistant | ask for it: *"NDVI above 1,500 m in Sierra Nevada National Park"*, *"NDVI of Andalusia only in the Mediterranean biome"* |
| QGIS | **Only the pixels where**, in the group **Variable**: up to two conditions; those with dates are the mean over the **Period**; on a categorical layer, **is one of the classes** or **is none of the classes** and their codes (**Classes…** finds them) |
| Earth Engine app | **Only the pixels where**, below the filters: one condition; with dates, the mean over the period; on a categorical layer, **is one of the classes** or **is none of the classes** and their codes (found by their name) |

## Land cover mask

Leave out of a result the pixels of some land covers (water bodies, towns, crops...), or keep only those of some (the
forests, the shrubland...), after a land cover map of a year.
Each map has its own classes, so the mask takes nine broad land covers, those of Dynamic World, and a table says which
classes of each map are each of them. It is a condition of `where` (see
[Filtering the study area](#filtering-the-study-area)), so every tool with a region takes it, also with conditions on
variables:

```python
import monitoreo as mo
no_water_nor_towns = [{'landcover': 'CORINE', 'year': 2018, 'exclude': ['water', 'built']}]
mo.time_series({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='annual',
               where=no_water_nor_towns)
only_trees = [{'landcover': 'CORINE', 'year': 2018, 'classes': ['trees']}]
mo.time_series({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='annual', where=only_trees)
```

| `landcover` | Map | Pixel | Coverage | Years | Which map of the year |
|---|---|---|---|---|---|
| `WorldCover` | ESA WorldCover | 10 m | the world | 2020 (v100), 2021 (v200) | the map of the year |
| `DynamicWorld` | Dynamic World | 10 m | the world | every year since 2016 | the most frequent class of the images of the year over the region |
| `CORINE` | CORINE Land Cover | 100 m | Europe | 1990, 2000, 2006, 2012, 2018 | the map of the year (its 44 classes) |
| `MODIS` | MODIS MCD12Q1 | 500 m | the world | every year from 2001 to 2025 | the map of the year (IGBP classes) |

- `year` is a year of the map (by default its last one; for Dynamic World, the last whole year). Choose the one
  closest to the period of the result: a map is a picture of one year, and land covers change (a new reservoir, a new
  neighbourhood, a fire). **To study a fire, a felling or another disturbance, use a map of a year before it**: in a
  later one, the burned forest may be bare ground (the class 334 of CORINE) or shrubland, and `'classes': ['trees']`
  would leave out the very pixels you study.
- **Beware of bare dark surfaces** (e.g. recent lava): the maps can take them for water, trees or built-up areas (see
  [Changes of a land cover map](#changes-of-a-land-cover-map)). Check the map with the NDVI or the
  [true colour](#true-colour-rgb-of-the-images) before using it as a mask.
- `exclude` (the land covers to leave out) or `classes` (the only ones to keep), one of the two: a list of `water`,
  `trees`, `grassland`, `wetland`, `cropland`, `shrubland`, `built`, `bare` and `snow`.
- With `exclude`, a pixel of the result is left out when the land covers excluded, together, cover **half of it or
  more**; with `classes`, it is kept when the land covers chosen, together, cover **half of it or more**. On pixels more
  than twice as big as those of the map (MODIS at 250 m with a map of 10 m), that is the share of its pixels of the map;
  otherwise, the class of the map at the pixel. On a pixel only partly covered by the map (the edge of CORINE), the
  share is that of its part with data. For example, a pixel of 1 km with 45 % of trees, 30 % of shrubland and
  25 % of crops is not in `'classes': ['trees']`, but it is in `'classes': ['trees', 'shrubland']`.
- `trees` is broader than "forest": it includes the transitional woodland-shrub of CORINE (324) and the woody savannas of
  MODIS, and not the dehesas (244), which are cropland (see [the table](#the-table-of-correspondences)). It can be a large
  part: in the Sierra de Baza Natural Park, 11,344 of the 32,878 ha of trees of CORINE 2000 (35 %) are of the class 324.
- **The classes of the map, by their codes**: `classes` and `exclude` also take the codes of the classes of the map, alone
  or with broad land covers: `'classes': [312]` is only the coniferous forest of CORINE, `'classes': [311, 312, 313]` the
  forests without the 324, and `'exclude': ['water', 324]` leaves out the water and the 324. A code is of its map: 10 is
  the tree cover of WorldCover and the grasslands of MODIS. The README of every result says which classes it kept or left out
  (*Classes of the land cover map: kept, of CORINE Land Cover 2000: 312 Coniferous forest*). A finer class is not a more certain one: maps
  confuse similar classes more than broad ones, and CORINE has no patches smaller than 25 ha.
- With `classes`, the pixels that mix many land covers, none of them in half of it, are in none: the results of each land
  cover on its own do not add up to the whole region. And up to half of a pixel kept can be of other land covers, so its
  value is not that of trees alone. To compare land covers in one table there are the
  [zones](#gradients-elevation-bands-and-profiles), which use another rule: the most frequent land cover of each pixel.
- Where the map has **no data**, the pixels are left out, as with the other conditions: CORINE outside Europe leaves
  nothing.
- **One mask for the whole result**: the same pixels in every step of a series or a trend, in both periods of a
  comparison and before and after a fire.
- The README and the report say it (*Pixels of the region: only where the land cover is not water or built-up
  (CORINE Land Cover 2018)*, or *is trees*), and so do the titles (*without water or built-up, CORINE 2018*; *only
  trees, CORINE 2018*), and the references and credits include those of the map of that year and of its table.

### The table of correspondences

| Land cover | `exclude`, `classes` | ESA WorldCover | Dynamic World | CORINE Land Cover | MODIS MCD12Q1 |
|---|---|---|---|---|---|
| Water | `water` | 80 Permanent water bodies | 0 water | 511, 512, 521, 522, 523 | 17 Water Bodies |
| Trees | `trees` | 10 Tree cover | 1 trees | 311, 312, 313, 324 | 1 Evergreen Needleleaf Forests, 2 Evergreen Broadleaf Forests, 3 Deciduous Needleleaf Forests, 4 Deciduous Broadleaf Forests, 5 Mixed Forests, 8 Woody Savannas |
| Grassland | `grassland` | 30 Grassland | 2 grass | 231, 321 | 9 Savannas, 10 Grasslands |
| Wetlands | `wetland` | 90 Herbaceous wetland, 95 Mangroves | 3 flooded_vegetation | 411, 412, 421, 422, 423 | 11 Permanent Wetlands |
| Cropland | `cropland` | 40 Cropland | 4 crops | 211, 212, 213, 221, 222, 223, 241, 242, 243, 244 | 12 Croplands, 14 Cropland/Natural Vegetation Mosaics |
| Shrubland | `shrubland` | 20 Shrubland | 5 shrub_and_scrub | 322, 323 | 6 Closed Shrublands, 7 Open Shrublands |
| Built-up | `built` | 50 Built-up | 6 built | 111, 112, 121, 122, 123, 124, 131, 132, 133, 141, 142 | 13 Urban and Built-up Lands |
| Bare ground | `bare` | 60 Bare / sparse vegetation, 100 Moss and lichen | 7 bare | 331, 332, 333, 334 | 16 Barren |
| Snow and ice | `snow` | 70 Snow and ice | 8 snow_and_ice | 335 | 15 Permanent Snow and Ice |

CORINE Land Cover by its codes: `monitoreo landcover --map CORINE` (or `landcover_maps`, `mo_landcover_maps()`, the ⓘ of
**Land covers** in QGIS) gives their names. How the classes of each map go to the broad land covers:

- **ESA WorldCover**: as [Venter et al. (2022)](https://doi.org/10.3390/rs14164101), who harmonized it with Dynamic
  World: bare / sparse vegetation and moss and lichen are bare ground; herbaceous wetland and mangroves, wetlands.
- **Dynamic World**: its own classes are the broad land covers ([Brown et al., 2022](https://doi.org/10.1038/s41597-022-01307-4)).
- **CORINE Land Cover**: as the
  [correspondence of the CORINE classes and the ecosystem types of MAES](https://biodiversity.europa.eu/maes/correspondence-between-corine-land-cover-classes-and-ecosystem-types)
  (BISE, 2023): all the artificial surfaces (1xx, also the green urban areas and the sport and leisure facilities)
  are built-up; the agricultural areas are cropland, also the agro-forestry areas (244, the dehesas), but the pastures
  (231) are grassland; the forests and the transitional woodland-shrub (324), trees; moors, heathland and
  sclerophyllous vegetation, shrubland; beaches, rocks, sparsely vegetated and burnt areas, bare ground; the glaciers
  (335), snow and ice; the inland and maritime wetlands (also the salines and the intertidal flats, as CORINE classes
  them), wetlands; rivers, lakes, coastal lagoons, estuaries and the sea, water.
- **MODIS MCD12Q1**: by the definitions of the IGBP classes: the forests and the woody savannas (tree cover over 30 %)
  are trees; the savannas (10 to 30 % of trees) and the grasslands, grassland; the mosaics of cropland and natural
  vegetation, cropland.

| Tool | How |
|---|---|
| Python, MCP server | `where=[{'landcover': 'CORINE', 'year': 2018, 'exclude': ['water', 'built']}]` or, to keep only some, `'classes': ['trees']`, or `'classes': [312]`, a class of the map; `landcover_maps()` lists the maps, their years and the classes of each map in each land cover |
| Command line | `--where '[{"landcover": "CORINE", "year": 2018, "exclude": ["water", "built"]}]'` or `"classes": ["trees"]`, or `"classes": [312]`; `monitoreo landcover` (and `monitoreo landcover --map CORINE`) lists them |
| R | `where = list(list(landcover = "CORINE", year = 2018, exclude = c("water", "built")))` or `classes = "trees"`, or `classes = 312`; `mo_landcover_maps()` lists them |
| Assistant | ask for it: *"NDVI of 2023 in the province of Granada without the water bodies and the towns"*, *"only the forests"* |
| QGIS | the group **Land cover mask**, before **Variable**: check it and choose the **Map**, its **Year**, whether to **Leave out these land covers** or **Keep only these land covers**, and the **Land covers**, each with the classes of the map in it, to check whole or class by class |
| Earth Engine app | **Land cover mask**, before the theme: **Leave out some land covers or keep only them**, then the map, its year, what to do with the land covers and which ones, whole or class by class (**Show the classes of the map in each**) |

References of the maps: Zanaga et al. (2021), [ESA WorldCover 10 m 2020 v100](https://doi.org/10.5281/zenodo.5571936);
Zanaga et al. (2022), [ESA WorldCover 10 m 2021 v200](https://doi.org/10.5281/zenodo.7254221); Brown et al. (2022),
[Dynamic World](https://doi.org/10.1038/s41597-022-01307-4); European Environment Agency (2019), CORINE Land Cover
[1990](https://doi.org/10.2909/c89324ef-7729-4477-9f1b-623f5f88eaa1),
[2000](https://doi.org/10.2909/ddacbd5e-068f-4e52-a596-d606e8de7f40),
[2006](https://doi.org/10.2909/08560441-2fd5-4eb9-bf4c-9ef16725726a),
[2012](https://doi.org/10.2909/a84ae124-c5c5-4577-8e10-511bfe55cc0d) and
[2018](https://doi.org/10.2909/960998c1-1870-4e82-8051-6485205ebbac) (raster 100 m), whose results say *Generated using
European Union's Copernicus Land Monitoring Service information*; Friedl & Sulla-Menashe (2022),
[MCD12Q1 v061](https://doi.org/10.5067/MODIS/MCD12Q1.061).

## Area by class

The **hectares** and the **%** of each class over each feature of a region, as the zonal statistics by group of geemap
(Wu, 2020), of one of:

- **A land cover map** of a year (those of the [land cover mask](#land-cover-mask): ESA WorldCover, Dynamic World,
  CORINE Land Cover, MODIS MCD12Q1): each class of the map, with its broad land cover, and the hectares of each broad
  land cover.
- **The map of a variable cut at some values** (*breaks*), also of a fixed layer: e.g. `1500, 2000, 2500` for the
  elevation gives the bands below 1500 m, 1500 to 2000 m, 2000 to 2500 m and 2500 m or more; a value equal to a break
  goes to the class above it. With decimal commas, separate them by semicolons: `0,1; 0,2`.
- **The trend of a variable on each pixel** ([Mann-Kendall and Sen](#seasonal-trends-mann-kendall-and-sen)):
  significant decrease (p-value below 0.05 and slope below 0), no significant trend, and significant increase, with the
  [hectares expected by chance](#hectares-expected-by-chance-in-the-trend).
- **The classes of a categorical layer** ([ECOREGION and BIOME](#ecoregion-and-biome-ecoregions-and-biomes)), with the
  variable and sensor, without breaks nor trend: its own classes with area in some feature of the region, each with its
  colour; the ecoregions, with their biome (`group` and `group_label`), and the hectares of each biome (`by_group`).
  They are summed on the pixels of the layer (1 km, rasterized at its nominal pixel), without the majority class of
  bigger pixels, which would favour the big classes.

The area of each pixel is its true area on the ground, summed on the pixels of the data (bigger over big regions, so
that the biggest region has about 10 million pixels). The pixels without data (no class or, for the classes of a
variable, left out by the pixel filters, the land cover mask or *Only the pixels where*) are not counted: **the % is of
the area with a class**. For the breaks and the trend, the column `coverage` gives **how much of the region has data** (0 to
1); when it is less than 90 %, a warning says so, because the hectares are only those of that part: do not compare them with
those of another year without looking at it. A region without any data has no hectares, not 0. A land cover map has its own classes: the tools refuse the land cover mask and *Only the
pixels where* with it (they are for the classes of a variable, breaks and trend, and for those of a categorical
layer). Each feature of the region has its
rows, also features with the same name (e.g. the areas of WDPA of one name), as in the statistics of a region. The
result has a bar chart (each class with its colour: those of Dynamic World for the land covers, of the colour ramp for
the classes of a variable, red and green for the trend (blue and red for that of a temperature), those of RESOLVE for the ecoregions and biomes), the table and
its CSV with the README.

### Hectares expected by chance in the trend

A test at p < 0.05 finds a "trend" in about 5 % of the pixels that have none. So the area by class of a trend says in a line how
many hectares **chance alone** would give: 5 % of the hectares tested (`alpha` × `tested_ha`), **half of them as decreases and half
as increases**, because the test looks both ways and, without a trend, neither is more likely. The column `by_chance_ha` gives that half
for each region, beside the hectares of each significant class.

Example: the LSWI of Landsat in the broad-leaved forest (CORINE 311) of Cabañeros National Park (Spain), summers of 1985 to 2026. Of 14,607 ha tested, 4,408
decrease and 2,971 increase with p < 0.05. Without any trend, some 730 ha would be expected: 365 in each direction, and not 730 among
the decreases.

**It is a mean, not a limit, and comparing with it is not a test:**

- **The pixels of a region share their weather.** A dry end of the period lowers them all together. The mean is the same, but chance gives
  little in most regions and a lot in a few.
- **Each year depends on the one before.** This does raise the mean: the test finds more false trends than it says, and
  [MK-AR1](#autocorrelated-yearly-values-mk-ar1-hamed-rao-and-tfpw) corrects most of that, not all.
- **With few years, the test gives less.** The p-value of Mann-Kendall is approximate, and with independent years the share that really has
  p < 0.05 is 0 % with 4 years, 1.7 % with 5 or 6, 3 % with 7 or 8 and 4.5 to 5 % from 9 on. The line and the column use that exact
  share when it is clearly below `alpha` (with `mk` and `mk-ar1`).

Simulated regions, 42 years (250 regions of 400 pixels in each case; our own simulation, not a published one; φ: how much each year
depends on the one before). The first number is for Mann-Kendall and the second for MK-AR1:

| Region | No trend: mean area with p < 0.05 | No trend: one region in 20 gives more than | No trend: regions with any significant pixel, FDR q = 0.1 | A fifth of the pixels with a trend: false share of the significant area, FDR q = 0.1 (mean) |
| --- | --- | --- | --- | --- |
| Each pixel on its own | 5 / 4 % | 7 / 5 % | 7 / 5 % | 7 / 5 % |
| Half of the variance is common weather | 4 / 3 % | 20 / 17 % | 4 / 3 % | 6 / 4 % |
| The same, and φ = 0.3 | 14 / 6 % | 46 / 23 % | 38 / 14 % | 25 / 11 % |
| The same, and φ = 0.6 | 32 / 8 % | 70 / 26 % | 97 / 40 % | 47 / 13 % |

**With a false discovery rate** (`fdr`, e.g. 0.1, instead of `alpha`), the classes are those significant at that rate over all the
pixels of the region, with the same threshold p\* as the [map of the trend](#false-discovery-rate-of-the-trend-maps). The line says how
many hectares q × the significant ones are. Read it well:

- **q limits a mean over many regions alike, not the false hectares of yours.** In the simulation with common weather and a fifth of the
  pixels with a trend, the mean false share was 6 %, but one region in six was over 10 %, and one in 20 over 27 %. And in a region without any
  trend, everything significant is false.
- **It counts decreases and increases together**, and all the features of the region together. If one direction has few hectares, all of them
  may be false, and the line says so.
- **It holds when the pixels share their weather, but not when each year depends on the one before.** The test `mk-ar1` brings it close to q if φ
  is about 0.3, and falls short with 0.6 (the table).
- **It does not always give fewer hectares.** Where half of the area has a trend, p\* is about 0.05, and in Cabañeros both give the same
  (with `mk-ar1` and q = 0.1, 3,859 ha decrease and 2,729 increase).
- The threshold is that of the pixels of the data. In very big regions (over some 900,000 ha with Landsat), or with a coarser `scale`,
  the hectares are measured on bigger pixels, and q is only approximate.

What to do: give the FDR if the result is «how many hectares change»; use `mk-ar1`; and, to say that *the forest as a whole* changes, test its
mean in the [trend table](#seasonal-trends-mann-kendall-and-sen), a single test, instead of counting pixels.

In each tool: `--fdr` in the command line, `fdr` in Python, R and the MCP server, and the false discovery rate of **Trends** in the
QGIS plugin and in the Earth Engine app (there also in **Area by class**).

### Area by class through time

With **breaks** and a **step** (each year, month or 16 days), the hectares of each class in **each step** instead of those of
the whole period: a row per region, step and class, a chart over time (a panel per class, with its own axis from 0) and
the **key figures** of each class: its first, lowest, highest and last step, with their dates and the changes between them, always in hectares and in %:
«-50.0 ha (-50.0%)». **Read both together**: from a few hectares the % may be huge and say little (from 16.1 to 9,324.8 ha,
«+9,308.7 ha (+57,818.0%)»), and a few misclassified pixels may give a large % without a real change. From 0 ha there is no %,
only the hectares (`percent` is empty in the answer).
Each step is the temporal metric of its own images (the median by default) cut at the breaks, only of the days of the
**season**, if given; the temporal aggregation and the metric between years are those of a single map, so they do not go with a
step. With the trend, the step is that of the trend; a land cover map or a categorical layer have no steps, and the tools say
so.

By years, and with 10 of them or more with enough data, the key figures also have the **trend** of the hectares of each class: Sen's
slope, in hectares per year, and the p-value of Mann-Kendall at 0.05. Read it, and not the change from the first year to the last,
to know whether the area changes: that change depends on whether those two years were dry or wet. Three things to bear in mind:

- It says when it does not hold **if each year depends on the one before** (MK-AR1, `p_ar1`; see [Trends](#seasonal-trends-mann-kendall-and-sen)).
- It is ***not sure*** (`unsure`) if the % of the area with data gives another conclusion: then the hectares may follow the pixels without
  data of each year (`no_data_ha`), not the class.
- What one class gains others lose, so the trends of the classes of a region are not independent evidence. And a trend that is not
  significant does not prove that nothing changes.
- With **0 ha in most years**, Sen's slope is 0 even if the last years rise: the line says the direction. There the test is conservative (its
  variance has no correction for equal values): it may miss a change, so look at the chart.

What to look at before comparing two steps:

- **Hectares without data** (`no_data_ha`): the clouds, shadows and stripes left out in that step. They may be of any class. A
  change that they could turn round, if all of them were of that class, is marked as *not sure*. The
  pixels that never have data count too (the sea, in a variable of the land), as the table cannot tell them from the clouds:
  draw the region without them, or every change may be *not sure*.
- **Low coverage** (`low_coverage`: 1): the step sees less than 80 % of what the best step of the region sees, and its hectares are
  too low, or has data on few of its days, and they may be those of another time of the year; it is drawn hollow and left out of the key figures.
- **Incomplete steps** (`partial`: 1): the period cuts the year or the month, or it is not over yet; also left out.
- A step without any data has no hectares, not 0. A line under the table says why: there are no images in it, or none of their
  pixels is valid (clouds, the pixel filters or the mask); with several regions, it says it of each one. With Landsat it also says when Landsat 7 may fill it: e.g. the summer of 2012, between Landsat 5
  and Landsat 8 (`--landsat7-fill`, or `{'landsat7': 'fill'}`).

The colours of the classes are those of the map of the variable at the middle of each class; the first and the last
one, which are open, reach the ends of the range of the variable (two that would look the same are moved a little apart). So an NDVI
below 0.3 is orange, and the blue is only that of the classes below 0 ([Map colours](#map-colours)). The
open-water NDWI of Sentinel-2 and Landsat has colours with a meaning: blue from 0 up, the water, and a neutral tone below.

#### Example: the water surface of a reservoir, year by year

The hectares of water of the reservoir of La Viñuela (Málaga, Spain) each September, near the yearly minimum: the open-water
[NDWI](#ndwi-normalized-difference-water-index) of Sentinel-2 (McFeeters, 1996), break `0`, step *each year*, season from
09-01 to 09-30.

1. **The region**: a box around the reservoir, wider than it when full, with hardly any other water in it. It is that of the
   example of the [NDWI](#ndwi-normalized-difference-water-index), with the same metric, so both give the same hectares.
2. **The season**: the same weeks each year, so that the wet and dry months do not mix; a month has several images, and their
   mean depends less than a single one on the clouds and the sun glint left. With the median (the default), which a bad image
   changes less, these hectares differ by 2 at most.
3. **The break**: 0 is the threshold of McFeeters (1996). It is a convention: the best one changes with the image and with
   what is mixed in the pixels of the shore (Ji et al., 2009).
4. **Check it with 0.1 and -0.1**: if the conclusion changes with them, it is not a result.

```python
import monitoreo.services as mo
box = {'bbox': [-4.23, 36.84, -4.14, 36.93]}
for cut in (0, 0.1, -0.1):
    w = mo.area_by_class(box, 'NDWI', 'Sentinel-2', '2018-01-01', '2026-12-31', metric='mean',
                         season=['09-01', '09-30'], breaks=[cut], step='annual',
                         csv=f'water_{cut}.csv', chart=f'water_{cut}.png')
    print(w['summary'][1])   # the class above the break
```

Hectares above each break (computed on 31 December 2026; coverage 1 and 6 to 9 images each September):

| September | 0.1 | **0** | -0.1 |
|---|---|---|---|
| 2018 | 305.1 | 311.7 | 334.9 |
| 2019 | 287.7 | 294.2 | 319.1 |
| 2020 | 266.3 | 272.2 | 288.1 |
| 2021 | 223.5 | 230.0 | 256.5 |
| 2022 | 146.1 | 150.4 | 165.9 |
| 2023 | 123.8 | 127.7 | 150.1 |
| 2024 | 175.9 | 180.4 | 201.1 |
| 2025 | 332.5 | 337.8 | 356.6 |
| 2026 | 525.5 | 532.6 | 552.7 |

- **What holds**: with the three breaks, the lowest year is 2023 and the highest 2026, and the fall from 2018 to 2023 is
  -59.4 %, -59.0 % and -55.2 %.
- **What does not**: the hectares themselves. With -0.1 they are 4 to 18 % more than with 0, most in 2023, when the shore of
  shallow water and wet mud is a bigger share of the lake. Give the range, not only one number.
- **It is a surface, not a volume**: the hectares and the stored water are not proportional (it depends on the shape of the
  basin). It is not a trend either: nine values that fall and rise again; for one, see
  [Mann-Kendall and Sen](#seasonal-trends-mann-kendall-and-sen).
- **Shorter steps are noisier**: in 16-day steps, that of 18 February 2019 put almost all the lake below 0.1, with few
  images. Do not read the change of a single short step as a change of the lake.
- These hectares have not been checked against field data or the levels of the dam. To validate them, compare them with
  the official surface or volume of the same dates, or with an orthophoto.

Ji, L., Zhang, L., & Wylie, B. (2009). Analysis of dynamic thresholds for the Normalized Difference Water Index.
*Photogrammetric Engineering & Remote Sensing*, 75(11), 1307-1317. https://doi.org/10.14358/PERS.75.11.1307

McFeeters, S. K. (1996). The use of the Normalized Difference Water Index (NDWI) in the delineation of open water features.
*International Journal of Remote Sensing*, 17(7), 1425-1432. https://doi.org/10.1080/01431169608948714

### Changes of a land cover map

With **two years** of a land cover map (e.g. CORINE Land Cover 2006 and 2018), the area of **each pair of classes**:
the class of each pixel in the first year and in the other (the same class: unchanged). The result has the hectares
and % of each pair of classes and of each pair of broad land covers, the **changed** and **unchanged** area of each
region (by class of the map: a change between two classes of the same broad land cover is a change too) and a
**Sankey diagram** of the broad land covers, the first year on the left and the other on the right, each band as wide as
its hectares, as the land cover change diagrams of geemap (of the first feature of the region, named in its title, when
it has several). The [results viewer](Results-viewer) and the Earth Engine app draw instead a chart of each region: a
bar per broad land cover of the first year, split by the land cover it has in the other year, each in its colour. Compare years of the same map: each map has its own classes
and its own errors, and some changes between years are changes of how the map was made, not of the land.

**The difference between two maps of CORINE is not a rate of change.** It mixes the changes on the ground with the changes of
method and the corrections of the maps, so every tool gives a warning with it, which names the two consecutive maps that differ most, and
the answer has the area that differs between **each two consecutive maps** of the period (`by_pair`, only for CORINE; the results
viewer has only the warning): if most of it is in one pair, the method is the first suspect, although a large fire can do it too. A
pixel can change more than once or come back to its class, so the pairs do not add up to the change between the first and the last
year. Area of some parks that differs between consecutive maps (calls of `area_by_class`, January 2027):

| Park | 1990-2000 | 2000-2006 | 2006-2012 | 2012-2018 |
|---|---|---|---|---|
| Somiedo (Spain) | 0.6 % | **45 %** | 2.5 % | 0 % |
| Ordesa y Monte Perdido (Spain) | 0 % | **32 %** | 2.4 % | 0 % |
| Picos de Europa (Spain) | 0.3 % | **43 %** | 2.9 % | 0 % |
| Peneda-Gerês (Portugal) | 24 % | **40 %** | 34 % | 1.5 % |
| Vanoise (France) | 4.3 % | **9.5 %** | 0.2 % | 0 % |

- In **Spain** there is a break between 2000 and 2006. CORINE was made there by photointerpretation until the first map of 2006;
  later, the map of 2006 was remade by generalizing SIOSE, the national land cover database, at a finer scale, and that of 2000 was
  not (Martínez-Fernández et al. 2019). The maps of Earth Engine (version 20) seem to have the remade one: the break is between 2000 and
  2006. In the maps that the Spanish Geographic Institute distributes, with the first map of 2006, the same break is **between 2006
  and 2012**: in Asturias, 36.5 % of the area differs between these two maps, and only 1.3 % changed according to CLC-Change
  (García-Álvarez & Camacho Olmedo 2022, a preprint; the same
  authors published the reviewed article in 2023).
- That does not mean that nothing changed on the ground: some of it is real (fires, plantations, abandoned pastures), but these maps
  alone cannot tell how much.
- For the changes, Copernicus advises [CLC-Change](https://land.copernicus.eu/en/faq/products/corine-land-cover/should-i-use-corine-land-cover-status-or-change-products-to-analyze-the-differences-between-2000-and-2018),
  the layers with the changes of 5 ha or more mapped one by one, and not the difference between two maps. MonitorEO does not have
  them: they are not in the catalog of Earth Engine (checked in January 2027).
- To check a change, look at the trend of the NDVI or another index over the same area, or at orthophotos of both dates.

Martínez-Fernández, J., Ruiz-Benito, P., Bonet, A., & Gómez, C. (2019). Methodological variations in the production of CORINE land
cover and consequences for long-term land cover change studies. The case of Spain. *International Journal of Remote Sensing*,
40(23), 8914-8932. https://doi.org/10.1080/01431161.2019.1624864

García-Álvarez, D., & Camacho Olmedo, M. T. (2023). Analysing the inconsistencies of CORINE status layers (CLC) and layers of changes
(CHA) (1990-2018) for a Spanish case study. *Annals of GIS*, 29(3), 369-386. https://doi.org/10.1080/19475683.2023.2166583

García-Álvarez, D., & Camacho Olmedo, M. T. (2022). Analyzing the uncertainty of the CORINE Land Cover time series (1990-2018) for
Spain. *EarthArXiv* (preprint). https://doi.org/10.31223/x5qd1f

**Check the changes of bare dark surfaces** with the NDVI or the [true colour](#true-colour-rgb-of-the-images) of the same
dates: lava reflects little light in every band, as water does. On the lava flow of 2021 of La Palma (within an approximate
outline, drawn by hand), 568 ha went from a Sentinel-2 NDVI of 0.1 or more in 2020 to less than 0.1 in 2025; Dynamic World 2025
calls half of them bare ground (281 ha), and the rest water (161 ha, 28 %), trees (86 ha, 15 %) or built-up areas (35 ha,
6 %), among other classes. It is a single case: it does not give the error rate of the map elsewhere.

## Gradients: elevation bands and profiles

How a variable changes with the altitude (the snow, the greenness or the temperature from the valley to the summits),
as the zonal statistics by group and the transects of geemap (Wu, 2020):

- **Statistics of each band**: the statistics of the map of a variable (by default those of the statistics of a
  region and the percentiles 25 and 75) in each **band** of another variable cut at some values: the elevation
  (`1500, 2000, 2500`: below 1500 m, 1500 to 2000 m, ...), the slope, the TWI or a bioclimatic variable of WorldClim; a
  variable
  with dates is aggregated over the period of the result, or its own (`"period": [start, end]`). Each band of each
  feature of the region has its row, with its pixels and its limits (`zone_from`, `zone_to`, in the unit of the
  variable of the bands); the chart shows the median of each band (or else the mean, or the first statistic chosen)
  with its percentiles 25 and 75 (or else 5 and 95, if the statistics chosen have them and not 25 and 75; with neither,
  no band).
- **Statistics of each class**: with a categorical layer as the zones (`zones={'variable': 'BIOME', 'sensor':
  'RESOLVE'}`, without breaks), each class with pixels in each feature is a zone: the variable in each ecoregion or
  biome (e.g. the NDVI of each biome of Spain). `classes` keeps only some (`'classes': [12, 13]`). Their rows have the
  code of the class (`zone`) and its code and name (`zone_label`), without limits (`zone_from` and `zone_to` empty),
  and the chart, the median of each class with its percentiles. A categorical layer as the variable gives the majority
  class of each zone, without a chart.
- **Statistics of each land cover**: with a land cover map as the zones (`zones={'landcover': 'CORINE', 'year': 2018}`,
  see [Land cover mask](#land-cover-mask); without `year`, its last one), each broad land cover with pixels in each
  feature is a zone, e.g. the LST of a city and of the cropland around it in one table. `classes` keeps only some
  (`'classes': ['built', 'cropland']`). On pixels more than twice as big as those of the map (the 1 km of the LST of MODIS
  over the 100 m of CORINE), each pixel is of its most frequent land cover, which may cover less than half of it: a pixel
  of the edge of a city mixes several. The condition of `where` uses another rule (half of the pixel or more, to
  leave it out with `exclude` or to keep it with `classes`), so its numbers of pixels are not the same. A land cover that
  `where` or the pixel filters leave without pixels is not a row: it is listed apart (`empty_zones`; the command line, QGIS and the Earth Engine app name them). The maps of 10 m (WorldCover, Dynamic
  World) are too fine for data of 1 km over large regions: with the LST of MODIS, Dynamic World already fails over a region
  0.7° wide and WorldCover over one of 6° (it works over 4°). Use CORINE or MODIS there. A difference between two land covers is not only that of the cover: compare similar elevations and aspects
  (`where`).
- **Profile along a line**: the map of a variable along a line (from the valley to the summit, across a fire, along a
  river), cut in segments of the same length (100 by default, at least a pixel of the data long): each segment gets the
  mean of the pixels it crosses (within half a pixel of it) and the mean **elevation** of the Copernicus DEM, so that
  the chart shows the variable and the relief together. Not for a categorical layer: the mean of codes over a segment
  is no class. Over the sea, where the elevation is 0 in the whole line, the chart and the table have no elevation (nor
  the CSV its column).

## Seasonal trends (Mann-Kendall and Sen)

**Annual values from the months** (`deseasonalize: true`, `--deseasonalize`, step `annual`): the value of each year is
the mean of the monthly values of the climatology plus the mean anomaly of its months (each month against its own mean
over the years), so every month weighs the same and a missing month does not move the year. Without it, the annual
value is the mean of the images of the year: with the LST of a mountain, mostly the clear days of summer, so that a
change in the clear days can look like a trend. A year needs half of the months with values. The maps of the trend
on each pixel (`trend_map`, `download_trend`, `monitoreo trend-map --deseasonalize`, `mo_trend_map()`) compute it in
the same way on each pixel: the months of each pixel, its climatology and its anomalies, a year where the pixel has
half of the months with values; in the assistant, the map of the pixels of a trend of an area, and the trend at a
pixel clicked on it, keep it (and the trend test). With the snow cover days (`SCD`, metric `days`), the value of a
year is then the mean of the days of snow of its months, not their sum: the slope is in days a month per year.

**The statistic over the region** (`stat`): the time series, the trends of an area, the comparisons, the anomalies and
the recovery reduce the pixels of the region with the **mean** unless `stat` gives another (`median`, `p90`...); the
card of the assistant and the reports say it («mean of the pixels (the default)»). The median is less moved by a few extreme pixels
(water, clouds left): in a mountain area, their NDVI can differ by some hundredths.

**MODIS on its own grid**: at the resolution of the data, the statistics of a variable of MODIS (time series, trends,
anomalies, `region_stats`) are computed on the sinusoidal grid of its products (pixels of 231.7, 463.3 or 926.6 m),
each pixel once, not on pixels of 1000 m of the UTM zone (since package 0.3.98).

**Data of big pixels (the climate)**: ERA5-Land, TerraClimate, CHIRPS, SPEIbase, WorldClim, the
chlorophyll-a of the sea of MODIS (4.6 km) and any other data of 1 km or more off the grid of MODIS are averaged on pixels up to 16 times finer (some 700 m for ERA5-Land; less fine in very big regions), not
interpolated: each pixel of the data weighs as the area it covers in the region. Up to package 0.3.150 they were
averaged on UTM pixels of the size of the data, and the mean of a region of a few pixels depended on where that grid
fell: the `TMEAN` of ERA5-Land in Ordesa (157 km²) in August 2026 was 19.4 °C, and it is 17.7 °C. In 15 protected
mountain areas, the annual mean changes by 0.3 °C on average and up to 1.1 °C; the trends and the anomalies change much
less, because the difference is almost the same every year. Do not join a series computed before with one computed after.
Their areas by class (`area_by_class`) are computed the same way, and the conditions (`where`) and the zones of another
variable apply on the finer pixels. The maps, the downloads and the transects are still on pixels of the size of the
data, which can be displaced by up to half a pixel. For these data, `n_pixels` is about the area with data in pixels of
the data (at least 1): with 1 or 2, the value is that of
one or a few cells of the model, not that of the place. In mountains, besides, the relief of the model is smoothed, and
its temperature can differ by more than one degree from the real one.

**The warning of few pixels**: when a region (or one of its zones) covers fewer than 10 pixels of these data, the time
series, trends, comparisons, anomalies, recovery, `region_stats` and `area_by_class` say it in their warnings, with
about how many each region has (in a series, those of the step with the most), also with a finer `scale`, which adds no
information. They are counted by area, in pixels of the nominal size: those of a grid of degrees are smaller towards the
poles (at 42° N, about a quarter smaller), so the region may touch more. The value is still the right mean of the data;
what it lacks is the differences within the region. The limit of 10 is a convention for all these data, not a
statistical test: in ERA5-Land, 10 pixels are some 1200 km², little more than one pixel of
ERA5 (31 km), whose meteorology it interpolates
([Muñoz-Sabater et al., 2021](https://doi.org/10.5194/essd-13-4349-2021)). Having more does not mean that the data are
accurate: compare them with weather stations if you can. The maps, the downloads, the transects and the export of a series to
Google Drive give no such warning (in the export, look at `n_pixels`).

Has the variable changed over the years, and in which part of the year?

1. Each year gives a value for each **part of the year** (`step`):
   - `'annual'`: the whole year (or the season of each year), key `all`.
   - `'monthly'`: the 12 months, keys `m01` (January) ... `m12`.
   - `'16-day'`: 23 blocks of 16 days from 1 January (days 1-16, 17-32... 353-366), keys `p01` ... `p23`.

   The CSV of the table has, after `region`, the column `part`: the part as a number (the month 1-12, the block 1-23,
   or 0 for the year), the `part` of the map of that part (`trend_map`, `download_trend`, `monitoreo trend-map --part`).

   That value is the metric (`metric`, the mean by default) of the images of that part in that year: in the table, the
   statistic (`stat`) of the region; in the map, at each pixel.
2. The trend of each part is computed on its annual values:

   | Column or band | Meaning |
   |---|---|
   | `n` | years with data (at least 2; better 8-10 or more) |
   | `tau` | Kendall's τ: S / (n(n−1)/2), from −1 (always goes down) to 1 (always goes up); in the maps, S is counted pair by pair as in the tables (not with the τ-b of Earth Engine, which with tied values, as days or counts, gave too many significant trends) |
   | `z` | Mann-Kendall Z: (S − sign(S)) / √(n(n−1)(2n+5)/18), with S = τ·n(n−1)/2 (pairs of years that rise minus those that fall); normal approximation with the continuity correction, without correction for ties |
   | `p_value` | two-sided p-value of Z: 2·(1 − Φ(\|Z\|)) |
   | `significant` | `p_value < alpha` (0.05 by default) |
   | `slope` | Sen's slope: the median of the slopes between each pair of years (units of the variable per year) |
   | `intercept` | value of Sen's line in the first year of the period |

`n` is the number of years with data of each pixel or region, not that of the period.

**The continuity correction.** S takes only a few integer values, and without the correction the normal approximation
finds too many significant trends with few years. Without a trend and with independent values, the share of the
series significant at α = 0.05 was 8.3 % with 4 years, 5.6 % with 6 and 6.1 % with 8; with the correction it is 0 %,
1.7 % and 3.1 % (exact, every possible order of the values). From 9 years both give 4-5 %. So a trend of 4 years or
fewer is never significant at 0.05 (its slope is still given), and with fewer than about 8 years the p-values take so
few values that the FDR of a map finds hardly any significant pixel. It is the correction of pyMannKendall (Hussain
and Mahmud, 2019, [doi:10.21105/joss.01556](https://doi.org/10.21105/joss.01556)) and that of the trends of
`recovery_metrics`; MonitorEO applies it to the trends since the version after v0.3.135.

**The years that each pixel needs (`min_years`).** In a map, some pixels have data every year and others, by the coast or in an
island, only in two or three. The slope of so few years is mostly noise: in the Alboran Sea (chlorophyll of MODIS-Aqua,
February to April, 2003-2025) the 43 pixels with fewer than 8 years gave slopes from −0.56 to +1.23 mg m⁻³ per year, the other
2,604 from −0.11 to +0.23, and those 43 stretched the colours of the map from ±0.039 to ±0.057. So the maps (`trend_map`,
`download_trend`) and the classes of the trend (`area_by_class` with `trend`) leave out the pixels with data in fewer than
`min_years` years:

- **By default**, 8, or half of the years with data of the period if they are fewer than 16, and at least 3. The map of the years with data
  (`output='n'`) shows them all, from 2 on.
- **How many are left out** is in a warning, in the README of the result and in `few_years` (`min_years`, `left_out` and `m`,
  the pixels with data). In a very large region they are counted under 20,000 random points.
- **To change it**: `min_years=12` in Python and R, `--min-years 12` in the command line, **Years with data** (in **Trends**) in QGIS
  and **Years with data of each pixel (map)** in the Earth Engine app.
- **What it does not guarantee**: it is a filter of extreme values, not a proof that the slope is reliable. It counts the years,
  not how they are spread: 8 years in a row at the start of the period pass. Look at `n` before comparing pixels.
- With fewer than 5 years with data, a warning says that no trend can be significant.

Interpretation: a slope of +0.0019 NDVI/year with p = 0.005 in August from 2005 to 2024 is an increase of about 0.036
NDVI units in 19 years, unlikely by chance. A high p-value does not prove that there is no change: with few years or a
lot of variability, the test has no power to see it.

### Autocorrelated yearly values: MK-AR1, Hamed-Rao and TFPW

Yearly values often depend on those of the years before: the vegetation recovers slowly after a fire, several dry
years come in a row. That serial correlation (autocorrelation) makes the Mann-Kendall test find significant trends too
often.

**The trend tables always give two p-values**: `p_value`, that of the test chosen (Mann-Kendall by default), and `p_ar1`, that of
**MK-AR1**, the same test corrected for how much each year depends on the one before (`phi`, φ, from 0, not at all, to 0.99).
Read them together:

| `p_value` | `p_ar1` | How to read it |
|---|---|---|
| < 0.05 | < 0.05 | the trend resists the correction |
| < 0.05 | ≥ 0.05 | **do not take it as shown**: similar years in a row can imitate it. A **warning** says which ones they are |
| ≥ 0.05 | ≥ 0.05 | the data show no trend, which does not prove that there is none |
| ≥ 0.05 | < 0.05 | it does not happen with Mann-Kendall; with TFPW or Hamed-Rao, the two tests disagree and the trend is doubtful |

`significant` is still that of `p_value`. The option `test` (`--test` in the command line, **Test** in the QGIS plugin and the
Earth Engine app) chooses the test of every trend (table, map, GeoTIFF and areas by trend class). In the maps the correction is
optional: it is applied only with `test='mk-ar1'`.

| `test` | Test | What changes |
|---|---|---|
| `'mk'` (default) | Mann-Kendall | nothing: the test above |
| `'mk-ar1'` | MK-AR1: Mann-Kendall with the variance of Hamed and Rao (1998) for years that depend on the one before | the variance of the test is multiplied by n/n\* (column `n_ratio`), computed from φ; `z` and `p_value` change, `tau` does not. **The one we recommend** to correct |
| `'hamed-rao'` | Mann-Kendall modified by Hamed and Rao (1998) | the variance of the test is multiplied by n/n\* (column `n_ratio`), from the autocorrelation of the ranks of the values without their trend; `z` and `p_value` change, `tau` does not |
| `'tfpw'` | trend-free pre-whitening (Yue et al., 2002) | the test is computed on the values without their lag-1 autocorrelation (column `r1`); `tau`, `z` and `p_value` change |

- **MK-AR1**: Sen's trend is removed from the values and the autocorrelation of consecutive years, r, is computed. With few
  years r comes out too low, so it is corrected: φ = (n·r + 2) / (n − 4), between 0 and 0.99 (the bias of
  [Marriott and Pope, 1954](https://doi.org/10.1093/biomet/41.3-4.390), and of
  [van Giersbergen, 2005](https://doi.org/10.1016/j.econlet.2005.05.013), with a trend). If each year depends only on the one
  before (an autoregressive process of order 1, AR(1)), the autocorrelation of the ranks at k years is (6/π)·asin(φᵏ/2)
  ([Hamed and Rao, 1998](https://doi.org/10.1016/S0022-1694(97)00125-X)), and
  n/n\* = 1 + 2 / (n(n−1)(n−2)) · Σ (n−k)(n−k−1)(n−k−2) · (6/π)·asin(φᵏ/2). Z is that of Mann-Kendall divided by √(n/n\*): the
  trend never comes out more significant than with Mann-Kendall. It needs 8 years with data: with fewer, φ cannot be estimated.
- **Hamed-Rao**: the values without their trend (value − Sen's slope × year) are ranked, and the autocorrelation r_k of
  those ranks is computed for each lag of k years; only the significant ones (|r_k| > 1.96/√n) count, for lags 1 to
  n − 3:
  n/n\* = 1 + 2 / (n(n−1)(n−2)) · Σ (n−k)(n−k−1)(n−k−2) r_k (Yue et al., 2002, eq. 13). Z is that of Mann-Kendall divided
  by √(n/n\*): n/n\* > 1 (positive autocorrelation) makes the trend less significant. With few years, n/n\* may come out
  0 or negative: it is not used (n/n\* = 1, the Mann-Kendall test).
- **TFPW**: Sen's trend is removed from the values (X′ = value − slope × year), their lag-1 autocorrelation r1 is
  removed (Y′ = X′(year) − r1·X′(year − 1)), the trend is added back (Y = Y′ + slope × year) and the Mann-Kendall test
  is computed on Y, which has one year less. It is always applied, whatever r1. With a high r1 it can make a trend
  more significant than Mann-Kendall does (e.g. Z from 1.8 to 4.8 with r1 = 0.72 in a pixel of 24 years of MODIS NDVI):
  part of the trend is taken as autocorrelation and given back as trend (Hamed, 2009,
  [doi:10.1016/j.jhydrol.2009.01.040](https://doi.org/10.1016/j.jhydrol.2009.01.040)). That is why it does not
  serve to rule out false trends.
- **Sen's slope and the intercept** are the same with every test (those of the values). `n` is always the years with
  data.
- The autocorrelation is that of [pyMannKendall](https://doi.org/10.21105/joss.01556) (Hussain and Mahmud, 2019):
  Σ (a(t) − m)(a(t+k) − m) / Σ (a(t) − m)². The lags are calendar years: a year without data does not join the years
  before and after it. With every year, the results are those of pyMannKendall and of the R package modifiedmk, except
  that Z is computed as above (without the corrections for continuity and ties).
- A correction needs at least 3 years with data (8 that of MK-AR1), and with few years the autocorrelation is poorly
  estimated: better 10 years or more. The maps with a correction take longer: MK-AR1, 4 to 8 times as long as Mann-Kendall, and
  Hamed-Rao, which compares every pair of years on each pixel, may not finish over large areas.

**Why MK-AR1 and not the others.** Hamed-Rao and TFPW are programmed as in their papers, but with the short series of the
satellites they find more false trends than Mann-Kendall while the years depend little on each other, and the program **warns**
if you choose them. Share of simulated series of 26 years **without** a trend that come out significant (p < 0.05; 5 % is right):

| Dependence between years (φ) | Mann-Kendall | Hamed-Rao | TFPW | MK-AR1 |
|---|---|---|---|---|
| 0 | 5 % | 8 % | 5 % | 4 % |
| 0.3 | 13 % | 16 % | 14 % | 6 % |
| 0.6 | 29 % | 26 % | 35 % | 9 % |

**Limits of MK-AR1**, before you trust its p-value:

- **It is our combination** of published pieces (the variance of Hamed and Rao and the correction of the bias of φ). We have not
  found it published as such: cite it as "Mann-Kendall with the variance of Hamed and Rao (1998) for an AR(1)" and say how φ was
  computed.
- **It sees fewer real trends.** With 26 years, φ = 0.15 and a total change of 2 standard deviations, it finds 63 % and
  Mann-Kendall 78 %. A high p_ar1 does not prove that there is no trend.
- **It is not for abrupt changes** (a fire, a felling, a dam). A step towards the end of the series looks like dependence between
  years: with one of 5 standard deviations in the last 6 of 26 years it finds 12 % and Mann-Kendall 82 %. Look at the chart and use
  [the greatest change of each pixel](#the-greatest-change-of-each-pixel-landtrendr).
- **With much dependence it is not enough either**: it leaves 9 % of false ones with a real φ of 0.6 and 12 % with 0.8. If each year
  also depends on that of two years before, 17 % (autoregressive of order 2 with coefficients 0.3 and 0.3) or 28 % (0.4 and 0.4). A
  warning says which trends have an estimated φ over 0.6, but with few years φ is badly estimated and nearly always comes out lower:
  **no warning does not rule it out**.
- **It does not correct** the [homogeneity test](#a-common-trend-of-several-series-seasonal-and-regional-kendall) of the series, nor
  the spatial autocorrelation of the pixels.

### Does the trend change within the period?

One slope for the whole period does not say **when** the change happened: a variable that rose for 15 years and then stayed still
has a significant trend, and it would be wrong to say that it keeps rising. With **20 years with data or more**, every trend table also
tests whether the slope changes, and a **warning** says it in words:

> the trend changes within the period (p_change < 0.05): it rose until about 2000 (+0.0066 per year) and has no significant trend since
> (+0.000032 per year), but an abrupt step in 1999 fits at least as well.

(It is the summer albedo of Landsat in El Ejido, Spain, 1985 to 2026. The slope of the whole period, +0.0026 per year, describes neither part. The
albedo went from 0.31 in 1998 to 0.37 in 1999, the first summer of Landsat 7: with these data alone, a rise that stopped and a jump
cannot be told apart. Both say the same about today: it has not risen since about 2000.)

| Column | What it is |
|---|---|
| `p_change` | the p-value of the change of slope (never given below 0.001, so that with an `alpha` of 0.001 or less no change is reported). Empty with fewer than 20 years |
| `change_year` | the last year before the change, **approximate**. This column and the next ones are empty if `p_change` is not below `alpha` |
| `slope_until`, `p_until` | Sen's slope up to that year and its p-value |
| `slope_since`, `p_since` | Sen's slope after it and its p-value: **what happens now** |
| `value_until`, `value_since` | the value of each of those two lines in `change_year`, to draw them |
| `step_year` | the first year after an **abrupt step** (a jump from one year to the next) that fits at least as well as the change of slope: it may be that instead |

The chart draws the line of the whole period dashed and those of the two parts solid.

| `p_change` | `p_since` | How to read it |
|---|---|---|
| < 0.05 | < 0.05 | the trend goes on, at another rate or in the other direction: give `slope_since` |
| < 0.05 | ≥ 0.05 | the data show no trend since about that year, which does not prove that nothing changes |
| ≥ 0.05 | (empty) | no change is shown: the slope of the whole period is the best summary, though a recent stop may be missed |

**How it is computed.** Two models are compared: one straight line, and a line in two parts that meet in a year c, as
[Beaulieu et al. (2024)](https://doi.org/10.1038/s43247-024-01711-1) do with the warming of the Earth. The errors may depend on those of
the year before (an autoregressive process of order 1, AR(1), with a φ estimated from the residuals of the two-part line,
(n·r + 4) / (n − 8), between 0 and 0.95). Every year c with at least 8 years with data on each side is tried, and the one with the
largest t statistic of the change of slope is kept. As that year is **chosen from the data**, the p-value of an ordinary t test would be
far too low ([Davies, 1987](https://doi.org/10.1093/biomet/74.1.33)): `p_change` compares the statistic with the largest ones of 60,000
to 100,000 simulated series without a change. `p_until` and `p_since` are those of Mann-Kendall corrected as MK-AR1 with the φ of the
whole series, because each part has too few years to estimate its own.

A line with one slope and a jump, which has as many parameters, is also fitted (3 years with data or more on each side, the same φ). If its
sum of squares is not larger than that of the change of slope, `step_year` has its year and the warning says it.

**Why not the Pettitt test**, the usual one for a change point: it asks whether *anything* changes, not whether the *trend* does. In
simulations it finds a "change" in the middle of 98 to 100 % of the straight trends (4 standard deviations in all), and in 11 to 42 % of
the series without any change whose years depend on each other (φ 0.3 to 0.6; see also
[Serinaldi and Kilsby, 2016](https://doi.org/10.1007/s00477-015-1041-5)).

**Limits**, before you trust it (percentages from simulations):

- **It finds strong and old changes, not recent ones.** A rise of 5 standard deviations that stops after 40 % of 42 years is found in
  86 % of the series with φ 0.3, but in 26 % if it stops after 70 %; with 26 years, 65 % and 13 %. Without a warning, the trend may
  have stopped in the last years.
- **False changes**: 1 to 5 % with φ up to 0.45, 6 to 7 % with 0.6 and 8 to 10 % with 0.75 and 17 % with 0.9; 6 to 21 % if each year also depends on that of two
  years before (coefficients of 0.2 and 0.2 to 0.4 and 0.3). In a table with many trends (12 months, several regions) some change by chance: the warning says about how many.
- **The year is approximate**: 80 % of the times within 3 to 7 years of the real one, and 11 in the worst case tried (φ 0.6 and a recent stop). Do not link it to an event of that very year
  without other evidence.
- **`p_since` is a little optimistic**, because the year was chosen with the same data: when nothing changes since, it is below 0.05
  in 4 to 13 % of the series with φ up to 0.3, and up to 19 % with 0.6. To answer "does it still rise?" with a p-value that does not depend on that choice, compute the trend of a
  recent period fixed beforehand.
- **An abrupt step can pass for a change of slope** (a fire, a felling, a new greenhouse, another sensor). With a step of 3 standard deviations
  at 20 or 80 % of 42 years, `p_change` is below 0.05 in 75 to 80 % of the series with φ 0 and in about 50 % with 0.3; in the middle of the series, in
  1 %. `step_year` names 65 to 95 % of those steps, but it also appears in 12 to 25 % of the real rises that stop at 40 % of the period, and in 30 to
  50 % of those that stop at 70 %: it means that these data cannot tell both apart, not that it was a step. Look at the yearly values and use [the greatest change of each pixel](#the-greatest-change-of-each-pixel-landtrendr).
- **It assumes one change at most**, and it does not know its cause: a change of satellite or of the number of images can imitate it.
- It is not computed on each pixel of the trend maps nor in the [differences between zones](#trends-by-zones-does-the-trend-depend-on-the-elevation).

### Does the trend depend on the metric of each year?

The value of a year summarizes all its images, with their **mean** or their **median**. Both are reasonable, and sometimes they do not
tell the same. An example: the vegetation (WAVI of Sentinel-2) of the CORINE wetlands in the Santoña Marshes (Spain), 1 July to 30 September, 2017 to 2026:

| Metric of each year | Sen's slope per year | p (Mann-Kendall) |
|---|---|---|
| mean | +0.0022 | 0.032 |
| median | −0.0005 | 0.86 |

With the mean there is a "significant" trend; with the median, none. So, with the **annual** step and the metric mean or median, every trend
table also computes that of the other one, on the same years, and a **warning** says it if the result changes:

> the sign of the slope depends on how the images of each year are summarized: mean +0.0022 per year (p = 0.032), median -0.00054 per year
> (p = 0.86). A slope with p >= 0.05 is not a trend the other way, but the significant one rests on that choice (...)

| Column | What it is |
|---|---|
| `other_metric` | the other metric: `median` if you asked for the mean, `mean` if you asked for the median |
| `slope_other`, `p_other` | Sen's slope and the p-value with it |

| What happens | How to read it |
|---|---|
| Both say the same (no warning) | the trend does not depend on this choice. It does not prove that it is real: it may fail for other reasons |
| Only one is significant, with the same sign | **weak evidence**, not a contradiction: 0.04 and 0.06 are almost the same evidence ([Gelman and Stern, 2006](https://doi.org/10.1198/000313006X152649)). Give both |
| The sign changes and at least one is significant | do not report it as a change of the place. Look at the values of each year and each day: often a few images weigh a lot (clouds not filtered, haze, the tide, a flood), or some years have images of other dates |

**Do not choose the metric by its p-value.** Trying both and giving only the significant one increases the false trends. Decide beforehand which one you
use, and give the other as a check.

**Which metric each tool uses by default, and why.**

- **The series, the trends (table and map) and `compare_series` use the mean.** It uses every image, so with few a year and errors without extreme values it
  varies less than the median (with normal errors and many images, the variance of the median is π/2, 1.57 times that of the mean). And means can be
  chained: the mean over the pixels of the mean of each pixel is easy to interpret. In exchange, a single bad image moves it.
- **The maps of a period and `compare_map` use the median.** In a map every pixel is seen, and a cloud not filtered in one image leaves a spot in the mean. The
  median ignores it while the bad images of that pixel are fewer than half; so it is common in image composites
  ([Flood, 2013](https://doi.org/10.3390/rs5126481)).
- So the table of a comparison and its map may not agree. To compare them, ask for the same `metric` in both.

**How often the result changes.** In 30 real series (10 places in Spain; NDVI of Sentinel-2, and NDVI and albedo of Landsat; July to September), 28 said
the same with both, in 2 only one was significant and in none the sign changed. In simulated series with the same trend in both metrics (10 and 30
years, 4 and 15 images a year, 10 % of the images with values too low), only one was significant in 0 to 26 % of the series, above all if the trend is
weak for the years there are; the sign changed, with one of them significant, in less than 0.2 %. So a change of sign is rare by chance and worth a look; a crossing of
p = 0.05 is not.

**Limits.**

- It only compares the mean and the median of each year, not the statistic of the pixels of the region (`stat`), the filters, the dates or the pixel size.
- That both agree does not rule out that both fail: if more than half of the images of a year have the same problem, the median has it too.
- The warning does not prove that the two trends differ. In Santoña, the trend of the yearly difference between the mean and the median is not significant
  either (p = 0.21): ten years are not enough to know.
- It is not computed with the monthly and 16-day steps, with other metrics (maximum, sum, percentiles), nor with the variables of one image or one metric a year (GPP,
  snow). Nor, unless you ask for it with `check_metric=True`, with the climate, which has no gaps of clouds, or the data given by their ID, which may be totals.
- It has a cost: Earth Engine computes the values of each year twice, at the same time. `check_metric=False` (`--no-check-metric`) removes it. QGIS and the apps always do it.

### Trends by zones: does the trend depend on the elevation?

A trend that is significant below 2400 m and not above **does not show** that only the lower areas change: a p-value of 0.03
and another of 0.09 can come from the same slope with a little more noise ("the difference between *significant* and *not
significant* is not itself statistically significant", [Gelman and Stern, 2006](https://doi.org/10.1198/000313006X152649)).
In 4,000 simulations of three zones with **the same** trend over 26 years, some zones were significant and others not in 25
to 73 % of the cases. What answers the question is the trend of the **difference** between the zones.

With `zones`, the trend table gives both: a row per zone, and the trend of the yearly difference between each pair of zones
(`zone_differences`). The zones are those of the [gradients](#gradients-elevation-bands-and-profiles): the bands of a variable
(`{'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [2000, 2400]}`), the classes of a categorical layer or the land
covers of a map (`{'landcover': 'CORINE', 'year': 2018}`).

| Tool | How |
|---|---|
| Python, MCP server | `trend_table(..., zones={...})` |
| Command line | `monitoreo trend ... --zones '{...}'` |
| R | `mo_trend_table(..., zones = list(...))` |
| QGIS | **Trends**, **Table by zones**, with the bands of **Gradients** |
| Earth Engine app | **Trends**, **by the bands of Gradients** |
| Assistant | ask it: "does the change depend on the elevation?" |

How it is computed:

1. The value of each year in each zone (the mean of its pixels, or another `stat`), as a table of the zone alone.
2. For each pair of zones, the difference of each year: the value of the first one (`zone`) minus that of the second
   (`other_zone`), only in the years with a value in both (`n`).
3. The trend of those differences, with the same test (`test`) and Sen's slope. It is a **paired** test, the idea of
   [Santer et al. (2000)](https://doi.org/10.1029/1999JD901105) for series of temperature: what the zones share (a
   snowy winter in every band) cancels out, so it sees smaller differences than comparing the two slopes with their errors.
4. With several pairs, some difference would come out significant by chance: in the same simulations, in 12 % of the cases
   with three zones. `p_adjusted` corrects the p-values of the pairs of each region and part of the year with
   [Holm (1979)](https://www.jstor.org/stable/4615733), and `significant` is `p_adjusted < alpha` (3 to 4 % of the cases).
   Each region and part of the year is tested apart: with twelve months, expect some difference by chance in about one table
   in three, and the note under the table says it.
5. With `deseasonalize`, the difference of a year is that of the months with a value in both zones: a month that only one of
   them has does not look like a difference.
6. **Small zones.** The table has the area of each zone (`zone_ha`, and `zone_percent` of the zones of its region). A zone under
   1 % of that area, or under 30 pixels of the map of the zones (30 ha with CORINE, 2.7 ha with the Copernicus elevation), is in
   the table but not in the pairs, and a **warning** names it (also in `small_zones`): each pair more makes the correction of the
   others stricter. In simulations of four zones and two tiny ones over 42 years, a zone whose trend differs by 0.03 standard
   deviations a year is found in 26 % of the cases with the tiny ones in the pairs and in 41 % without them, with the same
   false differences (3.5 %). The limit depends only on the size and is fixed beforehand. It is a convention, not a test. If fewer
   than two zones would be left, all are compared. To compare them all in the package, the command line, the MCP server and R,
   add `'all_pairs': True` to `zones`, and decide it before you look at the p-values.

**An example.** The snow season of the Aigüestortes National Park (WDPA 196014) with MODIS, October to May, 2000-2001 to
2025-2026 (`SCD`, the days with snow, in the bands below 2000 m, 2000 to 2400 m and above):

| Zone | Sen's slope (days/year) | p |
|---|---|---|
| below 2000 m | −1.23 | 0.034 |
| 2000 to 2400 m | −1.31 | 0.028 |
| 2400 m or more | −0.74 | 0.086 |

| Difference | p | corrected p (Holm) |
|---|---|---|
| below 2000 m − 2000 to 2400 m | 0.57 | 1.0 |
| below 2000 m − 2400 m or more | 0.86 | 1.0 |
| 2000 to 2400 m − 2400 m or more | 0.31 | 0.93 |

Reading only the first table, the snow season would be shorter "only below 2400 m". The second one does not show that the
zones differ: the data are compatible with a shorter season in the whole park.

Check that the answer does not hang on one year or on the dates of the season. With the melt-out day (`SMOD`) from October to
June, the corrected p of 2000 to 2400 m against 2400 m or more is 0.066 with the 26 seasons, 0.043 without the last one and
0.37 with a season until July: a result like that is not a finding. The season must also end after the melt of every zone.

**How to read it**

- `significant` true: there is evidence that the trends of those two zones differ, if `p_ar1_adjusted` is also below `alpha`; if it
  is not, it is a hint. Its `slope` is by how much, in the units of the variable per
  year (negative: the first zone goes down more, or up less, than the second).
- `significant` false: it is **not shown** that they differ. It does not prove that they are equal: with few years the test
  only sees big differences.
- The slope of the difference is near the difference of the two slopes, but not equal (they are medians).

**Its limits**

- Years that depend on those before give too many differences, as in any Mann-Kendall test: 15 % instead of 5 % with an
  autocorrelation of 0.3, 38 % with 0.6. So
  `zone_differences` also has `p_ar1` (MK-AR1, see [above](#autocorrelated-yearly-values-mk-ar1-hamed-rao-and-tfpw)) and
  `p_ar1_adjusted`, corrected with Holm: with it, 7 and 10 %. The note (`zones_note`) says «differs» when some
  difference resists it and «may differ», a hint, when none does, and a **warning** says how many do not.
  `'hamed-rao'` (22 and 37 %, and 12 % without autocorrelation) and `'tfpw'` (17 and 48 %) do not solve it (simulations of 26
  years and three zones). If the
  differences come in runs of years, take the result as a hint, not as a proof.
- With fewer than six years and three zones, not even the clearest difference would be significant; the note says so.
- Without `deseasonalize`, the value of a year is that of the images each zone has. If the clouds or the snow leave different
  dates in the high zones and that changes over the years, part of the difference is that of the dates.
- The difference is in absolute units: a zone with 30 days of snow cannot lose as many as one with 200. A different trend
  in days can be the same in percentage.
- Two zones differ in more than their elevation (aspect, vegetation, slope): the test says that their trends differ, not why.
- Choose the breaks before seeing the trends: trying several until one is significant finds differences that are not there.
- The zones of a variable with dates are those of its map of the whole period, the same pixels every year.
- `seasonal` (the seasonal Kendall test) is given for each zone; the regional one is not, as the zones are parts of one area.

For the classroom: compute the three trends of a mountain by bands, ask which bands change, and then show the table of the
differences. It works as an exercise on what a p-value does not say, with [elevation-dependent
warming](https://doi.org/10.1038/nclimate2563) (Pepin et al., 2015) as its background.

### A common trend of several series: seasonal and regional Kendall

The trend tables (`trend_table`, `monitoreo trend`, `mo_trend_table()`) add two tests that combine the Mann-Kendall
tests of several series into one trend:

- **Seasonal Kendall** ([Hirsch et al., 1982](https://doi.org/10.1029/WR018i001p00107)), with step `monthly` or
  `16-day`, in each region (`seasonal`): is there a trend of the whole year, without the seasonal cycle? Each month is
  compared only with the same month of the other years (January with January), so the seasonality plays no part, and
  the S of Mann-Kendall of the months are added.
- **Regional Kendall** ([Helsel and Frans, 2006](https://doi.org/10.1021/es051650b)), with two or more polygons in the
  region, in each part of the year (`regional`): is there a trend common to all the places? It detects a widespread
  change even when no polygon alone has years enough for its trend to be significant.

How it is computed: S = the sum of the S of the series (those with 2 years with a value at least), z = (S − sign(S)) /
√variance (with the **continuity correction** of Hirsch et al., 1982), and the slope is the **median of the slopes
between pairs of years within each series** (the seasonal or regional Sen slope, in units per year). The variance is
given in two ways, hence two p-values:

| Column | Variance | Assumes |
|---|---|---|
| `p_independent` | the sum of the variances of the series (corrected for ties) | independent series |
| `p_corrected` | plus their covariances, with the estimator of Dietz and Killeen as [Hirsch and Slack (1984)](https://doi.org/10.1029/WR020i006p00727) use it with missing years | correlated series |

The months of a year, or neighbouring places, **are correlated**: a dry year lowers the NDVI of all of them. Then
`p_independent` finds trends that do not exist: in simulations without a trend, with 12 months and a common yearly shock,
`p_independent` < 0.05 came out in 49 % of the cases and `p_corrected` < 0.05 in 4–5 % (6, 12 and 20 years, 400 simulations
each). That is why `significant` is that of `p_corrected`. The covariances are estimated from the years themselves:
with few years (fewer than about 10) they are noisy, and so is `p_corrected`, which can even be below `p_independent`:
the tools that show these tests **warn** with fewer than 10 years, and a common trend is to be trusted only if both are
low. In the monthly NDVI of MODIS of two boxes
of Sierra Nevada (2005–2020), the western one gave p = 0.0003 assuming independent months and p = 0.063 with their
covariances.

<a id="a-place-and-its-control"></a>**A place and its control: do their trends differ?** With a region of two to four polygons (a place and its [control
ring](#the-control-ring), two parks), the trend table also gives the trend of the yearly difference between each pair of
them: `region_differences`, of `region` minus `other_region`, computed as that of the
[zones](#trends-by-zones-does-the-trend-depend-on-the-elevation) (paired years, Sen's slope, MK-AR1), with Holm over all the
pairs and parts of the year, since a single answer is read from them,
and `regions_note`, which says what they let say:

| The note says | When | How to read it |
|---|---|---|
| The trend differs | `p_adjusted` and `p_ar1_adjusted` below `alpha` (with fewer than 8 years MK-AR1 cannot be computed, and the note says it) | there is evidence that the slopes differ |
| The trend may differ | only `p_adjusted` | a hint: it does not hold when each year depends on the one before |
| The trend is not shown to differ | neither | not shown, which is not that they are equal |

It compares the slopes, and the homogeneity test that follows compares how steady the trends are. In simulations of two
regions with the same slope, one of them with three times the noise of the other, the homogeneity test found a difference
in 23 % of the cases with 26 years and in 68 % with 42 (10 % if both share most of their variation), and the trend of the
difference in 4 %. So with two to four regions the warning of the homogeneity test says what the difference supports. With
more regions there are too many pairs, and only the homogeneity test remains, as with two polygons of the same name. With an autocorrelation of 0.6, the
difference gives 28 to 52 % of false differences with Mann-Kendall and 5 to 12 % with MK-AR1. A difference in trend between a place and its control does not
say by itself what caused it: they must have been alike before.

**Do the series share the trend?** A common trend can be significant because of one series alone. The summer albedo of
Landsat, 1985–2025, rises in El Ejido (greenhouses; p < 0.001) and not in Tabernas (p = 0.82), and the regional test of
both says p = 0.0009: a trend that Tabernas does not have. Each test therefore comes with the **homogeneity test** of
[van Belle and Hughes (1984)](https://doi.org/10.1029/WR020i001p00127), whose null hypothesis is that the series have the
same trend. With Zᵢ = Sᵢ / √var(Sᵢ) of each of the k series (without the continuity correction, as they do), the sum of
(Zᵢ − mean Z)² follows a chi-square of k − 1 degrees of freedom:

| Column | What it is |
|---|---|
| `chi2_homogeneity`, `p_homogeneity` | the test as published, which assumes independent series |
| `p_homogeneity_corrected` | the same statistic with the correlation of the series, estimated as in `p_corrected` ([Dietz and Killeen, 1981](https://doi.org/10.1080/01621459.1981.10477624)); empty with fewer than 3 years per series |
| `homogeneous` | `False`, with a **warning**, if the second one (or the first where it is empty) is below `alpha` |

In that example p = 0.0006 and 0.001: the regions differ. When they do, read the trend of each one in its own row, not
the common trend nor its slope.

- **Why two values.** Neighbouring regions share the good and the bad years, so a difference between them is clearer than
  the first test supposes. In simulations of 2 regions and 20 years with a correlation of 0.9, one with a trend of 2
  standard deviations and the other without any, the published test found the difference in 20 % of the cases and the
  corrected one in 97 %; without differences both stayed at 5 % or less.
- **Few years.** The normal approximation needs about 10 years or more. With fewer than 3 years per series the
  correlations are badly estimated (the corrected test missed clear differences), and the published test decides. It sees
  little when the series go together: with 12 months of 24 years, a correlation of 0.6 and a trend of 2 standard
  deviations in one month alone, it found the difference in 5 % of the cases (with 36 years, the corrected test in 70 %).
  So with 12 months and fewer than 36 years, `homogeneous` = `True` says little: look at the trend of each month.
- **Correlated years.** Like Mann-Kendall, it supposes that each year is independent of the one before. With an
  autocorrelation of 0.3 it finds false differences in about 10 to 20 % of the cases, and with 0.6 in 25 to 50 % with 2 to 4 series
  and about 80 % with 12 (25 to 40 years).
- **It compares how steady the trends are (Z), not their slopes.** With the same slope, a region with fewer years or more
  noise has a lower Z: for a few regions, read their [yearly difference](#a-place-and-its-control). `True` does not prove that they are alike either: with few years it may miss the difference.
- One significant region beside another that is not does not show by itself that they differ
  ([Gelman and Stern, 2006](https://doi.org/10.1198/000313006X152649)): that is what this test is for.

**Years that depend on the one before.** `p_corrected` takes into account the correlation between the series, not that of a year
with the next. `p_ar1` adds the second: the z of `p_corrected` divided by √(n/n\*) of MK-AR1, with the mean φ (`phi`) and the mean
years of the series. It is an approximation of ours, and a **warning** says if the common trend stops being significant with it.

Checked against pyMannKendall 1.4.3 (`seasonal_test`, and the variance of `correlated_seasonal_test`, which does not
apply the continuity correction). Each series always uses the Mann-Kendall test, whatever `test`. Not yet in the trend maps, the
QGIS plugin and the Earth Engine app.

### False discovery rate of the trend maps

A map of a trend tests each pixel: with `alpha` = 0.05, about 5 % of the pixels **without** a trend come out
significant, and a region has thousands of pixels, so a map of "significant" pixels can have many false ones. The option
`fdr` (off by default; `--fdr` in the command line, **or significant with FDR q =** in the QGIS
plugin, **or those significant at a false discovery rate q =** in the Earth Engine app) keeps instead the pixels significant at the **false discovery rate** q of the procedure
of Benjamini and Hochberg (1995): of the pixels kept, at most a share q is expected to be false discoveries.

1. The m p-values of the pixels of the region with a trend are sorted: p(1) ≤ p(2) ≤ … ≤ p(m).
2. The threshold is p\* = the largest p(i) with p(i) ≤ (i / m) · q.
3. The pixels with p ≤ p\* are significant (none if no p(i) passes).

Earth Engine does not sort millions of pixels: it gives a **histogram of log10 p** of the region (1200 bins from
10⁻¹² to 1, 100 per decade, each about 2.3 % of p wide; finer near 0, where p\* is), and p\* is the upper edge e of the
last bin whose count of p-values up to it, C, passes e ≤ (C / m) · q. That p\* is that of the procedure or a little
smaller: never more significant pixels than the exact procedure (on simulated p-values, within 1 % of them). The map is
then the trend with only the pixels with p ≤ p\*. In `download_trend`, the p-values are those of the pixels of the grid
of the GeoTIFF (its resolution); in `trend_map` and the Earth Engine app, those of every pixel of the data or, in a
region with more than 250 000 of them, of those under 20 000 random points (`sampled` in the result; `m` counts the
points with a value), which keeps the map quick, as Earth Engine computes the trend only around the points. Each is the
p-value of one pixel of the data (at their scale, `scale`): never that of a bigger pixel, which Earth Engine would
compute from the images averaged over it, nor an average of p-values. With random points, p\* is an estimate of that
of all the pixels (the shares of p-values of 20 000 points are those of the region within less than half a percentage
point); the GeoTIFF of `download_trend` (and the QGIS plugin) uses every pixel of its grid.

The result says it: `fdr` = {`q`, `p_star`, `m` (pixels with a trend), `significant` (pixels kept), `scale`}, also in the name of
the layer, the metadata of the GeoTIFF (`monitoreo`) and the README of the results, e.g. *FDR q = 0.1
(Benjamini-Hochberg): p <= 0.0031, 1520 of 48210 pixels of 30 m*. `fdr` and `alpha` are two thresholds of the same p-values:
give one of them.

- **Spatial autocorrelation**: neighbouring pixels have similar values, so their tests are not independent. With that
  positive dependence the procedure stays valid, or a bit conservative, and Wilks (2016) recommends **q = 2·alpha**
  (e.g. q = 0.1 for alpha = 0.05) to keep the power of the test.
- The test of each pixel is that of `test`: if the years depend on each other, `mk-ar1` gives better p-values to start with
  (Hamed-Rao and TFPW do not: they give more false trends).
- The FDR is that of the pixels of the region: the same pixel can be significant in a small region and not in a large
  one (or the other way round), as m and the share of pixels with a trend change.

#### When no pixel is significant

With few years or a small q (or `alpha`), often no pixel passes. The map is then empty: its legend says **No significant
pixel** instead of a colour ramp, and a warning gives the smallest threshold that would keep any pixel, also in
`none_significant` of the result: `min_q` with `fdr` (the smallest (m / i) · p(i), from the same histogram, rounded up)
or `min_p` with `alpha` (the smallest p-value). For example, the NDVI of MODIS in Doñana National Park from 2014 to 2023
(6373 pixels of 250 m) has no significant pixel with q = 0.001, and the smallest q that keeps any is 0.825: up to
82.5 % of the pixels kept would be expected to be false.

That number says how far the data are from the threshold. **It is not a threshold to use**: q (or alpha) is chosen
before seeing the map, and one chosen so that the map is not empty no longer controls its false pixels. An empty map
does not prove that there is no trend either: with 10 years, the test only finds the strong ones.

#### When to use the FDR: an example

Example: the trend of the NDVI in Sierra Nevada 2001-2024 with MODIS at 250 m: about 27 000 pixels, a Mann-Kendall
test in each one.

- **Without FDR** (alpha = 0.05): even if nothing changed, ~5 % of the pixels (~1350) would come out significant by
  chance, grouped in patches by the spatial autocorrelation. An "X % of the sierra is greening" would be inflated.
- **With FDR** q = 0.1 (Benjamini-Hochberg): of the pixels marked, at most 10 % on average are false positives.

The threshold of p that results: **p\* ≤ q · R / m** (about equal; R = pixels marked, m = total). With q = 0.1 and
m = 27 000, the values of the table are upper bounds of p\*:

| Pixels with a trend | p\* (upper bound) |
| --- | --- |
| no signal | ≈ 0.1 / 27 000 ≈ 0.000004 (almost as Bonferroni) |
| 10 % | ≈ 0.01 |
| 50 % | ≈ 0.05 |
| more than 50 % (widespread change) | > 0.05: more permissive than alpha = 0.05, and that is right |

q is not a threshold of p: the FDR is demanding with little signal and relaxes with much. That is why Wilks (2016)
recommends q = 2·alpha. MonitorEO shows p\* in the result.

- **When to use it**: when the result is the map (where there is a trend, what area changes), when comparing the
  shares of pixels with a trend between areas, and in maps of significance that are published.
- **When it is not needed**: a single regional series (one test), a pixel or plot chosen beforehand, or exploring
  without claiming significance.
- **Caution**: the FDR does not correct the temporal autocorrelation of each series; with autocorrelated residuals use
  MK-AR1 too ([above](#autocorrelated-yearly-values-mk-ar1-hamed-rao-and-tfpw); Hamed and Rao 1998,
  [doi:10.1016/S0022-1694(97)00125-X](https://doi.org/10.1016/S0022-1694(97)00125-X)).
- **Interactive map**: in regions of more than 250 000 pixels p\* is estimated with 20 000 random points; if the
  significant pixels are very few (< 0.5 %) the threshold is unstable: for conclusions, use the GeoTIFF of
  `download_trend`, which applies BH to all the pixels.
- **A map of z with FDR** (a comparison of periods in standardized anomalies): the result also says the |z| that a
  pixel needs to pass p\* (`z_star`, with the years of the reference and of the other period: t\* of Student with
  n − 1 degrees of freedom × √(1/k + 1/n); a pixel with fewer years needs more). With few years and many pixels it is
  high: in Picos de Europa (MODIS 250 m, spring 2017 against 2003–2016, 11 570 pixels) q = 0.1 asked for |z| ≥ 4.7 and
  kept 73 pixels, and q = 0.2 (2·alpha, with alpha = 0.1) |z| ≥ 3.8 and 179, while 761 pixels had z ≤ −2 (and 149 z ≥ 2). Read such a map as the
  core where the change is surely there (and, with so few years, only where it is large), not as its extent: for the extent, the map of z without FDR, its
  distribution, or a control area.

Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: a practical and powerful approach to
multiple testing. *Journal of the Royal Statistical Society: Series B (Methodological)*, 57(1), 289–300.
[doi:10.1111/j.2517-6161.1995.tb02031.x](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x) ·
Wilks, D. S. (2016). "The stippling shows statistically significant grid points": how research results are routinely
overstated and overinterpreted, and what to do about it. *Bulletin of the American Meteorological Society*, 97(12),
2263–2273. [doi:10.1175/BAMS-D-15-00267.1](https://doi.org/10.1175/BAMS-D-15-00267.1)

## Comparison of two periods

A **reference period** (`start` to `end`) and **the other period** (`other_start` to `other_end`).

- **In table and chart** (`compare_series`): the mean of each part of the year (`step`: months, 16 days or the year)
  over the years of each period, and their difference (other − reference). The table and the CSV also have the
  **standard deviation between the years** of each period (`std_reference` and `std_other`: that of the sample, with
  n − 1; empty with a single year with data) its years with data (`n_reference` and `n_other`) and the mean
  coverage of those years (`coverage_reference` and `coverage_other`, from 0 to 1). With
  `step='annual'` the chart draws the **value of each year** as a point of the colour of its period and the mean of each
  period as a line (a panel per region), to see whether the difference goes beyond the variation between years. It is a
  description, not a test: with few years the standard deviation is very unsure, and consecutive years are often not
  independent. Features of the same name are numbered from the second one («plot (2)»).
- **In map** (`compare_map`, `download_comparison`): the variable aggregated over time (as in the maps) in each period
  and their difference; the GeoTIFF has the bands `difference`, `reference` and `other`.
- **In standardized anomalies** (`z=True` in `compare_map` and `download_comparison`; the box **In standardized
  anomalies (z)** of the app): the metric of each year of the other period (in its season), their mean, minus the
  mean of those of the years of the reference period (at least 3), divided by their standard deviation between years:
  z = −2 is two standard deviations below the usual of the reference years. The GeoTIFF has the bands `z`,
  `difference`, `reference`, `reference_std`, `other` and `p_value`.
- **With FDR** (`fdr=0.05` with `z=True`; `--fdr 0.05` in the command line; the box **Only the pixels significant at a false
  discovery rate q =** next to that of z in QGIS and in the app): only the pixels whose difference is significant with the false discovery rate of Benjamini-Hochberg are
  kept (see [False discovery rate](#false-discovery-rate-of-the-trend-maps)). The `p_value` of each pixel is that of a t test of Student of the mean
  of the other period against that of the reference: t = difference / (standard deviation × √(1/k + 1/n)), with n − 1
  degrees of freedom (n: the years of the reference; k: those of the other period). With few reference years (e.g. 3,
  2 degrees of freedom), only very large differences are significant.
- **Without the trend of the reference** (`detrend=True` with `z=True`; `--detrend` in the command line; the box
  **Take out the trend of the reference years** of the app and **against the line of the reference years** of QGIS;
  off by default): when the reference years already have a trend (a greening that goes on, a slow decline), their mean
  is not what the other period would have been without a change, and the map of z mixes that trend with the change.
  With `detrend`, each pixel fits the least-squares line of the values of its reference years (at least 4) and the
  other period is compared with the **prediction of that line for its mean year**: `reference` is that prediction,
  `reference_std` the residual standard deviation around the line, z = (other − prediction) / residual deviation, and
  `p_value` is that of Student's t of a prediction, t = difference / (residual deviation × √(1/k + 1/n + (t̄ₒ − t̄)² /
  Sxx)), with n − 2 degrees of freedom (t̄ₒ and t̄ the mean years of the other period and of the reference, Sxx the sum
  of the squares of the reference years around their mean; Draper & Smith, 1998,
  [doi:10.1002/9781118625590](https://doi.org/10.1002/9781118625590)). Read its
  [limitations](#limitations-of-the-map-without-the-trend) before using it.

### Limitations of the map without the trend

`detrend` answers a different question from the map with the mean: not «is the other period unusual for the reference
years?», but «is it off the line that those years were following?». That answer rests on assumptions that the data
rarely prove, so it is off by default and is best read next to the map of z with the mean.

- **The line is extrapolated.** The prediction carries the trend of the reference beyond its last year. The farther
  the other period, the larger (t̄ₒ − t̄)² / Sxx and the less sure the prediction; and nothing says that the trend
  went on: a greening that stopped, or a decline that levelled off, is read as a change in the other period.
- **A line is a model.** A cycle (wet and dry years in turn), a break (a fire or a change of management inside the
  reference) or a curve (a recovery that slows down) are not lines: their residuals are not noise, the residual
  deviation is too large or too small, and the z is wrong. Look at the [trend](#seasonal-trends-mann-kendall-and-sen)
  and the time series (`time_series`) of the reference before trusting the line.
- **It costs power.** The line spends two degrees of freedom (n − 2 instead of n − 1) and its prediction adds its own
  uncertainty, so only larger changes are significant. In one run in Picos de Europa (MODIS NDVI at 250 m, 9 May to
  25 June, 2017 against 2003-2016), the map with the mean kept 73 pixels at FDR q = 0.1, and the map without the trend
  none.
- **The same |z| means less.** z divides by the residual deviation only, which is smaller than the deviation between
  years, while the p-value also counts the uncertainty of the line. So a map without the trend has more pixels with
  |z| ≥ 2 even without any change: compare the two maps by their p-values, or by the |z| that the FDR asks (`z_star`),
  not by how many pixels pass a |z|.
- **It needs more years.** At least 4 reference years with a value on the pixel (2 degrees of freedom), and a line of
  4 or 5 years is fragile: one odd year tilts it. 10 years or more are best.
- **New years only.** The other period must not overlap the reference (the tools refuse it): the p-value is that of
  years outside the line, not inside it.
- **Independent years.** The test takes the years as independent and normal around the line, without a correction
  for autocorrelation (such as that of [MK-AR1](#autocorrelated-yearly-values-mk-ar1-hamed-rao-and-tfpw) in the trend maps): with
  correlated years the p-values are too small.
- **Seasons across the new year.** Each season is counted in the year in which it starts, and a period that starts
  or ends inside a season keeps part of it: the mean years move and with them the prediction. With a season such as
  `11-01` to `03-31`, start and end both periods with whole seasons.
- **The bands change meaning.** In the GeoTIFF, `reference` is the prediction of the line for the other period (not
  the mean of the reference years) and `reference_std` the residual deviation; the README of the file and the viewer
  say so.

## Standardized anomalies

`anomalies` (`monitoreo anomalies`, `mo_anomalies()`, the MCP server and the assistant) gives the **z of each step**
of a time series (`step` daily, monthly, 16-day or annual): its value minus the mean of the same part of the year (that month,
those 16 days; the year) in the years of the reference period (`reference`, by default the whole
period; one that begins before `start`, as the study of 2021 to 2025 against 2017 to 2020, makes the series start with it, and a
warning says so if that adds steps; it cannot end after `end`), divided by their standard deviation (sample). A part of the year needs at least `min_years` (3) values in
the reference; with fewer, or without variation between them, it has no z. A daily step (e.g. a heat wave) is compared
with the days of the reference years within 7 days of the same date, as one day a year is too few and often cloudy.

It also gives the **episodes**: runs of consecutive steps with |z| ≥ `threshold` (1.5) of the same sign, with their
first and last step, number of steps, peak (the most extreme z), intensity (the sum of their z) and mean z. A step
without a z ends an episode. They are written to a CSV of the steps and another of the episodes, with a chart of the z.

```python
# The summers of 2001-2024 of the Sierra de las Nieves against those of 2001-2015
mo.anomalies({'wdpa_id': 555700945}, 'NDVI', 'Modis', '2001-01-01', '2024-12-31', step='annual',
             season=['06-01', '09-30'], reference=['2001-01-01', '2015-12-31'], csv='anomalies.csv')
```

The reference may also be given in years: `reference=[2001, 2015]` is from 1 January 2001 to 31 December 2015.

The z says how unusual a step is against the variation of the reference years, not whether the change is lasting (for
that, the [trends](#seasonal-trends-mann-kendall-and-sen) or the [recovery](#recovery-after-a-disturbance)).

**How unusual a z is: `p_value`.** The mean and the standard deviation of the reference are estimates from n values,
and with few years they miss a lot. Without any change (independent, normal values), the z of a step outside the
reference is √(1 + 1/n) times a Student's t with n − 1 degrees of freedom: |z| ≥ 1.5 comes up in 32 % of the steps
with 3 reference years, 19 % with 10 and 13 % with many (the normal distribution). So each step also has `p_value`,
the two-sided probability of a value so far from the mean without any change, with that predictive t:
(value − mean) / (sd·√(1 + 1/n)). A step inside the reference is part of its own mean and standard deviation, so its
|z| cannot exceed (n − 1)/√n (1.15 with 3 years: never the threshold of 1.5); its `p_value` leaves it out of the
reference (n − 1 values, n − 2 degrees of freedom). `in_reference` says whether the step is inside the reference,
and `coverage`, the part of the region with data: the bars of the steps with less than half, or that a warning names, are hollow. A
daily step has no `p_value`: its reference days mix days of the same year and of different years, which are not
independent.

The summary of each region gives `reference_n_min` (the reference values of the part of the year with fewest),
`steps_in_reference` and `false_alarm`, the expected share of the steps outside the reference with |z| ≥ `threshold`
without any change with those values. The tools **warn** when the reference has fewer than 10 years and when every
step is inside it (the default reference is the whole period) or the bound of their z is below the threshold. Best is
a reference before the years studied, of 10 years or more.

**Where an episode was.** The z of the series is that of the region (its spatial statistic); the map of the
standardized anomaly on each pixel of an episode is a [comparison of periods](#comparison-of-two-periods) with `z`: the
days of the year of the episode (from the first day of its first step to the last day of its last one; in an annual
series, its season) in its years, against the same days in the reference years. `anomalies` gives the arguments of
that map for each episode (`episode_maps`: `start` and `end` of the reference, `other_start`, `other_end`, `season`,
`metric` and `z`), for `compare_map` or `download_comparison` with the same region, variable and filters; an episode
across the new year has none (its days are not those of one year: map each year), nor a reference of less than 3 years
(z needs them). In an annual series with a season across the new year (e.g. `11-01` to `03-31`), the map takes the
whole seasons of the episode and those that start within the reference: with October to May and the reference
`2000-10-01` to `2020-09-30`, the 20 seasons from 2000-01 to 2019-20 (until 31 May 2020). If the series begins inside a season, its z counts that cut season but the map leaves it out of the reference. The map of a daily episode compares its days with the same days of
the reference years, not with the 15 days around them as its z does: with clouds, many pixels may have no value. The command line prints the whole
command of that of the strongest negative episode and of the strongest positive one (the greatest intensity, which counts how long it lasted, not the highest
peak: when another episode of that sign has a more extreme step, it says which), so that a long wet episode does not hide a drought; the QGIS plugin adds the map of the episode chosen in the window of the anomalies (**Map of**), and
the Earth Engine app has **Map of the episode** under the table of the episodes.

```python
res = mo.anomalies(region, 'NDVI', 'Modis', '2010-01-01', '2024-12-31', reference=['2010-01-01', '2019-12-31'])
m = max((e for e in res['episode_maps'] if e['map']), key=lambda e: e['start'])['map']
mo.download_comparison(region, 'NDVI', 'Modis', path='episode.tif', **m)
```

## Burn severity (dNBR)

The severity of a fire is measured with the **dNBR**: the NBR of a period before the fire minus that of a period after
it (each one, the median of its images with the per-pixel filters; the water, the permanent water of the JRC Global
Surface Water and not that flagged in each image, which takes burned land for water: see
[Per-pixel filters](#per-pixel-filters)), classified with the USGS scale (Key and Benson,
2006), like the [UN-SPIDER recommended practice](https://un-spider.org/advisory-support/recommended-practices/recommended-practice-burn-severity/burn-severity-earth-engine),
and it is drawn with the colors of that practice in the maps, legends and charts of every tool:

| Class | dNBR | Color |
|---|---|---|
| Enhanced regrowth, high | < −0.25 | `#7a8737` |
| Enhanced regrowth, low | −0.25 to −0.1 | `#acbe4d` |
| Unburned | −0.1 to 0.1 | `#0ae042` |
| Low severity | 0.1 to 0.27 | `#fff70b` |
| Moderate-low severity | 0.27 to 0.44 | `#ffaf38` |
| Moderate-high severity | 0.44 to 0.66 | `#ff641b` |
| High severity | ≥ 0.66 | `#a41fd6` |

`burn_severity` gives the hectares of each class in each polygon and a GeoTIFF with the bands `dnbr`, `severity` (class
−2 to 4), `nbr_before` and `nbr_after`. It is advisable that the two periods are from the same time of the year or close
to the fire: between different seasons, the seasonal change of the vegetation is confused with that of the fire.

**Hectares without data.** A pixel only has a severity if it has data in both periods. The table of the classes and the
statistics of the RBR and the RdNBR give the hectares that have none (`no_data_ha`) and their percentage of the region
(`no_data_percent`), the same in every row of the region, and from 5 % a warning. The hectares of the classes and the burned
area are only those of the rest: more may have burnt. It happens when the filters removed every image (clouds, snow), when
there is no image, or with Landsat 7, whose images have stripes without data since 31 May 2003. For example, in the fire of
Garajonay of 2012 (EFFIS 8639), with Landsat 7 and the summers of 2011 and 2013, 1,463.6 ha have a severity and 842.1 have
none (36.5 %). The missing ones are not zero, nor can they be shared out among the classes without assuming that they burnt like
the rest. With a condition (`where`), the percentage is that of the pixels that meet it; the water that the water filter removes
also counts as without data. Try longer periods, another sensor or fewer filters.

Besides the dNBR (`index="dNBR"`, the default), `burn_severity` computes two other indices: the
[RBR](#rbr-relativized-burn-ratio), continuous, and the [RdNBR](#rdnbr-relative-dnbr-miller-and-thode-2007), the
relative dNBR of Miller and Thode (2007), with its own classes and also with MODIS.

### The NBR of Sentinel-2: B8A and B12

The NBR of Sentinel-2 of the three indices (dNBR, RBR and RdNBR, and the variable `NBR`) is that of **B8A** (narrow
near infrared, 865 nm, 20 m) and **B12** (shortwave infrared, 2190 nm, 20 m); in Landsat, NIR and SWIR2.

- **Why B8A**: the NBR was defined with the broad near infrared of Landsat TM, its band 4
  ([García and Caselles, 1991](https://doi.org/10.1080/10106049109354290); Key and Benson, 2006), and both near
  infrared bands of Sentinel-2 approximate it. B8A is narrow as the near infrared of Landsat OLI (band 5, 865 nm, that
  of the NBR of Landsat 8 and 9 in MonitorEO) and has the pixel of B12 (20 m), whereas B8 (842 nm) is broad and of
  10 m. With the same NIR in the three indices, the RBR (dNBR / (NBR before + 1.001),
  [Parks et al., 2014](https://doi.org/10.3390/rs6031827)) is coherent with the dNBR it divides.
- **Values of earlier versions**: until MonitorEO v0.3.127 the NBR, the dNBR and the RdNBR of Sentinel-2 used B8 (the
  RBR already used B8A). **Their values changed and are not comparable** with those of earlier versions: recompute a
  fire computed before with Sentinel-2 to compare it with a new one. Landsat and MODIS do not change.
- **The classes do not change**: the thresholds of the USGS (Key and Benson, 2006) for the dNBR and of Miller and
  Thode (2007) for the RdNBR are the same; they were calibrated with Landsat TM, and both NIR of Sentinel-2 are
  approximations of it.

### RBR (Relativized Burn Ratio)

As an alternative to the dNBR, `burn_severity` with `index="RBR"` (**Index** > **RBR** in the Earth Engine app and
in the QGIS plugin, and `--index RBR` in the command line)
gives the **RBR** of Parks et al. (2014) as computed by
[Silva-Cardoza et al. (2022)](https://doi.org/10.3390/rs14133122), who found it the index that best matches the
severity measured in the field:

RBR = dNBR / (NBR before + 1.001)

- The NBR is that of the bands **B8A and B12** of Sentinel-2 (20 m; their NBR5n), and NIR and SWIR2 in Landsat. It is
  in the catalog as the variable `RBR` (Sentinel-2 and Landsat), but it compares two periods, so only `burn_severity`
  computes it: the series, maps and trends of one period refuse it.
- It has **no phenological correction** and is **on the scale of the dNBR of MonitorEO**: the article multiplies the
  dNBR and the RBR by 1000 (an RBR of 0.478 here is 478 there).
- It is a **continuous index, without classes** (there are no palette or thresholds for it yet): it gives its mean,
  median, standard deviation (`std`), coefficient of variation (`cv`, in %), percentiles 10 and 90, minimum and
  maximum and the hectares with data over each polygon, and a GeoTIFF with
  the bands `rbr`, `dnbr`, `nbr_before` and `nbr_after`. The median and the percentiles come from a histogram of
  65,536 buckets of Earth Engine: within about 0.001 of those of the pixels, even with a few extreme values (with the
  default histogram of Earth Engine, the percentile 10 and the median of the unburned surroundings of a fire, with a
  few outliers, came out as the same value).
- The article got its best results with composites of the minimum of one month before and one after the fire
  (`metric="min"`); MonitorEO uses the median by default, as for the dNBR.

### RdNBR (relative dNBR, Miller and Thode 2007)

As an alternative to the dNBR, `burn_severity` with `index="RdNBR"` (**Index** > **RdNBR** in the Earth Engine app
and in the QGIS plugin, and `--index RdNBR` in the command line) gives the **RdNBR** of
[Miller and Thode (2007)](https://doi.org/10.1016/j.rse.2006.12.006), the dNBR relative to the vegetation there was
before the fire, **with the severity classes of the article** (what it measures, its classes and their colours:
[RdNBR: relative dNBR](#rdnbr-relative-dnbr-fires)):

RdNBR = dNBR / √|NBR before|, with |NBR before| of at least 0.001

- **Sensors**: `Sentinel-2` (B8A and B12, 20 m, since 2017), `Landsat` (NIR and SWIR2, 30 m, since 1984) and `Modis`
  (bands 2 and 7 of the daily reflectance, 500 m): Terra (`MODIS/061/MOD09GA`, since 2000), the default, or Aqua with
  `collection="MODIS/061/MYD09GA"` (since July 2002). MODIS is only for the RdNBR (the dNBR and the RBR refuse it),
  and `collection` is only for the RdNBR of MODIS.
- **What it gives**, in each polygon: the **hectares of each class** (`classes`: `region`, `class` from 0 to 3,
  `label`, `rdnbr_min`, `rdnbr_max` and `ha`), the **changed area** (`burned_ha`: the hectares with RdNBR ≥ 0.069, of
  the classes low to high severity; the unchanged one can have areas that burned with very low severity) and the
  **statistics of the RdNBR** (`stats`: mean, median, standard deviation, coefficient of variation in %, percentiles
  10 and 90, minimum, maximum and hectares with data;
  the median and the percentiles as those of the RBR, within about 0.001 of those of the pixels).
  The CSV is the table of the classes, and the GeoTIFF has the bands `rdnbr`, `severity` (class 0 to 3), `dnbr`,
  `nbr_before` and `nbr_after`. The maps draw the band `severity` with the colours of the classes, with their name and
  RdNBR in the legend (*Low severity (RdNBR 0.069 to 0.316)*).
- **The period after, one year after the fire, in the same time of the year as the one before** (the extended
  assessment with which the classes were calibrated): for the August 2023 fire of Teide, before from 15-5-2023 to
  14-8-2023 and after from 15-5-2024 to 14-8-2024.
- As the dNBR and the RBR of MonitorEO, it is **without the offset** of the article (the dNBR of an unburned area
  outside the fire) unless an [offset region](#offset-of-the-dnbr) gives it, and **on the scale of the dNBR**: the
  article multiplies the NBR by 1000 (an RdNBR of 0.641 here is 641 there).
- With **MODIS** (500 m), the classes are **approximate**: the pixels mix burned and unburned land, their RdNBR is
  less extreme and small fires are missed.

### Offset of the dNBR

Between the period before and the period after a fire the land changes also where it did not burn: the pastures and
the heath dry out in summer, a drought lowers the NBR, the phenology moves on. That change counts as dNBR, and over
pastures or heath it can pass the threshold of low severity. With an **offset region** (`offset_region` in Python, R
and the MCP server, `--offset-region` in the command line, **Offset region** in the QGIS plugin, a layer of polygons,
and **Use this region as the offset region** in the Earth Engine app, with that region chosen first), a region of **unburned land near the fire, of the same vegetation** (e.g. a ring around
it without the fire), the median dNBR of its pixels is subtracted from the dNBR **before its classes, the RBR and the
RdNBR**, as the offset of [Miller and Thode (2007)](https://doi.org/10.1016/j.rse.2006.12.006) and
[Parks et al. (2014)](https://doi.org/10.3390/rs6031827):

dNBR − offset · (dNBR − offset) / (NBR before + 1.001) · (dNBR − offset) / √|NBR before|

The answer gives the offset (`offset`), and the band `dnbr` of the GeoTIFF is the dNBR without it. Over the fire of
Lanjarón of September 2005 (Landsat 5), a ring of unburned land around it gives an offset of 0.027; the RdNBR of that
ring has then a median of about 0.

### Perimeter of the burned area

With the burn severity of a fire (dNBR, RBR or RdNBR), `burn_severity` can also give the **perimeter of the burned
area as polygons**, to download it or to use it as the **study area of other analyses**: for example, the series of
the NDVI of the years after the fire only inside what burned. It is asked for with `perimeter` (the file to write) in
Python and R, `--perimeter` in the command line, `perimeter: true` in the MCP server and the assistant, the box
**Perimeter** in the QGIS plugin and **Compute the perimeter** in the Earth Engine app.

- **Which pixels are burned**: those of an index of at least `burned_min`. By default, the value from which its
  classes say burned: **dNBR ≥ 0.1** (low severity and above, USGS) or **RdNBR ≥ 0.069** (changed, Miller and Thode
  2007). The **RBR has no classes**: the value has to be given (e.g. 0.1). Another value can be given with any index,
  e.g. dNBR 0.27 for the perimeter of the moderate and high severity.
- **Patches and islands**: the burned pixels that touch, even by a corner, make a patch. The **patches of less than
  `min_ha`** (1 ha by default: isolated pixels of harvests or clouds left) are left out, and the **unburned islands of
  less than `min_ha`** inside them filled; the bigger islands stay as holes. With `min_ha=0`, every pixel and every
  island.
- **What it gives**: a file of polygons (`.gpkg`, `.geojson` or `.shp`; in the app, GeoJSON or KML) in EPSG:4326,
  with a **MultiPolygon for each polygon of the region** and its fields `region`, `ha` (its area, computed on the grid
  of the pixels), `patches` (its patches), `index`, `burned_min`, `min_ha`, `sensor`, `before` and `after`; and, in
  the answer, `perimeter`, `perimeter_ha` and `perimeter_patches`. Its README explains each field, with its unit in
  UDUNITS.
- **Only the fire** (`seed` or `largest`; `--seed LON LAT` or `--largest`; **Keep** in the QGIS plugin, **Patches**
  in the Earth Engine app): over a large region (a park, a municipality) other patches pass the threshold too: other fires,
  harvests, pastures that dried. With a point in the fire (`seed=[lon, lat]`) the perimeter keeps only the patch that
  contains it (or the nearest to it); with `largest`, only the largest one; the answer says which
  (`perimeter_kept`). The hectares of the classes are still those of the whole region: give the perimeter as the
  region of another burn severity for those of the fire alone. Over a box of 24 × 20 km around the fire of Lanjarón
  of 2005, the perimeter has 480 patches; the largest, the fire, 3,957 ha with Landsat 5 (3,381 ha official).
- **As a region**: `{'file': 'perimeter.gpkg', 'name_field': 'region'}` in Python, the command line and the MCP
  server; `mo_sf(sf::read_sf("perimeter.gpkg"), "region")` in R; the layer of the perimeter in **Region** > **Layer**
  in QGIS; **Use as the region** in the app; and, in the assistant, the study area `burned_area_<n>` that it makes by
  itself.
- It is a perimeter **of the image**, not of the field: it follows the edges of the pixels (20 m with Sentinel-2, 30 m
  with Landsat, 500 m with MODIS), and the pixel filters and the conditions of **Only the pixels where** leave holes
  where there are no data (those of less than `min_ha`, filled).

### Calibrating the thresholds with field plots (CBI or GeoCBI)

The class thresholds of MonitorEO are the published ones: those of the USGS for the dNBR (Key and Benson, 2006) and
those of Miller and Thode (2007) for the RdNBR, calibrated with Landsat TM in North American conifer forests. In a
Mediterranean shrubland, with Sentinel-2 or one year later, **they need not separate the classes equally well**. With
field plots of a fire (or better, of several) where the **CBI** (Composite Burn Index, 0 to 3; Key and Benson, 2006) or
the **GeoCBI** ([De Santis and Chuvieco, 2009](https://doi.org/10.1016/j.rse.2008.10.011), which weights each stratum
by its fraction of cover) was measured, `calibrate_severity` (Python and the MCP server; `monitoreo calibrate-severity`
on the command line; `mo_calibrate_severity()` in R) computes your own thresholds:

- **The model**: it fits to the plots the curve **index = a + b·exp(c·CBI)**, the non-linear form with which Miller and
  Thode (2007) related the RdNBR to the CBI (c searched on a grid from −3 to 3, a and b by least squares for each c),
  and gives the value of the index at the **limits of the CBI classes** of Miller and Thode (2007): 0.1 (unchanged /
  low), 1.25 (low / moderate) and 2.25 (moderate / high).
- **The uncertainty**: 95 % intervals of each threshold from 1000 bootstrap resamples of the plots, and the
  **prediction error by leave-one-out cross-validation** (`loo_rmse`) next to that of the fit (`rmse`). If `loo_rmse`
  is clearly above `rmse`, the curve follows the plots more than the fire (**overfitting**). With fewer than 10 plots
  it refuses; with fewer than 30, or with no plot of a class (its threshold is extrapolated), it warns.
- **The sensitivity**: with the map of the index (`--index-map`, e.g. the GeoTIFF of `burn`), the hectares of each
  class with the calibrated thresholds, with those of MonitorEO and with the calibrated ones shifted together by −0.1,
  −0.05, 0, 0.05 and 0.1 (in the unit of the index): how much the area of each class changes with a reasonable choice
  of the thresholds.
- **The scales**: the index as MonitorEO gives it, without the factor 1000 of the papers (an RdNBR of 0.641 here is
  641 there). Without Earth Engine: it reads a file of points with the index and the CBI of each plot.

Caveats: plots of a single fire give thresholds **for that fire**; for a region, use plots of several fires and
validate by fire (leave a whole fire out), not by plot. The index of each plot must be that of its pixel (or the mean
of a 3 × 3 window if the GPS position has an error of several metres).

## Accuracy of a map of classes and adjusted areas

Counting the pixels of each class of a map (the hectares of `burn`, of `areas`) gives an **area biased by its
errors**: if the map confuses moderate with high severity, the hectares of high come out too many or too few. The
**good practices** of [Olofsson et al. (2014)](https://doi.org/10.1016/j.rse.2014.02.015) estimate the accuracy of the
map and the area of each class without that bias, with a confidence interval, from a **stratified random sample** by
the classes of the map, labelled with its true class:

1. **The sample**: `accuracy_sample` (`monitoreo accuracy-sample MAP.tif`, `mo_accuracy_sample()`) draws the points at
   random inside each class of a GeoTIFF of classes in a projected coordinate system: **50 per class at least** (all
   the pixels of a smaller class) and the rest in proportion to its area (100 per class by default; `--points` for
   another total, `--seed` to repeat the draw). It writes a GeoPackage of points at the centres of their pixels with the
   field `map_class` and the field `reference_class` empty. A warning names the classes with fewer than 50 points (a
   class of a few pixels gets them all, e.g. 1 point in a class of 1 pixel): merge it with a neighbour class, leave it
   out of the map or give more points. Its areas (`mapped_ha`) are those of the whole pixels of the GeoTIFF, the map
   that the sample assesses; those of `burn_severity` weigh the pixels of the edge by the share inside the region, so
   that a small or narrow class can differ by some % (12 % in a test).
2. **The labelling**: fill `reference_class` with the **true class** of each point, from the field or from images of
   higher resolution (PNOA orthophotos, very high resolution images), **without looking at the map** (not to copy its
   errors). It is the part that takes time and the one that gives the result its value.
3. **The estimate**: `adjusted_area` (`monitoreo adjusted-area MAP.tif SAMPLE.gpkg`, `mo_adjusted_area()`) gives:
   - the **error matrix in proportions of area** (p<sub>ij</sub> = W<sub>i</sub>·n<sub>ij</sub>/n<sub>i</sub>, with
     W<sub>i</sub> the fraction of the map of class i);
   - the **user's accuracy** (of what the map says is the class, how much is: the complement of commission), the
     **producer's** (of what is the class, how much the map gets: the complement of omission) and the **overall**, each
     with its standard error;
   - the **adjusted area of each class** (Â<sub>j</sub> = A·Σ<sub>i</sub> p<sub>ij</sub>), with its standard error and
     its **95 % interval** (± 1.96 standard errors), next to the area counted on the map.

Checked against the example of the paper (section 5): deforestation 21,158 ± 6,158 ha, forest gain 11,686 ± 3,756 ha,
overall accuracy 0.947. The sample must be **the stratified one of that same map** (a convenience sample, or one of
another map, is not valid for these estimators), and the unlabelled points are left out (it says so). Without Earth
Engine.

## Recovery after a disturbance

`recovery_metrics` (Python and the MCP server; `monitoreo recovery` in the command line; `mo_recovery_metrics()` in R;
the section **Recovery after a disturbance** in the Earth Engine app; the assistant asks for it by itself) measures how
much a variable changed with a disturbance (a fire, a frost, an avalanche, a pest) and how it recovers, with the
metrics of the post-fire trajectories of [Marcos et al. (2023)](https://doi.org/10.1016/j.rse.2022.113441):

- **The series**: the time series of the variable over the **affected area** from a few years before the event to
  today (monthly is the best; 16 days or annual), its steps without value filled by linear interpolation (`gaps` says
  their share; a filled year is not an observation: in an annual series, and in the maps of the recovery, it is neither
  in the reference nor the first year after the event, and without that first year **there is no impact**, instead of one
  invented between the year before and the next one), decomposed with a robust **STL** (Cleveland et al. 1990; MonitorEO computes it with its own code, the
  same as statsmodels) into seasonality, trend and remainder. **STL is fitted apart before the event and after it**
  (from the step that holds it): a single fit smooths the trend over a window of 13 months, so that a sudden fall
  spreads over it and the trend begins to fall some months before the fire (in a fire of September 2022 in the south
  of Spain, 5 months before), which moved the inflection (tINF, DIT) and lowered the reference (until package
  0.3.146). With fewer than two years on one side, that side takes the seasonality of the other and, as its trend, the
  running median of a year (a note says so).
- **The reference**: the median ± 1 MAD of the series without seasonality in the `reference_years` before the event
  (3 by default), of the steps that end before it: the month (or the 16 days) that holds the event has images before
  and after it, so it is neither in the reference nor in the first year after the event. In an annual series, the years are their windows (the calendar year, or the season): the year whose
  window holds the event is neither in the reference nor the first year after it, as part of its images are before
  the event and part after it (a summer from 1 July to 30 September and a fire on 22 September: that summer is out;
  give a season that ends before the event, e.g. 07-01 to 09-15, to keep it in the reference). In an annual series, the
  period has to hold `reference_years` whole calendar years before the event (for an event of January 2021 and 4 years, from
  2017-01-01: a start in April would leave a part of 2017 in the reference) or, with a season, as many complete seasons: with
  the summers from 06-01, a start on 2017-06-01 gives four. If it starts too late, the error says the start that works.
- **Magnitude**: S95, the near-maximum impact ([Marcos et al. 2023](https://doi.org/10.1016/j.rse.2022.113441)): the
  extreme of the first year after the event (the percentile 5 in a drop, the 95 in a rise) minus the reference median,
  so that negative is a decrease. `impact` is the same value; `impact_pct` and `impact_mad`, in % of the median and in
  MADs. `minimum_effect` is the mildest effect of that year: the median minus the percentile 95 in a drop, the
  percentile 5 minus the median in a rise; positive when at least 95 % of the first year stayed beyond the median in
  the direction of the change, negative when more than 5 % was already back on the other side. **Read them together**:
  S95 is the extreme of a year and is far from 0 also without any event (about 3 MADs in a test with unburned series of
  Sierra Nevada); a minimum effect above 1 MAD is what tells a change from the noise. **Up to package 0.3.165**, `S95`
  was the median minus the percentile 95 (in a drop, the minimum effect of now, not the S95 of the article) and
  `minimum_effect` was called `severity`: do not mix tables or maps from before and after. Up to 0.3.147, `impact` had
  the opposite sign. `direction` says whether the variable
  dropped or rose. That direction is, by default, that of the median of the first year after the event, which a few
  extreme steps can turn: in a series with snowy winters (few clear images, filled between autumn and spring) the
  late frost of 2017 in Picos de Europa came out as an increase of the NDVI without `min_coverage` and as a decrease
  with it. When the direction is known (a drop of the NDVI after a fire, a frost or a defoliation), give it:
  `direction='decrease'` (or `'increase'`) in Python, `--direction decrease` in the command line, `direction` in the MCP
  server and in R, **Direction** in the group Recovery of the QGIS plugin and **Direction of the change** in the Earth
  Engine app. It decides the extreme of the impact, the sign of the minimum effect and the inflection of the trend of every
  series (affected, control, difference) and of the null events; a note of the metrics tells when the median of the
  first year goes the other way (the CSV has the direction given in its column `direction_given`). Against the data,
  the times follow the trend in the direction given (DIT can be the first step after the event) and the impact can
  have the other sign: read them with that note. The null events of `placebo` take the same direction, and the p-value
  of the impact stays two-sided. `recovery_map` keeps the direction of the first year of each pixel. The table of `recovery_metrics` has the columns `S95`, `minimum_effect`, `impact`, `impact_pct` and
  `impact_mad`; the GeoTIFF of `recovery_map` has `S95`, `impact`, `impact_pct` and `impact_mad`.
- **Years of the reference with data** (since the package after 0.3.176): the gaps of the series are filled by linear
  interpolation, and a filled year is not a measurement. `n_reference` counts the years of the reference that have data:
  an annual value or, with finer steps, at least a quarter of the steps of the year (3 months, 6 periods of 16 days; a
  choice of MonitorEO). With fewer than 3, or with a MAD of 0 (half of the values or more are the same), the interval has no
  usable width: with a single year it has none at all, so that no series would ever be «recovered». Then `impact_mad`, `RRT_years` and `recovered_pct` are empty (in the
  difference also `RET_years`, which is read in MADs), `reference_reason` in the metrics says why, and a warning counts
  the years and gives the way out: «only 1 of the 8 reference years has data (7 left out for their coverage): lower the
  minimum coverage (min_coverage) or use another sensor». `S95`, `impact`, `impact_pct`, DIT and the RET of an area stay,
  against the median of the years there are: read them with the same care. An empty RRT therefore has two meanings, «not
  recovered yet» and «not known»; the command line and the notes of the metrics say which. Three years is the least to compute a MAD,
  not enough for a reliable interval (see «A short reference»).
- **Times, in years from the event**: DIT, to the inflection of the trend (the deepest point); RRT, until the trend and
  the running median of a year are back in the reference interval (the **recovery time**; empty if it has not
  recovered yet); RET, until two yearly medians in a row change less than `equilibrium` (5 %): a new equilibrium, which
  can be below the reference.
- **Also**: the share of the loss recovered in the last year (`recovered_pct`; empty, since package 0.3.171, when the impact is within
  1 MAD of the reference median, as a percentage of a loss of almost nothing means nothing: a control that hardly changed
  had 1,030 %; the rule only removes the clearest cases, see «A short reference»), the standardized anomalies (z) after the event against
  the same month of the years before, the Mann-Kendall test and Sen slope of the yearly means before and after the
  event (only of the years with data, and none with fewer than 4: until package 0.3.176 the filled years counted, and a flat
  series seen in 2000, 2002 and 2007 had a «significant» trend, p = 0.006; in a year with some steps without data, the
  mean is that of the others without their seasonality, so that the missing months do not move it), and the seasonal amplitude before and after it (a change of phenology, e.g. from pine forest to a deciduous
  canopy).
- **With a control area** (`control`: unburned land near it, of the same vegetation, e.g. a ring around the fire, as
  the second feature of the region): the same for the control and for the difference affected − control (a BACI
  design), which removes the variability of the climate of the region; in the difference, whose value is about 0, the
  equilibrium is a change of less than 1 MAD.
- **The gaps of both areas**: the control and the difference use only the steps with a value in both series, and the
  metrics fill the gaps of the difference after subtracting them. Until package 0.3.146 each series was filled on its
  own and then subtracted: where the affected area had a gap and the control did not (snow in winter, a `min_coverage`
  that one area reaches and the other does not), the line drawn across the gap against the real value of the control
  made peaks in the difference (+0.2 to +0.4 of NDVI in the winters of a test in Picos de Europa, with 19 % of gaps in
  the affected area and none in the control), which moved S95 and the MAD. `gaps` in the answer has the share of
  gaps of each series and of either (the steps the difference fills), with a warning when those of both areas differ
  by more than 10 points.
- **Did the control change too?** A control is only a control if the disturbance did not reach it. A fire has an edge, and
  a ring around it is land that did not burn; **a storm, a drought, a frost or a pest are regional**, and a ring a few
  hundred metres away has them too: the difference affected − control then takes away a part of the impact. After the
  storm Filomena (8 January 2021), the summer NDVI of the trees of the Casa de Campo (Madrid) fell 18 % and that of the
  trees of its control ring 9 %, so that the difference is half of the impact. The tools **warn** when the control changed
  in the direction of the affected area: the mean of its first year against those of its reference years, with a one-sided
  predictive t (p < 0.10), and a change of
  at least 10 % of that of the affected area, in the same means; the years without images do not count. `control_change` in the
  answer has `changed` (whether it warns), the p, the reference years and that share (in `recovery_map`, in the summary, with the median of the pixels of the ring).
  A fixed limit in MADs does not serve: with 3 reference years, 20 % of the controls without any change are more than 3
  MADs below their median (13 % with 5), against 10 % with this t for any number of years (simulated, independent normal
  values). **No warning does not prove a good control**: with 3 reference years, the t sees 53 % of the falls of 2 standard
  deviations between years and 91 % of those of 4 (64 % and 97 % with 5 years). And **a warning does not prove a bad
  one**: a dry year lowers both areas, and taking that away is what the control is for. For a regional disturbance, give a
  control of the same vegetation farther away, where it did not arrive, as another feature of the region, and better
  several ([Underwood 1994](https://doi.org/10.2307/1942110)); the farther it is, the more its climate can differ: look
  at `pre_fit`.
- **Is the impact told apart from a year without the event?** (`placebo`: `placebo=True` in Python, `--placebo` in the
  command line, `placebo: true` in the MCP server, `placebo = TRUE` in R): the same metrics with **null events**, the
  same day of each year before the event that has `reference_years` of series before it, each on the series up to the
  real event (and at most as many years after the null event as the series has after the real one), so that the real
  disturbance never enters them. It is a placebo in time, as the placebo studies of
  [Abadie et al. (2010)](https://doi.org/10.1198/jasa.2009.ap08746): their values are those of the metrics without any
  disturbance, as the series varies. `placebo` in the answer has, for each series, the null events and, for each
  metric (S95, minimum_effect, the impacts, DIT, RRT and RET), its value with each of them, the percentile of the observed value among
  them and, for the impacts, the empirical p-value (1 + the null events with an impact at least as large in absolute
  value) / (1 + the null events) ([North et al. 2002](https://doi.org/10.1086/341527)). A warning tells an impact of
  the difference (of the affected area without a control) within the null events (p > 0.05), or fewer than 19 null
  events, with which the p-value cannot reach 0.05: it needs some 22 years of series before the event. In the late
  frost of 2017 in the beech forests of Picos de Europa, the impact of the mean series (−3.8 MAD) was within that of
  200 simulated series without any event (−3.4 to +3.5), while a frost of −0.15 for 60 days gave −11 MAD: there the
  map of z sees the defoliation, but the recovery metrics of the mean series cannot be read. The null events close to
  the real one have fewer years after them (`years_after`): a time (DIT, RRT, RET) is compared only with the null
  events with at least as many years after them as its value, those that did not reach it in their years counted as
  later (`compared` says with how many). In an annual series the year whose window holds the real event is in no null
  event.
- **Several pairs at once** (`pairs`, instead of `affected` and `control`: a list of `[affected, control]`, names of
  features of the region; `monitoreo recovery --pairs '[["fence1", "around1"], ["fence2", "around2"]]'`,
  `mo_recovery_metrics(pairs = list(c("fence1", "around1"), ...))`): the same BACI of each pair in one call, e.g. the
  fenced plots and the land around each, treated and untreated stands, or lakes with and without introduced fish; the
  table has the three series of each pair, and the chart the difference of each pair.
- **The chart**: the series of the affected area, the same without its seasonality and its trend (STL), that of the
  control, the reference interval, the event and the times (tINF, that of DIT; tREF, that of RRT; tEQ, that of RET), with
  the legend under it. An annual series has no seasonality to take out: a single line, the value of each year. Its tINF
  and tREF are read on the running median of 3 years, as the legend says, so they may not match the lowest point of the
  line. Where there is no data, the line is thin, dashed and without points («no data: filled by interpolation» in the
  legend), and it never crosses the event, as nobody measured what happened there. The step that holds the event counts
  as after it, whatever its date: the summer of a fire of August is drawn on 1 July and is burnt already. If that date
  is before the event, no line joins it to the step before, as it would look like a decline before the fire.

Over the fire of Lanjarón (Sierra Nevada, 22 September 2005), the NDVI of Landsat of the burned area against its
control ring, with a reference of 10 years, gives a drop of 61 % (minimum effect 0.15) and a recovery time of 6.6 years, the same
metrics as the EVEREST case study.
The QGIS plugin and the Earth Engine app have it too.

**Which index to use.** The result depends on the variable, and each one measures a part of the recovery:

- A burned or felled **forest or shrubland**: the **NBR** of Landsat (or of Sentinel-2, from 2017), with an **annual** step in the dry months. Its
  shortwave infrared responds to the moisture and the structure of the canopy. The NDVI responds to the green cover, also to grass and
  resprouts, and often comes back earlier: in the forests of south-eastern Australia, 3 to 5 years against 8 to 10 with the NBR ([Hislop et al. 2018](https://doi.org/10.3390/rs10030460); see also
  [Pickell et al. 2015](https://doi.org/10.1080/2150704X.2015.1126375), in the boreal forests of North America). It is not a general rule: in
  [a forest fire in South Korea](https://doi.org/10.3390/rs10060918) the NDVI took longer than the NBR, above all where the severity was high. So look at both.
- A **grassland or a crop**, or a **frost** that burns the leaves: the NDVI, which measures just what was lost.
- Neither tells the height, the species or the age. A dense shrubland can give the NBR of the forest that was there. That needs LiDAR, the
  forest inventory or field work.

**The step and the reference weigh as much as the index.** In the fire of Garajonay (La Gomera, 4 August 2012; about 2300 ha of the EFFIS perimeter), the
difference from the control, with one value per year (June to September), 8 reference years, `min_coverage` 0.5 and the same pixels every year,
was not back in its interval in 2026 with the NBR (93.9 % recovered; between 55.5 and 93.9 % in the last three years) nor with the NDVI (89.2 %). With the
**monthly** NDVI and 3 reference years, the same difference looks recovered after 5.8 years: the months of a series with gaps vary more, their interval is
wider and the series enters it sooner. With the default `min_coverage`, only one of the eight reference years has data, and with one nothing can be known.

### The recovery on each pixel

`recovery_map` (Python and the MCP server; `monitoreo recovery-map` in the command line; `mo_recovery_map()` in R) maps
where the area recovered: the temporal metric of each year of the period (within a season, e.g. the summer, so that
every year compares the same time), and on each pixel the metrics of an annual series (without seasonality: no STL,
the trend is a running median of 3 years), the same that `recovery_metrics` gives with the step `annual` (on the pixels with at least 3 years with a value). A
season across the new year is refused. It writes a
GeoTIFF with a band each: `reference_median`, `reference_mad`, `S95` and `impact` (the value of the year after minus the
reference median: negative, a loss; both have the same value), `impact_pct` and `impact_mad`
(negative, a decrease), `direction`, `DIT_years`,
`RRT_years` (the recovery time; no value where it has not recovered), `RET_years`, `recovered_pct`, `n_years` and `n_reference` (the years of the reference with data: with fewer than 3, or
a MAD of 0, `impact_mad`, `RRT_years` and `recovered_pct` have no value; `without_reference` in the summary is the share of these pixels,
and `recovered_share` is that of the others); and
another with a band per year. Every year is downloaded, so it is for small areas (a fire, an avalanche path). Over the
burned area of Lanjarón (2005), the NDVI of Landsat of the summers (1 July to 30 September) of 1999 to 2025 at 60 m
gives 41 % of the pixels back in their reference (2002-2004), in a median of 5.8 years; with the summers to 15
September, the reference is 2003-2005 and 55 % of the pixels are back, in a median of 4.8 years: with 3 reference years
the share recovered depends much on which years they are. The metrics of all the pixels are computed at once with NumPy (those
with the same first and last year with a value together): 200 × 200 pixels and 21 years take about 0.1 s, the same values as one
pixel at a time, and 1000 × 1000 pixels and 35 years some 7 s and less than 1 GB of memory (100 000 pixels at a time). The QGIS
plugin and the Earth Engine app do not have it.

- **A short reference**: with few reference years the interval median ± MAD is narrow and unsure. For independent
  normal values, a pixel without any change is back in it only about 28 % of the years with 3 reference years (36 %
  with 5, 43 % with 10, 46 % with 20; simulated), so that its RRT is partly chance.
  Likewise, an impact above 1 MAD does not prove a change: with 3 years, 72 % of the cases without any change exceed it by
  chance (and 41 % are still beyond 3 MADs), and `impact_mad` can be huge only because 3 similar values give a MAD of
  almost 0. `recovery_map` and, since package 0.3.171, `recovery_metrics` warn below 5 years. Give more years
  (`reference_years`) if the images allow it, and look at `impact_pct`, the difference with the control and the null
  events (`placebo`).
- **The null distribution of the control ring** (`ring`: `ring=True` in Python and R, `--ring` in the command line,
  `ring: true` in the MCP server, or the options of [the control ring](#the-control-ring)): the same metrics on the
  pixels of the ring around the area, matched by strata of elevation and aspect, which had no disturbance. Their values are what the
  metrics give without it: `null` in the summary has its pixels, the share with an RRT and its percentiles 50 and 90,
  and the percentiles 2.5 and 97.5 of its impact (and in %). The band `beyond_null` is 1 on the pixels of the affected
  area whose impact is outside those percentiles (an impact that the undisturbed land does not have), 0 inside; the
  other bands are those of the affected area only. In Lanjarón (summers to 30 September, 3 reference years), 82 % of
  the pixels of the ring also have an RRT (a median of 3.8 years) and the impact of 95 % of them is between −18 % and
  +6 %, while 76 % of the burned pixels are beyond it: the impact of the fire is clear, its recovery time much less
  so. The ring is not always of the same ecosystem (see [the control ring](#the-control-ring)): it is a null
  distribution only where it is comparable.

### The greatest change of each pixel (LandTrendr)

`breaks_map` (Python and the MCP server; `monitoreo breaks-map` in the command line; `mo_breaks_map()` in R; **Change
map (LandTrendr)** in the QGIS plugin and in the Earth Engine app; the assistant, with its models of the cloud) maps when
and how much each pixel changed with LandTrendr ([Kennedy et al. 2010](https://doi.org/10.1016/j.rse.2010.07.008); in
Earth Engine, [Kennedy et al. 2018](https://doi.org/10.3390/rs10050691)): it takes the temporal metric of each year
(within a season, e.g. the summer; 6 years at least) and fits to the series of each pixel straight segments joined at
vertices (at most `max_segments`, 6), removing the spikes of one year and keeping the simplest model whose fit is close
to that of the best (the parameters of table 1 of Kennedy et al. 2018). Of the segments, that of the greatest change in
the direction of the disturbance (`direction`: `decrease`, a loss, as the NDVI after a fire, or `increase`), or
[another one](#which-change-of-a-pixel-with-several), gives the bands of the GeoTIFF:

- `year`: the first year of the change, the year after the vertex where it starts (the vertex is the last year
  before it), as LandTrendr's year of detection: a fire of September 2022 seen in the summers is a change of 2023;
- `magnitude`: the fitted value at its end minus at its start (negative for a decrease), in the unit of the variable;
- `duration_years`: the years of the segment (1: abrupt, a fire, a harvest; several: gradual, a dieback, a drought);
- `pre_value`: the fitted value before the change; `rate`: the magnitude per year;
- `rmse`: the root mean square error of the fit of the whole series; `n_segments`: the segments of the model;
- `year_latest`: the latest year in which the change can have started. It is `year`, except when the pixel has no value
  in the years just before the change is seen: a pixel with values in 2010 and 2013 but not between them, whose fall is
  seen in 2013, has `year` 2011 and `year_latest` 2013. The tools write it **2011-2013**: the images do not say in which
  of those years it started, so do not read such a pixel as a change of 2011.

#### Which change of a pixel with several

The greatest change of a pixel is often a slow decline of ten or twenty years, which hides a fire or a felling of the
same pixel. In Sierra de Baza (the woods of CORINE 2000, the LSWI of Landsat in July and August of 1985 to 2026, at
60 m), 12,300 of the 22,000 ha with a change have a gradual one as the greatest. These options choose another segment;
all of them apply before the choice, so that a pixel whose greatest change does not pass can still give another one:

- `sort`: `greatest` (default), `fastest` (the shortest and, of those, the greatest) or `newest` (the last one), as the
  change maps of [LT-GEE](https://emapr.github.io/LT-GEE/working-with-outputs.html);
- `max_duration`: only the changes that last this many years at most; `3` leaves the abrupt ones;
- `change_years`: only those that start between two years, e.g. `[2012, 2020]`;
- `min_magnitude`: only those at least that big. Give it with the other three: without it, the change of a pixel that
  they find is often its noise, and a warning says so.

Where the images have a gap, at the start or at the end of a change, the tools give the benefit of the doubt: a change
passes `max_duration`, and counts as abrupt in the summary, if it can have been that short, and `change_years` if one of the years in which it can have started is among them.

The summary gives the hectares by the year in which the change starts, the **abrupt** ones (3 years at most) apart from
the **gradual** ones, as the year of a slow decline (the vertex where a line of many years begins) says much less than
that of a fall. Three years is the limit of the examples of LT-GEE: a convention, not a property of the data. The hectares are those of the pixels of the map, without a correction for its errors: for an area with its
confidence interval, take a sample of points
([Accuracy of a map of classes](#accuracy-of-a-map-of-classes-and-adjusted-areas)).

**A model without a vertex is not a break.** LandTrendr keeps a model with vertices only if its F test has a p-value
below `pval_threshold` (0.05), and it refuses a recovery faster than 1 / `recovery_threshold` years (0.25: 4 years at
least). With few years, or a fast recovery (a Mediterranean shrubland that regrows in 2 or 3 years after a fire),
every model with a vertex may be refused, and the pixel keeps a straight line from its first year to its last (one
segment, `n_segments` 1): in a fire of 2022 in the south of Spain with 9 summers, 45 % of the burned pixels had no
vertex, and their "greatest change" was a slow line over the whole period instead of the fall of 2023 (its RMSE 0.089
of NDVI against 0.012 in the rest). Since package 0.3.147 those pixels have no change (only `rmse` and `n_segments`
1), the summary counts them (`no_vertex`, `no_vertex_share`), and a warning says so when they are more than 20 % of
the pixels with a model, or when the period has fewer than 15 years (LandTrendr was built and tested on series of 20
years or more). `recovery_threshold` (1: a recovery of a year allowed) and `pval_threshold` (e.g. 0.1) relax both
filters (`--recovery-threshold` and `--pval-threshold` in the command line); look at the band `n_segments` after a
change of them.

**The date of a change that starts in the first year is not reliable.** LandTrendr fits its lines from the first value
of the series to the last ([Kennedy et al. 2018](https://doi.org/10.3390/rs10050691)), so the first year with data of a
pixel is always a vertex, whatever happened in it. A change that leaves from there is dated in the next year (`year`:
1986 in a series from 1985), but it may be older than the images, or come from a low first year (an increase) or a high
one (a decrease), e.g. one with a single image: there are no earlier years to tell. For the same reason, it may have
lasted longer than its `duration_years`, the abrupt ones too. The tools say so:

- the summary counts them (`from_first`, `from_first_share`) and the table has their hectares, **Start not seen (ha)**;
- the legend and the texts write **≤ 1986** (that year or before) when the changes of that year are of this kind (95 %
  at least);
- a warning when they are more than 20 % of the area with a change, with the years to give in `change_years` to keep the
  changes whose start was seen (`[1987, 2026]`), unless those years would also leave out more than 20 % of these. If
  there are earlier images, it is better to start the series earlier.

It is counted on each pixel: if the images of 1984 cover only a part of the region, the other pixels begin in 1985, and
their changes without a start are dated in 1986.

We checked it with the Landsat NDVI of the summers (1 July to 15 September, median, at 60 m) in seven areas of 12 × 11
km of Spain, Portugal and France, some 700 pixels in each and `min_magnitude` 0.1: the same series started in 1990,
1995, 2000 and 2005, compared with the one that starts in 1985. With the long series, their start moves by one year at
most in:

| Change of the short series | Increases | Decreases |
|---|---|---|
| Starts in its first year | 20 % (1,303 changes) | 19 % (648) |
| Starts later | 44 % (2,446) | 71 % (4,111) |

Of those that start in the first year, 59 % of the increases and 43 % of the decreases were older, and in the rest the
long series has no change in that direction in those years. The percentages differ a lot between areas (2 to 64 % in the
decreases of the first year), and the long series is a better reference, not the truth: it also starts in some year. Two
consequences: the date of an **increase** is unsure even when it does not start in the first year (fewer than half keep
it), so do not give it as that of an event; and the 20 % of the warning is a convention, as that of the pixels without a
vertex, not a statistical threshold. In those seven areas, from 1985, 6 of the 7 maps of increases and 2 of the 7 of
decreases are above it: in a map of increases, expect the warning. The same pixels count in the four start years, so the
numbers of changes are not independent samples.

**A fast recovery can also give a false gradual change**, with no warning. In a series of 1985 to 2026 made up for this
test, at 0.8 except for 0.3 in 2006 and 2007, the default `recovery_threshold` (0.25) gives a decline of 0.13 in 22 years
from 1986, and with `max_duration` 3 the pixel has no change; with 1, the fall of 2006, of 0.5 in one year. For the fires
of shrublands, compute the map with `recovery_threshold` 1 too and compare them.

**A change is not a disturbance**: every pixel has a greatest change, also the noise of an undisturbed one.
`min_magnitude` (positive, in the unit of the variable, e.g. 0.1 of NDVI) keeps only the changes at least that big;
choose it from its distribution over an undisturbed area (as the control ring). **The year is that of the segment, not
that of the event**: around Lanjarón, with the Landsat NDVI of the summers (1 July to 15 September, before the fire of
22 September 2005) of 1999 to 2015 at 60 m and `min_magnitude` 0.1, 97 % of the pixels with a change start it in 2005
(59 %) or 2006 (37 %): where the drought of 2005 had already lowered the NDVI, the segment starts at the vertex of 2004.
For the same reason, only 56 % of the changes last one year. It takes a few seconds over 30 km², and less than a minute
over the 500 km² of Sierra de Baza at 60 m. CCDC ([Zhu and Woodcock 2014](https://doi.org/10.1016/j.rse.2014.01.011)),
which fits harmonic models to every image instead of one value a year, is not here.

### The control ring

Without a control area drawn by hand, `ring` (`ring=True` in Python and R, `--ring` in the command line, `ring: true`
in the MCP server, the check box **Control ring around the region** in the Earth Engine app) builds one around the
affected area, the region (e.g. the perimeter of a fire from `burn_severity`), as the EVEREST case studies did:

- **The ring**: the land from `gap` (150 m) to `gap` + `width` (1,500 m) of the affected area, without the land within
  `gap` of `exclude` (a region: other fires or disturbances; or `"effis"`, see below) and only inside `within` (a region, e.g. the protected
  area).
- **The matching, by strata** (`strata`, by default): the pixels of both areas are grouped in strata of elevation
  (bands of 100 m) and aspect (8 sectors of 45°: north, north-east, east and so on, and the flat pixels apart) of the Copernicus DEM, and the
  pixels of the ring of each stratum are kept at random (a fixed seed on a grid of 30 m, so that every image and tool
  keeps the same ones) in the share of
  that stratum in the affected area: the ring has then the same distribution of elevation and aspect as the affected
  area. It is a coarsened exact matching ([Iacus, King & Porro 2012](https://doi.org/10.1093/pan/mpr013)) that keeps
  pixels instead of weighting them, so that it is a condition of where like the others (`{"strata": {...},
  "affected": <the affected area>}`, in the where of the answer). The strata of the affected area without pixels in
  the ring, and those with the fewest pixels of the ring for their pixels, up to 5 % of the affected area, are left out
  of both, so that the affected series loses them too (`strata.dropped_share` says how much; a warning above 5 %, or
  when fewer than 100 pixels of the ring are kept). The strata are those of pixels of 30 m: a series computed with
  coarser pixels (MODIS, 250 m and more) mixes several elevations and aspects in each, and its balance may be worse
  than the SMD of 30 m says (a warning above 60 m). `strata` takes `{"elevation_step": 50, "aspect_classes": 8}` (or 0: no aspect), or `false`: then the pixels of
  both areas are only those between the percentiles 5 and 95 of the elevation of the affected area (the matching until
  package 0.3.146; `match` also takes the slope). In a fire of 2022 in the south of Spain, that matching left an SMD
  of the elevation of 0.86 (see the balance, below).
- **The pixels of the analysis** (`pixels` and `scale` in `ring` of the answer): the strata keep only a part of the ring
  and, with coarse data, very few are left. In Sierra Bermeja (2021, `{"effis_id": 55350}`), the default ring without the
  other fires has 13 pixels of 500 m of the ET of MODIS, and one of 1,500 m from 1,000 m, none. With fewer than 30, a
  warning proposes a wider ring, counted first in Earth Engine (the number of pixels does not always grow with the width,
  so it is not extrapolated); without any, the computation stops with an error. Thirty is a rule of thumb, not a
  guarantee: neighbouring pixels are alike, so that they are fewer independent observations than they look, and a wider
  ring takes land that differs more (look at the balance). A scale of 30 m does not help MODIS: it repeats the same pixel
  of 500 m, and those of 500 are counted. The search takes 90 s at most; if it does not end, the warning says so. In
  `recovery_map`, with fewer than 30 pixels of the control with an impact, `beyond_null` is empty: with a single one,
  everything looked unusual.
- **The gap and the pixel**: with a `gap` smaller than the pixel, those of the edge mix burnt and unburnt land, and the
  control carries part of the fire: a warning asks for a `gap` of a pixel at least.
- **The other fires**: when the region is a burnt area of EFFIS (`effis_id`), the others of the period that touch the
  ring are looked for in EFFIS, and a warning gives their IDs ready for `exclude`. In Sierra Bermeja, the fire of 2022
  (203085, 5,042 ha) touches that of 2021: leaving it inside a ring of 6,000 m lowers the annual ET of the control in 2022,
  against the median of 2018-2020, from −11 % to −15 % (MODIS, 188 and 204 pixels). With `exclude: "effis"` all of them are left out and the answer says which; the assistant does it by itself.
  EFFIS lacks some small fires, and it starts in 2000: when the period starts earlier, a warning says that
  the earlier ones were not looked for. Those before the period are not looked for either, though their land may still be
  recovering: start the period earlier or give their IDs. If EFFIS does not answer, a warning says that nothing was left
  out and the computation goes on. The Earth Engine app cannot ask EFFIS.
- **What it gives**: the series of the affected area, of the ring and of their difference (`affected - control`) in
  `time_series`, and the metrics of the three in `recovery_metrics`; `control_ring` (`monitoreo ring`,
  `mo_control_ring()`) writes both areas to a GeoPackage, with their hectares and the where that matches them.

Around the 3,383 ha burned in Lanjarón in 2005, the ring has 5,142 ha, and the matching by percentiles took the pixels
between 1,300 and 2,292 m. The ring is not always of the same ecosystem: check it on the map, and add conditions of where (a land
cover) or draw another control when it differs. The unburned islands inside the perimeter farther than `gap` from the
burned land are part of the ring, as in the EVEREST cases.

**Is it a good control?** The strata make the distribution of the elevation and the aspect equal, within their bands
and sectors, but not that of the slope nor of the vegetation (the percentiles, without strata, only trimmed the tails
of the elevation). Coarse strata leave differences inside them: with 4 sectors of 90°, the west sector of the ring of
Lanjarón faced more to the north-west than the burned land, and the northness differed by 0.24 standard deviations;
with 8 sectors, by 0.03 (and the elevation by 0.01). So every analysis with the ring checks two things:

- **The balance of the pixels** (`balance` in the answer of `control_ring` and in `ring` of `time_series` and
  `recovery_metrics`; a line under the ring in the Earth Engine app): the mean of the elevation, the slope and the
  northness (the cosine of the aspect: 1 to the north, −1 to the south) on the pixels kept of each area, after every
  condition of where, and their standardized mean difference (SMD): (mean of the affected area − mean of the ring) /
  √((variance of one + variance of the other) / 2). It has no unit, so that it compares covariates of different
  units, and it does not depend on the number of pixels (a test does: with thousands of pixels, any tiny difference is
  "significant"). It is the balance diagnostic of matched observational studies
  ([Austin 2009](https://doi.org/10.1002/sim.3697); [Stuart 2010](https://doi.org/10.1214/09-STS313)). An |SMD| above
  0.25 warns of an imbalance that the difference affected − control may carry: try another width of the ring, add conditions (a land
  cover, the slope) or use another control.
- **The fit before the event** (`pre_fit` in the answer of `recovery_metrics` with a control, with the ring or in each
  pair of `pairs`; a line under the table in the app): a BACI design (Before-After Control-Impact,
  [Stewart-Oaten et al. 1986](https://doi.org/10.2307/1939815)) assumes that, before the event, the difference
  affected − control is stable. It is checked on the steps of the years before that of the event with: `r`, Pearson's
  correlation of the anomalies of both series (each value minus the mean of its month or its 16 days in those years;
  the values in an annual series), because the seasonality alone correlates any two series; `difference_sd`, the
  standard deviation of the difference (the noise against which its change after the event is seen); and `trend`, the
  Mann-Kendall test (with its continuity correction) and the Sen slope of the yearly means of the difference. It warns
  when the difference had a significant trend (0.05) or when the anomalies do not go together (r ≤ 0). With 4 years
  before the event, the Mann-Kendall test cannot be significant: no warning does not mean no divergence, only that so
  few years cannot show it.

In Lanjarón, the ring is balanced (|SMD| of 0.04 in the elevation, 0.05 in the slope and 0.12 in the northness) and the
NDVI of MODIS of 2001 to 2004 of the burned area and of the ring go together (r of their anomalies 0.88, no trend of
the difference). It is not a pixel-to-pixel matching (Mahalanobis, propensity score) nor a synthetic control: the
diagnostic says whether the ring serves; if it does not, the remedy is to change the control.

## Limitations and errors

Every tool of MonitorEO shows this disclaimer:

> The input data (satellite images, models and maps) and the algorithms of MonitorEO are subject to errors and under
> continuous revision, so the results may change from one version to another. The statistical tests can give false
> positives (a change that is not real) and false negatives (a real change that goes undetected). Check the results
> with field data or other independent sources before making decisions with them.

### Errors of the input data

- **Clouds, shadows, snow and aerosols.** They are discarded with the masks of each product, which make mistakes: they
  let clouds through and remove good pixels ([Foga et al., 2017](https://doi.org/10.1016/j.rse.2017.03.026), compare
  them in Landsat). See [Pixel filters](#pixel-filters).
- **Sensors and satellites.** Their calibration, orbit and bands change, and they can leave gaps or jumps in a series
  that do not come from the ecosystem.
- **Indices and models.** An index does not directly measure what one wants to know (the NDVI is not biomass), and
  climate, primary production or evapotranspiration are models, with errors of their own and a pixel sometimes much
  larger than the study area.
- **Maps of classes.** Those of land cover, and those of the severity of a fire, have misclassified pixels: counting
  pixels can give biased areas ([Olofsson et al., 2014](https://doi.org/10.1016/j.rse.2014.02.015)). See [Accuracy of a
  map of classes and adjusted areas](#accuracy-of-a-map-of-classes-and-adjusted-areas).

### Errors of the algorithms

The code and the methods of MonitorEO are under continuous revision, and the providers reprocess their data. So the
same analysis can give another result with another version. The
[changelog](https://github.com/monitoreo-obsnev/monitoreo#changelog) says what was fixed in each one, and the README
of the files keeps the version they were computed with: cite it. If something looks wrong, tell us with the button
**Suggest a change or report an error** of the tools or in the
[issues](https://github.com/monitoreo-obsnev/monitoreo/issues).

### False positives and false negatives

| | There is a real change | There is no real change |
|---|---|---|
| **The test is significant** | right | **false positive** (type I error) |
| **The test is not significant** | **false negative** (type II error) | right |

- **False positive.** With α = 0.05 and no change at all, about 5 of every 100 tests come out significant by chance.
  There are more if many tests are done (one per pixel, zone, month or variable) and only the significant ones are
  highlighted ([Wilks, 2016](https://doi.org/10.1175/BAMS-D-15-00267.1)), or if each year depends on the one before.
  In maps, the [false discovery rate](#false-discovery-rate-of-the-trend-maps) limits them, it does not remove them.
  In the series, the p-value of MK-AR1 allows for [years that depend on each
  other](#autocorrelated-yearly-values-mk-ar1-hamed-rao-and-tfpw), but it has limits too, and with few years Hamed-Rao
  and TFPW can give more false positives than Mann-Kendall.
- **False negative.** With few years, much variation between years or a small change, the test does not see real
  changes. **Not significant does not mean that there is no change**, but that these data do not show it.
- **The p-value is not the probability that the change is real**, nor does it measure whether it is large or matters
  in the ecosystem ([Wasserstein and Lazar, 2016](https://doi.org/10.1080/00031305.2016.1154108)). Look also at its
  size (Sen's slope, the difference) and its units.

### What to do before using a result

- Read the warnings of the result, and how many images, years and valid pixels it has.
- Decide the variable, the period, the region and the threshold before seeing the result, and say how many analyses
  you tried.
- See whether it repeats with another sensor, another index or a similar period. If they share data, they are not
  independent evidence.
- Check it with field data, orthophotos or other independent sources, above all if a management decision depends on
  it.

## Files that are generated

- **CSV**: one row per region and step (time series), per region and part of the year (trends and comparisons), with the
  columns of the data and, at the end, what they were made with (variable, sensor, step, metric, statistic, unit and
  pixel in meters). **Empty cells are missing data** (no valid pixels or no images); a 0 is a real 0.
- **PNG**: the charts of time series, trends and comparisons, and the previews of the maps.
- **GeoTIFF**: float32, NoData −9999, with band names (`value`, or `slope`, `tau`, `z`, `p_value`, `intercept`, `n`, or
  `difference`, `reference`, `other`, or `red`, `green`, `blue` of the [true colour](#true-colour-rgb-of-the-images))
  and their units; that of a categorical layer (`ECOREGION`, `BIOME`) has the codes of the classes, without a unit, and
  the name of each code in its README and in the metadata item `classes`. Their metadata (seen with `gdalinfo` or in the properties of
  the layer in QGIS) say what made them: `call` (the tool and its arguments), `monitoreo_version`, `computed` (date and
  time, ISO 8601), `monitoreo` (variable, collection, formula, period, metric, unit and pixel filters) and
  `references`.
- **README**: next to the files of each result, `<name>.README.txt`, so that they can be understood without
  MonitorEO: what was computed and how, each column of the CSV or band of the GeoTIFF with its unit, the missing values,
  the call that reproduces it in Python and the references to cite. A recipe (`download_variables`) writes
  `README.txt` in each folder, with every file. If two results have the same name but for the extension (`map.tif` and
  `map.pdf`), the second one keeps its own (`map.pdf.README.txt` and `map.pdf.parameters.json`), and neither overwrites
  the other. The answer of each tool gives its path (`readme`); the assistant links
  it and the QGIS plugin saves it next to the CSV.
- **Parameters**: next to the files of each result, `<name>.parameters.json`, the parameters of the analysis, to
  repeat it in any tool ([below](#parameters-of-an-analysis)). The answer of each tool gives its path (`parameters`).
- **Units**: in the texts and charts, as they are read (°C, kg/m²/8 days); in the files, in
  [UDUNITS](https://docs.unidata.ucar.edu/udunits/current/), the units of the CF conventions that R, Python (xarray,
  cf-units) and GDAL read: `1` (dimensionless, such as the indices), `degC`, `kg m-2 (8 day)-1`, `J m-2 day-1`,
  `mg m-3`, and the trends per year (`year-1`, `degC year-1`). They are in the columns `unit` and `slope_unit` of the
  CSVs, in the units of the bands and in `udunits` of the metadata. The class codes of a categorical layer have no
  unit, not even `1`: as the flag values of the CF conventions, what each code is is said by its classes.

## Parameters of an analysis

The parameters of an analysis are saved as JSON, the same in every tool (Python and R packages, command line, MCP
server, assistant, QGIS plugin and Earth Engine app), to repeat it, to repeat it changing one parameter (another
region, variable or period), to share it (in an email, an issue or the methods of a paper) or to take it from one tool
to another:

```json
{"monitoreo": "0.3.52", "analysis": "time_series",
 "parameters": {"region": {"wdpa_id": 389011}, "variable": "NDVI", "sensor": "Sentinel-2",
                "start": "2021-01-01", "end": "2023-12-31", "step": "monthly", "metric": "mean", "stat": "mean"}}
```

`analysis` is the function of the Python package that computes it (`time_series`, `download_image`, `trend_table`,
`compare_series`, `burn_severity`...) and `parameters` its arguments, with their names (those of R, the command line
and the MCP server too), without its files: each tool writes its own. Every result that writes files writes them next
to the files, `<name>.parameters.json`, and every tool saves them and applies them. The recovery after a disturbance
(`recovery_metrics`, `recovery_map`), its control ring (`control_ring`), the anomalies (`anomalies`) and the image
count (`image_count`) write them too, and `monitoreo run`, the Python and R packages and the MCP server repeat them;
the QGIS plugin and the Earth Engine app, which do not compute those analyses, say so.

When they are applied, what cannot be applied is left out and listed, with the reason: a parameter that the analysis
does not have in this version, a variable or a sensor that is not in the catalog, an output (`csv`, `path`), or, in
QGIS and in the Earth Engine app, what they cannot set (a value that a list does not have, a kind of region that the
app does not have). `monitoreo` is the version that saved them: applied in another one, the note says so.

## References of the results

Every result says what to cite with it, with its DOI:

- the article of the **formula or algorithm** of the variable (e.g. Tucker, 1979, for the NDVI; Huete et al., 2002, for
  the EVI and the MODIS NDVI; Beven & Kirkby, 1979, Marthews et al., 2015, and Zevenbergen & Thorne, 1987, for the TWI;
  Dinerstein et al., 2017, for the ecoregions and biomes), except in its [true colour](#true-colour-rgb-of-the-images), which does not show its
  values (unless its metric is max or min, with which the variable chooses the image of each pixel);
- its **Earth Engine datasets**, cited as their pages of the
  [Earth Engine catalog](https://developers.google.com/earth-engine/datasets) suggest (e.g. the DOI of the MODIS product
  MOD13Q1.061, or those of the Landsat collections of the period); those given by their ID, as their record in the
  Earth Engine data catalog or in the GEE Community Catalog says, with the credit lines of the Copernicus Sentinel data,
  the Copernicus DEM and Landsat ([Earth Engine data by its ID](#earth-engine-data-by-its-id));
- the **pixel filters** (Cloud Score+ and the SCL of Sen2Cor for Sentinel-2, CFMask for Landsat);
- the **method**: Mann (1945), Kendall (1938) and Sen (1968) for the trends, and Hamed and Rao (1998), Marriott and
  Pope (1954) and van Giersbergen (2005), or Yue et al. (2002), for their corrections for autocorrelation; García and Caselles (1991) and Key and
  Benson (2006) for the dNBR; Parks et al. (2014) and Silva-Cardoza et al. (2022) for the RBR; Miller and Thode
  (2007) and Howe et al. (2022) for the RdNBR, Veraverbeke et al. (2010) for the NBR of MODIS, and Pearson (1896)
  for the coefficient of variation;
- the **region**: the WDPA (with the month of the version used), the RESOLVE ecoregions (Dinerstein et al., 2017), also
  for a biome, FAO GAUL or Global Islands, and also that of its `within` (a biome in a country cites RESOLVE and FAO
  GAUL);
- **Google Earth Engine** (Gorelick et al., 2017), where everything is computed, and **MonitorEO**.

With them come the **credits** that the terms of use of the data ask for, such as *Contains modified Copernicus
Sentinel data 2018-2021*, *Landsat Collection 2 Level-2 data courtesy of the U.S. Geological Survey*, *MERIT Hydro
v1.0.1 © its developers (Yamazaki et al. 2019), licence CC BY-NC 4.0 or ODbL 1.0* or *Ecoregions2017 © Resolve, CC BY
4.0, rasterized by MonitorEO*. Where to find them:

- **Python**: `references` and `credits` in the answer of each function of `monitoreo.services`;
  `describe_variable()` gives those of a variable, and `monitoreo.references.cite(tool, args)` those of any call.
- **R**: `mo_references(x)` prints those of a result (they are in the attributes `references` and `credits` of the
  data.frames and in the elements of the lists); `citation("monitoreo")` gives MonitorEO and Earth Engine.
- **MCP server and assistant**: in each answer; the assistant shows them in **How to cite it** of each result, and its
  printable report ends with all of them, numbered, each result with the numbers of its own.
- **QGIS plugin**: in the help ⓘ of the variable and of the trends, at the end of the window of each result and in the
  properties of each layer (Information, abstract).
- **Results viewer**: at the end of each report, each result with the numbers of its own.

The catalog (`catalog.json`) keeps the bibliography (`references`), how to cite each Earth Engine dataset (`datasets`)
the references of each variable and method, and the tables of classes of the categorical layers (`classes`: the code,
name and colour of each ecoregion and each biome).

### What each variable is: links to this manual

Next to the results of a variable there is a link to its section in [What each variable measures](#what-each-variable-measures):
what it measures, how it is computed and its references. There is one for each variable of the result: the variable,
that of the right axis of a profile (`other_variable`), that of the zones and those of the conditions of `where`
(the land cover masks are not variables). Variables explained together share one link, such as ELEVATION and SLOPE,
the climate or BIO01 to BIO19. The burn severity links to [Burn severity (dNBR)](#burn-severity-dnbr) and to the
sections of its index. The data of Earth Engine by their ID link to [Earth Engine data by its ID](#earth-engine-data-by-its-id).
Where to find them:

- **Python**: `manual` in the answer of each function of `monitoreo.services` (also in the geemap maps of
  `monitoreo.notebook`): `[{'variable', 'title', 'url', 'url_es'}]`, with the link of the English page (`url`) and of
  the Spanish one (`url_es`). `monitoreo.wiki.variable_section('NDVI')` gives that of a variable.
- **R**: `mo_manual(x)` prints those of a result and returns them (`mo_manual(x, "es")`, the Spanish pages).
- **Command line**: a line `What NDVI is: <link>` after the line of the result.
- **MCP server**: `manual` in each answer, so that the model gives the link next to the results.
- **Assistant**: «What it is (manual)» in the card of each result, in the language of your question, and under each
  result of its report.
- **QGIS plugin**: at the end of the window of each result and in the properties of each layer (Information,
  abstract), under «What it is (manual of MonitorEO)».
- **Earth Engine app**: «What it is (manual)» under the results, in the language of the app.
- **Results viewer**: under each result of a report.
- **README of the files**: a line `What NDVI is: ...` with both links.

## Quota and times

Without a project of your own, everything is computed with the shared account of MonitorEO (in Python, with
`mo.init(shared=True)`; [terms of use](#terms-of-use-of-the-shared-account)), whose quota all its users share; with your project, with your Earth Engine account and the quota of that project (non-commercial use is free,
with a monthly computing quota per Google Cloud project). Exports to Google Drive need your account
([Earth Engine account](Earth-Engine-account)). Earth Engine caches what has already been
computed: repeating a computation is much faster.

### EECUs and research EECUs

Earth Engine measures computation in **EECUs** (Earth Engine Compute Units): one EECU-hour is one hour of one of its
processors. Each non-commercial project has a monthly quota of EECUs, renewed on the 1st of each month, at midnight
Pacific time. MonitorEO does not show the EECUs spent: its count was not that of Earth Engine and confused users; the
usage of your project can be seen in the Google Cloud console.

**With the shared account**, each user has their **research EECUs**: **100 EECU-h per month**, for research only, so
that nobody spends everybody's. The project of MonitorEO has 100,000 EECU-h a month (Partner tier, since December
2026) and keeps 10 % (10,000) for the Earth Engine app: if the project reaches that reserve, the shared account stops computing for everyone until the
next month. When you have spent your research EECUs, the shared account does not compute for you until the next month
(it gives you no access, and the error says so; the computation that was running may continue for up to an hour):
switch to your own Earth Engine account and project
([Earth Engine account](Earth-Engine-account)). The user is each installation of
MonitorEO on a computer: the first time it uses the shared account it creates a random identifier
(`~/.config/monitoreo/user_id`, with no data of yours), which labels its computations in Earth Engine. QGIS, the
assistant, R, Python, the command line and the MCP server of the same computer share it.

**With your project** you compute with its monthly quota, that of the
[tier](https://developers.google.com/earth-engine/guides/noncommercial_tiers) of the project: **Community**, 150 EECU-h
per month (that of all non-commercial projects); **Contributor**, 1,000 (with a billing account, at no cost);
**Partner**, up to 100,000 (on request: Google decides how much each project gets). The tier of a project can be seen in the Google Cloud console, in Earth Engine >
Configuration. When the quota runs out, Earth Engine does not stop, but it computes much more slowly until the next
month (restricted mode).

**Restricted mode.** When a project has spent its non-commercial quota, Earth Engine puts it in
[restricted mode](https://developers.google.com/earth-engine/guides/noncommercial_tiers#restricted_mode): it computes
fewer requests at the same time, answers many of them with *too many requests* (HTTP 429, which the tools try again),
and the computations are slow or fail. The tools then warn of it: the assistant in the conversation (and its model
tells you why it is slow), QGIS in the message bar, R with a `warning()`, the command line at the end of each command
that computes, and the MCP server with `quota_warning` in its answers (Python: `mo.quota_warning()`); also with the
error of a computation that fails then (the answers of Earth Engine to the computations say it). If it is the project
of the shared account of MonitorEO, the warning says how to compute with your own Google Cloud project, which does not
wait for the others; the shared account still computes, slowly.

Times measured in the Sierra Nevada National Park (860 km²), the first time each thing is computed:

| Computation | Time |
|---|---|
| Monthly time series of Sentinel-2 NDVI of 2 years (24 values, 50 m pixels) | ~50 s |
| Monthly trends of MODIS NDVI of 20 years (240 values) | ~40 s |
| Monthly comparison of MODIS NDVI of 2005-2009 with 2020-2024 | ~20 s |
| Preview of the map of the median Sentinel-2 NDVI of a summer | ~1 min |
| GeoTIFF of the annual trend of MODIS NDVI of 20 years (250 m) | ~10 s |

Very long time series over large areas (years of daily data, or many regions) work better with a monthly or annual
step, or exported to Google Drive.

### Terms of use of the shared account

The shared Earth Engine account and the language model of the assistant are **only for the tools of MonitorEO and
their users**: QGIS, the assistant, R, Python, the command line, the MCP server, the field app and
[ecoser](https://github.com/monitoreo-obsnev/ecoser), the app of ecosystem services of the team, which downloads its
data with the Python package. They are not for
other applications, even if they are built with the code of MonitorEO, which is open. An application based on
MonitorEO computes with its own Earth Engine project and its own model, or with a broker of its own (the folder
`broker/` of the repository and the variable `MONITOREO_BROKER`). So:

- the Python package uses the shared account only when asked, with `mo.init(shared=True)`; without a project nor
  `shared=True`, it asks for a project ([Python package](Python-package#1-connect-to-earth-engine));
- each tool of MonitorEO tells the broker of the shared account its name;
- the language model of MonitorEO only answers the assistants of MonitorEO (that of the package and that of the field
  app), with their tools.

The team may block an installation or an address that uses the shared account outside these terms.
