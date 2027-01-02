*[English version](Python-package)*

# Python

El paquete `monitoreo` es la base de todas las herramientas: el plugin de QGIS, el servidor MCP y el paquete de R
llaman a sus funciones. Todas están en `monitoreo.services`, devuelven diccionarios y listas de Python (fáciles de
pasar a pandas) y pueden escribir CSV, PNG y GeoTIFF.

Las opciones comunes (regiones, periodos, métricas,
filtros) se explican en [Conceptos](Conceptos).

Los ejemplos de esta página son reales y usan el **Parque Nacional de Sierra Nevada** (ID de WDPA 389011).

## Instalación

Con [Miniforge](https://github.com/conda-forge/miniforge) (conda solo con conda-forge; el canal `defaults` de
Anaconda exige licencia a organizaciones grandes):

```bash
curl -O https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/main/environment.yml
conda env create -f environment.yml
conda activate monitoreo
```

El entorno `monitoreo` trae Python 3.12, Earth Engine, GDAL (para leer capas vectoriales y escribir GeoTIFF),
matplotlib (gráficas), el servidor MCP y el paquete `monitoreo` de GitHub.

O con pip, en cualquier Python 3.9 o posterior (sin GDAL, las regiones desde ficheros no funcionan):

```bash
pip install "monitoreo[mcp,plot] @ https://github.com/monitoreo-obsnev/monitoreo/archive/refs/heads/main.zip"
```

