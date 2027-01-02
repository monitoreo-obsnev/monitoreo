*[English version](Command-line)*

# Línea de comandos

El paquete de Python instala la orden `monitoreo`, que hace lo mismo que las funciones de [Python](Python) desde la
terminal: útil para scripts de shell, tareas programadas o un vistazo rápido sin abrir Python. Instalación:
[Python](Python#instalación).

Sin proyecto, calcula con la cuenta compartida de MonitorEO. Para usar tu cuenta de Earth Engine (y exportar a Google
Drive), da tu proyecto con `--project` (antes de la orden) o con la variable de entorno `EE_PROJECT`:

```bash
monitoreo projects                          # tus proyectos de Google Cloud registrados en Earth Engine
export EE_PROJECT=mi-proyecto-ee            # en Windows: set EE_PROJECT=mi-proyecto-ee
monitoreo --help                            # órdenes disponibles
monitoreo series --help                     # opciones de una orden
```

`monitoreo [--project P] projects` lista los proyectos de Google Cloud de tu cuenta de Google (la de `earthengine
authenticate`) registrados en Earth Engine, para darlos con `--project` (con `--project`, uno más que comprobar). Google
no deja que MonitorEO liste todos tus proyectos, así que da los que encuentra (el de `EE_PROJECT` o `earthengine
set_project`, los de la CLI de Google Cloud, el `ee-<usuario>` que crea el registro de Earth Engine, los de BigQuery y,
si uno de ellos tiene activada la API Resource Manager, todos), cada uno comprobado en Earth Engine sin calcular: si no
está el tuyo, dalo igualmente ([Cuenta de Earth Engine](Cuenta-de-Earth-Engine#3-tu-proyecto-en-monitoreo)).

En una tarea programada (cron, launchd, el Programador de tareas de Windows), que no activa el entorno de conda, llama a
su `monitoreo` por la ruta completa: encuentra solo los datos de GDAL y PROJ.

```bash
0 6 1 * * ~/miniforge3/envs/monitoreo/bin/monitoreo image NDVI --sensor Sentinel-2 --region '{"wdpa_id": 389012}' --start 2026-06-01 --end 2026-06-30 --out ~/ndvi.tif
```

Las regiones se escriben como JSON entre comillas simples (ver [Conceptos](Conceptos#regiones)):
`'{"wdpa_id": 389012}'`, `'{"bbox": [-6.6, 36.8, -6.2, 37.2], "name": "Doñana"}'`, `'{"file": "zonas.gpkg", "name_field": "nombre"}'`. Varios
rectángulos, con sus nombres, son `'{"boxes": {"Casa de Campo": [-3.77, 40.405, -3.72, 40.435], "Coca": [-4.55, 41.2,
-4.5, 41.24]}}'`: las tablas tienen una fila o una serie de cada uno.
Un fichero vectorial también se puede dar por su ruta, sin JSON: `--region lava.geojson` es
`'{"file": "lava.geojson"}'`, y así en `--within`, `--exclude`, `--offset-region` y las opciones del anillo de control. Sus
polígonos toman el nombre de su campo `name` (o `NAME`); para otro campo, escribe el JSON con `"name_field"`.
Un bioma de RESOLVE 2017 es `'{"biome_id": 12}'` (de 1 a 14, o 99, Roca y hielo; `monitoreo classes BIOME` los lista)
o `'{"biome_at": [-3.3, 37.1]}'`, el de un punto ([Conceptos](Conceptos#biomas)), y cualquier región admite `"within"`,
otra región, para quedarse solo con su parte dentro de ella
([Conceptos](Conceptos#una-región-dentro-de-otra-within)): el bioma mediterráneo en España es
`'{"biome_id": 12, "within": {"country": "ESP"}}'`. Un bioma entero abarca continentes (sus estadísticas y rejillas van
en EPSG:6933, ver [Conceptos](Conceptos#proyección-de-los-cálculos)): dalo dentro de una región, o calcula con MODIS o
el clima con un paso anual; para los píxeles de un bioma en un país, mejor el país con `--where` sobre las clases de
`BIOME` (abajo) o `--zones` de `BIOME`.

Un océano o mar, una de las 101 áreas marinas de la OHI de Marine Regions
([océanos y mares](Conceptos#océanos-y-mares)), es `'{"sea": 3324}'` (su MRGID) o `'{"sea": "Alboran Sea"}'` (su
nombre en inglés, en mayúsculas o minúsculas y con o sin acentos), o una lista, `'{"sea": [3324, 3322]}'`;
`'{"sea_at": [-2.5, 36]}'` es el mar de un punto, y `monitoreo seas` los busca por su nombre (abajo). Los océanos son
lo que queda de ellos fuera de sus mares, y el Mediterráneo entero son varias áreas marinas (una lista). En mar abierto
solo tiene datos la clorofila a de MODIS (`Chl-a`, sensor `Modis`); las demás variables son de tierra, y sus resultados
sobre un mar llevan un aviso. Una región de más de 100 000 km² (un país, un bioma, la mayoría de los mares) es un
[área grande](Conceptos#áreas-grandes): se calcula por defecto en píxeles de 1 a 10 km, nunca más finos que los de los
datos; un `--scale` o `--resolution` dado se usa tal cual. Son dos nombres de la misma opción, el tamaño de los
píxeles en metros: toda orden que la tiene acepta los dos.

Una cuenca de [HydroBASINS](Conceptos#regiones) (HydroSHEDS) es `'{"basin_at": [-3.6, 37.1], "level": 8}'` (la cuenca de ese nivel, de 1, gruesa, a 12, detallada, en un punto) o `'{"basin_id": 2080703400}'` (su HYBAS_ID, o una lista de un nivel); con `"upstream": true`, la cuenca entera aguas arriba de ella (la cuenca y todas las que drenan a ella).

Escribe las opciones enteras (`--csv`, `--temporal`): algunas abreviaturas que antes funcionaban, como `--c` o `--te`,
ahora también podrían ser `--collection` o `--terrain`, y la orden se para con `ambiguous option`.

Un error son dos líneas: qué está mal y la orden que da sus opciones (`see monitoreo series --help`). Cuando a Earth Engine
le falta capacidad, memoria o tiempo para el cálculo, la segunda línea dice cómo pedir menos (sin la corrección
topográfica, un periodo más corto, un píxel mayor o una región más pequeña) o que lo intentes más tarde:

```
ERROR: Earth Engine capacity exceeded
ask for less: the same without --topographic-correction, or a shorter period (--start, --end), or a bigger pixel (--scale, in metres), or a smaller region; or try again in some minutes, as Earth Engine may be busy
```

Una variable con un solo sensor no necesita `--sensor` (`monitoreo series SPEI12`, de SPEIbase; también `NDCI`, `LAI`, `ET` o
`GPP`): el título del resultado dice cuál es. Tampoco si `--collection` da una de sus
colecciones, que es de un solo sensor (`monitoreo trend CF --collection MODIS/061/MYD09GA`, de Modis). Si no, una con varios lo
pide, y los da.

## Buscar variables y áreas

```bash
monitoreo list --sensor Landsat
```

```
ref  variable  sensor   collection  resolution_m  unit        name
3    LSWI      Landsat  LANDSAT     30            [unitless]  Land Surface Water Index
5    NDSI      Landsat  LANDSAT     30            [unitless]  Normalized Difference Snow Index
9    NDWI      Landsat  LANDSAT     30            [unitless]  Normalized Difference Water Index
...
```

`--theme` deja las de un tema (`vegetation`, `water`, `snow`, `fire`, `energy`, `atmosphere`, `climate`, `terrain` o
`ecosystems`). Las capas fijas del relieve son la elevación y la pendiente del DEM de Copernicus y el índice topográfico
de humedad de MERIT Hydro (`TWI`, sensor `MERIT Hydro`, 90 m; ver
[Conceptos](Conceptos#twi-índice-topográfico-de-humedad)); las de los ecosistemas, las ecorregiones y los biomas de
RESOLVE 2017, capas categóricas cuyos valores son códigos de clases (ver
[Conceptos](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas)):

```bash
monitoreo list --theme terrain
monitoreo list --theme ecosystems
```

```
ref  variable   sensor       collection                   resolution_m  unit        name
106  ELEVATION  Copernicus   COPERNICUS/DEM/GLO30_2024_1  30            [m]         Elevation
107  SLOPE      Copernicus   COPERNICUS/DEM/GLO30_2024_1  30            [°]         Slope
148  TWI        MERIT Hydro  MERIT/Hydro/v1_0_1           90            [unitless]  Topographic wetness index

ref  variable   sensor   collection               resolution_m  unit     name
149  ECOREGION  RESOLVE  RESOLVE/ECOREGIONS/2017  1000          [class]  Ecoregion
150  BIOME      RESOLVE  RESOLVE/ECOREGIONS/2017  1000          [class]  Biome
```

`monitoreo classes` da las clases de una capa categórica (`ECOREGION` o `BIOME`; `--sensor` es `RESOLVE` por defecto),
sin Earth Engine: su código (el que va en `classes` o `exclude` de `--where` y en `classes` de `--zones`), su nombre, su
color y, en las ecorregiones, su bioma (`group`, `group_name`). `--text` deja las que tienen esas palabras al principio
de una palabra de su código, nombre o bioma (con o sin tildes: `Iberian` no da las de Siberia), `--limit` da como mucho
ese número y `--lang es`, los nombres de los biomas en español:

```bash
monitoreo classes BIOME --lang es
monitoreo classes ECOREGION --text Iberian
```

```
code  name                                                              colour  group  group_name
792   Iberian conifer forests                                           cd8966  12     Mediterranean Forests, Woodlands & Scrub
793   Iberian sclerophyllous and semi-deciduous forests                 e54c00  12     Mediterranean Forests, Woodlands & Scrub
800   Northwest Iberian montane forests                                 d49e54  12     Mediterranean Forests, Woodlands & Scrub
803   Southeast Iberian shrubs and woodlands                            c63901  12     Mediterranean Forests, Woodlands & Scrub
805   Southwest Iberian Mediterranean sclerophyllous and mixed forests  a80000  12     Mediterranean Forests, Woodlands & Scrub

5 classes | e.g. --where '[{"variable": "ECOREGION", "sensor": "RESOLVE", "classes": [792]}]' or --zones '{"variable": "ECOREGION", "sensor": "RESOLVE"}'
```

```bash
monitoreo info NDSI --sensor Sentinel-2      # fórmula, colección, escala, filtros, notas (JSON)
monitoreo parks "Doñana" --limit 4
monitoreo parks "Doñana" --ramsar
monitoreo units Granada --level 2 --country ESP
```

`parks` también admite un ID de WDPA (`monitoreo parks 555524031`) y dice qué espacio es.

`parks` y `units` buscan en mayúsculas o minúsculas y con o sin tildes (`monitoreo parks donana`). Cuando ningún nombre
contiene el texto (una errata: `monitoreo units Monachill --level 3`), listan los nombres más parecidos y avisan de que son
sugerencias; si tampoco los hay, lo dicen. Una isla entera no suele ser una unidad administrativa: es la región
`{"island_at": [lon, lat]}`, con un punto de la isla (La Gomera: `{"island_at": [-17.23, 28.12]}`). Un sensor Terra o Aqua para una
variable de MODIS es un error que dice que los dos son el sensor `Modis` y da la colección de Aqua
(`--collection MODIS/061/MYD13Q1`).

```
SITE_ID    NAME                       DESIG                                               COUNTRY  ISO3  REP_AREA  VERTICES
68175      Parque Nacional de Doñana  Wetland of International Importance (Ramsar Site)   Spain    ESP   1116      6009
389012     Doñana                     Parque Nacional                                     Spain    ESP   534.2     1336
555722013  Doñana                     Special Areas of Conservation (Habitats Directive)  Spain    ESP   1281      6318
555580771  Doñana                     Special Protection Area (Birds Directive)           Spain    ESP   1283      6318
```

`VERTICES` es el número de vértices del contorno. Un área con muy pocos para su tamaño lleva `True` en la columna
`COARSE_OUTLINE`, que solo sale cuando hay alguna: quizá un contorno aproximado ([Regiones](Conceptos#regiones)).

`monitoreo burnt` busca las áreas quemadas de EFFIS en una región o un país, desde 2000, de mayor a menor, y avisa de los años que no
ha podido buscar. Una región que no es un recuadro (`bbox`) ni un país necesita GDAL para buscar, y usar el perímetro de un incendio, también:
si falta, la orden lo dice antes de empezar. Su
[perímetro oficial](Conceptos#perímetros-oficiales) es `--region '{"effis_id": ID}'`, y el de una activación de
Copernicus EMS, `--region '{"ems": "EMSR375"}'`:

```bash
monitoreo burnt --region '{"wdpa_id": 555546231}' --start 2016-01-01 --min-area 50
monitoreo burnt --country PT --start 2022-01-01 --end 2022-12-31 --min-area 5000
```

`monitoreo seas` busca los océanos y mares por su nombre en inglés, con su MRGID, sin Earth Engine:

```bash
monitoreo seas mediterranean
```

```
MRGID  NAME                               AREA_KM2  BOUNDS
4280   Mediterranean Sea - Eastern Basin  1168342   10.016 30.068 36.216 37.801
4279   Mediterranean Sea - Western Basin  475507    -2.193 35.572 12.424 43.924
```

La clorofila a mensual de MODIS en el mar de Alborán en 2020:

```bash
monitoreo series Chl-a --sensor Modis --region '{"sea": "Alboran Sea"}' --start 2020-01-01 --end 2020-12-31 \
    --step monthly --csv chl_alboran.csv --png chl_alboran.png
```

## Serie temporal

El NDVI mensual de MODIS en el Parque Nacional de Doñana en 2023:

```bash
monitoreo series NDVI --sensor Modis --region '{"wdpa_id": 389012}' --start 2023-01-01 --end 2023-12-31 \
    --step monthly --csv ndvi_donana.csv --png ndvi_donana.png
```

```
region  date        value   n_pixels  n_images
Doñana  2023-01-01  0.4912  9416      2
Doñana  2023-02-01  0.4606  9316      2
...
Doñana  2023-10-01  0.3187  8525      1
Doñana  2023-11-01  0.3703  9325      2
Doñana  2023-12-01  0.457   9453      2

NDVI Modis | 2023-01-01 / 2023-12-31 | monthly mean, spatial mean | scale 250 m | unit [unitless] | CSV ndvi_donana.csv | chart ndvi_donana.png
```

Opciones: `--step` (`daily`, `16-day`, `monthly`, `annual`), `--metric` (en el tiempo: `mean`, `median`, `max`,
`std`, `cv`, `p95`...), `--stat` (sobre la región: `mean`, `median`, `min`, `max`, `std`, `cv` o `pN`; `cv`, el
coeficiente de variación en %, ver [Conceptos](Conceptos#desviación-típica-y-coeficiente-de-variación)), `--scale`
(píxel en metros; por defecto el de los datos, o mayor en regiones grandes: de 1 a 10 km en un
[área grande](Conceptos#áreas-grandes)), `--csv` y `--png`. Sin `--metric` ni `--step`, `mean` y `monthly`, pero una variable con una sola métrica la toma: la
media de SCF y CF, los días de SCD y el día de fusión de SMOD, este con `--step annual` (uno por año). La GPP
y la NPP, con una imagen por año, toman también `--step annual` ([Conceptos](Conceptos#gpp-y-npp-producción-primaria-bruta-y-neta)).

Si el periodo empieza antes de la primera imagen de los datos, o termina después de la última de datos que terminaron,
la orden lo dice en una línea `WARNING:` antes de calcular (un periodo que termina antes de la primera imagen, cae entre
Landsat 5 y Landsat 8 o empieza después de hoy es un error), y la gráfica dice de qué datos salen sus valores, en una
línea *Data: ...* debajo (ver [Conceptos](Conceptos#las-fechas-de-los-datos)). `monitoreo info NDVI --sensor Sentinel-2`
da las fechas de sus imágenes (`data_dates`) y sus datos (`data_source`):

```
WARNING: The images of COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR)) start on 2017-03-28: the period asked for begins on 2016-01-01, so its first 15 months have no data.
```

Con `--doy`, el gráfico tiene una línea por año sobre los días del año:

```bash
monitoreo series NDSI --sensor Modis --region '{"wdpa_id": 389011}' --start 2019-01-01 --end 2024-12-31 --step 16-day --doy --png snow.png
```

Con `--doy` y `--interannual` (la métrica entre años de cada paso del año: `mean`, `median`, `min`, `max`, `std`, `cv`
o `pN`) u `--other-variable` (una segunda variable del catálogo, en el eje derecho; su sensor, `--other-sensor`, por
defecto el de `--sensor`; su colección, `--other-collection`, cuando varias la tienen; su métrica, `--other-metric`, por defecto la única que tenga, o la del eje izquierdo), en cambio, el **perfil estacional**, una línea por variable (ver
[Conceptos](Conceptos#perfil-estacional-de-una-o-dos-variables)). `--ylim` y `--other-ylim` dan el mínimo y el máximo
del eje izquierdo y del derecho cuando los quieras; por defecto, cada eje va del mínimo al máximo de los valores de su
variable. La mediana de los años del NDSI mensual de MODIS (de 0 a 100) y de su NDVI, de 2018 a 2024:

```bash
monitoreo series NDSI --sensor Modis --region '{"wdpa_id": 389011}' --start 2018-01-01 --end 2024-12-31 \
    --step monthly --doy --interannual median --other-variable NDVI --csv ndsi_ndvi.csv --png ndsi_ndvi.png
monitoreo series NDVI --sensor Sentinel-2 --region '{"wdpa_id": 389011}' --start 2018-01-01 --end 2024-12-31 \
    --step monthly --doy --interannual p25 --ylim -0.2 0.8          # el percentil 25 de los años, un solo eje
```

Imprime el perfil, lo que tienen el gráfico y el CSV (una fila por región, variable y paso del año: `part`, `doy`,
`label`, `value` y `n_years`, los años con valor), y después su título con el tamaño del píxel, la unidad y el eje y de
cada variable. Los ejes también se escriben con comas: `--ylim=-1,1`.

Solo los píxeles por encima de 1.500 m (`--where`, también en `image`, `trend` y `compare`; ver
[Conceptos](Conceptos#filtrar-el-área-de-estudio)):

```bash
monitoreo series NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2015-01-01 --end 2024-12-31 \
  --step annual --where '[{"variable": "ELEVATION", "sensor": "Copernicus", "min": 1500}]'
```

Sin las masas de agua ni las zonas urbanas de CORINE Land Cover 2018 (una máscara de usos del suelo, también una
condición de `--where`; `monitoreo landcover` lista los mapas, sus años y los usos, y `monitoreo landcover --map CORINE`
las clases de un mapa en cada uno; ver [Conceptos](Conceptos#máscara-de-usos-del-suelo)):

```bash
monitoreo landcover
monitoreo series NDVI --sensor Sentinel-2 --region '{"wdpa_id": 389011}' --start 2018-01-01 --end 2024-12-31 \
  --step annual --where '[{"landcover": "CORINE", "year": 2018, "exclude": ["water", "built"]}]'
```

Para quedarse solo con algunos usos, `"classes"` en lugar de `"exclude"`: `'[{"landcover": "CORINE", "year": 2018,
"classes": ["trees"]}]'` conserva los píxeles con la mitad o más de árboles. Los dos admiten también los códigos de las
clases del mapa: los árboles de CORINE incluyen el matorral boscoso de transición (324), y `"classes": [312]` conserva solo
el bosque de coníferas.

Solo en los fondos de valle húmedos (el índice topográfico de humedad, una capa fija como la elevación, de 10 o más), y
solo en el bioma mediterráneo de España: una condición sobre una capa categórica (`ECOREGION`, `BIOME`) no lleva `min`
ni `max`, sino `classes`, los códigos de las clases que se guardan, o `exclude`, los de las que se quitan
(`monitoreo classes` los da); un píxel se guarda si las clases guardadas cubren la mitad de él o más:

```bash
monitoreo series NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2015-01-01 --end 2024-12-31 \
  --step annual --where '[{"variable": "TWI", "sensor": "MERIT Hydro", "min": 10}]'
monitoreo series NDVI --sensor Modis --region '{"country": "ESP"}' --start 2015-01-01 --end 2024-12-31 \
  --step annual --where '[{"variable": "BIOME", "sensor": "RESOLVE", "classes": [12]}]'
```

### Cuántas imágenes tiene un periodo

`monitoreo count` da, para cada año (`--step annual`, por defecto), mes o 16 días, las imágenes sobre la región, las
observaciones válidas por píxel tras los filtros y la fracción de la región con datos (ver
[Conceptos](Conceptos#filtros-por-píxel)), para elegir el periodo de una serie o una tendencia. Los meses de
Landsat 5 en el valle de Ordesa en los años noventa:

```bash
monitoreo count NDVI --sensor Landsat --region '{"bbox": [-0.10, 42.64, -0.03, 42.68]}' --start 1990-01-01 \
  --end 1999-12-31 --step monthly --csv meses_landsat5.csv
```

## Mapa en GeoTIFF

La mediana del NDVI de Sentinel-2 del verano de 2023 en un círculo de 1,5 km de radio en Sierra Nevada, a la
resolución de los datos (10 m):

```bash
monitoreo image NDVI --sensor Sentinel-2 --region '{"point": [-3.42, 37.13], "buffer": 1500}' \
    --start 2023-06-01 --end 2023-08-31 --out ndvi_verano.tif
```

```
ndvi_verano.tif: NDVI Sentinel-2 | 2023-06-01 / 2023-08-31 (median) | 300 x 301 pixels of 10 m | 19 images | p1-p99 <mín> to <máx> [unitless]
```

Opciones: `--metric` (`median` por defecto), `--temporal` y `--interannual` (la métrica de cada año y después entre
años, ver [Conceptos](Conceptos#mapas-agregación-en-el-tiempo)), `--resolution` (píxel en metros; por defecto el de
los datos, de 1 a 10 km en un [área grande](Conceptos#áreas-grandes)), `--out` y `--rgb` (abajo), y los colores de su
vista previa, su README y su estilo de QGIS (`p1-p99` en la línea que se imprime), `--percentiles`, `--vmin` y `--vmax`
([Los colores de los mapas](#los-colores-de-los-mapas)). Es `download_image` de
[Python](Python#7-descargar-un-mapa-en-geotiff): para regiones pequeñas; las grandes, mejor exportadas a Google Drive.
La rejilla va en la zona UTM del centro de la región o, si la región abarca más de 40°
de longitud, en EPSG:6933, de igual área (ver
[Conceptos](Conceptos#proyección-de-los-cálculos)).

Las capas fijas no llevan `--start` ni `--end`: el índice topográfico de humedad en el parque, y los biomas de una
provincia. El GeoTIFF de una capa categórica (`ECOREGION`, `BIOME`) tiene en su banda los **códigos de las clases** (en
píxeles más del doble de grandes que su píxel de 1 km, la clase mayoritaria), y la línea que se imprime dice cuántas
clases hay en el fichero y las diez primeras; su README y sus metadatos (`classes`) dan el nombre de cada código:

```bash
monitoreo image TWI --sensor "MERIT Hydro" --region '{"wdpa_id": 389011}' --out twi.tif
monitoreo image BIOME --sensor RESOLVE --region '{"admin2": 141938}' --out biomas.tif
```

```
biomas.tif: <nombre> | <ancho> x <alto> pixels of 1000 m | <n> classes: 12 Mediterranean Forests, Woodlands & Scrub; ...
```

**Color verdadero.** `--rgb FICHERO` escribe el color verdadero de las mismas imágenes y píxeles: un GeoTIFF con las
bandas `red`, `green` y `blue` (reflectancia de superficie en float32, NoData −9999), con la misma métrica (ver
[Conceptos](Conceptos#color-verdadero-rgb-de-las-imágenes)). Con `--out` también, se escriben los dos ficheros en la
misma rejilla (primero el mapa); con `--rgb` sin `--out`, solo el color verdadero, y sin `--out` ni `--rgb` la orden
se detiene antes de conectar con Earth Engine:

```bash
monitoreo image NDVI --sensor Sentinel-2 --region '{"point": [-3.42, 37.13], "buffer": 1500}' \
    --start 2023-06-01 --end 2023-08-31 --out ndvi_verano.tif --rgb ndvi_verano_rgb.tif
```

Tras la línea del mapa sale la del color verdadero, con el rango de su reflectancia (el menor percentil 2 y el mayor
percentil 98 de las tres bandas; con `--rgb` sin `--out`, los de `--percentiles`):

```
<fichero>: <nombre>, true colour | <ancho> x <alto> pixels of <m> m | <n> images | bands red, green, blue | reflectance <mín> to <máx> (p2-p98)
```

Es `download_rgb` de [Python](Python#color-verdadero-de-las-imágenes). Solo lo tienen las variables de Sentinel-2 y
Landsat y la frecuencia de nubes de MODIS (`"rgb": true` en `monitoreo info VARIABLE --sensor S`), con `--metric`
`median`, `mean`, `min`, `max` o `pN`; las demás terminan con una línea `ERROR:` que dice por qué, antes de calcular
nada (ver [Problemas frecuentes](Problemas-frecuentes#datos)).

## Animación (timelapse)

Un GIF (o, con ffmpeg, un MP4; sin él, el GIF) de un fotograma por segundo (`--fps`) con un fotograma por año, mes, 16 días o día con imágenes (`--step`), cada uno con su
fecha, los mismos colores en todos (del menor de los percentiles 1 al mayor de los percentiles 99 de los
fotogramas, `--percentiles`; con `--vmin` y `--vmax`, ese rango) y su README (ver
[Conceptos](Conceptos#animaciones-timelapses)). Con `--own-colours`, cada fotograma con sus propios colores (entre los
percentiles de sus propios valores; su rango, en la columna `colours` de la tabla de fotogramas):

```bash
monitoreo timelapse NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2001-01-01 --end 2024-12-31 \
  --out ndvi.gif
monitoreo timelapse NDSI --sensor Sentinel-2 --region '{"wdpa_id": 389011}' --start 2019-01-01 --end 2024-12-31 \
  --step monthly --fps 2 --out ndsi.mp4
monitoreo timelapse NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2001-01-01 --end 2024-12-31 \
  --own-colours --out ndvi_colores_propios.gif
```

## Figura de un mapa

Para un informe o un artículo (PNG, PDF o SVG; ver [Conceptos](Conceptos#figuras-de-los-mapas)):

```bash
monitoreo figure NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2023-06-01 --end 2023-08-31 --out ndvi.pdf
```

Earth Engine tarda entre unos segundos y varios minutos en dibujar el mapa: una línea dice que lo está haciendo.

## Los colores de los mapas

La rampa de colores de `image`, `figure` y `timelapse` se estira entre los percentiles 1 y 99 de los valores del mapa
en la región (en una animación, del menor al mayor de los de todos los fotogramas, una sola rampa; ver
[Conceptos](Conceptos#colores-de-los-mapas)), y la línea que se imprime dice el rango y cómo se calculó. `--percentiles
BAJO ALTO` da otros, y `--vmin` y `--vmax`, los valores del primer y del último color (con uno solo, el otro extremo
sale de su percentil); `--own-colours`, cada fotograma de `timelapse` con su propia rampa:

```bash
monitoreo figure NDVI --sensor Sentinel-2 --region '{"wdpa_id": 389011}' --start 2023-06-01 --end 2023-08-31 \
  --percentiles 2 98 --out ndvi_p2_p98.png
monitoreo image SCF --sensor Modis --region '{"wdpa_id": 389011}' --start 2021-10-01 --end 2022-05-31 \
  --metric mean --vmin 0 --vmax 100 --out scf.tif      # la SCF en toda su escala, de 0 a 100 %
```

## Estadísticas de un mapa por polígono

`monitoreo stats` da los estadísticos del mapa de una variable (con las mismas opciones que `image`) en cada polígono
de la región: `--stats`, separados por comas, cualquiera de `mean`, `median`, `min`, `max`, `std`, `cv` (coeficiente
de variación, en %) y `pN`; por defecto `mean,std,cv,min,p5,p50,p95,max` (con `--zones`, también `p25` y `p75`).
También de las capas fijas, sin fechas:

```bash
# cuánto cambia de un año a otro la precipitación anual (CV entre años, en %), en el parque
monitoreo stats PRECIP --sensor TerraClimate --region '{"wdpa_id": 389011}' --start 2001-01-01 --end 2020-12-31 \
    --metric sum --temporal annual --interannual cv --stats mean,median,p90
monitoreo stats ELEVATION --sensor Copernicus --region '{"wdpa_id": 389011}'
monitoreo stats TWI --sensor "MERIT Hydro" --region '{"wdpa_id": 389011}'
```

Una capa categórica (`ECOREGION`, `BIOME`) tiene códigos de clases, no cantidades: su estadístico es la **clase
mayoritaria** (`--stats mode`, por defecto, y `count`, los píxeles), con su código y su nombre (`mode_label`); cualquier
otro da un error que dice que se use `monitoreo areas` para la superficie de cada clase:

```bash
monitoreo stats BIOME --sensor RESOLVE --region '{"wdpa_id": 389011}'
```

Es `region_stats` de [Python](Python#6-estadísticas-de-un-mapa-por-polígono).

## Superficie por clase

Las hectáreas y el % de cada clase sobre cada polígono (ver [Conceptos](Conceptos#superficie-por-clase)):

```bash
monitoreo areas --region '{"wdpa_id": 389011}' --landcover CORINE --year 2018 --csv corine.csv --png corine.png
monitoreo areas --region '{"wdpa_id": 389011}' --landcover CORINE --year 2006 --other-year 2018 --png sankey.png
monitoreo areas ELEVATION --sensor Copernicus --region '{"wdpa_id": 389011}' --breaks 1500,2000,2500,3000
monitoreo areas NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2001-01-01 --end 2024-12-31 --trend
monitoreo areas ECOREGION --sensor RESOLVE --region '{"wdpa_id": 389011}' --csv ecorregiones.csv --png ecorregiones.png
monitoreo areas NDWI --sensor Sentinel-2 --region '{"bbox": [-4.23, 36.84, -4.14, 36.93]}' --start 2018-01-01 \
  --end 2026-12-31 --season 09-01 09-30 --breaks 0 --step annual --csv agua.csv --png agua.png
```

La última es en el tiempo: con `--breaks` y `--step` (`annual`, `monthly` o `16-day`), las hectáreas de cada clase en cada
paso, aquí el agua de un embalse cada septiembre, y su primer paso, el menor, el mayor y el último, con la tendencia si son 10 años o más (ver
[Conceptos](Conceptos#superficie-por-clase-en-el-tiempo)). Sin `--step`, las de todo el periodo. `--step` con un mapa de usos del
suelo o una capa categórica es un error. Una línea bajo la tabla dice por
qué un paso no tiene hectáreas («2012: no images in the season; --landsat7-fill may fill it»).

Los cortes se separan con comas (`--breaks 0,0.05,0.1`) o con espacios (`--breaks 0 0.05 0.1`), no de las dos formas a la vez.
Con comas decimales, con punto y coma y entre comillas (`--breaks "0;0,05;0,1"`).

El corte 0 del NDWI es para agua abierta. Para los cultivos inundados, usa el LSWI en las semanas de la inundación (mira
[la inundación de los arrozales](Conceptos#la-inundación-de-los-arrozales)).

Con `--trend`, una línea debajo de la tabla dice cuántas hectáreas daría solo el azar (el 5 % de las analizadas con `--alpha 0.05`,
la mitad en cada sentido). `--fdr 0.1`, en vez de `--alpha`, toma las tendencias significativas con esa tasa de falsos descubrimientos,
y la línea dice cuántas de sus hectáreas se espera que sean falsas (ver [Conceptos](Conceptos#hectáreas-esperadas-por-azar-en-la-tendencia)).

Con una capa categórica (`ECOREGION` o `BIOME`, sensor `RESOLVE`) y sin `--breaks` ni `--trend`, sus propias clases con
superficie en la región, cada una con su color en el gráfico: las ecorregiones con su bioma (`group_label` en la tabla;
`group` y `group_label` en el CSV). `--breaks` o `--trend` con ella dan un error: sus clases son las suyas.

## Gradientes: franjas de altitud y perfiles

Ver [Conceptos](Conceptos#gradientes-franjas-de-altitud-y-perfiles).

```bash
monitoreo stats NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2023-06-01 --end 2023-08-31 \
  --stats p25,p50,p75 --zones '{"variable": "ELEVATION", "sensor": "Copernicus", "breaks": [1500, 2000, 2500, 3000]}' \
  --csv bands.csv --png bands.png
monitoreo transect LST --sensor Modis --line '[[-3.60, 37.15], [-3.45, 37.10], [-3.39, 37.06]]' \
  --start 2023-07-01 --end 2023-08-31 --png profile.png
```

Las franjas también pueden ser las del índice topográfico de humedad
(`--zones '{"variable": "TWI", "sensor": "MERIT Hydro", "breaks": [8, 12]}'`) o, sin `breaks`, las **clases de una capa
categórica**: el NDVI de cada bioma de España, una fila por bioma con píxeles en cada polígono (`zone`, su código, y
`zone_label`, su código y nombre; con `"classes"`, solo esas). Una capa categórica como variable da la clase mayoritaria
de cada zona, sin gráfico. `transect` no admite una capa categórica (la media de códigos de clases no es una clase):

```bash
monitoreo stats NDVI --sensor Modis --region '{"country": "ESP"}' --start 2023-06-01 --end 2023-08-31 \
  --stats p25,p50,p75 --zones '{"variable": "BIOME", "sensor": "RESOLVE"}' --csv biomas.csv --png biomas.png
```

O los **usos generales de un mapa de usos del suelo** de un año (`monitoreo landcover` los lista; con
`"classes"`, solo esos). Las zonas sin píxeles (fuera de la región, o quitadas por `--where` o por los filtros de píxeles) no
están en la tabla: una línea debajo dice cuántas y cuáles. Las franjas de `breaks` sin píxeles sí están en el CSV y en `--json`:

```bash
monitoreo stats LST --sensor Modis --region '{"bbox": [-3.75, 37.05, -3.5, 37.3]}' --start 2021-06-01 --end 2021-08-31 \
  --zones '{"landcover": "CORINE", "year": 2018, "classes": ["built", "cropland"]}' --csv usos.csv --png usos.png
```

## Tendencias y comparación de periodos

La tendencia de la temperatura de superficie media anual de Doñana de 2005 a 2024:

```bash
monitoreo trend LST --sensor Modis --region '{"wdpa_id": 389012}' --start 2005-01-01 --end 2024-12-31
```

```
region  key  label  n   tau      z       p_value  significant  slope   intercept
Doñana  all  year   20  0.06316  0.3893  0.697    False        0.0252  32.92

LST Modis | 2005-01-01 / 2024-12-31 | trends of the annual mean, spatial mean | scale 1000 m | slope in [ºC] / year
```

+0,025 ºC por año, pero no significativa (p = 0,70). Por meses, con gráfica:

```bash
monitoreo trend NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2005-01-01 --end 2024-12-31 \
    --step monthly --csv tendencias.csv --png tendencias.png
```

La tabla da también `p_ar1`, el valor p corregido si cada año depende del anterior (MK-AR1), y `phi`, cuánto depende; un aviso dice
qué tendencias dejan de ser significativas. `--test mk-ar1` (también en `areas --trend`) hace de esa corrección el test.
`--test hamed-rao` y `--test tfpw` (columnas `n_ratio` o `r1`) dan más tendencias falsas con pocos años (ver [Conceptos](Conceptos#valores-anuales-autocorrelacionados-mk-ar1-hamed-rao-y-tfpw)).

Con el paso anual, da también la tendencia con la otra métrica de cada año, la mediana si pediste la media o al revés (`slope_other`, `p_other`), y un
aviso si cambia el signo o la significación. `--no-check-metric` no la calcula; `--check-metric` la calcula también con el clima y los datos dados por su ID (ver [Conceptos](Conceptos#depende-la-tendencia-de-la-métrica-de-cada-año)).

Con 20 años con datos o más, la tabla dice además si la tendencia cambia dentro del periodo, p. ej. una subida que se paró hace años:
`change_year`, y la pendiente y su valor p hasta entonces y desde entonces (`slope_since`, `p_since`), con un aviso en palabras (ver [Conceptos](Conceptos#cambia-la-tendencia-dentro-del-periodo)).

En una marisma, `--tide m2` (también en `series`, con `--step annual`) quita el ciclo de la marea de los valores anuales de
Sentinel-2 o Landsat, si las imágenes lo muestran, y dice qué ha hecho (ver [Conceptos](Conceptos#mareas)). Aquí, las marismas de Santoña:

```bash
monitoreo trend WAVI --sensor Sentinel-2 --region '{"wdpa_id": 555523129}' --start 2017-07-01 --end 2026-09-30 --season 07-01 09-30 \
    --where '[{"landcover": "CORINE", "year": 2018, "classes": [421, 423]}]' --tide m2 --csv marisma.csv
```

¿Depende la tendencia de la altitud, o del uso del suelo? Con `--zones` (como en `monitoreo stats`), una tendencia por zona y una
segunda tabla con la tendencia de la diferencia de cada año entre cada par, también en `fusion_differences.csv` (ver
[Conceptos](Conceptos#tendencias-por-zonas-depende-la-tendencia-de-la-altitud)):

```bash
monitoreo trend SMOD --sensor Modis --region '{"wdpa_id": 196014}' --start 2000-10-01 --end 2026-06-30 --season 10-01 06-30 \
    --metric melt --zones '{"variable": "ELEVATION", "sensor": "Copernicus", "breaks": [2000, 2400]}' --csv fusion.csv
```

`monitoreo anomalies` da las [anomalías estandarizadas](Conceptos#anomalías-estandarizadas) de cada paso y sus
episodios. Muestra los últimos 10 pasos de cada región, con su z y su p_value, también cuando no hay ningún episodio; todos
van al `--csv`:

```bash
monitoreo anomalies NDVI --sensor Modis --region '{"wdpa_id": 555700945}' --start 2001-01-01 --end 2024-12-31 --step annual --season 06-01 09-30 --reference 2001-01-01 2015-12-31 --csv anomalias.csv
```

Comparar 2020-2024 con 2005-2009, mes a mes:

```bash
monitoreo compare NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2005-01-01 --end 2009-12-31 \
    --other-start 2020-01-01 --other-end 2024-12-31 --step monthly --csv comparacion.csv --png comparacion.png
```

Lo mismo en cada píxel, como GeoTIFF: `trend-map` (bandas slope, tau, z, p_value, intercept y n; `--part 7` con
`--step monthly` para julio, `--alpha 0.05` para quedarse solo con los píxeles significativos, o `--fdr 0.1` con los
significativos a una tasa de falsos descubrimientos de 0,1 sobre los píxeles de la región; `--min-years 12` para los años con
datos que necesita cada píxel, 8 por defecto en un periodo largo: ver
[Conceptos](Conceptos#tasa-de-falsos-descubrimientos-de-los-mapas-de-tendencia)) y `compare-map` (bandas
difference, reference y other; con `--z`, la anomalía estandarizada del otro periodo frente a los años de la
referencia, y con `--z --fdr 0.05` solo los píxeles cuya diferencia es significativa a esa tasa de falsos
descubrimientos, a partir de la banda p_value de una prueba t de Student; con `--z --detrend`, frente a la recta de
los años de referencia en vez de su media: ver
[Conceptos](Conceptos#comparación-de-dos-periodos)). Si ningún píxel es significativo, el comando escribe el fichero,
avisa y da el q (o la p) más pequeño que dejaría alguno: ver
[Conceptos](Conceptos#cuando-ningún-píxel-es-significativo). Todo lo que escribe un GeoTIFF necesita GDAL, y sin él lo
dice antes de calcular:

```bash
monitoreo trend-map NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2001-01-01 --end 2024-12-31 \
    --season 06-01 09-30 --alpha 0.05 --out ndvi_tendencia.tif
monitoreo compare-map NDVI --sensor Modis --region '{"wdpa_id": 389011}' --start 2005-01-01 --end 2009-12-31 \
    --other-start 2020-01-01 --other-end 2024-12-31 --out ndvi_diferencia.tif
# la media de los totales anuales de cada periodo, y su diferencia
monitoreo compare-map ET --sensor Modis --region '{"effis_id": 55350}' --start 2016-01-01 --end 2020-12-31 \
    --other-start 2022-01-01 --other-end 2025-12-31 --step annual --metric sum --out et_diferencia.tif
```

`compare` y `compare-map` admiten también cada periodo en una sola opción, como la referencia de `anomalies`:
`--reference` (en vez de `--start` y `--end`) y `--other` (en vez de `--other-start` y `--other-end`), con dos fechas o dos
años: `--reference 2005 2009 --other 2020 2024`, y `--other 2024 2024` para un solo año.

`compare-map` admite `--step annual` como `compare`: la métrica de cada año y después la media de los años (lo mismo que
`--temporal annual`). Los pasos `monthly` y `16-day` dan en `compare` una fila por cada parte del año, que un solo mapa no
puede tener: el error dice qué poner en su lugar (`--temporal monthly`, o una `--season`).

Todas las órdenes con fechas aceptan `--season MM-DD MM-DD`: solo esos días de cada año (p. ej. `06-01 09-30`, el
verano, o `12-01 02-28`, un invierno que cruza el año nuevo).

## Severidad de un incendio

El incendio de agosto de 2023 en el Parque Nacional del Teide, con el dNBR de Sentinel-2: un periodo antes del incendio
(`--start`, `--end`) y otro después (`--other-start`, `--other-end`), ver
[Conceptos](Conceptos#severidad-de-incendios-dnbr):

```bash
monitoreo burn --region '{"wdpa_id": 389013}' --start 2023-05-15 --end 2023-08-14 \
    --other-start 2023-09-15 --other-end 2023-11-30 --csv severidad.csv
```

```
region    class  label                    dnbr_min  dnbr_max  ha       no_data_ha  no_data_percent
El Teide  -2     Enhanced regrowth, high            -0.25     3.0      1.4         0.0
El Teide  -1     Enhanced regrowth, low   -0.25     -0.1      602.9    1.4         0.0
El Teide  0      Unburned                 -0.1      0.1       17416.7  1.4         0.0
El Teide  1      Low severity             0.1       0.27      422.6    1.4         0.0
El Teide  2      Moderate-low severity    0.27      0.44      307.6    1.4         0.0
El Teide  3      Moderate-high severity   0.44      0.66      73.0     1.4         0.0
El Teide  4      High severity            0.66                0.1      1.4         0.0

El Teide: burned area (dNBR >= 0.1) 803.3 ha
El Teide: without data 1.4 ha of 18,827.2 ha (less than 0.1%)

Burn severity (dNBR, USGS) Sentinel-2 (median) | before 2023-05-15 / 2023-08-14, after 2023-09-15 / 2023-11-30 | pixels of 20 m | CSV severidad.csv | README severidad.README.txt
```

`no_data_ha` y `no_data_percent` son las hectáreas de la región sin datos en alguno de los dos periodos, las mismas en todas sus
filas, y la línea `without data` las resume. Las hectáreas de las clases son solo las del resto: desde el 5 % sin datos sale un
aviso ([Conceptos](Conceptos#severidad-de-incendios-dnbr)).

`--season MM-DD MM-DD` toma solo esos días de cada año en los dos periodos, y `--water qa` el agua marcada en cada
imagen en lugar del agua permanente.

Las hectáreas de cada clase del USGS y la superficie quemada (dNBR ≥ 0,1) de cada región, como en el
[paquete de Python](Python#severidad-de-un-incendio). Con `--out severidad.tif`, también el GeoTIFF, con las bandas
`dnbr`, `severity` (clase −2 a 4), `nbr_before` y `nbr_after`. Con `--index RBR`, el Relativized Burn Ratio, continuo y
sin clases (ver [Conceptos](Conceptos#rbr-relativized-burn-ratio)): su media, mediana, percentiles 10 y 90, mínimo,
máximo y hectáreas con datos, y un GeoTIFF con las bandas `rbr`, `dnbr`, `nbr_before` y `nbr_after`:

```bash
monitoreo burn --region '{"wdpa_id": 389013}' --start 2023-05-15 --end 2023-08-14 \
    --other-start 2023-09-15 --other-end 2023-11-30 --index RBR --out rbr.tif
```

Con `--index RdNBR`, el dNBR relativo de Miller y Thode (2007), con las clases de severidad del artículo (ver
[Conceptos](Conceptos#rdnbr-dnbr-relativo-miller-y-thode-2007)): las hectáreas de cada clase (`class` 0 a 3, `label`,
`rdnbr_min`, `rdnbr_max`, `ha`), la superficie que cambió (*changed area*, RdNBR ≥ 0,069) de cada región, las
estadísticas del RdNBR (media, mediana, percentiles 10 y 90, mínimo, máximo y hectáreas con datos), el CSV de las
clases y un GeoTIFF con las bandas `rdnbr`, `severity` (clase 0 a 3), `dnbr`, `nbr_before` y `nbr_after`. Sus clases
se calibraron un año después del incendio: da un periodo después de alrededor de un año tras el incendio, en la misma
época del año que el periodo antes:

```bash
monitoreo burn --region '{"wdpa_id": 389013}' --start 2023-05-15 --end 2023-08-14 \
    --other-start 2024-05-15 --other-end 2024-08-14 --index RdNBR --csv rdnbr.csv --out rdnbr.tif
```

El RdNBR se calcula también con MODIS (`--sensor Modis`, 500 m, solo con `--index RdNBR`): la reflectancia de
superficie diaria de Terra (`MODIS/061/MOD09GA`, desde 2000, la de por defecto) o, con
`--collection MODIS/061/MYD09GA`, de Aqua (desde julio de 2002). Sus clases son aproximadas (un píxel de 500 m mezcla
tierra quemada y sin quemar), para incendios grandes:

```bash
monitoreo burn --region '{"wdpa_id": 389013}' --start 2023-05-15 --end 2023-08-14 \
    --other-start 2024-05-15 --other-end 2024-08-14 --index RdNBR --sensor Modis --collection MODIS/061/MYD09GA
```

Opciones: `--index` (`dNBR` por defecto, `RBR` o `RdNBR`), `--sensor` (`Sentinel-2`, 20 m desde 2017, por defecto;
`Landsat`, 30 m desde 1984, para incendios más antiguos; `Modis`, 500 m desde 2000, solo con
`--index RdNBR`), `--collection` (solo con `--index RdNBR` y `--sensor Modis`: `MODIS/061/MOD09GA`, Terra, por
defecto, o `MODIS/061/MYD09GA`, Aqua), `--metric` (`median` por defecto), `--resolution` (píxel en metros), `--where`
(solo los píxeles que cumplen unas condiciones, calculadas sobre el periodo antes del incendio; ver
[Conceptos](Conceptos#filtrar-el-área-de-estudio)), `--csv` y `--out`.

Con `--perimeter`, también el **perímetro de la superficie quemada** en un fichero de polígonos (`.gpkg`, `.geojson`
o `.shp`), con sus hectáreas en pantalla, para usarlo como región de otro análisis (ver
[Conceptos](Conceptos#perímetro-de-la-superficie-quemada)). `--burned-min` es el valor del índice desde el que un
píxel está quemado (por defecto, dNBR 0,1 o RdNBR 0,069; obligatorio con `--index RBR`) y `--min-ha`, el parche quemado
y la isla sin quemar más pequeños (1 ha por defecto):

```bash
monitoreo burn --region '{"wdpa_id": 389013}' --start 2023-05-15 --end 2023-08-14 \
    --other-start 2023-09-15 --other-end 2023-11-30 --perimeter perimetro.gpkg --min-ha 2
monitoreo series NDVI --sensor Sentinel-2 --region '{"file": "perimetro.gpkg", "name_field": "region"}' \
    --start 2023-09-01 --end 2025-08-31
```

En una región grande, `--largest` o `--seed LON LAT` (un punto en el incendio) dejan en el perímetro solo la mancha
del incendio, y `--offset-region` resta del dNBR la mediana del dNBR de terreno sin quemar cerca del incendio, antes de
las clases, el RBR y el RdNBR (ver [Conceptos](Conceptos#offset-del-dnbr)):

```bash
monitoreo burn --sensor Landsat --region '{"bbox": [-3.60, 36.88, -3.36, 37.06]}' --start 2005-06-01 \
    --end 2005-09-15 --other-start 2005-10-01 --other-end 2005-11-30 --perimeter lanjaron.gpkg \
    --seed -3.486 36.977 --offset-region '{"file": "anillo.geojson"}'
```

## Recuperación tras una perturbación

`monitoreo recovery` mide cuánto cambió una variable con una perturbación y cómo se recupera (Marcos et al., 2023), en
el área afectada y, con un control, en la diferencia afectada − control; `monitoreo recovery-map`, en cada píxel; y
`monitoreo ring` escribe el anillo de control alrededor del área afectada (ver
[Conceptos](Conceptos#recuperación-tras-una-perturbación)). El incendio de Lanjarón de 2005, con su perímetro como
región y su anillo de control:

```bash
monitoreo recovery NDVI --sensor Landsat --region '{"file": "lanjaron_2005.gpkg"}' --start 1995-01-01 \
    --end 2025-12-31 --event 2005-09-22 --reference-years 10 --ring --csv recuperacion.csv --png recuperacion.png
monitoreo ring --region '{"file": "lanjaron_2005.gpkg"}' --out lanjaron_control.gpkg
monitoreo recovery-map NDVI --sensor Landsat --region '{"file": "lanjaron_2005.gpkg"}' --start 1999-01-01 \
    --end 2025-12-31 --event 2005-09-22 --season 07-01 09-30 --out recuperacion.tif
```

Sin `--ring`, el control es otro polígono de la región (`--affected` y `--control`, sus nombres), y varias parejas van
en `--pairs`. `--ring-gap`, `--ring-width`, `--ring-exclude`, `--ring-within` y `--ring-match` cambian el anillo, que
también da `monitoreo series --ring`. `--ring-exclude effis` deja fuera las demás áreas quemadas de EFFIS del anillo, cuando
la región es una de ellas (`{"effis_id": 55350}`), o da sus ID: `--ring-exclude '{"effis_id": [203085]}'` (ver
[Conceptos](Conceptos#el-anillo-de-control)). `recovery` y `recovery-map` toman también datos de Earth Engine por su ID
(`--collection`, `--band`..., ver abajo). `--direction decrease` (o `increase`) da la dirección del cambio cuando se
conoce, en lugar de la del primer año tras el evento, que un invierno con nieve puede invertir (ver
[Conceptos](Conceptos#recuperación-tras-una-perturbación)).

## El cambio de cada píxel (LandTrendr)

`monitoreo breaks-map` cartografía cuándo y cuánto cambió cada píxel, con LandTrendr, a partir de un valor por año de la
temporada que le des (ver [Conceptos](Conceptos#el-mayor-cambio-de-cada-píxel-landtrendr)). Las pérdidas bruscas
de contenido de agua de un bosque, de tres años como mucho:

```bash
monitoreo breaks-map LSWI --sensor Landsat --region '{"file": "bosque.gpkg"}' --start 1985-01-01 --end 2025-12-31 \
    --season 07-01 08-31 --min-magnitude 0.05 --max-duration 3 --out cambios.tif
```

Escribe las hectáreas, los años con más (como `2011-2013` donde las imágenes tienen un hueco) y los cambios bruscos
aparte de los graduales. `--sort fastest` (el más rápido) o `newest` (el último) toma otro cambio de los píxeles con
varios, `--change-years 2012 2020` solo los que empiezan en esos años, y `--direction increase` las ganancias. Un año como
`≤ 1986` solo tiene cambios que salen del primer año con datos: nadie vio su inicio, y un aviso lo dice cuando son más
del 20 % de la superficie con cambio (ver [Conceptos](Conceptos#el-mayor-cambio-de-cada-píxel-landtrendr)).

## Otros datos de Earth Engine, por su ID

`series`, `image`, `trend` y `compare` calculan también cualquier imagen o colección de imágenes de Earth Engine por su
ID, en lugar de una variable del catálogo (ver [Conceptos](Conceptos#datos-de-earth-engine-por-su-id)): sin `VARIABLE`
ni `--sensor`, con `--collection ID` (imágenes con fechas) o, en `image`, `--image ID` (una imagen fija, o una colección
de teselas sin fechas), y `--band` (una banda, o varias separadas por comas con `--band-reducer`, abajo); si hace falta,
`--band-scale`, `--band-offset` y `--unit` (en UDUNITS), y en `image` con `--image` y una banda, `--terrain slope` o
`aspect` (en grados: su unidad es `degree`, así que no indiques `--unit`, o indica `--unit degree`). `stats`, `areas`,
`figure` y `transect` también los admiten. O una variable con `--sensor`, o un ID con `--band` (`--collection` o
`--image`, no los dos): si no, la orden se para antes de Earth Engine, con una línea `error:` que dice qué
falta; también con un ID dado como `VARIABLE`, aunque lleve `--sensor` (`monitoreo info ID` dice que se use
`monitoreo asset ID`), y con unas bandas que no se pueden combinar (varias sin `--band-reducer`, `--band-reducer` con
una sola, una banda repetida o `--terrain` con varias), con las mismas palabras que en Python. Los errores en los datos
(un ID que esta cuenta no puede leer, una imagen o una colección de teselas sin fechas dada con `--collection`, una
unidad que no está en UDUNITS) terminan con una línea `ERROR:`; cuando los datos se tienen que dar como imagen, añade
cómo (en `image`, `--image ID` en lugar de `--collection`; en `series`, `trend` y `compare`,
`monitoreo image --image ID --band B`, que da su GeoTIFF).

Primero, qué es el ID: `monitoreo asset` imprime `describe_asset` en JSON (si es una imagen o una colección, y por tanto
`--collection` o `--image`, sus bandas con su unidad, escala y píxel, sus fechas, su licencia y cómo citarlo). Lee los
metadatos en Earth Engine, sin calcular, con la cuenta compartida o con tu proyecto, como las órdenes que calculan:

```bash
monitoreo asset IDAHO_EPSCOR/TERRACLIMATE
```

La precipitación anual de TerraClimate (la suma de la precipitación de los 12 meses de cada año: su unidad es `mm
month-1`, y la de la suma, `mm`) y su tendencia, en el Parque Nacional de Sierra Nevada:

```bash
monitoreo series --collection IDAHO_EPSCOR/TERRACLIMATE --band pr --unit "mm month-1" \
    --region '{"wdpa_id": 389011}' --start 1991-01-01 --end 2020-12-31 --step annual --metric sum \
    --csv precipitacion.csv --png precipitacion.png
monitoreo trend --collection IDAHO_EPSCOR/TERRACLIMATE --band pr --unit "mm month-1" \
    --region '{"wdpa_id": 389011}' --start 1991-01-01 --end 2020-12-31 --metric sum
```

La temperatura media anual de WorldClim (1960-1990), una imagen fija guardada en décimas de grado, en GeoTIFF:

```bash
monitoreo image --image WORLDCLIM/V1/BIO --band bio01 --band-scale 0.1 --unit degC \
    --region '{"wdpa_id": 389011}' --out bio01.tif
```

**Varias bandas en un valor.** Con varias bandas en `--band`, separadas por comas, `--band-reducer sum` o `mean` las
combina en un valor en cada píxel: su suma o su media (ver [Conceptos](Conceptos#varias-bandas-su-suma-o-su-media)).
Cada banda se multiplica por `--band-scale` y se le suma `--band-offset`, y después se combinan, solo en los píxeles con
datos en todas ellas y sobre los píxeles de la primera; con una colección, solo cuentan sus imágenes con todas las
bandas. `--unit` es la de cada banda, y por tanto la de su suma o su media: una suma de bandas no pasa de una tasa a un
total (la métrica `sum` en el tiempo sí). La evapotranspiración potencial de TerraClimate, la real (`aet`) más el déficit
hídrico climático (`def`), guardadas en décimas de mm, y su total de cada año (la métrica `sum`, en mm); y la media de la
temperatura máxima del mes más cálido y la mínima del más frío de WorldClim:

```bash
monitoreo series --collection IDAHO_EPSCOR/TERRACLIMATE --band aet,def --band-reducer sum --band-scale 0.1 \
    --unit "mm month-1" --region '{"wdpa_id": 389011}' --start 1991-01-01 --end 2020-12-31 --step annual --metric sum
monitoreo stats --image WORLDCLIM/V1/BIO --band bio05,bio06 --band-reducer mean --band-scale 0.1 --unit degC \
    --region '{"wdpa_id": 389011}'
```

Los resultados nombran el reductor y las bandas (*IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*), sus ficheros también
(`TERRACLIMATE_sum_aet_def`; con más de tres bandas, el reductor, cuántas y la primera y la última, como `sum12_jan-dec`),
y su README dice *the sum of the bands aet and def on each pixel; values × 0.1 + 0 (each band, before the sum)*.
`--band aet,def` sin `--band-reducer` se para antes de Earth Engine:

```
monitoreo series: error: IDAHO_EPSCOR/TERRACLIMATE: give band_reducer, 'sum' or 'mean', to combine its 2 bands (aet, def) into one value on each pixel
```

**Catálogo de la comunidad de GEE.** `monitoreo community` lista sus conjuntos de datos de la copia de su índice que
trae el paquete, sin Earth Engine ([Conceptos](Conceptos#catálogo-de-la-comunidad-de-gee)): sin `--theme`, `--text`
ni `--kind`, una tabla de sus temas, con cuántos conjuntos de datos tiene cada uno (`--lang es`, sus nombres en
español); con ellos, una tabla con el ID, el tipo y el título de cada conjunto de datos de ese tema (su nombre en inglés
o en español, o parte de él), con esas palabras en su título, ID, proveedor o etiquetas, o de ese tipo (`--kind image` o
`image_collection`). Todos, o como mucho `--limit`:

```bash
monitoreo community --lang es
monitoreo community --theme "Elevación y batimetría"
monitoreo community --text fabdem
```

```
id                                    type              title
projects/sat-io/open-datasets/FABDEM  image_collection  FABDEM (Forest And Buildings removed Copernicus 30m DEM)
```

FABDEM es una colección de teselas sin fechas (lo dice `monitoreo asset projects/sat-io/open-datasets/FABDEM`): va en
`--image`. La elevación del suelo (sin árboles ni edificios) y su pendiente, en un círculo de 1,5 km:

```bash
monitoreo image --image projects/sat-io/open-datasets/FABDEM --band b1 --unit m \
    --region '{"point": [-3.42, 37.13], "buffer": 1500}' --out fabdem.tif
monitoreo image --image projects/sat-io/open-datasets/FABDEM --band b1 --terrain slope \
    --region '{"point": [-3.42, 37.13], "buffer": 1500}' --out fabdem_pendiente.tif
```

La pendiente está en grados (unidad `degree`), sea cual sea la unidad de la banda: sin `--unit`, o con `--unit degree`;
`--unit m` da un error.

`monitoreo list --theme community` (o `earth_engine`) no tiene variables del catálogo: dice qué órdenes y opciones
calculan esos datos (`monitoreo community`, `monitoreo asset`, `--collection`, `--image`, `--band` y
`--band-reducer`).

`--rgb` y `burn` son solo para las variables del catálogo (en `burn`, `--collection` solo elige la de MODIS del
RdNBR: Terra o Aqua). Los errores (un ID que esta cuenta no puede leer, una imagen
dada con `--collection`, sin `--band`, varias bandas sin `--band-reducer`, una unidad que no está en UDUNITS) se explican en
[Problemas frecuentes](Problemas-frecuentes#datos).


Busca en el catálogo de datos de Earth Engine por palabras en inglés, fechas y zona, sin Earth Engine (ver [Conceptos](Conceptos#buscar-en-el-catálogo-de-datos-de-earth-engine)).
`--bbox` es oeste, sur, este y norte en grados: cuatro números, o `--bbox=W,S,E,N` con comas:

```bash
monitoreo datasets soil moisture --start 2020-01-01 --bbox -3.6 36.9 -2.6 37.3 --limit 5
```

## Descargar variables con una receta

Con una receta YAML (ver [Python](Python#12-varias-variables-para-un-modelo-recetas)) y el área de estudio, como
fichero vectorial o como región:

```bash
monitoreo download receta.yaml --area zona.gpkg --out variables --dry-run     # solo el plan
monitoreo download receta.yaml --area zona.gpkg --out variables               # descarga
monitoreo download receta.yaml --area '{"wdpa_id": 389011}' --out variables --only study
```

Opciones: `--layer` (capa del fichero), `--only study|ecoregion`, `--overwrite`, `--drive` (todo vía Google Drive),
`--drive-dir` (carpeta local de Google Drive), `--no-wait` (no esperar a las exportaciones: se importan al repetir la
orden), `--tile` y `--workers`.

## Parámetros de un análisis

Cada orden que escribe ficheros escribe junto a ellos los parámetros de su análisis, `<fichero>.parameters.json`, el
JSON que leen todas las herramientas ([Conceptos](Conceptos#parámetros-de-un-análisis)). `monitoreo parameters` dice
qué se puede aplicar, sin calcular; `monitoreo run` lo vuelve a calcular (edita el fichero para cambiar uno):

```bash
monitoreo parameters ndvi.parameters.json            # el análisis y sus parámetros; lo que no se puede aplicar, como avisos
monitoreo run ndvi.parameters.json --out ndvi_otra   # ndvi_otra.csv, ndvi_otra.png...
```

## Tablas en JSON (`--json`)

Las órdenes que escriben tablas (`list`, `classes`, `parks`, `units`, `seas`, `burnt`, `datasets`, `community`,
`landcover`, `projects`, `series`, `count`, `trend`, `compare`, `stats`, `areas`, `transect`, `timelapse`, `anomalies`,
`recovery`, `burn` y `run`) admiten `--json`: sus tablas salen por la salida estándar en JSON, `{"rows": [...]}` (y
las demás tablas de la orden por su nombre: `episodes` de `anomalies`, `classes` y `stats` de `burn`, `maps` y
`classes` de `landcover`, `pre_fit`, `gaps`, `placebo`, `ring` y `control_change` de `recovery`), cada fila con las columnas de la tabla y los valores tal como se calculan (sin redondear;
NaN como `null`), y el resto de lo que dice la orden (notas, ficheros escritos, avisos) va a la salida de errores. Para
usarlas en un script o con `jq`:

```bash
monitoreo series NDVI --sensor Sentinel-2 --region '{"wdpa_id": 555513}' --start 2020-01-01 --end 2020-12-31 --json | jq '.rows[] | [.date, .value]'
monitoreo anomalies NDVI --sensor Modis --region '{"wdpa_id": 555513}' --start 2010-01-01 --end 2024-12-31 --json > anomalias.json
```

Las órdenes que escriben ficheros (`image`, `trend-map`, `compare-map`, `figure`, `recovery-map` y `ring`) también
admiten `--json`: `{"files": [...]}`, cada fichero escrito con lo que es, su README, sus parámetros, su rango, sus
avisos y sus referencias; y las órdenes con tablas añaden a su JSON los ficheros que escriben. `anomalies --json` tiene
además `episode_maps`, los argumentos del mapa de cada episodio con `compare-map --z` (y sin `--json` escribe la orden
`compare-map` completa del negativo más fuerte y la del positivo más fuerte, los de mayor intensidad, y avisa si otro tiene
un paso más extremo).

```bash
monitoreo image NDVI --sensor Sentinel-2 --region '{"wdpa_id": 555513}' --start 2023-06-01 --end 2023-08-31 --out ndvi.tif --json | jq -r '.files[0].readme'
```

Los errores de los argumentos (una región que no lo es, una fecha, una métrica, un estadístico de la región, una
variable o un sensor que no está en el catálogo, un periodo de referencia de las anomalías demasiado corto...) paran la
orden antes de conectar con Earth Engine, con su mensaje.

## Corrección topográfica (Landsat)

En montaña, `--topographic-correction` corrige la reflectancia de las imágenes de Landsat del efecto del relieve antes
de calcular la variable, para comparar las solanas y las umbrías como si estuvieran igual de iluminadas (ver
[Corrección topográfica](Conceptos#corrección-topográfica): cuándo usarla). Funciona con las órdenes que calculan una
variable (`series`, `image`, `stats`, `figure`, `timelapse`, `transect`, `trend`, `compare`, `areas`, `burn`); no con
Sentinel-2, que ya viene corregido. El NDVI de Landsat del verano de 2021 en el Mulhacén, con las caras norte y sur
igual de iluminadas:

```bash
monitoreo image NDVI --sensor Landsat --region '{"bbox": [-3.40, 37.03, -3.25, 37.10]}' --start 2021-07-01 \
    --end 2021-09-30 --metric median --out ndvi_mulhacen.tif --topographic-correction
```

## Filtros por píxel

Las nubes, el agua, la nieve y los aerosoles de cada imagen se quitan por defecto (ver
[Filtros por píxel](Conceptos#filtros-por-píxel)). `--no-clouds`, `--no-water`, `--no-snow` y `--no-aerosols` los
conservan, en las órdenes que calculan una variable del catálogo (no los datos por su ID). Un filtro que quita lo que
mide la variable da un aviso (el de nieve con el NDSI); el de agua ya está desactivado con el NDWI, la Chl-a, el NDCI y el
WAVI, y `--water qa` lo activa.
`--water qa|permanent|off` elige qué agua quita el filtro de agua: la marcada en cada imagen (`qa`, por defecto), el
agua permanente del JRC Global Surface Water (`permanent`, la de `burn` por defecto), que conserva la ceniza oscura de
un área quemada que las marcas confunden con agua, o ninguna (`off`, como `--no-water`); ver
[Filtros por píxel](Conceptos#filtros-por-píxel). El NDSI del Parque Nacional de Sierra Nevada, con su nieve:

```bash
monitoreo series NDSI --sensor Sentinel-2 --region '{"wdpa_id": 389011}' --start 2023-01-01 --end 2023-06-30 \
    --step monthly --no-snow
```

## Nieve por su NDSI (Sentinel-2 y Landsat)

`--snow-ndsi 0.4`, con el filtro de nieve activado, quita además de cada imagen los píxeles cuyo NDSI (verde, SWIR1)
es 0,4 o más: los restos de nieve que no marca la banda de calidad, que disparan la desviación típica o el mínimo de un
índice de humedad en montaña (ver [Filtros por píxel](Conceptos#filtros-por-píxel)). Funciona con las mismas órdenes que
`--topographic-correction`, con las variables de Sentinel-2 y Landsat, y no con las que miden agua (el agua libre
también tiene un NDSI alto). La desviación típica del NDMI (`LSWI`) de junio a septiembre de 2021 en el Mulhacén, sin
los restos de nieve de junio:

```bash
monitoreo image LSWI --sensor Sentinel-2 --region '{"bbox": [-3.40, 37.03, -3.25, 37.10]}' --start 2021-06-01 \
    --end 2021-09-30 --metric std --out ndmi_sd_mulhacen.tif --snow-ndsi 0.4
```

## NDWI y LSWI diarios de MODIS: el ángulo cenital de visión

El NDWI y el LSWI de MODIS son los de la reflectancia de 8 días (`MOD09A1`); con `--collection MODIS/061/MOD09GA`
(Terra) o `MODIS/061/MYD09GA` (Aqua), los de la reflectancia diaria, con los filtros de su banda `state_1km` y solo los
píxeles vistos con un ángulo cenital de visión de 40° o menos (ver
[NDWI y LSWI diarios de MODIS](Conceptos#ndwi-y-lswi-diarios-de-modis)). `--view-zenith 30` se queda con los vistos a
30° o menos; `--view-zenith off`, con todos los píxeles de la franja. El RdNBR de MODIS (`burn`) y la frecuencia de
nubes `CF` de MODIS, que usan las mismas imágenes diarias, también lo aplican (40° por defecto). El NDWI diario de Terra en las marismas de Doñana
en el otoño de 2023, sin el filtro de agua, que quitaría los píxeles inundados:

```bash
monitoreo series NDWI --sensor Modis --collection MODIS/061/MOD09GA --region '{"bbox": [-6.45, 36.85, -6.15, 37.10]}' \
    --start 2023-09-01 --end 2023-12-31 --step daily --view-zenith 30 --no-water
```

## Otras órdenes

```bash
monitoreo projects              # tus proyectos de Google Cloud registrados en Earth Engine
monitoreo about                 # descripción y agradecimientos
monitoreo mcp                   # servidor MCP (ver la página MCP)
monitoreo assistant             # asistente de IA, en su ventana (ver la página Asistente)
monitoreo --version             # la versión y la fecha en que se publicó: 0.3.41 (released 2026-11-13)
```

Una opción mal escrita da un error con la más parecida (`perhaps --region instead of --regoin?`), y una variable
que no está en el catálogo, las más cercanas, por su nombre en inglés o en español (`monitoreo info Clorofila` sugiere
`Chl-a`). La salida se puede cortar con `| head`: la orden termina sin error en pantalla (código de salida 141, el de las
órdenes de la terminal).

Las órdenes que calculan avisan al terminar cuando Earth Engine ha puesto el proyecto en modo restringido (con la
cuenta compartida, cómo usar tu proyecto; ver [Conceptos](Conceptos#eecu-y-research-eecus)). MonitorEO no muestra los
EECU gastados: su cuenta no era la de Earth Engine.
