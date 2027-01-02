*[English version](Results-viewer)*

# Visor de resultados: publicar los análisis para que los vea cualquiera

El visor de resultados es una web estática con los análisis de seguimiento que publica el OBSNEV. Quien la visita
elige un informe en el catálogo y ve sus mapas y gráficos interactivos, sus textos y sus datos, **sin cuenta de Earth
Engine**: los resultados ya están calculados y se leen de ficheros, sin gastar la cuota de ningún proyecto.

Solo publican los **administradores** (el equipo del OBSNEV): el sitio no tiene cuentas ni formularios, y publica
quien puede escribir en la carpeta del sitio o en su repositorio. Esta página explica qué ve quien lo visita y cómo
se publica, se revisa y se mantiene.

El sitio público es **<https://monitoreo-obsnev.github.io/resultados/>**, del repositorio
[monitoreo-obsnev/resultados](https://github.com/monitoreo-obsnev/resultados). Sus datos y mapas se publican con
licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es): se pueden copiar, redistribuir y adaptar
para cualquier fin, también comercial, citando la fuente.

## Qué ve quien lo visita

**El catálogo** (`index.html`) tiene una tarjeta por informe, con su imagen, la zona, la pregunta, la respuesta
breve, las variables, los años de los datos, los tipos de análisis y sus etiquetas (*tags*, p. ej. el proyecto,
PRESINMED). Se filtra por zona, variable, tipo de análisis, año de los datos y etiqueta (**Tag**, solo si
algún informe tiene etiquetas), y se busca por texto. Los filtros quedan en la dirección de la página, que se puede
enviar: `?tag=PRESINMED` son los informes de PRESINMED. La imagen de la tarjeta de un informe cuyos mapas se abren
sobre la ortofoto (`basemap: pnoa`) es su primer mapa sobre la ortofoto del PNOA.

<p align="center"><img src="images/visor_catalogo.jpg" width="760" alt="Catálogo del visor de resultados con los informes de siete parques nacionales y los filtros por parque, variable, análisis y año"></p>

**Cada informe** (`report.html?id=...`) muestra:

- Su pregunta y, justo debajo, la respuesta breve.
- La zona (con su enlace a la WDPA), su superficie, las variables, los periodos, los análisis, la fecha, la autoría y
  la serie a la que pertenece y sus etiquetas (cada una lleva al catálogo con los informes de esa etiqueta).
- El resultado.
- Bajo el título de cada resultado, si los tiene, **sus avisos sobre los datos** («Avisos sobre los datos», en el
  idioma del informe; un informe en español publicado antes de enero de 2027 los tiene en inglés hasta que se publica
  otra vez): días sin imágenes, sensores de Landsat sin armonizar, Landsat 7
  después de 2003 con sus franjas sin datos, un filtro por píxel que quita lo que la variable mide o el mar abierto; y
  bajo el resultado, una línea **Datos:** con las colecciones de Earth Engine de sus valores y su nivel de producto.
