*[Versión en español](App-de-campo)*

# Field app: MonitorEO Campo for Android and iPhone

MonitorEO Campo is the app of MonitorEO for field work. You keep points (by GPS, by touching the map, by coordinates or
imported) and compute the variables of MonitorEO at each of them: the value of the period, the time series, the trend
and the layer around the point. It computes in Google Earth Engine **with the same code as the
[Earth Engine app](Earth-Engine-app)** (`gee/core.js` and `gee/catalog.js`, unchanged), so it gives the same results as
the other tools. The results are kept on the phone and can be seen without coverage.

It is in English and Spanish: the button **EN/ES** of the header changes the language (by default, that of the phone),
and the points, the results and the settings are kept. The assistant answers in the language chosen.

It has a dark mode (since 0.5.1): **Settings → Appearance → Theme** is **Automatic (that of the phone)**, by default,
which follows the phone and changes when it does, or **Light** or **Dark**, whatever the phone says. The page, the
controls of the map, the charts and the bars of the system take its colours; the base map does not change.

## Install

**[Download the latest release](https://github.com/monitoreo-obsnev/monitoreo/releases/latest)** (the page of the latest release of MonitorEO on GitHub).

On that page, at the bottom, under **Assets**, tap `MonitorEO-Campo-<version>.apk` (Android) or
`MonitorEO-Campo-<version>.ipa` (iPhone), for example `MonitorEO-Campo-0.5.5.apk`. The link always leads to the latest
release; the earlier ones are in [all the releases](https://github.com/monitoreo-obsnev/monitoreo/releases). The other
files of that page (`monitoreo_qgis-…zip`, `asistente-monitoreo-…zip`) belong to other tools.

### Android (8.0 or later)

1. On the phone, open [the latest release](https://github.com/monitoreo-obsnev/monitoreo/releases/latest) and download the `.apk` from **Assets**, or download it on the
   computer and copy it to the phone by cable, Drive or Telegram. Open it.
2. Android will ask you to allow **installing unknown apps** for the app you open it from (the browser, Files…).
3. To update, install the new APK over it: the points and the results are kept.

With the cable and USB debugging on, it can also be installed from the computer:
`adb install -r MonitorEO-Campo-<version>.apk`.

### iPhone

**For now, the iPhone version is installed only from a computer, with [Sideloadly](https://sideloadly.io) or
[AltStore](https://altstore.io), and it is for testing.** It is not in the App Store nor in TestFlight. The `.ipa` has
no signature: those tools sign it with your Apple ID when they install it. Opening the `.ipa` on the iPhone itself does
not install it.

With Sideloadly, from Windows or a Mac:

1. On Windows, install iTunes (from apple.com, not from the Microsoft Store). Then install [Sideloadly](https://sideloadly.io).
2. Connect the iPhone by cable, drag the `.ipa` onto Sideloadly, type your Apple ID and press **Start**.
3. On the iPhone, go to **Settings › General › VPN & Device Management** and trust your Apple ID.
4. In **Settings › Privacy & Security**, turn on **Developer Mode** and restart the phone.

With AltStore the steps are similar. Install AltServer on the computer and AltStore on the iPhone, then open the `.ipa`
from AltStore. AltStore renews the signature by itself, over Wi-Fi, while the computer is on with AltServer.

What to know:

- **It expires after 7 days.** With a free Apple ID the signature lasts 7 days, and then the app does not open.
  Install it again the same way (or let AltStore renew it): the points and the results are kept.
- **At most 3 apps.** A free Apple ID has at most 3 apps installed this way at the same time.
- **A secondary Apple ID.** Sideloadly and AltStore are not made by Apple, and you give them your Apple ID: better use
  a secondary one, not your main one.
- **With a Mac and Xcode** it can also be installed from the code (`campo/ios`, see
  [Development](Development#field-app)), with the same expiry of 7 days.

For it to last a year, or to install it without a computer (TestFlight or the App Store), an Apple developer account
(Apple Developer Program) is needed, which MonitorEO does not have yet.

### Update

Once a day, with a connection, the app checks on GitHub whether there is a new version and says so. **Settings →
Versions** shows the version installed and, if there is a newer one, the button **Download the new version**. **Check
for a new version** checks at once. The notice says how to install it:

- if the APK is signed with the key of the app, Android installs it over this one and the points and the results are
  kept;
- if it is signed with a test key, first export the points (**Points → Export**), uninstall the app and import the
  points afterwards; the saved results are lost;
- on the iPhone, install it with Sideloadly or AltStore as the first time, and the data are kept.

## Earth Engine account

In **Settings → Earth Engine account**:

- **The shared account of MonitorEO** (by default): free and with nothing to set up, with 100 EECU-hours a month per
  installation, like the other tools without a project (see [Earth Engine account](Earth-Engine-account)).
- **My service account**: copy to the phone the JSON of a service account registered for Earth Engine, press **Choose the
  service account JSON** and then delete the copy in Downloads. The key stays only in the private storage of the app (on
  the iPhone, in the keychain) and is not backed up. The project is the `project_id` of the JSON, unless you type
  another.

**Test connection** checks the account.

## Use in the field

- **Before leaving**, with wifi: add the points and press **Points → Precompute the sheet of all points**. Also make the series or trends you want to see. Each result is kept with its date.
- **In the field**: ◎ on the map (or **+ My location**) and then save it or **Analyse**. With
  coverage it is computed at once.
- **Analysis** of a point:
  - **Quick sheet**: NDVI, EVI, NDWI and NDSI of Sentinel-2 of the last 60 days, LST of Landsat of 90 days,
    precipitation of ERA5-Land of the last year, elevation and slope. It removes the water of the list **Water
    removed** (that flagged in each image, the permanent water of the JRC or none), as the other analyses; with other
    than that of each image, it is a card of its own, which says it.
  - **Value of the period**, **time series** (monthly, 16 days or yearly) and **yearly trend** (Mann-Kendall, MK-AR1,
    Hamed-Rao or TFPW, with the p-value corrected if each year depends on the one before and the trend [with the other metric](Concepts#does-the-trend-depend-on-the-metric-of-each-year), the mean or the median of each year, with the slope of Sen and the optional season; with 20 years or more, it says if the trend changes within the period, and its slope since then), as in the other tools (see [Concepts](Concepts)).
  - **Layer on the map**: the variable in a circle of 3 km, kept as an image. It can be seen without coverage too, and
    its legend changes its opacity or hides it.
  - A variable with a single metric shows it, fixed: the days with snow of SCD, the melt-out day of SMOD, the mean of SCF
    and CF, the minimum of BURNDATE. The step of SMOD, GPP and NPP is yearly, fixed. The dates, the season and the step are checked
    before connecting with Earth Engine, and **Cancelar el cálculo** (**Cancel the computation**) stops waiting for a
    computation that is running: Earth Engine may still finish it, but its result is not kept.
  - The warnings of the choices come under the form before computing (⚠), and stay with the result: the days of the
    period without data (e.g. BURNDATE of FireCCI51, ref 183, whose images end in 2020: for later fires, MCD64A1, ref
    182), a BURNDATE over several years (the day of the year of each burn: its minimum mixes days of different years,
    so a period within a year, or a monthly or yearly series) or another metric asked for a variable with a single
    one (it is computed with its own).
- **Radius**: the pixel of the point or a circle of 30 to 500 m. If the pixel of the variable is larger than the circle
  (MODIS, climate), the pixel of the point is used. Each result says the pixel size it was computed with, the data it
  used and, with ?, the section of the manual of its variable. Its warnings come under it (⚠), as in the other tools:
  the days of the period without data, or the values of a Landsat variable that is not harmonized from Landsat 5 or 7
  and from Landsat 8 or 9 (e.g. the NDSI across 2013: part of a change may come from the change of sensor, see
  [Concepts](Concepts)). The results kept before version 0.5.2 of the app have none.
- **Quality options** of MonitorEO: the SCS+C topographic correction of the reflectance of Landsat (Sentinel-2 comes
  corrected), snow also by its NDSI ≥ 0.4, and **Agua que se quita** (Water removed): the water flagged in each image
  (the default), the permanent water of the JRC Global Surface Water (after a fire: the flags take the dark ash for
  water) or none. Not for the variables that measure water, which keep it. For the variables of Landsat,
  **Armonizar Landsat 5 y 7 con Landsat 8 y 9** (Harmonize Landsat 5 and 7 with Landsat 8 and 9, checked by default)
  and **Landsat 7 después de 2003** (Landsat 7 after 2003): no, only in the gap between Landsat 5 and 8 (2011-11-18 to
  2013-03-17), only in the steps with few images (those that the others see on less than 80 % of the region), or all its
  images, with the stripes without data of its scan line corrector (see
  [Per-pixel filters](Concepts#per-pixel-filters)).
- **Offline maps**: ⤓ on the map. Frame the area, choose the highest detail and the base map (satellite and/or
  topographic). Before downloading it says the size of the area, the tiles and the approximate MB. The areas downloaded
  are seen or deleted in **Settings → Offline maps**. Download only what you will visit (personal use). With the
  area, the [pixel grid](#pixel-grid) of a sensor can be downloaded.
- **Points** are imported and exported as GeoJSON or CSV.

Without coverage there are no new computations, as Earth Engine is in the cloud. The points, the GPS, the results and
layers kept and the base map of the areas downloaded still work.

## Pixel grid

To sample at the centre of the pixels of a sensor, the app draws over an area the real grid of its pixels: Sentinel-2
at 10 m (the default) or 20 m, Landsat at 30 m or MODIS at 250, 500 or 1000 m.

- **Download it**: ⤓ on the map, as an offline map. Under the base maps, tick **Pixel grid** and choose the sensor. The
  estimate says how many pixels it will have; the maximum is 20 000 (zoom in or choose a sensor with bigger pixels). The
  grid can be downloaded alone, without base maps, and then also offline. The grid is computed first and the tiles are
  downloaded after it; if the grid fails, the tiles go on and the final message says why. The grid is kept with its
  area.
- **On the map**: the cells as thin lines and their centres, of the same colour but fainter: light yellow on the
  satellite map and dark orange on the topographic one. With the map far away only the dotted outline of the area is
  seen; closer, the cells, and then also the centres.
- **Tapping a pixel** opens the new point at the exact centre of that pixel (not at the point tapped), with the line
  «Centre of the … pixel» and the CRS. Outside the grid, the map works as always.
- **The box of the grid**, at the top left, has the opacity (remembered) and the button **Remove**, which takes it off
  the map without deleting it from the area. It is shown again in **Settings → Offline maps** (button **Grid**; **View**
  frames the area with its grid). One grid is shown at a time, and the app remembers it when it is opened again.

### How it is computed

With a connection, in Earth Engine (Gorelick et al., 2017): `Geometry.coveringGrid` of the rectangle of the area in the
projection of a band of the latest image of the sensor at the centre of the area (of the last year, or of any date if
there is none), that is, the grid of the data themselves: B4 or B11 of `COPERNICUS/S2_SR_HARMONIZED`, SR_B4 of
`LANDSAT/LC08/C02/T1_L2`, sur_refl_b01 of `MODIS/061/MOD09GQ`, sur_refl_b03 of `MODIS/061/MOD09GA` and LST_Day_1km of
`MODIS/061/MOD11A1`. The summary says «from Earth Engine».

Offline, or if Earth Engine does not answer, it is computed **on the phone** («computed on the phone»), with the same
conventions that Earth Engine gives:

- **Sentinel-2** (L2A): UTM of the zone of the centre, with the edges of the pixels on multiples of 10 or 20 m.
- **Landsat** (Collection 2, Level 2): UTM, with the edges 15 m from the multiples of 30 m; in the southern hemisphere
  (EPSG:327zz), y at 25 m, as the USGS grids it in the northern zone with negative y.
- **MODIS** (C6.1): sinusoidal projection on the sphere of 6 371 007.181 m (SR-ORG:6974), with the grid of its tiles
  (Wolfe et al., 1998).

UTM is computed with the Krüger series of 6th order (Karney, 2011). Before computing, the app checks that its
projections reproduce values of Earth Engine to less than 1 cm, and that the area is where this grid is right: UTM
between 80° S and 84° N, outside the exceptions of Norway and Svalbard, not crossing the equator; MODIS more than 5° from
the poles. If anything fails there is no grid, and the app says why. With a connection, the grid of Earth Engine is
compared with that of the phone (three centres, to less than 5 cm); if they differ, the list of areas says so. Both give
the same centres; the number of cells may differ by one or two cells of the edge.

**Near the edge of a UTM zone** (less than 0.6° for Sentinel-2 or 1.6° for Landsat) the app warns: some images of that
area may come in the next UTM zone, with another grid (at −6° of longitude, Sentinel-2 has tiles in zones 29 and 30).
If the area crosses the boundary between two UTM zones, that of its centre is used.

References:

- Gorelick, N., Hancher, M., Dixon, M., Ilyushchenko, S., Thau, D., & Moore, R. (2017). Google Earth Engine:
  Planetary-scale geospatial analysis for everyone. *Remote Sensing of Environment*, 202, 18–27.
  https://doi.org/10.1016/j.rse.2017.06.031
- Karney, C. F. F. (2011). Transverse Mercator with an accuracy of a few nanometers. *Journal of Geodesy*, 85, 475–485.
  https://doi.org/10.1007/s00190-011-0445-3
- Wolfe, R. E., Roy, D. P., & Vermote, E. (1998). MODIS land data storage, gridding, and compositing methodology:
  Level 2 grid. *IEEE Transactions on Geoscience and Remote Sensing*, 36(4), 1324–1338. https://doi.org/10.1109/36.701082

## Ask (assistant)

The tab **Ask** answers questions about your points, such as "is the summer NDVI increasing here since
2017?". It uses the results kept or computes what it needs with the same functions as the buttons of the analysis.
Before a long computation it asks for confirmation, and each result is kept with the point. The point in the header is
a button to choose the point to ask about: the current location, one of the points kept or a new one, by touching the
map or typing its coordinates.

**Settings → Assistant (Ask)** chooses the model: that of MonitorEO (free, with a daily limit, like the
[assistant](Assistant)) or your own key of Claude, Gemini or GLM. It needs a connection.

Unlike the desktop assistant, here the model **receives the aggregated values** of each result (the mean of the point,
the series, the trend with its p) and its warnings, so that it can explain them. Every number comes from a computation,
a trend is significant only with p < 0.05 and every answer ends with the source of the data. It knows the rules of
BURNDATE (its single metric, a period within a year, FireCCI51 until 2020) and of Landsat (harmonized by default; Landsat 7
after 2003 only when it is asked for or there are few images), and can ask for Landsat 7 or no harmonization too. The conversation and those
values go to the provider of the model chosen.

## Cite

The results of the app are cited as those of MonitorEO and Google Earth Engine (see [Home](English#how-do-i-cite-it)), with
the references and credits of the data of each variable.

## Suggest a change or report an error

At the end of **Settings**, or with the button ✉ of the header: on GitHub or with the anonymous form, as in the other
tools.

## For developers

The code is in the folder `campo` of the repository. How it is built, tested and synchronised with its repository of
development: see [Development](Development#field-app).
