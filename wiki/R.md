*[English version](R-package)*

# R

El paquete de R `monitoreo` llama, con [reticulate](https://rstudio.github.io/reticulate/), a las funciones del
paquete de Python: calcula exactamente lo mismo que el plugin de QGIS y el servidor MCP. Devuelve `data.frame`, rutas
de GeoTIFF para `terra` y, con [rgee](https://github.com/r-spatial/rgee), imágenes de Earth Engine.

Las opciones (regiones, periodos, métricas, filtros) se explican en [Conceptos](Conceptos). Los ejemplos de esta página
son reales y usan el Parque Nacional de Sierra Nevada (ID de WDPA 389011).

## Instalación

1. **El Python de MonitorEO.** Lo más sencillo es el entorno de conda de la [instalación de Python](Python#instalación)
   (y `earthengine authenticate`, o `rgee::ee_Initialize()` si ya usas rgee, solo para usar tu cuenta de Earth
   Engine).
2. **El paquete de R**, desde GitHub:

   ```r
   install.packages(c("remotes", "reticulate", "ggplot2", "sf", "terra", "leaflet"))
   remotes::install_github("monitoreo-obsnev/monitoreo", subdir = "r/monitoreo")
   ```

   Para una versión concreta (la que se cita con su DOI), añade `ref = "v0.3.2"`; desde un clon del repositorio,
   `install.packages("r/monitoreo", repos = NULL, type = "source")`.

3. **Decirle a R qué Python usar**, antes de cargar el paquete o en `~/.Renviron`:

   ```r
   Sys.setenv(RETICULATE_PYTHON = "/Users/ana/miniforge3/envs/monitoreo/bin/python")
   # Windows: "C:/Users/ana/miniforge3/envs/monitoreo/python.exe"
   ```

   Si el entorno es de **micromamba**, que no tiene la orden `conda`, dale también a R su programa; sin él, reticulate dice
   *"Unable to find conda binary"* y usa otro Python. Si ese otro también tiene monitoreo, `mo_init()` avisa de cuál calcula y con
   qué versión:

   ```r
   Sys.setenv(RETICULATE_CONDA = "/Users/ana/.local/bin/micromamba")   # en una terminal, echo $MAMBA_EXE lo da
   ```

   Si ya usas rgee con su propio Python, puedes instalar en él el paquete de Python con `mo_install()`.

**Actualizar**: el paquete de Python, con `mo_install()` o como dice la [instalación de Python](Python#instalación);
el de R, repitiendo `remotes::install_github(...)`.

## 1. Conectar

```r
library(monitoreo)
mo_init()                        # sin la variable EE_PROJECT: la cuenta compartida de MonitorEO
# mo_init("mi-proyecto-ee")      # o tu cuenta y tu proyecto (o mo_init() con EE_PROJECT); mo_init(""): la compartida
p <- mo_projects()               # tus proyectos de Google Cloud registrados en Earth Engine (tras earthengine authenticate)
# mo_init(p$project[1])
```

Con la cuenta compartida tienes tus **research EECUs** (100 EECU-h al mes, solo para investigación): cuando se acaban,
la cuenta compartida no calcula hasta el mes siguiente, y el error lo dice
([Conceptos](Conceptos#eecu-y-research-eecus)). MonitorEO no muestra los EECU gastados. Cuando Earth Engine pone el
proyecto en modo restringido, `mo_init()` y las funciones que calculan dan un `warning()`. Sin `mo_init()`, una función
que calcula se para y dice que lo ejecutes antes.

`mo_projects(project = NULL)` da un data.frame con tus proyectos de Google Cloud registrados en Earth Engine (`project`,
`name`, `registration`: `"noncommercial"` o `"commercial"`), con los atributos `account` (tu cuenta) y `register`
(dónde registrar uno); `project`, otro que comprobar. No necesita `mo_init()`. Google no deja listar todos tus
proyectos, así que da los que encuentra (el de `EE_PROJECT` o `earthengine set_project`, los de la CLI de Google Cloud,
el `ee-<usuario>` que crea el registro de Earth Engine, los de BigQuery y, si uno de ellos tiene activada la API
Resource Manager, todos), cada uno comprobado en Earth Engine sin calcular: si no está el tuyo, dalo igualmente
([Cuenta de Earth Engine](Cuenta-de-Earth-Engine#3-tu-proyecto-en-monitoreo)).

Al cargarse, el paquete muestra la descripción y los agradecimientos de MonitorEO; `mo_about("es")` los da en
español (por defecto, en inglés).

## 2. Variables y regiones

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

`mo_variables(theme = "ecosystems")` da las de un tema; las capas categóricas (`"ECOREGION"` y `"BIOME"` de
`"RESOLVE"`) tienen las columnas categorical y n_classes, y `mo_classes()` da sus clases, sin Earth Engine
([Conceptos](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas)):

```r
mo_classes("BIOME", lang = "es")               # código, nombre (en español) y color de los 15 biomas
mo_classes("ECOREGION", text = "Iberian")      # las ecorregiones con esa palabra en su nombre, con su bioma
```

Las regiones se construyen con funciones:

```r
sn <- mo_wdpa(389011)                          # una o varias áreas protegidas: mo_wdpa(c(389011, 389012))
mo_ecoregion(793)                              # ecorregión por ID, o mo_ecoregion(lon = -3.3, lat = 37.1)
mo_biome(12)                                   # bioma de RESOLVE por su código, o mo_biome(lon = -3.3, lat = 37.1)
mo_biome(12, within = mo_country("ESP"))       # solo su parte dentro de otra región
mo_bbox(-3.6, 36.9, -2.6, 37.3)                # oeste, sur, este, norte (y name = "...", su nombre)
mo_boxes("Casa de Campo" = c(-3.77, 40.405, -3.72, 40.435),   # varios rectángulos, cada uno con su nombre
         Coca = c(-4.55, 41.2, -4.5, 41.24))
mo_seas("alboran")                             # océanos y mares por su nombre en inglés, sin Earth Engine (MRGID 3324)
alboran <- mo_sea(3324)                        # un océano o mar por su MRGID, o mo_sea("Alboran Sea")
mo_sea(lon = -2.5, lat = 36)                   # el mar de un punto
mo_point(-3.42, 37.13, buffer = 1500)          # círculo de 1,5 km
zonas <- mo_sf(sf::st_read("zonas.gpkg"), "nombre")   # cualquier objeto sf de polígonos; una serie por polígono
```

Un bioma entero abarca continentes: dalo dentro de otra región (`within`) o calcula con MODIS o el clima y un paso
anual. Para los píxeles de un bioma en un país, mejor el país con una condición de `where` sobre las clases de
`"BIOME"` (abajo) o las zonas de `"BIOME"` ([Conceptos](Conceptos#biomas)).

Los [océanos y mares](Conceptos#océanos-y-mares) son las 101 áreas marinas de la Organización Hidrográfica Internacional
(OHI), de Marine Regions, las mismas en todas las herramientas. Los océanos son lo que queda de ellos fuera de sus mares
(el North Atlantic Ocean no tiene ni el mar del Norte ni el Mediterráneo), y el Mediterráneo entero son varias áreas
marinas, un vector: `mo_sea(c(3324, 3322, 3363, 3386, 3314, 3351, 3315, 4279, 4280))`. En mar abierto solo tiene datos
la clorofila a de MODIS, `mo_time_series(alboran, "Chl-a", "Modis", "2020-01-01", "2020-12-31", step = "monthly")`; las
demás variables son de tierra (Sentinel-2 y Landsat solo ven las aguas costeras), y sus resultados sobre un mar llevan
un aviso. Una región de más de 100 000 km² (un país, un bioma, la mayoría de los mares) es un
[área grande](Conceptos#áreas-grandes): se calcula por defecto en píxeles de 1 a 10 km, nunca más finos que los de los
datos; un `scale` o `resolution` dado se usa tal cual.

Solo una parte de la región: `where`, en todas las funciones con región
([Conceptos](Conceptos#filtrar-el-área-de-estudio)):

```r
arriba <- list(list(variable = "ELEVATION", sensor = "Copernicus", min = 1500))
mo_time_series(sn, "NDVI", "Modis", "2015-01-01", "2024-12-31", step = "annual", where = arriba)
humedos <- list(list(variable = "TWI", sensor = "MERIT Hydro", min = 10))        # los fondos de valle húmedos
# una capa categórica: las clases que se dejan (classes) o se quitan (exclude), por sus códigos
mediterraneo <- list(list(variable = "BIOME", sensor = "RESOLVE", classes = list(12)))
mo_map_layer(mo_country("ESP"), "NDVI", "Modis", "2023-06-01", "2023-08-31", where = mediterraneo)
```

Sin algunos usos del suelo, o solo con algunos, de un mapa de usos de un año (`mo_landcover_maps()` lista los mapas, sus años y las clases
de cada mapa en cada uso; [Conceptos](Conceptos#máscara-de-usos-del-suelo)):

```r
sin_agua <- list(list(landcover = "CORINE", year = 2018, exclude = c("water", "built")))
mo_time_series(sn, "NDVI", "Sentinel-2", "2018-01-01", "2024-12-31", step = "annual", where = sin_agua)
solo_arboles <- list(list(landcover = "CORINE", year = 2018, classes = "trees"))  # los píxeles con la mitad o más
solo_coniferas <- list(list(landcover = "CORINE", year = 2018, classes = 312))  # una clase del mapa, por su código
```

## 3. Serie temporal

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

Es un `data.frame` con fechas `Date` y los atributos `title`, `unit` y `scale` (el píxel usado, aquí 50 m).
Sin `metric` ni `step` (`NULL`), `"mean"` y `"monthly"` (en los mapas, `"median"`), pero una variable con una sola
métrica la toma: la media de SCF y CF, los días de SCD y el día de fusión de SMOD, este con `step = "annual"`, como la GPP y la NPP, con una
imagen por año.

```r
mo_plot(ts)                                    # ggplot2: se puede seguir añadiendo capas
write.csv(ts, "ndvi.csv", row.names = FALSE)   # o mo_time_series(..., csv = "ndvi.csv")
```

![Gráfica de mo_plot(): NDVI mensual de Sentinel-2 en el Parque Nacional de Sierra Nevada, 2022-2023](images/r_mo_plot.png)

El atributo `data_source` (o el elemento, en los resultados que son listas) dice de qué datos salen los valores, y
`mo_plot()` lo escribe bajo la gráfica (*Data: COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))*).
Si el periodo empieza antes de la primera imagen de los datos, o termina después de la última de datos que terminaron,
sale un aviso de R (también en el atributo `warnings`); un periodo que termina antes de la primera imagen, cae entre
Landsat 5 y Landsat 8 o empieza después de hoy es un error (ver [Conceptos](Conceptos#las-fechas-de-los-datos)).
`mo_describe("NDVI", "Sentinel-2")$data_dates` da las fechas de sus imágenes:

```r
ts <- mo_time_series(sn, "NDVI", "Sentinel-2", "2016-01-01", "2026-12-31", step = "annual")
# Warning message:
# The images of COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR)) start on 2017-03-28: the period
# asked for begins on 2016-01-01, so its first 15 months have no data.
attr(ts, "data_source")
```

Una parte de un resultado conserva estos atributos (su título, unidad, referencias, créditos, fuente de los datos...),
así que `mo_plot()`, `mo_references()` y `mo_manual()` funcionan con ella como con el resultado entero:
`mo_plot(ts[ts$date >= as.Date("2020-01-01"), ])`, `subset(ts, region == "park")` o `head(ts)`. `data.frame(ts)` los
quita.

`mo_plot()` dibuja también los resultados de los otros análisis, como las gráficas de Python, con ggplot2 (o con los
gráficos base):

| Resultado | Gráfica de `mo_plot()` |
|---|---|
| `mo_recovery_metrics()` | La serie de cada elemento, la fecha del evento (negro), el intervalo de referencia del área afectada (mediana ± MAD, gris) y sus tiempos tINF, tREF y tEQ (discontinuos) |
| `mo_anomalies()` | La z de cada paso (no el valor) en barras, marrón bajo 0 y verde sobre 0 (azul y rojo en una temperatura, morado y naranja en el ARSL, el ALBEDO y la CF, azul y marrón en la clorofila del agua), con las líneas de ± el umbral; un panel por región |
| `mo_image_count()` | Las observaciones válidas por píxel de cada paso en barras, y la cobertura (fracción de la región con datos) en una línea roja sobre un eje derecho de 0 a 1; un panel por región |
| `mo_area_by_class()` | Las hectáreas de cada clase en su color, con su %, un panel por región; con `other_year`, los 15 mayores cambios de una clase a otra, en el color de la clase a la que van. Los colores están en el atributo `classes` (class, label, colour) |
| `mo_burn_severity()` | Las hectáreas de cada clase en los colores de su leyenda, un panel por región; para el RBR, su rango en cada región (mínimo a máximo, p10 a p90 y la mediana) |
| `mo_trend_table()` | El valor de cada año (puntos) y la recta de Sen (discontinua), con las de cada parte del periodo (continuas) si la tendencia cambia dentro de él, un panel por parte del año y un color por región; con una sola región, su pendiente por año y su valor p |

```r
x <- mo_anomalies(mo_wdpa(555700945), "NDVI", "Modis", "2001-01-01", "2024-12-31", step = "annual")
mo_plot(x)                                       # la z de cada año
cs <- mo_area_by_class(mo_wdpa(389011), landcover = "CORINE", year = 2018)
attr(cs, "classes")                              # cada clase con el color de su cubierta general
mo_plot(cs) + ggplot2::labs(subtitle = "CORINE 2018")
```

Cualquier otra tabla da un error que nombra el argumento `chart` de su función, que guarda la gráfica en un PNG.

Si el paquete de R y el paquete de Python monitoreo no son de la misma versión, la primera llamada avisa y remite a
`mo_install()`: instala los dos de la misma versión.

`doy = TRUE` dibuja una línea por año sobre los días del año (con `chart`, y con `mo_plot()`), y añade las columnas
year y doy:

```r
nieve <- mo_time_series(mo_wdpa(389011), "NDSI", "Modis", "2019-01-01", "2024-12-31", step = "16-day", doy = TRUE,
                        chart = "snow.png")
mo_plot(nieve)
```

Con `doy = TRUE` e `interannual` (la métrica entre años de cada paso del año: `"mean"`, `"median"`, `"min"`, `"max"`,
`"std"`, `"cv"` o `"pN"`) u `other_variable` (una segunda variable del catálogo, en el eje derecho, con
`other_sensor`, por defecto el de `other_collection` o el único que tenga, y si no `sensor`, y `other_metric`, por defecto su única métrica o la del eje izquierdo), el resultado es en cambio el **perfil estacional**, una línea por variable (ver
[Conceptos](Conceptos#perfil-estacional-de-una-o-dos-variables)): un `data.frame` con una fila por región, variable y
paso del año (region, variable, part, doy, label, value y n_years). `ylim` y `other_ylim` (`c(min, max)`) fijan el eje
izquierdo y el derecho cuando los quieras; por defecto, cada eje va del mínimo al máximo de su variable:

```r
p <- mo_time_series(sn, "NDSI", "Sentinel-2", "2018-01-01", "2024-12-31", step = "monthly", doy = TRUE,
                    interannual = "median", other_variable = "NDVI", quality = list(snow = "auto"))
mo_plot(p)                   # el NDSI en el eje izquierdo (azul), el NDVI en el derecho (rojo)
attr(p, "variables")         # "NDSI Sentinel-2" "NDVI Sentinel-2"
attr(p, "ylim")              # NULL: según los valores del NDSI
head(attr(p, "rows"))        # los valores de cada año, de las dos variables
```

Sus atributos son también `units`, `scales`, `interannual`, `ylabel`, `other_ylabel`, `other_ylim`, `title`, `csv`,
`references` y `credits` (los de las dos variables). `mo_plot()` dibuja el eje derecho con `ggplot2::sec_axis()` (o,
sin ggplot2, con los gráficos base: `par(new = TRUE)` y `axis(4)`).

Más ejemplos:

```r
mo_time_series(sn, "LST", "Landsat", "2015-01-01", "2023-12-31", step = "annual", metric = "max")
# una marisma, sin el ciclo de la marea (ver Conceptos, Mareas)
mo_time_series(mo_wdpa(555523129), "WAVI", "Sentinel-2", "2017-07-01", "2026-09-30", step = "annual", season = c("07-01", "09-30"),
               tide = "m2")
mo_time_series(zonas, "NDVI", "Sentinel-2", "2023-01-01", "2023-12-31", season = c("06-01", "09-30"))
mo_time_series(sn, "NDSI", "Modis", "2022-10-01", "2023-06-30", step = "16-day", quality = list(snow = FALSE))
```

### Cuántas imágenes tiene un periodo

`mo_image_count()` da las imágenes y las observaciones válidas de cada año (o mes, 16 días o día) después de los filtros
por píxel, para elegir un periodo ([Conceptos](Conceptos#filtros-por-píxel)):

```r
mo_image_count(sn, "NDVI", "Landsat", "1985-01-01", "2000-12-31", season = c("06-01", "09-30"))
```

## 4. Mapas

Teselas de Earth Engine en leaflet (sobre una ortoimagen):

```r
capa <- mo_map_layer(sn, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31")
mo_leaflet(capa)
```

Las capas fijas (`"ELEVATION"` y `"SLOPE"` de `"Copernicus"`, `"TWI"` de `"MERIT Hydro"`, las `"BIO"` de
`"WorldClim"`) van sin `start` ni `end`: `mo_map_layer(sn, "TWI", "MERIT Hydro")`
([TWI](Conceptos#twi-índice-topográfico-de-humedad)). Las ecorregiones y los biomas (`"ECOREGION"`, `"BIOME"`, sensor
`"RESOLVE"`) son capas categóricas: su mapa tiene el color de cada clase, y en lugar de la rampa (`min`, `max` y
`palette`), `classes`, la leyenda de las clases de la región:

```r
b <- mo_map_layer(mo_country("ESP"), "BIOME", "RESOLVE")
b$classes                                      # value, label (código y nombre) y color de cada clase
```

#### Los colores de los mapas

La rampa de colores se estira entre los percentiles 1 y 99 de los valores del mapa en la región, y `stretch` dice cómo
(su `text` va a las leyendas y al README; ver [Conceptos](Conceptos#colores-de-los-mapas)). `percentiles` da otros (dos
números, 0 ≤ bajo < alto ≤ 100), y `vmin` y `vmax`, los valores del primer y del último color (con uno solo, el otro
extremo sale de su percentil). Lo toman `mo_map_layer()`, `mo_map_figure()`, `mo_image()`, `mo_trend_map()`,
`mo_compare_map()`, `mo_download_image()`, `mo_download_trend()`, `mo_download_comparison()`, `mo_timelapse()` (también
`same_colours`), `mo_rgb_map()` y `mo_download_rgb()` (`c(2, 98)` por defecto):

```r
capa <- mo_map_layer(sn, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31", percentiles = c(2, 98))
capa$stretch$text   # "stretched between the percentiles 2 and 98 of the values of the map over the region"
# la frecuencia de nieve en toda su escala, de 0 a 100 %
mo_map_layer(sn, "SCF", "Modis", "2021-10-01", "2022-05-31", metric = "mean", vmin = 0, vmax = 100)
```

Con rgee, la imagen de Earth Engine y su rampa de colores:

```r
x <- mo_image(sn, "LST", "Modis", "2023-06-01", "2023-08-31", metric = "mean")
rgee::Map$centerObject(x$image, 10)
rgee::Map$addLayer(x$image, x$vis, x$name)
```

Estadísticas de un mapa en cada polígono:

```r
mo_region_stats(sn, "LST", "Modis", "2023-06-01", "2023-08-31", metric = "mean")
#          region     mean      std       cv      min       p5      p50      p95      max n_pixels
# 1 Sierra Nevada 32.20741 1.976974 6.138281 27.26778 29.40603 32.08767 34.90077 40.85588     1051
# los estadísticos que se quieran (cv: coeficiente de variación, en %), también entre años
mo_region_stats(sn, "PRECIP", "TerraClimate", "2001-01-01", "2020-12-31", metric = "sum", temporal = "annual",
                interannual = "cv", stats = c("mean", "median", "p90"))
mo_region_stats(sn, "TWI", "MERIT Hydro")      # una capa fija: sin periodo
mo_region_stats(sn, "BIOME", "RESOLVE")        # una capa categórica: la clase mayoritaria (mode y mode_label)
```

Una capa categórica solo admite `stats = "mode"` (la clase mayoritaria, por defecto) y `"count"`; la superficie de
cada clase es `mo_area_by_class()`.

En GeoTIFF, para `terra` (regiones pequeñas o medianas; las grandes, con `mo_export_image()` a Google Drive):

```r
f <- mo_download_image(mo_point(-3.42, 37.13, 1500), "NDVI", "Sentinel-2", "2023-01-01", "2023-12-31",
                       path = "ndvi_p95.tif", metric = "p95")
terra::plot(terra::rast(f$file))
```

El GeoTIFF va en la zona UTM del centro de la región (`crs = "auto"`; EPSG:6933, de igual área, en una región de más
de 40° de longitud, como un bioma entero: ver [Conceptos](Conceptos#proyección-de-los-cálculos)) u otro sistema
(`crs = "EPSG:25830"`), con el píxel de los datos (de 1 a 10 km en un [área grande](Conceptos#áreas-grandes)) o el
de `resolution`. El de una capa categórica guarda los códigos de las clases, y su elemento `classes` y su
README dan el nombre de cada código: `mo_download_image(sn, "ECOREGION", "RESOLVE", path = "ecorregiones.tif")`.

**Color verdadero.** `mo_rgb_map()` toma los argumentos de `mo_map_layer()` y da el color verdadero de las mismas
imágenes y píxeles: su reflectancia de superficie roja, verde y azul, con la misma métrica, con las tres bandas
estiradas juntas (min y max: el menor percentil 2 y el mayor percentil 98 de las bandas, o `vmin` y `vmax`; ver
[Conceptos](Conceptos#color-verdadero-rgb-de-las-imágenes)). `mo_leaflet()` toma varios mapas, el último encima, con
un control para encender y apagar cada uno; un color verdadero lleva el rótulo "True colour (red, green, blue):
reflectance from min to max":

```r
rgb <- mo_rgb_map(sn, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31")
mo_leaflet(rgb, capa)         # ambos: el color verdadero y, encima, el NDVI de las mismas imágenes
```

En GeoTIFF, `mo_download_rgb()` toma los argumentos de `mo_download_image()` y escribe las bandas `red`, `green` y
`blue` (float32, NoData −9999) en la misma rejilla; con rgee, `mo_image(..., rgb = TRUE)` da la imagen con esas bandas
y su `vis`:

```r
x <- mo_download_rgb(mo_point(-3.42, 37.13, 1500), "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31",
                     path = "ndvi_verano_rgb.tif")
terra::plotRGB(terra::rast(x$file), zlim = c(x$min, x$max), zcol = TRUE, stretch = "lin")
```

Solo lo tienen las variables de Sentinel-2 y Landsat y la frecuencia de nubes de MODIS (columna `rgb` de
`mo_variables()`, `mo_describe(variable, sensor)$rgb`), con `metric` `"median"`, `"mean"`, `"min"`, `"max"` o `"pN"`;
las demás dan un error antes de calcular nada.

### Animación (timelapse)

```r
a <- mo_timelapse(mo_wdpa(389011), "NDVI", "Modis", "2001-01-01", "2024-12-31", "ndvi.gif")
a$frames[[1]]  # date, end, label, images, min y max (su rango de colores) del primer fotograma
# cada fotograma con sus propios colores
mo_timelapse(mo_wdpa(389011), "NDVI", "Modis", "2001-01-01", "2024-12-31", "ndvi_colores_propios.gif", same_colours = FALSE)
```

Un fotograma por año (`step = "monthly"`, `"16-day"` o `"daily"` para los demás), con su fecha y los mismos colores en
todos, del menor de los percentiles 1 al mayor de los percentiles 99 de los fotogramas (`percentiles`, o de `vmin` a `vmax`); con
`same_colours = FALSE`, cada fotograma con sus propios colores, entre los percentiles de sus propios valores (ver
[Conceptos](Conceptos#animaciones-timelapses)); una ruta que acaba en `.mp4` escribe también un vídeo (con ffmpeg).

### Superficie por clase

```r
mo_area_by_class(mo_wdpa(389011), landcover = "CORINE", year = 2018)
x <- mo_area_by_class(mo_wdpa(389011), landcover = "CORINE", year = 2006, other_year = 2018, chart = "sankey.png")
attr(x, "changed_ha")
mo_area_by_class(mo_wdpa(389011), "ELEVATION", "Copernicus", breaks = c(1500, 2000, 2500, 3000))
mo_area_by_class(mo_wdpa(389011), "NDVI", "Modis", "2001-01-01", "2024-12-31", trend = TRUE)
e <- mo_area_by_class(mo_wdpa(389011), "ECOREGION", "RESOLVE")   # las ecorregiones del parque, con su bioma
attr(e, "by_group")                                               # las hectáreas de cada bioma
w <- mo_area_by_class(mo_bbox(-4.23, 36.84, -4.14, 36.93), "NDWI", "Sentinel-2", "2018-01-01", "2026-12-31",
                      breaks = 0, step = "annual", season = c("09-01", "09-30"))
attr(w, "summary")
mo_plot(w)
```

Con `breaks` y `step` (`"annual"`, `"monthly"` o `"16-day"`), las hectáreas de cada clase en el tiempo, una fila por región,
paso y clase, con el atributo `summary` (el primer paso, el menor, el mayor y el último de cada clase, sus cambios y, por años, la tendencia de sus hectáreas: `trend_slope`, `trend_p_value`, `trend_p_ar1`);
`mo_plot()` los dibuja. Ver [Conceptos](Conceptos#superficie-por-clase-en-el-tiempo).

Con `trend = TRUE`, escribe las hectáreas que daría solo el azar (atributo `by_chance`, columna `by_chance_ha`); con `fdr = 0.1`, en vez de
`alpha`, las tendencias significativas con esa tasa de falsos descubrimientos y cuántas de sus hectáreas se espera que sean falsas (ver
[Conceptos](Conceptos#hectáreas-esperadas-por-azar-en-la-tendencia)).

Un data.frame con las hectáreas y el % de cada clase (ver [Conceptos](Conceptos#superficie-por-clase)); con un mapa de
usos del suelo, el atributo `by_landcover` tiene las de cada uso del suelo general. Con una capa categórica
(`"ECOREGION"`, `"BIOME"`) sin `breaks` ni `trend`, sus propias clases con superficie en la región, con sus colores; las
ecorregiones con su bioma (columnas group y group_label) y el atributo `by_group`.

### Gradientes: franjas de altitud y perfiles

```r
mo_region_stats(mo_wdpa(389011), "NDVI", "Modis", "2023-06-01", "2023-08-31", stats = c("p25", "p50", "p75"),
                zones = list(variable = "ELEVATION", sensor = "Copernicus", breaks = c(1500, 2000, 2500, 3000)))
# el NDVI de cada bioma de España: las clases de una capa categórica son las zonas, sin breaks
mo_region_stats(mo_country("ESP"), "NDVI", "Modis", "2023-06-01", "2023-08-31", stats = c("p50"),
                zones = list(variable = "BIOME", sensor = "RESOLVE"))
# la LST de una ciudad y la de los cultivos de alrededor: los usos generales de un mapa de usos del suelo
mo_region_stats(list(bbox = c(-3.75, 37.05, -3.5, 37.3)), "LST", "Modis", "2021-06-01", "2021-08-31",
                zones = list(landcover = "CORINE", year = 2018, classes = c("built", "cropland")))
p <- mo_transect(list(c(-3.60, 37.15), c(-3.45, 37.10), c(-3.39, 37.06)), "LST", "Modis", "2023-07-01", "2023-08-31")
plot(p$distance_m, p$value, type = "l")
```

Las franjas también pueden ser las del índice topográfico de humedad (`list(variable = "TWI", sensor = "MERIT Hydro",
breaks = c(8, 12))`). Con las zonas de una capa categórica, cada clase con píxeles en cada polígono es una fila
(zone, su código, y zone_label, su código y su nombre); `classes` deja solo algunas. Una capa categórica no tiene perfil
(`mo_transect()` da un error). Ver [Conceptos](Conceptos#gradientes-franjas-de-altitud-y-perfiles).

## 5. Tendencias

La tendencia del NDVI de cada mes de 2005 a 2024 (MODIS):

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

Solo agosto y septiembre tienen una tendencia significativa (p < 0,05): unas +0,002 unidades de NDVI por año.
`attr(tr, "yearly")` tiene los valores de cada año y `mo_trend_table(..., chart = "tendencias.png")` dibuja la gráfica
de cada mes con su recta de Sen.

Con `zones`, una tendencia por franja de altitud o uso del suelo y, en `attr(tr, "zone_differences")`, si cada par es distinto
(ver [Conceptos](Conceptos#tendencias-por-zonas-depende-la-tendencia-de-la-altitud)):

```r
tr <- mo_trend_table(list(wdpa_id = 196014), "SMOD", "Modis", "2000-10-01", "2026-06-30", metric = "melt",
                     season = c("10-01", "06-30"),
                     zones = list(variable = "ELEVATION", sensor = "Copernicus", breaks = c(2000, 2400)))
attr(tr, "zone_differences")  # la tendencia de la diferencia de cada año de cada par
attr(tr, "zones_note")        # lo que dejan decir
attr(tr, "small_zones")       # las zonas demasiado pequeñas para compararlas (zone_ha)
# sin zones y con dos a cuatro regiones (un lugar y su control): attr(tr, "region_differences") y attr(tr, "regions_note")
```

Las columnas `p_ar1` y `phi` dan el valor p corregido si cada año depende del anterior (MK-AR1) y cuánto depende, con un aviso
si una tendencia deja de ser significativa. Con el paso anual, `slope_other` y `p_other` dan la tendencia con la otra métrica de cada año (la mediana si pediste la media), con un
aviso si cambia el resultado; `check_metric = FALSE` no la calcula (ver [Conceptos](Conceptos#depende-la-tendencia-de-la-métrica-de-cada-año)). Con 20 años con datos o más, `change_year`, `slope_since` y `p_since` dicen si la tendencia cambia dentro
del periodo y qué pasa desde entonces (ver [Conceptos](Conceptos#cambia-la-tendencia-dentro-del-periodo)). Con `test = "mk-ar1"` esa corrección es el test; `"hamed-rao"` y `"tfpw"` (columnas
`n_ratio` o `r1`) dan más tendencias falsas con pocos años (ver [Conceptos](Conceptos#valores-anuales-autocorrelacionados-mk-ar1-hamed-rao-y-tfpw)); también
en `mo_trend_map()`, `mo_download_trend()` y `mo_area_by_class(trend = TRUE)`. En `mo_trend_map()` y
`mo_download_trend()`, `fdr = 0.1` deja solo los píxeles significativos a esa tasa de falsos descubrimientos sobre los
píxeles de la región, en vez de `alpha` (ver [Conceptos](Conceptos#tasa-de-falsos-descubrimientos-de-los-mapas-de-tendencia)).
`min_years` son los años con datos que necesita cada píxel (8 por defecto en un periodo largo; ver
[Conceptos](Conceptos#tendencias-estacionales-mann-kendall-y-sen)).

En cada píxel, en GeoTIFF con las bandas `slope`, `tau`, `z`, `p_value`, `intercept` y `n`:

```r
f <- mo_download_trend(sn, "NDVI", "Modis", "2005-01-01", "2024-12-31", path = "tendencia.tif")   # step = "annual"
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
pendiente <- terra::ifel(r$p_value < 0.05, r$slope, NA)      # solo la tendencia significativa
terra::plot(pendiente, col = hcl.colors(11, "RdYlGn"), range = c(-0.005, 0.005))
```

![Pendiente de Sen del NDVI anual de MODIS de 2005 a 2024 en los píxeles con p < 0,05, dibujada con terra](images/r_terra_slope.png)

Para un mes: `step = "monthly", part = 8` (agosto). El mapa de teselas: `mo_leaflet(mo_trend_map(...))`.

## 6. Comparar dos periodos

```r
cmp <- mo_compare_series(sn, "NDVI", "Modis", "2005-01-01", "2009-12-31",    # referencia
                         "2020-01-01", "2024-12-31")                         # otro periodo
head(cmp[, c("label", "reference", "other", "difference")], 3)
```

```
     label reference     other    difference
1  January 0.4954321 0.4952818 -0.0001502843
2 February 0.4680880 0.4829461  0.0148581591
3    March 0.4335899 0.4606720  0.0270820311
```

El mapa de la diferencia: `mo_compare_map()` (teselas) o `mo_download_comparison()` (GeoTIFF con las bandas
`difference`, `reference` y `other`).

## 7. Severidad de un incendio

```r
s <- mo_burn_severity(mo_wdpa(389013), "2023-05-15", "2023-08-14", "2023-09-15", "2023-11-30",
                      path = "severidad.tif")          # Sentinel-2; sensor = "Landsat" para incendios anteriores
s[s$class >= 1, c("label", "ha")]                     # hectáreas de cada clase de severidad
terra::plot(terra::rast(attr(s, "file"))$severity)
r <- mo_burn_severity(mo_wdpa(389013), "2023-05-15", "2023-08-14", "2023-09-15", "2023-11-30",
                      index = "RBR", path = "rbr.tif")  # el RBR: media, mediana, p10, p90, mín., máx. y ha
d <- mo_burn_severity(mo_wdpa(389013), "2023-05-15", "2023-08-14", "2024-05-15", "2024-08-14",
                      index = "RdNBR", path = "rdnbr.tif")  # un año después: clases de Miller y Thode (2007)
d[, c("label", "rdnbr_min", "rdnbr_max", "ha")]         # hectáreas de cada clase del RdNBR
attr(d, "burned_ha")                                  # hectáreas que cambiaron: RdNBR >= 0,069
attr(d, "stats")                                      # media, mediana, p10, p90, mín. y máx. del RdNBR
m <- mo_burn_severity(mo_wdpa(389013), "2023-05-15", "2023-08-14", "2024-05-15", "2024-08-14",
                      sensor = "Modis", index = "RdNBR", collection = "MODIS/061/MYD09GA")  # MODIS Aqua, 500 m
```

Las columnas `no_data_ha` y `no_data_percent` (también en `attr(d, "stats")`) son las hectáreas de la región sin datos en alguno de los
dos periodos y su porcentaje: no están en las clases, y desde el 5 % sale un `warning()`
([Conceptos](Conceptos#severidad-de-incendios-dnbr)).

Con `index = "RdNBR"`, el dNBR relativo de Miller y Thode (2007) con las clases de severidad del artículo (ver
[Conceptos](Conceptos#rdnbr-dnbr-relativo-miller-y-thode-2007)): el periodo después, alrededor de un año tras el
incendio y en la misma época que el periodo antes. Solo el RdNBR se calcula también con MODIS (`sensor = "Modis"`,
500 m, clases aproximadas): Terra (`MODIS/061/MOD09GA`) por defecto, o Aqua con `collection = "MODIS/061/MYD09GA"`.
El atributo `legend` tiene las clases con los colores de sus mapas, para dibujar la banda `severity` del GeoTIFF.

Con `perimeter`, también el **perímetro de la superficie quemada** en un fichero de polígonos, para usarlo como región
de otro análisis (ver [Conceptos](Conceptos#perímetro-de-la-superficie-quemada)); `burned_min` y `min_ha` como en
Python:

```r
p <- mo_burn_severity(mo_wdpa(389013), "2023-05-15", "2023-08-14", "2023-09-15", "2023-11-30",
                      perimeter = "perimetro.gpkg")   # dNBR >= 0,1, sin parches ni islas de menos de 1 ha
attr(p, "perimeter_ha")                               # hectáreas de cada polígono de la región
quemado <- sf::read_sf("perimetro.gpkg")
ndvi <- mo_time_series(mo_sf(quemado, "region"), "NDVI", "Sentinel-2", "2023-09-01", "2025-08-31")
```

### Recuperación tras una perturbación

`mo_recovery_metrics()` mide cuánto cambió una variable con una perturbación y cómo se recupera (Marcos et al., 2023),
en el área afectada, en su control y en su diferencia; `mo_recovery_map()`, en cada píxel; y `mo_control_ring()`
escribe el anillo de control alrededor del área afectada (ver [Conceptos](Conceptos#recuperación-tras-una-perturbación)).
El incendio de Lanjarón de 2005, con su perímetro como región:

```r
quemado <- mo_sf(sf::st_read("lanjaron_2005.gpkg"))
r <- mo_recovery_metrics(quemado, "NDVI", "Landsat", "1995-01-01", "2025-12-31", event = "2005-09-22",
                         reference_years = 10, ring = TRUE, csv = "recuperacion.csv", chart = "recuperacion.png")
attr(r, "metrics")$affected$RRT_years      # el tiempo de recuperación, en años (r es la tabla de las métricas)
mo_control_ring(quemado, path = "lanjaron_control.gpkg")
mo_recovery_map(quemado, "NDVI", "Landsat", "1999-01-01", "2025-12-31", event = "2005-09-22",
                season = c("07-01", "09-30"), path = "recuperacion.tif")
```

### El cambio de cada píxel (LandTrendr)

`mo_breaks_map()` cartografía cuándo y cuánto cambió cada píxel, con LandTrendr, a partir de un valor por año (ver
[Conceptos](Conceptos#el-mayor-cambio-de-cada-píxel-landtrendr)):

```r
r <- mo_breaks_map(mo_sf(sf::st_read("bosque.gpkg")), "LSWI", "Landsat", "1985-01-01", "2025-12-31",
                   season = c("07-01", "08-31"), min_magnitude = 0.05, max_duration = 3,   # solo las pérdidas bruscas
                   path = "cambios.tif")
r$summary$starts      # las hectáreas por el año en que empieza el cambio, los bruscos aparte de los graduales
```

`sort = "fastest"` (el más rápido) o `"newest"` (el último) toma otro cambio de los píxeles con varios, y
`change_years = c(2012, 2020)` solo los que empiezan en esos años. `from_first_ha` es la parte de un inicio cuyos cambios
salen del primer año con datos, así que nadie vio cuándo empezaron; por encima del 20 % de la superficie
(`r$summary$from_first_share`) un aviso da los `change_years` que los dejan fuera.

## 8. Exportaciones y recetas

```r
tarea <- mo_export_image(sn, "NDVI", "Sentinel-2", "2023-01-01", "2023-12-31", resolution = 10, folder = "MonitorEO")
mo_task_status(tarea$operation)

mo_download_variables("receta.yaml", "zona.gpkg", "variables", dry_run = TRUE)   # receta: ver la página Python
mo_download_variables("receta.yaml", "zona.gpkg", "variables")
terra::rast(list.files("variables", "\\.tif$", full.names = TRUE))
```

La receta puede ser un YAML o una lista de R (`yaml::read_yaml()`); su formato está en
[Python](Python#12-varias-variables-para-un-modelo-recetas).

## 9. Otros datos de Earth Engine, por su ID

Todas las funciones `mo_*` que calculan aceptan, en lugar de `variable` y `sensor`, cualquier imagen o colección de
imágenes de Earth Engine por su ID: `collection` (imágenes con fechas) o `image` (una imagen fija, o una colección de
teselas sin fechas), con `band` (una, o varias combinadas en cada píxel con `band_reducer`) y, si hace falta,
`band_scale`, `band_offset` y `unit` (en UDUNITS); con `image` y una banda, también `terrain` (`?mo_params`). Qué son,
qué análisis tiene cada uno y cómo se citan:
[Conceptos](Conceptos#datos-de-earth-engine-por-su-id).

```r
a <- mo_asset("IDAHO_EPSCOR/TERRACLIMATE")   # qué es: lee sus metadatos en Earth Engine, sin calcular
a$use                                        # "collection": imágenes con fechas
a$arguments                                  # los que calculan su primera banda

# la precipitación de cada mes (mm month-1); el total anual, la suma de los 12 meses de cada año, en mm
pr <- mo_time_series(sn, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "pr", unit = "mm month-1",
                     start = "1991-01-01", end = "2020-12-31", step = "annual", metric = "sum")
attr(pr, "unit")                             # "mm"
mo_plot(pr)
mo_trend_table(sn, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "pr", unit = "mm month-1",
               start = "1991-01-01", end = "2020-12-31", step = "annual", metric = "sum")

# la temperatura media anual de WorldClim (1960-1990), una imagen fija guardada en décimas de grado
mo_region_stats(sn, image = "WORLDCLIM/V1/BIO", band = "bio01", band_scale = 0.1, unit = "degC")
f <- mo_download_image(sn, image = "WORLDCLIM/V1/BIO", band = "bio01", band_scale = 0.1, unit = "degC",
                       path = "bio01.tif")
terra::plot(terra::rast(f$file))
```

**Varias bandas en un valor.** `band` también es un vector de bandas (`c("aet", "def")`) o un texto con comas
(`"aet, def"`), con `band_reducer`: `"sum"` (su suma) o `"mean"` (su media) en cada píxel. Cada banda se multiplica por
`band_scale` y se le suma `band_offset`, y después se combinan, solo donde todas tienen datos, en los píxeles de la
primera banda; la unidad es la de cada banda (una suma de bandas no pasa de una tasa a un total; la métrica temporal
`"sum"` sí). `band_reducer` hace falta con dos bandas o más y no se admite con una, y `terrain` solo va con una banda
([Conceptos](Conceptos#varias-bandas-su-suma-o-su-media)):

```r
# la evapotranspiración real más el déficit hídrico climático de TerraClimate (la potencial): su total anual, en mm
pet <- mo_time_series(sn, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = c("aet", "def"), band_reducer = "sum",
                      band_scale = 0.1, unit = "mm month-1", start = "1991-01-01", end = "2020-12-31",
                      step = "annual", metric = "sum")
attr(pet, "title")                           # "IDAHO_EPSCOR/TERRACLIMATE sum of aet, def ..."
# la media de la temperatura máxima del mes más cálido y la mínima del mes más frío de WorldClim
mo_region_stats(sn, image = "WORLDCLIM/V1/BIO", band = c("bio05", "bio06"), band_reducer = "mean",
                band_scale = 0.1, unit = "degC")
```

Los conjuntos de datos del catálogo de la comunidad de GEE, por sus temas
([Conceptos](Conceptos#catálogo-de-la-comunidad-de-gee)), en data.frames, de la copia de su índice que trae el paquete
(sin Earth Engine):

```r
mo_community_themes("es")                                  # sus temas, en español, y cuántos conjuntos de datos
mde <- mo_community(theme = "Elevación y batimetría")      # o "Elevation and Bathymetry"
mde[, c("id", "type", "title")]
mo_community(text = "fabdem")$docs                         # su página: sus bandas, unidades y cómo citarlo
mo_asset("projects/sat-io/open-datasets/FABDEM")$use       # "image": teselas sin fechas, en un mosaico

mo_region_stats(sn, image = "projects/sat-io/open-datasets/FABDEM", band = "b1", unit = "m")
f <- mo_download_image(sn, image = "projects/sat-io/open-datasets/FABDEM", band = "b1", terrain = "slope",
                       path = "fabdem_pendiente.tif")   # su pendiente, en grados (unidad "degree")
```

Con `terrain`, la pendiente o la orientación está en grados, sea cual sea la unidad de la banda: no indiques `unit`, o
indica `"degree"` (no los `"m"` de la banda que da `mo_asset()` en sus `arguments`).

Los resultados citan sus datos (`mo_references()`): su ficha en el catálogo de datos de Earth Engine o, en el catálogo
de la comunidad de GEE, el conjunto de datos y el propio catálogo, con las líneas de crédito de los datos Copernicus
Sentinel, el Copernicus DEM y Landsat. Los errores (un ID que esta cuenta no puede leer, un ID dado como `variable`, una
imagen o una colección de teselas sin fechas dada como `collection`, una serie de una `image`, sin `band`, varias bandas
sin `band_reducer` o `band_reducer` con una sola, una banda repetida, `terrain` con varias bandas, una `unit` que no
está en UDUNITS o distinta de `"degree"` con `terrain`) dan un error que dice qué hacer
([Problemas frecuentes](Problemas-frecuentes#datos)). `mo_rgb_map()`, `mo_download_rgb()` y
`mo_burn_severity()` son solo para las variables del catálogo.

## 10. Parámetros de un análisis

Cada resultado que escribe ficheros escribe sus parámetros junto a ellos (el atributo o elemento `parameters`), en el
JSON que leen todas las herramientas ([Conceptos](Conceptos#parámetros-de-un-análisis)):

```r
mo_save_parameters("time_series", region = mo_wdpa(389011), variable = "NDVI", sensor = "Sentinel-2",
                   start = "2021-01-01", end = "2023-12-31", step = "monthly", path = "ndvi.json")
p <- mo_read_parameters("ndvi.json")   # analysis, parameters, not_applied (un aviso de R los dice)
p$parameters$sensor <- "Landsat"       # cambiar uno
x <- mo_run_parameters(p, csv = "ndvi_landsat.csv")
```

## Funciones

| Función | Qué hace |
|---|---|
| `mo_init()`, `mo_install()`, `mo_about()` | Conectar, instalar el paquete de Python, descripción, agradecimientos y cómo citar |
| `mo_references()` | Referencias (con DOI) y créditos de un resultado, para citarlos ([más](Conceptos#referencias-de-los-resultados)) |
| `mo_manual()` | Enlaces a las secciones de este manual que explican las variables de un resultado (`mo_manual(x, "es")`: en español; [más](Conceptos#qué-es-cada-variable-enlaces-a-este-manual)) |
| `mo_projects()` | Tus proyectos de Google Cloud registrados en Earth Engine, para dar uno a `mo_init()` |
| `mo_save_parameters()`, `mo_read_parameters()`, `mo_run_parameters()` | Guardar los parámetros de un análisis en JSON, decir qué se puede aplicar y volver a calcularlos ([más](Conceptos#parámetros-de-un-análisis)) |
| `mo_variables()`, `mo_describe()` | Variables del catálogo |
| `mo_classes()` | Las clases de una capa categórica (`"ECOREGION"`, `"BIOME"` de `"RESOLVE"`): código, nombre, color y bioma, sin Earth Engine ([más](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas)) |
| `mo_asset()` | Qué es una imagen o colección de Earth Engine, por su ID ([más](Conceptos#datos-de-earth-engine-por-su-id)) |
| `mo_find_datasets()` | Búsqueda en el catálogo de datos de Earth Engine por palabras, fechas y zona ([más](Conceptos#buscar-en-el-catálogo-de-datos-de-earth-engine)) |
| `mo_community_themes()`, `mo_community()` | Temas y conjuntos de datos del catálogo de la comunidad de GEE ([más](Conceptos#catálogo-de-la-comunidad-de-gee)) |
| `mo_protected_areas()` | Buscar áreas protegidas de WDPA (`designation = "ramsar"`: solo sitios Ramsar) |
| `mo_admin_units()` | Buscar unidades administrativas de FAO GAUL 2025, y los municipios de España (nivel 3). `mo_admin("Monachil", level = 3)` acepta también el nombre de un municipio de España (un error los lista si varios lo tienen) |
| `mo_seas()` | Buscar océanos y mares (las áreas marinas de la OHI, Marine Regions) por su nombre en inglés, con su MRGID, sin Earth Engine ([más](Conceptos#océanos-y-mares)) |
| `mo_burnt_areas()` | Áreas quemadas de EFFIS en una región o un país, desde 2000, de mayor a menor, con un `warning()` de los años que no se han podido buscar ([perímetros oficiales](Conceptos#perímetros-oficiales)) |
| `mo_ems()`, `mo_effis()`, `mo_wfs()`, `mo_url()` | Perímetros oficiales como regiones: una activación de Copernicus EMS, áreas quemadas de EFFIS, una capa de un WFS, un fichero vectorial de la web |
| `mo_wdpa()`, `mo_ecoregion()`, `mo_biome()`, `mo_country()`, `mo_admin()`, `mo_island()`, `mo_basin()`, `mo_sea()`, `mo_bbox()`, `mo_boxes()`, `mo_point()`, `mo_geojson()`, `mo_sf()` | Regiones (un bioma, también solo dentro de otra región: `mo_biome(12, within = mo_country("ESP"))`; un océano o mar por su MRGID o su nombre, o el mar de un punto: `mo_sea(3324)`, `mo_sea(lon = -2.5, lat = 36)`) |
| `mo_time_series()`, `mo_plot()` | Serie temporal y su gráfica (con `doy`, una línea por año, o el perfil estacional de una o dos variables en dos ejes y) |
| `mo_map_layer()`, `mo_leaflet()`, `mo_image()` | Mapas: teselas, leaflet (uno o varios mapas) y rgee (con `rgb = TRUE`, el color verdadero) |
| `mo_rgb_map()`, `mo_download_rgb()` | Color verdadero de las imágenes de un mapa: teselas y GeoTIFF ([más](Conceptos#color-verdadero-rgb-de-las-imágenes)) |
| `mo_region_stats()` | Estadísticas de un mapa por polígono (de una capa categórica, la clase mayoritaria) |
| `mo_download_image()`, `mo_download_variables()` | GeoTIFF en el ordenador |
| `mo_transect()` | Perfil de un mapa a lo largo de una línea, con la elevación (y `zones` de `mo_region_stats()`: los estadísticos de cada franja de altitud o de cada clase de una capa categórica) |
| `mo_area_by_class()` | Hectáreas y % de cada clase: de un mapa de usos del suelo, de una variable cortada en `breaks`, de su tendencia o de una capa categórica |
| `mo_map_figure()` | Figura de un mapa para un informe o un artículo (PNG, PDF o SVG) |
| `mo_timelapse()` | Animación (timelapse): un GIF o un MP4 con un fotograma por año, mes, 16 días o día con imágenes |
| `mo_trend_table()`, `mo_trend_map()`, `mo_download_trend()` | Tendencias estacionales |
| `mo_anomalies()` | [Anomalías estandarizadas](Conceptos#anomalías-estandarizadas) y sus episodios (`z = TRUE` en `mo_compare_map()` y `mo_download_comparison()`: su mapa) |
| `mo_compare_series()`, `mo_compare_map()`, `mo_download_comparison()` | Comparación de periodos |
| `mo_burn_severity()` | Severidad de un incendio (dNBR, clases del USGS; el RBR con `index = "RBR"`; o el RdNBR y las clases de Miller y Thode con `index = "RdNBR"`, también con MODIS) |
| `mo_image_count()` | Imágenes y observaciones válidas de cada paso de un periodo ([más](#cuántas-imágenes-tiene-un-periodo)) |
| `mo_recovery_metrics()`, `mo_recovery_map()`, `mo_control_ring()` | Severidad y recuperación tras una perturbación, en la región y en cada píxel, y el anillo de control ([más](#recuperación-tras-una-perturbación)) |
| `mo_breaks_map()` | Cuándo y cuánto cambió cada píxel, con LandTrendr ([más](#el-cambio-de-cada-píxel-landtrendr)) |
| `mo_recipes()` | Las recetas de los casos de estudio hechos con MonitorEO: la lista, o una ([más](MCP#recetas-de-los-casos-de-estudio-skills)) |
| `mo_export_image()`, `mo_export_time_series()`, `mo_task_status()` | Exportaciones a Google Drive |

Los argumentos son los de las funciones de [Python](Python) del mismo nombre: las que calculan aceptan también
`collection` o `image`, con `band`, `band_reducer`, `band_scale`, `band_offset`, `unit` y `terrain`
([9. Otros datos de Earth Engine](#9-otros-datos-de-earth-engine-por-su-id)).