- **Un mapa por cada GeoTIFF**, sobre «Mapa (OpenStreetMap)» u «Ortofoto PNOA (España)» (o «Sin mapa de fondo»): el que
  eligió quien lo publicó (`basemap`; si no, OpenStreetMap), y se puede cambiar en **Mapa de fondo**. Se abre con el
  mapa entero o, si el informe lo dice (`view`), en una parte de él (p. ej. donde se ven sus manchas pequeñas); el
  botón **⤢** enseña el mapa entero. Con su
  **Opacidad**: se elige la capa del GeoTIFF en **Capa** (p. ej. la pendiente, el p-valor o los años con datos de una
  tendencia), y en las tendencias, los píxeles sin tendencia significativa se pueden ver en gris («En gris donde la
  tendencia no es significativa (p ≥ 0,05)»). Si el mapa solo tiene los píxeles significativos (`alpha` o `fdr`), su
  título lo dice, p. ej. «solo píxeles significativos (FDR q = 0.1, Benjamini-Hochberg)», salvo que des al elemento un
  título tuyo; sin ninguno, la leyenda dice que la capa está vacía. **Al pulsar un píxel** aparecen los valores de todas sus capas, leídos del GeoTIFF
  con su resolución original. Se acerca y se aleja con la rueda del ratón o con los botones, y **Mostrar la capa**
  quita la capa del resultado, para ver el mapa de fondo debajo. El GeoTIFF de una
  capa categórica (las ecorregiones o los biomas, `ECOREGION` y `BIOME` de `download_image`) se pinta con el color de
  cada clase y su leyenda tiene las clases del mapa, con su código y su nombre, como la severidad de un incendio; al
  pulsar un píxel sale su clase (ver [Conceptos](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas)). Los colores de la
  capa del resultado son los suyos (sus percentiles 1 y 99, u otros con `percentiles`, o `vmin` y `vmax`), y los de las
  demás capas continuas se estiran entre los percentiles 1 y 99 de sus valores (simétricos en torno a 0 la pendiente, la
  z y la diferencia; fijos la τ, de −1 a 1, el p-valor, de 0 a 0,1, y las clases); el dNBR, el RBR y el
  RdNBR son rojos donde son positivos, una pérdida (lo quemado), y verdes donde son
  negativos; el S95 y el impacto de un mapa de la recuperación, en la unidad, en % y en MAD (el valor tras el evento menos la
  mediana), son rojos bajo 0, y la dirección del cambio son dos clases, descenso (rojo) y aumento (verde), o azul y rojo en una temperatura (`LST`, `LST_NIGHT`, `TMEAN`, `TMIN`, `TMAX`); bajo
  la barra de colores, la leyenda
  dice cómo (*Colours: stretched between the percentiles 1 and 99 of ...*; ver
  [Conceptos](Conceptos#colores-de-los-mapas)).
- **El mapa del mayor cambio de cada píxel** (`breaks_map`, ver
  [Conceptos](Conceptos#el-mayor-cambio-de-cada-píxel-landtrendr)): los años son números enteros, con colores del primero
  (claro) al último con un cambio (oscuro), y los píxeles con modelo pero sin cambio están en gris, **Sin cambio
  detectado** en la leyenda y al pulsarlos (con `min_magnitude`, *Sin cambio de al menos 0,1 detectado*: los menores
  tampoco tienen valor). El primer año lleva **≤** delante (≤ 1986) cuando sus cambios salen del primer año con datos: su
  inicio no se vio. En cualquier mapa, un píxel sin valor en la capa que se ve no se pinta, p. ej. el tiempo de
  recuperación de un píxel que no se ha recuperado.
- **Líneas en el tiempo para una superficie por clase por pasos** (`area_by_class` con `breaks` y `step`): las hectáreas de cada
  clase en cada paso, un panel por clase (las 8 primeras; la tabla las tiene todas), con puntos huecos en los pasos que no se
  deben comparar; de una región con varios polígonos, uno cada vez, elegido en **Region**.
- **Un gráfico de barras por cada superficie por clase** (`area_by_class`): las hectáreas de cada clase con su color y
  su %, y una leyenda con el color de cada clase (y la de la severidad de un incendio, la de sus clases); de una región con varios polígonos, uno cada vez, elegido en **Region** (los del mismo nombre numerados:
  «Sierra Nevada (2)»); para los cambios de un mapa de usos del suelo, un gráfico de cada región (una barra por
  cada uso general del primer año, dividida según su uso en el otro año, cada uno en su color; al pasar sobre ella da
  las hectáreas y el % de la región, y un clic en la leyenda deja un uso), en el idioma del informe, y la tabla de los
  pares de clases (los informes publicados antes de esta versión muestran el diagrama de Sankey de la primera región). Las clases de una capa categórica llevan sus propios colores, y la
  tabla de las ecorregiones, la columna **Biome** (el bioma de cada una).
- **Un gráfico por cada gradiente** (el tipo de análisis Gradients): la mediana de cada franja de altitud con sus
  percentiles 25 y 75 (`region_stats` con `zones`; sin la mediana entre los estadísticos elegidos, la media o si no
  el primero de ellos; sin los percentiles 25 y 75, los 5 y 95 si están, o si no ninguna banda: la leyenda dice
  cuáles), y un perfil a lo largo de una línea sobre su elevación (`transect`; sin ella sobre el mar). Las estadísticas de una capa
  categórica (`region_stats` de `ECOREGION` o `BIOME`) dan su clase mayoritaria (**Majority class**), con su código y
  su nombre.
- **Un gráfico de las anomalías estandarizadas** (`anomalies`, el tipo de análisis Standardized anomalies): una barra
  por paso con su z, marrón por debajo de lo habitual y verde azulado por encima, como en las demás herramientas (una
  temperatura, azul y rojo; los aerosoles, el albedo y las nubes, morado y naranja; la clorofila del agua, azul y marrón), y líneas discontinuas en el umbral de sus
  episodios (± 1,5 por defecto), con un selector de la región cuando hay varias; con paso anual, una barra ancha por
  año y los años en el eje. La recuperación tras una perturbación
  (`recovery_metrics`, `recovery_map`), el número de imágenes (`image_count`) y las estadísticas de regiones
  (`region_stats` sin zonas) son también tipos de análisis propios, con sus tablas y mapas. La tabla de la recuperación
  muestra las columnas principales (impacto, en % y en MAD, DIT, RRT, RET y parte recuperada), y el botón **Mostrar todas
  las columnas**, las demás. El número de imágenes
  tiene su gráfico: las observaciones válidas de cada paso como barras y la fracción de la región con datos como línea
  (eje derecho, de 0 a 1), con un selector de la región cuando hay varias.
- **Una figura por cada figura de un mapa** (`map_figure`, o `map_layer` con `figure` del servidor MCP y del
  asistente), con su fichero (PNG, PDF o SVG) para descargar.
- **Una animación por cada GIF** (un timelapse, `timelapse`), en marcha, con su fecha, título, escala de colores (la misma
  en todos o, con `same_colours=False`, la de cada fotograma) y créditos escritos en cada fotograma, y su vídeo MP4 para
  descargar si se hizo (si se borró o se movió, la animación se publica sin él).
- **Una cortina entre dos capas** de un GeoTIFF de varias capas: **Compare with (left)** muestra otra capa a la
  izquierda de una línea, dibujada sobre el mapa, que mueves con **Line**, p. ej. el periodo de referencia a la izquierda y el otro a la derecha
  de una comparación, con los mismos colores (del menor de sus percentiles 1 al mayor de sus percentiles 99, o de los
  elegidos para el mapa; su leyenda lo dice: *stretched between the lowest percentile 1 and the highest percentile 99 of
  the two periods*).
  La capa de la izquierda tiene también su leyenda, encima de la de la capa principal, y cada una dice su lado
  (**Izquierda:**, **Derecha:**).
- **Los parámetros de cada resultado**: en **Cómo se calculó**, **Descargar `<id>.parameters.json`** y **Copiar los
  parámetros**: el archivo de [Parámetros](Conceptos#parámetros-de-un-análisis) que abre cualquier herramienta (el complemento de QGIS, el
  asistente, la línea de comandos `monitoreo run`, Python y R) para repetir el análisis con otras fechas u otra región.
- **Sugerir un cambio o informar de un error**, en el pie de todas las páginas (el enlace **Sugerencias y errores** de
  su cabecera lleva allí): una issue nueva de GitHub (pública, con una cuenta) o el formulario anónimo, los dos rellenos
  con el visor y su versión.
- **Un gráfico con una línea por año** para una serie temporal publicada con `doy: true` (`time_series` con `doy`): el
  valor a lo largo de los días del año, de enero a diciembre, una línea por año natural desde el más antiguo (claro)
  hasta el más reciente (oscuro, más gruesa), con un selector de la región cuando hay varias (ver
  [Conceptos](Conceptos#una-línea-por-año-sobre-los-días-del-año)), y el eje y de su `ylim` si se dio. Con muchos
  años, en **Years** se marcan los que se ven (con **All** y **None**, todos o ninguno), y cada año conserva su
  color.
- **Un gráfico del perfil estacional** para una serie temporal publicada con `doy: true` e `interannual` u
  `other_variable` (el tipo de análisis Seasonal profile): una línea por variable sobre los días del año, la primera en
  el eje izquierdo y la otra en el eje derecho, cada eje con su propia escala y su título con su unidad (el `ylim` y el
  `other_ylim` de la llamada; si no, del mínimo al máximo de su variable), con un selector de la
  región cuando hay varias (ver [Conceptos](Conceptos#perfil-estacional-de-una-o-dos-variables)). Su tabla y su CSV son
  el perfil: una fila por región, variable y paso del año, con los años con valor (`n_years`).
- **La ficha de una tendencia** anual: su pendiente, su valor p y, si es significativa, si lo sigue siendo cuando cada año
  depende del anterior (la tabla trae también la tendencia con la [otra métrica](Conceptos#depende-la-tendencia-de-la-métrica-de-cada-año) de cada año; el valor p de MK-AR1; ver
  [Conceptos](Conceptos#valores-anuales-autocorrelacionados-mk-ar1-hamed-rao-y-tfpw)).
- **Un gráfico por cada tabla**: las series temporales (con las rectas de Sen de sus tendencias, también las de cada parte del periodo cuando una tendencia cambia dentro de él, que una nota dice con palabras, y, si son largas, una
  vista general para elegir los años), las tendencias de cada mes (en color las significativas), las tendencias de
  una sola parte del año (en cifras), la comparación de dos periodos con su diferencia (con paso anual,
  el valor de cada año y la media de cada periodo), y la superficie de cada clase
  de severidad de un incendio: las del USGS con el dNBR, o las de Miller y Thode (2007) con el RdNBR (ver
  [Conceptos](Conceptos#rdnbr-dnbr-relativo-miller-y-thode-2007)), cada una con su color, como su mapa. El RBR, que
  no tiene clases, es una tabla de sus estadísticos en cada región (media, mediana, percentiles 10 y 90, mínimo, máximo
  y hectáreas). Las hectáreas sin datos de la región, si el CSV las tiene, van en su propia cifra. Cada gráfico tiene su tabla, se descarga en PNG o SVG y muestra los valores al pasar el ratón.
- El método y las secciones del informe, las descargas (GeoTIFF, CSV, gráficos, PDF) y, en cada resultado, **cómo se
  calculó**: la herramienta, la llamada equivalente en Python y sus argumentos. Los datos de
  Earth Engine por su ID se nombran por su ID y su banda o, con varias bandas combinadas, por su suma o su media
  (*IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*; ver [Conceptos](Conceptos#varias-bandas-su-suma-o-su-media)).
- Cómo citarlo y su licencia, y la descripción, los agradecimientos y los logos de MonitorEO-OBSNEV.

<p align="center"><img src="images/visor_mapa.jpg" width="760" alt="Mapa de la tendencia del NDVI de verano de 1985 a 2024 en el Parque Nacional de Ordesa y Monte Perdido, con los valores de las seis capas de un píxel"></p>

<p align="center"><img src="images/visor_serie.jpg" width="760" alt="NDVI medio de julio y agosto en Ordesa de 1985 a 2024, con las rectas de Sen de toda la serie y de cada generación de Landsat, y las cifras de la tendencia"></p>

Funciona en el móvil y en modo oscuro, y no necesita instalar nada.

**En español y en inglés.** La cabecera de las dos páginas tiene un selector **English / Español**. El idioma es el de
la dirección (`?lang=es` o `?lang=en`), si no el que eligió quien lo visita la última vez (guardado en el navegador), y
si no el del navegador (español si está en español; inglés en otro caso). Cada idioma está entero en su idioma: el
catálogo muestra solo los informes publicados en él, y todos los textos de las páginas (filtros, botones, la ficha del
informe, «Cómo se calculó», las descargas, «Cómo citar», los mapas, los gráficos con sus etiquetas emergentes y tablas,
los mensajes y el pie) están en ese idioma, con sus números y fechas (en español, `0,25` y `29 oct 2026`). Cambiar de
idioma en un informe abre el mismo informe en el otro idioma; si no está publicado en ese idioma, la página lo dice, con
un enlace a la versión que existe y al catálogo. Los enlaces entre las páginas mantienen el idioma. Cuando el idioma
viene solo del navegador o de una elección guardada (no de `?lang=`), un catálogo sin ningún informe en ese idioma se
abre en el idioma que los tiene; y cuando viene solo del navegador, un informe publicado solo en el otro idioma (un
enlace antiguo `report.html?id=...`) se abre en ese idioma. Los textos de cada
informe (título, respuesta, método) están como los escribió quien lo publicó, en el idioma del informe.

## Publicar un informe

Hace falta el entorno de Python de MonitorEO con GDAL (el de conda de la [instalación de Python](Python#instalación)): los GeoTIFF
se convierten a **Cloud Optimized GeoTIFF** (COG), que el navegador lee por partes.

### 1. Calcular los resultados

Con el [servidor MCP](MCP), [Python](Python), la [línea de comandos](Línea-de-comandos) o [R](R). Se publican los
GeoTIFF y los CSV de `download_trend`, `download_comparison`, `download_image`, `burn_severity`, `time_series`,
`trend_table` y `compare_series` y las figuras de los mapas (de `map_figure`, o de `map_layer` con `figure`; un PNG, PDF o
SVG sin su llamada se publica también como figura), con los PNG de sus gráficos y cualquier otro fichero (un PDF).
Un fichero que no está en el registro del servidor MCP necesita a su lado su `<fichero>.parameters.json` (todas las herramientas lo guardan con el
resultado): de él salen el título, la variable, la unidad y los datos. Sin él, `monitoreo publish` avisa.
El [color verdadero](Conceptos#color-verdadero-rgb-de-las-imágenes) de `download_rgb` todavía no se puede publicar (el
visor colorea una banda de un GeoTIFF con una rampa, no tres bandas como colores): `monitoreo publish` lo rechaza, así
que déjalo fuera del informe; su GeoTIFF y su README se quedan en el ordenador.

### 2. Describir el informe

Un fichero YAML con los textos (en el idioma del informe), y los resultados en el orden de la página (las fechas, con
comillas o sin ellas: `start: 2001-01-01`):

```yaml
id: 2026-10-teide-incendio              # minúsculas, cifras y guiones; por defecto, la fecha y el título
title: ¿Qué parte del parque quemó el incendio de agosto de 2023, y con qué severidad?
summary: 956 ha quemadas en el borde nororiental según el dNBR y la escala del USGS.
answer: |-
  La severidad se clasificó con el dNBR y la escala oficial del USGS...

  Durante la emergencia se habló de unas 2.300 ha...
method: Datos: NBR de Sentinel-2 (10 m), mediana del 15 de mayo al 14 de agosto de 2023 (antes)...
sections:
  - title: Frente a REMOTE
    text: REMOTE no tiene índices de incendios...
region: {name: Teide, full_name: Parque Nacional del Teide, area_km2: 188}
authors: [Observatorio de Cambio Global de Sierra Nevada (OBSNEV), Universidad de Granada]
published: 2026-10-29                   # por defecto, hoy
collection: Red de Parques Nacionales, octubre de 2026
tags: [Red de Parques Nacionales]       # etiquetas cortas, p. ej. el proyecto: el catálogo filtra por ellas
basemap: pnoa                           # mapa base de sus mapas: osm (por defecto), pnoa (ortofoto) o none
files: mcp_out                          # dónde buscar por su nombre los ficheros de los resultados
results:
  - answer: data/te_burn.json           # la respuesta de una herramienta MCP guardada con su llamada
    title: Severidad del incendio de agosto de 2023 (dNBR y escala del USGS)
    caption: Clase de severidad de cada píxel de 10 m.
    chart_title: Superficie de cada clase de severidad dentro del parque
downloads:
  - {path: informe.pdf, title: Informe completo (PDF)}
```

Cada resultado puede ser:

| Forma | Para |
|---|---|
| `answer: data/x.json` | la respuesta de una herramienta MCP guardada con su llamada (`{call: {tool, args}, text: [resultado]}`; el resultado, como objeto o como el texto JSON que dan los clientes MCP) |
| `tool:`, `args:` y `result:` | la llamada y lo que devolvió una función de `monitoreo.services` |
| `file: ruta/del/fichero.tif` | un fichero que escribió el servidor MCP: su llamada se busca en su registro `calls.jsonl` |

y llevar `title`, `caption`, `palette` (los colores de la capa principal de un mapa, p. ej. `[8c510a, f2efe6, 01665e]`),
`band` (la capa que se ve primero), `significance: false` (sin gris en las tendencias), `basemap` (el mapa base de
ese mapa, si no es el del informe), `view` (dónde se abre el mapa, `[oeste, sur, este, norte]` en grados; también es
la parte del mapa de la imagen del catálogo), `class_labels` (los nombres de las clases de una superficie por clase, en
su orden, p. ej. `[Seco, Intermedio, Húmedo]` en vez de «below 0.05», «0.05 to 0.1», «0.1 or more»; y de un mapa en
clases), `breaks` (un mapa en las clases de sus valores, como `area_by_class` con `breaks`, p. ej. `[0.05, 0.10]`: sus
capas, salvo la diferencia de una comparación, con un color por clase, los de `area_by_class` o los de `palette`, uno por
clase, y al pulsar un píxel su valor y su clase), `chart_title` y `chart_caption` (los del gráfico, o de la tabla del RBR, de
`burn_severity`), `png` (el PNG de su gráfico para descargar: ver [Dos idiomas](#dos-idiomas)) y `labels` (ver más
abajo). Del informe se pueden dar también `question`, `keywords`, `license`, `thumbnail` (la imagen del catálogo; por
defecto, el primer mapa), `lang` y `labels`.

**Nombre de la zona.** Sin `region`, el informe toma el nombre del espacio protegido, la unidad administrativa o el país de sus
tablas, y el ID de WDPA de las llamadas. Un informe solo con mapas no tiene tablas: si Earth Engine no está conectado, su zona es
«Espacio protegido WDPA» y el número, así que dale su `region`.

**Nombres de las regiones en los gráficos.** Las series, zonas y leyendas de los gráficos llevan el nombre de las
regiones de las llamadas, como los tienen sus CSV (p. ej. `pinar_denso`, `afectada_solana_sant_maurici`, `control`).
`labels` da los nombres que muestra el visor en su lugar, en el idioma del informe, sin cambiar los ficheros de datos
(cada gráfico de `report.json` los guarda en `region_labels`):

```yaml
labels: {pinar_denso: Pinar denso, afectada_solana_sant_maurici: Solana quemada, control: Control}
results:
  - answer: data/series.json
    labels: {control: Anillo de control}  # solo de este resultado, sobre los del informe
```

**Etiquetas y mapa base.** `tags` son etiquetas cortas (hasta 40 caracteres, sin `<` ni `>`), como el proyecto o la
serie de informes: salen en la tarjeta y en la ficha del informe, y el catálogo filtra por ellas. `basemap` es el mapa
base con el que se abren sus mapas: `osm` (OpenStreetMap, por defecto), `pnoa` (la ortofoto del PNOA del Instituto
Geográfico Nacional, solo de España) o `none`. Con `pnoa`, la imagen del catálogo es el mapa sobre la ortofoto (se
descarga del servicio WMS del IGN al publicar; sin conexión, sin ella) y los créditos del informe citan la ortofoto
(*PNOA orthophoto CC BY 4.0 scne.es*).

Un resultado puede ser también una tabla hecha a partir de varios (`result: {csv: tabla.csv, unit: '%', ylabel: ...}`,
sin `tool`), p. ej. el porcentaje de cada clase de nueve `area_by_class`, uno por verano: con las columnas `region`,
`date` y `value` es una serie temporal, anual si todas sus fechas son el 1 de enero; con `trend: true`, con la recta de
Sen de sus propios valores (y el p-valor de Mann-Kendall en la leyenda). Con `chart: series_two` y la columna `variable`
con dos variables (p. ej. el NDVI y el LSWI de cada año), es un gráfico de las dos a lo largo de los años, la primera en
el eje de la izquierda y la segunda en el de la derecha (sus títulos, `ylabel` y `other_ylabel`). Como no tiene llamada,
el método del informe debe decir cómo se hizo, y `uses:` las variables del catálogo con que se hizo (p. ej.
`uses: [{variable: NDVI, sensor: Landsat}, {variable: LSWI, sensor: Landsat}]`): el informe las lista entre sus
variables y cita sus referencias, como las de una llamada.

**Licencia.** Los datos y mapas de un informe se publican con licencia CC BY 4.0 si no da otra en `license:`:
`CC-BY-SA-4.0`, `CC0-1.0` o `{name: ..., url: ..., text: ...}` (el texto sigue a dos puntos: «se pueden...»). El
visor la muestra en la ficha del informe y en «Cómo citar», y la del sitio en el pie de cada página.

La zona, su ID de WDPA, las variables, los periodos y los tipos de análisis se sacan de las llamadas. Un YAML puede
tener varios informes en `reports:`; sus otras claves valen para todos.

### Dos idiomas

Un informe está en un idioma, `lang: en` (inglés, por defecto) o `lang: es` (español). Los dos idiomas de un informe son
**dos informes con el mismo `id`** y distinto `lang`, cada uno con sus textos en su idioma; sus resultados (datos,
mapas, tablas) son los mismos ficheros. En un YAML, un `lang` arriba vale para todos sus informes:

```yaml
id: 2026-10-teide-incendio
files: mcp_out
results: [{answer: data/te_burn.json}]
reports:
  - {lang: en, title: Which part of the park did the August 2023 fire burn?, summary: 956 ha burned ...}
  - {lang: es, title: ¿Qué parte del parque quemó el incendio de agosto de 2023?, summary: Ardieron 956 ha ...}
```

Los textos que escribe la propia publicación salen en el idioma del informe: los títulos por defecto de los resultados,
los nombres y unidades de las capas de los mapas, sus leyendas (las clases de severidad, las clases de los valores) y
cómo se estiraron sus colores, los nombres de las variables y de los análisis, los títulos de los ficheros de las
descargas, los periodos (`15 may 2023 - 14 ago 2023`), la autoría por defecto y la licencia. Los códigos de las variables
(NDVI, LST) y las referencias se quedan como están.

Cada idioma tiene su propia imagen del catálogo (`thumbnail.png`, `thumbnail.es.png`: el `thumbnail` de cada uno, o su
primer mapa). Otras imágenes con textos también pueden ser distintas en cada idioma: las figuras (`file:` de un PNG, PDF
o SVG) y las descargas. Si el fichero de un idioma no es igual que el del otro, cada uno guarda el suyo
(`files/figura.es.png`); publicar un idioma nunca sustituye los ficheros del otro. Los gráficos PNG que dibujan las herramientas (`time_series`, `trend_table`, `compare_series`,
`area_by_class`...) tienen sus textos en inglés: un informe en español no los ofrece (el visor dibuja cada gráfico a
partir de su CSV, en español), salvo que su resultado dé uno con `png: ruta/del/grafico.png`. Otras imágenes que
dibujan las herramientas se muestran tal cual, con sus textos en inglés: las animaciones (GIF y MP4 de `timelapse`),
las figuras de mapas (`map_figure`, o `map_layer` con `figure`) y el diagrama de Sankey de los cambios de una cubierta del
suelo en una tabla sin sus usos generales (lo dibujaba `area_by_class` con dos años; el visor dibuja ahora en su lugar
el gráfico de cada región). Al publicar un informe en español que las tiene se avisa de cada una; para tenerlas
en español, da tu propio fichero (`file:` de la figura o de la animación, `png:` del diagrama).

### 3. Publicar en la carpeta del sitio

```bash
monitoreo publish informe.yaml --site ~/visor
```

Convierte los GeoTIFF a COG, copia los CSV y las descargas, hace la imagen del catálogo, escribe el `report.json` del
informe y vuelve a hacer `catalog.json` con todos los informes, y copia el visor. Antes de escribir nada comprueba el
informe: si falta un fichero o un dato, no publica nada. Volver a publicar el mismo `id` en el mismo idioma sustituye
ese informe; el otro idioma del mismo `id` y sus ficheros se quedan.

```bash
monitoreo serve ~/visor          # el visor en este ordenador: http://127.0.0.1:8000/ (o bien: serve --site ~/visor)
```

### 4. Publicarlo en internet

La carpeta del sitio es una web estática: se publica con cualquier servidor web que atienda peticiones por rangos de
bytes (los mapas se leen por partes), como GitHub Pages, nginx o Apache.

- **GitHub Pages** (el sitio del OBSNEV): la carpeta es un clon del repositorio
  [monitoreo-obsnev/resultados](https://github.com/monitoreo-obsnev/resultados), aparte del de código para no
  cargarlo con los mapas, con Pages activado en su rama `main` (carpeta raíz). Publicar es `git add -A`, `git commit`
  y `git push`, y el sitio se actualiza en un minuto; solo puede quien tiene permiso de escritura en ese repositorio,
  y el historial guarda quién publicó qué y cuándo.

  ```bash
  git clone git@github.com:monitoreo-obsnev/resultados.git ~/resultados    # una vez
  monitoreo publish informe.yaml --site ~/resultados
  cd ~/resultados && git add -A && git commit -m "Informe ..." && git push
  ```

- **Servidor web del OBSNEV**: `rsync -av --delete ~/visor/ servidor:/var/www/visor/`. Publica quien tiene acceso
  al servidor.

Comprobar el sitio antes de subirlo (o en la integración continua del repositorio del sitio):

```bash
monitoreo publish --check --site ~/visor
```

### Desde el asistente (MCP)

La herramienta `publish_report` publica en la carpeta del sitio (`site`, la variable `MONITOREO_SITE` o
`~/MonitorEO/visor`) los ficheros que acaban de escribir las otras herramientas, con los textos del informe. El
servidor guarda cada llamada que escribe ficheros en `MONITOREO_OUTPUT/calls.jsonl`, y de ahí saca la llamada de cada
fichero. También admite `tags`, `basemap` y `lang` (`en` o `es`: para los dos idiomas, se llama dos veces con el
mismo `report_id`). Por ejemplo: *"Publica en el visor el mapa y la tabla de la tendencia
que acabas de calcular, con el título '¿Ha cambiado el verdor de Sierra Nevada?', un resumen de una frase, la etiqueta
PRESINMED y la ortofoto de fondo"*. El informe queda en la carpeta; se hace
público al subirla (paso 4).

### Desde Python

```python
import monitoreo.services as mo

mo.publish_report('informe.yaml', site='~/visor')          # o un diccionario con las mismas claves
mo.check_site('~/visor')                                    # [] si todo está bien
mo.remove_report('2026-10-teide-incendio', site='~/visor')            # los dos idiomas
mo.remove_report('2026-10-teide-incendio', site='~/visor', lang='es') # solo el de español
```

## Qué guarda cada informe

```
visor/
  index.html, report.html, assets/      el visor
  catalog.json                          los informes, del más reciente al más antiguo: una entrada por id e idioma
  reports/2026-10-teide-incendio/
    report.json                         el informe en inglés: textos, zona, variables, periodos, resultados, ficheros y llamadas
    report.es.json                      el mismo informe en español
    maps/*.tif                          los mapas en COG, con todas sus capas
    data/*.csv                          las tablas
    files/                              los gráficos PNG de las herramientas y las demás descargas
    thumbnail.png                       la imagen del catálogo (thumbnail.es.png: la del informe en español)
```

Cada entrada de `catalog.json` tiene su `lang` y su `path` (`reports/<id>/report.json` o `reports/<id>/report.es.json`),
y el catálogo tiene el pie de cada idioma (`about_by_lang`, `license_by_lang`). Los sitios publicados antes de los
idiomas, cuyos informes no tienen `lang`, están en inglés y siguen siendo válidos.

`report.json` describe cada resultado: un mapa (su COG, su sistema de referencia, sus límites en grados, su resolución
y, de cada capa, su nombre, su unidad, su leyenda y sus estadísticas) o un gráfico (su CSV, su tipo y su unidad), con
la herramienta y los argumentos que lo produjeron y la llamada equivalente en Python, y sus avisos (`warnings`) y los
datos de sus valores (`data_source`), si el resultado los tiene. Son datos abiertos: cualquiera
puede usar `catalog.json` y `report.json` para leer los resultados desde otro programa.

## Mantenimiento

- **Retirar un informe**: `monitoreo publish --remove ID --site ~/visor` (los dos idiomas); solo uno de ellos, con sus
  ficheros que no usa el otro: `monitoreo publish --remove ID --lang es --site ~/visor`.
- **Cambiar las etiquetas de un informe publicado** sin publicarlo otra vez (p. ej. los publicados antes de las
  etiquetas, cuyo YAML está en otro sitio): `monitoreo publish --tags ID Snow "National parks" --site ~/visor`
  (`--tags ID` solo se las quita; en Python, `services.tag_report`): las de los dos idiomas. Si se publica otra vez
  desde un YAML sin `tags`,
  el informe conserva las que tenía; `tags: []` se las quita.
- **Corregir un informe**: cambiar el YAML y publicarlo otra vez (mismo `id`).
- **Actualizar el visor** tras actualizar `monitoreo`: `monitoreo publish --site ~/visor` copia el visor nuevo y
  rehace el catálogo, sin tocar los informes.
- Las bibliotecas del navegador (OpenLayers, proj4, geotiff.js y Vega-Lite) se cargan de jsDelivr en versiones fijas
  y con su huella (SRI): el visor no cambia hasta que se actualicen en `src/monitoreo/viewer`.
- Tamaño: un COG ocupa algo más que su GeoTIFF (lleva vistas generales para verlo de lejos). GitHub admite ficheros
  de hasta 100 MB y sitios de Pages de hasta 1 GB; para más, el servidor del OBSNEV.

## Primeros informes: la Red de Parques Nacionales

Los siete análisis del informe *MonitorEO para el seguimiento de la Red de Parques Nacionales* (octubre de 2026),
calculados con el servidor MCP, se publican con un solo YAML (`publicar.yaml`, junto al informe):

| Parque | Pregunta | Resultados |
|---|---|---|
| Sierra Nevada | ¿En qué época del año ha cambiado el verdor desde 2001, y dónde? | mapa de la tendencia del EVI, tendencias por meses, serie mensual |
| Sierra de Guadarrama | ¿Se está calentando la superficie del parque en verano? | mapa de la temperatura de 2023 (Landsat), serie y tendencia de verano (MODIS) |
| Picos de Europa | ¿Tiene hoy el parque menos nieve que a comienzos de siglo? | mapa de la diferencia de nieve en primavera, comparación por meses |
| Aigüestortes i Estany de Sant Maurici | ¿En qué meses se está perdiendo la nieve? | tendencias por meses, serie mensual |
| Ordesa y Monte Perdido | ¿Cómo ha cambiado la vegetación en 40 años? | mapa de la tendencia del NDVI, serie con las rectas de Sen, tres tendencias |
| Sierra de las Nieves | ¿Cuánto verdor perdió el parque en la sequía de 2023? | mapa de la diferencia del NDVI en verano, comparación por meses |
| Teide | ¿Qué parte del parque quemó el incendio de agosto de 2023? | mapa de la severidad (dNBR), hectáreas de cada clase |

```bash
monitoreo publish publicar.yaml --site ~/resultados
```
