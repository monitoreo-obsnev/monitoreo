*[English version](Troubleshooting)*

# Problemas frecuentes

## Informar de un error o sugerir un cambio

¿Has encontrado un fallo (un *bug*) o tienes un comentario o una sugerencia? Si algo no funciona, o echas en falta
una variable o una opción, cuéntanoslo de una de estas dos formas (el asistente, el complemento de QGIS y la app de
Earth Engine tienen el botón **Suggest a change or report an error**, que rellena la herramienta y su versión):

- **[Un issue en GitHub](https://github.com/monitoreo-obsnev/monitoreo/issues/new/choose)**: público, con una cuenta de GitHub. Elige *Report an error* o *Suggest a change*;
  puedes pegar o arrastrar pantallazos y verás nuestra respuesta.
- **[El formulario anónimo](https://docs.google.com/forms/d/e/1FAIpQLSddJakYhTHL2sVhIQtUX5rC7gYuaAAWYQ4krgFxS3-nzZMg0w/viewform)**: sin cuenta, nombre ni correo, así que no podremos contestarte. Los pantallazos
  van como enlace (súbelos a Drive, Imgur u otro sitio, compártelos con enlace y pega el enlace).

Para un error, di la herramienta, la variable, el sensor, la región, las fechas y el mensaje que viste.

### Enviar los registros

El asistente y el complemento de QGIS guardan en este ordenador lo que hacen y los errores que tienen, en la carpeta
`MonitorEO` (o en la de `MONITOREO_OUTPUT`): `assistant.log` y `assistant-output.log` el asistente, y `qgis.log` el
complemento (cada tarea, cómo terminó y, si falló, su traza). Cada registro guarda sus últimos 2 MB.

Cuando algo falla, el botón **Send the logs** (Enviar los registros), junto al error (en la conversación del asistente;
en la barra de mensajes de QGIS) o en el menú **Suggest a change or report an error**, abre una ventana con las últimas
líneas de esos registros y un cuadro para contar qué estabas haciendo. Los registros llegan a esa ventana ya sin lo que
diría quién eres: tu carpeta personal (`~`), tu nombre de usuario y el de tu ordenador, las direcciones de correo, las
claves y los tokens, el identificador de la instalación y tu proyecto de Earth Engine. Léelos: puedes borrar o cambiar
lo que quieras. **Send** los envía al equipo con el formulario anónimo, como un error de esa herramienta y su versión:
el principio y las líneas más recientes, tanto como admite el formulario (unos 24 KB ya codificados). Para que
quepan más líneas útiles, un aviso repetido sale una vez, con cuántas veces estaba, los reintentos de las peticiones a
Earth Engine ocupan una línea, y las líneas repetidas seguidas, una con cuántas veces; los errores y sus trazas quedan
como estaban. Lo que ves es lo que se envía (una descripción muy larga conserva su principio, acabado en « […]»). Antes
de monitoreo 0.3.65 (complemento de QGIS 0.3.55), los registros largos fallaban con *"The form did not take the logs
(HTTP 413)"*. Si no se pueden enviar (sin red, o el
formulario no admite respuestas), la ventana dice por qué: copia el texto y usa el formulario o un issue.

La app de Earth Engine no guarda registros en el ordenador (todo pasa en el navegador): usa el formulario o un issue
con el mensaje que viste.

## Earth Engine

**"Please authorize access to your Earth Engine account" o "credentials not found".** Falta autenticarse en este
ordenador: `earthengine authenticate` en la terminal del entorno, o el botón **Authenticate…** de QGIS
([Python](Python#instalación), [QGIS](QGIS#instalación)). Sin proyecto, MonitorEO calcula con su cuenta compartida, que
no necesita iniciar sesión: si el proyecto viene de la variable de entorno `EE_PROJECT`, quítala (`unset EE_PROJECT`; en
Windows, `set EE_PROJECT=`).

**"Project ... is not registered" o "Caller does not have required permission to use project".** El proyecto no
está registrado en Earth Engine o tu cuenta no tiene permiso en él. Comprueba el identificador (no el nombre visible)
y regístralo en https://code.earthengine.google.com/register.

**"... needs your own Earth Engine account".** Las exportaciones a Google Drive no se pueden hacer con la cuenta
compartida de MonitorEO: inicia sesión con tu cuenta y da tu proyecto en la herramienta (`mo.init('mi-proyecto-ee')`,
`mo_init("mi-proyecto-ee")`, `--project`, el campo **Project** de QGIS, **Your project (optional)** en el asistente) o en la
variable de entorno `EE_PROJECT`. Con la cuenta compartida, los GeoTIFF de regiones no muy grandes se descargan al
ordenador (`download_image`, **Map (GeoTIFF)** con **Add the layer to the map**).

**"no Earth Engine project" (Python).** El paquete de Python, solo, no usa la cuenta compartida sin que se le pida:
da tu proyecto (`mo.init('mi-proyecto-ee')` o la variable `EE_PROJECT`) o, como usuario de MonitorEO,
`mo.init(shared=True)` ([condiciones de uso](Conceptos#condiciones-de-uso-de-la-cuenta-compartida)).

**"the shared account of MonitorEO is only for the tools of MonitorEO: update yours" o "this installation may not use
the shared account of MonitorEO".** Tu versión de la herramienta es anterior a la v0.3.103 (paquete 0.3.113, MonitorEO Campo 0.5.4) y no
dice su nombre a la cuenta compartida (actualízala), o esa instalación o dirección está bloqueada por usarla fuera de sus
[condiciones de uso](Conceptos#condiciones-de-uso-de-la-cuenta-compartida). Mientras tanto, usa tu cuenta y tu
proyecto. En el asistente, «the language model of MonitorEO only answers the assistants of MonitorEO» quiere decir lo
mismo para su modelo: elige un modelo en tu ordenador en **Settings**.

**"cannot connect to Earth Engine with the shared account of MonitorEO".** La cuenta compartida no responde: no hay
conexión a internet, se han pedido demasiadas conexiones desde tu red en una hora o el servicio está parado. Vuelve a
intentarlo más tarde o usa tu cuenta y tu proyecto. Lo mismo si un cálculo grande falla por la cuota de la cuenta
compartida, que comparten todos sus usuarios.

**"you have spent your research EECUs of this month".** Con la cuenta compartida, cada usuario tiene 100 EECU-h de
cálculo al mes, solo para investigación; cuando los gasta, la cuenta compartida no calcula para él hasta el día 1 del
mes siguiente. Pasa a tu cuenta de Earth Engine y tu proyecto
(como arriba) ([Conceptos](Conceptos#eecu-y-research-eecus)).

**"this version of MonitorEO is too old for the shared account: update it".** Las versiones anteriores a la 0.3.21
no pueden usar la cuenta compartida: actualiza el paquete (`pip install -U` o `mo_install()`) o el plugin de QGIS.

**Todo va lento, "Too many requests" (HTTP 429), o un aviso de modo restringido.** El proyecto con el que calculas ha
gastado su cuota no comercial de Earth Engine, que lo ha puesto en modo restringido (menos peticiones a la vez): ver
[Conceptos](Conceptos#eecu-y-research-eecus). Con la cuenta compartida de MonitorEO, usa tu propio proyecto de Google
Cloud registrado en Earth Engine ([Cuenta de Earth Engine](Cuenta-de-Earth-Engine)): en el asistente, **Use my Google
account** y tu proyecto en Settings; en QGIS, **Authenticate…** y tu proyecto en **Projects…** o **Project**; en R,
`mo_init("<tu proyecto>")`; en la línea de comandos, `--project`. Con tu propio proyecto, sube su nivel o espera al mes
siguiente.

**"Computation timed out", "User memory limit exceeded", "Too many concurrent aggregations" o "Earth Engine capacity
exceeded".** El cálculo es demasiado grande para una petición interactiva. MonitorEO ya parte las series en trozos y
reintenta cuando Earth Engine lo pide. "Capacity exceeded" también puede ser un momento de sobrecarga: la petición se
repite una vez tal cual y después por mitades. Si persiste:

- quita la [corrección topográfica](Conceptos#corrección-topográfica) de Landsat, la opción más costosa: hace un ajuste
  por imagen,
- usa un paso más largo (mensual o anual en lugar de diario),
- acorta el periodo o divide la región,
- usa un píxel mayor (`scale` en las series, `resolution` en los mapas),
- o exporta a Google Drive, que no tiene esos límites.

**Va lento.** La primera vez que se calcula algo, Earth Engine procesa todas las imágenes; repetirlo es mucho más
rápido. Sentinel-2 y Landsat sobre áreas grandes y periodos largos son lo más costoso: para tendencias de muchos años,
MODIS suele bastar.

**Las URL de teselas de un mapa dejan de funcionar.** Caducan a las pocas horas: vuelve a pedir el mapa.

## Datos

**"the minimum of the colours given, 0.9, is beyond the other end of the colours of the map (0.8): give both the minimum
and the maximum (vmin and vmax), or other percentiles".** Diste un solo extremo de los colores (`vmin`, o `vmax`), y el
otro, que sale de su percentil (por defecto el 99, o el 1), queda del otro lado: la rampa se pintaría al revés, así que
no se calcula el mapa. Da los dos extremos (`vmin=0.2, vmax=0.9`) u otros percentiles (`percentiles=[1, 99.5]`). En la
línea de órdenes, `--vmin` y `--vmax`; en la app de Earth Engine y en QGIS, **Min** y **Max** de **Colour range**; en R,
`vmin` y `vmax`: todos muestran el mismo error. En la pendiente, la z y la diferencia, el otro extremo es el simétrico
en torno a 0 (ver [Colores de los mapas](Conceptos#colores-de-los-mapas)).

**El NDSI sale vacío o muy bajo; el NDWI no ve el agua.** El filtro de nieve quita la nieve que mide el NDSI:
desactívalo con `quality={'snow': False}` (con `'auto'`, solo en las variables que la miden). El complemento de QGIS y la app
de Earth Engine lo desactivan solos al elegir la variable. El filtro de agua está desactivado por defecto con el NDWI, la
Chl-a, el NDCI y el WAVI; hasta la versión 0.3.170 del paquete estaba activado y hacía falta `{'water': False}`
([Conceptos](Conceptos#filtros-por-píxel)).

**La Chl-a de Sentinel-2 sale vacía o con un aviso.** Solo tiene datos en el agua, y solo está calibrada para las pequeñas
lagunas de alta montaña de Sierra Nevada: en otros sitios sus valores no son clorofila. En mar abierto usa la Chl-a de MODIS; en
otros lagos, embalses y lagunas, el NDCI ([Conceptos](Conceptos#chl-a-clorofila-a-en-el-agua)).

**"Chl-a of Modis is made for the open sea".** La mayor parte del agua de la región es un lago, una laguna o está a menos de
5 km de la tierra: ahí sus valores no son fiables. En aguas turbias o productivas, el NDCI de Sentinel-2 es una alternativa
([Conceptos](Conceptos#chl-a-clorofila-a-en-el-agua)).

**"The images of ... start on 2017-03-28: the period asked for ... has no data" (o "... so its first 15 months have no
data").** El periodo empieza antes de la primera imagen de los datos (o termina después de la última de datos que
terminaron): si termina antes de la primera imagen (o cae entre Landsat 5 y Landsat 8, o empieza después de hoy), no se
calcula nada; si empieza después de la última imagen de datos que terminaron, se calcula con un aviso, porque Earth
Engine puede haber añadido imágenes después; con alguna, esos días no tienen datos y la serie empieza más tarde que el
periodo. El Sentinel-2 de MonitorEO es su reflectancia de superficie (nivel 2A), desde el 28-3-2017: para años
anteriores, Landsat (desde 1984) o MODIS (desde 2000). El mensaje da las fechas de los datos, y también
`describe_variable` (`data_dates`; ver [Conceptos](Conceptos#las-fechas-de-los-datos)).

**Un mes tiene un valor raro.** Mira `n_images` y `n_pixels`: con una sola imagen o pocos píxeles válidos (nubes,
nieve) el valor es poco representativo. Una métrica robusta (`median`) o un paso más largo ayudan. En las gráficas, los
puntos y las barras **huecos** son los de los pasos con datos en menos de la mitad de la región (`coverage` < 0,5), o en
menos del 80 % de lo que ve el mejor paso (`low_coverage` 1): el aviso del resultado nombra el filtro que más quita en el más
bajo, y cómo desactivarlo (p. ej. el de agua sobre lava oscura: `--water permanent`).

**Un año o un verano cae (o sube) de golpe y su punto es hueco, con buena cobertura.** Sus imágenes pueden ser solo de unos días: el aviso da las
fechas (p. ej. «2011-06-19 to 2011-06-28, 10 of its 92 days»). Con Landsat, prueba a rellenarlo con Landsat 7 (`--landsat7-fill`), o no lo
leas como un cambio. Ver **Años y temporadas vistos solo unos días** en [Conceptos](Conceptos#filtros-por-píxel).

**El último año de los totales anuales cae.** Seguramente no ha terminado: su suma solo tiene una parte de sus días. Las
gráficas lo pintan como un rombo hueco (o una barra hueca) con una nota, y el CSV lleva 1 en su columna `partial`. No lo
compares con los demás años: acaba el periodo en el último año completo, o elige una temporada ya terminada. Ver **Sumas
incompletas** en [Conceptos](Conceptos#clima-precipitación-temperatura-y-balance-de-agua).

**El primer o el último año falta en la tendencia o en las anomalías.** El periodo lo corta, o no ha terminado: sus meses no son
los de un año. Acaba el periodo el 31 de diciembre, o da una temporada con los meses que ya hay. Ver **Años incompletos** en
[Conceptos](Conceptos#años-incompletos).

**La primera o la última temporada falta en la tendencia.** La corta el periodo: una de octubre a mayo que acaba el 31 de
diciembre solo tiene sus tres primeros meses, que parecerían una temporada con poca nieve. Se deja fuera en todas las
métricas, también en las medias (NDVI, temperatura, SCF) si le faltan 5 días o más, o una imagen de un producto mensual, y el aviso dice en qué día acabar (o empezar) el
periodo. Ver **Temporadas incompletas** en [Conceptos](Conceptos#temporadas-incompletas).

**Un año de en medio sale como un rombo hueco, o falta en la tendencia.** La colección no tiene imágenes en una parte de ese
año, y el aviso dice cuántas (*275 of its 365 images*). Ver [Los huecos dentro de una
colección](Conceptos#los-huecos-dentro-de-una-colección).

**El mapa de una tendencia deja píxeles sin color.** Tienen datos en menos años de los que pide `min_years` (8 por defecto en un
periodo largo): el aviso dice cuántos son. Con `min_years=2` salen todos, pero su pendiente es sobre todo ruido. Ver
[Conceptos](Conceptos#tendencias-estacionales-mann-kendall-y-sen).

**"... its call is not in the log of the MCP server and there is no ... next to it".** Es el aviso de `monitoreo publish` cuando un fichero del informe no
está en el registro del servidor MCP ni tiene al lado su `<fichero>.parameters.json`: la página no puede decir su
variable, su unidad ni sus datos. Copia ese archivo a su lado (todas las herramientas lo guardan con el resultado), o
escribe `title`, `ylabel` y `uses` en el YAML.

**"... steps with images have no data, or data on few pixels of the region ... dense dust or smoke".** Es el aviso
del ARSL: su máscara de nubes puede tomar por nube el polvo o el humo densos, así que esos días puede faltar justo el
episodio que buscas. Compara las fechas con el polvo de MERRA-2 (ver
[ARSL](Conceptos#arsl-profundidad-óptica-de-aerosoles)).

**"no protected area of WDPA".** El ID no existe o no es un `SITE_ID` de WDPA. Búscalo por nombre
(`find_protected_areas`).

**La tendencia sale sin valores (`n` < 2) o con p-valores altos.** Hacen falta al menos 2 años con datos, y para que
el test tenga sentido, 8-10 o más. Un p-valor alto no prueba que no haya cambio.

**"has no true colour", "is a fixed layer, without dates: it has no images, nor true colour" o "the true colour of the
images takes the metrics mean, median, min, max or pN, not ...".** Solo tienen color verdadero las variables de
Sentinel-2 y Landsat y la frecuencia de nubes de MODIS (`rgb` en `list_variables` y `describe_variable`, `"rgb": true`
en `monitoreo info`): no el NDVI, el EVI, la LST y los demás productos de MODIS, el clima, la elevación, la pendiente,
el TWI, las variables BIO, las ecorregiones ni los biomas. Y la suma, la desviación típica, el recuento o la moda de las bandas roja, verde y azul no es un
color: usa `median`, `mean`, `min`, `max` o un percentil, también como métrica entre años (`interannual`). Estos
errores salen antes de calcular nada ([Conceptos](Conceptos#color-verdadero-rgb-de-las-imágenes)).

**"... compares a period before and a period after a fire: compute it with burn_severity and index ...".** El RBR y
el RdNBR comparan dos periodos: las series temporales, los mapas, las tendencias y las comparaciones los rechazan.
Calcúlalos con la severidad de un incendio y su índice (`index="RBR"` o `index="RdNBR"`;
[Conceptos](Conceptos#severidad-de-incendios-dnbr)).

**"the burn index ... is computed with the sensors Sentinel-2, Landsat, not Modis: MODIS only with index RdNBR" o
"collection is only for the index RdNBR with sensor Modis".** MODIS (500 m) es solo para el RdNBR, y `collection`
solo elige su MODIS: `MODIS/061/MOD09GA` (Terra, la de por defecto) o `MODIS/061/MYD09GA` (Aqua). Para el dNBR y el
RBR, usa Sentinel-2 o Landsat ([Conceptos](Conceptos#rdnbr-dnbr-relativo-miller-y-thode-2007)).

**"... needs a period: this result has none (a fixed layer without dates), so give the condition its own, "period":
[start, end], or filter by other fixed layers (ELEVATION, SLOPE, TWI, the BIO variables of WorldClim)".** Un resultado
sin fechas (una capa fija o una imagen) filtrado por una variable con fechas: da a la condición su propio periodo, o
filtra por otra capa fija ([Conceptos](Conceptos#filtrar-el-área-de-estudio)).

### Ecorregiones y biomas (capas categóricas)

Sus valores son códigos de clases, no cantidades, y estos errores salen antes de calcular nada
([Conceptos](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas)):

**"... is a categorical layer: its statistic over a region is the majority class (mode), not ...; for the area of each
class, area_by_class".** La media, la mediana o los percentiles de unos códigos no significan nada: el estadístico de
`ECOREGION` y `BIOME` sobre una región es la clase mayoritaria (`mode`, el de por defecto) o el número de píxeles
(`count`). Para la superficie de cada clase, `area_by_class` (`monitoreo areas`, `mo_area_by_class()`).

**"... is a categorical layer, whose values are class codes: no profile along a line (the mean of each segment);
area_by_class gives the area of each class".** Un perfil promedia los píxeles de cada tramo, y la media de dos clases no
es una clase.

**"the classes of ... are its own (a categorical layer, of class codes): give no breaks"** (o *trend*). Una capa
categórica ya tiene sus clases: llama a `area_by_class` con la variable y el sensor, sin `breaks` ni `trend`. Y **"the
zones of ... are its classes (a categorical layer, of class codes): give no breaks (classes, optionally, the codes of
those to keep)"**: como zonas, cada clase es una zona; `classes` deja solo algunas. Al revés, **"classes are for the
zones of a categorical layer (ECOREGION, BIOME): ... takes breaks"**: las zonas de una variable continua van con
`breaks`.

**"... is a categorical layer, whose values are class codes: a condition on it takes classes (the classes to keep) or
exclude (those to leave out), not min or max"**, **"the condition on ... of where takes classes or exclude, not
both"** o **"the condition on ... of where needs classes (the classes to keep) or exclude (those to leave out), e.g.
{"variable": "BIOME", "sensor": "RESOLVE", "classes": [12]}"**. Una condición de `where` sobre `ECOREGION` o `BIOME`
lleva `classes` o `exclude`, uno de los dos, con los códigos de las clases. Al revés, **"classes and exclude are for a
categorical layer (ECOREGION, BIOME): ... takes min and max"**: una variable continua va con `min` y `max`. En QGIS,
**"Only the pixels where: give the codes of the classes of ... (Classes…)"**, y en la app de Earth Engine, *"Da los
códigos de las clases (búscalos por su nombre)."*: escribe los códigos, o búscalos por su nombre.

**"... has no classes ...: list_classes gives the codes of its classes"** o **"the codes of the classes are whole
numbers, e.g. [12]; not ..."**. Los códigos son los de la tabla de la capa: los de los biomas, de 1 a 14 y 99 (Roca y
hielo); los de las ecorregiones, sus `ECO_ID`. `list_classes` (`monitoreo classes`, `mo_classes()`, **Classes…** en
QGIS) los da y los busca por su nombre. Y **"... is not a categorical layer: list_classes is for the layers of class
codes, ECOREGION and BIOME (sensor RESOLVE)"**: `list_classes` es solo para ellas.

**"... resample takes auto or nearest, not ... (a value between two classes is no class)"** o **"... aggregate takes
auto, mode or none, not ... (the mean of class codes is no class)"**. Los códigos nunca se interpolan ni se promedian:
en píxeles mayores, la clase mayoritaria.

### Biomas como región

**"biome_id takes the codes of the biomes of RESOLVE Ecoregions 2017, 1 to 14 or 99 (Rock and Ice), not ...:
list_classes of BIOME gives them"** o **"biome_at is a point, [lon, lat] in degrees, e.g. [-3.3, 37.1]; not ...".** Un
bioma es su código (`list_classes('BIOME')`) o un punto, longitud y latitud en grados
([Conceptos](Conceptos#biomas)).

**"within is another region, a dictionary with one of: ...; e.g. {"country": "ESP"}"** o **"within takes a region with
an area: give the point a buffer (metres)"**. `within` es otra región con superficie, como las de `region`: un punto
necesita un radio ([Conceptos](Conceptos#una-región-dentro-de-otra-within)).

**Un bioma tarda mucho, da "Computation timed out" o gasta muchos EECU.** Un bioma entero abarca continentes: dalo
dentro de otra región (`within`, p. ej. un país), o calcula con MODIS o el clima, píxeles gruesos y un paso anual o
mensual. Para los píxeles de un bioma en un país, mejor el país con `where` sobre las clases de `BIOME`. En la app de
Earth Engine, el bioma es su parte en la vista del mapa: si sale *"La región es demasiado grande para esta app"*, acerca
el mapa; y *"Ningún bioma en ese punto (¿el mar?)."* es que el punto no está en ninguna ecorregión.

### Datos de Earth Engine por su ID

**"Earth Engine has no image or collection ..., or this account cannot read it"** (en la app de Earth Engine, *"or this
app cannot read it"*). El ID está mal, o el *asset* es privado. El ID es el texto entre las comillas de
`ee.Image('...')` o `ee.ImageCollection('...')` en la página del conjunto de datos (p. ej. `IDAHO_EPSCOR/TERRACLIMATE`),
con sus mayúsculas y sus barras; `describe_asset` (`monitoreo asset`, `mo_asset()`, **Read** en QGIS y en la app) lo
comprueba. Los datos del catálogo de datos de Earth Engine y del catálogo de la comunidad de GEE son públicos; un
*asset* privado necesita la cuenta que pueda leerlo: tu propia cuenta y proyecto (la cuenta compartida de MonitorEO y la
app de Earth Engine leen solo datos públicos), o que su dueño lo comparta con tu cuenta
([Conceptos](Conceptos#datos-de-earth-engine-por-su-id)).

**"... is a table (ee.FeatureCollection), not an image" o "... is a folder".** MonitorEO calcula imágenes y colecciones
de imágenes. Una tabla de polígonos puede ser la región (como fichero o GeoJSON: [Regiones](Conceptos#regiones)); en
una carpeta, indica el ID de una imagen o una colección que haya dentro.

**"... is an image, not a collection of images: give it as an image (a fixed layer, without dates: maps, GeoTIFFs and
statistics of the region)"** o **"... is a collection of images without dates (tiles): give it as an image (their
mosaic, a fixed layer, without dates)".** Una imagen, o una colección de teselas sin fechas (un MDE en trozos, como
FABDEM), no tiene fechas, y como colección el periodo la dejaría vacía: indícala como `image` (en la línea de comandos,
`monitoreo image --image ID`, que añade el error; **Use as** > **Fixed image (image)** en QGIS; en la app, **Read** ya
la deja como imagen fija).

**"... is given as a fixed image, without dates (image=): it has maps, GeoTIFFs and statistics of the region ..., but
no ...".** Con `image` no hay fechas, así que solo mapas, sus estadísticas y GeoTIFF. Si el ID es una colección
con fechas, indícala como `collection`; una colección de teselas sin fechas (un MDE) solo tiene mapas.

**"... is not a variable of the catalog: give an ID of Earth Engine as a collection or an image (describe_asset says
which), with its band, instead of the variable"** (en la línea de comandos, *"... is not a variable of the catalog
(monitoreo list): give an ID of Earth Engine with --collection ... and --band, instead of VARIABLE"*; en el servidor
MCP y en R, *"... as collection or image ..., with band, instead of variable"*). Se ha indicado un ID de Earth Engine
como variable, con sensor o sin él: indícalo como `collection` o `image`, con `band`, y sin `variable` ni `sensor`.
`monitoreo info` y `describe_variable` de un ID remiten a `monitoreo asset` y `describe_asset`.

**"variable ...: give the band of ... (one, or several with band_reducer; describe_asset lists them)"** (*"give band"*
en el servidor MCP y en R, *"give --band: ... (one, or several separated by commas with --band-reducer; ...)"* en la
línea de comandos). Con `collection` o `image`, `band` es obligatoria: una banda, o varias con `band_reducer`.
`describe_asset` las lista.

**"...: give band_reducer, 'sum' or 'mean', to combine its ... bands (...) into one value on each pixel".** Con varias
bandas, di cómo se combinan en cada píxel: `band_reducer='sum'` (`--band-reducer sum`) o `'mean'`
([Conceptos](Conceptos#varias-bandas-su-suma-o-su-media)). Y al revés, **"band_reducer combines several bands: give two
or more in band (a list, or a text with commas)"**: con una banda, quita `band_reducer`. **"unknown band_reducer ...: use
sum, mean"**: solo hay suma y media (la línea de comandos solo admite `sum` o `mean`).

**"band ... is given twice: give each band once"** o **"terrain is the slope or the aspect of one band (an elevation):
give one band, without band_reducer"**. Cada banda va una vez, y la pendiente o la orientación son de una sola banda:
la pendiente de una suma de bandas no es la de una elevación.

**"Earth Engine data: check two or more bands of ... to combine them (or choose One band in Combine bands)"** o **"Earth
Engine data: to combine the bands ... of ..., choose Sum or Mean of the bands in Combine bands; or write one band"**
(QGIS), *"Marca dos o más bandas para combinarlas (o elige Una banda)."* (app de Earth Engine). Con **Combine bands**
en **Sum of the bands** o **Mean of the bands**, marca dos bandas o más en **Bands**; con varias escritas en **Band**,
elige la suma o la media, o deja una.

**La suma de unas bandas mensuales sale en `mm month-1`.** La unidad de varias bandas combinadas es la de cada banda: su
suma no pasa de una tasa a un total, como la métrica `sum` de las imágenes de una colección. Doce bandas mensuales en mm
suman mm: indica `unit='mm'`.

**"the unit of ... is written in UDUNITS (the units of the CF conventions), e.g. 'mm', 'degC', 'kg m-2', 'mm day-1' or
'1' (dimensionless), not ...".** `unit` se escribe en
[UDUNITS](https://docs.unidata.ucar.edu/udunits/current/), con letras, cifras, espacios y `. ^ ( ) * / % + -`: `mm`,
`mm month-1`, `degC`, `m`, `W m-2`, `kg m-2`, `degree`, `1`. Sin tildes ni otros símbolos (`mm/día`, `µm`: `um`), y no
el código de una variable del catálogo (`NDVI`: un índice es adimensional, `1`). Las grafías de las fichas del catálogo
de datos de Earth Engine se traducen: `°C`, `C` y `deg C` son `degC`; `°`, `deg` y `degrees` son `degree`; `W/m^2` es
`W m-2`; `mm/d` es `mm day-1`; `unitless`, `dimensionless`, `fraction` e `index` (en mayúsculas o no) son `1`. Una
`unit` vacía es una unidad no indicada (los resultados no tienen), no una adimensional.

**"the slope of ... is in degrees: give no unit, or 'degree' (not 'm', the unit of its band)"** (o *the aspect*). Con
`terrain`, el resultado es la pendiente o la orientación de la banda, en grados sea cual sea la unidad de la banda: no
indiques `unit` (entonces es `degree`) o indica `degree`. Los `arguments` de `describe_asset` llevan la unidad de la
banda (los `m` de un MDE): quítala al añadir `terrain`. Y **"terrain is for an image (image=, e.g. a DEM), not for a
collection"**: indica el MDE como `image`.

**"... has its unit in the catalog (...): unit is for the data of Earth Engine outside it".** Las variables del catálogo
tienen su unidad: `unit` es solo para `collection` o `image` sin `variable`. Lo mismo con **"band_reducer: only for the
data of Earth Engine given by their ID (collection or image, instead of variable and sensor); ... is a variable of the
catalog"**: las variables del catálogo tienen sus bandas.

**"only the variables of the catalog of MonitorEO have a true colour".** `rgb_map`, `download_rgb` (`--rgb`) y la
severidad de un incendio son solo para las variables del catálogo, no para los datos que se dan por su ID.

**"unknown theme ... of the GEE Community Catalog".** Indica uno de los temas de `community_themes` (`monitoreo
community`, `mo_community_themes()`), con su nombre en inglés o en español
([Conceptos](Conceptos#catálogo-de-la-comunidad-de-gee)).

**Los valores de un ID son 10, 100 o 10.000 veces demasiado grandes.** El conjunto de datos los guarda como enteros:
indica `band_scale` (y `band_offset`) como dice su página, p. ej. `band_scale=0.1` para `bio01` de WorldClim (décimas de
grado). Los conjuntos de datos del catálogo de datos de Earth Engine los dan en `describe_asset`; los del catálogo de la
comunidad de GEE, solo en su página.

**Un mapa de cubiertas del suelo o de clases con valores decimales.** Las bandas con clases o con bits son códigos: su
media o su mediana no es una clase. Usa la métrica `mode`, `min` o `max` (en QGIS y en la app de Earth Engine, que no
tienen la moda, **Minimum** o **Maximum**).

**`describe_asset` dice que no se pudo leer la ficha del catálogo de datos de Earth Engine (STAC).** MonitorEO la lee de
`storage.googleapis.com` para dar las unidades, la escala y el desplazamiento de las bandas y cómo citar el conjunto de
datos: sin internet, con un cortafuegos que no la deja pasar o tras agotarse el tiempo de espera, los resultados citan
el conjunto de datos con su página en el catálogo de datos de Earth Engine y sus condiciones de uso. MonitorEO la vuelve
a leer un minuto después: repite la petición cuando vuelva la conexión.

## Python y MCP

**`ModuleNotFoundError: No module named 'monitoreo'`.** Estás en otro Python: activa el entorno
(`conda activate monitoreo`) o instala el paquete en el tuyo ([Python](Python#instalación)).

**Errores raros al importar (`typing_extensions`, `pydantic`, `numpy`) en el MCP.** Paquetes instalados con
`pip install --user` en `~/.local` sustituyen a los del entorno. Pon `PYTHONNOUSERSITE=1` en el `env` del servidor
MCP (ya está en la configuración de ejemplo).

**Leer regiones desde ficheros o descargar GeoTIFF dice que necesita GDAL (o "No module named 'osgeo'").** Falta GDAL, y
MonitorEO lo dice antes de calcular: usa el
entorno de conda (`conda install -c conda-forge gdal`).

**"The perimeter of a burnt area of EFFIS (a region {"effis_id": ...}) needs GDAL" o "Finding the burnt areas that touch a region ... needs
GDAL".** Es lo mismo: los perímetros oficiales y la búsqueda de incendios en una región con contorno se leen con GDAL. Instálalo con
conda, da la región como `bbox` o país para buscar, o usa QGIS, que ya lo trae.

**"PROJ: proj_create_from_database: Open of .../share/proj failed" (o "Cannot find proj.db") al escribir un GeoTIFF.**
PROJ no encuentra sus datos. Hasta el paquete 0.3.170 pasaba si el entorno de conda no estaba activado (su `monitoreo`
llamado por la ruta completa, como en las tareas programadas): actualiza el paquete o activa el entorno. Hasta el
0.3.173, también en un venv creado con el Python de conda y `--system-site-packages`: actualízalo también. Si sigue
pasando, la variable `PROJ_DATA` o `PROJ_LIB` de tu sistema apunta a otro PROJ, y MonitorEO la respeta: quítala.

**"No executable file at .../envs/monitoreo/bin/monitoreo" en Claude Desktop, o "No module named 'monitoreo.cli'" en sus
registros.** Falta la orden `monitoreo` del entorno o parte del paquete, normalmente porque se cortó una actualización. Si existe `~/miniforge3/envs/monitoreo/bin/python`, vuelve a instalar el
paquete desde la terminal:

```bash
~/miniforge3/envs/monitoreo/bin/python -m pip install --force-reinstall --no-deps https://github.com/monitoreo-obsnev/monitoreo/archive/refs/heads/main.zip
```

En Windows, en el Miniforge Prompt con `conda activate monitoreo`, la misma orden empezando por `python -m pip`. Después
[arranca el servidor con el Python del entorno](MCP#siempre-la-última-versión), para que no vuelva a pasar, y cierra
Claude Desktop del todo antes de abrirlo. Si ese `python` tampoco existe, el entorno no está instalado o está en otra
carpeta: `conda env list` da su ruta.

**El servidor MCP no aparece en Claude Desktop.** Revisa que la ruta de `command` existe (`which python` o `where
python` con el entorno activado), que el JSON es válido (si no lo es, Claude Desktop avisa al abrirse: suele faltar
o sobrar una coma) y que no has borrado lo que ya tenía el fichero, y cierra Claude Desktop del todo antes de
abrirlo (macOS: `Cmd+Q`; Windows: **☰ > File > Exit**). Los registros del servidor están en el menú **Developer** de
Claude Desktop (en macOS, en `~/Library/Logs/Claude/mcp-server-monitoreo.log`; en Windows, en
`%APPDATA%\Claude\logs\`). Paso a paso: [instalación paso a paso](MCP#paso-6-añadir-monitoreo-a-claude-desktop).

**El MCP no se actualiza.** Necesita conexión con GitHub al arrancar y que el paquete esté instalado en el entorno
(no una copia de desarrollo). Reinicia el cliente para que arranque de nuevo.

**"Field required" para `start` o `end` en el MCP.** Las herramientas de series temporales, tendencias y comparaciones
necesitan sus fechas (`start` y `end`; las comparaciones, también `other_start` y `other_end`), con una variable del
catálogo o con datos indicados por su ID: indícalas, como `AAAA-MM-DD`.

**"ambiguous option: --c could match --collection, --csv"** (o *--te could match --terrain, --temporal*). Escribe las
opciones de la línea de comandos enteras (`--csv`, `--temporal`): con `--collection` y `--terrain`, algunas
abreviaturas que antes funcionaban ya no dicen qué opción son.

## Asistente

**"The MCP server of MonitorEO had stopped, and has started again: ask for it again".** El proceso que calcula se ha
parado solo (un fallo grave). Vuelve a pedirlo; si se repite con la misma petición, **Send the logs** (Enviar los
registros): desde monitoreo 0.3.65 dicen durante qué llamada se paró y, en `assistant-output.log`, dónde falló (*Fatal
Python error* o *Windows fatal exception*). En Windows, un fallo sin esas líneas puede estar en el Visor de eventos
(Registros de Windows > Aplicación, «Error de aplicación» de `python.exe` o `pythonw.exe`). En Windows, antes de monitoreo
0.3.66, pasaba con todas las series temporales (*Windows fatal exception: code 0xc06d007f*): numpy calculaba con MKL en
varios hilos, que fallaban con el OpenMP de LLVM del entorno; monitoreo fija ahora `MKL_THREADING_LAYER=SEQUENTIAL`.

**Windows no deja abrir el instalador («Windows protegió su PC», en un Windows en español).** El instalador no está firmado: pulsa **Más
información** y **Ejecutar de todas formas**.

**macOS no deja abrir el instalador («No se ha abierto…», «Apple no ha podido verificar…» o «de un desarrollador no
identificado»).** macOS bloquea los programas sin firmar descargados con el navegador, como el archivo `.command` del
zip. Permítelo una vez: pulsa **Aceptar** (o **Listo**), ve a **Ajustes del Sistema > Privacidad y seguridad**, baja hasta
**Seguridad** y pulsa **Abrir igualmente**, con tu contraseña del Mac (o la de un administrador); los pasos están en
[Asistente](Asistente#instalación). O instálalo con la orden del Terminal, que no se bloquea ni pide contraseña.

**El archivo `.command` se abre como texto o dice que no tienes permiso.** Se descargó fuera del zip y perdió el
permiso de ejecutarse: descarga
[asistente-monitoreo-macos.zip](https://github.com/monitoreo-obsnev/monitoreo/releases/latest/download/asistente-monitoreo-macos.zip)
y abre el archivo que lleva dentro.

**En macOS, el instalador se para con «ERROR: the Terminal may not access the Desktop…»** (o, en versiones
anteriores del instalador, con «Operation not permitted» en el Escritorio). Pulsaste **No permitir** cuando macOS
preguntó si **Terminal** puede acceder a tu carpeta Escritorio, y ya no lo vuelve a preguntar. Ve a **Ajustes del
Sistema > Privacidad y seguridad > Archivos y carpetas > Terminal**, activa **Escritorio** (y **Descargas**, si usas el
archivo `.command`) y abre otra vez el instalador.

**El instalador se para con un «ERROR: ...».** Casi siempre es la conexión: vuelve a abrirlo, que empieza de nuevo. Si
falla otra vez, borra la carpeta `MonitorEO/entorno` de tu usuario (en Windows, también `C:\MonitorEO-pkgs`, si está)
y ábrelo otra vez.

**Windows: «micromamba needs the runtime of Visual C++ of Microsoft».** micromamba necesita el runtime de Visual C++,
que un Windows recién instalado no tiene. El instalador pone sus DLL junto a micromamba (las del paquete
`vc14_runtime` de conda-forge, si las firma Microsoft); este error sale cuando no ha podido descargarlas. Vuelve a
abrirlo con conexión o instala el runtime de Microsoft,
[vc_redist.x64.exe](https://aka.ms/vs/17/release/vc_redist.x64.exe) (pide un administrador), y abre otra vez el
instalador.

**Al cerrar la ventana se cierra el asistente.** Es así: la ventana es el asistente. Si está calculando, antes
pregunta, porque el cálculo se perdería; minimízala mientras esperas un cálculo largo.

**El asistente no se abre con el doble clic.** Espera un minuto: si hay una versión nueva, antes la instala (se ve la
ventanita **Updating MonitorEO…**). Si no se abre, sus mensajes están en `MonitorEO/assistant-output.log`:
adjúntalo al escribir a OBSNEV. Si el ordenador no puede abrir la ventana propia del asistente, lo abre en el
navegador; en Linux, la ventana necesita Qt WebEngine, que pone el instalador de Ubuntu.

**El asistente hace algo raro o falla una y otra vez.** Cada llamada del modelo a una herramienta, con su respuesta o
su error, queda en `MonitorEO/assistant.log`: adjúntalo al escribir a OBSNEV o en un
[issue](https://github.com/monitoreo-obsnev/monitoreo/issues). Sale lo que se ha pedido (regiones, fechas), no los
valores de los resultados.

**El asistente no responde a una pregunta sobre MonitorEO.** Necesita el manual, que descarga de GitHub la primera vez:
con conexión, vuelve a preguntar. Si el manual no lo dice, el asistente lo dice; la wiki entera está en
https://github.com/monitoreo-obsnev/monitoreo/wiki.

**El modelo sale como no descargado** (o dice «The model ... has to be downloaded»). Pulsa **Install** (o **Download**) en **Settings**: la primera vez descarga
unos 5 GB. Si la descarga falla, comprueba la conexión y el espacio libre en disco (al menos 10 GB) y pulsa otra vez (el
modelo sigue donde se quedó).

**"Ollama does not start: see ...".** El registro del motor está en `~/MonitorEO/ollama/ollama.log`. Si ya tienes la aplicación de
Ollama, ábrela y abre el asistente otra vez: la usará. En un sistema para el que MonitorEO no tiene Ollama (p. ej.
Windows en ARM), instálalo desde [ollama.com](https://ollama.com/download).

**"Ollama does not answer at http://servidor:11434".** Con un Ollama en otro ordenador (`"ollama"` en
`~/MonitorEO/assistant.json`), comprueba que ese servidor está encendido y accesible.

**"before computing with your project, sign in with your Google account...".** Has escrito un proyecto en **Your project (optional)** sin iniciar
sesión: pulsa **Use my Google account**, o deja el proyecto vacío y pulsa **Save** para calcular con la cuenta
compartida de MonitorEO.

**"ERROR: the port 8765 is in use".** Otro programa usa ese puerto: arranca con `monitoreo assistant --port 8800`.

**"This page is of an earlier session of the assistant".** El asistente se ha cerrado o reiniciado: cierra la
pestaña y abre el asistente otra vez (doble clic en **MonitorEO AI Assistant** del Escritorio o `monitoreo assistant`).

**Un cálculo tarda mucho y quiero pedir otra cosa.** Pulsa **Stop** (el botón **Send** mientras el asistente
responde): para la respuesta y el cálculo en Earth Engine, y puedes escribir otra petición en el momento, por ejemplo
con un periodo más corto o un sensor de píxel más grueso.

**Un mapa llega sin su imagen, con «has no preview image».** Earth Engine no ha conseguido hacer la vista previa PNG en
5 minutos (antes, el mapa fallaba con «HTTPError: HTTP Error 400: Bad Request»). El mapa está en el panel de los
mapas; para el informe, pulsa **Add this view to the report**.

**El mapa sale en gris o sin la capa de Earth Engine.** Los mapas de Earth Engine caducan a las pocas horas: el
asistente los pide otra vez al moverte por el mapa. Si sigue sin verse, pide de nuevo el mapa. El fondo **PNOA orthophoto
(Spain only)** solo cubre España: fuera, elige **Sentinel-2 cloudless (EOX, whole world)**.

**Una capa no se puede leer.** Tiene que tener polígonos y un sistema de coordenadas (el `.prj` de un shapefile, que
va dentro del `.zip`). Leer capas necesita GDAL: usa el entorno de conda.

**Un documento no se puede leer.** El mensaje dice por qué: un PDF escaneado no tiene texto (pásalo por OCR o copia lo
importante a un `.txt`); un PDF con contraseña, guárdalo sin ella; los `.doc`, `.xls` y `.pptx` antiguos, guárdalos como
PDF, `.docx`, `.xlsx` o CSV. Los PDF necesitan el paquete `pypdf`, que el asistente instala al abrirse: si dice que
falta, ciérralo y ábrelo otra vez y, si sigue faltando (una red que no deja llegar a PyPI), instálalo con
`pip install pypdf` en el entorno de MonitorEO. Si los documentos superan los 10 MB, quita alguno (× en **Documents**). Ver
[Tus documentos](Asistente#tus-documentos-informes-y-tablas).

**El asistente se equivoca de área o de opciones.** Mira **How it is computed** en la tarjeta del resultado y pídele
que lo repita con lo correcto (por ejemplo, el WDPA del área que quieres); pulsar el área en la lista de «Protected areas named...»
evita la mayoría de las confusiones.

## R

**"the Python package monitoreo is not in the Python of reticulate".** R está usando otro Python. Fija
`RETICULATE_PYTHON` con la ruta del Python del entorno de conda **antes** de `library(monitoreo)` (mejor en
`~/.Renviron`) y reinicia R, o instala el paquete en el Python de reticulate con `mo_install()`.

**"RETICULATE_PYTHON is ..., but reticulate did not start it and uses ..."** (o *"Unable to find conda binary"*). R no calcula
con el Python que elegiste: es un error si el otro no tiene monitoreo y un aviso si lo tiene, con la versión con la que calcula,
que puede no ser la que esperas. Lo habitual es que el entorno sea de micromamba, sin la orden `conda` que busca reticulate. Fija también `RETICULATE_CONDA` con la ruta del programa
micromamba (`echo $MAMBA_EXE` en una terminal la da), en `~/.Renviron`, y reinicia R.

**Las búsquedas con tildes o eñes no encuentran nada** (`mo_protected_areas("Doñana")`). La sesión de R no está en
UTF-8 (`Sys.getlocale()`). R 4.2 o posterior en Windows y RStudio usan UTF-8; en una terminal, define
`LANG=es_ES.UTF-8`.

## QGIS

**El plugin no aparece tras instalar el zip.** Actívalo en **Complementos > Administrar e instalar complementos >
Instalados**. Si da un error al cargar, desinstálalo, reinicia QGIS e instala el zip de nuevo.

**"La gráfica de este resultado necesita matplotlib, que este QGIS no tiene."** El QGIS de conda-forge viene sin
matplotlib. El plugin dibuja él mismo las series y las anomalías; los demás resultados tienen su tabla y su CSV. Para
tener todas las gráficas, cierra QGIS e instálalo en el entorno de QGIS: `conda install -c conda-forge matplotlib-base`.

**La capa se añade pero no se ve.** Comprueba que el mapa está centrado en la región (el plugin lo hace al añadirla)
y que la capa está encendida en el panel de capas. Una región de más de 4 millones de píxeles no se calcula: un
aviso dice qué cambiar ([QGIS](QGIS#4-añadir-el-mapa)); si el mapa no se puede descargar, el plugin añade las teselas de Earth Engine, que solo tienen colores.

**Identify Features no da valores.** Funciona con las capas GeoTIFF (el caso normal). Las capas de teselas de Earth Engine
(el recurso cuando la descarga falla) no tienen valores: usa **Export to Google Drive**.

**Layer sale en gris (sin color verdadero).** Su ayuda emergente dice por qué: la variable es una capa fija, sus
imágenes no tienen bandas roja, verde y azul (solo las tienen las de Sentinel-2 y Landsat y la frecuencia de nubes de
MODIS) o **Compare with** está marcado, y el mapa es entonces una diferencia. Con **Both**, si solo falla el color
verdadero, el índice se añade con un aviso ([QGIS](QGIS#4-añadir-el-mapa)).

**«Not computed. At 10 m, the pixels of the data, the map would have...».** Los mapas del plugin van siempre a la
resolución de los datos y tienen como mucho 4 millones de píxeles. El aviso dice en qué porcentaje pasa la región del
límite y qué cambiar: otro sensor de la variable cuyo mapa cabe, una región más pequeña (como mucho el porcentaje de su
extensión que dice) o **Export to Google Drive**, sin límite ([QGIS](QGIS#4-añadir-el-mapa)).

**QGIS se cierra o se congela al calcular.** Actualiza el plugin a la última versión: las primeras versiones dibujaban
las gráficas fuera del hilo principal, lo que en QGIS 4 para macOS podía cerrar QGIS.

¿Otro problema? Abre un [issue](https://github.com/monitoreo-obsnev/monitoreo/issues) con la herramienta, la versión
(`monitoreo --version` o la del plugin) y el mensaje de error.