Si nunca has usado una terminal ni conda, la [instalación paso a paso](MCP#paso-3-python-miniforge) explica cómo
instalar Miniforge y el entorno en Windows y macOS.

**Tu cuenta de Earth Engine**, solo si vas a usarla (sin ella, `mo.init(shared=True)` calcula con la cuenta compartida
de MonitorEO): una vez por ordenador, en una terminal con el entorno activado,

```bash
earthengine authenticate
```

(o `rgee::ee_Initialize()` si ya usas rgee). Se abre el navegador para iniciar sesión con tu cuenta de Google. Las
credenciales se guardan en `~/.config/earthengine/credentials` y valen también para la línea de comandos, el MCP, R y
QGIS. Cómo crear la cuenta y elegir tu proyecto: [Cuenta de Earth Engine](Cuenta-de-Earth-Engine).

Comprueba que todo va bien:

```bash
monitoreo parks "Sierra Nevada"
```

Debe listar las áreas protegidas con ese nombre y su ID de WDPA, calculadas con la cuenta compartida; con tu cuenta,
`monitoreo --project mi-proyecto-ee parks "Sierra Nevada"`.

**Actualizar**: repite la instalación con pip añadiendo `--force-reinstall`. `monitoreo --version` (o
`monitoreo.__version__`) da la versión instalada.

## 1. Conectar con Earth Engine

```python
from monitoreo import services as mo

mo.init(shared=True)          # la cuenta compartida de MonitorEO
# mo.init('mi-proyecto-ee')   # o tu cuenta y tu proyecto (o mo.init() con EE_PROJECT)

p = mo.own_projects()  # tus proyectos de Google Cloud registrados en Earth Engine (tras earthengine authenticate)
# {'account': 'tu@correo', 'projects': [{'project': 'ee-tunombre', 'name': None, 'registration': 'noncommercial'}],
#  'register': 'https://code.earthengine.google.com/register'}
```

Sin proyecto ni `shared=True`, `mo.init()` no conecta y pide un proyecto: la cuenta compartida es solo para MonitorEO y
sus usuarios, no para otras aplicaciones hechas con el paquete
([condiciones de uso](Conceptos#condiciones-de-uso-de-la-cuenta-compartida)). Las herramientas de MonitorEO (QGIS, el
asistente, R, la línea de comandos y el servidor MCP) siguen usándola cuando no tienen proyecto.

Con la cuenta compartida tienes tus **research EECUs**: 100 EECU-h al mes, solo para investigación; cuando se acaban,
`init()` no conecta con la cuenta compartida hasta el mes siguiente, y el error lo dice
([Conceptos](Conceptos#eecu-y-research-eecus)). MonitorEO no muestra los EECU gastados. Cuando Earth Engine pone el
proyecto en modo restringido, `mo.quota_warning()` da el aviso.

`mo.own_projects(known=())` lista los proyectos de Google Cloud de la cuenta de `earthengine authenticate` registrados
en Earth Engine (`registration`: `noncommercial` o `commercial`), para dar uno a `mo.init()`; `known`, otros que
comprobar. Google no deja listar todos tus proyectos, así que da los que encuentra (el de `EE_PROJECT` o `earthengine
set_project`, los de la CLI de Google Cloud, el `ee-<usuario>` que crea el registro de Earth Engine, los de BigQuery y,
si uno de ellos tiene activada la API Resource Manager, todos), cada uno comprobado en Earth Engine sin calcular: si no
está el tuyo, dalo igualmente. `register` es dónde registrar uno
([Cuenta de Earth Engine](Cuenta-de-Earth-Engine#3-tu-proyecto-en-monitoreo)).

## 2. Elegir la variable

Una variable con un solo sensor (`SPEI12`, de SPEIbase) no necesita `sensor`, ni una con su colección
(`variable='CF', collection='MODIS/061/MYD09GA'`, de Modis); el título del resultado lo dice.

```python
mo.list_variables(sensor='Sentinel-2', text='NDVI')
```

```python
[{'ref': 27, 'variable': 'NDVI', 'sensor': 'Sentinel-2', 'collection': 'COPERNICUS/S2_SR_HARMONIZED',
  'name': 'Normalized Difference Vegetation Index', 'theme': 'Vegetation', 'group': 'Carbon (Primary Production)',
  'resolution_m': 10, 'dates': '28/03/2017-now', 'unit': '[unitless]', 'rgb': True}]
```

`mo.list_variables()` da las 82 entradas del catálogo (cada variable con cada sensor, con el NBR), y
`mo.list_variables(theme='ecosystems')` las de un tema. `mo.describe_variable('NDSI', 'Sentinel-2')` da su fórmula
(`N(B3, B11)`), escala, filtros por píxel que se le aplican y qué filtros quitarían su señal (`'measures':
['snow']`: con el NDSI hay que dejar la nieve, `quality={'snow': False}`). En las dos, `rgb` dice si las imágenes de
la variable tienen [color verdadero](#color-verdadero-de-las-imágenes), como `mo.has_rgb('NDVI', 'Modis')` (`False`).
Las capas categóricas (las ecorregiones y los biomas, `ECOREGION` y `BIOME` de `RESOLVE`) tienen `categorical` y
`n_classes`; `describe_variable` da sus clases (hasta 50; si son más, `classes_note` dice que se listen con
`list_classes`):

```python
mo.list_classes('BIOME', lang='es')[11]
# {'code': 12, 'name': 'Bosques, bosques abiertos y matorrales mediterráneos', 'colour': 'fe0000'}
mo.list_classes('ECOREGION', 'RESOLVE', text='Iberian')     # por palabras de su nombre, con su bioma (5)
# [{'code': 792, 'name': 'Iberian conifer forests', 'colour': 'cd8966', 'group': 12,
#   'group_name': 'Mediterranean Forests, Woodlands & Scrub'}, ...]
```

`list_classes` no usa Earth Engine: lee la tabla de clases del paquete (ver
[Conceptos](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas)).

## 3. Elegir la región

```python
mo.find_protected_areas('Sierra Nevada')
```

```python
[{'SITE_ID': 555722086, 'NAME': 'Sierra Nevada', 'DESIG': 'Special Areas of Conservation (Habitats Directive)', ...},
 ...
 {'SITE_ID': 389011, 'NAME': 'Sierra Nevada', 'DESIG': 'Parque Nacional', 'IUCN_CAT': 'II', 'ISO3': 'ESP',
  'COUNTRY': 'Spain', 'REP_AREA': 858.83, 'STATUS_YR': 1999, ...},
 {'SITE_ID': 349467, 'NAME': 'Sierra Nevada', 'DESIG': 'Parque Natural', ...}, ...]
```

La región del parque nacional es `{'wdpa_id': 389011}`. Otras formas de dar la región (ecorregiones, biomas,
rectángulos, puntos, GeoJSON, ficheros): [Conceptos](Conceptos#regiones).

```python
sn = {'wdpa_id': 389011}
zonas = {'file': 'zonas.gpkg', 'name_field': 'nombre'}          # una serie por polígono
punto = {'point': [-3.42, 37.13], 'buffer': 1500}               # círculo de 1,5 km de radio
bioma = {'biome_at': [-3.3, 37.1]}                              # el bioma de RESOLVE de un punto (o {'biome_id': 12})
mediterraneo_es = {'biome_id': 12, 'within': {'country': 'ESP'}}   # solo su parte dentro de otra región
```

Un bioma entero abarca continentes: dalo dentro de otra región (`within`, que vale con cualquier región) o calcula con
MODIS o el clima y un paso anual. Para los píxeles de un bioma en un país, mejor el país con una condición de `where`
sobre las clases de `BIOME` (abajo) o las zonas de `BIOME`
([Conceptos](Conceptos#biomas), [within](Conceptos#una-región-dentro-de-otra-within)).

Los [océanos y mares](Conceptos#océanos-y-mares) son las 101 áreas marinas de la Organización Hidrográfica
Internacional (OHI, *Limits of Oceans and Seas*), de Marine Regions, las mismas en todas las herramientas. `find_seas`
las busca por su nombre en inglés, en mayúsculas o minúsculas y con o sin acentos, sin Earth Engine:

```python
mo.find_seas('alboran')
```

```python
[{'MRGID': 3324, 'NAME': 'Alboran Sea', 'AREA_KM2': 54482, 'BOUNDS': [-5.354, 35.071, -1.188, 36.842]}]
```

```python
alboran = {'sea': 3324}                                # o {'sea': 'Alboran Sea'}: su MRGID o su nombre
mar = {'sea_at': [-2.5, 36]}                           # el mar de un punto
dos = {'sea': [3324, 3322]}                            # una lista: una serie por mar
chl = mo.time_series(alboran, 'Chl-a', 'Modis', '2020-01-01', '2020-12-31', step='monthly')
```

Los océanos son lo que queda de ellos fuera de sus mares: el North Atlantic Ocean no tiene ni el mar del Norte ni el
Mediterráneo, y el Mediterráneo entero son varias áreas marinas, una lista (Alboran Sea 3324, Balearic (Iberian Sea)
3322, Ligurian Sea 3363, Tyrrhenian Sea 3386, Adriatic Sea 3314, Ionian Sea 3351, Aegean Sea 3315, Mediterranean Sea -
Western Basin 4279 y Mediterranean Sea - Eastern Basin 4280). En mar abierto solo tiene datos la clorofila a de MODIS
(`Chl-a`, `Modis`: el L3SMI de Aqua y Terra, 4,6 km); las demás variables son de tierra (Sentinel-2 y Landsat solo ven
las aguas costeras), y sus resultados sobre un mar llevan un aviso (`warnings`). Los resultados sobre un mar citan
Marine Regions (Flanders Marine Institute 2024, CC BY 4.0, https://doi.org/10.14284/699).

Una región de más de 100 000 km² (un país, un bioma, la mayoría de los mares) es un
[área grande](Conceptos#áreas-grandes): sus series, tendencias, comparaciones, estadísticas, áreas por clase y mapas
para descargar se calculan por defecto en píxeles de 1 a 10 km, nunca más finos que los de los datos; un `scale` o
`resolution` dado se usa tal cual.

### Solo una parte de la región

`where` deja solo los píxeles cuyas variables cumplen unas condiciones, en todas las funciones con región
([Conceptos](Conceptos#filtrar-el-área-de-estudio)):

```python
arriba = [{'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 1500}]
mo.time_series(sn, 'NDVI', 'Modis', '2015-01-01', '2024-12-31', step='annual', where=arriba)
humedos = [{'variable': 'TWI', 'sensor': 'MERIT Hydro', 'min': 10}]               # los fondos de valle húmedos
```

Una condición sobre una capa categórica (`ECOREGION` o `BIOME` de `RESOLVE`) deja los píxeles de unas clases
(`classes`) o los quita (`exclude`), por sus códigos (`list_classes`), en lugar de `min` y `max`. Un píxel se queda si
las clases que se dejan cubren la mitad de él o más:

```python
mediterraneo = [{'variable': 'BIOME', 'sensor': 'RESOLVE', 'classes': [12]}]
mo.map_layer({'country': 'ESP'}, 'NDVI', 'Modis', '2023-06-01', '2023-08-31', where=mediterraneo)
```

Una condición también puede quitar algunos usos del suelo, o dejar solo algunos, según un mapa de usos de un año (`mo.landcover_maps()` lista
los mapas, sus años y las clases de cada mapa en cada uso; [Conceptos](Conceptos#máscara-de-usos-del-suelo)):

```python
sin_agua = [{'landcover': 'CORINE', 'year': 2018, 'exclude': ['water', 'built']}]
mo.time_series(sn, 'NDVI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='annual', where=sin_agua)
solo_arboles = [{'landcover': 'CORINE', 'year': 2018, 'classes': ['trees']}]  # los píxeles con la mitad o más
solo_coniferas = [{'landcover': 'CORINE', 'year': 2018, 'classes': [312]}]  # una clase del mapa, por su código
```

## 4. Serie temporal

La media mensual del NDVI de Sentinel-2 en el parque, de 2022 a 2023, con CSV y gráfica:

```python
ts = mo.time_series(sn, 'NDVI', 'Sentinel-2', '2022-01-01', '2023-12-31', step='monthly',
                    metric='mean', stat='mean', csv='ndvi_sierra_nevada.csv', chart='ndvi_sierra_nevada.png')
ts['rows'][:2]
```

```python
[{'region': 'Sierra Nevada', 'date': '2022-01-01', 'value': 0.3537, 'n_pixels': 346520, 'n_images': 30},
 {'region': 'Sierra Nevada', 'date': '2022-02-01', 'value': 0.4036, 'n_pixels': 298880, 'n_images': 29}]
```

`ts` también trae `title`, `unit`, `scale` (el píxel usado: 50 m, porque el parque es grande; ver
[Conceptos](Conceptos#del-montón-de-imágenes-a-un-número-métrica-y-estadístico)), `csv` y `chart`:

![Serie mensual del NDVI de Sentinel-2 en el Parque Nacional de Sierra Nevada, 2022-2023](images/ndvi_sierra_nevada.png)

`ts` dice también de qué datos salen sus valores, `data_source` (la línea *Data: ...* bajo la gráfica), y, si el periodo
empieza antes de la primera imagen de los datos o termina después de la última de datos que terminaron, `warnings`, que
llegan también como avisos de Python (`monitoreo.coverage.DataDatesWarning`); los de una condición de `where` empiezan
por «where, the condition on ...», y un periodo que termina antes de la primera imagen, cae entre Landsat 5 y Landsat 8
o empieza después de hoy es un error, antes de Earth Engine (ver [Conceptos](Conceptos#las-fechas-de-los-datos)):

```python
ts = mo.time_series(sn, 'NDVI', 'Sentinel-2', '2016-01-01', '2026-12-31', step='annual')
# DataDatesWarning: The images of COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR)) start on
# 2017-03-28: the period asked for begins on 2016-01-01, so its first 15 months have no data.
ts['data_source']   # 'COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))'
ts['warnings']      # el mismo texto, en una lista
mo.describe_variable('NDVI', 'Sentinel-2')['data_dates']   # {'start': '2017-03-28', 'end': None}: sigue
```

Una variable de Landsat sin armonizar (el NDSI, por ejemplo, o cualquiera con `quality={'harmonize': False}`) cuyos
valores salen de Landsat 5 o 7 y de Landsat 8 o 9 tiene también un aviso, `monitoreo.coverage.LandsatSensorsWarning`
(un `DataDatesWarning`): parte de un cambio puede venir del cambio de sensor (ver
[Conceptos](Conceptos#filtros-por-píxel), Landsat 5 y 7 armonizados).

Con pandas:

```python
import pandas as pd
df = pd.DataFrame(ts['rows'])
df['date'] = pd.to_datetime(df['date'])
df.pivot(index='date', columns='region', values='value')      # una columna por región
```

Variantes:

```python
mo.time_series(sn, 'LST', 'Modis', '2010-01-01', '2023-12-31', step='annual', metric='max')   # máximo anual
mo.time_series(sn, 'NDVI', 'Landsat', '1985-01-01', '2023-12-31', step='annual',
               season=['06-01', '09-30'])                                           # solo los veranos
mo.time_series(sn, 'NDSI', 'Modis', '2022-10-01', '2023-06-30', step='16-day',
               quality={'snow': False})                                             # la nieve no se quita
mo.time_series(sn, 'SCF', 'Landsat', '1990-10-01', '2023-05-31', step='annual',
               season=['10-01', '05-31'])                      # frecuencia de nieve de cada temporada (con la media)
mo.time_series(sn, 'SCD', 'Modis', '2000-10-01', '2023-05-31', step='annual', metric='days',
               season=['10-01', '05-31'])                      # días de nieve de cada temporada (con la métrica days)
mo.time_series(sn, 'SMOD', 'Sentinel-2', '2017-01-01', '2023-12-31', step='annual',
               metric='melt')                                  # día de deshielo de cada año (con la métrica melt)
mo.time_series(punto, 'NDVI', 'Sentinel-2', '2023-01-01', '2023-12-31', step='daily')  # cada imagen
mo.time_series({'wdpa_id': 555523129}, 'WAVI', 'Sentinel-2', '2017-07-01', '2026-09-30', step='annual',
               season=('07-01', '09-30'), tide='m2')  # una marisma, sin el ciclo de la marea (ver Conceptos, Mareas)
```

### Por los días del año

Una línea por año sobre los días del año, para comparar los años (ver
[Conceptos](Conceptos#una-línea-por-año-sobre-los-días-del-año)):

```python
mo.time_series({'wdpa_id': 389011}, 'NDSI', 'Modis', '2019-01-01', '2024-12-31', step='16-day', doy=True,
               chart='snow.png')
```

O el **perfil estacional**, una línea por variable: con `interannual`, la métrica entre años de cada paso del año
(`mean`, `median`, `min`, `max`, `std`, `cv` o `pN`), y con `other_variable` (y `other_sensor`, por defecto el de `other_collection` o el único que tenga; si no, `sensor`),
una segunda variable del catálogo en el eje derecho (ver
[Conceptos](Conceptos#perfil-estacional-de-una-o-dos-variables)). La mediana de los años del NDSI y el NDVI mensuales
de Sentinel-2 de 2018 a 2024, cada eje del mínimo al máximo de su variable (lo que se usa por defecto):

```python
pr = mo.time_series(sn, 'NDSI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='monthly', doy=True,
                    interannual='median', other_variable='NDVI',
                    quality={'snow': 'auto'},          # la nieve se queda en el NDSI, que la mide, no en el NDVI
                    csv='ndsi_ndvi.csv', chart='ndsi_ndvi.png')
pr['variables']                 # ['NDSI Sentinel-2', 'NDVI Sentinel-2']: el eje izquierdo y el derecho
pr['ylim'], pr['other_ylim']    # (None, None): cada eje según los valores de su variable
pd.DataFrame(pr['profile']).pivot(index=['doy', 'label'], columns='variable', values='value')  # una columna cada una
```

`pr['profile']` es lo que muestran el gráfico y el CSV: una fila por región, variable y paso del año, con `region`,
`variable`, `part` (el mes `1`-`12`, el periodo de 16 días `0`, `1`..., o el día `MM-DD`), `doy` (dónde se dibuja),
`label` (`Jan`...), `value` y `n_years` (los años con valor). `pr` trae también `units` y `scales` (de cada variable,
por su nombre), `ylabel` y `other_ylabel`, `ylim` y `other_ylim` (los ejes dados; `None`: según los datos),
`interannual`, y `rows`, los valores de cada año de las dos variables, cada uno con su `variable`. Los ejes se fijan
con `ylim=(0, 0.8)` y `other_ylim=(-0.2, 1)`; con una sola variable (`interannual` sin `other_variable`), hay un solo
eje.

### Cuántas imágenes tiene un periodo

`image_count` da, para cada año (o mes, 16 días o día), las imágenes y las observaciones válidas de una variable en la
región después de los filtros por píxel, para elegir un periodo antes de analizarlo
([Conceptos](Conceptos#filtros-por-píxel)):

```python
c = mo.image_count(sn, 'NDVI', 'Landsat', '1985-01-01', '2000-12-31', season=['06-01', '09-30'], csv='imagenes.csv')
c['summary']   # por polígono: pasos, imágenes, pasos sin datos, observaciones mínimas y medianas, cobertura mínima
```

## 5. Mapa

La mediana del NDVI del verano de 2023, como teselas de Earth Engine y una vista previa en PNG:

```python
capa = mo.map_layer(sn, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', metric='median',
                    thumbnail='ndvi_verano_2023.png')
capa['url']       # 'https://earthengine.googleapis.com/v1/projects/.../maps/.../tiles/{z}/{x}/{y}'
capa['min'], capa['max'], capa['bounds']   # rampa (percentiles 1 y 99) y extensión [oeste, sur, este, norte]
capa['stretch']['text']   # cómo se estiró la rampa: 'stretched between the percentiles 1 and 99 of ...'
```

![Mediana del NDVI de Sentinel-2 del verano de 2023 en el Parque Nacional de Sierra Nevada](images/ndvi_verano_2023.png)

La rampa de colores es la de MonitorEO para el NDVI: del marrón (suelo desnudo o roca, NDVI cercano a 0) al
verde oscuro (vegetación densa), con azul solo por debajo de 0 (agua o nieve, casi siempre).

La elevación, la pendiente, el índice topográfico de humedad y las variables de WorldClim son capas fijas, sin fechas:
van sin periodo ni métrica, p. ej. `mo.map_layer(sn, 'SLOPE', 'Copernicus')` o `mo.map_layer(sn, 'TWI', 'MERIT Hydro')`
(ver [Conceptos](Conceptos#elevation-y-slope-elevación-y-pendiente) y
[TWI](Conceptos#twi-índice-topográfico-de-humedad)).

Las ecorregiones y los biomas (`ECOREGION` y `BIOME`, sensor `RESOLVE`) son capas fijas categóricas: sus valores son
códigos de clases. Su mapa tiene el color de cada clase y, en lugar de la rampa (`min`, `max` y `palette` son `None`),
la leyenda de las clases de la región ([Conceptos](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas)):

```python
b = mo.map_layer({'country': 'ESP'}, 'BIOME', 'RESOLVE')
b['classes']   # [..., {'value': 12, 'label': '12 Mediterranean Forests, Woodlands & Scrub', 'color': '#fe0000'}, ...]
```

La URL vale unas horas en cualquier visor de teselas XYZ. Con folium:

```python
import folium
m = folium.Map(location=[37.07, -3.1], zoom_start=10)
folium.TileLayer(capa['url'], attr='Google Earth Engine', name=capa['name']).add_to(m)
m
```

Para trabajar con la imagen de Earth Engine (geemap, más cálculos con `ee`), `composite_image` la devuelve con la
región:

```python
imagen, regiones = mo.composite_image(sn, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', metric='median')
# imagen es un ee.Image con la banda 'value'
```

Agregaciones entre años (ver [Conceptos](Conceptos#mapas-agregación-en-el-tiempo)):

```python
mo.map_layer(sn, 'LST', 'Modis', '2014-01-01', '2023-12-31', metric='max', temporal='annual', interannual='median')
```

### Los colores del mapa

La rampa de colores se estira entre los percentiles 1 y 99 de los valores del mapa en la región, y `stretch` dice cómo
(ver [Conceptos](Conceptos#colores-de-los-mapas)). `percentiles` da otros (dos números, 0 ≤ bajo < alto ≤ 100: si no, un
`ValueError` antes de calcular nada) y `vmin` y `vmax`, los valores del primer y del último color (con uno solo, el otro
extremo sale de su percentil). Lo toman `map_layer`, `map_figure`, `thumbnail`, `trend_map`, `compare_map`,
`download_image`, `download_trend`, `download_comparison`, `timelapse`, `rgb_map` y `download_rgb` (2 y 98 por defecto)
y las funciones de `monitoreo.notebook`:

```python
capa = mo.map_layer(sn, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', percentiles=[2, 98])
capa['stretch']   # {'method': 'percentiles', 'percentiles': [2, 98], 'text': 'stretched between the percentiles 2
                  #  and 98 of the values of the map over the region'}
# la frecuencia de nieve en toda su escala, de 0 a 100 %
mo.map_layer(sn, 'SCF', 'Modis', '2021-10-01', '2022-05-31', metric='mean', vmin=0, vmax=100)
```

La pendiente y la z de `trend_map` y la diferencia de `compare_map` y `download_comparison` son simétricas en torno a 0,
hasta el mayor de sus dos percentiles en valor absoluto (con un solo extremo dado, el otro es su simétrico); la tau (de
−1 a 1), el p-valor (de 0 a 0,1) y las capas de clases tienen colores fijos.

### Color verdadero de las imágenes

`rgb_map` toma los mismos argumentos que `map_layer` y da el color verdadero de las mismas imágenes y píxeles: su
reflectancia de superficie roja, verde y azul, con la misma métrica, con las tres bandas estiradas juntas entre el menor
percentil 2 y el mayor percentil 98 de las bandas en la región (o `vmin` y `vmax`). Ayuda a leer el mapa de un índice:
zonas quemadas, suelo desnudo, nieve, agua o nubes que dejaron los filtros (ver
[Conceptos](Conceptos#color-verdadero-rgb-de-las-imágenes)).

```python
rgb = mo.rgb_map(sn, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', metric='median',
                 thumbnail='rgb_verano_2023.png')
rgb['bands'], rgb['min'], rgb['max']   # ['red', 'green', 'blue'] y el rango de reflectancia de las tres bandas
```

Con folium, añade su `TileLayer` antes que el del NDVI para tener el color verdadero debajo. En GeoTIFF,
`download_rgb` toma los argumentos de `download_image` y escribe tres bandas float32, `red`, `green` y `blue` (NoData
−9999), en la misma rejilla que el GeoTIFF de la variable:

```python
r = mo.download_rgb(punto, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', path='ndvi_verano_rgb.tif')
r['bands'], r['min'], r['max']         # su 'min' y 'max': el rango para ver las tres bandas juntas
```

Solo lo tienen las variables de Sentinel-2 y Landsat y la frecuencia de nubes de MODIS (`mo.has_rgb(variable,
sensor)`), con las métricas `median`, `mean`, `min`, `max` o `pN` (con `max` y `min`, los colores de la imagen en la
que la variable es más alta o más baja en cada píxel); las demás se rechazan con un `ValueError` antes de calcular
nada.

### Animación (timelapse)

Un fotograma por año (o mes, 16 días o día con imágenes) con su fecha, los mismos colores en todos (del menor de los
percentiles 1 al mayor de los percentiles 99 de los fotogramas, o de `vmin` a `vmax`), para comparar los fotogramas, y los píxeles sin
datos en gris claro (ver [Conceptos](Conceptos#animaciones-timelapses)). Con `same_colours=False`, cada fotograma con
sus propios colores (entre los percentiles 1 y 99 de sus propios valores, con su rango escrito en él):

```python
a = mo.timelapse({'wdpa_id': 389011}, 'NDVI', 'Modis', '2001-01-01', '2024-12-31', step='annual', path='ndvi.gif')
a['frames'][:2]   # [{'date': '2001-01-01', 'end': '2002-01-01', 'label': '2001', 'images': 23, 'min': ..., 'max': ...}, ...]
a['min'], a['max'], a['stretch'], a['readme']   # el menor y el mayor de los rangos de los fotogramas, y cómo
# cada fotograma con sus propios colores
mo.timelapse({'wdpa_id': 389011}, 'NDVI', 'Modis', '2001-01-01', '2024-12-31', path='ndvi_colores_propios.gif',
             same_colours=False)
# un vídeo MP4 (con ffmpeg), dos fotogramas por segundo, un fotograma por mes de los veranos
mo.timelapse({'wdpa_id': 389011}, 'NDSI', 'Sentinel-2', '2019-01-01', '2024-12-31', step='monthly',
             season=['06-01', '09-30'], fps=2, path='ndsi.mp4')
```

### Figura para un informe o un artículo

```python
mo.map_figure({'wdpa_id': 389011}, 'NDVI', 'Modis', '2023-06-01', '2023-08-31', path='ndvi.pdf')  # or .png, .svg
```

El mapa con su retícula, barra de escala, flecha del norte, escala de colores y créditos (ver [Conceptos](Conceptos#figuras-de-los-mapas)).
Una capa categórica (`ECOREGION`, `BIOME`) lleva la leyenda de sus clases en la región en lugar de la escala de colores
(como mucho 11, y después cuántas más), y la respuesta trae `classes` en lugar de `min`, `max` y `palette`.

## 6. Estadísticas de un mapa por polígono

```python
mo.region_stats(sn, 'LST', 'Modis', '2023-06-01', '2023-08-31', metric='mean')
```

```python
{'rows': [{'region': 'Sierra Nevada', 'mean': 32.26, 'std': 2.09, 'cv': 6.49, 'min': 26.91, 'p5': 29.32,
           'p50': 32.23, 'p95': 34.99, 'max': 41.31, 'n_pixels': 1223, 'coverage': 1.0}],
 'stats': ['mean', 'std', 'cv', 'min', 'p5', 'p50', 'p95', 'max'],
 'scale': 1000.0, 'unit': '[ºC]', 'title': 'LST Modis | 2023-06-01 / 2023-08-31 (mean)'}
```

`stats` elige los estadísticos: cualquiera de `mean`, `median`, `min`, `max`, `std` (desviación típica), `cv`
(coeficiente de variación, 100 × desviación típica / media, en %) y percentiles `pN`, para cualquier variable, también
las capas fijas (`mo.region_stats(sn, 'TWI', 'MERIT Hydro')`); por defecto, `mean`, `std`, `cv`, `min`, `p5`, `p50`,
`p95` y `max`. Una capa categórica (`ECOREGION`, `BIOME`) solo admite `mode` (la clase mayoritaria, por defecto) y
`count`: `mo.region_stats(sn, 'BIOME', 'RESOLVE')` da en cada fila `mode` (el código de la clase) y `mode_label` (su
código y su nombre); la superficie de cada clase es `area_by_class`. Con `temporal` e `interannual`,
el mapa es el de un valor entre años, p. ej. cuánto cambia la precipitación anual de un año a otro (ver
[Conceptos](Conceptos#desviación-típica-y-coeficiente-de-variación)):

```python
mo.region_stats(sn, 'PRECIP', 'TerraClimate', '2001-01-01', '2020-12-31', metric='sum', temporal='annual',
                interannual='cv', stats=['mean', 'median', 'p90'])   # en %
```

### Superficie por clase

Las hectáreas y el % de cada clase (ver [Conceptos](Conceptos#superficie-por-clase)): de un mapa de usos del suelo de un
año, del mapa de una variable cortado en unos valores, de su tendencia en cada píxel, o de las clases de una capa
categórica:

```python
a = mo.area_by_class({'wdpa_id': 389011}, landcover='CORINE', year=2018, csv='corine.csv', chart='corine.png')
next(r for r in a['rows'] if r['class'] == 311)  # su fila (rows: cada clase del mapa, por código, también con 0 ha):
# {'region': ..., 'map': 'CORINE Land Cover', 'year': 2018, 'class': 311, 'label': '311 Broad-leaved forest', 'landcover': 'trees', 'ha': ..., 'percent': ...}
a['by_landcover']   # las hectáreas de cada uso del suelo general en cada polígono
# sus cambios de 2006 a 2018: cada par de clases, la superficie que cambió y un diagrama de Sankey
c = mo.area_by_class({'wdpa_id': 389011}, landcover='CORINE', year=2006, other_year=2018, chart='sankey.png')
c['changed_ha'], c['unchanged_ha'], c['by_landcover'][:3]
c['by_pair']  # con CORINE: las hectáreas distintas entre cada dos mapas seguidos (2006-2012, 2012-2018)
mo.area_by_class({'wdpa_id': 389011}, 'ELEVATION', 'Copernicus', breaks=[1500, 2000, 2500, 3000])
t = mo.area_by_class({'wdpa_id': 389011}, 'NDVI', 'Modis', '2001-01-01', '2024-12-31', trend=True)
t['by_chance']['text']  # las hectáreas que daría solo el azar (fdr=0.1: las que se espera que sean falsas)
# las ecorregiones del parque (sin breaks ni trend): mode 'classes', cada una con su bioma (group, group_label)
e = mo.area_by_class({'wdpa_id': 389011}, 'ECOREGION', 'RESOLVE', csv='ecorregiones.csv', chart='ecorregiones.png')
e['by_group']       # las hectáreas de cada bioma en cada polígono
# en el tiempo (breaks y step): el agua de un embalse cada septiembre, una fila por paso y clase, y sus cifras clave
w = mo.area_by_class({'bbox': [-4.23, 36.84, -4.14, 36.93]}, 'NDWI', 'Sentinel-2', '2018-01-01', '2026-12-31',
                     season=['09-01', '09-30'], breaks=[0], step='annual', csv='agua.csv', chart='agua.png')
w['summary'][1]['lowest']   # {'date': '2023-09-01', 'name': '2023', 'ha': 127.6, ...}
```

Sin `step`, las clases con `breaks` son las de todo el periodo. Ver [Conceptos](Conceptos#superficie-por-clase-en-el-tiempo)
para las columnas `no_data_ha`, `low_coverage` y `partial`, y un ejemplo con sus comprobaciones.

Con `trend`, `by_chance` tiene las hectáreas analizadas (`tested_ha`) y las que saldrían significativas sin ninguna tendencia
(`expected_ha`, la mitad en cada sentido; `by_chance_ha` en las filas). Con `fdr` en vez de `alpha`, las tendencias significativas con esa
tasa de falsos descubrimientos, su umbral en `fdr` y las hectáreas que se espera que sean falsas en `by_chance['false_ha']`. Ver
[Conceptos](Conceptos#hectáreas-esperadas-por-azar-en-la-tendencia).

Las clases de una capa categórica son las suyas, las que tienen superficie en la región, con sus colores; con ella no
caben `breaks` ni `trend`.

### Gradientes: franjas de altitud y perfiles

```python
# el NDVI de cada franja de altitud de 500 m (ver Conceptos, Gradientes)
z = mo.region_stats({'wdpa_id': 389011}, 'NDVI', 'Modis', '2023-06-01', '2023-08-31', stats=['p25', 'p50', 'p75'],
                    zones={'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [1500, 2000, 2500, 3000]},
                    csv='bands.csv', chart='bands.png')
# o las franjas del índice topográfico de humedad: {'variable': 'TWI', 'sensor': 'MERIT Hydro', 'breaks': [8, 12]}
# el NDVI de cada bioma de España: las clases de una capa categórica son las zonas, sin breaks
b = mo.region_stats({'country': 'ESP'}, 'NDVI', 'Modis', '2023-06-01', '2023-08-31', stats=['p25', 'p50', 'p75'],
                    zones={'variable': 'BIOME', 'sensor': 'RESOLVE'}, csv='biomas.csv')
# la LST de una ciudad y la de los cultivos de alrededor: los usos generales de un mapa de usos del suelo
c = mo.region_stats({'bbox': [-3.75, 37.05, -3.5, 37.3]}, 'LST', 'Modis', '2021-06-01', '2021-08-31',
                    zones={'landcover': 'CORINE', 'year': 2018, 'classes': ['built', 'cropland']})
# la LST a lo largo de una línea que sube a Sierra Nevada, con la elevación
p = mo.transect([[-3.60, 37.15], [-3.45, 37.10], [-3.39, 37.06]], 'LST', 'Modis', '2023-07-01', '2023-08-31',
                chart='profile.png')
p['rows'][0]   # {'distance_m': 500.0, 'lon': ..., 'lat': ..., 'value': 43.5, 'elevation': 684.0}
```

Con las zonas de una capa categórica, cada clase con píxeles en cada polígono es una fila (`zone`, su código, y
`zone_label`, su código y su nombre; `zone_from` y `zone_to` vacíos) y, con `chart`, el gráfico de cada clase; `'classes': [12, 13]` deja solo esas.
Una capa categórica no tiene perfil a lo largo de una línea (`transect` da un `ValueError`).

## 7. Descargar un mapa en GeoTIFF

El percentil 95 del NDVI de 2023 en un círculo de 1,5 km, a 10 m:

```python
r = mo.download_image(punto, 'NDVI', 'Sentinel-2', '2023-01-01', '2023-12-31', metric='p95', path='ndvi_p95.tif')
```

```python
{'file': 'ndvi_p95.tif', 'grid': {'crs': 'EPSG:32630', 'resolution': 10.0, 'width': 300, 'height': 301, ...},
 'resolution': 10.0, 'native_resolution': 10.0, 'images': 74, 'unit': '[unitless]', 'min': 0.31, 'max': 1.0, ...}
```

El GeoTIFF es float32 con NoData −9999, en la zona UTM del centro de la región (`crs='auto'`; en una región de más de
40° de longitud, como un bioma entero, EPSG:6933, de igual área: ver
[Conceptos](Conceptos#proyección-de-los-cálculos)) u otro sistema (`crs='EPSG:25830'`), con el píxel de
los datos (en un [área grande](Conceptos#áreas-grandes), de más de 100 000 km², de 1 a 10 km, nunca más fino que el de
los datos) o el que se pida (`resolution=20`). `min` y `max` son los colores de su vista previa, su README y su estilo
de QGIS: sus percentiles 1 y 99, u otros con `percentiles`, o `vmin` y `vmax`. Earth Engine lo calcula por teselas en
paralelo: para regiones de unos
millones de píxeles. Con `max_pixels=4_000_000`, una región mayor se descarga con píxeles 2, 3... veces más grandes;
a resolución completa, mejor [exportarlo a Google Drive](#11-exportar-a-google-drive). El color verdadero de las
mismas imágenes, en la misma rejilla: `download_rgb`
([Color verdadero de las imágenes](#color-verdadero-de-las-imágenes)).

El GeoTIFF de una capa fija va sin periodo ni métrica: `mo.download_image(sn, 'TWI', 'MERIT Hydro', path='twi.tif')`.
El de una capa categórica guarda los códigos de las clases (en píxeles más del doble de grandes que su píxel nominal,
1 km, la clase mayoritaria); la respuesta trae `classes`, la leyenda de las clases del fichero, en lugar de `min`,
`max` y `palette`, y su README y sus metadatos (`classes`) dicen el nombre de cada código:

```python
e = mo.download_image(sn, 'ECOREGION', 'RESOLVE', path='ecorregiones.tif')
e['classes']   # las clases del fichero: [{'value' (su código), 'label' (código y nombre), 'color'}, ...]
```

## 8. Tendencias estacionales

¿Ha cambiado el NDVI de cada mes entre 2005 y 2024? Con MODIS (20 años):

```python
t = mo.trend_table(sn, 'NDVI', 'Modis', '2005-01-01', '2024-12-31', step='monthly',
                   csv='tendencias_ndvi.csv', chart='tendencias_ndvi.png')
[(r['label'], round(r['slope'], 4), round(r['p_value'], 3), r['significant']) for r in t['rows']]
```

```python
[('January', -0.0003, 0.697, False), ('February', 0.0007, 0.65, False), ('March', 0.0015, 0.119, False),
 ('April', 0.0004, 0.795, False), ('May', 0.0009, 0.516, False), ('June', 0.0012, 0.243, False),
 ('July', 0.0013, 0.27, False), ('August', 0.0019, 0.005, True), ('September', 0.002, 0.023, True),
 ('October', 0.001, 0.399, False), ('November', 0.0011, 0.436, False), ('December', 0.0005, 0.516, False)]
```

El NDVI medio del parque sube en todos los meses salvo enero, pero la subida solo es significativa (p < 0,05) a
finales del verano: unas +0,002 unidades por año en agosto y septiembre. Cada fila trae también `n` (años con
datos), `tau`, `z` e `intercept`; `t['yearly']` tiene los valores anuales de cada mes. La gráfica muestra esos valores
y la recta de Sen de cada mes:

![Tendencias mensuales del NDVI de MODIS de 2005 a 2024 en el Parque Nacional de Sierra Nevada](images/tendencias_ndvi.png)

**Años autocorrelacionados.** Si el valor de un año depende de los de los años anteriores (una recuperación lenta,
años secos seguidos), el test de Mann-Kendall encuentra tendencias significativas de más. Por eso cada fila
trae también `p_ar1`, el valor p corregido (MK-AR1), y `phi` (cuánto depende un año del anterior, de 0 a 0,99), con un aviso si
una tendencia deja de ser significativa. `test='mk-ar1'` hace de esa corrección el test de `trend_table`, `trend_map`,
`download_trend` y `area_by_class(trend=True)`. `test='hamed-rao'` y `test='tfpw'` (columnas `n_ratio` o `r1`) siguen ahí, pero
con pocos años dan más tendencias falsas. Ver
[Conceptos](Conceptos#valores-anuales-autocorrelacionados-mk-ar1-hamed-rao-y-tfpw).

```python
t = mo.trend_table(sn, 'NDVI', 'Modis', '2005-01-01', '2024-12-31', step='monthly')
pd.DataFrame(t['rows'])[['label', 'p_value', 'p_ar1', 'phi']]
```

**¿Depende de la métrica?** Con el paso anual y la media o la mediana de cada año, cada fila trae también la tendencia con la otra (`other_metric`,
`slope_other`, `p_other`), con un aviso si cambia el signo o la significación. `check_metric=False` no la calcula; `check_metric=True` la calcula también
con el clima y los datos dados por su ID. Ver [Conceptos](Conceptos#depende-la-tendencia-de-la-métrica-de-cada-año).

**¿Se paró?** Con 20 años con datos o más, cada fila prueba además si la pendiente cambia dentro del periodo: `p_change` y, si cambia,
`change_year` (hacia cuándo), `slope_until` y `p_until`, y `slope_since` y `p_since`, la tendencia desde entonces, con un aviso que lo dice
con palabras. Ver [Conceptos](Conceptos#cambia-la-tendencia-dentro-del-periodo).

```python
t = mo.trend_table({'admin3': '04902'}, 'ALBEDO', 'Landsat', '1985-01-01', '2026-12-31', season=('06-01', '08-31'))
pd.DataFrame(t['rows'])[['region', 'slope', 'p_change', 'change_year', 'slope_until', 'slope_since', 'p_since']]
```

**¿Depende de la altitud?** Con `zones` (como en `region_stats`), una tendencia por franja de altitud o uso del suelo y, para cada par,
la tendencia de su diferencia de cada año. No compares qué zonas son significativas: ver
[Conceptos](Conceptos#tendencias-por-zonas-depende-la-tendencia-de-la-altitud).

```python
z = mo.trend_table({'wdpa_id': 196014}, 'SMOD', 'Modis', '2000-10-01', '2026-06-30', metric='melt', season=['10-01', '06-30'],
                   zones={'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [2000, 2400]}, csv='fusion.csv')
z['rows']               # la tendencia de cada franja
z['zone_differences']   # si cada par es distinto (p_adjusted, significant)
print(z['zones_note'])  # lo que dejan decir
```

**En cada píxel.** El mapa de la pendiente de Sen del NDVI anual, solo donde la tendencia es significativa:

```python
mo.trend_map(sn, 'NDVI', 'Modis', '2005-01-01', '2024-12-31', step='annual', output='slope', alpha=0.05,
             thumbnail='tendencia_ndvi_anual.png')
```

![Pendiente de Sen del NDVI anual de MODIS de 2005 a 2024, solo los píxeles con p < 0,05: verde, aumento; rojo, descenso](images/tendencia_ndvi_anual.png)

Con `fdr=0.1` en vez de `alpha`, solo los píxeles significativos a una tasa de falsos descubrimientos de 0,1 sobre los
píxeles de la región (Benjamini-Hochberg; el resultado tiene `fdr`: su umbral `p_star`, `m` y `significant`): ver
[Conceptos](Conceptos#tasa-de-falsos-descubrimientos-de-los-mapas-de-tendencia).

Los píxeles con datos en pocos años quedan fuera: `min_years`, 8 por defecto en un periodo largo (el resultado tiene
`few_years`: cuántos; ver [Conceptos](Conceptos#tendencias-estacionales-mann-kendall-y-sen)).

Verde: aumento; rojo: descenso; en blanco, los píxeles sin tendencia significativa. Con valores, en GeoTIFF:

```python
d = mo.download_trend(sn, 'NDVI', 'Modis', '2005-01-01', '2024-12-31', step='annual', path='tendencia_ndvi_anual.tif')
d['bands']    # ['slope', 'tau', 'z', 'p_value', 'intercept', 'n']
d['unit']     # '[unitless] / year'
```

Para un mes o un bloque de 16 días: `step='monthly', part=8` (agosto) o `step='16-day', part=14` (días 209-224).
`output` elige la banda del mapa de teselas: `'slope'`, `'tau'`, `'z'`, `'p_value'`, `'intercept'` o `'n'`. Los
colores de la pendiente y de la z son simétricos en torno a 0, hasta el mayor de sus percentiles 1 y 99 en valor
absoluto (`percentiles` y `vmin` y `vmax` los cambian); la tau va de −1 a 1 y el p-valor de 0 a 0,1.

## 9. Comparar dos periodos

El NDVI de cada mes en 2020-2024 frente a 2005-2009:

```python
c = mo.compare_series(sn, 'NDVI', 'Modis', '2005-01-01', '2009-12-31',     # periodo de referencia
                      '2020-01-01', '2024-12-31',                          # el otro periodo
                      step='monthly', csv='comparacion_ndvi.csv', chart='comparacion_ndvi.png')
c['profile'][6:8]  # julio y agosto
```

```python
[{'region': 'Sierra Nevada', 'part': 7, 'key': 'm07', 'label': 'July', 'reference': 0.3914, 'other': 0.4204,
  'difference': 0.029, 'std_reference': 0.0214, 'std_other': 0.0172, 'n_reference': 5, 'n_other': 5,
  'coverage_reference': 0.878, 'coverage_other': 0.8763},
 {'region': 'Sierra Nevada', 'part': 8, 'key': 'm08', 'label': 'August', 'reference': 0.3782, 'other': 0.41,
  'difference': 0.0318, 'std_reference': 0.0084, 'std_other': 0.0084, 'n_reference': 5, 'n_other': 5,
  'coverage_reference': 0.8723, 'coverage_other': 0.8777}]
```

![NDVI mensual medio de MODIS en 2005-2009 y en 2020-2024 en el Parque Nacional de Sierra Nevada](images/comparacion_ndvi.png)

`c['rows']` tiene los valores de cada año de los dos periodos. El mapa de la diferencia (la mediana de 2020-2024 menos
la de 2005-2009):

```python
mo.compare_map(sn, 'NDVI', 'Modis', '2005-01-01', '2009-12-31', '2020-01-01', '2024-12-31',
               metric='median', thumbnail='diferencia_ndvi.png')
mo.download_comparison(sn, 'NDVI', 'Modis', '2005-01-01', '2009-12-31', '2020-01-01', '2024-12-31',
                       metric='median', path='diferencia_ndvi.tif')     # bandas difference, reference, other
```

![Diferencia de la mediana del NDVI de MODIS entre 2020-2024 y 2005-2009: verde, aumento; rojo, descenso](images/diferencia_ndvi.png)

Los colores de la diferencia son simétricos en torno a 0 (sin cambio, el color del centro), hasta el mayor de sus
percentiles 1 y 99 en valor absoluto; `percentiles=[2, 98]`, o `vmin` y `vmax`, los cambian.

### Severidad de un incendio

El incendio de agosto de 2023 en el Parque Nacional del Teide, con Sentinel-2 (ver
[Conceptos](Conceptos#severidad-de-incendios-dnbr)):

```python
s = mo.burn_severity({'wdpa_id': 389013}, 'Sentinel-2', '2023-05-15', '2023-08-14',   # antes
                     '2023-09-15', '2023-11-30', path='severidad.tif', csv='severidad.csv')   # después
s['burned_ha']                                  # {'El Teide': 803.3}: hectáreas con dNBR >= 0,1
[(r['label'], round(r['ha'])) for r in s['classes'] if r['class'] >= 1]
# [('Low severity', 423), ('Moderate-low severity', 308), ('Moderate-high severity', 73), ('High severity', 0)]
s['classes'][0]['no_data_percent']              # % de la región sin datos (y no_data_ha), igual en todas sus filas
r = mo.burn_severity({'wdpa_id': 389013}, 'Sentinel-2', '2023-05-15', '2023-08-14',
                     '2023-09-15', '2023-11-30', index='RBR', path='rbr.tif')   # el RBR, continuo
r['stats']                                      # [{'region', 'mean', 'median', 'p10', 'p90', 'min', 'max', 'ha'}]
d = mo.burn_severity({'wdpa_id': 389013}, 'Sentinel-2', '2023-05-15', '2023-08-14',
                     '2024-05-15', '2024-08-14', index='RdNBR', path='rdnbr.tif')   # un año después
d['classes']                                    # [{'region', 'class', 'label', 'rdnbr_min', 'rdnbr_max', 'ha'}]
d['burned_ha']                                  # hectáreas que cambiaron: RdNBR >= 0,069
d['stats']                                      # media, mediana, p10, p90, mín. y máx. del RdNBR
m = mo.burn_severity({'wdpa_id': 389013}, 'Modis', '2023-05-15', '2023-08-14',   # MODIS Aqua, 500 m
                     '2024-05-15', '2024-08-14', index='RdNBR', collection='MODIS/061/MYD09GA')
```

Las filas de `classes` y de `stats` llevan `no_data_ha` y `no_data_percent`, las hectáreas de la región sin datos en alguno de los dos
periodos y su porcentaje: no están en las clases ni en `burned_ha`, y desde el 5 % sale un `coverage.BurnNoDataWarning`
([Conceptos](Conceptos#severidad-de-incendios-dnbr)).

Con `index='RBR'` da el RBR en lugar del dNBR y sus clases (ver [Conceptos](Conceptos#rbr-relativized-burn-ratio)).
Con `index='RdNBR'`, el dNBR relativo de Miller y Thode (2007) y sus clases de severidad (`class` 0 a 3: *Unchanged*,
*Low severity*, *Moderate severity* y *High severity*), la superficie que cambió (`burned_ha`, RdNBR ≥ 0,069), las
estadísticas del RdNBR (`stats`) y un GeoTIFF con las bandas `rdnbr`, `severity`, `dnbr`, `nbr_before` y `nbr_after`
(ver [Conceptos](Conceptos#rdnbr-dnbr-relativo-miller-y-thode-2007)). Sus clases se calibraron con el periodo después
un año tras el incendio, en la misma época que el periodo antes. Solo el RdNBR se calcula también con MODIS
(`sensor='Modis'`, 500 m, clases aproximadas): Terra (`MODIS/061/MOD09GA`) por defecto, o Aqua con
`collection='MODIS/061/MYD09GA'`.

Con `perimeter`, también el **perímetro de la superficie quemada** en un fichero de polígonos (`.gpkg`, `.geojson` o
`.shp`), para usarlo como región de otro análisis (ver [Conceptos](Conceptos#perímetro-de-la-superficie-quemada)):

```python
s = mo.burn_severity({'wdpa_id': 389013}, 'Sentinel-2', '2023-05-15', '2023-08-14', '2023-09-15', '2023-11-30',
                     perimeter='perimetro.gpkg')  # dNBR >= 0,1, sin parches ni islas de menos de 1 ha
s['perimeter_ha']                                 # hectáreas de cada polígono de la región
quemado = {'file': 'perimetro.gpkg', 'name_field': 'region'}
ndvi = mo.time_series(quemado, 'NDVI', 'Sentinel-2', '2023-09-01', '2025-08-31')  # la recuperación, dentro
```

`burned_min` cambia el valor desde el que un píxel está quemado (obligatorio con `index='RBR'`, que no tiene clases) y
`min_ha`, el parche y la isla más pequeños (`min_ha=0`: todos los píxeles).

### Recuperación tras una perturbación

`recovery_metrics` mide cuánto cambió una variable con un incendio, una helada o un alud y cómo se recupera (las
métricas de Marcos et al., 2023: S95 o impacto y los tiempos DIT, RRT y RET), en el área afectada y, con un
control, en la diferencia afectada − control; `recovery_map`, las mismas en cada píxel; y `control_ring`, el anillo de
control alrededor del área afectada (ver [Conceptos](Conceptos#recuperación-tras-una-perturbación)). El incendio de
Lanjarón del 22 de septiembre de 2005, con su perímetro como región (p. ej. el de `burn_severity` con `perimeter`):

```python
quemado = {'file': 'lanjaron_2005.gpkg'}
r = mo.recovery_metrics(quemado, 'NDVI', 'Landsat', '1995-01-01', '2025-12-31', event='2005-09-22',
                        reference_years=10, ring=True, csv='recuperacion.csv', chart='recuperacion.png')
m = r['metrics']['affected']
m.get('S95'), m.get('impact_pct'), m.get('RRT_years')   # S95 (negativo: una caída, en la unidad de la variable), en % de
                                             # la referencia y el tiempo de recuperación, en años
r['metrics']['difference']                   # las del área afectada menos su anillo de control (BACI)

anillo = mo.control_ring(quemado, path='lanjaron_control.gpkg')   # las dos áreas, para verlas en un mapa
anillo['ha'], anillo['where']                # sus hectáreas, y las condiciones que emparejan sus píxeles por altitud y orientación

mo.recovery_map(quemado, 'NDVI', 'Landsat', '1999-01-01', '2025-12-31', event='2005-09-22',
                season=['07-01', '09-30'], path='recuperacion.tif')   # RRT_years y las demás, una banda cada una
```

Sin `ring`, el control es otro polígono de la región (`affected` y `control`, sus nombres), y varias parejas van en
`pairs`. `time_series(..., ring=True)` da también las series del anillo y de la diferencia.

### El cambio de cada píxel (LandTrendr)

`breaks_map` cartografía cuándo y cuánto cambió cada píxel, con LandTrendr, a partir de un valor por año (ver
[Conceptos](Conceptos#el-mayor-cambio-de-cada-píxel-landtrendr)):

```python
r = mo.breaks_map({'file': 'bosque.gpkg'}, 'LSWI', 'Landsat', '1985-01-01', '2025-12-31', season=['07-01', '08-31'],
                  min_magnitude=0.05, max_duration=3, path='cambios.tif')   # solo las pérdidas bruscas, de 3 años como mucho
r['summary']['starts']      # [{'years': '2016', 'ha': ..., 'abrupt_ha': ..., 'gradual_ha': ...}, ...]; '2011-2013': un
                            # cambio en un hueco de las imágenes, que empezó en uno de esos años
```

`sort='fastest'` (el más rápido) o `'newest'` (el último) toma otro cambio de los píxeles con varios, y
`change_years=(2012, 2020)` solo los que empiezan en esos años. Un inicio con `from_first_ha` tiene cambios que salen del
primer año con datos, cuyo inicio no se vio: `r['summary']['from_first_share']` es su parte de la superficie, y por encima
de 0,2 un `BreaksWarning` da los `change_years` que los dejan fuera.

## 10. Leer los GeoTIFF

Con GDAL (viene en el entorno de conda) o rasterio:

```python
from osgeo import gdal
ds = gdal.Open('tendencia_ndvi_anual.tif')
nombres = [ds.GetRasterBand(i + 1).GetDescription() for i in range(ds.RasterCount)]   # slope, tau, ...
pendiente = ds.GetRasterBand(1).ReadAsArray()        # NoData: -9999
```

## 11. Exportar a Google Drive

Para mapas grandes a resolución completa o series muy largas. Earth Engine los calcula sin límite de tiempo y los
deja en una carpeta de tu Google Drive:

```python
tarea = mo.export_image(sn, 'NDVI', 'Sentinel-2', '2023-01-01', '2023-12-31', metric='median',
                        resolution=10, folder='MonitorEO')
mo.task_status(tarea['operation'])     # {'state': 'RUNNING', 'progress': 0.4, ...} hasta 'SUCCEEDED'

mo.time_series_to_drive(sn, 'NDVI', 'Sentinel-2', '2017-04-01', '2023-12-31', step='daily', folder='MonitorEO')
```

Las tareas también se ven en https://code.earthengine.google.com/tasks.

## 12. Varias variables para un modelo: recetas

`download_variables` descarga varias variables y métricas en **rejillas alineadas** (mismo CRS, mismos bordes,
NoData −9999) sobre un área de estudio y, con un píxel más grueso, sobre las ecorregiones que toca. Es lo que usa
[eHabitat+](https://github.com/javimarlop/eHabpy) para preparar sus variables de entrada. La receta es un YAML (o un
diccionario):

```yaml
crs: auto                                   # UTM del centro del área (EPSG:6933 si abarca más de 40° de longitud), o p. ej. EPSG:25830
study: {resolution: 10, buffer: 500}        # área de estudio: rectángulo + 500 m, descarga directa
ecoregion: {resolution: 100, drive: true}   # opcional: ecorregiones que toca, vía Google Drive
period: ['2021-01-01', '2023-12-31']
quality: {clouds: true, water: true, snow: true, aerosols: true, cloud_score: 0.6}
variables:
  - {index: NDVI, sensor: Sentinel-2, metric: [p95, p5]}                       # un fichero por métrica
  - {index: LST, sensor: Modis, temporal: annual, metric: max, interannual: median}
  - {name: pendiente, image: COPERNICUS/DEM/GLO30_2024_1, band: DEM, terrain: slope}  # cualquier imagen de Earth Engine
  - {name: usos, image: ESA/WorldCover/v200, band: Map, categorical: true}  # clases: la clase mayoritaria
```

Primero, un ensayo (`dry_run`) para ver el tamaño de las rejillas y el número de imágenes:

```python
p = mo.download_variables('receta.yaml', {'wdpa_id': 389011}, 'variables', dry_run=True)
p['grids']['study']       # {'crs': 'EPSG:32630', 'resolution': 10.0, 'width': 7962, 'height': 3102,
                          #  'pixels': 24698124, 'mb_per_variable': 94.22, ...}
[f['file'] for f in p['files']]
# ['1_NDVI_S2_p95.tif', '2_NDVI_S2_p5.tif', '3_LST_MODIS_annual-max_median.tif', '4_pendiente.tif']
```

Y después la descarga:

```python
mo.download_variables('receta.yaml', 'area_estudio.gpkg', 'variables', log=print)
```

- Las variables del área de estudio quedan en `variables/` y las de las ecorregiones en `variables/ecoregion/`, con
  sus polígonos en `ecoregions.gpkg`.
- `monitoreo.json` guarda con qué se hizo cada fichero: al repetirlo solo se descarga lo que haya cambiado
  (`overwrite=True` lo descarga todo).
- Las rejillas con `drive: true` se exportan a Google Drive (sin límite de tamaño) y se importan desde Google Drive
  para escritorio al terminar. Si se interrumpe, al repetirlo se esperan las exportaciones en curso en vez de
  lanzarlas otra vez.

## 13. Otros datos de Earth Engine, por su ID

Todas las funciones que calculan aceptan, en lugar de `variable` y `sensor`, cualquier imagen o colección de imágenes
de Earth Engine por su ID: `collection` (imágenes con fechas) o `image` (una imagen fija, o una colección de teselas
sin fechas), con `band` (una, o varias combinadas en cada píxel con `band_reducer`) y, si hace falta, `band_scale`,
`band_offset` y `unit` (en UDUNITS); con `image` y una banda, también `terrain`. Qué son, qué análisis tiene cada uno y
cómo se citan: [Conceptos](Conceptos#datos-de-earth-engine-por-su-id).

Primero, qué es el ID (lee sus metadatos en Earth Engine, sin calcular):

```python
d = mo.describe_asset('IDAHO_EPSCOR/TERRACLIMATE')
d['type'], d['use'], d['cadence']      # ('image_collection', 'collection', '1 month')
d['dates']                             # ['1958-01-01', '2024-12-01'], como dice su ficha
next(b for b in d['bands'] if b['band'] == 'pr')
# {'band': 'pr', 'description': 'Precipitation accumulation', 'units': 'mm', 'unit': 'mm', 'resolution_m': 4638.3, ...}
d['arguments']      # los que calculan su primera banda: {'collection': 'IDAHO_EPSCOR/TERRACLIMATE', 'band': ..., ...}
d['references']     # cómo citarlo (Abatzoglou et al., 2018, con su DOI); d['credits'], los que piden sus condiciones
```

La precipitación de cada mes de TerraClimate y la temperatura media anual de WorldClim (1960-1990), una imagen fija
guardada en décimas de grado:

```python
pr = dict(collection='IDAHO_EPSCOR/TERRACLIMATE', band='pr', unit='mm month-1')    # mm de cada mes
ts = mo.time_series(sn, **pr, start='1991-01-01', end='2020-12-31', step='annual', metric='sum',
                    csv='precip_terraclimate.csv', chart='precip_terraclimate.png')
ts['unit']          # 'mm': la suma de los 12 meses de cada año es el total anual
mo.trend_table(sn, **pr, start='1991-01-01', end='2020-12-31', step='annual', metric='sum')   # ¿ha cambiado?

bio01 = dict(image='WORLDCLIM/V1/BIO', band='bio01', band_scale=0.1, unit='degC')
mo.region_stats(sn, **bio01)                       # media, mínimo, percentiles y máximo, en degC
mo.download_image(sn, **bio01, path='bio01.tif')   # sin periodo ni métrica: una imagen fija
```

**Varias bandas en un valor.** `band` también es una lista de bandas (`['aet', 'def']`) o un texto con comas
(`'aet, def'`), con `band_reducer`: `'sum'` (su suma) o `'mean'` (su media) en cada píxel. Cada banda se multiplica por
`band_scale` y se le suma `band_offset`, y después se combinan, solo donde todas tienen datos, en los píxeles de la
primera banda. La unidad es la de cada banda, y por tanto la de su suma o su media: una suma de bandas no pasa de una
tasa a un total (la métrica temporal `sum` sí). La evapotranspiración real más el déficit hídrico climático de
TerraClimate es la evapotranspiración potencial; y la media de la temperatura máxima del mes más cálido y la mínima del
mes más frío de WorldClim ([Conceptos](Conceptos#varias-bandas-su-suma-o-su-media)):

```python
pet = dict(collection='IDAHO_EPSCOR/TERRACLIMATE', band=['aet', 'def'], band_reducer='sum', band_scale=0.1,
           unit='mm month-1')
ts = mo.time_series(sn, **pet, start='1991-01-01', end='2020-12-31', step='annual', metric='sum')
ts['title'], ts['unit']   # 'IDAHO_EPSCOR/TERRACLIMATE sum of aet, def ...', 'mm': el total de cada año

bio = dict(image='WORLDCLIM/V1/BIO', band=['bio05', 'bio06'], band_reducer='mean', band_scale=0.1, unit='degC')
mo.region_stats(sn, **bio)
```

`band_reducer` hace falta con dos bandas o más y no se admite con una; `terrain` solo va con una banda. Los resultados
se llaman por el ID y la combinación (*IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*), sus ficheros por el final del ID,
la combinación y las bandas (`TERRACLIMATE_sum_aet_def`; con más de tres bandas, la combinación, cuántas son y la
primera y la última, como `sum12_jan-dec`), y el README y el informe dicen *the sum of the bands aet and def on each
pixel; values × 0.1 + 0 (each band, before the sum)*.

Los conjuntos de datos del catálogo de la comunidad de GEE, por sus temas
([Conceptos](Conceptos#catálogo-de-la-comunidad-de-gee)), de la copia de su índice que trae el paquete (sin Earth
Engine):

```python
mo.community_themes('es')[2]
# {'theme': 'Elevation and Bathymetry', 'name': 'Elevación y batimetría', 'datasets': 15}
[d['id'] for d in mo.community_datasets(theme='Elevación y batimetría')]     # o 'Elevation and Bathymetry'
# ['projects/sat-io/open-datasets/ASTER/GDEM', ..., 'projects/sat-io/open-datasets/FABDEM', ...]
mo.community_datasets(text='fabdem')
# [{'id': 'projects/sat-io/open-datasets/FABDEM', 'title': 'FABDEM (Forest And Buildings removed Copernicus 30m DEM)',
#   'type': 'image_collection', 'theme': 'Elevation and Bathymetry', 'provider': 'Hawker, L., Uhe, P., ...',
#   'license': 'Creative Commons Attribution Non Commercial Share Alike 4.0 International', 'tags': '...',
#   'docs': 'https://gee-community-catalog.org/projects/fabdem/'}]
mo.describe_asset('projects/sat-io/open-datasets/FABDEM')['use']   # 'image': teselas sin fechas, en un mosaico

fabdem = dict(image='projects/sat-io/open-datasets/FABDEM', band='b1')
mo.region_stats(sn, **fabdem, unit='m')            # la elevación del suelo, sin árboles ni edificios
mo.download_image(sn, **fabdem, terrain='slope', path='fabdem_pendiente.tif')   # su pendiente, en grados (degree)
```

- Los errores dan un `ValueError` que dice qué hacer: un ID que esta cuenta no puede leer, un ID dado como `variable`,
  una imagen o una colección de teselas sin fechas dada como `collection`, una serie temporal, una tendencia o una
  comparación de una `image`, sin `band`, varias bandas sin `band_reducer` (o `band_reducer` con una sola), una banda
  repetida, `terrain` con varias bandas, una `unit` que no está en UDUNITS, o una `unit` distinta de `degree` con
  `terrain` ([Problemas frecuentes](Problemas-frecuentes#datos)).
- `rgb_map`, `download_rgb` y `burn_severity` son solo para las variables del catálogo.
- En una receta de `download_variables` se indican con las mismas claves, con `scale` y `offset` en lugar de
  `band_scale` y `band_offset`: `{collection: IDAHO_EPSCOR/TERRACLIMATE, band: pr, unit: mm month-1, temporal:
  annual, metric: sum}`; varias bandas, en una lista con `band_reducer` en esa variable: `{name: bio_temp, image:
  WORLDCLIM/V1/BIO, band: [bio05, bio06], band_reducer: mean, scale: 0.1, unit: degC}`. Una `unit` vacía (`unit: ''`)
  es una unidad no indicada, como en las funciones, no una adimensional (`unit: '1'`).
- Solo en una receta, una variable de una `collection` puede contar sus imágenes iguales o mayores que un número,
  `above` (en la unidad de su banda, tras `scale` y `offset`): cada imagen vale 1 ahí y 0 por debajo (sus píxeles sin
  datos siguen sin datos), así que la métrica `sum` las cuenta y `mean` es su fracción, en unidad 1. Los días con 1 mm
  de lluvia o más de cada enero de ERA5-Land: `{name: dias_lluvia, collection: ECMWF/ERA5_LAND/DAILY_AGGR, band:
  total_precipitation_sum, scale: 1000, unit: mm, above: 1, metric: sum, temporal: annual, season: ['01-01',
  '01-31']}`. El README del fichero lo dice.


Busca en el catálogo de datos de Earth Engine por palabras en inglés, fechas y zona (ver [Conceptos](Conceptos#buscar-en-el-catálogo-de-datos-de-earth-engine)):

```python
mo.find_datasets('soil moisture', start='2020-01-01', end='2020-12-31', bbox=[-3.6, 36.9, -2.6, 37.3], limit=5)
# [{'id': 'NASA/SMAP/SPL3SMP_E/005', 'title': ..., 'type': 'image_collection', 'start': ..., 'gsd': ..., 'page': ...}, ...]
```

## 14. En un cuaderno, sobre los mapas de geemap

En Jupyter o Google Colab, `monitoreo.notebook` pone los mapas de MonitorEO sobre los mapas interactivos de
[geemap](https://geemap.org) (Wu, 2020), con la escala de colores de la variable y su unidad, el contorno de la región y
los créditos de los datos. Instala MonitorEO con el extra `notebook` (geemap) o, si ya tienes MonitorEO, solo geemap
(`pip install geemap`):

```bash
pip install "monitoreo[notebook] @ https://github.com/monitoreo-obsnev/monitoreo/archive/refs/heads/main.zip"
```

```python
import monitoreo.services as mo
from monitoreo import notebook
mo.init(shared=True)  # o mo.init('mi-proyecto-ee')

m = notebook.Map()
cite = notebook.add_map(m, {'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31')
m  # el mapa, con su barra de colores, el contorno del parque y los créditos

# los dos periodos lado a lado (un mapa partido), con los mismos colores
m2, cite2 = notebook.compare({'wdpa_id': 389011}, 'NDVI', 'Modis', '2005-06-01', '2005-08-31', '2023-06-01', '2023-08-31')
m2

# el mapa de cada año con un deslizador de tiempo: todos con los mismos colores y su barra de colores
# o, con same_colours=False, cada uno con los suyos (su rango en la etiqueta)
m3 = notebook.Map()
notebook.time_slider(m3, {'wdpa_id': 389011}, 'NDVI', 'Modis', '2019-01-01', '2023-12-31', step='annual')
m3
```

Cada función toma los argumentos de `map_layer` (filtros de píxel, `where`, datos de Earth Engine por su ID...) y
devuelve lo que hay que citar con el mapa (`references`, `credits`). El mapa de una capa categórica (`ECOREGION`,
`BIOME`) lleva, en lugar de la barra de colores, la leyenda de sus clases en la región (y `add_map` devuelve sus
`classes`). Los colores, como en `map_layer`: los percentiles 1 y 99 del mapa, u otros con `percentiles`, o `vmin` y
`vmax` ([Los colores del mapa](#los-colores-del-mapa)). `mo.composite_image()` da la imagen de Earth Engine
de un mapa, para otros usos con geemap o el Code Editor.

> Wu, Q. (2020). geemap: A Python package for interactive mapping with Google Earth Engine. *Journal of Open Source
> Software*, 5(51), 2305. https://doi.org/10.21105/joss.02305

## 15. Los parámetros de un análisis, en JSON

Cada resultado que escribe ficheros escribe sus parámetros junto a ellos (`parameters` en la respuesta), en el JSON que
leen todas las herramientas ([Conceptos](Conceptos#parámetros-de-un-análisis)). `monitoreo.parameters` los guarda,
dice qué se puede aplicar y los vuelve a calcular:

```python
from monitoreo import parameters

parameters.save('time_series', dict(region={'wdpa_id': 389011}, variable='NDVI', sensor='Sentinel-2',
                                    start='2021-01-01', end='2023-12-31', step='monthly'), 'ndvi.json')
p = parameters.check('ndvi.json')          # analysis, parameters, not_applied (cada uno con su razón)
p['parameters']['sensor'] = 'Landsat'      # cambiar uno
res = parameters.run(p, csv='ndvi_landsat.csv')   # calcularlo (res['not_applied'], lo que se dejó fuera)
```

## Referencia

| Función | Qué hace | Devuelve |
|---|---|---|
| `init(project, shared)` | Conecta con Earth Engine: con tu proyecto (o el de `EE_PROJECT`) o, con `shared=True`, con la cuenta compartida de MonitorEO, que no exporta a Google Drive; sin ninguno de los dos, pide un proyecto | el proyecto |
| `own_projects(known=())` | Tus proyectos de Google Cloud registrados en Earth Engine (los que encuentra MonitorEO, sin calcular), para elegir uno | `account`, `projects` (`project`, `name`, `registration`), `register` |
| `about(lang)` | Descripción, agradecimientos, logotipos y enlaces | dict |
| `parameters.save(analysis, args, path)`, `parameters.check(source)`, `parameters.run(source, **outputs)` | Los parámetros de un análisis en JSON: guardarlos, decir qué se puede aplicar, volver a calcularlos ([apartado 15](#15-los-parámetros-de-un-análisis-en-json)) | ruta; dict (`analysis`, `parameters`, `not_applied`); el resultado |
| `list_variables(sensor, text, lang, theme)` | Variables del catálogo (`theme='ecosystems'`: las de un tema) | lista |
| `describe_variable(variable, sensor)` | Todo sobre una variable (de una capa categórica, también sus clases) | dict |
| `list_classes(variable, sensor, text, limit, lang)` | Las clases de una capa categórica (`ECOREGION`, `BIOME` de `RESOLVE`): código, nombre, color y, de las ecorregiones, su bioma (sin Earth Engine) | lista |
| `describe_asset(asset)` | Qué es una imagen o colección de Earth Engine, por su ID: imagen o colección, bandas, unidades, escala, fechas, licencia y cómo citarla (lee sus metadatos en Earth Engine) | `type`, `use`, `bands`, `arguments`, `references`, ... |
| `community_themes(lang)`, `community_datasets(theme, text, kind, limit)` | Temas y conjuntos de datos del catálogo de la comunidad de GEE (sin Earth Engine) | listas |
| `find_protected_areas(text, designation=None)` | Áreas protegidas de WDPA por nombre, con o sin tildes (`designation='ramsar'`: solo sitios Ramsar), primero las reservas estrictas y los parques nacionales (UICN Ia, Ib, II); `REP_AREA` de los polígonos donde WDPA da 0 (`AREA_FROM`: `GIS_AREA`); `VERTICES` del contorno, y `COARSE_OUTLINE: True` si son muy pocos para su tamaño ([Regiones](Conceptos#regiones)) | lista |
| `find_admin_units(text, level=1, country=None)` | Unidades administrativas de FAO GAUL 2025 por nombre, con o sin tildes, con su código; nivel 3, los municipios de España (IGN, sin Earth Engine). En ambas, si ningún nombre tiene el texto, los más parecidos, con `closest: True` | lista |
| `island_hint(rows, text, island=None)` | Tras una búsqueda de `find_admin_units` sin ese nombre, en cualquier nivel: la frase que dice que una isla entera es la región `{'island_at': [lon, lat]}` (sin Earth Engine) | texto o `None` |
| `level_hint(rows, text, level=1, country=None, island=None)` | Tras una búsqueda de `find_admin_units` en el nivel 1 o 2 sin ese nombre (`rows`, su respuesta): la frase que dice que lo tiene un municipio de España, en el nivel 3, con su código, y que una isla entera es la región `{'island_at': [lon, lat]}` (sin Earth Engine) | texto o `None` |
| `find_seas(text, limit=20)` | [Océanos y mares](Conceptos#océanos-y-mares) (las áreas marinas de la OHI, Marine Regions) por su nombre en inglés, con su MRGID (sin Earth Engine) | lista (`MRGID`, `NAME`, `AREA_KM2`, `BOUNDS`) |
| `areas.basins_in(bbox, level)`, `areas.save_region(region, path)` | Las cuencas de [HydroBASINS](Conceptos#regiones) de un nivel (1 a 12) en un rectángulo, para elegirlas en un mapa (`HYBAS_ID`, `NEXT_DOWN`, `UP_AREA` en km², ...); guardar cualquier región en un GeoPackage, GeoJSON o shapefile (EPSG:4326, con `name`, `id` 1, 2, ... y `hybas_id` de las cuencas): calculan en Earth Engine | GeoJSON; ruta |
| `find_burnt_areas(region=None, country=None, start=None, end=None, min_area_ha=None, limit=50)` | Áreas quemadas de EFFIS que tocan una región o en un país (`'ES'`, `'PT'`), desde 2000, de mayor a menor; un `coverage.BurntAreasWarning` dice los años que no se han podido buscar ([perímetros oficiales](Conceptos#perímetros-oficiales)) | lista (`effis_id`, `firedate`, `finaldate`, `area_ha`, `country`, `province`, `commune`, `lastupdate`, `region`) |
| `time_series(region, variable, sensor, start, end, step, metric, stat, ..., doy, interannual, other_variable, other_sensor, ylim, other_ylim)` | Serie temporal; con `doy`, por los días del año: una línea por año o, con `interannual` u `other_variable`, el perfil estacional de una o dos variables, en dos ejes y | `rows`, `csv`, `chart`, `scale`, `unit`, `title`; con el perfil, también `profile`, `variables`, `units`, `ylim`, `other_ylim` |
| `map_layer(region, variable, sensor, start, end, metric, temporal, ..., vmin, vmax, percentiles)` | Teselas del mapa | `url`, `min`, `max`, `palette`, `stretch` (de una capa categórica, `classes`, la leyenda de sus clases en la región), `bounds`, `thumbnail` (`None`, y el motivo en `thumbnail_error`, si Earth Engine no consigue hacer la vista previa PNG en 5 minutos: las teselas son el mapa) |
| `rgb_map(...)`, `has_rgb(variable, sensor)` | Teselas del color verdadero de las mismas imágenes y píxeles que `map_layer`; si una variable lo tiene | `url`, `bands`, `min`, `max`, `stretch`, `bounds`, `thumbnail`; `True` o `False` |
| `thumbnail(...)` | Vista previa del mapa | PNG (bytes) |
| `composite_image(...)` | La imagen de Earth Engine del mapa | `(ee.Image, ee.FeatureCollection)` |
| `region_stats(..., stats, zones)` | Estadísticas del mapa por polígono (`stats`: cualquiera de `mean`, `median`, `min`, `max`, `std`, `cv`, `pN`; de una capa categórica, `mode` y `count`), o de cada franja o clase de otra capa (`zones`) | `rows`, `stats`, `scale`, `unit` |
| `area_by_class(region, variable, sensor, ..., landcover, year, breaks, trend)` | Hectáreas y % de cada clase: de un mapa de usos del suelo, de una variable cortada, de su tendencia o de una capa categórica | `rows`, `mode`, `classes`, `csv`, `chart`; `by_landcover` o `by_group` |
| `class_map(region, variable, sensor, ..., landcover, year, breaks, trend)` | Teselas del mapa de las clases de `area_by_class`, con sus colores | `url`, `classes` (la leyenda), `bounds`, `mode`, `scale`, `thumbnail` |
| `download_image(..., path, vmin, vmax, percentiles)` | Mapa en GeoTIFF | `file`, `grid`, `resolution`, `min`, `max` (sus colores), `stretch`, ... (de una capa categórica, `classes`) |
| `download_rgb(..., path)` | Color verdadero en GeoTIFF (bandas `red`, `green`, `blue`), en la rejilla de `download_image` | `file`, `grid`, `bands`, `min`, `max`, ... |
| `trend_table(..., step, alpha, zones)` | Tendencias de la región, o de cada franja o uso del suelo (`zones`) | `rows`, `yearly`, `csv`, `chart`; con `zones`, `zone_differences`, `zones_note`, `small_zones`, `differences_csv`; con 2 a 4 regiones, `region_differences`, `regions_note`, `differences_csv` |
| `trend_map(..., step, part, output, alpha)` | Teselas del mapa de tendencias | como `map_layer` |
| `download_trend(..., step, part, path)` | Tendencias por píxel en GeoTIFF | `file`, `bands`, ... |
| `anomalies(region, variable, sensor, start, end, step, reference, threshold, min_years)` | [Anomalías estandarizadas](Conceptos#anomalías-estandarizadas) y sus episodios | `rows`, `episodes`, `summary`, `csv`, `episodes_csv`, `chart` |
| `compare_series(..., other_start, other_end, step)` | Comparación de periodos | `profile`, `rows`, `csv`, `chart` |
| `compare_map(...)` / `download_comparison(..., path)` | Mapa de la diferencia | como `map_layer` / `download_image` |
| `burn_severity(region, sensor, start, end, other_start, other_end, path, csv, index, collection)` | Severidad de un incendio (dNBR, clases del USGS; con `index='RBR'`, el RBR; con `index='RdNBR'`, el RdNBR y las clases de Miller y Thode, también con MODIS) | `classes`, `burned_ha` (o `stats` del RBR; el RdNBR, los tres), `file` |
| `image_count(region, variable, sensor, start, end, step, season)` | Imágenes y observaciones válidas de cada paso de un periodo ([más](#cuántas-imágenes-tiene-un-periodo)) | `rows`, `summary`, `csv`, `chart` |
| `recovery_metrics(region, variable, sensor, start, end, event, affected, control, ring, pairs, ...)` | Severidad y recuperación tras una perturbación (Marcos et al., 2023), con un control ([más](#recuperación-tras-una-perturbación)) | `metrics`, `rows`, `series`, `csv`, `chart` |
| `recovery_map(region, variable, sensor, start, end, event, season, path, ...)` | La recuperación en cada píxel, en GeoTIFF | `file`, `yearly`, `bands`, `summary` |
| `breaks_map(region, variable, sensor, start, end, season, direction, min_magnitude, sort, max_duration, change_years, path, ...)` | Cuándo y cuánto cambió cada píxel, con LandTrendr ([más](#el-cambio-de-cada-píxel-landtrendr)) | `file`, `bands`, `years`, `summary` |
| `control_ring(region, gap, width, exclude, within, match, path)` | El anillo de control alrededor de un área afectada | `region`, `where`, `ha`, `file` |
| `export_image(...)` / `time_series_to_drive(...)` | Exportaciones a Google Drive | `operation`, `file`, `folder` |
| `task_status(operation)` | Estado de una exportación | `state`, `progress`, `error` |
| `download_variables(recipe, area, folder, ...)` | Receta de variables en GeoTIFF | resumen |

Las funciones que hacen mapas toman `percentiles`, `vmin` y `vmax` y devuelven `stretch`
([Los colores del mapa](#los-colores-del-mapa)); `timelapse`, también `same_colours`.

Las funciones que calculan aceptan también, en lugar de `variable` y `sensor`, `collection` o `image`, con `band`,
`band_reducer`, `band_scale`, `band_offset`, `unit` y `terrain`
([13. Otros datos de Earth Engine](#13-otros-datos-de-earth-engine-por-su-id)).
Cada función tiene su documentación completa, también de estos argumentos: `help(mo.time_series)`.
