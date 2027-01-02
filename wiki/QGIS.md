*[English version](QGIS-plugin)*

# Plugin de QGIS

El plugin **MonitorEO** calcula series temporales, mapas, tendencias y comparaciones de las variables de MonitorEO, y
la severidad de un incendio, desde un panel de QGIS, sobre áreas protegidas, ecorregiones, biomas, la vista del mapa o
tus propias capas. Los mapas llegan como capas GeoTIFF con valores que se consultan con **Identificar objetos** (*Identify
Features*).

Las opciones (variables, regiones, métricas, filtros, tendencias) se explican en [Conceptos](Conceptos).

**Idioma**: con QGIS en español (*Configuración → Opciones → General → Idioma de la interfaz*), el panel está en
español: sus pestañas, grupos, botones, opciones y listas, y las ventanas de los resultados (la ayuda de los botones ⓘ
sigue en inglés). Esta página da los nombres en inglés del panel, que son los que se ven con QGIS en otro idioma: en
español, p. ej., **Trend map** es **Mapa de tendencia** y **Options of the map**, **Opciones del mapa**.

## Instalación

1. Descarga `monitoreo_qgis-<versión>.zip` de la
   [última release](https://github.com/monitoreo-obsnev/monitoreo/releases/latest) (en *Assets*).
2. En QGIS: **Complementos > Administrar e instalar complementos > Instalar a partir de ZIP**, elige el zip y pulsa
   **Instalar complemento**.
3. Aparece el botón **MonitorEO** en la barra de herramientas (y en el menú **Web**). Abre el panel.
4. Ya puedes calcular: con el campo **Project** vacío, MonitorEO usa su cuenta compartida, sin iniciar sesión. Para
   calcular con tu cuenta de Earth Engine (y exportar a Google Drive), pulsa **Authenticate…**, inicia sesión con tu
   cuenta de Google en la página que se abre (una vez por ordenador; no hace falta terminal ni
   `earthengine authenticate`), elige tu proyecto en el menú de **Projects…** (o escríbelo en **Project**) y pulsa
   **Connect**.

El zip lleva dentro el paquete `monitoreo` y la librería de Earth Engine: no hay que instalar nada más. Funciona en
QGIS 4.0.3 o posterior, en Windows, macOS y Linux (en QGIS 3, las versiones del plugin hasta la 0.3.3). Para
actualizar, instala el zip de la nueva versión encima.

## El panel

<img src="images/qgis_panel.png" width="340" align="right" alt="Panel de MonitorEO en QGIS">

Arriba, siempre:

- **MonitorEO 0.3.31 · released 2026-11-13** (arriba a la izquierda): la versión del complemento y la fecha en que se
  publicó (al dejar el ratón encima, también la del paquete `monitoreo` que lleva).
- **Suggest a change or report an error** (arriba a la derecha): un issue nuevo en GitHub (público, con una cuenta de
  GitHub; puedes pegar pantallazos y seguir la respuesta) o el formulario anónimo (sin cuenta, nombre ni correo; los
  pantallazos, como enlace), los dos rellenos con el complemento y su versión, o **Send the logs** (Enviar los
  registros): las últimas líneas del registro del complemento, que lees y puedes cambiar antes de enviarlas con el
  formulario anónimo. Cada error de la barra de mensajes lleva también ese botón. Ver
  [Problemas frecuentes](Problemas-frecuentes#enviar-los-registros).
- **Apply parameters**: los parámetros de un análisis, pegados o abiertos (ver
  [Parámetros de un análisis](#parámetros-de-un-análisis)).
- En todas las pestañas menos **Data**, una línea con lo que usan los análisis: la región, la variable y su periodo, y
  los filtros de píxeles que no son los de por defecto.

Debajo, los grupos del panel en pestañas. Como en la [app de Earth Engine](App-de-Earth-Engine), cada grupo está
plegado bajo su título (▸, al pulsarlo se despliega, ▾): solo los grupos que abres muestran sus opciones, y un grupo
plegado muestra en su título lo elegido en él (p. ej. **Region · Sierra Nevada**). Al principio están desplegados los
grupos que siempre necesitas (el proyecto, la región, la variable y el primer grupo de cada pestaña), y los demás,
plegados. Al aplicar los parámetros de un análisis, se abre su pestaña y se despliega su grupo.

- **Data** (datos):
  - **Google Earth Engine**: el proyecto de Google Cloud (vacío: la cuenta compartida de MonitorEO), **Connect**,
    **Authenticate…** y **Projects…** (tus proyectos registrados en Earth Engine).
  - **Region**: sobre qué se calcula.
  - **Variable and period** (variable y periodo): primero el tema (**Theme**: Vegetation, Water, Snow, Fire, Energy
    and temperature, Atmosphere, Climate, Terrain, Ecosystems o **All the variables**), y después la variable y el
    sensor de ese tema; periodo, otro periodo para comparar y temporada. Los temas **Earth Engine data (by its ID)** y
    **GEE Community Catalog** calculan, en lugar de una variable, cualquier imagen o colección de Earth Engine (ver
    [Datos de Earth Engine por su ID](#datos-de-earth-engine-por-su-id)).
  - **Pixel filters** (filtros de píxeles, plegado): los filtros por píxel (nubes, agua, nieve, aerosoles, Cloud
    Score+, nieve por su NDSI, corrección topográfica), la **Land cover mask** (máscara de usos del suelo, plegada;
    márcala para quitar algunos usos del suelo, como agua, urbano o cultivos, de todos los resultados, o para quedarte solo con algunos, ver
    [Conceptos](Conceptos#máscara-de-usos-del-suelo)) y **Only the pixels where**.
- **Series**: **Time series** (paso, métricas, las opciones plegadas del gráfico, **Chart**, y la lista de **Series**
  calculadas), **Trends (Mann-Kendall and Sen)** (tabla de la región o mapa por píxel, con las opciones plegadas del
  mapa, **Options of the map**: solo los píxeles significativos y rango de colores) y **Change map (LandTrendr)** (cuándo
  cambió cada píxel).
- **Maps** (mapas): **Map** (la variable resumida en el tiempo como capa, el color verdadero de sus imágenes o ambos,
  con sus colores plegados, **Colours**), **Area by class**, **Gradients (elevation bands and profiles)** y
  **Animation (timelapse)**.
- **Fire** (incendios): **Burn severity of a fire (dNBR, RBR or RdNBR)**, solo en el tema **Fire** (y con **All the
  variables**), como en la app de Earth Engine: índice, sensor y los periodos antes y después del incendio (ver
  [9. Severidad de un incendio](#9-severidad-de-un-incendio)).
- **Export** (exportar): **Export to Google Drive**, para mapas y series grandes.
- **About** (acerca de): descripción, agradecimientos y enlaces.

Cada opción tiene a su derecha un botón ⓘ: al pulsarlo, explica la opción en pocas líneas, con un enlace a su
sección de este manual. El de **Variable** describe además la variable elegida: unidad, píxel, fechas y qué filtros
se le pueden aplicar.

Los cálculos van en tareas de QGIS (barra de estado, abajo): QGIS no se bloquea mientras tanto y se pueden lanzar
varios a la vez. Los avisos salen en la barra de mensajes, sobre el mapa, y quedan en el panel **Mensajes de
registro** de QGIS (*Log Messages*).

<br clear="right">

## Tutorial: el NDVI del Parque Nacional de Sierra Nevada

### 1. Conectar

Con el campo **Project** vacío, MonitorEO calcula con su cuenta compartida: no hay que hacer nada más (**Connect**
lo comprueba). Para usar tu cuenta, escribe el identificador de tu proyecto de Earth Engine en **Project** y pulsa
**Connect**; la primera vez en el ordenador, pulsa antes **Authenticate…** e inicia sesión con tu cuenta de Google en
el navegador (ver [Instalación](#instalación)). El proyecto se recuerda para la próxima vez.

**Projects…** (junto a **Authenticate…**, y se abre solo después de autenticarte) muestra un menú con tus proyectos de
Google Cloud registrados en Earth Engine y **Shared account of MonitorEO (empty project)**: el que eliges va a
**Project**. Google no deja que MonitorEO liste todos tus proyectos, así que da los que encuentra (el de `earthengine
set_project`, los de la CLI de Google Cloud, el `ee-<usuario>` que crea el registro de Earth Engine, los de BigQuery y,
si uno de ellos tiene activada la API Resource Manager, todos), cada uno comprobado en Earth Engine sin calcular: si no
está el tuyo, escríbelo en **Project** ([Cuenta de Earth Engine](Cuenta-de-Earth-Engine#3-tu-proyecto-en-monitoreo)).

Con la cuenta compartida tienes tus **research EECUs** (100 EECU-h al mes, solo para investigación): cuando los gastas,
la cuenta compartida no calcula para ti hasta el mes siguiente. Cuando Earth Engine pone el proyecto en modo
restringido, la barra de mensajes lo avisa. El complemento no muestra los EECU gastados: su cuenta no era la de Earth
Engine ([Conceptos](Conceptos#eecu-y-research-eecus)).

### 2. Elegir la región

En **Region** hay estas opciones:

| Opción | Qué usa |
|---|---|
| **Layer (selected features or all)** | Una capa de polígonos del proyecto: las entidades seleccionadas o, si no hay, todas. **Name** es el campo con el nombre de cada polígono (el campo `name`, o `NAME`, se elige solo; vacío, sus números); cada uno da su propia serie. |
| **Map extent** | El rectángulo que se ve en el mapa |
| **Protected area (WDPA)** | Escribe parte del nombre, pulsa **Search** y elige el área en **Area**, con o sin tildes (si ningún nombre tiene el texto, salen los más parecidos, tras unos segundos); con **Ramsar only**, solo los sitios Ramsar. Con varias áreas (p. ej. un lugar y su control), pulsa **Add** con cada una elegida, buscando de nuevo entre una y otra: la región son las que aparecen bajo **Area**, cada una con su fila en las tablas y su línea en los gráficos; las del mismo nombre (la WDPA tiene seis *Sierra Nevada*, con otros límites), con su código WDPA. **Remove** quita la seleccionada y **Clear**, todas |
| **Administrative unit** | Escribe parte del nombre, elige **Level 1** (comunidades, regiones...) o **Level 2** (provincias, municipios...) de FAO GAUL 2025 y, si quieres, el país (ISO3), o **Level 3 · Municipalities (Spain)** (los [municipios de España](Conceptos#municipios-de-españa) del IGN: su nombre, con o sin tildes, o su código del INE; se encuentran al momento, sin Earth Engine), pulsa **Search** y elígela en **Unit**. Con varias unidades (p. ej. para comparar dos municipios), pulsa **Add** con cada una elegida, buscando de nuevo entre una y otra: la región son las que aparecen bajo **Unit**, todas del mismo nivel, cada una con su fila en las tablas y su línea en los gráficos; **Remove** quita la seleccionada y **Clear**, todas. La app de Earth Engine abre los parámetros de una sola unidad |
| **Country** | El código ISO3 de un país (p. ej. `ESP`): el país entero (es grande: usa MODIS o un píxel grueso) |
| **Ecoregion at the center of the map** | La ecorregión de RESOLVE 2017 del centro de la vista |
| **Biome at the center of the map** | El bioma de RESOLVE 2017 (la unión de sus ecorregiones) del centro de la vista, solo su parte en la vista del mapa |
| **Island at the center of the map** | La isla (de más de 1 km²) del centro de la vista |
| **Sea or ocean (IHO)** | Escribe parte del nombre en inglés de un océano o mar (p. ej. `Alboran`), pulsa **Search** (o Intro) y elígelo en **Sea**: hasta 30 de las 101 áreas marinas de la OHI ([océanos y mares](Conceptos#océanos-y-mares)), cada una con su área y su MRGID (*Alboran Sea · 54,482 km² (MRGID 3324)*); se encuentran al momento, sin Earth Engine |
| **Sea at the center of the map** | El área marina de la OHI del centro de la vista |
| **Burnt area (EFFIS)** | El perímetro oficial de un incendio del Sistema Europeo de Información sobre Incendios Forestales: el año del incendio (desde 2000; los de antes de 2016 tardan unos segundos más) y, si quieres, el área mínima (**min. ha**), pulsa **Search** y elígelo en **Burnt area** (los que tocan la extensión del mapa, primero los mayores, encontrados sin Earth Engine: [perímetros oficiales](Conceptos#perímetros-oficiales)). Si ya sabes su ID de EFFIS, escríbelo en **or its ID** (`8639`, o varios, `203085, 50364`) y pulsa Intro: se elige sin buscar y el mapa va a él; en los parámetros, `{"effis_id": ...}` |
| **Copernicus EMS activation** | El perímetro de una activación del Servicio de Gestión de Emergencias de Copernicus: su código (p. ej. `EMSR686`) y, si quieres, el número de un **AOI** (vacío: todos), el **Product** (gradación, si no la última delimitación; o uno de ellos) y un producto de **monitoring**; en los parámetros, `{"ems": {"code": ...}}` |

Un bioma entero abarca continentes, así que **Biome at the center of the map** se queda con su parte en la vista del
mapa (la región `{"biome_at": [lon, lat], "within": {"bbox": [...]}}`, con el centro y la extensión de la vista): aleja
el mapa para tener más de él, y calcula entonces con MODIS o con un píxel grueso. Para los píxeles de un bioma en un
país (al píxel de la capa BIOME), elige el país en **Country** y, en **Only the pixels where**, la capa
`BIOME · RESOLVE` con su clase (ver [Conceptos](Conceptos#biomas)).

Los océanos y mares son los de Marine Regions, los mismos que en las demás herramientas: los océanos son lo que queda de
ellos fuera de sus mares (el North Atlantic Ocean no tiene ni el mar del Norte ni el Mediterráneo), y el Mediterráneo
entero son varias áreas marinas (Alboran, Balearic, Tyrrhenian...); el panel toma un mar. En mar abierto solo tiene
datos la clorofila a de MODIS (`Chl-a`, sensor `Modis`); las demás variables son de tierra (Sentinel-2 y Landsat solo
ven las aguas costeras), y sus resultados sobre un mar lo avisan. Una región de más de 100 000 km² (un país, un bioma,
la mayoría de los mares) es un [área grande](Conceptos#áreas-grandes): sus estadísticas, series y mapas se calculan por
defecto en píxeles de 1 a 10 km, nunca más finos que los de los datos.

Para el tutorial: **Protected area (WDPA)**, escribe `Sierra Nevada`, **Search**, y en **Area** elige
*Sierra Nevada · Parque Nacional · ESP · 859 km² (WDPA 389011)*. Fíjate en la figura: el mismo nombre tiene también
un parque natural, una ZEC y una ZEPA, con límites distintos.

Si quieres, en el grupo **Pixel filters** (pestaña **Data**), el grupo **Land cover mask** quita de todos los resultados (mapas, series, tendencias,
comparaciones, exportaciones y la severidad de incendios) los píxeles de algunos usos del suelo, o deja solo los de algunos: márcalo y se despliega
con el mapa (**Map**: ESA WorldCover, Dynamic World, CORINE Land Cover o MODIS MCD12Q1, con su píxel y cobertura), su
año (**Year**), qué hacer con los píxeles (**Pixels**: **Leave out these land covers**, quitar los de estos usos, o
**Keep only these land covers**, dejar solo los de estos usos) y la lista **Land covers**, donde marcas los usos (para
quitar, agua y urbano por defecto). Bajo cada uso, la lista tiene las clases del mapa
elegido que son de él, con sus códigos: marcar el uso las marca todas, y puedes marcar solo algunas, como *312 Coniferous
forest* sin *324 Transitional woodland-shrub*, que CORINE tiene entre los árboles. Las clases marcadas son de ese mapa: con otro, solo quedan
marcados los usos generales. Un píxel queda
fuera, o se conserva, cuando esos usos, sumados, cubren la mitad o más de él ([Conceptos](Conceptos#máscara-de-usos-del-suelo)).

### 3. Elegir la variable y el periodo

- **Variable**: `NDVI · Sentinel-2 · 10 m · S2_SR_HARMONIZED`. Cada entrada dice el sensor, el píxel y la colección.
  Escribe en la lista para buscar por cualquier parte del texto; los otros nombres de una variable también cuentan: `NDMI`
  encuentra el LSWI, la misma fórmula. Intro toma la primera que encuentra, también de otro tema.
  La elevación y la pendiente (`ELEVATION · Copernicus` y `SLOPE · Copernicus`) y el índice topográfico de humedad
  (`TWI · MERIT Hydro`, 90 m, sin unidades: ver [Conceptos](Conceptos#twi-índice-topográfico-de-humedad)) son capas
  fijas, sin fechas: el periodo, las métricas, los filtros, la serie temporal y las tendencias salen en gris, y solo se
  calcula el mapa.
- El tema **Ecosystems** tiene las ecorregiones y los biomas de RESOLVE Ecoregions 2017 (`ECOREGION · RESOLVE` y
  `BIOME · RESOLVE`, 1 km): **capas categóricas**, también fijas, cuyos valores son códigos de clases, no cantidades. La
  ayuda ⓘ de **Variable** lo dice (*A categorical layer, of N classes*). Su mapa tiene el color de cada clase y la
  leyenda de las de la región, **Area by class** da la superficie de cada clase, **Gradients** usa sus clases como zonas
  y **Only the pixels where** guarda o quita algunas clases; no tienen perfil a lo largo de una línea (ver
  [Conceptos](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas)).
- **Period**: del `2023-06-01` al `2023-08-31` (el verano de 2023). **Whole record** (todo el registro) pone el primer y el
  último día de las imágenes de la variable (hasta hoy si siguen), p. ej. desde 1984 con Landsat, para una tendencia; elegir una variable no cambia
  el periodo por sí solo. El primer y el último año pueden estar incompletos. Un periodo que termina antes de la primera imagen de
  los datos, cae entre Landsat 5 y Landsat 8 o empieza después de hoy se rechaza, con sus fechas. Uno que empieza antes
  de la primera imagen (la reflectancia de superficie de Sentinel-2, nivel 2A, empieza el 2017-03-28) o termina después
  de la última de datos que terminaron se calcula con un aviso en la barra de mensajes y, en naranja, en la ventana del
  resultado (si son varios, en una línea, **⚠ 4 avisos: pulsa para leerlos**, que abre y cierra su lista), que dice también, bajo su primera línea y bajo su gráfica, de qué datos salen los valores (*Data:
  COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))*; ver
  [Conceptos](Conceptos#las-fechas-de-los-datos)).
- **Season**: con la casilla **only** y dos fechas `MM-DD`, solo esos días de cada año (útil en periodos de
  varios años).
- **Remove pixels with**: **clouds**, **water**, **snow** y **aerosols**, marcados por defecto. Al elegir una variable se desmarca y sale
  en gris el filtro de lo que mide: **snow** con el NDSI, **water** con el NDWI, la Chl-a y el NDCI, y **aerosols**
  con el ARSL; al elegir otra variable vuelven los que tenías. Con la frecuencia de nieve (SCF) y los días de nieve (SCD) son fijos: salen en gris, con **clouds** y
  **water** marcados, y al elegir otra variable vuelven los que tenías. La última casilla quita las nubes de Sentinel-2 con Cloud Score+; sin marcar,
  con la clasificación de escena (SCL) de Sentinel-2.
- **Water** (agua): qué agua quita el filtro **water**. Su primer elemento (por defecto) es el de cada análisis: el
  agua marcada en cada imagen, y el agua permanente del JRC Global Surface Water en la severidad de incendios; los
  otros eligen las marcas o el agua permanente para cualquier análisis. Las marcas confunden la ceniza oscura de un
  incendio con agua: tras un incendio, elige el agua permanente (ver [Filtros por píxel](Conceptos#filtros-por-píxel)).
  Sin marcar **water**, no se quita ninguna.
- **Snow also by its NDSI ≥ 0.4 (Sentinel-2, Landsat)** (nieve también por su NDSI): sin marcar por defecto. Marcada,
  cada imagen pierde además los píxeles con NDSI de 0,4 o más, los restos de nieve que no marca su banda de calidad (ver
  [Filtros por píxel](Conceptos#filtros-por-píxel)). Solo se activa con el filtro **snow** marcado, con las variables
  de Sentinel-2 y Landsat que no miden agua.
- **Topographic correction (Landsat)** (corrección topográfica): sin marcar por defecto. Marcada, la reflectancia de
  las imágenes de Landsat se corrige del efecto del relieve (SCS+C) antes de calcular la variable: en montaña, para
  comparar solanas y umbrías. Solo se activa con las variables de Landsat que son reflectancias (Sentinel-2 ya viene
  corregido). Cuándo usarla: [Corrección topográfica](Conceptos#corrección-topográfica).
- **View zenith angle of at most (degrees)** (solo los píxeles vistos con un ángulo cenital de
  visión de hasta tantos grados): marcada, con 40, por defecto. Solo para el NDWI y el LSWI diarios de MODIS
  (`MODIS/061/MOD09GA` y `MYD09GA`): cada imagen se queda con los píxeles vistos a esos grados o menos (banda
  `SensorZenith`); sin marcar, con todos los de la franja. Ver
  [NDWI y LSWI diarios de MODIS](Conceptos#ndwi-y-lswi-diarios-de-modis).

- **Only the pixels where** (solo los píxeles donde): hasta dos condiciones, cada una una variable entre un mínimo y un
  máximo (vacío: sin límite); por ejemplo `ELEVATION · Copernicus` entre `1500` y nada para los píxeles por encima de
  1.500 m, o `TWI · MERIT Hydro` con mínimo `10` para los fondos de valle húmedos. Una variable con fechas es su media
  en el **Period**. Las series, mapas, tendencias, comparaciones y exportaciones usan solo esos píxeles
  ([Conceptos](Conceptos#filtrar-el-área-de-estudio)).
  Con una capa categórica (`ECOREGION · RESOLVE` o `BIOME · RESOLVE`), la condición, en lugar del mínimo y el máximo,
  es **is one of the classes** (es una de las clases: solo esas) o **is none of the classes** (no es ninguna: sin
  ellas), con sus códigos separados por comas (**codes, e.g. 12, 4**); **Classes…** abre la lista de sus clases (código
  y nombre) y añade el código de la elegida. P. ej. `BIOME · RESOLVE` **is one of the classes** `12`: solo el bioma
  mediterráneo. Un píxel se guarda cuando las clases guardadas cubren la mitad de él o más.

### 4. Añadir el mapa

En el grupo **Map**: **Metric** `Median`, **Temporal aggregation** `Whole period` y **Add the layer to the map**.

Al terminar (alrededor de un minuto) aparece una capa con la mediana del NDVI de cada píxel, con la rampa de colores de
MonitorEO (estirada entre los percentiles 1 y 99 de sus valores: ver
[Los colores de los mapas](#los-colores-de-los-mapas)), y el mapa se centra en la región. Es un GeoTIFF temporal con los
valores: activa **Identificar objetos** (*Identify Features*) y pulsa en el mapa para ver el NDVI de un píxel (aquí, 0,65).

![QGIS con la mediana del NDVI de Sentinel-2 del verano de 2023 en el Parque Nacional de Sierra Nevada y el valor de un píxel en el panel Identificar resultados](images/qgis_mapa.png)

- El mapa va siempre a la resolución de los datos (de 1 a 10 km en un [área grande](Conceptos#áreas-grandes)), hasta 4
  millones de píxeles. Si la región necesita más, el plugin no
  calcula nada: antes de empezar, un aviso amarillo, que queda hasta que lo cierras, dice cuántos píxeles tendría el
  mapa, en qué porcentaje pasa del límite y qué cambiar: otro sensor de la misma variable cuyo mapa cabe (con su tamaño
  de píxel), una región con como mucho tal porcentaje de su extensión o **Export to Google Drive**, sin límite. Por
  ejemplo, el NDVI de Sentinel-2 del parque, a 10 m, tendría 24 millones de píxeles (un 500 % más): con Landsat (30 m)
  tiene unos 2,7 millones y cabe. El periodo no cambia el número de píxeles.
- El GeoTIFF va en la proyección UTM del centro de la región o, si la región abarca más de 40° de longitud (un bioma
  entero), en EPSG:6933, de igual área (ver [Conceptos](Conceptos#proyección-de-los-cálculos)).
- Una capa categórica (`ECOREGION` o `BIOME`) llega con el color de cada clase de las que hay en la región, con su
  código y su nombre en la leyenda de la capa (*12 Mediterranean Forests, Woodlands & Scrub*); **Identificar objetos**
  da el código de la clase de cada píxel. Su GeoTIFF guarda los códigos (en una exportación a Google Drive con
  una **Resolution** de más del doble de su píxel de 1 km, la clase mayoritaria).
- **Temporal aggregation**: `Whole period` (la métrica de todas las imágenes), `Each year, then between years` o `Each month,
  then between years` (la métrica de cada año o mes y después la **Metric between years**). P. ej. la mediana de los máximos
  anuales: Metric `Maximum`, `Each year, then between years`, Metric between years `Median`.
- **Metric**, **Metric of each step**, **Metric between years** y **Statistic of the region** ofrecen, para cualquier
  variable, `Mean`, `Median`, `Minimum`, `Maximum`, los percentiles 5, 10, 25, 75, 90 y 95, `Standard deviation` y
  `Coefficient of variation (%)` (100 × desviación típica / media; ver
  [Conceptos](Conceptos#desviación-típica-y-coeficiente-de-variación)). P. ej. cuánto cambia el NDVI medio de un año a
  otro: Metric `Mean`, `Each year, then between years`, Metric between years `Coefficient of variation (%)`.
- **Sum** (suma) está en las listas de la métrica de las imágenes (no en **Metric between years** ni en el estadístico)
  solo con las variables cuya suma es un total: la evapotranspiración (ET), la precipitación (PRECIP) y, del balance
  hídrico de TerraClimate, la evapotranspiración potencial y la real (PET, AET) y el déficit hídrico climático (CWD).
  P. ej. el total anual: **Step** `Annual` y **Metric of each step** `Sum`; en un mapa, Metric `Sum`, `Each year, then
  between years`, Metric between years `Mean`. La suma de las demás (NDVI, temperatura, agua del suelo) no significa nada.

**Layer** (capa) elige qué añade **Add the layer to the map**: el **Index** (el mapa de la variable, como arriba), su
**True colour (RGB)** (color verdadero) o **Both** (ambos). El color verdadero es un GeoTIFF temporal con las bandas
roja, verde y azul (`red`, `green`, `blue`): la reflectancia de superficie de las mismas imágenes (sensor, periodo,
temporada y filtros por píxel) y de los mismos píxeles (también los de **Only the pixels where**), con las mismas
**Metric**, **Temporal aggregation** y **Metric between years**, con las tres bandas estiradas juntas entre sus
percentiles 2 y 98 (o los de **Colour range**, si se cambian; ver
[Conceptos](Conceptos#color-verdadero-rgb-de-las-imágenes)). Con `Minimum` o `Maximum`, son
los colores de la imagen en la que la variable es más baja o más alta en cada píxel. Ayuda a leer el mapa de un índice:
si una caída del NBR es una zona quemada, suelo desnudo, nieve, agua o nubes que dejaron los filtros. Su capa lleva el
nombre del mapa seguido de `, true colour`; su resumen (*abstract*, la ayuda emergente en el panel **Capas**) da su
rango, *True colour (red, green, blue): reflectance from* mín. *to* máx., e **Identificar objetos** da la reflectancia
de cada banda. **Both** añade el color verdadero y, encima, el índice, en la misma rejilla: apaga el índice, o baja su
opacidad, para ver lo que hay debajo.

**Layer** sale en gris, en **Index**, con el motivo en su ayuda emergente, en las capas fijas (elevación, pendiente,
TWI, BIO, ecorregiones y biomas), en las variables sin color verdadero (el NDVI y el EVI de MODIS, el clima...: solo
lo tienen las de Sentinel-2 y Landsat y la frecuencia de nubes de MODIS) y con **Compare with** marcado (el mapa es
entonces la diferencia de dos periodos). Si con **Both** solo falla el color verdadero, un aviso lo dice y el índice se añade igualmente.

#### Los colores de los mapas

La rampa de colores de cada mapa se estira entre los percentiles 1 y 99 de sus propios valores en la región (ver
[Conceptos](Conceptos#colores-de-los-mapas)). **Colour range**, en los grupos **Map**, **Trends (Mann-Kendall and Sen)**
y **Animation (timelapse)**, la cambia: los dos percentiles (bajo y alto, con hasta dos decimales; p. ej. 2 y 98, o 5 y
95 para más contraste, 0 y 100 para todo el rango) y, opcionales, **min** y **max**, los valores del primer y del último
color en la unidad del mapa (con uno solo, el otro extremo sale de su percentil; si pasa del otro extremo, un error lo
dice: ver [Problemas frecuentes](Problemas-frecuentes#datos)). La leyenda de la capa y sus metadatos (**Propiedades de
la capa → Información**) dicen el rango y cómo se estiró, p. ej. *colours from 0.12 to 0.85 (stretched between the
percentiles 2 and 98 of ...)*.

- Con **Compare with**, la diferencia y, en **Trends**, la pendiente de Sen se pintan simétricas en torno a 0, hasta el
  mayor de sus dos percentiles en valor absoluto (con un solo extremo dado, el otro es su simétrico); la τ y el p-valor
  mantienen sus escalas fijas.
- Con **Layer** `True colour (RGB)` solo, los percentiles (si se cambian; si no, 2 y 98) y el min y el max son los de la
  reflectancia de las tres bandas; con **Both**, **Colour range** es el del índice, y el color verdadero mantiene sus
  percentiles 2 y 98.
- **Same colours in every map of a series**, en el grupo **Map**: marcada (por
  defecto), todos los mapas que añade **Add to the map** desde la ventana de una serie o de unas tendencias tienen los
  colores del primero, para poder compararlos, como los fotogramas de una animación; sin marcar, cada uno los suyos.
- Las capas categóricas (usos del suelo, `ECOREGION`, `BIOME`) mantienen el color de cada clase, y la severidad de
  incendios sus clases y el rango fijo del RBR.

Por ejemplo, el NDVI del verano entre sus percentiles 2 y 98: escribe `2` y `98` en **Colour range** del grupo **Map** y
pulsa **Add the layer to the map**.

**Figure (print layout)…** (figura), junto a **Add the layer to the map**, hace una composición de impresión del mapa
del lienzo para un informe o un artículo: el mapa con una retícula de coordenadas, la leyenda, una barra de escala, una
flecha del norte, el título y los créditos de los datos (primero, de qué datos salen los valores: *Data: ...*) con la
cita de MonitorEO; edítala y expórtala en PDF, PNG o SVG desde su ventana (ver
[Conceptos](Conceptos#figuras-de-los-mapas)).

### 5. Calcular la serie temporal

En **Time series**: **Step** `Monthly`, **Metric of each step** `Mean` (de las imágenes de cada mes, en cada
píxel) y **Statistic of the region** `Mean` (de los píxeles de la región). Cambia el periodo a `2022-01-01` –
`2023-12-31` y pulsa **Compute the time series**.

Se abre una ventana con la gráfica, la tabla (con las imágenes y los píxeles válidos de cada valor) y los botones
**Save CSV…** y **Save chart…**. La línea entre la gráfica y la tabla se arrastra para dar más sitio a una o a otra (en
todas las ventanas de resultados). En un QGIS sin matplotlib (el de conda-forge), el complemento dibuja él mismo las
gráficas de las series y de las anomalías, y las demás ventanas dicen que la suya lo necesita
(ver [Problemas frecuentes](Problemas-frecuentes#qgis)). Cada serie calculada queda en la lista **Series**: elige una y pulsa
**Show** para abrir su ventana otra vez. Los días de nieve (SCD) se dibujan con una barra por paso; con **Step**
`Daily (days with images)`, una barra y una fila de la tabla por día con imágenes: la parte de sus píxeles sin nubes con
nieve, de 0 a 1 día.

Pasos: `Monthly`, `Annual`, `16 days` o `Daily (days with images)`. Con una capa de varios polígonos, hay una línea
por polígono.

**Count images and observations** (contar imágenes y observaciones), debajo, cuenta antes de calcular una serie: las
imágenes de la variable en cada paso del **Step** y sus observaciones válidas (tras los filtros por píxel) por píxel con
datos, como barras,
y la fracción de la región con al menos una, como línea (ver
[Cuántas imágenes tiene un periodo](Conceptos#cuántas-imágenes-tiene-un-periodo)). Su ventana trae el resumen de cada
polígono de la región y la tabla de cada paso (también con las observaciones por píxel de toda la región), y **Save CSV…**.

La clorofila a de MODIS (`Chl-a`) tiene dos entradas en **Variable**, **MODIS-Aqua/L3SMI** y **MODIS-Terra/L3SMI**,
por su colección; al aplicar parámetros o cambiar de tema se mantiene la elegida. Con un perfil por día del año y una
variable en el eje derecho, **View zenith angle of at most (degrees)** se le aplica también
cuando es el NDWI o el LSWI diario de MODIS.

**El mapa de cada fecha**: en la ventana de la serie, **Map of** ofrece el mapa de todo el periodo y el de cada fecha de
la serie: cada mes, año o bloque de 16 días según el **Step** (con el paso diario, cada mes; solo los que tienen
imágenes de los datos: ninguno antes de la primera imagen ni después de hoy), con la **Metric of each step**. Elige uno
y pulsa **Add to the map**. Llega como GeoTIFF con valores, en un grupo de capas con el nombre de la serie, con los
colores del primero, para poder compararlos (**Same colours in every map of a series**, marcada por defecto)
o, sin marcar, con sus propios colores (los percentiles de **Colour range** del grupo **Map**). Los de cada fecha llevan sus días en el
**Controlador temporal** (*Temporal Controller*) de QGIS: con varias fechas añadidas, el controlador las muestra una
tras otra, como una animación.

Si la variable tiene color verdadero, la fila es **Map of** [fecha] **Layer** [**Index** | **True colour (RGB)** |
**Both**] **Add to the map**, como en [4. Añadir el mapa](#4-añadir-el-mapa). El color verdadero de una fecha va al
mismo grupo, debajo de su índice (p. ej. *NDVI Sentinel-2 · Jun 2021 · true colour*), con los mismos días en el
Controlador temporal; con **Same colours in every map of a series** marcada (por defecto), todos los colores verdaderos de
la serie se estiran como el primero, para poder comparar sus fechas. Las ventanas de las tendencias, las comparaciones y
las severidades de incendios no tienen **Layer**.

Con **Chart: a line per year, over the days of the year** (una línea por año) marcada (y un paso más corto que un año),
la ventana de la serie tiene una línea por año de enero a diciembre, para comparar los años (ver
[Conceptos](Conceptos#una-línea-por-año-sobre-los-días-del-año)).

Debajo, **Between years** (entre años) y **Right axis** (eje derecho) hacen en cambio el **perfil estacional**, una
línea por variable (ver [Conceptos](Conceptos#perfil-estacional-de-una-o-dos-variables)):

- **Between years**: **A line per year** (como antes) o la métrica entre años de los valores de cada paso del año (cada
  mes, periodo de 16 días o día): **Mean**, **Median**, **Minimum**, **Maximum**, **Percentile 25**, **Percentile 75**,
  **Standard deviation** (muestral, n − 1) o **Coefficient of variation (%)**. P. ej. **Median** con el paso mensual da
  la mediana de los valores de cada mes en los años del periodo.
- **Right axis**: **None**, o una segunda variable del catálogo con fechas, p. ej. `NDVI (Sentinel-2)`, calculada como
  la del grupo **Variable** (la misma región, periodo, temporada, paso, métrica de cada paso, estadístico de la región,
  **Remove pixels with**, **Only the pixels where** y **Land cover mask**) y dibujada en un eje y a la derecha. Con la
  SCF o la CF en **Variable**, cuyos filtros son fijos (en gris), toma los filtros marcados antes de elegirlas. Con una
  variable aquí, **Between years** es una métrica (**Median**, si era **A line per year**), y volver a **A line per
  year** deja **Right axis** en **None**. Una variable con varias colecciones tiene un elemento por cada una, con su
  colección, primero la que tiene sin colección: p. ej. `NDWI (Modis, MODIS/061/MOD09A1)` (Terra) y
  `NDWI (Modis, MODIS/061/MYD09A1)` (Aqua), que puede ir en el eje derecho del NDWI de Terra.
  Las variables que no se pueden calcular con la métrica de las imágenes salen en gris: SCD solo con **Days (snow
  cover)**, SMOD solo con **Melt-out day (snow)**, la SCF y la CF solo con la media, ninguna otra con esas dos, ni la
  GPP ni la NPP (una imagen por año), y no la propia variable de **Variable**. Con el paso anual (SMOD, GPP y NPP solo
  tienen ese), **Line per year** sale en gris, y también
  **Each month, then between years** en **Temporal aggregation**.

La ventana de la serie dibuja una línea por variable sobre los días del año: la primera azul en el eje izquierdo, la
otra roja en el eje derecho, cada eje del color de su línea y del mínimo al máximo de los valores de su variable, un
panel para cada uno de los cuatro primeros polígonos (sin matplotlib en QGIS, un trazo para
cada polígono). Su tabla (**Region**, **Variable**, **Step of the year**, **Day of the year**, **Value**, **Unit** y
**Years**, los que tienen valor) y su CSV (**Save CSV…**) son el perfil, lo que muestra el gráfico. Cada variable
toma los filtros por píxel que elegiste, sin el de lo que mide: con el NDSI de Sentinel-2 y el NDVI, el NDSI conserva su
nieve y el NDVI se calcula sin ella, en cualquiera de los dos ejes (como `quality={'snow': 'auto'}` en Python, R o el
asistente).

**Control ring** (anillo de control, en la fila de **Line per year**), con su **gap** (separación) y **width** (anchura)
en metros (150 y 1500 por defecto), calcula también la serie de un anillo alrededor de la región, fuera de ella, como control con los mismos
filtros (una segunda línea; `ring` en los parámetros; no con **Compare with** ni **Line per year**). **Leave out of the ring** (excluir del anillo) quita los otros incendios: `effis` para todas las demás áreas
quemadas de EFFIS del anillo (con una de EFFIS como región), sus ID (`203085, 50364`, los que da el aviso) o una región
en JSON. Ver [Conceptos](Conceptos#el-anillo-de-control).

### 6. Tendencias

¿Ha cambiado la vegetación del parque en los últimos 20 años, y en qué meses? Para series largas conviene MODIS
(desde 2000): elige `EVI · Modis · 250 m · MOD13Q1` o el NDVI, periodo `2005-01-01` – `2024-12-31`.

En **Trends (Mann-Kendall and Sen)**: **Parts of the year** `Months`, **Metric of each year** `Mean` y **Trend table of the region**. La ventana muestra, para cada mes, sus valores de cada año con la recta de Sen, y la
tabla con la tendencia de cada mes: años con datos, τ de Kendall, Z, p-valor, si es significativa (p < 0,05),
pendiente de Sen por año y valor inicial.

![Ventana de tendencias mensuales del EVI de MODIS de 2005 a 2024 en el Parque Nacional de Sierra Nevada](images/qgis_tendencias.png)

En el ejemplo, el EVI sube en casi todos los meses, pero solo de forma significativa en agosto y septiembre.

La tabla da además **p (MK-AR1)**, el valor p corregido si cada año depende del anterior, y **φ (MK-AR1)**, cuánto depende (de 0 a
0,99); un aviso dice qué tendencias dejan de ser significativas.

Con **Year** en **Parts of the year** y la media o la mediana en **Metric of each year**, la tabla trae también la tendencia con la otra
(**Other metric**, su pendiente y su p), y un aviso si cambia el signo o la significación. Ver [Conceptos](Conceptos#depende-la-tendencia-de-la-métrica-de-cada-año).

Con 20 años con datos o más, la tabla dice además si la pendiente cambia dentro del periodo, p. ej. una subida que se paró hace años:
**Changes about** (el año, aproximado) y la pendiente de Sen y su p hasta entonces (**until then**) y desde entonces (**since then**), que es lo que
pasa ahora. Un aviso lo dice con palabras y la gráfica dibuja las dos rectas. Ver [Conceptos](Conceptos#cambia-la-tendencia-dentro-del-periodo).

**Test**: `Mann-Kendall`, o corregido por la autocorrelación de los valores anuales, `MK-AR1 (dependent years)` (el
recomendado), `Hamed-Rao (autocorrelation)` o `TFPW (pre-whitening)`, que con pocos años dan más tendencias falsas (la tabla
añade n/n\* o r1); para la tabla, el mapa y **Compute the areas** de la
tendencia. Ver [Conceptos](Conceptos#valores-anuales-autocorrelacionados-mk-ar1-hamed-rao-y-tfpw).

**Trend map**: elige la **Part of the year of the map** (un mes, un bloque de 16 días o el año), marca si quieres
**only pixels with a significant trend (p < 0.05)**, u **or significant with FDR q =** (0,1
por defecto: ver [Conceptos](Conceptos#tasa-de-falsos-descubrimientos-de-los-mapas-de-tendencia); el nombre de la capa
da su umbral p\* y los píxeles que quedan), y pulsa **Trend map**. Se añade un GeoTIFF con seis
bandas por píxel: pendiente de Sen (la que se pinta, de rojo, descenso, a verde, aumento, o de azul a rojo en una temperatura, simétrica en torno a 0
hasta el mayor de sus percentiles de **Colour range** en valor absoluto), τ, Z, p-valor, valor inicial y número de
años. **Identificar objetos** da las seis. **Years with data** deja fuera los píxeles con menos años
(**automatic**: 8 en un periodo largo), y un aviso dice cuántos (ver [Conceptos](Conceptos#tendencias-estacionales-mann-kendall-y-sen)).

También desde la ventana de las tendencias: **Map of** ofrece la tendencia anual (la de los valores de cada año) y,
con **Parts of the year** `Months` o `16 days`, la de cada mes o bloque. Marca si quieres **Significant pixels only
(p < 0.05)** y pulsa **Add to the map**: se añade el mismo GeoTIFF de seis bandas, en un grupo con el nombre de las
tendencias y con los colores de su primer mapa, para comparar los meses entre sí (**Same colours in every map of a
series or trends**, marcada por defecto) o, sin marcar, con sus propios colores (los de **Colour range** del grupo
**Trends**).

Con **Parts of the year** `The year`, **Deseasonalize** (desestacionalizar) calcula cada año con sus anomalías
mensuales, todos los meses con el mismo peso, en la tabla y en cada píxel del mapa, para que un año con huecos en
invierno o en verano no quede sesgado (`deseasonalize` en los parámetros).

**Without the tide (yearly mean)** (sin la marea), en la serie temporal (paso anual) y la tabla de tendencias de Sentinel-2 y Landsat,
quita el ciclo de la marea de los valores anuales de una marisma o un llano intermareal, si las imágenes lo muestran (`tide` en los
parámetros; ver [Conceptos](Conceptos#mareas)).

**Table by zones** (Tabla por zonas: **by the bands of Gradients**) da la tendencia de cada franja de altitud, clase o uso del
suelo elegido en **Bands of**, en el grupo **Gradients**, y una segunda tabla con la tendencia de la diferencia entre cada par
(**Save differences...** la guarda). En la ventana del resultado, cada tabla está en una pestaña bajo la gráfica (**Trends** y
**Differences between the zones**). Solo la segunda tabla dice si las zonas son distintas, no cuáles son significativas: ver
[Conceptos](Conceptos#tendencias-por-zonas-depende-la-tendencia-de-la-altitud).

Cómo se calculan y cómo leerlas: [Conceptos](Conceptos#tendencias-estacionales-mann-kendall-y-sen).

### 7. Comparar dos periodos

Marca **Compare with: other period** y elige sus fechas. El **Period** de arriba es el de referencia. Por ejemplo,
referencia `2005-01-01` – `2009-12-31` y otro periodo `2020-01-01` – `2024-12-31`. Con la casilla marcada:

- **Compute the time series** compara los dos periodos: la media de cada mes (o 16 días, o año, según el **Step**)
  en cada periodo, en azul la referencia y en rojo el otro, con la tabla de valores, diferencias y desviaciones
  típicas entre años. Con **Step** `Annual`, la gráfica tiene el valor de cada año y la media de cada periodo.
- **Add the layer to the map** añade la diferencia (otro − referencia) de la métrica del mapa, con las bandas
  `difference`, `reference` y `other`; con **Standardized** marcada (grupo **Map**), la diferencia en anomalías
  estandarizadas (z) de los valores anuales (`z` en los parámetros; ver [Conceptos](Conceptos#anomalías-estandarizadas)).
  Con **only significant pixels: FDR q =** (junto a **Standardized**, con su q, p. ej. 0,1),
  solo los píxeles cuya diferencia es significativa (`fdr` en los parámetros; ver
  [Conceptos](Conceptos#comparación-de-dos-periodos)). Con **against the line of the reference years** (bajo **Standardized**; una referencia de al menos 4 años), el otro periodo frente a la predicción de la
  recta de los años de referencia en vez de su media (`detrend` en los parámetros).

### 8. Exportar a Google Drive

Para regiones grandes a resolución completa o series muy largas: **Resolution** (vacía, la de los datos), **Drive folder** y **Map (GeoTIFF)** o **Series (CSV)**. El panel sigue la tarea de Earth Engine y avisa al terminar. Si
tienes Google Drive para escritorio, el GeoTIFF se carga en el proyecto en cuanto se sincroniza. Exportar necesita
tu cuenta y tu proyecto: con la cuenta compartida de MonitorEO no se puede, porque los ficheros van al Drive de la
cuenta que calcula.

### 9. Severidad de un incendio

El incendio de agosto de 2023 en el Parque Nacional del Teide, como en el [paquete de Python](Python#severidad-de-un-incendio)
(ver [Conceptos](Conceptos#severidad-de-incendios-dnbr)):

1. **Region**: **Protected area (WDPA)**, busca `Teide` y elige en **Area** el parque nacional *El Teide* (WDPA
   389013).
2. El grupo **Burn severity of a fire (dNBR, RBR or RdNBR)**, en la pestaña **Fire**, está con todos los temas: se
   despliega al elegir el tema **Fire** y se pliega al dejarlo (pulsa su título para abrirlo o cerrarlo). **Metric of
   the images** (**Median** por defecto; también la media, el mínimo, el máximo o un percentil) es la métrica de las
   imágenes de cada periodo en cada píxel, y **Season**, con **only**, se queda con los mismos días de cada año (MM-DD)
   en los dos periodos: en los parámetros, `metric` y `season`.
3. **Index**: **dNBR (USGS classes)**. **Sensor**: **Sentinel-2 (20 m)** (**Landsat (30 m)** para incendios
   anteriores a 2017).
4. **Before the fire**: `2023-05-15` a `2023-08-14`; **After the fire**: `2023-09-15` a `2023-11-30` (las fechas que
   trae el panel la primera vez). Cada periodo es la mediana de sus imágenes en cada píxel, con los filtros por píxel
   que elegiste en el grupo **Pixel filters** y su **Only the pixels where** (calculado sobre el periodo antes del
   incendio).
5. **Compute the severity**.

Se abre una ventana con las hectáreas de cada clase del USGS sobre cada polígono de la región, cada clase con su color,
y la superficie quemada (dNBR ≥ 0,1), y el tamaño de los píxeles que ha usado. Usa siempre los píxeles de los datos: como los mapas, en regiones
de más de 4 millones de píxeles no calcula nada y avisa de qué cambiar. Por eso da las mismas hectáreas que las
demás herramientas (803,3 ha quemadas en la [línea de comandos](Línea-de-comandos#severidad-de-un-incendio), con píxeles de 20 m). Trae las referencias que citar y los botones **Save CSV…** y **Save GeoTIFF…**. Al mapa llega
la capa del GeoTIFF con la banda `severity` dibujada con las clases y colores del USGS, como en las demás herramientas
de MonitorEO, y sus nombres y su dNBR en la leyenda de la capa; tiene también las bandas `dnbr`, `nbr_before` y
`nbr_after`, que muestra **Identificar objetos**.

Con los tres índices, la ventana dice también las hectáreas de cada polígono sin datos en alguno de los dos periodos, que no están
en las demás cifras, y desde el 5 % sale un aviso ([Conceptos](Conceptos#severidad-de-incendios-dnbr)).

Con **Index** > **RBR (continuous, no classes)**, la ventana da la media, mediana, desviación típica, coeficiente de
variación (%), percentiles 10 y 90, mínimo, máximo y hectáreas con datos del RBR, y la capa, su banda `rbr` del rojo (quemado) al verde (rebrote), de −0,5 a 0,5 (ver
[Conceptos](Conceptos#rbr-relativized-burn-ratio)). El resultado queda en la lista **Series** del grupo **Time
series**, para volver a abrir su ventana.

Con **Index** > **RdNBR (Miller & Thode 2007 classes)**, el dNBR relativo de Miller y Thode (2007) (ver
[Conceptos](Conceptos#rdnbr-dnbr-relativo-miller-y-thode-2007)), la ventana da las hectáreas de cada clase del
artículo sobre cada polígono de la región (*Unchanged*, *Low severity*, *Moderate severity* y *High severity*), cada
una con su color, la superficie que cambió (*changed area*, RdNBR ≥ 0,069) y, debajo, la media, mediana, desviación
típica, coeficiente de variación (%), percentiles 10 y 90, mínimo y máximo del RdNBR. La capa tiene su banda `severity` dibujada con las clases y sus colores, con sus
nombres y su RdNBR en la leyenda (*High severity (RdNBR ≥ 0.641)*), y las bandas `rdnbr`, `dnbr`, `nbr_before` y
`nbr_after`. Sus clases se calibraron un año después del incendio: da un periodo **After the fire** de alrededor de
un año después, en la misma época del año que el periodo antes (para el incendio del Teide, `2024-05-15` a
`2024-08-14`). Solo con este índice, **Sensor** ofrece también **MODIS Terra (500 m)** (desde 2000) y **MODIS Aqua
(500 m)** (desde julio de 2002), para incendios grandes o cuando las nubes dejan pocas imágenes de los otros; con
MODIS las clases son aproximadas, porque un píxel de 500 m mezcla tierra quemada y sin quemar. Al volver al dNBR o
al RBR, MODIS deja de ofrecerse.

Con **Perimeter** > **polygons of the burned area** (marcada por defecto), el resultado añade también el
**perímetro de la superficie quemada**: una capa de polígonos con solo su contorno, sobre la de la severidad, con las
hectáreas de cada polígono de la región en la ventana del resultado y **Save perimeter…** para guardarla en
GeoPackage. Elígela en **Region** > **Layer** para calcular otros análisis dentro del incendio (p. ej. la serie del
NDVI de los años después). **Burned from** es el valor del índice desde el que un píxel está quemado (vacío: el de sus
clases, dNBR 0,1 o RdNBR 0,069; con el RBR hay que escribirlo) y **smallest**, el parche quemado más pequeño que se
guarda y la isla sin quemar más pequeña que queda como hueco (1 ha por defecto). Ver
[Conceptos](Conceptos#perímetro-de-la-superficie-quemada).

### 10. Superficie por clase

El grupo **Area by class** da las hectáreas y el % de cada clase sobre cada polígono de la región, en una ventana con su
gráfico y su tabla (**Save CSV…** con su README). **Classes of** (clases de): un **Land cover map** (mapa de usos del
suelo, con su **Map and year**), las **Classes of the variable** cortada en los **Breaks** (p. ej. `1500, 2000, 2500` con
ELEVATION, con las opciones del grupo **Map**) o la **Trend of the variable** (con las opciones del grupo **Trends**:
disminución significativa, sin tendencia significativa, aumento significativo). Con un mapa de usos del suelo,
**changes to** (cambios hasta) otro año da sus cambios: las hectáreas de cada par de clases (primero las que cambiaron), la
superficie que cambió y la que no, un diagrama de Sankey y, con CORINE, las hectáreas distintas entre cada dos mapas seguidos,
con un aviso (ver [Conceptos](Conceptos#cambios-de-un-mapa-de-usos-del-suelo)). Con
`ECOREGION · RESOLVE` o `BIOME · RESOLVE` como variable (tema **Ecosystems**), **Classes of a categorical layer (the
variable)** da sus propias clases con superficie en la región, cada una con su color: las ecorregiones con su bioma, o
los biomas (sin **Breaks**). Ver [Conceptos](Conceptos#superficie-por-clase).

Un gráfico de varios paneles, como el de tres clases por año, ocupa todo el ancho de la ventana, que se abre tan alta como deja la
pantalla: desplázate para ver los demás paneles, o arrastra el separador entre el gráfico y la tabla.

Con la **Trend of the variable**, la ventana dice encima de la tabla cuántas hectáreas daría solo el azar. Si en **Trends** está marcado **or significant
with FDR q =**, las clases son las significativas con esa tasa de falsos descubrimientos, y dice cuántas de sus hectáreas se espera
que sean falsas (ver [Conceptos](Conceptos#hectáreas-esperadas-por-azar-en-la-tendencia)).

Con los **Breaks**, **A table of** (una tabla de) da las hectáreas de cada clase en todo el periodo o en **cada año**, **mes** o
**16 días** (solo de la **Season**, si está marcada), con un gráfico en el tiempo y, encima, el primer paso, el menor, el mayor
y el último de cada clase, con la tendencia si son 10 años o más: p. ej. el agua de un embalse cada septiembre con NDWI, corte `0` y *Each year*. Ver
[Conceptos](Conceptos#superficie-por-clase-en-el-tiempo).

### 11. Gradientes: franjas de altitud y perfiles

El grupo **Gradients**: **Bands of** (franjas de) una capa fija (ELEVATION por defecto) cortada en los valores escritos, y
**Statistics of each band** da los percentiles 25, 50 y 75 y la media del mapa de la variable (con las opciones del grupo
**Map**) en cada franja, en una ventana con su tabla y su gráfico; **Line** es una capa de líneas (dibuja una en una capa
temporal nueva) y **Profile along the line** da el mapa y la elevación a lo largo de su línea seleccionada (o de la
primera). Las capas fijas de **Bands of** son la elevación, la pendiente, el TWI (`TWI · MERIT Hydro`, p. ej.
`8, 12` para separar laderas, zonas intermedias y fondos de valle húmedos) y las variables de WorldClim, y también las
capas categóricas `ECOREGION · RESOLVE` y `BIOME · RESOLVE`: con ellas los cortes salen en gris y cada una de sus clases
en la región es una zona (la variable en cada ecorregión o bioma). Una capa categórica como variable da la clase
mayoritaria de cada zona, y no tiene perfil a lo largo de una línea. Con un mapa de usos del suelo (WorldCover,
CORINE...) y su año, en el lugar de los cortes, cada uno de sus usos generales en la región es una zona. Ver
[Conceptos](Conceptos#gradientes-franjas-de-altitud-y-perfiles). Con la casilla de **Bands of** sin marcar, **Statistics
of the region or each band** da las estadísticas del mapa en toda la región, sin franjas: media, desviación típica,
coeficiente de variación (%), mínimo, percentiles 5, 50 y 95, máximo y píxeles con valor (`region_stats` sin `zones`).

### 12. Animación (timelapse)

El grupo **Animation (timelapse)** hace un GIF de la variable sobre la región y el periodo, con **A frame per** (un
fotograma por) año, mes, 16 días o día con imágenes, la **Metric of each frame** (métrica de cada fotograma) y su
**Speed** (fotogramas por segundo, 1 por defecto): **Make the animation** abre una ventana que lo reproduce, con la fecha, el primer
día y las imágenes de cada fotograma, y **Save GIF…** lo guarda con su README. Con **Same colours in every frame** marcada
(por defecto) o con **min** y **max**, todos los fotogramas tienen los mismos colores, para poder compararlos: del
menor al mayor de los percentiles de **Colour range** (1 y 99 por defecto) de todos los fotogramas. Sin marcar, cada fotograma tiene sus propios colores, entre los
percentiles de sus propios valores, y la tabla de la ventana da su rango (**Colours from**, **Colours to**). En cada uno van escritos su fecha, título, escala de colores y créditos; los píxeles sin
datos en un fotograma quedan en gris claro. Tarda unos minutos (Earth Engine calcula cada fotograma), como mucho 120
fotogramas. Las capas fijas (elevación, pendiente, TWI, WorldClim, ecorregiones y biomas) no tienen animación. Ver
[Conceptos](Conceptos#animaciones-timelapses).

### 13. Anomalías estandarizadas (z)

¿Fue el verano de un año anormalmente seco? El grupo **Standardized anomalies (z)**, con el **Step**, la **Metric of
each step** y el **Statistic of the region** de **Time series**: un **Reference period** (periodo de referencia; al menos
3 años, con dos fechas o dos años, `2001` y `2020`; vacío: todo el periodo; uno que empieza antes que el periodo hace que la serie empiece con él) y un **Threshold |z|** (umbral, 1,5 por defecto). La línea
**Metric: ... (from Time series)** dice qué métrica toma (también en la recuperación). **Compute the
anomalies** abre una ventana con un gráfico de barras de la z de cada paso (su valor menos la media de la misma parte
del año en la referencia, dividido por su desviación típica) con líneas en ± el umbral, la tabla de las anomalías y la
de los episodios (pasos seguidos más allá del umbral con el mismo signo: inicio, fin, pasos, pico, intensidad y z
media), con **Save CSV…** y **Save episodes…**. **Map of** lista los episodios (el de mayor intensidad primero): **Add to the
map** añade dónde fue el episodio elegido, la anomalía estandarizada de cada píxel en sus días frente a los años de
referencia (un GeoTIFF, como una comparación de periodos en z). Ver [Conceptos](Conceptos#anomalías-estandarizadas).

### 14. Recuperación tras una perturbación

El grupo **Recovery after a disturbance**: el **Event** (evento, AAAA-MM-DD, p. ej. el día de un incendio), su **Step**
(`Monthly`, `16 days` o `Annual`), los **Years of the reference** (años de referencia) antes de él (3 por defecto), el
**Equilibrium** (equilibrio, 0,05) y la **Direction** (dirección del cambio: `That of the first year`, la del primer año,
por defecto, `Decrease` o `Increase`; dala cuando se conoce, p. ej. un descenso del NDVI tras un incendio o una helada,
porque un invierno con nieve puede invertir la del primer año; ver
[Conceptos](Conceptos#recuperación-tras-una-perturbación)). **Compute the recovery** toma el periodo, la temporada, la métrica, el estadístico y
los filtros de píxeles del panel, y abre una ventana con la serie de la región afectada sin su estacionalidad, su
tendencia, el intervalo de referencia y las métricas de Marcos et al. (2023) (dirección, S95, efecto mínimo, impacto en % y en MAD, DIT, RRT, RET y
parte recuperada), en una tabla y un gráfico. Con **Control ring** marcado, también las del anillo alrededor de la región
y la diferencia afectada − control (BACI): es la misma casilla que en **Time series**, donde se eligen su separación y su
anchura (en metros), y el grupo las muestra («on, 150 m + 1500 m»). O un control
propio: **Affected** y **Control** (afectada y control), los nombres de dos entidades de la capa de la región
(**Region → Layer**, en su campo de nombres), p. ej. las zonas de una receta; **Apply parameters** los rellena desde
`affected` y `control`, y toma una región `{"file": ...}` como la capa del proyecto que lee ese fichero, o añade el
fichero como capa. Ver [Conceptos](Conceptos#recuperación-tras-una-perturbación).

### 15. Mapa de cambios (LandTrendr)

El grupo **Change map (LandTrendr)**, en la pestaña **Series**, cartografía cuándo y cuánto cambió cada píxel: LandTrendr
une los valores de cada año con rectas, y el mapa da el primer año del cambio, su magnitud y los años que dura (ver
[Conceptos](Conceptos#el-mayor-cambio-de-cada-píxel-landtrendr)).

1. En **Data**, elige la variable, un **periodo largo** (15 años o más; al menos 6) y una **temporada** dentro del año
   natural, p. ej. el NBR de Landsat de 1985 a hoy, julio y agosto.
2. En el grupo, **Metric of each year** (la métrica de cada año, la mediana por defecto), **Direction** (la dirección:
   descenso, una pérdida, o aumento) y **Smallest change** (el cambio mínimo, en la unidad de la variable, p. ej. 0,1 de
   NBR). Todo píxel tiene algún cambio, también el ruido de uno sin perturbar: elígelo mirando un área sin perturbar.
3. Para los incendios y las cortas, **Years that it lasts, at most** (años que dura, como mucho) 3: si no, los tapa un
   descenso lento y mayor del mismo píxel. **Of several changes** toma el mayor, el más rápido o el último, y **Started
   from … to** solo los que empiezan en unos años. Las opciones plegadas (**Options of LandTrendr**) son para series
   cortas o recuperaciones rápidas.
4. **Change map** añade el GeoTIFF, coloreado por el primer año del cambio y con las demás bandas dentro, y abre una
   ventana con las hectáreas de cada año, los cambios bruscos (3 años como mucho) aparte de los graduales, y los avisos.
   Un año como **2011-2013** quiere decir que las imágenes tienen un hueco: el cambio empezó en uno de esos años.
   **≤ 1986** quiere decir que el cambio salió del primer año con datos: nadie vio su inicio, y sus hectáreas están en la
   columna **Start not seen (ha)** ([Conceptos](Conceptos#el-mayor-cambio-de-cada-píxel-landtrendr)). Para quedarte con
   los cambios cuyo inicio se vio, da los años del aviso en **Started from … to**.

Un cambio no es una perturbación, y sus hectáreas son las del mapa, sin sus errores: comprueba algunos con las imágenes
(**True colour**) o en el campo.

## Parámetros de un análisis

Los parámetros de cada análisis se pueden guardar y volver a aplicar, en el JSON que leen todas las herramientas de
MonitorEO ([Conceptos](Conceptos#parámetros-de-un-análisis)), para repetir un análisis exactamente, repetirlo cambiando
un campo, o llevarlo a Python, R, la línea de órdenes, el asistente o la app de Earth Engine:

- **Parameters ▾**, junto al botón de cada análisis: **Copy parameters** (al portapapeles) y **Save parameters…** (un
  fichero `.json`), con los campos del panel tal como los calcularía ese botón.
- **Apply parameters ▾**, bajo la versión del plugin: **Paste parameters** (del portapapeles) y **Open parameters…**
  (un fichero `.json`, guardado por cualquier herramienta, p. ej. el `….parameters.json` junto a los ficheros de un
  resultado). Rellenan el panel (región, variable, fechas, Compare with, estación, filtros por píxel, condiciones y las
  opciones del análisis) y muestran el grupo del análisis; nunca calculan: pulsa su botón.
- Lo que no se puede aplicar aparece en un aviso que queda hasta que lo cierras, cada cosa con su razón: un parámetro
  que esta versión no tiene, una variable que no está en el catálogo, un valor que una lista no tiene, una opción en
  gris para la variable o una región que el panel no tiene (una ecorregión por su código).
  En ese caso el panel se queda sin región y los análisis la piden: no calculan sobre la que había antes.
  Una capa que no está en el proyecto se añade como capa temporal, *Region of the parameters*, y
  también un rectángulo (`bbox`) con otra forma que la ventana del mapa.
- La ventana de cada resultado lista sus parámetros junto a las referencias, y tiene **Copy parameters** y **Save
  parameters…**; al guardar su CSV, GeoTIFF o animación se escribe también `<nombre>.parameters.json` a su lado.

## Datos de Earth Engine por su ID

Los temas **Earth Engine data (by its ID)** y **GEE Community Catalog**, en **Theme** después de **Ecosystems**, calculan
cualquier imagen o colección de imágenes de Earth Engine en lugar de una variable del catálogo (ver
[Conceptos](Conceptos#datos-de-earth-engine-por-su-id)). Con **Earth Engine data (by its ID)**, el grupo **Variable**
muestra, en lugar de la lista de variables:

- **Earth Engine ID**: el ID de la imagen o de la colección, como en la página del conjunto de datos
  (`IDAHO_EPSCOR/TERRACLIMATE`; también vale `ee.ImageCollection("IDAHO_EPSCOR/TERRACLIMATE")`, copiado de la
  página).
- **Read** (o Intro en el campo): lee en Earth Engine qué es el ID (una tarea de QGIS, con el proyecto del panel; no
  calcula nada) y rellena los campos de abajo.
- **Band**: las bandas del ID; también puedes escribir una (o, antes de **Read**, varias separadas por comas, para
  combinarlas).
- **Combine bands** (combinar bandas): **One band** (una banda, por defecto), **Sum of the bands** (la suma de las
  bandas) o **Mean of the bands** (su media) en cada píxel. Con la suma o la media, una vez leído el ID, **Band** pasa a
  ser **Bands**, una lista de las bandas leídas con su tamaño de píxel donde marcas dos o más (*check two or more
  bands*). La primera de las marcadas, en el orden de las bandas del ID, da los píxeles del resultado y rellena **Band
  scale**, **Band offset** y **Unit (UDUNITS)**, que valen para todas: cada banda × escala + desplazamiento y después
  su suma o su media, solo en los píxeles con datos en todas. Una
  nota en naranja avisa cuando las bandas marcadas tienen píxeles de distinto tamaño (se combinan sobre los de la
  primera) o sus fichas dan distintas unidades, escalas o desplazamientos (combina bandas de la misma magnitud). La
  unidad es la de cada banda: 12 bandas mensuales en mm suman mm (ver
  [Conceptos](Conceptos#varias-bandas-su-suma-o-su-media)).
- **Use as**: **Images with dates (collection)** (imágenes con fechas) o **Fixed image (image)** (imagen fija). **Read**
  lo elige: una colección con fechas, como imágenes con fechas; una imagen, o una colección de teselas sin fechas (un
  MDE), como imagen fija. Una imagen solo puede ser una imagen fija: entonces la lista sale en gris. Una colección de
  teselas sin fechas como imágenes con fechas da un error que dice que se use como imagen fija.
- **Band scale**, **Band offset** y **Unit (UDUNITS)**: los de la banda elegida, cuando su ficha en el catálogo de datos
  de Earth Engine los da; si no, léelos en la página del conjunto de datos y escríbelos (cuando la ficha da una unidad
  que no está en UDUNITS, el campo vacío la muestra). Vacíos, los valores tal como están guardados y sin unidad. La
  unidad se comprueba como en las demás herramientas: `°C` o `C` es `degC`, `unitless` es `1`, y el código de una
  variable (`NDVI`) no es una unidad.
- Debajo, el título, la fuente (Earth Engine data catalog, GEE Community Catalog o Earth Engine asset), el proveedor, la
  licencia, el enlace a su página, sus fechas y cómo se usa.

El complemento no tiene `terrain`: la pendiente o la orientación de un MDE que se da por su ID se calculan en
[Python](Python#13-otros-datos-de-earth-engine-por-su-id), [R](R#9-otros-datos-de-earth-engine-por-su-id), la
[línea de comandos](Línea-de-comandos#otros-datos-de-earth-engine-por-su-id) o con el
[asistente](Asistente#otros-datos-de-earth-engine) (la pendiente del MDE Copernicus es la variable `SLOPE` del tema
**Terrain**).

Los grupos de abajo funcionan como con una variable, salvo:

- **Remove pixels with** sale en gris: estos datos conservan solo su propia máscara.
- Con **Fixed image (image)**, como con la elevación, el periodo, las métricas, la serie temporal, las tendencias, la
  comparación y la exportación de series salen en gris: solo el mapa y su exportación a Google Drive.
- **Layer** se queda en **Index**: el color verdadero es solo para las variables del catálogo.
- **Only the pixels where** sigue: sus condiciones son variables del catálogo.
- Las bandas con clases o con bits (cubiertas del suelo, calidad) son códigos, no cantidades: su media o su mediana no
  significan nada; usa **Minimum** o **Maximum** (lo dice la ayuda ⓘ de **Earth Engine ID** y de **Band**).

Las capas y las ventanas de los resultados nombran el ID y la banda (*IDAHO_EPSCOR/TERRACLIMATE pr*) o las bandas
combinadas (*IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*), con la unidad indicada, y sus referencias son las de los
datos. Con la suma o la media y menos de dos bandas marcadas, el panel dice *Earth Engine data: check two or more bands
of {ID} to combine them (or choose One band in Combine bands)*; con varias bandas escritas en **Band** y **One band**,
*Earth Engine data: to combine the bands a, b of {ID}, choose Sum or Mean of the bands in Combine bands; or write one
band*.

**Ejemplo: la precipitación de TerraClimate en el Parque Nacional de Sierra Nevada.** **Theme** **Earth Engine data (by
its ID)**; **Earth Engine ID** `IDAHO_EPSCOR/TERRACLIMATE` y **Read**; **Band** `pr`; **Use as** **Images with dates
(collection)**; **Unit (UDUNITS)** `mm month-1` (**Read** da `mm`, los de cada mes); **Period** `1991-01-01` –
`2020-12-31`. **Compute the time series** con **Step** `Monthly` da la precipitación de cada mes y, en **Trends
(Mann-Kendall and Sen)**, **Parts of the year** `Months` dice si la de cada mes ha cambiado. La precipitación anual (la
suma de los 12 meses de cada año) necesita la métrica `sum`, que el complemento no ofrece con
los datos por su ID (sí con PRECIP del catálogo, también de TerraClimate): calcúlala en
[Python](Python#13-otros-datos-de-earth-engine-por-su-id), [R](R#9-otros-datos-de-earth-engine-por-su-id), la
[línea de comandos](Línea-de-comandos#otros-datos-de-earth-engine-por-su-id) o con el
[asistente](Asistente#otros-datos-de-earth-engine).

**Ejemplo: la temperatura media anual de WorldClim.** **Earth Engine ID** `WORLDCLIM/V1/BIO` y **Read**; **Band**
`bio01`; **Use as** **Fixed image (image)**; **Band scale** `0.1` y **Unit (UDUNITS)** `degC` (guardada en décimas de
grado: **Read** los rellena de su ficha); **Add the layer to the map**: el clima de 1960-1990, en °C.

**Ejemplo: la evapotranspiración potencial de TerraClimate, suma de dos bandas.** **Earth Engine ID**
`IDAHO_EPSCOR/TERRACLIMATE` y **Read**; **Combine bands** **Sum of the bands** y, en **Bands**, `aet` (evapotranspiración
real) y `def` (déficit hídrico climático), cuya suma es la evapotranspiración potencial; **Use as** **Images with dates
(collection)**; **Band scale** `0.1` y **Unit (UDUNITS)** `mm month-1`. **Compute the time series** da la de cada mes,
*IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*. Del mismo modo, `bio05` y `bio06` de `WORLDCLIM/V1/BIO` con **Mean of the
bands**, **Fixed image (image)**, escala `0.1` y `degC` dan la media de la temperatura máxima del mes más cálido y la
mínima del mes más frío.

### Buscar en el catálogo de datos de Earth Engine

En el tema **Earth Engine data (by its ID)**, **Search the catalog** (buscar en el catálogo) encuentra conjuntos del
catálogo de datos de Earth Engine por palabras en inglés: las colecciones con datos en el **Period** y las imágenes (capas
fijas, como `WORLDCLIM/V1/BIO`) de cualquier fecha, sobre la vista del mapa cuando es la región; elige uno en **Dataset**
y se lee su ID. Ver [Conceptos](Conceptos#buscar-en-el-catálogo-de-datos-de-earth-engine).

### Catálogo de la comunidad de GEE

Con el tema **GEE Community Catalog** salen dos listas más encima de **Earth Engine ID**:

- **Theme of the catalog**: los temas del [catálogo de la comunidad de GEE](Conceptos#catálogo-de-la-comunidad-de-gee),
  con cuántos conjuntos de datos tiene cada uno, de la copia de su índice en MonitorEO (sin Earth Engine).
- **Dataset**: los del tema. Al elegir uno, rellena **Earth Engine ID** y lo lee.

Después, como arriba. El índice no tiene unidades ni escalas: búscalas en la página del conjunto de datos (el enlace
bajo los campos) y escríbelas en **Band scale**, **Band offset** y **Unit (UDUNITS)**.

**Ejemplo: FABDEM.** **Theme of the catalog** *Elevation and Bathymetry*; **Dataset** *FABDEM (Forest And Buildings
removed Copernicus 30m DEM) (collection)*. **Read** encuentra una colección de teselas sin fechas, así que **Use as**
**Fixed image (image)**, y su banda `b1`. **Unit (UDUNITS)** `m` y **Add the layer to the map**: la elevación del suelo,
sin árboles ni edificios, con píxeles de 30 m. Su licencia es CC BY-NC-SA 4.0: solo para uso no comercial.

## Consejos

- **Empieza pequeño**: un año y paso mensual. Los periodos largos con Sentinel-2 sobre áreas grandes tardan minutos.
- **Repetir es rápido**: Earth Engine guarda en caché lo ya calculado.
- **Varias regiones a la vez**: selecciona varios polígonos de una capa y elige su campo de nombre.
- **Comprueba `Píxeles` e `Imágenes` en la tabla**: un mes con pocos píxeles válidos (nubes, nieve) es poco fiable.
- Los mapas se guardan en una carpeta temporal del sistema: para conservarlos, botón derecho sobre la capa >
  **Exportar > Guardar como…**.

Si algo falla: [Problemas frecuentes](Problemas-frecuentes#qgis).
